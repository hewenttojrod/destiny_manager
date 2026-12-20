"""Armor service functions for Destiny 2 armor generation and A* set search.

All functions are directly callable from python_shell.sh, e.g.:
    from destiny_manager.server.armor.service import generate_armor_pieces
    pieces = generate_armor_pieces(10)
"""

import logging
import random
from dataclasses import dataclass, field
from typing import Any

from .enums import ArmorArchetype, ArmorPieceType, ArmorTier, StatName, StatTuning

_log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants ported from armor_class.py
# ---------------------------------------------------------------------------

ARMOR_TYPES_MAP: dict[ArmorArchetype, dict[str, StatName]] = {
    ArmorArchetype.Paragon: {"primary": StatName.Super, "secondary": StatName.Melee},
    ArmorArchetype.Gunner: {"primary": StatName.Weapons, "secondary": StatName.Grenade},
    ArmorArchetype.Specialist: {"primary": StatName.Class, "secondary": StatName.Weapons},
    ArmorArchetype.Grenaider: {"primary": StatName.Grenade, "secondary": StatName.Super},
    ArmorArchetype.Bulwark: {"primary": StatName.Health, "secondary": StatName.Class},
    ArmorArchetype.Brawler: {"primary": StatName.Melee, "secondary": StatName.Health},
}

STAT_BONUS: dict[ArmorTier, dict[str, int]] = {
    ArmorTier.Five: {"primary": 30, "secondary": 25, "tertiary": 20},
    ArmorTier.Two: {"primary": 30, "secondary": 20, "tertiary": 13},
}

_DEFAULT_BONUS = {"primary": 20, "secondary": 15, "tertiary": 10}

_ALL_STATS = list(StatName)
_ALL_ARCHETYPES = list(ArmorArchetype)
_ALL_PIECE_TYPES = list(ArmorPieceType)
_ALL_TIERS = [ArmorTier.Five]  # only Tier.Five is used in random generation (matches original)

# Ordered sequence for valid 5-piece sets (A* base constraints)
_PIECE_ORDER = [
    ArmorPieceType.Helmet,
    ArmorPieceType.Gauntlets,
    ArmorPieceType.Chest,
    ArmorPieceType.Leg,
    ArmorPieceType.ClassItem,
]


# ---------------------------------------------------------------------------
# Data class
# ---------------------------------------------------------------------------


@dataclass
class ArmorPieceData:
    """Data class for a generated armor piece. No pickle — always serializable."""

    piece_type: ArmorPieceType
    archetype: ArmorArchetype
    tier: ArmorTier
    stat_focus: StatName | None
    tertiary_stat: StatName
    stats: dict[str, int] = field(default_factory=dict)
    masterwork_level: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "piece_type": self.piece_type.value,
            "archetype": self.archetype.value,
            "tier": self.tier.value,
            "stat_focus": self.stat_focus.value if self.stat_focus else None,
            "stats": self.stats,
            "masterwork_level": self.masterwork_level,
        }


# ---------------------------------------------------------------------------
# Generation
# ---------------------------------------------------------------------------


def _random_stat_excluding(exclude: list[StatName]) -> StatName:
    """Return a random StatName not in the exclude list."""
    choices = [s for s in _ALL_STATS if s not in exclude]
    return random.choice(choices)


def generate_armor_piece(
    piece_type: ArmorPieceType | None = None,
    archetype: ArmorArchetype | None = None,
    tier: ArmorTier = ArmorTier.Five,
) -> ArmorPieceData:
    """Generate a single random armor piece.

    Args:
        piece_type: Force a specific piece type (random if None).
        archetype: Force a specific archetype (random if None).
        tier: Armor tier (defaults to Five).
    """
    piece_type = piece_type or random.choice(_ALL_PIECE_TYPES)
    archetype = archetype or random.choice(_ALL_ARCHETYPES)

    primary = ARMOR_TYPES_MAP[archetype]["primary"]
    secondary = ARMOR_TYPES_MAP[archetype]["secondary"]
    tertiary = _random_stat_excluding([primary, secondary])

    bonus = STAT_BONUS.get(tier, _DEFAULT_BONUS)
    stat_focus = random.choice(_ALL_STATS) if tier == ArmorTier.Five else None

    stats: dict[str, int] = {s.value: 0 for s in StatName}
    stats[primary.value] = bonus["primary"]
    stats[secondary.value] = bonus["secondary"]
    stats[tertiary.value] = bonus["tertiary"]

    return ArmorPieceData(
        piece_type=piece_type,
        archetype=archetype,
        tier=tier,
        stat_focus=stat_focus,
        tertiary_stat=tertiary,
        stats=stats,
        masterwork_level=0,
    )


