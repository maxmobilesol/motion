"""
Phase 3 AI fallback: sends transcript text to Claude API when no KB card fires.
Only transcript text leaves the machine — no audio, no recordings, no PII.
Requires ANTHROPIC_API_KEY environment variable.  Silently does nothing when
the key is absent.
"""
from __future__ import annotations
import os
import time
from typing import Optional

_MIN_TEXT_LEN = 20      # skip very short fragments
_COOLDOWN_SECS = 12     # min seconds between API calls to avoid spam

_SYSTEM_PROMPT = (
    "You are a real-time sales coaching assistant for Maxine, an Account Manager "
    "at InterCapital Funding (the 313 Program).\n\n"
    "Maxine is on a live call with a real estate agent or broker. You will receive "
    "a short transcript snippet. Respond with ONE concise coaching suggestion "
    "(1-2 sentences max) — what Maxine should say or do next.\n\n"
    "RULES:\n"
    "- Never invent specific rates, points, LTV, credit scores, timelines, or amounts.\n"
    "- For financing specifics, direct Maxine to get Keith on the line.\n"
    "- Never say 'approved', 'guaranteed', 'fund anything', or 'three guaranteed checks'.\n"
    "- Plain text only — no bullet points, no headers.\n"
    "- If the snippet is small talk or clearly off-topic, reply exactly: SKIP"
)

_MODEL = "claude-haiku-5-5"
_last_call_ts: float = 0.0


def is_configured() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY", "").strip())


async def query(text: str) -> Optional[str]:
    """
    Send a transcript snippet to Claude and return a coaching suggestion.
    Returns None when: unconfigured, too short, cooling down, or API error.
    """
    global _last_call_ts
    if not is_configured():
        return None
    if len(text.strip()) < _MIN_TEXT_LEN:
        return None
    now = time.monotonic()
    if (now - _last_call_ts) < _COOLDOWN_SECS:
        return None
    _last_call_ts = now
    try:
        import anthropic  # imported lazily — only needed when key is present
        client = anthropic.AsyncAnthropic()
        message = await client.messages.create(
            model=_MODEL,
            max_tokens=120,
            system=_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": f"Call snippet: {text}"}],
        )
        response = message.content[0].text.strip()
        if not response or response.upper() == "SKIP":
            return None
        return response
    except Exception as exc:
        print(f"[AI fallback] {exc}", flush=True)
        return None
