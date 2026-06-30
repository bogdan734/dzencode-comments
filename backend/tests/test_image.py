from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from comments.validators import normalize_image


def _make_image(w: int, h: int, fmt: str = "PNG") -> SimpleUploadedFile:
    buf = BytesIO()
    Image.new("RGB", (w, h), "red").save(buf, format=fmt)
    buf.seek(0)
    return SimpleUploadedFile("x.png" if fmt == "PNG" else "x.jpg", buf.read(), "image/png")


def test_resize_large():
    up = _make_image(800, 600)
    norm = normalize_image(up)
    out = Image.open(BytesIO(norm.read()))
    assert out.width <= 320 and out.height <= 240


def test_keep_small():
    up = _make_image(100, 80)
    norm = normalize_image(up)
    out = Image.open(BytesIO(norm.read()))
    assert out.width == 100 and out.height == 80
