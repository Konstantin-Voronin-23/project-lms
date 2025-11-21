from django.db import models

from config import settings


class Course(models.Model):
    """Класс описывающий модель курса"""

    title = models.CharField(
        max_length=255,
        verbose_name="Название курса",
        help_text="Укажите название курса",
    )

    preview = models.ImageField(
        upload_to="lms/preview_course/",
        verbose_name="Превью",
        help_text="Загрузите превью курса",
        blank=True,
        null=True,
    )

    description = models.TextField(verbose_name="Описание курса", help_text="Введите описание курса")

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="courses",
        verbose_name="Владелец",
        help_text="Укажите владельца курса",
    )

    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name="Цена курса",
        help_text="Укажите стоимость курса",
        default=0,
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

    class Meta:
        verbose_name = "Курс"
        verbose_name_plural = "Курсы"


class Module(models.Model):
    """Класс описывающий модель раздела курса"""

    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="modules",
        verbose_name="Курс"
    )
    title = models.CharField(max_length=255, verbose_name="Название раздела")
    description = models.TextField(blank=True, null=True, verbose_name="Описание раздела")
    order = models.PositiveIntegerField(default=0, verbose_name="Сортировка")

    class Meta:
        verbose_name = "Раздел"
        verbose_name_plural = "Разделы"
        ordering = ['order']

    def __str__(self):
        return f"{self.course.title} - {self.title}"


class Lesson(models.Model):
    """Класс описывающий модель урока"""

    module = models.ForeignKey(
        Module,
        on_delete=models.CASCADE,
        related_name="lessons",
        verbose_name="Раздел"
    )

    title = models.CharField(
        max_length=255,
        verbose_name="Название урока",
        help_text="Укажите название урока",
    )

    description = models.TextField(verbose_name="Описание урока", help_text="Введите описание урока")

    preview = models.ImageField(
        upload_to="lms/preview_lesson/",
        verbose_name="Превью",
        help_text="Загрузите превью урока",
        blank=True,
        null=True,
    )

    video_url = models.URLField(
        verbose_name="Ссылка на видео",
        help_text="Укажите ссылку на видеоурок",
        blank=True,
        null=True,
    )

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="lessons",
        verbose_name="Владелец",
        help_text="Укажите владельца урока",
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

    class Meta:
        verbose_name = "Урок"
        verbose_name_plural = "Уроки"


class Material(models.Model):
    """Класс описывающий модель материалов урока"""

    MATERIAL_TYPES = [
        ('text', 'Текст'),
        ('video', 'Видео'),
        ('file', 'Файл'),
        ('link', 'Ссылка'),
    ]

    lesson = models.ForeignKey(
        Lesson,
        on_delete=models.CASCADE,
        related_name="materials",
        verbose_name="Урок"
    )
    title = models.CharField(max_length=255, verbose_name="Название материала")
    material_type = models.CharField(
        max_length=10,
        choices=MATERIAL_TYPES,
        verbose_name="Тип материала"
    )
    content = models.TextField(blank=True, null=True, verbose_name="Содержание")
    file = models.FileField(upload_to="materials/files/", blank=True, null=True)
    url = models.URLField(blank=True, null=True, verbose_name="Ссылка")
    order = models.PositiveIntegerField(default=0, verbose_name="Порядок")

    test = models.OneToOneField(
        'testing.Test',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='material_test'
    )

    class Meta:
        verbose_name = "Материал"
        verbose_name_plural = "Материалы"
        ordering = ['order']


class Enrollment(models.Model):
    """Модель записи на курс"""

    ENROLLMENT_STATUS = [
        ('active', 'Активен'),
        ('completed', 'Завершен'),
        ('paused', 'Приостановлен'),
        ('cancelled', 'Отменен'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="enrollments",
        verbose_name="Студент"
    )

    course = models.ForeignKey(
        "Course",
        on_delete=models.CASCADE,
        related_name="enrollments",
        verbose_name="Курс"
    )

    enrolled_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата записи")
    started_at = models.DateTimeField(null=True, blank=True, verbose_name="Дата начала обучения")
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name="Дата завершения")

    status = models.CharField(
        max_length=10,
        choices=ENROLLMENT_STATUS,
        default='active',
        verbose_name="Статус записи"
    )

    progress = models.PositiveIntegerField(default=0, verbose_name="Прогресс (%)")
    last_accessed = models.DateTimeField(auto_now=True, verbose_name="Последний доступ")

    class Meta:
        verbose_name = "Запись на курс"
        verbose_name_plural = "Запись на курсы"
        unique_together = ("user", "course")
        ordering = ["-enrolled_at"]

    def __str__(self):
        return f"{self.user} → {self.course} ({self.status})"


class Subscription(models.Model):
    """Класс описывающий модель подписки на обновление курса для пользователя"""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="subscriptions")

    course = models.ForeignKey("Course", on_delete=models.CASCADE, related_name="subscriptions")

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Подписка"
        verbose_name_plural = "Подписки"
        unique_together = ("user", "course")
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user} подписан на {self.course}"
