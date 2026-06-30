from __future__ import annotations

from captcha.models import CaptchaStore
from django.db import transaction
from rest_framework import serializers

from .models import Attachment, Author, Comment
from .sanitizer import sanitize, validate_xhtml
from .validators import normalize_image, validate_text_file


class AttachmentSerializer(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()

    class Meta:
        model = Attachment
        fields = ("id", "kind", "original_name", "size_bytes", "url")

    def get_url(self, obj: Attachment) -> str:
        request = self.context.get("request")
        url = obj.file.url
        return request.build_absolute_uri(url) if request else url


class AuthorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Author
        fields = ("id", "user_name", "email", "home_page")


class CommentSerializer(serializers.ModelSerializer):
    author = AuthorSerializer(read_only=True)
    attachments = AttachmentSerializer(many=True, read_only=True)
    reply_count = serializers.IntegerField(source="replies.count", read_only=True)

    class Meta:
        model = Comment
        fields = (
            "id",
            "author",
            "parent",
            "text_safe",
            "created_at",
            "attachments",
            "reply_count",
        )


class CaptchaField(serializers.Field):
    def to_internal_value(self, data):
        return data

    def to_representation(self, value):
        return value


class CommentCreateSerializer(serializers.Serializer):
    user_name = serializers.RegexField(r"^[A-Za-z0-9]+$", max_length=64)
    email = serializers.EmailField()
    home_page = serializers.URLField(required=False, allow_blank=True, default="")
    text = serializers.CharField(max_length=8000)
    parent = serializers.PrimaryKeyRelatedField(
        queryset=Comment.objects.all(), required=False, allow_null=True
    )
    captcha_key = serializers.CharField()
    captcha_value = serializers.CharField()
    image = serializers.ImageField(required=False, allow_null=True)
    text_file = serializers.FileField(required=False, allow_null=True)

    def validate(self, attrs):
        errors = validate_xhtml(attrs["text"])
        if errors:
            raise serializers.ValidationError({"text": errors})
        try:
            captcha = CaptchaStore.objects.get(hashkey=attrs["captcha_key"])
        except CaptchaStore.DoesNotExist as exc:
            raise serializers.ValidationError({"captcha": "Captcha expired or invalid."}) from exc
        if captcha.response != attrs["captcha_value"].lower():
            raise serializers.ValidationError({"captcha": "Captcha does not match."})
        captcha.delete()
        return attrs

    def validate_text_file(self, upload):
        if upload is not None:
            validate_text_file(upload)
        return upload

    @transaction.atomic
    def create(self, validated):
        author, _ = Author.objects.get_or_create(
            user_name=validated["user_name"],
            email=validated["email"],
            defaults={"home_page": validated.get("home_page", "") or ""},
        )
        text_safe = sanitize(validated["text"])
        comment = Comment.objects.create(
            author=author,
            parent=validated.get("parent"),
            text=validated["text"],
            text_safe=text_safe,
        )
        image = validated.get("image")
        if image:
            normalized = normalize_image(image)
            Attachment.objects.create(
                comment=comment,
                kind=Attachment.KIND_IMAGE,
                file=normalized,
                original_name=image.name,
                size_bytes=normalized.size,
            )
        text_file = validated.get("text_file")
        if text_file:
            Attachment.objects.create(
                comment=comment,
                kind=Attachment.KIND_TEXT,
                file=text_file,
                original_name=text_file.name,
                size_bytes=text_file.size,
            )
        return comment
