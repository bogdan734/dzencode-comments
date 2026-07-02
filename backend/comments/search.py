"""Elasticsearch integration.

Comments are indexed asynchronously by Celery on post_save. Search endpoint
lives at `/api/search/?q=...`. Falls back gracefully to DB LIKE when ES is
unreachable (development / degraded mode).
"""
from __future__ import annotations

from typing import Any

from django.conf import settings
from elasticsearch import Elasticsearch, NotFoundError

INDEX_BODY: dict[str, Any] = {
    "settings": {"number_of_shards": 3, "number_of_replicas": 1},
    "mappings": {
        "properties": {
            "id": {"type": "long"},
            "text": {"type": "text", "analyzer": "standard"},
            "user_name": {"type": "keyword"},
            "email": {"type": "keyword"},
            "parent_id": {"type": "long"},
            "created_at": {"type": "date"},
        }
    },
}

_client: Elasticsearch | None = None


def es() -> Elasticsearch:
    global _client
    if _client is None:
        _client = Elasticsearch(settings.ELASTICSEARCH_URL, request_timeout=3)
    return _client


def ensure_index() -> None:
    client = es()
    try:
        if not client.indices.exists(index=settings.ELASTICSEARCH_INDEX):
            client.indices.create(index=settings.ELASTICSEARCH_INDEX, body=INDEX_BODY)
    except Exception:
        pass


def index_comment(comment) -> None:
    try:
        ensure_index()
        es().index(
            index=settings.ELASTICSEARCH_INDEX,
            id=comment.id,
            document={
                "id": comment.id,
                "text": comment.text_safe,
                "user_name": comment.author.user_name,
                "email": comment.author.email,
                "parent_id": comment.parent_id,
                "created_at": comment.created_at.isoformat(),
            },
        )
    except Exception:
        # search index is best-effort; write path stays fast
        return


def search(query: str, size: int = 25) -> list[dict]:
    try:
        result = es().search(
            index=settings.ELASTICSEARCH_INDEX,
            query={"multi_match": {"query": query, "fields": ["text", "user_name"]}},
            size=size,
        )
        return [h["_source"] for h in result["hits"]["hits"]]
    except NotFoundError:
        return []
    except Exception:
        # fallback: caller may switch to DB LIKE
        return []
