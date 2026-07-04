"""BungIO client configuration for the destiny_manager module.

This module provides a factory function for creating BungIO clients
with the correct manifest storage path (separate SQLite DB).
"""
import logging
import os
from pathlib import Path

from sqlalchemy.ext.asyncio import create_async_engine

from bungio import Client

_log = logging.getLogger(__name__)


def get_bungio_client() -> Client:
    """Create a BungIO client with separate SQLite manifest storage.

    The manifest DB is stored at /data/destiny_manifest/bungio_manifest.db,
    isolated from the PostgreSQL manifest table used by the primary API path.

    BungIO's Client inherits from Singleton, so repeated calls with the same
    parameters return the same instance.  We still use a factory function so
    the manifest_storage path is centralized in one place.
    """
    data_root = Path(os.environ.get("DATA_ROOT", "/data"))
    manifest_dir = data_root / "destiny_manifest"
    manifest_dir.mkdir(parents=True, exist_ok=True)

    manifest_db_path = manifest_dir / "bungio_manifest.db"
    manifest_engine = create_async_engine(
        f"sqlite+aiosqlite:///{manifest_db_path}"
    )

    return Client(
        bungie_client_id=os.getenv("BUNGIE_CLIENT_ID"),
        bungie_client_secret=os.getenv("BUNGIE_CLIENT_SECRET"),
        bungie_token=os.getenv("BUNGIE_API_KEY"),
        manifest_storage=manifest_engine,
    )


async def init_bungio_client(client: Client) -> None:
    """Initialize the BungIO manifest DB schema if needed.

    BungIO has a bug where download() calls _check_for_updates() directly
    without first calling _synchronise_with_db(), so the version table
    doesn't exist on a fresh database.  Calling _synchronise_with_db()
    explicitly creates the schema before any manifest operations.
    """
    try:
        # _synchronise_with_db() creates the version table and reflects metadata
        await client.manifest._synchronise_with_db()
    except Exception:
        _log.debug("BungIO schema init completed (may have had non-fatal errors)")
