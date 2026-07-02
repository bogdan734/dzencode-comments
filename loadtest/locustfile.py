"""Locust profile matching the Middle+ target: 1M comments, 100k users / 24h.

Reads dominate (~99 %); writes are gated by a fresh CAPTCHA per request, which
mirrors production behaviour — CAPTCHA acquisition doubles the "write" work.
"""
from __future__ import annotations

import random

from locust import HttpUser, between, task


class CommentsUser(HttpUser):
    wait_time = between(0.5, 2.0)

    def on_start(self):
        self.max_page = 1
        r = self.client.get("/api/comments/?page=1")
        if r.status_code == 200:
            try:
                count = r.json().get("count", 0)
                self.max_page = max(1, (count // 25) + 1)
            except Exception:
                pass

    @task(85)
    def list_top(self):
        page = random.randint(1, min(40, self.max_page))
        self.client.get(f"/api/comments/?page={page}", name="/api/comments/?page=X")

    @task(10)
    def view_replies(self):
        cid = random.randint(1, 200)
        self.client.get(
            f"/api/comments/{cid}/replies/",
            name="/api/comments/<id>/replies/",
            catch_response=True,
        )

    @task(4)
    def preview(self):
        self.client.post(
            "/api/preview/",
            json={"text": "<strong>load</strong> <i>test</i>"},
            name="/api/preview/",
        )

    @task(1)
    def create_comment(self):
        cap = self.client.get("/api/captcha/", name="/api/captcha/").json()
        # captcha will not solve, so this exercises the validation path
        with self.client.post(
            "/api/comments/",
            data={
                "user_name": f"user{random.randint(1, 10_000)}",
                "email": f"u{random.randint(1, 10_000)}@x.com",
                "text": "<strong>load</strong>",
                "captcha_key": cap.get("key", ""),
                "captcha_value": "wrong",
            },
            name="/api/comments/ [POST]",
            catch_response=True,
        ) as r:
            if r.status_code in (400, 429):
                r.success()  # expected path under load (captcha or rate-limit)
