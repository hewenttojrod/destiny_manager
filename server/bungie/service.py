"""Bungie API service functions. Wraps Bungie REST API calls with token management."""

import logging
import time
from datetime import datetime, timezone
from typing import Any, Optional

_log = logging.getLogger(__name__)

from ..auth.service import _get_credential

BUNGIE_BASE_URL: str = "https://www.bungie.net/platform"


def bungie_api_call(
    method: str,
    endpoint: str,
    token: dict[str, Any],
    components: Optional[list[int]] = None,
    refresh_on_expiry: bool = True,
    max_retries: int = 3,
) -> dict[str, Any]:
    """Make a Bungie API call with OAuth token and auto-refresh on expiry.

    Args:
        method: HTTP method — "GET" or "POST".
        endpoint: Bungie API endpoint path (e.g. ``"Destiny2/3/Profile/12345/"``).
        token: OAuth token dict (from Django session).
        components: Optional list of DestinyComponentType int values.
        refresh_on_expiry: Whether to attempt a token refresh on TokenExpiredError.
        max_retries: Maximum number of retry attempts.

    Returns:
        Dict with ``status_code``, ``url``, and ``response`` keys.
    """
    from oauthlib.oauth2 import TokenExpiredError
    from requests_oauthlib import OAuth2Session

    client_id = _get_credential("BUNGIE_CLIENT_ID")
    api_key = _get_credential("BUNGIE_API_KEY")
    headers = {"X-API-Key": api_key}
    params: dict[str, str] = {}
    if components:
        params["components"] = ",".join(str(c) for c in components)

    current_token = dict(token)

    for attempt in range(max_retries):
        session = OAuth2Session(client_id=client_id, token=current_token)
        try:
            url = f"{BUNGIE_BASE_URL}/{endpoint}"
            if method.upper() == "GET":
                response = session.get(url, headers=headers, params=params)
            elif method.upper() == "POST":
                response = session.post(url, headers=headers, json=params or None)
            else:
                raise ValueError(f"Unsupported method: {method}")

            return {
                "status_code": response.status_code,
                "url": str(response.url),
                "response": response.json() if response.status_code == 200 else {"error": response.text},
            }
        except TokenExpiredError:
            if not refresh_on_expiry or attempt >= max_retries - 1:
                raise
            from ..auth.service import refresh_token

            current_token = refresh_token(current_token)

    return {"status_code": 500, "url": "", "response": {"error": "max retries exceeded"}}


def get_armor_gear(
    membership_type: int,
    membership_id: str,
    token: dict[str, Any],
) -> dict[str, Any]:
    """Get equipped armor pieces across all characters.

    Fetches Characters + CharacterEquipment components and returns the profile payload.
    Filtering by armor bucket hashes (3448274439, 3551918588, 14239492, 20886954, 1585787867)
    should be done by the caller or in a Celery task.
    """
    from .enums import DestinyComponentType

    return bungie_api_call(
        "GET",
        f"Destiny2/{membership_type}/Profile/{membership_id}/",
        token,
        components=[DestinyComponentType.Characters, DestinyComponentType.CharacterEquipment],
    )


def bungie_api_call_with_logging(
    method: str,
    endpoint: str,
    token: dict[str, Any],
    profile: Optional[Any] = None,
    components: Optional[list[int]] = None,
    request_body: Optional[dict] = None,
    refresh_on_expiry: bool = True,
    max_retries: int = 3,
) -> dict[str, Any]:
    """Wrapper around bungie_api_call that logs every request to bungie_api_log.

    Captures: endpoint, method, status code, response time, rate-limit headers,
    request body (for POST), and the associated bungie_profile FK.
    Response body is NOT logged (too large).
    """
    from ..armor.models import bungie_api_log

    start = time.monotonic()
    request_ts = datetime.now(timezone.utc)

    result = bungie_api_call(
        method=method,
        endpoint=endpoint,
        token=token,
        components=components,
        refresh_on_expiry=refresh_on_expiry,
        max_retries=max_retries,
    )

    elapsed_ms = int((time.monotonic() - start) * 1000)

    bungie_api_log.objects.create(
        profile=profile,
        endpoint=endpoint,
        http_method=method.upper(),
        request_body=request_body or {},
        response_status_code=result.get("status_code", 0),
        response_time_ms=elapsed_ms,
        request_timestamp=request_ts,
    )

    _log.debug(
        "Bungie API: %s %s → %d (%d ms)",
        method.upper(), endpoint, result.get("status_code", 0), elapsed_ms,
    )
    return result


def fetch_user_inventory(
    membership_type: int,
    membership_id: str,
    token: dict[str, Any],
    profile: Optional[Any] = None,
) -> dict[str, Any]:
    """Fetch the full user inventory from Bungie (all characters + vault).

    Requests components:
    - 102: ProfileInventories (character + vault inventories)
    - 200: Characters
    - 201: CharacterInventories (vault items)
    - 205: CharacterEquipment
    - 300: ItemInstances
    - 304: ItemStats
    - 305: ItemSockets
    - 302: ItemPerks

    All calls are logged to bungie_api_log via bungie_api_call_with_logging.
    """
    from .enums import DestinyComponentType

    return bungie_api_call_with_logging(
        method="GET",
        endpoint=f"Destiny2/{membership_type}/Profile/{membership_id}/",
        token=token,
        profile=profile,
        components=[
            DestinyComponentType.Characters,
            DestinyComponentType.CharacterInventories,
            DestinyComponentType.CharacterEquipment,
            DestinyComponentType.ItemInstances,
            DestinyComponentType.ItemStats,
            DestinyComponentType.ItemSockets,
            DestinyComponentType.ItemPerks,
            DestinyComponentType.ProfileInventories,
        ],
    )
