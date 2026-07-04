"""Django-Ninja router for armor endpoints."""

from typing import Optional

from ninja import Router, Schema
from ninja.errors import HttpError

from ..armor.service import ArmorPieceData, generate_armor_pieces
from ..manifest.models import manifest
from ..manifest.service import extract_stats

armor_router = Router()


class ArmorPieceOut(Schema):
    id: int
    piece_type: str
    archetype: str
    tier: int
    stat_focus: Optional[str] = None
    stats: dict
    masterwork_level: int


class ArmorListOut(Schema):
    results: list[ArmorPieceOut]
    count: int


class ArmorViewerOut(Schema):
    hash_id: int
    table: str
    name: str
    thumbnail: str
    description: Optional[str] = None
    data: Optional[dict] = None
    stats: Optional[dict] = None


def _piece_to_out(i: int, piece: ArmorPieceData) -> ArmorPieceOut:
    d = piece.to_dict()
    return ArmorPieceOut(
        id=i + 1,
        piece_type=d["piece_type"],
        archetype=d["archetype"],
        tier=d["tier"],
        stat_focus=d["stat_focus"],
        stats=d["stats"],
        masterwork_level=d["masterwork_level"],
    )


@armor_router.get("/generate/", response=ArmorListOut)
def generate_armor(request, count: int = 500) -> ArmorListOut:
    """Generate ``count`` random Destiny 2 armor pieces."""
    count = max(1, min(count, 1000))
    pieces = generate_armor_pieces(count)
    return ArmorListOut(
        results=[_piece_to_out(i, p) for i, p in enumerate(pieces)],
        count=len(pieces),
    )


@armor_router.get("/viewer/", response=ArmorViewerOut)
def armor_viewer_lookup(
    request,
    hash_id: int,
    table: Optional[str] = None,
) -> ArmorViewerOut:
    """Look up an armor item from the manifest by hash ID."""
    qs = manifest.objects.filter(hash_id=hash_id)
    if table:
        qs = qs.filter(table=table)
    else:
        # Prefer DestinyInventoryItemDefinition for armor lookups
        qs = qs.filter(table="DestinyInventoryItemDefinition")

    m = qs.first()
    if not m:
        raise HttpError(404, f"Manifest record not found for hash_id={hash_id}")

    data = m.data or {}
    stats = extract_stats(data)
    name = m.name or _name_from_data(data)
    description = _description_from_data(data)

    return ArmorViewerOut(
        hash_id=m.hash_id,
        table=m.table,
        name=name,
        thumbnail=m.thumbnail_image,
        description=description or None,
        data=data,
        stats=stats or None,
    )


def _name_from_data(data: object) -> str:
    if not isinstance(data, dict):
        return ""
    dp = data.get("displayProperties")
    return (dp.get("name") or "") if isinstance(dp, dict) else ""


def _description_from_data(data: object) -> str:
    if not isinstance(data, dict):
        return ""
    dp = data.get("displayProperties")
    return (dp.get("description") or "") if isinstance(dp, dict) else ""


# ---------------------------------------------------------------------------
# Inventory Sync schemas
# ---------------------------------------------------------------------------

class SyncInventoryOut(Schema):
    status: str
    items_synced: int = 0
    armor_synced: int = 0
    soft_deleted: int = 0
    detail: Optional[str] = None


class ArmorInventoryItemOut(Schema):
    id: int
    item_definition_id: Optional[int] = None
    item_hash: int
    item_name: str
    icon_path: str
    class_hash: int
    slot_hash: int
    slot_name: str
    piece_type: int
    tier_type: int
    tier_name: str
    is_exotic: bool
    current_stats: dict
    base_stats: dict
    stat_tuning: dict
    set_bonus: Optional[dict] = None
    mod_slots: list
    perk_slots: list
    masterwork_level: int
    light_level_contribution: int
    equipped: bool
    location: int
    is_deleted: bool
    deleted_at: Optional[str] = None


