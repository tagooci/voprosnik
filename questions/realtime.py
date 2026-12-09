import json
from datetime import timedelta
from urllib.request import Request, urlopen

import jwt
from django.conf import settings
from django.utils import timezone


def question_channel(question_id):
    return f"questions:{question_id}"


def connection_token(user):
    return jwt.encode(
        {"sub": str(user.pk) if user.is_authenticated else "", "exp": timezone.now() + timedelta(hours=1)},
        settings.CENTRIFUGO_TOKEN_SECRET,
        algorithm="HS256",
    )


def publish_answer(question_id, answer_id):
    request = Request(
        settings.CENTRIFUGO_API_URL,
        data=json.dumps({"channel": question_channel(question_id), "data": {"answer_id": answer_id}}).encode(),
        headers={"Content-Type": "application/json", "X-API-Key": settings.CENTRIFUGO_API_KEY},
        method="POST",
    )
    with urlopen(request, timeout=5) as response:
        result = json.load(response)
    if "error" in result:
        raise RuntimeError(f"Centrifugo: {result['error']}")
