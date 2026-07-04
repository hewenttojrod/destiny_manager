"""Django-Ninja router for Bungie OAuth auth endpoints."""

from typing import Optional

from ninja import Router, Schema
from ninja.errors import HttpError
from django.shortcuts import redirect

from ..auth.service import (
    clear_bungie_credentials,
    clear_token_from_session,
    exchange_code_for_token,
    get_bungie_credentials_masked,
    get_oauth_auth_url,
    get_or_create_bungie_profile,
    get_token_from_session,
    has_bungie_credentials,
    is_token_valid,
    save_bungie_credentials,
    store_profile_in_session,
    store_token_in_session,
)

auth_router = Router()


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class AuthStatusOut(Schema):
    authenticated: bool
    has_credentials: bool
    has_profile: bool = False
    display_name: str = ""
    membership_id: str = ""


class CredentialOut(Schema):
    BUNGIE_API_KEY: str
    BUNGIE_CLIENT_ID: str
    BUNGIE_CLIENT_SECRET: str


class CredentialIn(Schema):
    BUNGIE_API_KEY: str = ""
    BUNGIE_CLIENT_ID: str = ""
    BUNGIE_CLIENT_SECRET: str = ""


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@auth_router.get("/status/", response=AuthStatusOut)
def auth_status(request) -> AuthStatusOut:
    """Check if the current session has a valid Bungie OAuth token and profile."""
    from ..auth.service import get_profile_from_session
    token = get_token_from_session(request)
    profile = get_profile_from_session(request)
    return AuthStatusOut(
        authenticated=is_token_valid(token),
        has_credentials=has_bungie_credentials(),
        has_profile=profile is not None,
        display_name=profile.display_name if profile else "",
        membership_id=profile.membership_id if profile else "",
    )


@auth_router.get("/login-url/")
def get_login_url(request) -> dict:
    """Return the Bungie OAuth authorization URL."""
    redirect_url = request.build_absolute_uri("/api/destiny_manager/auth/callback/")
    auth_url = get_oauth_auth_url(redirect_url)
    return {"auth_url": auth_url}


@auth_router.get("/callback/")
def oauth_callback(request, code: Optional[str] = None) -> dict:
    """Handle OAuth callback — exchange code for token, persist profile."""
    if not code:
        raise HttpError(400, "No authorization code provided")
    redirect_url = request.build_absolute_uri("/api/destiny_manager/auth/callback/")
    authorization_response = request.build_absolute_uri()
    token = exchange_code_for_token(redirect_url, authorization_response)
    store_token_in_session(request, token)

    # Persist Bungie profile and store profile_id in session
    try:
        profile = get_or_create_bungie_profile(token, request)
        store_profile_in_session(request, profile)
    except ValueError:
        # Non-fatal: session has the token; profile persistence failed
        # The sync endpoint will return 401 and prompt re-auth if needed
        pass

    return redirect("/destiny_manager")


@auth_router.post("/logout/")
def logout(request) -> dict:
    """Clear the Bungie OAuth token from the current session."""
    clear_token_from_session(request)
    return {"message": "Logged out"}


@auth_router.get("/credentials/", response=CredentialOut)
def get_credentials(request) -> CredentialOut:
    """Return current Bungie credentials (values masked for safety)."""
    return CredentialOut(**get_bungie_credentials_masked())


@auth_router.post("/credentials/", response=dict)
def save_credentials(request, payload: CredentialIn) -> dict:
    """Save Bungie credentials to the .env file."""
    try:
        save_bungie_credentials(
            api_key=payload.BUNGIE_API_KEY,
            client_id=payload.BUNGIE_CLIENT_ID,
            client_secret=payload.BUNGIE_CLIENT_SECRET,
        )
    except ValueError as e:
        raise HttpError(400, str(e))
    return {"message": "Credentials saved"}


@auth_router.post("/credentials/clear/", response=dict)
def clear_credentials(request) -> dict:
    """Remove Bungie credentials from the .env file."""
    clear_bungie_credentials()
    return {"message": "Credentials cleared"}