class ArmorPieceDetailOut(Schema):
    """Detailed armor piece with manifest enrichment."""
    id: int
    item_definition_id: Optional[int] = None
    item_hash: int
    item_name: str
    item_description: str
    icon_path: str
    screenshot_path: str
    class_hash: int
    class_name: str
    slot_hash: int
    slot_name: str
    piece_type: int
    tier_type: int
    tier_name: str
    is_exotic: bool
    current_stats: dict
    stat_tuning: dict
    set_bonus: Optional[dict] = None
    mod_slots: list
    perk_slots: list
    masterwork_level: int
    light_level_contribution: int
    equipped: bool
    location: int
    synced_at: Optional[str] = None
    # Manifest data from DestinyInventoryItemDefinition
    manifest_data: Optional[dict] = None
    manifest_stats: Optional[dict] = None
    # Raw inventory item data from Bungie API
    raw_item_data: Optional[dict] = None
    # Comprehensive stat hash -> name map for resolving all stat keys
    stat_name_map: dict
    # Socket type hash -> name map from DestinySocketTypeDefinition
    socket_type_name_map: dict
    # Full sockets data with plug info for equipped mods
    sockets_data: Optional[dict] = None


class ArmorInventoryListOut(Schema):
    class_hash: list[int]
    results: list[ArmorInventoryItemOut]
    count: int


class ClassDefinitionOut(Schema):
    class_hash: int
    class_name: str
    icon_path: str


class SlotDefinitionOut(Schema):
    slot_hash: int
    slot_name: str
    icon_path: str


class StatDefinitionOut(Schema):
    stat_hash: int
    stat_name: str
    stat_abbrev: str


# ---------------------------------------------------------------------------
# Inventory Sync endpoints
# ---------------------------------------------------------------------------

@armor_router.post("/sync/", response=SyncInventoryOut)
def sync_inventory(request) -> SyncInventoryOut:
    """Trigger a background inventory sync for the authenticated user."""
    from ..auth.service import get_profile_from_session
    from ..armor.service import sync_user_inventory

    profile = get_profile_from_session(request)
    if not profile:
        raise HttpError(401, "Not authenticated — complete OAuth login first")

    token = profile.get_token()
    if not token:
        raise HttpError(401, "No stored token — please re-authenticate")

    result = sync_user_inventory(profile, token)

    if result.get("status") == "error":
        return SyncInventoryOut(
            status="error",
            detail=str(result.get("detail", "Unknown error")),
        )

    return SyncInventoryOut(
        status="success",
        items_synced=result.get("items_synced", 0),
        armor_synced=result.get("armor_synced", 0),
        soft_deleted=result.get("soft_deleted", 0),
    )


@armor_router.get("/inventory/", response=ArmorInventoryListOut)
def list_armor_inventory(
    request,
    class_hashes: Optional[str] = None,
    piece_type: Optional[int] = None,
    equipped_only: bool = False,
    include_deleted: bool = False,
) -> ArmorInventoryListOut:
    """Return all armor pieces for the authenticated user.

    Query params:
    - class_hashes: comma-separated list of class hashes
    - piece_type: filter by armor slot enum value
    - equipped_only: if true, return only equipped items
    - include_deleted: if true, include soft-deleted items
    """
    from ..auth.service import get_profile_from_session
    from ..armor.service import get_user_armor

    profile = get_profile_from_session(request)
    if not profile:
        raise HttpError(401, "Not authenticated")

    hash_list: Optional[list[int]] = None
    if class_hashes:
        hash_list = class_hashes.split(",")
    else:
        hash_list = []

    armor = get_user_armor(
        profile=profile,
        class_hashes=hash_list,
        piece_type=piece_type,
        equipped_only=equipped_only,
        include_deleted=include_deleted,
    )

    return ArmorInventoryListOut(
        class_hash=hash_list,
        results=[ArmorInventoryItemOut(**a) for a in armor],
        count=len(armor),
    )


@armor_router.get("/classes/", response=list[ClassDefinitionOut])
def list_classes(request) -> list[ClassDefinitionOut]:
    """Return Destiny 2 class definitions (Titan, Hunter, Warlock) from manifest."""
    from ..armor.service import get_class_definitions

    return [ClassDefinitionOut(**c) for c in get_class_definitions()]


@armor_router.get("/slots/", response=list[SlotDefinitionOut])
def list_slots(request) -> list[SlotDefinitionOut]:
    """Return armor slot definitions from DestinyInventoryBucketDefinition."""
    from ..armor.service import get_slot_definitions

    return [SlotDefinitionOut(**s) for s in get_slot_definitions()]


@armor_router.get("/stat-defs/", response=list[StatDefinitionOut])
def list_stat_defs(request) -> list[StatDefinitionOut]:
    """Return stat definitions from DestinyStatDefinition."""
    from ..armor.service import get_stat_definitions

    return [StatDefinitionOut(**s) for s in get_stat_definitions()]


