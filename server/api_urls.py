"""NinjaAPI instances and router wiring for destiny_manager.

Uses a programmatic factory to create separate NinjaAPI instances for each
logical subtree. This ensures each subtree gets its own independent Swagger
documentation page (e.g., /api/destiny_manager/auth/docs).
"""

from django.urls import path, include
from ninja import NinjaAPI

from .api.armor_api import armor_router
from .api.auth_api import auth_router
from .api.bungie_api import bungie_router
from .api.manifest_api import manifest_router
from .bungie.api import bungio_api_router


# ---------------------------------------------------------------------------
# API Subtree Registry
# ---------------------------------------------------------------------------

API_SUBTREES = [
    {"prefix": "auth", "router": auth_router, "title": "Auth API"},
    {"prefix": "armor", "router": armor_router, "title": "Armor API"},
    {"prefix": "bungie", "router": bungie_router, "title": "Bungie API"},
    {"prefix": "manifest", "router": manifest_router, "title": "Manifest API"},
    {"prefix": "bungio", "router": bungio_api_router, "title": "Bungio API"},
]

# ---------------------------------------------------------------------------
# Programmatic NinjaAPI Factory
# ---------------------------------------------------------------------------

api_instances = []
for config in API_SUBTREES:
    prefix = config["prefix"]
    api = NinjaAPI(
        title=config["title"],
        description=f"Destiny Manager {prefix.title()} API",
        urls_namespace=f"destiny_manager_{prefix}",
    )
    # Mount the specific router at the root of this instance
    api.add_router("", config["router"])
    api_instances.append((prefix, api))

# ---------------------------------------------------------------------------
# URL Configuration
# ---------------------------------------------------------------------------

# api.urls returns a 3-tuple (urlpatterns, app_name, namespace)
# include() only accepts a 2-tuple, so we unpack it properly
urlpatterns = [
    path(
        f"{prefix}/",
        include((api.urls[0], api.urls[1]), namespace=api.urls[2]),
    )
    for prefix, api in api_instances
]
