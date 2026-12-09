from django.core.cache import cache

from .sidebar import BEST_MEMBERS_KEY, POPULAR_TAGS_KEY, calculate_best_members, calculate_popular_tags


def sidebar(request):
    return {
        "sidebar_tags": cache.get_or_set(POPULAR_TAGS_KEY, calculate_popular_tags),
        "sidebar_members": cache.get_or_set(BEST_MEMBERS_KEY, calculate_best_members),
    }