@armor_router.get("/detail/", response=ArmorPieceDetailOut)
def armor_piece_detail(
    request,
    piece_id: int,
) -> ArmorPieceDetailOut:
    """Return detailed info for a single armor piece including manifest data.

    Query param:
    - piece_id: the armor_piece primary key (armor_piece_id)
    """
    from ..auth.service import get_profile_from_session
    from ..armor.models import armor_piece
    from ..manifest.models import manifest as Manifest

    profile = get_profile_from_session(request)
    if not profile:
        raise HttpError(401, "Not authenticated")

    piece = (
        armor_piece.objects.filter(armor_piece_id=piece_id, profile=profile, is_deleted=False)
        .first()
    )
    if not piece:
        raise HttpError(404, f"Armor piece {piece_id} not found")

    # Resolve tier, slot, and class names
    tier_map: dict[int, str] = {
        r.hash_id: r.name
        for r in Manifest.objects.filter(table="DestinyItemTierTypeDefinition")
    }
    slot_map: dict[int, str] = {
        r.hash_id: r.name
        for r in Manifest.objects.filter(
            table="DestinyInventoryBucketDefinition",
            name__in={"Helmet", "Gauntlets", "Chest Armor", "Leg Armor", "Class Armor"},
        )
    }
    class_map: dict[int, str] = {
        r.hash_id: r.name
        for r in Manifest.objects.filter(table="DestinyClassDefinition")
    }

    # Build comprehensive stat hash -> name map (ALL stat defs, not just core 6)
    stat_name_map: dict[str, str] = {}
    for s in Manifest.objects.filter(table="DestinyStatDefinition"):
        data = s.data or {}
        display = data.get("displayProperties", {})
        name = s.name or display.get("name", "")
        if name:
            stat_name_map[str(s.hash_id)] = name

    # Fetch manifest data if FK is set
    manifest_data: Optional[dict] = None
    manifest_stats: Optional[dict] = None
    if piece.item_definition_id:
        manifest_row = Manifest.objects.filter(
            manifest_id=piece.item_definition_id,
            table="DestinyInventoryItemDefinition",
        ).first()
        if manifest_row:
            manifest_data = manifest_row.data or {}
            manifest_stats = extract_stats(manifest_data)

    # Fetch raw inventory item data and sockets_data
    raw_item_data: Optional[dict] = None
    sockets_data: Optional[dict] = None
    if piece.inventory_item_id:
        from ..armor.models import inventory_item

        inv_item = inventory_item.objects.filter(
            inventory_item_id=piece.inventory_item_id
        ).first()
        if inv_item:
            raw_item_data = inv_item.raw_item_data or {}
            sockets_data = inv_item.sockets_data or {}

    # Build socket type hash -> name map from DestinySocketTypeDefinition
    socket_type_name_map: dict[str, str] = {}
    for s in Manifest.objects.filter(table="DestinySocketTypeDefinition"):
        data = s.data or {}
        display = data.get("displayProperties", {})
        name = s.name or display.get("name", "")
        if name:
            socket_type_name_map[str(s.hash_id)] = name

    return ArmorPieceDetailOut(
        id=piece.armor_piece_id,
        item_definition_id=piece.item_definition_id,
        item_hash=piece.item_hash,
        item_name=piece.item_name,
        item_description=piece.item_description,
        icon_path=piece.icon_path,
        screenshot_path=piece.screenshot_path,
        class_hash=piece.class_hash,
        class_name=class_map.get(piece.class_hash, ""),
        slot_hash=piece.slot_hash,
        slot_name=slot_map.get(piece.slot_hash, ""),
        piece_type=piece.piece_type,
        tier_type=piece.tier_type,
        tier_name=tier_map.get(piece.tier_type, ""),
        is_exotic=piece.is_exotic,
        current_stats=piece.current_stats,
        stat_tuning=piece.stat_tuning,
        set_bonus=piece.set_bonus or None,
        mod_slots=piece.mod_slots,
        perk_slots=piece.perk_slots,
        masterwork_level=piece.masterwork_level,
        light_level_contribution=piece.light_level_contribution,
        equipped=piece.equipped,
        location=piece.location,
        synced_at=piece.synced_at.isoformat() if piece.synced_at else None,
        manifest_data=manifest_data,
        manifest_stats=manifest_stats,
        raw_item_data=raw_item_data,
        stat_name_map=stat_name_map,
        socket_type_name_map=socket_type_name_map,
        sockets_data=sockets_data,
    )
