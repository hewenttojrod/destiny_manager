"""Django-Ninja router for manifest endpoints."""

from typing import Optional

from django.db import DatabaseError
from ninja import Router, Schema

from ..manifest.models import manifest
from ..manifest.service import extract_sockets, extract_stats

manifest_router = Router()

TOTAL_CAP = 5000
PER_REQUEST_CAP = 1000


class ManifestRowOut(Schema):
    id: int
    hash_id: int
    table: str
    name: str
    thumbnail_image: str


class ManifestListOut(Schema):
    results: list[ManifestRowOut]
    count: int
    effective_count: int
    cursor: Optional[int] = None
    limit: int
    more: bool


class ManifestItemOut(Schema):
    id: int
    hash_id: int
    table: str
    name: str
    thumbnail_image: str
    data: Optional[dict] = None
    stats: Optional[dict] = None
    sockets: Optional[list] = None


class IngestOut(Schema):
    task_id: str
    status: str


@manifest_router.get("/tables/", response=list[str])
def list_tables(request) -> list[str]:
    """Return a sorted list of distinct manifest table names."""
    return sorted(
        manifest.objects.values_list("table", flat=True).distinct()
    )


@manifest_router.get("/data/", response=ManifestListOut)
def list_manifest_data(
    request,
    table: Optional[str] = None,
    cursor: Optional[int] = None,
    limit: int = 200,
    hash_filter: Optional[str] = None,
    name_filter: Optional[str] = None,
) -> ManifestListOut:
    """Cursor-paginated manifest rows with optional filtering."""
    limit = max(1, min(limit, PER_REQUEST_CAP))

    qs = manifest.objects.order_by("manifest_id")
    if table:
        qs = qs.filter(table=table)

    total_count = qs.count()
    effective_total = min(total_count, TOTAL_CAP)

    if hash_filter:
        qs = qs.filter(hash_id__icontains=hash_filter.strip())
    if name_filter:
        qs = qs.filter(name__icontains=name_filter.strip())

    if cursor:
        qs_page = qs.filter(manifest_id__gt=cursor)
        position = qs.filter(manifest_id__lte=cursor).count()
    else:
        qs_page = qs
        position = 0

    rows = list(qs_page[:limit])
    last_id = rows[-1].manifest_id if rows else None
    loaded = position + len(rows)
    more = loaded < effective_total

    return ManifestListOut(
        results=[
            ManifestRowOut(
                id=m.manifest_id,
                hash_id=m.hash_id,
                table=m.table,
                name=m.name or _name_from_data(m.data),
                thumbnail_image=m.thumbnail_image,
            )
            for m in rows
        ],
        count=total_count,
        effective_count=effective_total,
        cursor=last_id,
        limit=limit,
        more=more,
    )


@manifest_router.get("/item/", response=ManifestItemOut)
def get_manifest_item(
    request,
    id: Optional[int] = None,
    table: Optional[str] = None,
    hash: Optional[str] = None,
) -> ManifestItemOut:
    """Get a single manifest item by id, or by table + hash."""
    m = None
    if id is not None:
        try:
            m = manifest.objects.get(manifest_id=id)
        except manifest.DoesNotExist:
            from ninja.errors import HttpError
            raise HttpError(404, "Manifest record not found")
    elif table and hash:
        try:
            hash_val = int(hash)
        except (TypeError, ValueError):
            from ninja.errors import HttpError
            raise HttpError(400, "hash must be an integer")
        try:
            m = manifest.objects.filter(table=table, hash_id=hash_val).first()
        except DatabaseError:
            m = None
        if not m:
            from ninja.errors import HttpError
            raise HttpError(404, "Manifest record not found")
    else:
        from ninja.errors import HttpError
        raise HttpError(400, "Provide id or both table and hash")

    data = m.data or {}
    stats = extract_stats(data)
    sockets = extract_sockets(data)
    name = m.name or _name_from_data(data)

    return ManifestItemOut(
        id=m.manifest_id,
        hash_id=m.hash_id,
        table=m.table,
        name=name,
        thumbnail_image=m.thumbnail_image,
        data=data,
        stats=stats or None,
        sockets=sockets or None,
    )


@manifest_router.post("/ingest/", response=IngestOut)
def trigger_ingest(request) -> IngestOut:
    """Queue a Celery task to download and ingest the full Bungie manifest."""
    from ..manifest.tasks import ingest_manifest_task

    task = ingest_manifest_task.delay()
    return IngestOut(task_id=task.id, status="queued")


def _name_from_data(data: object) -> str:
    """Best-effort name extraction from manifest displayProperties."""
    if not isinstance(data, dict):
        return ""
    dp = data.get("displayProperties")
    if isinstance(dp, dict):
        return dp.get("name") or ""
    return ""
