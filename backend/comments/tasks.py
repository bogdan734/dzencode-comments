from __future__ import annotations

from celery import shared_task
from django.core.mail import send_mail


@shared_task
def send_notification_email(parent_comment_id: int, new_comment_id: int) -> str:
    from .models import Comment

    try:
        parent = Comment.objects.select_related("author").get(pk=parent_comment_id)
    except Comment.DoesNotExist:
        return "parent missing"

    send_mail(
        subject="New reply to your comment",
        message=f"Comment #{parent.id} got a new reply (#{new_comment_id}).",
        from_email="no-reply@dzencode-test.local",
        recipient_list=[parent.author.email],
        fail_silently=True,
    )
    return "ok"
