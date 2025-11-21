from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, generics, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Payment
from .permissions import (
    IsAdministrator, IsTeacher, IsStudent,
    IsOwnerOrAdministrator, CanManageCourse, CanViewCourse
)
from .serializers import (
    PaymentSerializer, PaymentCreateSerializer, RegisterSerializer,
    UserSerializer, UserProfileSerializer, UserAdminSerializer,
    PasswordChangeSerializer
)
from .services import convert_usd_to_rub, create_checkout_session, create_stripe_price, create_stripe_product

User = get_user_model()


class UserViewSet(viewsets.ModelViewSet):
    """Класс описывающий базовый вьюсет пользователя"""

    queryset = User.objects.all()

    def get_serializer_class(self):
        """Выбираем сериализатор в зависимости от действия и прав пользователя"""

        if self.action == 'create':
            return UserAdminSerializer

        user = self.request.user

        if user.is_administrator:
            return UserAdminSerializer
        elif self.action in ['retrieve', 'update', 'partial_update']:
            return UserProfileSerializer
        else:
            return UserSerializer

    def get_permissions(self):
        """Настраиваем права доступа в зависимости от действия"""

        if self.action == 'create':
            return [permissions.IsAuthenticated(), IsAdministrator()]
        elif self.action in ['update', 'partial_update', 'destroy']:
            return [permissions.IsAuthenticated(), IsOwnerOrAdministrator()]
        elif self.action in ['list', 'retrieve']:
            return [permissions.IsAuthenticated(), IsTeacher()]
        elif self.action in ['change_password', 'me']:
            return [permissions.IsAuthenticated()]
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        """Фильтруем queryset в зависимости от роли пользователя"""

        user = self.request.user

        if user.is_administrator:
            return User.objects.all()
        elif user.is_teacher:
            return User.objects.all()
        else:
            return User.objects.filter(id=user.id)

    def perform_create(self, serializer):
        """Автоматически устанавливаем пароль при создании пользователя"""

        password = self.request.data.get('password')
        user = serializer.save()
        if password:
            user.set_password(password)
            user.save()

    @action(detail=False, methods=['get', 'put', 'patch'], permission_classes=[permissions.IsAuthenticated])
    def me(self, request):
        """Эндпоинт для работы с профилем текущего пользователя"""

        user = request.user

        if request.method == 'GET':
            serializer = UserProfileSerializer(user)
            return Response(serializer.data)

        elif request.method in ['PUT', 'PATCH']:
            serializer = UserProfileSerializer(
                user,
                data=request.data,
                partial=request.method == 'PATCH'
            )
            serializer.is_valid(raise_exception=True)
            serializer.save()
            return Response(serializer.data)

        return Response(status=status.HTTP_405_METHOD_NOT_ALLOWED)

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def change_password(self, request, pk=None):
        """Эндпоинт для смены пароля"""

        user = self.get_object()

        if user != request.user and not request.user.is_administrator:
            return Response(
                {"error": "Вы можете менять только свой пароль"},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = PasswordChangeSerializer(
            data=request.data,
            context={'request': request}
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(
            {"message": "Пароль успешно изменен"},
            status=status.HTTP_200_OK
        )

    @action(detail=True, methods=['post'], permission_classes=[IsAdministrator])
    def activate(self, request, pk=None):
        """Активация пользователя (только для администраторов)"""

        user = self.get_object()
        user.is_active = True
        user.save()

        serializer = self.get_serializer(user)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], permission_classes=[IsAdministrator])
    def deactivate(self, request, pk=None):
        """Деактивация пользователя (только для администраторов)"""

        user = self.get_object()
        user.is_active = False
        user.save()

        serializer = self.get_serializer(user)
        return Response(serializer.data)


class RegisterView(generics.CreateAPIView):
    """Контроллер для регистрации пользователя"""

    queryset = User.objects.all()
    permission_classes = (permissions.AllowAny,)
    serializer_class = RegisterSerializer


class PaymentViewSet(viewsets.ModelViewSet):
    """Класс описывающий вьюсет для платежей с фильтрацией"""

    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ["paid_course", "paid_lesson", "payment_method"]
    ordering_fields = ["payment_date", "amount"]
    ordering = ["-payment_date"]

    def get_serializer_class(self):
        """Выбираем сериализатор в зависимости от действия"""

        if self.action == 'create':
            return PaymentCreateSerializer
        return PaymentSerializer

    def get_permissions(self):
        """Настраиваем права доступа для платежей"""

        if self.action == 'create_payment':
            return [permissions.IsAuthenticated(), IsStudent()]
        elif self.action in ['update', 'partial_update', 'destroy']:
            return [permissions.IsAuthenticated(), IsAdministrator()]
        elif self.action == 'create':
            return [permissions.IsAuthenticated(), IsAdministrator()]
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        """Фильтруем платежи в зависимости от роли пользователя"""

        user = self.request.user

        if user.is_administrator:
            return Payment.objects.all()
        elif user.is_teacher:
            return Payment.objects.filter(paid_course__owner=user)
        else:
            return Payment.objects.filter(user=user)

    def perform_create(self, serializer):
        """Автоматическое назначение пользователя при создании платежа"""

        if serializer.validated_data.get('user') is None:
            serializer.save(user=self.request.user)
        else:
            serializer.save()

    @action(detail=False, methods=["post"], url_path="create-payment")
    def create_payment(self, request):
        """Функция создания оплаты через Stripe"""

        course_id = request.data.get("course_id")
        course = get_object_or_404(Course, id=course_id)

        if not request.user.can_view_course(course):
            return Response(
                {"error": "У вас нет доступа к этому курсу"},
                status=status.HTTP_403_FORBIDDEN
            )

        product = create_stripe_product(name=course.title, description=course.description)
        unit_amount = convert_usd_to_rub(course.price)
        price = create_stripe_price(product_id=product.id, unit_amount=unit_amount)

        success_url = request.build_absolute_uri("/payments/success/")
        cancel_url = request.build_absolute_uri("/payments/cancel/")

        session = create_checkout_session(price_id=price.id, success_url=success_url, cancel_url=cancel_url)

        payment = Payment.objects.create(
            user=request.user,
            paid_course=course,
            product_id=product.id,
            price_id=price.id,
            checkout_session_id=session.id,
            payment_url=session.url,
            amount=unit_amount,
            payment_method="transfer"
        )

        return Response(
            {
                "payment_url": session.url,
                "payment_id": payment.id,
                "checkout_session_id": session.id
            },
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["post"], permission_classes=[IsAdministrator])
    def mark_as_paid(self, request, pk=None):
        """Отметить платеж как оплаченный (только для администраторов)"""

        payment = self.get_object()
        payment.is_paid = True
        payment.save()

        serializer = self.get_serializer(payment)
        return Response(serializer.data)


class UserProfileView(generics.RetrieveUpdateAPIView):
    """Альтернативный вариант для работы с профилем пользователя"""

    permission_classes = [permissions.IsAuthenticated]
    serializer_class = UserProfileSerializer

    def get_object(self):
        return self.request.user
