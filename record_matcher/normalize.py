from __future__ import annotations

import re
from datetime import date, datetime, time
from difflib import SequenceMatcher
from typing import Any


OWNER_EMAILS = {
    "sarah chen": "sarah.chen@firma.com",
    "james wu": "james.wu@firma.com",
}

STOPWORDS = {
    "a",
    "an",
    "and",
    "at",
    "by",
    "for",
    "in",
    "of",
    "on",
    "q1",
    "re",
    "the",
    "to",
    "with",
}


def text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).lower().strip()


def tokens(*values: Any) -> set[str]:
    raw = " ".join(text(value) for value in values)
    raw = raw.replace("[at]", "@")
    parts = re.findall(r"[a-z0-9]+", raw)
    return {part for part in parts if len(part) > 1 and part not in STOPWORDS}


def similarity(a: Any, b: Any) -> float:
    a_text = " ".join(sorted(tokens(a)))
    b_text = " ".join(sorted(tokens(b)))
    if not a_text or not b_text:
        return 0.0
    return SequenceMatcher(None, a_text, b_text).ratio()


def jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def parse_date(value: Any) -> date | None:
    if not value:
        return None
    value_text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%m-%d/%Y", "%m/%d/%Y"):
        try:
            return datetime.strptime(value_text, fmt).date()
        except ValueError:
            pass
    try:
        return datetime.fromisoformat(value_text.replace("Z", "+00:00")).date()
    except ValueError:
        return None


def parse_time(value: Any) -> time | None:
    if not value:
        return None
    value_text = str(value).strip()
    if "T" in value_text:
        try:
            return datetime.fromisoformat(value_text.replace("Z", "+00:00")).time().replace(tzinfo=None)
        except ValueError:
            return None
    for fmt in ("%H:%M", "%H:%M:%S"):
        try:
            return datetime.strptime(value_text, fmt).time()
        except ValueError:
            pass
    return None


def minutes_between(left: time | None, right: time | None) -> int | None:
    if left is None or right is None:
        return None
    left_minutes = left.hour * 60 + left.minute
    right_minutes = right.hour * 60 + right.minute
    return abs(left_minutes - right_minutes)


def attendee_tokens(attendees: list[str] | None) -> set[str]:
    output: set[str] = set()
    for attendee in attendees or []:
        local = attendee.split("@", 1)[0].replace(".", " ").replace("-", " ")
        output.update(tokens(local, attendee))
    return output


def owner_email(owner_name: Any) -> str:
    return OWNER_EMAILS.get(text(owner_name), "")


def meeting_mode(*values: Any) -> str:
    joined = " ".join(text(value) for value in values)
    if any(marker in joined for marker in ("zoom", "teams", "virtual", "call")):
        return "virtual"
    if any(marker in joined for marker in ("office", "room", "restaurant", "grille", "palm", "conference", "in-person")):
        return "in_person"
    if "internal" in joined:
        return "internal"
    return "unknown"