def generate_armor_pieces(count: int = 500) -> list[ArmorPieceData]:
    """Generate ``count`` random armor pieces.

    Callable from python_shell.sh:
        from destiny_manager.server.armor.service import generate_armor_pieces
        pieces = generate_armor_pieces(10)
    """
    return [generate_armor_piece() for _ in range(count)]


# ---------------------------------------------------------------------------
# A* set search
# ---------------------------------------------------------------------------


def search_armor_set(
    pieces: list[ArmorPieceData],
    constraints: list[dict] | None = None,
) -> list[list[ArmorPieceData]]:
    """Find valid 5-piece armor sets from a pool of pieces.

    A valid set contains exactly one piece of each type in the order:
    Helmet → Gauntlets → Chest → Leg → ClassItem.

    Constraints (optional) are dicts with keys:
        ``{"stat": "super", "operator": "min", "value": 50}``

    Returns a list of valid sets (each set is a list of 5 ArmorPieceData).
    """
    # Group pieces by type
    by_type: dict[ArmorPieceType, list[ArmorPieceData]] = {t: [] for t in _PIECE_ORDER}
    for piece in pieces:
        if piece.piece_type in by_type:
            by_type[piece.piece_type].append(piece)

    # Ensure every slot has at least one piece
    if any(len(v) == 0 for v in by_type.values()):
        return []

    def _satisfies(candidate_set: list[ArmorPieceData]) -> bool:
        if not constraints:
            return True
        combined: dict[str, int] = {s.value: 0 for s in StatName}
        for piece in candidate_set:
            for stat, val in piece.stats.items():
                combined[stat] = combined.get(stat, 0) + val
        for c in constraints:
            stat = c.get("stat", "")
            op = c.get("operator", "min")
            value = int(c.get("value", 0))
            current = combined.get(stat, 0)
            if op == "min" and current < value:
                return False
            if op == "max" and current > value:
                return False
            if op == "equal" and current != value:
                return False
        return True

    valid_sets: list[list[ArmorPieceData]] = []

    # Iterate combinations via nested loops (capped for performance)
    MAX_SETS = 1000
    for helmet in by_type[ArmorPieceType.Helmet]:
        for gauntlets in by_type[ArmorPieceType.Gauntlets]:
            for chest in by_type[ArmorPieceType.Chest]:
                for leg in by_type[ArmorPieceType.Leg]:
                    for class_item in by_type[ArmorPieceType.ClassItem]:
                        candidate = [helmet, gauntlets, chest, leg, class_item]
                        if _satisfies(candidate):
                            valid_sets.append(candidate)
                            if len(valid_sets) >= MAX_SETS:
                                return valid_sets
    return valid_sets


# ---------------------------------------------------------------------------
# Inventory sync — constants and helpers
# ---------------------------------------------------------------------------

from typing import Any, Optional  # noqa: E402 (already imported at top level)
from datetime import datetime, timezone  # noqa: E402

# Human-readable slot names as stored in DestinyInventoryBucketDefinition.
_ARMOR_SLOT_NAMES = frozenset(
    {"Helmet", "Gauntlets", "Chest Armor", "Leg Armor", "Class Armor"}
)


def _get_armor_bucket_hashes() -> frozenset[int]:
    """Return armor bucket hashes from DestinyInventoryBucketDefinition.

    Queries the manifest by slot name at runtime — no hardcoded hash values.
    Kept for backward compatibility; prefer ``_get_armor_slot_hashes`` for new code.
    """
    from ..manifest.models import manifest as Manifest

    return frozenset(
        Manifest.objects.filter(
            table="DestinyInventoryBucketDefinition",
            name__in=_ARMOR_SLOT_NAMES,
        ).values_list("hash_id", flat=True)
    )


