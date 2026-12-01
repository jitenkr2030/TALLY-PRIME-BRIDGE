"""
JTech Tally Bridge - Natural language query (STUB)

"Last 3 months mein Sales kitna tha?" -> SQL query -> result

Tier: Enterprise
IMPLEMENTATION STATUS: STUB
Requires:
- LLM API (OpenAI, Anthropic, or local Ollama)
- Schema-aware prompt template
- Read-only SQL execution sandbox
"""

from config.logging_config import get_logger

log = get_logger(__name__)


def answer_question(question: str) -> dict:
    """Convert natural language question to SQL and execute."""

    # TODO: implement
    # 1. Build prompt with schema + safe SQL rules
    # 2. Call LLM
    # 3. Validate SQL is SELECT only
    # 4. Execute against SQLite
    # 5. Format result as table + chart

    return {
        "stub": True,
        "question": question,
        "message": "LLM integration needed",
    }
