from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods

from core.pagination import PAGE_SIZE, paginate
from .forms import AnswerForm, AnswerVoteForm, CorrectAnswerForm, QuestionForm, QuestionVoteForm
from .models import Answer, Question, Tag
from .realtime import connection_token, question_channel
from .tasks import publish_new_answer, send_answer_email


def index(request):
    page = paginate(Question.objects.new().with_user_vote(request.user), request)
    return render(request, "questions/index.html", {"questions": page, "page_obj": page})


def hot(request):
    page = paginate(Question.objects.hot().with_user_vote(request.user), request)
    return render(request, "questions/hot.html", {"questions": page, "page_obj": page})


def tag(request, tag_name):
    tag = get_object_or_404(Tag, name=tag_name)
    page = paginate(Question.objects.by_tag(tag).with_user_vote(request.user), request)
    return render(request, "questions/tag.html", {
        "questions": page, "page_obj": page, "tag_name": tag.name,
    })


@require_GET
def search_questions(request):
    text = request.GET.get("q", "").strip()[:100]
    matches = Question.objects.suggestions(text).values_list("pk", "title")[:8] if len(text) >= 2 else []
    return JsonResponse({"results": [
        {"title": title, "url": reverse("questions:detail", args=[pk])} for pk, title in matches
    ]})


@require_GET
@never_cache
def realtime_token(request):
    if not settings.CENTRIFUGO_TOKEN_SECRET:
        return JsonResponse({"error": "Centrifugo не настроен."}, status=503)
    return JsonResponse({"token": connection_token(request.user)})


def answer_context(request, question):
    page = paginate(Answer.objects.for_question(question).with_user_vote(request.user), request)
    return {"question": question, "answers": page, "page_obj": page}


@require_GET
@never_cache
def answer_fragment(request, question_id):
    question = get_object_or_404(Question, pk=question_id)
    return render(request, "questions/partials/answer_fragment.html", answer_context(request, question))


@require_GET
def answer_link(request, question_id, answer_id):
    answer = get_object_or_404(Answer, question_id=question_id, pk=answer_id)
    newer_count = Answer.objects.filter(question_id=question_id, pk__gt=answer.pk).count()
    url = reverse("questions:detail", args=[question_id])
    return redirect(f"{url}?page={newer_count // PAGE_SIZE + 1}#answer-{answer.pk}")


@require_http_methods(["GET", "POST"])
def question_detail(request, question_id):
    question = get_object_or_404(Question.objects.with_user_vote(request.user), pk=question_id)
    if request.method == "POST" and not request.user.is_authenticated:
        return redirect_to_login(request.get_full_path())
    form = AnswerForm(request.POST if request.method == "POST" else None, user=request.user, question=question)
    if request.method == "POST" and form.is_valid():
        answer = form.save()
        answer_path = answer.get_absolute_url()
        answer_url = request.build_absolute_uri(answer_path)
        transaction.on_commit(
            lambda: send_answer_email.delay(answer.pk, answer_url),
            robust=True,
        )
        if settings.CENTRIFUGO_API_KEY:
            transaction.on_commit(lambda: publish_new_answer.delay(question.pk, answer.pk), robust=True)
        return redirect(answer_path)
    context = answer_context(request, question)
    context["form"] = form
    if settings.CENTRIFUGO_TOKEN_SECRET:
        context["realtime_url"] = settings.CENTRIFUGO_WS_URL
        context["realtime_channel"] = question_channel(question.pk)
    return render(request, "questions/question.html", context)


@login_required
@require_http_methods(["GET", "POST"])
def ask(request):
    form = QuestionForm(request.POST if request.method == "POST" else None, user=request.user)
    if request.method == "POST" and form.is_valid():
        return redirect(form.save())
    return render(request, "questions/ask.html", {"form": form})


def _ajax_form_response(request, form_class):
    if request.method != "POST":
        response = JsonResponse({"error": "Разрешён только POST."}, status=405)
        response["Allow"] = "POST"
        return response
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Войдите, чтобы выполнить действие.", "login_url": reverse("core:login")}, status=401)
    form = form_class(request.POST, user=request.user)
    if form.is_valid():
        try:
            return JsonResponse(form.save())
        except ValidationError as error:
            form.add_error(None, error)
    codes = {error.code for errors in form.errors.as_data().values() for error in errors}
    status = 403 if "forbidden" in codes else 404 if "not_found" in codes else 409 if "duplicate" in codes else 400
    return JsonResponse({"errors": form.errors.get_json_data()}, status=status)


def question_vote(request):
    return _ajax_form_response(request, QuestionVoteForm)


def answer_vote(request):
    return _ajax_form_response(request, AnswerVoteForm)


def correct_answer(request):
    return _ajax_form_response(request, CorrectAnswerForm)
