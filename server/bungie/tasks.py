"""Celery task wrappers for Bungie API operations.

Tasks are thin wrappers only — all business logic lives in service.py.
Async-in-Celery pattern: see bungio-async-pattern.md.
"""
from celery import shared_task


@shared_task(
    bind=True, max_retries=3, default_retry_delay=60,
    name="destiny_manager.bungio_sync_manifest",
)
def bungio_sync_manifest_task(self) -> str:
    """Sync BungIO's separate SQLite manifest store.

    This task is independent of the existing ingest_manifest_task
    which manages the PostgreSQL manifest table.
    """
    # Lazy imports inside task body to avoid circular imports at module load time
    import asyncio

    from .manifest_service import sync_bungio_manifest

    try:
        return asyncio.run(sync_bungio_manifest())
    except Exception as exc:
        raise self.retry(exc=exc)


@shared_task(
    bind=True, max_retries=2, default_retry_delay=30,
    name="destiny_manager.bungio_manifest_version",
)
def bungio_manifest_version_task(self) -> str:
    """Get the current BungIO manifest version."""
    # Lazy imports inside task body to avoid circular imports at module load time
    import asyncio

    from .manifest_service import get_bungio_manifest_version

    try:
        return asyncio.run(get_bungio_manifest_version())
    except Exception as exc:
        raise self.retry(exc=exc)
