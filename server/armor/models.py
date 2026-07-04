"""Inventory sync models for Destiny 2 armor pipeline.

Models:
    bungie_profile       — Persistent Bungie account + encrypted OAuth token
    bungie_api_log       — Audit trail for every Bungie API call
    inventory_item       — Raw per-item snapshot from inventory sync
    item_instance        — Normalized Bungie ItemInstances component data
    armor_piece          — Normalized armor data extracted from inventory_item
"""

from django.db import models

from core.models import BaseModel


# ---------------------------------------------------------------------------
# Encryption mixin — drop this mixin to remove encryption without changing
# the rest of the model or its callers.
# ---------------------------------------------------------------------------

class EncryptedTokenMixin:
    """Provides encrypt/decrypt helpers for the OAuth refresh token.

    Uses Django SECRET_KEY to derive a Fernet key (AES-128 in CBC+HMAC).
    To remove encryption later: delete this mixin from the inheritance chain
    and replace the field declaration with a plain TextField.
    """

    def _encrypt_token(self, plaintext: str) -> str:
        from django.conf import settings
        from cryptography.fernet import Fernet
        import base64
        import hashlib

        raw = settings.SECRET_KEY.encode()
        key = base64.urlsafe_b64encode(hashlib.sha256(raw).digest())
        return Fernet(key).encrypt(plaintext.encode()).decode()

    def _decrypt_token(self, ciphertext: str) -> str:
        from django.conf import settings
        from cryptography.fernet import Fernet
        import base64
        import hashlib

        raw = settings.SECRET_KEY.encode()
        key = base64.urlsafe_b64encode(hashlib.sha256(raw).digest())
        return Fernet(key).decrypt(ciphertext.encode()).decode()


# ---------------------------------------------------------------------------
# bungie_profile — persistent Bungie account + encrypted refresh token
# ---------------------------------------------------------------------------

