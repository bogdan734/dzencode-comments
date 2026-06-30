from django.core.validators import RegexValidator
from django.db import models

USERNAME_RX = RegexValidator(r"^[A-Za-z0-9]+$", "Only latin letters and digits allowed.")


class Author(models.Model):
    user_name = models.CharField(max_length=64, validators=[USERNAME_RX])
    email = models.EmailField()
    home_page = models.URLField(blank=True, default="")

    class Meta:
        indexes = [
            models.Index(fields=["user_name"]),
            models.Index(fields=["email"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["user_name", "email"], name="uniq_author_user_email"
            )
        ]

    def __str__(self) -> str:
        return f"{self.user_name} <{self.email}>"


class Comment(models.Model):
    author = models.ForeignKey(Author, on_delete=models.CASCADE, related_name="comments")
    parent = models.ForeignKey(
        "self", on_delete=models.CASCADE, related_name="replies", null=True, blank=True
    )
    text = models.TextField()
    text_safe = models.TextField(help_text="Sanitized HTML (bleach-cleaned).")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["-created_at"]),
            models.Index(fields=["parent"]),
        ]

    @property
    def is_root(self) -> bool:
        return self.parent_id is None


def attachment_upload_to(instance: "Attachment", filename: str) -> str:
    return f"attachments/{instance.comment_id}/{filename}"


class Attachment(models.Model):
    KIND_IMAGE = "image"
    KIND_TEXT = "text"
    KIND_CHOICES = ((KIND_IMAGE, "Image"), (KIND_TEXT, "Text"))

    comment = models.ForeignKey(Comment, on_delete=models.CASCADE, related_name="attachments")
    kind = models.CharField(max_length=10, choices=KIND_CHOICES)
    file = models.FileField(upload_to=attachment_upload_to)
    original_name = models.CharField(max_length=255)
    size_bytes = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["comment"])]
