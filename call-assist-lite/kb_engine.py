"""Deterministic KB matching engine for ICF Call Assist.

Parses CARD blocks from markdown files in call-assist-lite/kb/ and
matches trigger phrases against incoming transcript text.  Local-only;
no network calls, no disk writes.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

KB_DIR = Path(__file__).parent / "kb"

_TRIGGER_RE = re.compile(r'(?i)^Triggers?:\s*(.+)$')
_SAY_RE = re.compile(r'(?i)^Say:\s*"?(.+?)"?\s*$')


@dataclass
class CoachCard:
    id: str
    triggers: list[str]
    say: str
    source: str
    is_escalation: bool = field(init=False)

    def __post_init__(self) -> None:
        self.is_escalation = self.id.startswith("esc-")


def _parse_file(path: Path) -> list[CoachCard]:
    text = path.read_text(encoding="utf-8", errors="ignore")
    sections = re.split(r'(?m)^## CARD\s+', text)
    cards: list[CoachCard] = []
    for sec in sections[1:]:
        lines = sec.splitlines()
        card_id = lines[0].strip()
        if not card_id:
            continue
        triggers: list[str] = []
        say = ""
        for line in lines[1:]:
            if m := _TRIGGER_RE.match(line):
                triggers = [t.strip().lower() for t in m.group(1).split(",") if t.strip()]
            elif (m := _SAY_RE.match(line)) and not say:
                say = m.group(1).strip()
        if triggers and say:
            cards.append(CoachCard(id=card_id, triggers=triggers, say=say, source=path.name))
    return cards


_CARDS: list[CoachCard] = []


def load() -> int:
    """Load all KB markdown files.  Returns number of cards loaded."""
    global _CARDS
    _CARDS = []
    for path in sorted(KB_DIR.glob("**/*.md")):
        try:
            _CARDS.extend(_parse_file(path))
        except Exception:
            pass
    # Escalation cards sort first so they fire preferentially on multi-match
    _CARDS.sort(key=lambda c: (0 if c.is_escalation else 1))
    return len(_CARDS)


def match(text: str) -> list[CoachCard]:
    """Return distinct cards whose triggers appear in text (case-insensitive).

    Returns at most 3 cards; escalation cards always come first.
    """
    lower = text.lower()
    seen: set[str] = set()
    results: list[CoachCard] = []
    for card in _CARDS:
        if card.id in seen:
            continue
        for trigger in card.triggers:
            if trigger and trigger in lower:
                seen.add(card.id)
                results.append(card)
                break
        if len(results) == 3:
            break
    return results
