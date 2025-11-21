from django.db import models
from config import settings


class Test(models.Model):
    """Класс описывающий модель теста, привязанного к материалу"""

    material = models.OneToOneField(
        'lms.Material',
        on_delete=models.CASCADE,
        related_name='test_material',
        verbose_name='Материал'
    )

    title = models.CharField(
        max_length=255,
        verbose_name='Название теста',
        help_text='Введите название теста'
    )

    description = models.TextField(
        blank=True,
        null=True,
        verbose_name='Описание теста',
        help_text='Введите описание теста (необязательно)'
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name='Активен',
        help_text='Доступен ли тест для прохождения'
    )

    passing_score = models.PositiveIntegerField(
        default=80,
        verbose_name='Проходной балл (%)',
        help_text='Минимальный процент для успешного прохождения'
    )

    time_limit = models.PositiveIntegerField(
        default=0,
        verbose_name='Ограничение по времени (минуты)',
        help_text='0 - без ограничения времени'
    )

    max_attempts = models.PositiveIntegerField(
        default=1,
        verbose_name='Максимум попыток',
        help_text='0 - неограниченное количество попыток'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Тест'
        verbose_name_plural = 'Тесты'
        ordering = ['created_at']

    def __str__(self):
        return f"{self.title} - {self.material.lesson.title}"

    @property
    def owner(self):
        """Владелец теста (наследуется от материала)"""
        return self.material.lesson.owner

    @property
    def questions_count(self):
        return self.questions.count()


class Question(models.Model):
    """Класс описывающий модель вопроса теста"""

    QUESTION_TYPES = [
        ('single', 'Один правильный ответ'),
        ('multiple', 'Несколько правильных ответов'),
        ('text', 'Текстовый ответ'),
    ]

    test = models.ForeignKey(
        Test,
        on_delete=models.CASCADE,
        related_name='questions',
        verbose_name='Тест'
    )

    text = models.TextField(
        verbose_name='Текст вопроса',
        help_text='Введите текст вопроса'
    )

    question_type = models.CharField(
        max_length=10,
        choices=QUESTION_TYPES,
        default='single',
        verbose_name='Тип вопроса'
    )

    order = models.PositiveIntegerField(
        default=0,
        verbose_name='Сортировка',
        help_text='Сортировка отображения в тесте'
    )

    points = models.PositiveIntegerField(
        default=1,
        verbose_name='Баллы за вопрос'
    )

    explanation = models.TextField(
        blank=True,
        null=True,
        verbose_name='Объяснение',
        help_text='Пояснение к вопросу (показывается после ответа)'
    )

    class Meta:
        verbose_name = 'Вопрос'
        verbose_name_plural = 'Вопросы'
        ordering = ['order', 'id']

    def __str__(self):
        return f"{self.text[:50]}..."


class Answer(models.Model):
    """Класс описывающий модель ответа на вопрос"""

    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name='answers',
        verbose_name='Вопрос'
    )

    text = models.CharField(
        max_length=500,
        verbose_name='Текст ответа',
        help_text='Введите текст ответа'
    )

    is_correct = models.BooleanField(
        default=False,
        verbose_name='Правильный ответ'
    )

    order = models.PositiveIntegerField(
        default=0,
        verbose_name='Сортировка'
    )

    class Meta:
        verbose_name = 'Ответ'
        verbose_name_plural = 'Ответы'
        ordering = ['order', 'id']

    def __str__(self):
        return f"{self.text[:50]}..."


class TestAttempt(models.Model):
    """Класс описывающий модель попытки прохождения теста студентом"""

    ATTEMPT_STATUS = [
        ('in_progress', 'В процессе'),
        ('completed', 'Завершена'),
        ('expired', 'Просрочена'),
    ]

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='test_attempts',
        verbose_name='Студент'
    )

    test = models.ForeignKey(
        Test,
        on_delete=models.CASCADE,
        related_name='attempts',
        verbose_name='Тест'
    )

    started_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Время начала'
    )

    completed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Время завершения'
    )

    status = models.CharField(
        max_length=15,
        choices=ATTEMPT_STATUS,
        default='in_progress',
        verbose_name='Статус попытки'
    )

    score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        verbose_name='Результат (%)'
    )

    is_passed = models.BooleanField(
        default=False,
        verbose_name='Тест пройден'
    )

    current_question = models.ForeignKey(
        Question,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='Текущий вопрос'
    )

    class Meta:
        verbose_name = 'Попытка теста'
        verbose_name_plural = 'Попытки тестов'
        ordering = ['-started_at']
        unique_together = ['student', 'test']

    def __str__(self):
        return f"{self.student} - {self.test}"


class StudentAnswer(models.Model):
    """Класс описывающий модель ответа студента на вопрос"""

    attempt = models.ForeignKey(
        TestAttempt,
        on_delete=models.CASCADE,
        related_name='student_answers',
        verbose_name='Попытка'
    )

    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        verbose_name='Вопрос'
    )

    selected_answers = models.ManyToManyField(
        Answer,
        blank=True,
        verbose_name='Выбранные ответы'
    )

    text_answer = models.TextField(
        blank=True,
        null=True,
        verbose_name='Текстовый ответ'
    )

    is_correct = models.BooleanField(
        default=False,
        verbose_name='Ответ правильный'
    )

    answered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Ответ студента'
        verbose_name_plural = 'Ответы студентов'
        ordering = ['answered_at']

    def __str__(self):
        return f"{self.attempt.student} - {self.question.text[:30]}..."
