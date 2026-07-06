"""Seed the DB with demo comments (pagination + sorting need 26+ rows).

Run:
    docker compose exec web python manage.py shell < scripts/seed.py
"""
from __future__ import annotations

import random

from comments.models import Author, Comment
from comments.sanitizer import sanitize

NAMES = [
    ("Anonym", "anonym@example.com"),
    ("Rum_8", "rum8@example.com"),
    ("Katya", "katya@example.com"),
    ("Bohdan", "bohdan@example.com"),
    ("Igor", "igor@example.com"),
    ("Anna", "anna@example.com"),
    ("Maks", "maks@example.com"),
    ("Yulia", "yulia@example.com"),
]

TEXTS = [
    "<strong>Very</strong> interesting topic — thanks for opening it.",
    "I disagree with the previous point. See <a href=\"https://example.com\" title=\"docs\">the docs</a>.",
    "Here is a snippet: <code>SELECT * FROM comments</code>",
    "Just <i>fantastic</i> read.",
    "<strong>Question:</strong> does this handle nested replies?",
    "Try <code>docker compose ps</code> to see all services.",
    "Adding a link: <a href=\"https://dzencode.com\" title=\"dZENcode\">the site</a>.",
    "Great point. <strong>Fully</strong> agree.",
    "Not sure this scales — see <a href=\"https://example.com/scale\" title=\"scale\">this article</a>.",
    "<code>SELECT count(*) FROM comments_comment</code> returns big numbers already.",
]

Author.objects.all().delete()
Comment.objects.all().delete()

authors = []
for user_name, email in NAMES:
    a, _ = Author.objects.get_or_create(user_name=user_name, email=email)
    authors.append(a)

roots = []
for i in range(30):
    text = random.choice(TEXTS)
    c = Comment.objects.create(
        author=random.choice(authors),
        text=text,
        text_safe=sanitize(text),
    )
    roots.append(c)

for parent in roots[:8]:
    for _ in range(random.randint(1, 3)):
        text = random.choice(TEXTS)
        reply = Comment.objects.create(
            author=random.choice(authors),
            parent=parent,
            text=text,
            text_safe=sanitize(text),
        )
        if random.random() < 0.4:
            text2 = random.choice(TEXTS)
            Comment.objects.create(
                author=random.choice(authors),
                parent=reply,
                text=text2,
                text_safe=sanitize(text2),
            )

print(f"seeded: authors={Author.objects.count()} comments={Comment.objects.count()}")
