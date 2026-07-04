"""OAuth authentication service for Bungie API.

Credentials (API key, client ID, client secret) are stored in a .env file at the
module root so they never end up in version control.  OAuth access tokens are
still managed in the Django session.
"""

import os
from pathlib import Path
from typing import Any, Optional

# ---------------------------------------------------------------------------
# .env helpers
# ---------------------------------------------------------------------------

# Resolve the .env file: <module_root>/.env
_MODULE_ROOT = Path(__file__).resolve().parent.parent.parent  # destiny_manager/
_ENV_PATH = _MODULE_ROOT / ".env"

# Simple in-memory cache so we don't re-parse the file on every call.
_env_cache: dict[str, str] | None = None
_env_mtime: float = 0


def _load_env() -> dict[str, str]:
    """Parse the .env file into a dict.  Skips blanks and comments.

    The cache is invalidated automatically if the file is modified on disk
    (e.g., by an external process or manual edit).
    """
    global _env_cache, _env_mtime
    try:
        current_mtime = _ENV_PATH.stat().st_mtime
    except FileNotFoundError:
        current_mtime = 0

    if _env_cache is not None and current_mtime == _env_mtime:
        return _env_cache

    result: dict[str, str] = {}
    if _ENV_PATH.exists():
        for line in _ENV_PATH.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" in line:
                key, _, value = line.partition("=")
                result[key.strip()] = value.strip()
    _env_cache = result
    _env_mtime = current_mtime
    return result


def _save_env(updates: dict[str, str]) -> None:
    """Write *updates* into the .env file, preserving existing keys and comments."""
    global _env_cache
    current = _load_env()
    current.update(updates)
    # Rebuild file content: keep header comments, then write all keys
    header_lines: list[str] = []
    if _ENV_PATH.exists():
        for line in _ENV_PATH.read_text().splitlines():
            if line.strip().startswith("#") or line.strip() == "":
                header_lines.append(line)
            else:
                break
    with open(_ENV_PATH, "w") as f:
        for h in header_lines:
            f.write(h + "\n")
        for key, value in current.items():
            f.write(f"{key}={value}\n")
    _env_cache = current


def _get_credential(name: str) -> str:
    """Return a Bungie credential from the .env file (falls back to os.environ)."""
    return _load_env().get(name, "") or os.environ.get(name, "")


# ---------------------------------------------------------------------------
# Public credential helpers
# ---------------------------------------------------------------------------

def get_bungie_credentials() -> dict[str, str]:
    """Return all Bungie credentials with values masked (for display)."""
    raw = {
        "BUNGIE_API_KEY": _get_credential("BUNGIE_API_KEY"),
        "BUNGIE_CLIENT_ID": _get_credential("BUNGIE_CLIENT_ID"),
        "BUNGIE_CLIENT_SECRET": _get_credential("BUNGIE_CLIENT_SECRET"),
    }
    return raw


def get_bungie_credentials_masked() -> dict[str, str]:
    """Return credentials with values masked for safe display."""
    raw = get_bungie_credentials()
    masked: dict[str, str] = {}
    for key, value in raw.items():
        if value:
            masked[key] = value[:4] + "•" * min(len(value) - 4, 12)
        else:
            masked[key] = ""
    return masked


def save_bungie_credentials(
    api_key: str = "",
    client_id: str = "",
    client_secret: str = "",
) -> None:
    """Persist Bungie credentials to the .env file.

    Rejects values that look like masked placeholders (contain '\u2022') to prevent
    accidentally overwriting real credentials with masked display values.
    """
    # Guard against saving masked values back to disk
    for name, value in [("api_key", api_key), ("client_id", client_id), ("client_secret", client_secret)]:
        if value and "\u2022" in value:
            raise ValueError(f"Refusing to save masked {name} — paste the real value instead")

    updates: dict[str, str] = {}
    if api_key:
        updates["BUNGIE_API_KEY"] = api_key
    if client_id:
        updates["BUNGIE_CLIENT_ID"] = client_id
    if client_secret:
        updates["BUNGIE_CLIENT_SECRET"] = client_secret
    if updates:
        _save_env(updates)


def clear_bungie_credentials() -> None:
    """Remove Bungie credentials from the .env file."""
    _save_env({
        "BUNGIE_API_KEY": "",
        "BUNGIE_CLIENT_ID": "",
        "BUNGIE_CLIENT_SECRET": "",
    })


def has_bungie_credentials() -> bool:
    """Check whether all three Bungie credentials are configured."""
    creds = get_bungie_credentials()
    return all([creds["BUNGIE_API_KEY"], creds["BUNGIE_CLIENT_ID"], creds["BUNGIE_CLIENT_SECRET"]])


# ---------------------------------------------------------------------------
# OAuth constants
# ---------------------------------------------------------------------------

OAUTH_TOKEN_URL: str = "https://www.bungie.net/platform/app/oauth/token"
OAUTH_AUTH_URL: str = "https://www.bungie.net/en/OAuth/Authorize"


# ---------------------------------------------------------------------------
# OAuth helpers (use .env credentials)
# ---------------------------------------------------------------------------

