from django.contrib import admin

from .models import Attachment, Author, Comment


@admin.register(Author)
class AuthorAdmin(admin.ModelAdmin):
    list_display = ("user_name", "email", "home_page")
    search_fields = ("user_name", "email")


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ("id", "author", "parent_id", "created_at")
    list_filter = ("created_at",)
    search_fields = ("text", "author__user_name", "author__email")


@admin.register(Attachment)
class AttachmentAdmin(admin.ModelAdmin):
    list_display = ("id", "comment_id", "kind", "original_name", "size_bytes")
