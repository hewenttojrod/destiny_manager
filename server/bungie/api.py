"""BungIO-backed Django-Ninja API endpoints.

These endpoints provide an alternative API path that uses BungIO's
typed models and separate SQLite manifest store. They run alongside
the existing manifest_api.py endpoints which use the PostgreSQL store.

Each endpoint returns a structured response with:
- `status`: HTTP status code
- `endpoint`: Which BungIO endpoint was called
- `timing_ms`: Response time in milliseconds
- `source`: "bungio_sqlite" to distinguish from primary path
- `data`: Raw Bungie API response (for explorer page JSON viewer)
"""
import time
from typing import Any, Optional

from ninja import Router, Schema

from bungio.models import DestinyInventoryItemDefinition

from .client import get_bungio_client
from .manifest_service import get_bungio_manifest_version

bungio_api_router = Router(tags=["bungio"])


# ---------------------------------------------------------------------------
# Shared response schema — wraps raw Bungie data with metadata
# ---------------------------------------------------------------------------
class BungioExplorerResponse(Schema):
    """Standard response for BungIO explorer endpoints."""
    status: int
    endpoint: str
    timing_ms: float
    source: str
    data: Optional[Any] = None


# ---------------------------------------------------------------------------
# Helper: time an async BungIO call and wrap the response
# ---------------------------------------------------------------------------
async def timed_bungio_call(endpoint_name: str, coro) -> dict:
    """Run a BungIO coroutine and return a structured explorer response.

    Distinguishes between HTTP-level errors (404, 429, etc.) and server errors
    so the explorer page can display meaningful feedback.
    """
    start = time.perf_counter()
    try:
        result = await coro
        elapsed_ms = (time.perf_counter() - start) * 1000
        return {
            "status": 200,
            "endpoint": endpoint_name,
            "timing_ms": round(elapsed_ms, 2),
            "source": "bungio_sqlite",
            "data": result,
        }
    except Exception as exc:
        elapsed_ms = (time.perf_counter() - start) * 1000
        # Map common BungIO error types to meaningful status codes
        error_msg = str(exc)
        if "not found" in error_msg.lower() or "404" in error_msg:
            status = 404
        elif "429" in error_msg or "rate" in error_msg.lower():
            status = 429
        elif "unauthorized" in error_msg.lower() or "401" in error_msg:
            status = 401
        else:
            status = 500
        return {
            "status": status,
            "endpoint": endpoint_name,
            "timing_ms": round(elapsed_ms, 2),
            "source": "bungio_sqlite",
            "data": {"error": error_msg},
        }


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------
@bungio_api_router.get("/manifest-info", response=BungioExplorerResponse)
async def bungio_manifest_info(request) -> dict:
    """Return current BungIO manifest version and item count.

    This reads from the BungIO SQLite store, not the PostgreSQL manifest table.
    """
    client = get_bungio_client()

    async def _fetch():
        version = await get_bungio_manifest_version()
        items = await client.manifest.fetch_all(DestinyInventoryItemDefinition)
        return {
            "version": version,
            "item_count": len(items),
        }

    return await timed_bungio_call("manifest-info", _fetch())


@bungio_api_router.get("/item/{item_hash}", response=BungioExplorerResponse)
async def bungio_item_detail(request, item_hash: int) -> dict:
    """Return BungIO-typed item details for a given hash.

    This reads from the BungIO SQLite store, not the PostgreSQL manifest table.
    """
    client = get_bungio_client()

    async def _fetch():
        item = await client.manifest.fetch(DestinyInventoryItemDefinition, str(item_hash))
        if not item:
            return {"hash": item_hash, "display_name": "Not Found"}
        return {
            "hash": item.hash,
            "display_name": item.display_name or "Unknown",
            "item_type": getattr(item, "item_type", None),
            "tier": getattr(item.tier, "name", None) if hasattr(item, "tier") else None,
        }

    return await timed_bungio_call(f"item/{item_hash}", _fetch())
