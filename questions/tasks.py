from celery import shared_task
from django.core.cache import cache
from django.core.mail import EmailMessage

from .models import Answer
from .realtime import publish_answer
from .sidebar import BEST_MEMBERS_KEY, POPULAR_TAGS_KEY, calculate_best_members, calculate_popular_tags


@shared_task(ignore_result=True)
def refresh_popular_tags():
    cache.set(POPULAR_TAGS_KEY, calculate_popular_tags())


@shared_task(ignore_result=True)
def refresh_best_members():
    cache.set(BEST_MEMBERS_KEY, calculate_best_members())


@shared_task(ignore_result=True)
def publish_new_answer(question_id, answer_id):
    publish_answer(question_id, answer_id)


@shared_task(ignore_result=True)
def send_answer_email(answer_id, answer_url):
    answer = Answer.objects.select_related("question__author").filter(pk=answer_id).first()
    if answer is None:
        return

    question = answer.question
    recipient = question.author.email
    if not recipient:
        return

    EmailMessage(
        subject="Новый ответ на ваш вопрос",
        body=f'На вопрос «{question.title}» появился новый ответ.\n\n{answer_url}',
        to=[recipient],
    ).send()
