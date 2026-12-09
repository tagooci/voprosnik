from datetime import timedelta

from dateutil.relativedelta import relativedelta
from django.contrib.auth import get_user_model
from django.db.models import Count, Max
from django.urls import reverse
from django.utils import timezone

from .models import Answer, Question, Tag

POPULAR_TAGS_KEY = "sidebar:popular_tags"
BEST_MEMBERS_KEY = "sidebar:best_members"
SIDEBAR_LIMIT = 10


def calculate_popular_tags():
    now = timezone.now()
    since = now - relativedelta(months=3)
    tags = (
        Tag.objects.filter(questions__created_at__range=(since, now))
        .annotate(question_count=Count("questions"))
        .order_by("-question_count", "name")
        .values_list("name", flat=True)[:SIDEBAR_LIMIT]
    )
    return [{"name": name, "url": reverse("questions:tag", kwargs={"tag_name": name})} for name in tags]


def calculate_best_members():
    now = timezone.now()
    since = now - timedelta(days=7)
    best_ratings = {}

    # Объединяем по десять кандидатов из каждой таблицы.
    for model in (Question, Answer):
        candidates = (
            model.objects.filter(created_at__range=(since, now))
            .values("author_id")
            .annotate(best_rating=Max("rating"))
            .order_by("-best_rating", "author_id")
            .values_list("author_id", "best_rating")[:SIDEBAR_LIMIT]
        )
        for author_id, rating in candidates:
            best_ratings[author_id] = max(rating, best_ratings.get(author_id, rating))

    author_ids = sorted(best_ratings, key=lambda author_id: (-best_ratings[author_id], author_id))[:SIDEBAR_LIMIT]
    authors = get_user_model().objects.in_bulk(author_ids)
    return [authors[pk].get_full_name() or authors[pk].get_username() for pk in author_ids if pk in authors]