class bungie_profile(EncryptedTokenMixin, BaseModel):
    """One row per Bungie account. Source of truth for identity and OAuth token."""

    membership_id = models.CharField(max_length=30, unique=True)
    membership_type = models.SmallIntegerField()
    display_name = models.CharField(max_length=255)
    icon_path = models.TextField(blank=True, default="")
    encrypted_refresh_token = models.TextField(blank=True, default="")
    token_expires_at = models.DateTimeField(blank=True, null=True)
    last_synced_at = models.DateTimeField(blank=True, null=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        indexes = [
            models.Index(fields=["is_active"]),
        ]

    def __str__(self) -> str:
        return f"{self.display_name} ({self.membership_id})"

    def save_token(self, token: dict) -> None:
        """Encrypt and persist the full OAuth token dict as JSON."""
        import json
        import datetime
        from django.utils import timezone

        self.encrypted_refresh_token = self._encrypt_token(json.dumps(token))
        expires_in = token.get("expires_in")
        if expires_in:
            self.token_expires_at = timezone.now() + datetime.timedelta(
                seconds=int(expires_in)
            )
        self.save(update_fields=[
            "encrypted_refresh_token", "token_expires_at", "updated_at",
        ])

    def get_token(self) -> dict:
        """Decrypt and return the stored OAuth token dict."""
        import json

        if not self.encrypted_refresh_token:
            return {}
        return json.loads(self._decrypt_token(self.encrypted_refresh_token))


# ---------------------------------------------------------------------------
# bungie_api_log — one row per Bungie API call
# ---------------------------------------------------------------------------

class bungie_api_log(BaseModel):
    """Audit trail for all Bungie API calls. Used for debugging and rate-limit monitoring."""

    profile = models.ForeignKey(
        bungie_profile,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="api_logs",
    )
    endpoint = models.TextField()
    http_method = models.CharField(max_length=10)
    request_body = models.JSONField(default=dict, blank=True)
    response_status_code = models.SmallIntegerField()
    response_time_ms = models.PositiveIntegerField()
    rate_limit_remaining = models.SmallIntegerField(blank=True, null=True)
    rate_limit_reset_at = models.DateTimeField(blank=True, null=True)
    request_timestamp = models.DateTimeField()

    class Meta:
        indexes = [
            models.Index(fields=["profile", "request_timestamp"]),
            models.Index(fields=["response_status_code"]),
            models.Index(fields=["request_timestamp"]),
        ]

    def __str__(self) -> str:
        return f"{self.http_method} {self.endpoint} [{self.response_status_code}]"


# ---------------------------------------------------------------------------
# inventory_item — raw per-item snapshot from Bungie inventory sync
# ---------------------------------------------------------------------------

class inventory_item(BaseModel):
    """One row per item in the user's Destiny 2 inventory (vault + equipped)."""

    profile = models.ForeignKey(
        bungie_profile,
        on_delete=models.CASCADE,
        related_name="inventory_items",
    )
    membership_id = models.CharField(max_length=30)
    character_id = models.CharField(max_length=30, blank=True)
    item_hash = models.BigIntegerField()
    item_instance_id = models.CharField(max_length=50, blank=True)
    bucket_hash = models.BigIntegerField()
    slot_hash = models.BigIntegerField(blank=True, null=True)
    location = models.SmallIntegerField()
    quantity = models.PositiveIntegerField(default=1)
    acquisition_timestamp = models.DateTimeField()
    equipped_timestamp = models.DateTimeField(blank=True, null=True)
    instance_data = models.JSONField(default=dict)
    stats_data = models.JSONField(default=dict)
    sockets_data = models.JSONField(default=dict)
    perks_data = models.JSONField(default=dict)
    raw_item_data = models.JSONField(default=dict)
    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(blank=True, null=True)
    synced_at = models.DateTimeField()

    class Meta:
        indexes = [
            models.Index(fields=["profile", "character_id"]),
            models.Index(fields=["profile", "bucket_hash"]),
            models.Index(fields=["item_hash"]),
            models.Index(fields=["is_deleted", "deleted_at"]),
            models.Index(fields=["synced_at"]),
        ]

    def __str__(self) -> str:
        return f"Item #{self.item_hash} ({self.membership_id})"


# ---------------------------------------------------------------------------
# item_instance — normalized Bungie ItemInstances component (300) data
# ---------------------------------------------------------------------------

class item_instance(BaseModel):
    """Per-instance data from Bungie ItemInstances component (300).

    One row per unique item instance. Links to inventory_item via a unique
    FK. Captures light level, masterwork energy, and activity timestamps
    from the Bungie API so they are queryable without JSON extraction.
    """

    inventory_item = models.ForeignKey(
        inventory_item,
        on_delete=models.CASCADE,
        related_name="instance",
        unique=True,
    )
    profile = models.ForeignKey(
        bungie_profile,
        on_delete=models.CASCADE,
        related_name="item_instances",
    )

    # Primary stat (Light / Power level contribution)
    primary_stat_value = models.SmallIntegerField(default=0)
    primary_stat_max_value = models.SmallIntegerField(default=0)
    primary_stat_progress_to_next = models.SmallIntegerField(default=0)

    # Masterwork energy
    energy_capacity = models.SmallIntegerField(default=0)
    energy_capacity_max = models.SmallIntegerField(default=0)
    energy_type_hash = models.BigIntegerField(default=0)

    # Activity timestamps — Bungie returns seconds-ago; converted to UTC at sync time
    last_equipped_at = models.DateTimeField(blank=True, null=True)
    last_used_at = models.DateTimeField(blank=True, null=True)
    last_attuned_at = models.DateTimeField(blank=True, null=True)
    last_infused_at = models.DateTimeField(blank=True, null=True)
    last_engram_opened_at = models.DateTimeField(blank=True, null=True)

    # Raw Bungie ItemInstances payload (fallback / debugging)
    raw_instance_data = models.JSONField(default=dict)

    synced_at = models.DateTimeField()

    class Meta:
        indexes = [
            models.Index(fields=["profile", "synced_at"]),
            models.Index(fields=["primary_stat_value"]),
        ]

    def __str__(self) -> str:
        return f"Instance {self.inventory_item.item_instance_id} (PL {self.primary_stat_value})"


# ---------------------------------------------------------------------------
# armor_piece — normalized armor data with manifest enrichment
# ---------------------------------------------------------------------------

class armor_piece(BaseModel):
    """Normalized armor extracted from inventory_item + manifest lookup."""

    inventory_item = models.ForeignKey(
        inventory_item,
        on_delete=models.CASCADE,
        related_name="armor_pieces",
    )
    profile = models.ForeignKey(
        bungie_profile,
        on_delete=models.CASCADE,
        related_name="armor_pieces",
    )
    item_definition = models.ForeignKey(
        "destiny_manager.manifest",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        limit_choices_to={"table": "DestinyInventoryItemDefinition"},
        related_name="armor_pieces",
    )
    membership_id = models.CharField(max_length=30)
    character_id = models.CharField(max_length=30, blank=True)
    item_hash = models.BigIntegerField()
    item_name = models.CharField(max_length=255)
    item_description = models.TextField(blank=True)
    icon_path = models.TextField(blank=True)
    screenshot_path = models.TextField(blank=True)
    class_hash = models.BigIntegerField()
    race_hash = models.BigIntegerField()
    slot_hash = models.BigIntegerField()
    piece_type = models.SmallIntegerField()
    tier_type = models.SmallIntegerField()
    is_exotic = models.BooleanField(default=False)
    current_stats = models.JSONField(default=dict)
    base_stats = models.JSONField(default=dict)
    stat_tuning = models.JSONField(default=dict)
    set_bonus = models.JSONField(default=dict, blank=True)
    mod_slots = models.JSONField(default=list)
    perk_slots = models.JSONField(default=list)
    masterwork_level = models.SmallIntegerField(default=0)
    light_level_contribution = models.SmallIntegerField(default=0)
    equipped = models.BooleanField(default=False)
    location = models.SmallIntegerField()
    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(blank=True, null=True)
    synced_at = models.DateTimeField()

    class Meta:
        indexes = [
            models.Index(fields=["profile"]),
            models.Index(fields=["profile", "class_hash"]),
            models.Index(fields=["profile", "slot_hash"]),
            models.Index(fields=["profile", "piece_type"]),
            models.Index(fields=["is_exotic"]),
            models.Index(fields=["equipped"]),
            models.Index(fields=["is_deleted", "deleted_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.item_name} ({self.membership_id})"
