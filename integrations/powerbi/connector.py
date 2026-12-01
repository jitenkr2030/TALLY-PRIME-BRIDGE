"""
JTech Tally Bridge - Power BI connector (STUB)

Tier: Business
Feature flag: powerbi_connector

IMPLEMENTATION STATUS: STUB
"""

from config.settings import DATABASE_PATH


def get_connection_string() -> dict:
    return {
        "database_path": str(DATABASE_PATH),
        "instructions": "Use Power BI Desktop > Get Data > SQLite",
        "stub": True,
    }
