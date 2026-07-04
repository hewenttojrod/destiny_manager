"""Manifest model for Bungie Destiny 2 manifest records."""

from django.db import models

from core.models import BaseModel


class manifest(BaseModel):
    """One row per Bungie Destiny 2 manifest record."""

    hash_id = models.BigIntegerField()
    table = models.CharField(max_length=100)
    data = models.JSONField(default=dict, blank=True, null=True)
    thumbnail_image = models.TextField(blank=True, default="")
    name = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["hash_id", "table"],
                name="unique_destiny_manifest_record",
            )
        ]
        indexes = [
            models.Index(fields=["table"], name="destiny_manifest_table_idx"),
            models.Index(fields=["hash_id"], name="destiny_manifest_hash_id_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.table} #{self.hash_id} - {self.name}"
