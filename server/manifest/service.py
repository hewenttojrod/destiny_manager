"""Manifest ingestion service for Bungie Destiny 2 manifest data.

All functions are directly callable from python_shell.sh, e.g.:
    from destiny_manager.server.manifest.service import ingest_manifest
    ingest_manifest()
"""

import json
import logging
import os
import sqlite3
import zipfile
from pathlib import Path
from typing import Any

import requests

from .models import manifest

_log = logging.getLogger(__name__)

MANIFEST_METADATA_URL = "https://www.bungie.net/Platform/Destiny2/Manifest/"
BUNGIE_API_KEY = os.environ.get("BUNGIE_API_KEY", "")
BATCH_SIZE = 500

# Known hash key field names per Bungie manifest table
_HASH_KEYS: dict[str, str] = {
    "DestinyActivityDefinition": "activityHash",
    "DestinyActivityTypeDefinition": "activityTypeHash",
    "DestinyClassDefinition": "classHash",
    "DestinyGenderDefinition": "genderHash",
    "DestinyInventoryBucketDefinition": "bucketHash",
    "DestinyInventoryItemDefinition": "itemHash",
    "DestinyProgressionDefinition": "progressionHash",
    "DestinyRaceDefinition": "raceHash",
    "DestinyTalentGridDefinition": "gridHash",
    "DestinyUnlockFlagDefinition": "flagHash",
    "DestinyHistoricalStatsDefinition": "statId",
    "DestinyDirectorBookDefinition": "bookHash",
    "DestinyStatDefinition": "statHash",
    "DestinySandboxPerkDefinition": "perkHash",
    "DestinyDestinationDefinition": "destinationHash",
    "DestinyPlaceDefinition": "placeHash",
    "DestinyActivityBundleDefinition": "bundleHash",
    "DestinyStatGroupDefinition": "statGroupHash",
    "DestinySpecialEventDefinition": "eventHash",
    "DestinyFactionDefinition": "factionHash",
    "DestinyVendorCategoryDefinition": "categoryHash",
    "DestinyEnemyRaceDefinition": "raceHash",
    "DestinyScriptedSkullDefinition": "skullHash",
    "DestinyGrimoireCardDefinition": "cardId",
}

# Candidate hash-field names tried in order when the table isn't in _HASH_KEYS
_CANDIDATE_HASH_KEYS = [
    "hash", "itemHash", "statHash", "gridHash", "perkHash",
    "bookHash", "bucketHash", "progressionHash", "cardId", "id",
]


def get_manifest_metadata() -> dict | None:
    """Fetch manifest metadata from the Bungie API. Returns the Response dict or None."""
    headers = {"X-API-Key": BUNGIE_API_KEY} if BUNGIE_API_KEY else {}
    try:
        r = requests.get(MANIFEST_METADATA_URL, headers=headers, timeout=30)
        r.raise_for_status()
        return r.json().get("Response")
    except Exception as exc:
        _log.error("Failed to fetch manifest metadata: %s", exc)
        return None


def download_manifest_sqlite(metadata: dict) -> Path | None:
    """Download the manifest zip and extract the SQLite .content file.

    Returns the path to the extracted SQLite file, or None on failure.
    """
    data_root = Path(os.environ.get("DATA_ROOT", "/data"))
    manifest_dir = data_root / "destiny_manifest"
    manifest_dir.mkdir(parents=True, exist_ok=True)
    zip_path = manifest_dir / "MANZIP"
    sqlite_path = manifest_dir / "Manifest.sqlite"

    mwcp = metadata.get("mobileWorldContentPaths", {})
    relative_url = mwcp.get("en") if isinstance(mwcp, dict) else None
    if not relative_url:
        _log.error("No mobileWorldContentPaths.en in manifest metadata")
        return None

    download_url = "https://www.bungie.net" + relative_url
    _log.info("Downloading manifest zip from %s", download_url)

    try:
        r = requests.get(download_url, stream=True, timeout=120)
        r.raise_for_status()
        with open(zip_path, "wb") as f:
            for chunk in r.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
    except Exception as exc:
        _log.error("Failed to download manifest zip: %s", exc)
        return None

    # Validate zip signature
    with open(zip_path, "rb") as f:
        if f.read(2) != b"PK":
            _log.error("Downloaded manifest is not a valid zip archive")
            return None

    try:
        with zipfile.ZipFile(zip_path) as z:
            names = z.namelist()
            z.extractall(path=manifest_dir)
    except zipfile.BadZipFile as exc:
        _log.error("Manifest zip is corrupt: %s", exc)
        return None

    if not names:
        _log.error("Manifest zip contained no files")
        return None

    extracted = manifest_dir / names[0]
    if not extracted.exists():
        _log.error("Extracted manifest file not found: %s", extracted)
        return None

    extracted.replace(sqlite_path)
    _log.info("Manifest SQLite ready at %s", sqlite_path)
    return sqlite_path


