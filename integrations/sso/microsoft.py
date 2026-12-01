"""
JTech Tally Bridge - Microsoft OAuth SSO (STUB)

Tier: Enterprise
Feature flag: sso_google_microsoft

IMPLEMENTATION STATUS: STUB
"""

import os
from config.logging_config import get_logger

log = get_logger(__name__)


def is_configured() -> bool:
    return bool(os.environ.get("MICROSOFT_OAUTH_CLIENT_ID"))


def get_login_url() -> str:
    return "/auth/microsoft/login/"


def handle_callback(request):
    return {"stub": True}