def _get_armor_slot_hashes() -> frozenset[int]:
    """Return armor equipment-slot hashes from DestinyEquipmentSlotDefinition.

    These hashes are the canonical identifiers for armor slots — they match
    the ``equipmentSlotTypeHash`` field on DestinyInventoryItemDefinition,
    which is reliable regardless of whether an item is equipped or in the vault.
    """
    from ..manifest.models import manifest as Manifest

    return frozenset(
        Manifest.objects.filter(
            table="DestinyEquipmentSlotDefinition",
            name__in=_ARMOR_SLOT_NAMES,
        ).values_list("hash_id", flat=True)
    )


def _get_armor_item_hashes() -> frozenset[int]:
    """Return all itemHash values that represent armor pieces.

    Queries DestinyInventoryItemDefinition for items whose
    ``equippingBlock.equipmentSlotTypeHash`` matches an armor slot.
    This is the reliable way to identify armor — it works for vault items
    because the slot hash is a property of the item definition, not its
    current storage location.
    """
    from ..manifest.models import manifest as Manifest

    armor_slot_hashes = _get_armor_slot_hashes()
    if not armor_slot_hashes:
        return frozenset()

    # Build a list of slot hashes for the IN clause
    slot_list = list(armor_slot_hashes)

    return frozenset(
        Manifest.objects.filter(
            table="DestinyInventoryItemDefinition",
            data__equippingBlock__equipmentSlotTypeHash__in=slot_list,
            data__itemSubType__gt=0,
        ).values_list("hash_id", flat=True)
    )


# ---------------------------------------------------------------------------
# classType → class_hash mapping (DestinyClassDefinition)
# ---------------------------------------------------------------------------

# classType enum from Bungie: 0=Titan, 1=Hunter, 2=Warlock, 3=All-class
# We lazily build this map from the manifest so it stays in sync.
_class_type_to_hash: dict[int, int] | None = None


def _get_class_type_to_hash() -> dict[int, int]:
    """Return a mapping of classType enum → class_hash from DestinyClassDefinition.

    Cached in module scope so repeated calls during a sync hit the cache.
    """
    global _class_type_to_hash
    if _class_type_to_hash is not None:
        return _class_type_to_hash

    from ..manifest.models import manifest as Manifest

    _class_type_to_hash = {
        int(r.data.get("classType", 0)): r.hash_id
        for r in Manifest.objects.filter(table="DestinyClassDefinition")
    }
    return _class_type_to_hash


def _resolve_class_hash(class_type: int) -> int:
    """Resolve a Bungie classType enum to the actual class_hash.

    Returns 0 for classType=3 (All-class / shared items) or if the mapping
    is not found.
    """
    if class_type == 3:
        # All-class item — no specific class
        return 0
    mapping = _get_class_type_to_hash()
    return mapping.get(class_type, 0)


def _parse_timestamp(value: Any) -> datetime:
    """Parse an ISO 8601 string from the Bungie API into a UTC datetime.

    Falls back to the current UTC time if the value is missing or unparseable.
    """
    if not value:
        return datetime.now(timezone.utc)
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except (ValueError, TypeError):
        return datetime.now(timezone.utc)


