from comments.sanitizer import sanitize, validate_xhtml


def test_strips_script_tag():
    out = sanitize('<script>alert(1)</script><strong>ok</strong>')
    assert "<script>" not in out
    assert "<strong>ok</strong>" in out


def test_keeps_allowed_link():
    out = sanitize('<a href="https://example.com" title="t">x</a>')
    assert 'href="https://example.com"' in out
    assert 'title="t"' in out


def test_strips_javascript_href():
    out = sanitize('<a href="javascript:alert(1)">x</a>')
    assert "javascript:" not in out


def test_xhtml_unclosed_tag_detected():
    errs = validate_xhtml("<strong>hello")
    assert errs


def test_xhtml_disallowed_tag():
    errs = validate_xhtml("<div>x</div>")
    assert errs


def test_xhtml_valid():
    assert validate_xhtml("<strong>ok</strong> and <i>x</i>") == []
