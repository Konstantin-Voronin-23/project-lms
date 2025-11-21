from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from users.models import Payment

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    """Класс описывающий базовый сериализатор пользователя"""

    role_display = serializers.CharField(source='get_role_display', read_only=True)

    class Meta:
        model = User
        fields = ["id", "email", "avatar", "phone", "city", "role", "role_display"]
        read_only_fields = ["role"]


class RegisterSerializer(serializers.ModelSerializer):
    """Класс описывающий сериализатор регистрации пользователя"""

    password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    password2 = serializers.CharField(write_only=True, required=True)

    class Meta:
        model = User
        fields = ("email", "password", "password2", "avatar", "phone", "city")

    def validate(self, attrs):
        if attrs["password"] != attrs["password2"]:
            raise serializers.ValidationError({"password": "Пароли не совпадают."})
        return attrs

    def create(self, validated_data):
        validated_data.pop("password2")
        user = User.objects.create_user(**validated_data)
        return user


class UserProfileSerializer(serializers.ModelSerializer):
    """Сериализатор для профиля пользователя"""

    role_display = serializers.CharField(source='get_role_display', read_only=True)

    class Meta:
        model = User
        fields = ["id", "email", "avatar", "phone", "city", "role", "role_display", "first_name", "last_name"]
        read_only_fields = ["id", "email", "role"]


class UserAdminSerializer(serializers.ModelSerializer):
    """Сериализатор для административного управления пользователями"""

    role_display = serializers.CharField(source='get_role_display', read_only=True)

    class Meta:
        model = User
        fields = ["id", "email", "avatar", "phone", "city", "role", "role_display",
                  "is_active", "is_staff", "is_superuser", "last_login", "date_joined"]
        read_only_fields = ["id", "last_login", "date_joined"]


class PaymentSerializer(serializers.ModelSerializer):
    """Класс описывающий сериалайзер платежей"""

    user_email = serializers.CharField(source="user.email", read_only=True)
    course_title = serializers.CharField(source="paid_course.title", read_only=True)
    lesson_title = serializers.CharField(source="paid_lesson.title", read_only=True)

    class Meta:
        model = Payment
        fields = [
            "id",
            "user",
            "user_email",
            "payment_date",
            "paid_course",
            "course_title",
            "paid_lesson",
            "lesson_title",
            "amount",
            "payment_method",
            "product_id",
            "price_id",
            "checkout_session_id",
            "payment_url",
            "is_paid"
        ]
        read_only_fields = ["id", "payment_date", "user"]


class PaymentCreateSerializer(serializers.ModelSerializer):
    """Сериализатор для создания платежа"""

    class Meta:
        model = Payment
        fields = [
            "paid_course",
            "paid_lesson",
            "amount",
            "payment_method"
        ]


class PasswordChangeSerializer(serializers.Serializer):
    """Сериализатор для изменения пароля"""

    old_password = serializers.CharField(required=True, write_only=True)
    new_password = serializers.CharField(required=True, write_only=True, validators=[validate_password])
    new_password2 = serializers.CharField(required=True, write_only=True)

    def validate_old_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError("Старый пароль неверен")
        return value

    def validate(self, attrs):
        if attrs['new_password'] != attrs['new_password2']:
            raise serializers.ValidationError({"new_password": "Пароли не совпадают"})
        return attrs

    def save(self, **kwargs):
        user = self.context['request'].user
        user.set_password(self.validated_data['new_password'])
        user.save()
        return user
