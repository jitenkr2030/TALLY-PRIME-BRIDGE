"""
JTech Tally Bridge - Metabase setup (STUB)

Helps configure Metabase to connect to the bridge SQLite DB
for custom BI dashboards.

Tier: Business
Feature flag: metabase_dashboards

IMPLEMENTATION STATUS: STUB
Requires:
- Metabase instance (Docker compose includes service)
- Initial setup wizard completed
"""

from config.settings import DATABASE_PATH
from config.logging_config import get_logger

log = get_logger(__name__)


def setup_metabase() -> dict:
    """Return connection details for Metabase."""

    return {
        "database_path": str(DATABASE_PATH),
        "database_type": "sqlite",
        "instructions": (
            "1. Open Metabase at http://localhost:3030 "
            "2. Add database: SQLite "
            f"3. Path: {DATABASE_PATH} "
            "4. Pre-built questions/dashboards: TODO"
        ),
        "stub": True,
    }
