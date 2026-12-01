"""
JTech Tally Bridge - Google Drive backup (STUB)

Uploads SQLite DB backups to Google Drive.

Tier: Business
Feature flag: google_drive_backup

IMPLEMENTATION STATUS: STUB
Requires:
- Google Cloud project with Drive API enabled
- OAuth 2.0 credentials
- User consent flow
"""

from config.logging_config import get_logger

log = get_logger(__name__)


def backup_database(local_path) -> dict:
    """Upload a local backup file to Google Drive."""

    # TODO: implement using google-api-python-client
    # - Authenticate with OAuth
    # - Upload file to specified folder
    # - Return shareable link

    log.info("[STUB] Google Drive backup called for %s", local_path)
    return {"stub": True, "file": str(local_path)}
