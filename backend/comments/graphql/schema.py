"""GraphQL schema (Strawberry).

Query:
  - topComments(orderBy, first, after) — cursor-paginated top-level comments.
  - comment(id) — single comment with replies.
  - searchComments(q) — Elasticsearch search.

Mutation:
  - createComment(input) — mirrors POST /api/comments/, enforces CAPTCHA + bleach.
"""
from __future__ import annotations

from base64 import b64decode, b64encode
from datetime import datetime
from typing import Optional

import strawberry
from django.db import transaction

from comments.models import Attachment, Author, Comment
from comments.sanitizer import sanitize, validate_xhtml
from comments.search import search as es_search


@strawberry.type
class AuthorType:
    id: int
    user_name: str
    email: str
    home_page: str


@strawberry.type
class AttachmentType:
    id: int
    kind: str
    original_name: str
    size_bytes: int
    url: str


@strawberry.type
class CommentType:
    id: int
    author: AuthorType
    parent_id: Optional[int]
    text_safe: str
    created_at: datetime
    attachments: list[AttachmentType]
    reply_count: int


@strawberry.type
class CommentEdge:
    node: CommentType
    cursor: str


@strawberry.type
class PageInfo:
    end_cursor: Optional[str]
    has_next_page: bool


@strawberry.type
class CommentConnection:
    edges: list[CommentEdge]
    page_info: PageInfo
    total_count: int


def _encode_cursor(c: Comment) -> str:
    return b64encode(f"{c.created_at.isoformat()}|{c.id}".encode()).decode()


def _decode_cursor(cursor: str) -> tuple[str, int]:
    raw = b64decode(cursor.encode()).decode()
    ts, pk = raw.split("|", 1)
    return ts, int(pk)


def _serialize_comment(c: Comment) -> CommentType:
    return CommentType(
        id=c.id,
        author=AuthorType(
            id=c.author.id,
            user_name=c.author.user_name,
            email=c.author.email,
            home_page=c.author.home_page,
        ),
        parent_id=c.parent_id,
        text_safe=c.text_safe,
        created_at=c.created_at,
        attachments=[
            AttachmentType(
                id=a.id,
                kind=a.kind,
                original_name=a.original_name,
                size_bytes=a.size_bytes,
                url=a.file.url if a.file else "",
            )
            for a in c.attachments.all()
        ],
        reply_count=c.replies.count(),
    )


@strawberry.input
class CreateCommentInput:
    user_name: str
    email: str
    home_page: str = ""
    text: str
    captcha_key: str
    captcha_value: str
    parent_id: Optional[int] = None


@strawberry.type
class Query:
    @strawberry.field
    def top_comments(
        self,
        order_by: str = "-created_at",
        first: int = 25,
        after: Optional[str] = None,
    ) -> CommentConnection:
        allowed = {"created_at", "-created_at", "author__user_name", "-author__user_name",
                   "author__email", "-author__email"}
        if order_by not in allowed:
            order_by = "-created_at"
        qs = Comment.objects.filter(parent__isnull=True).select_related("author").order_by(order_by)
        total = qs.count()
        if after:
            _, pk = _decode_cursor(after)
            qs = qs.filter(id__lt=pk) if order_by == "-created_at" else qs.filter(id__gt=pk)
        rows = list(qs[: first + 1])
        has_next = len(rows) > first
        rows = rows[:first]
        edges = [CommentEdge(node=_serialize_comment(c), cursor=_encode_cursor(c)) for c in rows]
        end = edges[-1].cursor if edges else None
        return CommentConnection(
            edges=edges,
            page_info=PageInfo(end_cursor=end, has_next_page=has_next),
            total_count=total,
        )

    @strawberry.field
    def comment(self, id: int) -> Optional[CommentType]:
        try:
            return _serialize_comment(
                Comment.objects.select_related("author").prefetch_related("attachments").get(pk=id)
            )
        except Comment.DoesNotExist:
            return None

    @strawberry.field
    def search_comments(self, q: str) -> list[CommentType]:
        hits = es_search(q)
        if not hits:
            return []
        ids = [h["id"] for h in hits]
        rows = list(
            Comment.objects.filter(id__in=ids)
            .select_related("author")
            .prefetch_related("attachments")
        )
        return [_serialize_comment(c) for c in rows]


@strawberry.type
class Mutation:
    @strawberry.mutation
    def create_comment(self, input: CreateCommentInput) -> Optional[CommentType]:
        from captcha.models import CaptchaStore

        errs = validate_xhtml(input.text)
        if errs:
            raise ValueError("Invalid XHTML: " + "; ".join(errs))
        try:
            cap = CaptchaStore.objects.get(hashkey=input.captcha_key)
        except CaptchaStore.DoesNotExist as exc:
            raise ValueError("Captcha invalid or expired.") from exc
        if cap.response != input.captcha_value.lower():
            raise ValueError("Captcha mismatch.")
        cap.delete()

        with transaction.atomic():
            author, _ = Author.objects.get_or_create(
                user_name=input.user_name,
                email=input.email,
                defaults={"home_page": input.home_page},
            )
            comment = Comment.objects.create(
                author=author,
                parent_id=input.parent_id,
                text=input.text,
                text_safe=sanitize(input.text),
            )
        return _serialize_comment(comment)


schema = strawberry.Schema(query=Query, mutation=Mutation)
