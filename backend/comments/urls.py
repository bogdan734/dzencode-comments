from django.urls import path

from .views import (
    CaptchaView,
    CommentListCreateView,
    CommentRepliesView,
    CommentSearchView,
    PreviewView,
)

urlpatterns = [
    path("comments/", CommentListCreateView.as_view(), name="comments-list"),
    path("comments/<int:pk>/replies/", CommentRepliesView.as_view(), name="comments-replies"),
    path("captcha/", CaptchaView.as_view(), name="captcha-new"),
    path("preview/", PreviewView.as_view(), name="preview"),
    path("search/", CommentSearchView.as_view(), name="comments-search"),
]
