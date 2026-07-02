from __future__ import annotations

from captcha.helpers import captcha_image_url
from captcha.models import CaptchaStore
from django.conf import settings
from django.core.cache import cache
from django.db.models import Prefetch, Q
from django_ratelimit.decorators import ratelimit
from django.utils.decorators import method_decorator
from rest_framework import generics, status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Attachment, Comment
from .sanitizer import sanitize, validate_xhtml
from .search import search as es_search
from .serializers import CommentCreateSerializer, CommentSerializer

CACHE_KEY_TOP = "comments:top:v1:{ordering}:{page}"
CACHE_TTL = 30


class CommentListCreateView(generics.ListCreateAPIView):
    parser_classes = (MultiPartParser, FormParser)
    serializer_class = CommentSerializer

    ORDERING_WHITELIST = {
        "created_at",
        "-created_at",
        "author__user_name",
        "-author__user_name",
        "author__email",
        "-author__email",
    }

    def get_queryset(self):
        ordering = self.request.query_params.get("ordering", "-created_at")
        if ordering not in self.ORDERING_WHITELIST:
            ordering = "-created_at"
        return (
            Comment.objects.filter(parent__isnull=True)
            .select_related("author")
            .prefetch_related(
                Prefetch("attachments", queryset=Attachment.objects.all()),
            )
            .order_by(ordering)
        )

    def list(self, request, *args, **kwargs):
        ordering = request.query_params.get("ordering", "-created_at")
        page = request.query_params.get("page", "1")
        cache_key = CACHE_KEY_TOP.format(ordering=ordering, page=page)
        cached = cache.get(cache_key)
        if cached is not None:
            return Response(cached)
        response = super().list(request, *args, **kwargs)
        cache.set(cache_key, response.data, CACHE_TTL)
        return response

    @method_decorator(ratelimit(key="ip", rate=settings.RATE_LIMIT_POST_COMMENT, method="POST", block=True))
    def create(self, request, *args, **kwargs):
        serializer = CommentCreateSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        comment = serializer.save()
        out = CommentSerializer(comment, context={"request": request})
        return Response(out.data, status=status.HTTP_201_CREATED)


class CommentRepliesView(generics.ListAPIView):
    serializer_class = CommentSerializer

    def get_queryset(self):
        parent_id = self.kwargs["pk"]
        return (
            Comment.objects.filter(parent_id=parent_id)
            .select_related("author")
            .prefetch_related("attachments")
            .order_by("created_at")
        )


class CaptchaView(APIView):
    """Returns {key, image_url} for a fresh captcha challenge."""

    def get(self, request):
        key = CaptchaStore.generate_key()
        return Response(
            {
                "key": key,
                "image_url": request.build_absolute_uri(captcha_image_url(key)),
            }
        )


class PreviewView(APIView):
    """Server-side preview: sanitize + validate without persisting."""

    def post(self, request):
        text = request.data.get("text", "")
        errors = validate_xhtml(text)
        return Response({"html": sanitize(text), "errors": errors})


class CommentSearchView(APIView):
    """Elasticsearch-backed search. Falls back to Postgres ILIKE if ES is down."""

    def get(self, request):
        q = request.query_params.get("q", "").strip()
        if not q:
            return Response({"results": []})
        hits = es_search(q)
        if hits:
            return Response({"results": hits, "source": "elasticsearch"})
        rows = list(
            Comment.objects.filter(
                Q(text__icontains=q) | Q(author__user_name__icontains=q)
            )
            .select_related("author")[:25]
            .values("id", "text_safe", "author__user_name", "author__email", "created_at")
        )
        return Response({"results": rows, "source": "database"})
