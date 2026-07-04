"""Compatibility task module for Celery autodiscovery.

Task implementations are in feature subfolders:
- armor/tasks.py
"""

from .armor.tasks import generate_armor_task, purge_deleted_inventory_task

__all__ = [
    "generate_armor_task",
    "purge_deleted_inventory_task",
]
