"""Celery task wrappers for manifest service functions.

Tasks are thin wrappers only — all business logic lives in service.py.
"""

from celery import shared_task

from .service import ingest_manifest


@shared_task(bind=True, max_retries=2, default_retry_delay=30, name="destiny_manager.ingest_manifest")
def ingest_manifest_task(self) -> str:
    """Download and ingest the full Bungie Destiny 2 manifest into the database."""
    try:
        return ingest_manifest()
    except Exception as exc:
        raise self.retry(exc=exc)
