"""
JTech Tally Bridge - Google OAuth SSO (STUB)

Tier: Enterprise
Feature flag: sso_google_microsoft

IMPLEMENTATION STATUS: STUB
Requires:
- Google Cloud project
- OAuth 2.0 credentials (client_id, client_secret)
- django-allauth package
"""

from config.logging_config import get_logger

log = get_logger(__name__)


def is_configured() -> bool:
    import os
    return bool(os.environ.get("GOOGLE_OAUTH_CLIENT_ID"))


def get_login_url() -> str:
    # TODO: implement actual OAuth flow
    return "/auth/google/login/"


def handle_callback(request):
    """Handle OAuth callback from Google."""
    # TODO: implement
    return {"stub": True}
