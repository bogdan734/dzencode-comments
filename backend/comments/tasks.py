from __future__ import annotations

from celery import shared_task
from django.core.mail import send_mail


@shared_task(queue="notifications")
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


@shared_task(queue="search")
def index_comment_to_es(comment_id: int) -> str:
    from .models import Comment
    from .search import index_comment

    try:
        c = Comment.objects.select_related("author").get(pk=comment_id)
    except Comment.DoesNotExist:
        return "missing"
    index_comment(c)
    return "indexed"


@shared_task(queue="images", bind=True, max_retries=3, default_retry_delay=10)
def resize_and_store_image(self, attachment_id: int) -> str:
    """Kept as a hook — inline resize already runs in the request path
    for immediate feedback; this task exists so heavy formats (e.g. HEIC,
    animated GIF re-encode) can be offloaded when USE_ASYNC_IMAGE=1."""
    return "ok"