def ingest_manifest_table(sqlite_path: Path, table_name: str) -> int:
    """Ingest a single manifest table from the SQLite db file.

    Uses bulk_create with ignore_conflicts=True so re-runs are safe.
    Returns the number of rows upserted.
    """
    conn = sqlite3.connect(str(sqlite_path))
    cur = conn.cursor()
    inserted = 0

    try:
        cur.execute(f"PRAGMA table_info('{table_name}')")
        cols = [r[1] for r in cur.fetchall()]
        if "json" not in cols:
            return 0
        cur.execute(f"SELECT json FROM '{table_name}'")
    except sqlite3.DatabaseError as exc:
        _log.warning("Could not read table %s: %s", table_name, exc)
        conn.close()
        return 0

    # Determine the hash key for this table
    hash_key = _HASH_KEYS.get(table_name)
    if not hash_key:
        first_row = cur.fetchone()
        if first_row:
            try:
                obj = json.loads(first_row[0]) if first_row[0] else {}
                for candidate in _CANDIDATE_HASH_KEYS:
                    if candidate in obj:
                        hash_key = candidate
                        break
            except (ValueError, TypeError):
                pass
        # Re-execute to include first row in iteration
        cur.execute(f"SELECT json FROM '{table_name}'")

    to_create: list[manifest] = []
    for row in cur:
        try:
            obj: dict = json.loads(row[0]) if row[0] else {}
        except (ValueError, TypeError):
            obj = {}

        id_val = obj.get(hash_key) if hash_key and isinstance(obj, dict) else None
        if id_val is None:
            for candidate in _CANDIDATE_HASH_KEYS:
                if candidate in obj:
                    id_val = obj.get(candidate)
                    break
        if id_val is None:
            continue
        try:
            id_val = int(id_val)
        except (TypeError, ValueError):
            continue

        dp = obj.get("displayProperties") if isinstance(obj, dict) else None
        name = (dp.get("name") or "") if isinstance(dp, dict) else ""
        thumb = ""
        if isinstance(dp, dict):
            thumb = dp.get("icon") or dp.get("iconUrl") or ""

        to_create.append(
            manifest(
                hash_id=id_val,
                table=table_name,
                data=obj,
                name=name,
                thumbnail_image=thumb,
            )
        )

        if len(to_create) >= BATCH_SIZE:
            manifest.objects.bulk_create(to_create, ignore_conflicts=True)
            inserted += len(to_create)
            to_create = []

    if to_create:
        manifest.objects.bulk_create(to_create, ignore_conflicts=True)
        inserted += len(to_create)

    conn.close()
    _log.info("Ingested %d rows for table %s", inserted, table_name)
    return inserted


def ingest_manifest() -> str:
    """Full manifest ingestion pipeline.

    1. Fetch manifest metadata from Bungie API
    2. Download and extract the manifest SQLite file
    3. Clear existing rows and ingest all tables
    4. Return a summary string

    Callable from python_shell.sh:
        from destiny_manager.server.manifest.service import ingest_manifest
        ingest_manifest()
    """
    from django.db import connection, transaction

    metadata = get_manifest_metadata()
    if not metadata:
        return "ERROR: could not fetch manifest metadata from Bungie API"

    sqlite_path = download_manifest_sqlite(metadata)
    if not sqlite_path:
        return "ERROR: could not download/extract manifest SQLite"

    conn = sqlite3.connect(str(sqlite_path))
    cur = conn.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = [r[0] for r in cur.fetchall()]
    conn.close()

    # Clear all existing manifest rows before a full re-ingest
    db_table = manifest._meta.db_table
    pk_column = manifest._meta.pk.column  # 'manifest_id'
    with transaction.atomic():
        manifest.objects.all().delete()
        with connection.cursor() as c:
            if connection.vendor == "postgresql":
                c.execute(f'ALTER SEQUENCE "{db_table}_{pk_column}_seq" RESTART WITH 1')

    total = 0
    for table_name in tables:
        total += ingest_manifest_table(sqlite_path, table_name)

    summary = f"Manifest ingestion complete: {total} rows across {len(tables)} tables"
    _log.info(summary)
    return summary


def extract_stats(data: Any) -> dict[str, Any]:
    """Extract investmentStats from a manifest data dict."""
    if not isinstance(data, dict):
        return {}
    stats: dict[str, Any] = {}
    for entry in data.get("investmentStats") or []:
        if isinstance(entry, dict):
            h = entry.get("statTypeHash")
            v = entry.get("value")
            if h is not None:
                stats[str(h)] = v
    return stats


def extract_sockets(data: Any) -> list[dict]:
    """Extract socket entries from a manifest data dict."""
    if not isinstance(data, dict):
        return []
    socket_entries = (data.get("sockets") or {}).get("socketEntries") or []
    return [
        {
            "socketTypeHash": s.get("socketTypeHash"),
            "singleInitialItemHash": s.get("singleInitialItemHash"),
        }
        for s in socket_entries
        if isinstance(s, dict)
    ]



