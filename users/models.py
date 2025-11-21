from django.conf import settings
from django.contrib.auth.base_user import BaseUserManager
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.core.exceptions import PermissionDenied

from lms.models import Course, Lesson


class UserRoles(models.TextChoices):
    """Роли пользователей"""

    ADMIN = 'admin', 'Администратор'
    TEACHER = 'teacher', 'Преподаватель'
    STUDENT = 'student', 'Студент'


class UserManager(BaseUserManager):
    """Класс описывающий модель создания пользователей"""

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Email обязателен")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save()
        return user

    def create_superuser(self, email, password, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("role", UserRoles.ADMIN)
        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser должен иметь is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser должен иметь is_superuser=True.")
        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    """Класс описывающий модель пользователя"""

    username = None

    email = models.EmailField(unique=True, verbose_name="Почта", help_text="Введите email")

    phone = models.CharField(
        max_length=35, blank=True, null=True, verbose_name="Телефон", help_text="Укажите номер телефона"
    )

    city = models.CharField(max_length=50, blank=True, null=True, verbose_name="Город", help_text="Укажите ваш город")

    avatar = models.ImageField(
        upload_to="users/avatars", blank=True, null=True, verbose_name="Аватар", help_text="Загрузите ваш аватар"
    )

    role = models.CharField(
        max_length=10,
        choices=UserRoles.choices,
        default=UserRoles.STUDENT,
        verbose_name="Роль пользователя",
        help_text="Выберите роль пользователя"
    )

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects = UserManager()

    class Meta:
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"
        permissions = [
            ("can_view_all_courses", "Может просматривать все курсы"),
            ("can_manage_own_courses", "Может управлять своими курсами"),
            ("can_take_tests", "Может проходить тесты"),
        ]

    def __str__(self):
        return f"{self.email} ({self.get_role_display()})"

    @property
    def is_administrator(self):
        return self.role == UserRoles.ADMIN or self.is_superuser

    @property
    def is_teacher(self):
        return self.role == UserRoles.TEACHER

    @property
    def is_student(self):
        return self.role == UserRoles.STUDENT

    def can_edit_course(self, course):
        """Может ли пользователь редактировать курс"""

        if self.is_administrator:
            return True
        return self.is_teacher and course.owner == self

    def can_view_course(self, course):
        """Может ли пользователь просматривать курс"""

        if self.is_administrator or self.is_teacher:
            return True
        if self.is_student:
            from lms.models import Enrollment
            return Enrollment.objects.filter(
                user=self,
                course=course,
                status='active'
            ).exists()
        return False

    def can_manage_test(self, test):
        """Может ли пользователь управлять тестом"""

        if self.is_administrator:
            return True
        return self.is_teacher and test.material.lesson.owner == self


class Payment(models.Model):
    """Класс описывающий модель оплаты"""

    PAYMENT_METHODS = [
        ("cash", "Наличные"),
        ("transfer", "Перевод на счет"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="payments",
        verbose_name="Пользователь",
    )

    payment_date = models.DateTimeField(auto_now_add=True, verbose_name="Дата оплаты")

    paid_course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        verbose_name="Оплаченный курс",
    )

    paid_lesson = models.ForeignKey(
        Lesson,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        verbose_name="Оплаченный урок",
    )

    amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Сумма")

    payment_method = models.CharField(choices=PAYMENT_METHODS, max_length=10, verbose_name="Способ оплаты")

    product_id = models.CharField(max_length=255, blank=True, null=True, verbose_name="Product ID")

    price_id = models.CharField(max_length=255, blank=True, null=True, verbose_name="Price ID")

    checkout_session_id = models.CharField(max_length=350, blank=True, null=True, verbose_name="Checkout Session ID")

    payment_url = models.URLField(max_length=600, blank=True, null=True, verbose_name="Ссылка для оплаты")

    is_paid = models.BooleanField(default=False, verbose_name="Оплата завершена")

    class Meta:
        verbose_name = "Платеж"
        verbose_name_plural = "Платежи"
        ordering = ["-payment_date"]

    def __str__(self):
        return f"Платеж #{self.id} от {self.user}"
