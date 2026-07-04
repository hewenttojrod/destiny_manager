"""Celery task wrappers for armor service functions.

Tasks are thin wrappers only — all business logic lives in service.py.
"""

from celery import shared_task

from .service import generate_armor_pieces


@shared_task(
    bind=True,
    max_retries=2,
    default_retry_delay=30,
    name="destiny_manager.generate_armor",
)
def generate_armor_task(self, count: int = 500) -> str:
    """Generate ``count`` random armor pieces."""
    try:
        pieces = generate_armor_pieces(count)
        return f"ok: {len(pieces)} pieces generated"
    except Exception as exc:
        raise self.retry(exc=exc)


@shared_task(
    bind=True,
    max_retries=1,
    default_retry_delay=60,
    name="destiny_manager.server.armor.tasks.purge_deleted_inventory_task",
)
def purge_deleted_inventory_task(self) -> str:
    """Hard-delete soft-deleted inventory items and armor pieces older than 1 day.

    Scheduled via Celery Beat to run daily.
    Only deletes records where is_deleted=True AND deleted_at < 24 hours ago.
    """
    from datetime import datetime, timedelta, timezone

    from .models import armor_piece, inventory_item

    cutoff = datetime.now(timezone.utc) - timedelta(days=1)

    armor_qs = armor_piece.objects.filter(is_deleted=True, deleted_at__lt=cutoff)
    armor_count = armor_qs.count()
    armor_qs.delete()

    inv_qs = inventory_item.objects.filter(is_deleted=True, deleted_at__lt=cutoff)
    inv_count = inv_qs.count()
    inv_qs.delete()

    return f"Purged {armor_count} armor pieces and {inv_count} inventory items"
