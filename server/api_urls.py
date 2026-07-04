"""NinjaAPI instance and router wiring for destiny_manager."""

from django.urls import path
from ninja import NinjaAPI

from .api.armor_api import armor_router
from .api.auth_api import auth_router
from .api.bungie_api import bungie_router
from .api.manifest_api import manifest_router
from .bungie.api import bungio_api_router

destiny_api = NinjaAPI(urls_namespace="destiny_manager_api")
destiny_api.add_router("/manifest/", manifest_router)
destiny_api.add_router("/armor/", armor_router)
destiny_api.add_router("/auth/", auth_router)
destiny_api.add_router("/bungie/", bungie_router)
destiny_api.add_router("/bungio/", bungio_api_router)

urlpatterns = [
    path("", destiny_api.urls),
]
