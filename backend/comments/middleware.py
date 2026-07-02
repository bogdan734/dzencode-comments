"""Idempotency-Key middleware — protects mutating endpoints from duplicate submits.

Client sends `Idempotency-Key: <uuid>`. First request runs normally and the
response is cached in Redis under that key for IDEMPOTENCY_TTL_SECONDS.
Subsequent requests with the same key + method + path return the cached response
instead of running the handler again. Handles double-submit + retry storms.
"""
from __future__ import annotations

import hashlib
import json

from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponse

MUTATING = {"POST", "PUT", "PATCH", "DELETE"}


class IdempotencyMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def _key(self, request, idem: str) -> str:
        raw = f"{request.method}:{request.path}:{idem}"
        return "idem:" + hashlib.sha256(raw.encode()).hexdigest()

    def __call__(self, request):
        if request.method not in MUTATING:
            return self.get_response(request)
        idem = request.headers.get("Idempotency-Key")
        if not idem:
            return self.get_response(request)

        key = self._key(request, idem)
        cached = cache.get(key)
        if cached is not None:
            resp = HttpResponse(
                content=cached["body"].encode() if isinstance(cached["body"], str) else cached["body"],
                status=cached["status"],
                content_type=cached.get("content_type", "application/json"),
            )
            resp["X-Idempotent-Replay"] = "1"
            return resp

        response = self.get_response(request)
        if response.status_code < 500:
            try:
                body = response.content.decode("utf-8")
            except UnicodeDecodeError:
                body = response.content
            cache.set(
                key,
                {
                    "body": body,
                    "status": response.status_code,
                    "content_type": response.get("Content-Type", "application/json"),
                },
                settings.IDEMPOTENCY_TTL_SECONDS,
            )
        return response
