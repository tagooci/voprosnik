from django.conf import settings
from django.contrib.postgres.indexes import GinIndex
from django.db import models
from django.urls import reverse
from django.utils import timezone

from .managers import AnswerManager, QuestionManager
from .search import question_search_vector


class Tag(models.Model):
    name = models.CharField("Название", max_length=100, unique=True)

    class Meta:
        verbose_name = "Тег"
        verbose_name_plural = "Теги"

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("questions:tag", kwargs={"tag_name": self.name})


class Question(models.Model):
    objects = QuestionManager()

    title = models.CharField("Заголовок", max_length=255)
    text = models.TextField("Текст")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="questions",
        verbose_name="Автор",
    )
    tags = models.ManyToManyField(
        Tag, related_name="questions", verbose_name="Теги", blank=True
    )
    rating = models.IntegerField("Рейтинг", default=0)
    created_at = models.DateTimeField("Создано", default=timezone.now, editable=False, null=True, db_index=True)

    class Meta:
        verbose_name = "Вопрос"
        verbose_name_plural = "Вопросы"
        ordering = ["-id"]
        indexes = [GinIndex(question_search_vector(), name="question_search_gin")]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("questions:detail", kwargs={"question_id": self.pk})


class Answer(models.Model):
    objects = AnswerManager()

    text = models.TextField("Текст")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="answers",
        verbose_name="Автор",
    )
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name="answers",
        verbose_name="Вопрос",
    )
    rating = models.IntegerField("Рейтинг", default=0)
    created_at = models.DateTimeField("Создано", default=timezone.now, editable=False, null=True, db_index=True)

    is_correct = models.BooleanField("Правильный ответ", default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["question"], condition=models.Q(is_correct=True),
                                    name="one_correct_answer_per_question"),
        ]
        verbose_name = "Ответ"
        verbose_name_plural = "Ответы"
        ordering = ["id"]

    def __str__(self):
        return self.text[:80]

    def get_absolute_url(self):
        return reverse("questions:answer_link", kwargs={"question_id": self.question_id, "answer_id": self.pk})


class QuestionLike(models.Model):
    value = models.SmallIntegerField("Оценка", choices=[(1, "Лайк"), (-1, "Дизлайк")], default=1)

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="question_likes",
        verbose_name="Пользователь",
    )
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name="likes",
        verbose_name="Вопрос",
    )

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(value__in=[-1, 1]), name="question_vote_value_valid")]
        verbose_name = "Лайк вопроса"
        verbose_name_plural = "Лайки вопросов"
        unique_together = [("user", "question")]

    def __str__(self):
        return f"Лайк пользователя {self.user_id} к вопросу {self.question_id}"


class AnswerLike(models.Model):
    value = models.SmallIntegerField("Оценка", choices=[(1, "Лайк"), (-1, "Дизлайк")], default=1)

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="answer_likes",
        verbose_name="Пользователь",
    )
    answer = models.ForeignKey(
        Answer,
        on_delete=models.CASCADE,
        related_name="likes",
        verbose_name="Ответ",
    )

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(value__in=[-1, 1]), name="answer_vote_value_valid")]
        verbose_name = "Лайк ответа"
        verbose_name_plural = "Лайки ответов"
        unique_together = [("user", "answer")]

    def __str__(self):
        return f"Лайк пользователя {self.user_id} к ответу {self.answer_id}"
