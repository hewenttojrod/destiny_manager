"""BungIO manifest service functions.

Business logic for BungIO manifest operations. Called by Celery tasks
and API endpoints. Operates on the separate SQLite manifest store.
"""
import logging

from bungio.models import DestinyInventoryItemDefinition

from .client import get_bungio_client, init_bungio_client

_log = logging.getLogger(__name__)


async def _ensure_manifest_schema() -> None:
    """Ensure the BungIO manifest DB schema is initialized.

    BungIO has a bug where download() calls _check_for_updates() directly
    without first calling _synchronise_with_db(), so the version table
    doesn't exist on a fresh database.
    """
    client = get_bungio_client()
    await init_bungio_client(client)


async def sync_bungio_manifest() -> str:
    """Sync BungIO's separate SQLite manifest store.

    Downloads the latest manifest data into the BungIO SQLite DB,
    independent of the PostgreSQL manifest table.

    Returns:
        Summary string with item count.
    """
    client = get_bungio_client()
    _log.info("Syncing BungIO manifest to separate SQLite store")

    await _ensure_manifest_schema()
    await client.manifest.download(DestinyInventoryItemDefinition)
    items = await client.manifest.fetch_all(DestinyInventoryItemDefinition)

    _log.info("BungIO manifest sync complete: %d items", len(items))
    return f"Synced {len(items)} items to BungIO SQLite store"


async def get_bungio_manifest_version() -> str:
    """Get the current BungIO manifest version.

    Returns:
        The manifest version string.
    """
    client = get_bungio_client()
    manifest = await client.api.get_destiny_manifest()
    return str(manifest.version)