def get_oauth_auth_url(redirect_url: str) -> str:
    """Build the Bungie OAuth authorization URL."""
    from requests_oauthlib import OAuth2Session

    client_id = _get_credential("BUNGIE_CLIENT_ID")
    session = OAuth2Session(client_id=client_id, redirect_uri=redirect_url)
    auth_url, _ = session.authorization_url(OAUTH_AUTH_URL)
    return auth_url


def exchange_code_for_token(redirect_url: str, authorization_response: str) -> dict[str, Any]:
    """Exchange OAuth authorization code for access token."""
    from requests_oauthlib import OAuth2Session

    client_id = _get_credential("BUNGIE_CLIENT_ID")
    client_secret = _get_credential("BUNGIE_CLIENT_SECRET")
    session = OAuth2Session(client_id=client_id, redirect_uri=redirect_url)
    token: dict[str, Any] = session.fetch_token(
        token_url=OAUTH_TOKEN_URL,
        client_id=client_id,
        client_secret=client_secret,
        authorization_response=authorization_response,
    )
    return token


def refresh_token(token: dict[str, Any]) -> dict[str, Any]:
    """Refresh an expired OAuth token."""
    from requests_oauthlib import OAuth2Session

    client_id = _get_credential("BUNGIE_CLIENT_ID")
    client_secret = _get_credential("BUNGIE_CLIENT_SECRET")
    session = OAuth2Session(client_id=client_id, token=token)
    new_token: dict[str, Any] = session.refresh_token(
        token_url=OAUTH_TOKEN_URL,
        client_id=client_id,
        client_secret=client_secret,
    )
    return new_token


# ---------------------------------------------------------------------------
# Session token helpers (unchanged)
# ---------------------------------------------------------------------------

def is_token_valid(token: Optional[dict[str, Any]]) -> bool:
    """Check if token dict is non-empty and has an access_token."""
    return bool(token and token.get("access_token"))


def store_token_in_session(request: Any, token: dict[str, Any]) -> None:
    """Store OAuth token in Django session."""
    request.session["bungie_oauth_token"] = token
    request.session.modified = True


def get_token_from_session(request: Any) -> Optional[dict[str, Any]]:
    """Retrieve OAuth token from Django session."""
    return request.session.get("bungie_oauth_token")


def clear_token_from_session(request: Any) -> None:
    """Clear OAuth token from Django session."""
    request.session.pop("bungie_oauth_token", None)
    request.session.modified = True


# ---------------------------------------------------------------------------
# Profile persistence helpers — require bungie_profile model (Task 1)
# ---------------------------------------------------------------------------

def get_profile_from_session(request: Any) -> Optional[Any]:
    """Resolve the current user's bungie_profile from the Django session.

    Session stores bungie_profile_id set by store_profile_in_session().
    Returns None if no profile is associated with the session.
    """
    from ..armor.models import bungie_profile

    profile_id = request.session.get("bungie_profile_id")
    if not profile_id:
        return None
    try:
        return bungie_profile.objects.get(
            bungie_profile_id=profile_id, is_active=True
        )
    except bungie_profile.DoesNotExist:
        return None


def store_profile_in_session(request: Any, profile: Any) -> None:
    """Store the bungie_profile_id in the Django session."""
    request.session["bungie_profile_id"] = profile.bungie_profile_id
    request.session.modified = True


def get_or_create_bungie_profile(
    token: dict[str, Any],
    request: Any,
) -> Any:
    """Fetch current Bungie user info and create/update the bungie_profile record.

    Calls /User/GetMembershipsForCurrentUser/ to get membership_id,
    membership_type, and display_name. Creates a new bungie_profile or updates
    an existing one, then stores profile_id and token.

    Returns the bungie_profile instance. Raises ValueError on API failure.
    """
    from ..armor.models import bungie_profile as BungieProfile
    from ..bungie.service import bungie_api_call

    result = bungie_api_call(
        "GET",
        "User/GetMembershipsForCurrentUser/",
        token,
        refresh_on_expiry=False,
    )
    if result["status_code"] != 200:
        raise ValueError(
            f"Failed to fetch Bungie user info: {result['response']}"
        )

    resp = result["response"].get("Response", {})

    # Prefer the primaryMembershipId; fall back to first destiny membership
    destiny_memberships = resp.get("destinyMemberships", [])
    primary_id = resp.get("primaryMembershipId", "")
    primary = next(
        (m for m in destiny_memberships if m.get("membershipId") == primary_id),
        destiny_memberships[0] if destiny_memberships else None,
    )
    if not primary:
        raise ValueError("No Destiny memberships found for this account")

    membership_id: str = primary["membershipId"]
    membership_type: int = primary["membershipType"]
    display_name: str = primary.get("displayName", "") or primary.get(
        "bungieGlobalDisplayName", ""
    )
    icon_path: str = primary.get("iconPath", "")

    profile, _ = BungieProfile.objects.update_or_create(
        membership_id=membership_id,
        defaults={
            "membership_type": membership_type,
            "display_name": display_name,
            "icon_path": icon_path,
            "is_active": True,
        },
    )
    profile.save_token(token)
    return profile