def _sync_armor_piece(
    inv_item: Any,
    raw_item: dict,
    stats: dict,
    sockets: dict,
    perks: dict,
    instance: dict,
    now: datetime,
    profile: Any,
) -> None:
    """Create or update one armor_piece record from raw Bungie item data."""
    from ..armor.models import armor_piece
    from ..manifest.models import manifest as Manifest

    item_hash: int = raw_item.get("itemHash", 0)

    manifest_row = (
        Manifest.objects.filter(
            table="DestinyInventoryItemDefinition", hash_id=item_hash
        ).first()
    )
    mdata: dict = manifest_row.data if manifest_row else {}

    display = mdata.get("displayProperties", {})
    equip_block = mdata.get("equippingBlock", {})
    invest_stats = mdata.get("investmentStats", [])

    # Bungie uses classType (enum: 0=Titan, 1=Hunter, 2=Warlock, 3=All-class)
    # not classHash — resolve to the actual class_hash from DestinyClassDefinition
    class_type: int = mdata.get("classType", 3)
    class_hash: int = _resolve_class_hash(class_type)

    # raceHash does NOT exist on DestinyInventoryItemDefinition — set to 0
    tier_type: int = mdata.get("inventory", {}).get("tierType", 0)
    slot_hash: int = equip_block.get("equipmentSlotTypeHash", 0)
    piece_type: int = mdata.get("itemSubType", 0)

    base_stats: dict = {
        str(s["statTypeHash"]): s.get("value", 0)
        for s in invest_stats
    }

    current_stats: dict = {
        str(k): v.get("value", 0)
        for k, v in stats.get("stats", {}).items()
    } if stats else {}

    stat_tuning: dict = {}
    archetype_hash = mdata.get("talentGridHash")
    if archetype_hash:
        stat_tuning["archetype_hash"] = archetype_hash
        perks_list = perks.get("perks", []) if perks else []
        for perk_entry in perks_list:
            perk_def = perk_entry.get("perkDefinition", {})
            perk_name = perk_def.get("displayProperties", {}).get("name", "")
            if "archetype" in perk_name.lower() or "focus" in perk_name.lower():
                stat_tuning["archetype"] = perk_name.lower().split()[0]
                break

    current_stats_entries = list(current_stats.items()) if current_stats else []
    non_health = [(k, v) for k, v in current_stats_entries if v > 0]
    if len(non_health) >= 1:
        stat_tuning["primary_stat"] = non_health[0][0]
    if len(non_health) >= 2:
        stat_tuning["secondary_stat"] = non_health[1][0]

    masterwork_level: int = instance.get("energy", {}).get("energyCapacity", 0)
    light_level: int = instance.get("primaryStat", {}).get("value", 0)
    equipped: bool = inv_item.location == 0

    armor_piece.objects.update_or_create(
        inventory_item=inv_item,
        defaults={
            "item_definition": manifest_row,
            "profile": profile,
            "membership_id": profile.membership_id,
            "character_id": inv_item.character_id,
            "item_hash": item_hash,
            "item_name": manifest_row.name if manifest_row else "",
            "item_description": display.get("description", ""),
            "icon_path": display.get("icon", ""),
            "screenshot_path": mdata.get("screenshot", ""),
            "class_hash": class_hash,
            "race_hash": 0,  # Not available on DestinyInventoryItemDefinition
            "slot_hash": slot_hash,
            "piece_type": piece_type,
            "tier_type": tier_type,
            "is_exotic": tier_type == 6,  # tierType enum: 6 = Exotic
            "current_stats": current_stats,
            "base_stats": base_stats,
            "stat_tuning": stat_tuning,
            "mod_slots": sockets.get("sockets", []),
            "perk_slots": perks.get("perks", []),
            "masterwork_level": masterwork_level,
            "light_level_contribution": light_level,
            "equipped": equipped,
            "location": inv_item.location,
            "is_deleted": False,
            "deleted_at": None,
            "synced_at": now,
        },
    )


# ---------------------------------------------------------------------------
# Item-type sync functions
# ---------------------------------------------------------------------------


def _get_component_data(item_components: dict, component: str, instance_id: str) -> dict:
    """Safely fetch a component's data for an instance ID.

    Bungie wraps each component in a ``{"data": {...}}`` dict.
    """
    return item_components.get(component, {}).get("data", {}).get(instance_id, {})


def _upsert_inventory_item(
    profile: Any,
    item: dict,
    char_id: str,
    item_components: dict,
    now: datetime,
) -> Any:
    """Upsert an inventory_item row and return the model instance."""
    from ..armor.models import inventory_item

    instance_id: str = item.get("itemInstanceId", "")

    inv_item, _ = inventory_item.objects.update_or_create(
        profile=profile,
        item_hash=item.get("itemHash", 0),
        item_instance_id=instance_id,
        defaults={
            "membership_id": profile.membership_id,
            "character_id": char_id,
            "bucket_hash": item.get("bucketHash", 0),
            "location": item.get("location", 0),
            "quantity": item.get("quantity", 1),
            "acquisition_timestamp": _parse_timestamp(
                item.get("acquisitionTimestamp")
            ),
            "instance_data": _get_component_data(item_components, "instances", instance_id),
            "stats_data": _get_component_data(item_components, "stats", instance_id),
            "sockets_data": _get_component_data(item_components, "sockets", instance_id),
            "perks_data": _get_component_data(item_components, "perks", instance_id),
            "raw_item_data": item,
            "is_deleted": False,
            "deleted_at": None,
            "synced_at": now,
        },
    )

    # Upsert normalized item_instance row
    _upsert_item_instance(inv_item, profile, item_components, instance_id, now)

    return inv_item


