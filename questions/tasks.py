from celery import shared_task
from django.core.mail import EmailMessage

from .models import Answer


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
