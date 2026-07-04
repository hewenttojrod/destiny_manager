"""Module registration metadata for destiny_manager."""

from src.registry.module_registration import ModuleRegistration


MODULE_REGISTRATION = ModuleRegistration(
    name="destiny_manager",
    app_config="server.apps.DestinyManagerConfig",
    urls="server.urls",
    api_router="server.api_urls",
    schedule_task=None,
    schedule_interval_seconds=None,
)
