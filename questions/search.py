import re

from django.contrib.postgres.search import Lexeme, SearchQuery, SearchVector

SEARCH_CONFIG = "russian"


def question_search_vector():
    return SearchVector("title", "text", config=SEARCH_CONFIG)


def question_search_query(text):
    words = re.findall(r"[^\W_]+", text)
    if not words:
        return None

    whole_words = SearchQuery(text, config=SEARCH_CONFIG)
    last_prefix = SearchQuery(Lexeme(words[-1], prefix=True), config=SEARCH_CONFIG)
    if len(words) > 1:
        last_prefix = SearchQuery(" ".join(words[:-1]), config=SEARCH_CONFIG) & last_prefix
    return whole_words | last_prefix