def _seconds_ago_to_datetime(seconds_ago: int | None, now: datetime) -> datetime | None:
    """Convert a Bungie 'seconds ago' value to a UTC datetime.

    Bungie ItemInstances returns activity timestamps as seconds before the
    API call.  ``0`` means the field has never been set (maps to ``None``).
    """
    if not seconds_ago:
        return None
    try:
        return now - __import__("datetime").timedelta(seconds=seconds_ago)
    except (ValueError, TypeError):
        return None


def _upsert_item_instance(
    inv_item: Any,
    profile: Any,
    item_components: dict,
    instance_id: str,
    now: datetime,
) -> None:
    """Upsert a normalized item_instance row from the ItemInstances component."""
    from ..armor.models import item_instance

    raw = _get_component_data(item_components, "instances", instance_id)
    if not raw:
        return

    primary_stat = raw.get("primaryStat", {})
    energy = raw.get("energy", {})

    item_instance.objects.update_or_create(
        inventory_item=inv_item,
        defaults={
            "profile": profile,
            "primary_stat_value": primary_stat.get("value", 0),
            "primary_stat_max_value": primary_stat.get("maxValue", 0),
            "primary_stat_progress_to_next": primary_stat.get("progressToNextLevel", 0),
            "energy_capacity": energy.get("energyCapacity", 0),
            "energy_capacity_max": energy.get("energyCapacityMax", 0),
            "energy_type_hash": energy.get("energyTypeHash", 0),
            "last_equipped_at": _seconds_ago_to_datetime(
                raw.get("lastEquippedSecondsAgo"), now
            ),
            "last_used_at": _seconds_ago_to_datetime(
                raw.get("lastUsedSecondsAgo"), now
            ),
            "last_attuned_at": _seconds_ago_to_datetime(
                raw.get("lastAttunedSecondsAgo"), now
            ),
            "last_infused_at": _seconds_ago_to_datetime(
                raw.get("lastInfusedSecondsAgo"), now
            ),
            "last_engram_opened_at": _seconds_ago_to_datetime(
                raw.get("lastEngramOpenedSecondsAgo"), now
            ),
            "raw_instance_data": raw,
            "synced_at": now,
        },
    )


def _sync_armor_for_item(
    inv_item: Any,
    raw_item: dict,
    item_components: dict,
    now: datetime,
    profile: Any,
) -> bool:
    """Sync a single armor piece from an inventory_item.

    Returns True if the armor_piece was created/updated, False otherwise.
    """
    instance_id: str = inv_item.item_instance_id
    stats = _get_component_data(item_components, "stats", instance_id)
    sockets = _get_component_data(item_components, "sockets", instance_id)
    perks = _get_component_data(item_components, "perks", instance_id)
    instance = _get_component_data(item_components, "instances", instance_id)

    try:
        _sync_armor_piece(inv_item, raw_item, stats, sockets, perks, instance, now, profile)
        return True
    except Exception as exc:
        _log.warning("Failed to sync armor piece %s: %s", instance_id, exc)
        return False


def _soft_delete_stale_armor(
    profile: Any,
    seen_armor_instance_ids: set[str],
    now: datetime,
) -> int:
    """Soft-delete armor pieces no longer present in the inventory.

    Returns the number of pieces soft-deleted.
    """
    from ..armor.models import armor_piece

    stale = armor_piece.objects.filter(
        profile=profile,
        is_deleted=False,
    ).exclude(
        inventory_item__item_instance_id__in=seen_armor_instance_ids
    )
    count = 0
    for piece in stale:
        piece.is_deleted = True
        piece.deleted_at = now
        piece.save(update_fields=["is_deleted", "deleted_at"])
        piece.inventory_item.is_deleted = True
        piece.inventory_item.deleted_at = now
        piece.inventory_item.save(update_fields=["is_deleted", "deleted_at"])
        count += 1
    return count


def sync_armor_inventory(
    profile: Any,
    armor_item_hashes: frozenset[int],
    all_items: list[tuple[dict, str]],
    item_components: dict,
    now: datetime,
) -> tuple[int, int]:
    """Process all armor items and return (armor_synced, soft_deleted).

    ``all_items`` is a flat list of ``(item_dict, character_id)`` tuples
    gathered from both characterEquipment and characterInventories.

    Armor identification uses ``itemHash`` against a pre-computed set of
    armor item hashes from the manifest (via ``equipmentSlotTypeHash``),
    which works reliably for both equipped and vault items.
    """
    armor_synced = 0
    seen_armor_instance_ids: set[str] = set()

    for item, char_id in all_items:
        item_hash: int = item.get("itemHash", 0)
        if item_hash not in armor_item_hashes:
            continue

        inv_item = _upsert_inventory_item(profile, item, char_id, item_components, now)
        seen_armor_instance_ids.add(item.get("itemInstanceId", ""))
        if _sync_armor_for_item(inv_item, item, item_components, now, profile):
            armor_synced += 1

    soft_deleted = _soft_delete_stale_armor(profile, seen_armor_instance_ids, now)
    return armor_synced, soft_deleted


