"""Django-Ninja router for Bungie API proxy endpoints."""

import re

from ninja import Router, Schema
from ninja.errors import HttpError

from ..auth.service import get_token_from_session, is_token_valid
from ..bungie.service import bungie_api_call

bungie_router = Router()


class BungieApiCallIn(Schema):
    endpoint: str
    method: str = "GET"
    components: list[int] = []


class BungieApiOut(Schema):
    status_code: int
    url: str
    response: dict


class BungieComponentOut(Schema):
    value: int
    label: str


def _humanize_component_name(name: str) -> str:
    """Convert enum key names like CharacterEquipment to Character Equipment."""
    name = name[:-1] if name.endswith("_") else name
    return re.sub(r"(?<!^)([A-Z])", r" \1", name)


@bungie_router.get("/components/", response=list[BungieComponentOut])
def list_bungie_components(request) -> list[BungieComponentOut]:
    """List all DestinyComponentType enum values for dynamic client rendering."""
    from ..bungie.enums import DestinyComponentType

    return [
        BungieComponentOut(value=int(component.value), label=_humanize_component_name(component.name))
        for component in DestinyComponentType
    ]


@bungie_router.post("/call/", response=BungieApiOut)
def proxy_bungie_call(request, payload: BungieApiCallIn) -> BungieApiOut:
    """Proxy a Bungie API call through our server (handles OAuth token from session)."""
    token = get_token_from_session(request)
    if not is_token_valid(token):
        raise HttpError(401, "Not authenticated — complete Bungie OAuth first")

    result = bungie_api_call(
        method=payload.method,
        endpoint=payload.endpoint,
        token=token,
        components=payload.components or None,
    )
    return BungieApiOut(**result)
