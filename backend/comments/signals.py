from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.core.cache import cache
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Comment
from .serializers import CommentSerializer
from .tasks import index_comment_to_es, send_notification_email


@receiver(post_save, sender=Comment)
def broadcast_new_comment(sender, instance: Comment, created: bool, **kwargs):
    if not created:
        return

    # Invalidate top-list cache
    cache.delete_pattern("comments:top:v1:*") if hasattr(cache, "delete_pattern") else None

    # Broadcast over WS
    channel_layer = get_channel_layer()
    if channel_layer is None:
        return
    payload = CommentSerializer(instance).data
    async_to_sync(channel_layer.group_send)(
        "comments",
        {"type": "comment.created", "comment": payload},
    )

    # Fire async email notification on reply
    if instance.parent_id is not None:
        send_notification_email.delay(instance.parent_id, instance.id)

    # Async index into Elasticsearch for /api/search/
    index_comment_to_es.delay(instance.id)