# ---------------------------------------------------------------------------
# Main sync entry point
# ---------------------------------------------------------------------------


def sync_user_inventory(
    profile: Any,
    token: dict[str, Any],
) -> dict[str, Any]:
    """Fetch the user's Bungie inventory and sync to inventory_item + armor_piece.

    Callable from python_shell.sh:
        from destiny_manager.server.armor.service import sync_user_inventory
        from destiny_manager.server.armor.models import bungie_profile
        p = bungie_profile.objects.first()
        sync_user_inventory(p, p.get_token())
    """
    from ..bungie.service import fetch_user_inventory

    armor_item_hashes = _get_armor_item_hashes()
    result = fetch_user_inventory(
        profile.membership_type,
        profile.membership_id,
        token,
        profile=profile,
    )

    if result["status_code"] != 200:
        return {"status": "error", "detail": str(result.get("response", ""))}

    response = result["response"].get("Response", {})
    now = datetime.now(timezone.utc)

    # Flatten all items (equipment + vault + profile inventories) into a single list
    all_items: list[tuple[dict, str]] = []
    for source in (
        response.get("characterEquipment", {}).get("data", {}),
        response.get("characterInventories", {}).get("data", {}),
    ):
        for char_id, char_data in source.items():
            for item in char_data.get("items", []):
                all_items.append((item, char_id))
        
    for source in (
        response.get("profileInventory", {}).get("data", {}),
    ):
        for item in source.get("items", []):
            all_items.append((item, "vault"))

    item_components = response.get("itemComponents", {})

    # --- Sync armor items ---
    armor_synced, soft_deleted = sync_armor_inventory(
        profile, armor_item_hashes, all_items, item_components, now
    )

    # --- Sync non-armor items ---
    items_synced = 0
    for item, char_id in all_items:
        if item.get("itemHash", 0) in armor_item_hashes:
            continue
        _upsert_inventory_item(profile, item, char_id, item_components, now)
        items_synced += 1

    profile.last_synced_at = now
    profile.save(update_fields=["last_synced_at", "updated_at"])

    return {
        "status": "success",
        "items_synced": items_synced,
        "armor_synced": armor_synced,
        "soft_deleted": soft_deleted,
    }


def get_user_armor(
    profile: Any,
    class_hashes: Optional[list[int]] = None,
    piece_type: Optional[int] = None,
    equipped_only: bool = False,
    include_deleted: bool = False,
) -> list[dict]:
    """Return normalized armor pieces for a user with optional filters.

    Resolves tier_name and slot_name from manifest in bulk (no N+1 queries).
    """
    from ..armor.models import armor_piece
    from ..manifest.models import manifest as Manifest

    qs = armor_piece.objects.filter(profile=profile)
    if include_deleted:
        qs = qs.filter(is_deleted=True)
    else:
        qs = qs.filter(is_deleted=False)
    if class_hashes:
        qs = qs.filter(class_hash__in=class_hashes)
    if piece_type is not None:
        qs = qs.filter(piece_type=piece_type)
    if equipped_only:
        qs = qs.filter(equipped=True)

    qs = qs.order_by("-is_exotic", "-light_level_contribution", "item_name")

    tier_map: dict[int, str] = {
        r.hash_id: r.name
        for r in Manifest.objects.filter(table="DestinyItemTierTypeDefinition")
    }
    slot_map: dict[int, str] = {
        r.hash_id: r.name
        for r in Manifest.objects.filter(
            table="DestinyInventoryBucketDefinition",
            name__in=_ARMOR_SLOT_NAMES,
        )
    }

    return [
        {
            "id": piece.armor_piece_id,
            "item_definition_id": piece.item_definition_id,
            "item_hash": piece.item_hash,
            "item_name": piece.item_name,
            "icon_path": piece.icon_path,
            "class_hash": piece.class_hash,
            "slot_hash": piece.slot_hash,
            "slot_name": slot_map.get(piece.slot_hash, ""),
            "piece_type": piece.piece_type,
            "tier_type": piece.tier_type,
            "tier_name": tier_map.get(piece.tier_type, ""),
            "is_exotic": piece.is_exotic,
            "current_stats": piece.current_stats,
            "base_stats": piece.base_stats,
            "stat_tuning": piece.stat_tuning,
            "set_bonus": piece.set_bonus,
            "mod_slots": piece.mod_slots,
            "perk_slots": piece.perk_slots,
            "masterwork_level": piece.masterwork_level,
            "light_level_contribution": piece.light_level_contribution,
            "equipped": piece.equipped,
            "location": piece.location,
            "is_deleted": piece.is_deleted,
            "deleted_at": piece.deleted_at.isoformat() if piece.deleted_at else None,
        }
        for piece in qs
    ]


