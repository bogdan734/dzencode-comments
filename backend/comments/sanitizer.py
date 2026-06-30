from __future__ import annotations

import re

import bleach
from html.parser import HTMLParser

ALLOWED_TAGS = {"a", "code", "i", "strong"}
ALLOWED_ATTRS = {"a": ["href", "title"]}
ALLOWED_PROTOCOLS = ["http", "https", "mailto"]


def sanitize(html: str) -> str:
    return bleach.clean(
        html,
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRS,
        protocols=ALLOWED_PROTOCOLS,
        strip=False,
    )


class _XHTMLChecker(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[str] = []
        self.errors: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag not in ALLOWED_TAGS:
            self.errors.append(f"Disallowed tag <{tag}>")
            return
        self.stack.append(tag)

    def handle_endtag(self, tag):
        if not self.stack:
            self.errors.append(f"Unexpected closing </{tag}>")
            return
        last = self.stack.pop()
        if last != tag:
            self.errors.append(f"Tag mismatch: opened <{last}>, closed </{tag}>")

    def handle_startendtag(self, tag, attrs):
        if tag not in ALLOWED_TAGS:
            self.errors.append(f"Disallowed tag <{tag}/>")


_DISALLOWED_TAG_RX = re.compile(r"<\s*([a-zA-Z][a-zA-Z0-9]*)\b")


def validate_xhtml(html: str) -> list[str]:
    """Return list of error strings; empty list = valid XHTML subset."""
    seen = set(m.group(1).lower() for m in _DISALLOWED_TAG_RX.finditer(html))
    bad = seen - ALLOWED_TAGS
    errors: list[str] = []
    if bad:
        errors.append(f"Disallowed tags: {', '.join(sorted(bad))}")

    checker = _XHTMLChecker()
    try:
        checker.feed(html)
        checker.close()
    except Exception as exc:  # noqa: BLE001
        errors.append(f"Parse error: {exc}")

    if checker.stack:
        errors.append(f"Unclosed tags: {', '.join(checker.stack)}")
    errors.extend(checker.errors)
    return errors
