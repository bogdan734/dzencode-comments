from __future__ import annotations

from io import BytesIO

from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import UploadedFile
from PIL import Image

IMAGE_MAX_W = 320
IMAGE_MAX_H = 240
IMAGE_FORMATS = {"JPEG", "PNG", "GIF"}
TEXT_MAX_BYTES = 100 * 1024


def normalize_image(upload: UploadedFile) -> ContentFile:
    try:
        img = Image.open(upload)
        img.verify()
    except Exception as exc:  # noqa: BLE001
        raise ValidationError(f"Invalid image: {exc}") from exc

    upload.seek(0)
    img = Image.open(upload)
    if img.format not in IMAGE_FORMATS:
        raise ValidationError(f"Unsupported image format: {img.format}. Allowed: JPG, GIF, PNG.")

    out_format = img.format
    if img.width > IMAGE_MAX_W or img.height > IMAGE_MAX_H:
        img.thumbnail((IMAGE_MAX_W, IMAGE_MAX_H), Image.LANCZOS)

    buf = BytesIO()
    save_kwargs: dict = {}
    if out_format == "JPEG":
        save_kwargs["quality"] = 88
        if img.mode != "RGB":
            img = img.convert("RGB")
    img.save(buf, format=out_format, **save_kwargs)
    buf.seek(0)
    return ContentFile(buf.read(), name=upload.name)


def validate_text_file(upload: UploadedFile) -> None:
    if upload.size > TEXT_MAX_BYTES:
        raise ValidationError(
            f"Text file too large: {upload.size} bytes (max {TEXT_MAX_BYTES})."
        )
    name = (upload.name or "").lower()
    if not name.endswith(".txt"):
        raise ValidationError("Only .txt files are accepted.")