def get_class_definitions() -> list[dict]:
    """Get Destiny 2 class definitions (Titan, Hunter, Warlock) from manifest."""
    from ..manifest.models import manifest as Manifest

    return [
        {
            "class_hash": r.hash_id,
            "class_name": r.name,
            "icon_path": r.thumbnail_image,
        }
        for r in Manifest.objects.filter(
            table="DestinyClassDefinition"
        ).order_by("name")
    ]


def get_slot_definitions() -> list[dict]:
    """Get armor slot definitions from DestinyInventoryBucketDefinition."""
    from ..manifest.models import manifest as Manifest

    return [
        {
            "slot_hash": r.hash_id,
            "slot_name": r.name,
            "icon_path": r.thumbnail_image,
        }
        for r in Manifest.objects.filter(
            table="DestinyInventoryBucketDefinition",
            name__in=_ARMOR_SLOT_NAMES,
        ).order_by("name")
    ]


def get_stat_definitions() -> list[dict]:
    """Get the 6 core armor stat definitions from DestinyStatDefinition.

    Bungie's manifest contains duplicate stat definitions with the same name
    but different hashes (e.g., one set for armor, one for general stats).
    To pick the correct hashes, we cross-reference with actual armor pieces
    in the database to find which stat hashes appear in current_stats.
    """
    from ..manifest.models import manifest as Manifest

    # Canonical display order for the 6 core armor stats
    _STAT_DISPLAY_ORDER = [
        "Super", "Health", "Grenade", "Melee", "Class", "Weapons",
    ]


    # Build a mapping of stat_name -> list of (hash_id, manifest_row)
    # from ALL DestinyStatDefinition rows
    name_to_rows: dict[str, list] = {}
    for r in Manifest.objects.filter(table="DestinyStatDefinition").exclude(name__exact=""):
        data = r.data or {}
        display = data.get("displayProperties", {})
        name = r.name or display.get("name", "")
        if name:
            name_to_rows.setdefault(name, []).append(r)

    # Find which hashes actually appear on armor pieces by sampling
    # current_stats keys from the database
    from ..armor.models import armor_piece
    sample_hashes: set[str] = set()
    for piece in armor_piece.objects.filter(is_deleted=False).values_list("current_stats", flat=True)[:50]:
        if isinstance(piece, dict):
            sample_hashes.update(piece.keys())

    # For each stat name, pick the hash that appears in actual armor data
    result: list[dict] = []
    for target_name in _STAT_DISPLAY_ORDER:
        rows = name_to_rows.get(target_name, [])
        if not rows:
            continue

        # Prefer the row whose hash_id appears in real armor current_stats
        matched_row = None
        for row in rows:
            if str(row.hash_id) in sample_hashes:
                matched_row = row
                break

        # Fall back to first row if no match found
        if not matched_row:
            matched_row = rows[0]

        data = matched_row.data or {}
        display = data.get("displayProperties", {})
        abbrev = display.get("abbreviation") or (target_name[:3].upper() if target_name else "?")
        result.append({
            "stat_hash": matched_row.hash_id,
            "stat_name": target_name,
            "stat_abbrev": abbrev,
        })

    return result


def get_armor_piece_by_index(pieces: list[ArmorPieceData], item_id: int) -> ArmorPieceData | None:
    """Return the armor piece at 1-based index ``item_id``."""
    if item_id < 1 or item_id > len(pieces):
        return None
    return pieces[item_id - 1]
