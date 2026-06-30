import pytest
from captcha.models import CaptchaStore
from django.urls import reverse
from rest_framework.test import APIClient


@pytest.fixture
def client():
    return APIClient()


def _fresh_captcha():
    key = CaptchaStore.generate_key()
    store = CaptchaStore.objects.get(hashkey=key)
    return key, store.response


@pytest.mark.django_db
def test_create_root_comment(client, settings):
    settings.CELERY_TASK_ALWAYS_EAGER = True
    key, val = _fresh_captcha()
    resp = client.post(
        reverse("comments-list"),
        {
            "user_name": "Anonym",
            "email": "a@a.com",
            "home_page": "",
            "text": "<strong>hi</strong>",
            "captcha_key": key,
            "captcha_value": val,
        },
        format="multipart",
    )
    assert resp.status_code == 201, resp.content
    assert resp.json()["text_safe"] == "<strong>hi</strong>"


@pytest.mark.django_db
def test_lifo_default_order(client):
    from comments.models import Author, Comment

    a = Author.objects.create(user_name="u1", email="u1@e.com")
    c1 = Comment.objects.create(author=a, text="1", text_safe="1")
    c2 = Comment.objects.create(author=a, text="2", text_safe="2")
    resp = client.get(reverse("comments-list"))
    ids = [c["id"] for c in resp.json()["results"]]
    assert ids[0] == c2.id and ids[1] == c1.id


@pytest.mark.django_db
def test_xss_rejected_unclosed_tag(client):
    key, val = _fresh_captcha()
    resp = client.post(
        reverse("comments-list"),
        {
            "user_name": "u",
            "email": "x@x.com",
            "text": "<strong>oops",
            "captcha_key": key,
            "captcha_value": val,
        },
        format="multipart",
    )
    assert resp.status_code == 400
    assert "text" in resp.json()
