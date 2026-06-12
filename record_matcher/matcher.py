from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from .normalize import (
    attendee_tokens,
    jaccard,
    meeting_mode,
    minutes_between,
    owner_email,
    parse_date,
    parse_time,
    similarity,
    tokens,
)


MATCH_THRESHOLD = 0.60
DUPLICATE_THRESHOLD = 0.70


@dataclass(frozen=True)
class MatchScore:
    crm_id: str
    calendar_id: str
    score: float
    match: bool
    reasons: dict[str, float | str | int | None]


@dataclass(frozen=True)
class DuplicateScore:
    source: str
    record_a: str
    record_b: str
    score: float
    duplicate: bool
    reasons: dict[str, float | str | int | None]


def _date_score(crm: dict[str, Any], cal: dict[str, Any]) -> tuple[float, int | None]:
    crm_date = parse_date(crm.get("meeting_date"))
    cal_date = parse_date(cal.get("start_time"))
    if crm_date is None or cal_date is None:
        return 0.0, None
    delta = abs((crm_date - cal_date).days)
    if delta == 0:
        return 1.0, delta
    if delta == 1:
        return 0.35, delta
    return 0.0, delta


def _time_score(crm: dict[str, Any], cal: dict[str, Any]) -> tuple[float, int | None]:
    crm_time = parse_time(crm.get("meeting_time"))
    cal_time = parse_time(cal.get("start_time"))
    delta = minutes_between(crm_time, cal_time)
    if delta is None:
        return 0.45, None
    if delta == 0:
        return 1.0, delta
    if delta <= 30:
        return 0.75, delta
    if delta <= 120:
        return 0.35, delta
    return 0.0, delta


def _owner_score(crm: dict[str, Any], cal: dict[str, Any]) -> float:
    expected = owner_email(crm.get("relationship_owner"))
    organizer = str(cal.get("organizer") or "").lower()
    attendees = [str(item).lower() for item in cal.get("attendees") or []]
    if expected and (expected == organizer or expected in attendees):
        return 1.0
    return 0.0


def _client_score(crm: dict[str, Any], cal: dict[str, Any]) -> float:
    crm_tokens = tokens(crm.get("client_name"), crm.get("client_company"))
    cal_tokens = tokens(cal.get("title"), cal.get("description")) | attendee_tokens(cal.get("attendees"))
    return jaccard(crm_tokens, cal_tokens)


def _topic_score(crm: dict[str, Any], cal: dict[str, Any]) -> float:
    crm_text = " ".join(str(crm.get(field) or "") for field in ("subject", "notes", "client_company", "client_name"))
    cal_text = " ".join(str(cal.get(field) or "") for field in ("title", "description"))
    return max(jaccard(tokens(crm_text), tokens(cal_text)), similarity(crm_text, cal_text) * 0.85)


def _location_score(crm: dict[str, Any], cal: dict[str, Any]) -> float:
    crm_location = crm.get("location")
    cal_location = cal.get("location")
    if not crm_location or not cal_location:
        return 0.35
    return max(jaccard(tokens(crm_location), tokens(cal_location)), similarity(crm_location, cal_location))


def _mode_score(crm: dict[str, Any], cal: dict[str, Any]) -> float:
    crm_mode = meeting_mode(crm.get("meeting_type"), crm.get("location"), crm.get("subject"))
    cal_mode = meeting_mode(cal.get("title"), cal.get("location"), cal.get("description"))
    if crm_mode == "unknown" or cal_mode == "unknown":
        return 0.4
    return 1.0 if crm_mode == cal_mode else 0.0


def score_pair(crm: dict[str, Any], cal: dict[str, Any]) -> MatchScore:
    date_score, date_delta = _date_score(crm, cal)
    time_score, time_delta = _time_score(crm, cal)
    owner_score = _owner_score(crm, cal)
    client_score = _client_score(crm, cal)
    topic_score = _topic_score(crm, cal)
    location_score = _location_score(crm, cal)
    mode_score = _mode_score(crm, cal)
    cancelled_penalty = 0.25 if str(crm.get("status") or "").lower() == "cancelled" else 0.0
    recurring_penalty = 0.05 if cal.get("is_recurring") and str(crm.get("meeting_type") or "").lower() != "internal" else 0.0

    score = (
        0.26 * date_score
        + 0.15 * time_score
        + 0.14 * owner_score
        + 0.18 * client_score
        + 0.17 * topic_score
        + 0.06 * location_score
        + 0.04 * mode_score
        - cancelled_penalty
        - recurring_penalty
    )
    score = max(0.0, min(1.0, score))
    return MatchScore(
        crm_id=str(crm["crm_id"]),
        calendar_id=str(cal["event_id"]),
        score=round(score, 4),
        match=score >= MATCH_THRESHOLD,
        reasons={
            "date_score": round(date_score, 4),
            "date_delta_days": date_delta,
            "time_score": round(time_score, 4),
            "time_delta_minutes": time_delta,
            "owner_score": round(owner_score, 4),
            "client_score": round(client_score, 4),
            "topic_score": round(topic_score, 4),
            "location_score": round(location_score, 4),
            "mode_score": round(mode_score, 4),
            "cancelled_penalty": cancelled_penalty,
            "recurring_penalty": recurring_penalty,
        },
    )


def score_all_pairs(crm_records: list[dict[str, Any]], calendar_records: list[dict[str, Any]]) -> list[MatchScore]:
    scores = [score_pair(crm, cal) for crm in crm_records for cal in calendar_records]
    return sorted(scores, key=lambda item: (-item.score, item.crm_id, item.calendar_id))


def best_matches(scores: list[MatchScore]) -> list[MatchScore]:
    return [score for score in scores if score.match]


def calendar_duplicate_score(left: dict[str, Any], right: dict[str, Any]) -> DuplicateScore:
    date_score, date_delta = _date_score(
        {"meeting_date": parse_date(left.get("start_time"))},
        {"start_time": right.get("start_time")},
    )
    time_delta = minutes_between(parse_time(left.get("start_time")), parse_time(right.get("start_time")))
    if left.get("is_recurring") and right.get("is_recurring") and date_delta != 0:
        return DuplicateScore(
            source="calendar",
            record_a=str(left["event_id"]),
            record_b=str(right["event_id"]),
            score=0.0,
            duplicate=False,
            reasons={
                "date_score": round(date_score, 4),
                "date_delta_days": date_delta,
                "time_score": 0.0,
                "time_delta_minutes": time_delta,
                "title_score": 0.0,
                "attendee_score": 0.0,
                "location_score": 0.0,
                "recurring_instance_rule": "recurring events on different dates are not duplicates",
            },
        )
    if time_delta is None:
        time_score = 0.0
    elif time_delta == 0:
        time_score = 1.0
    elif time_delta <= 30:
        time_score = 0.8
    elif time_delta <= 90:
        time_score = 0.4
    else:
        time_score = 0.0
    title_score = _topic_score(
        {"subject": left.get("title"), "notes": left.get("description")},
        {"title": right.get("title"), "description": right.get("description")},
    )
    attendee_score = jaccard(attendee_tokens(left.get("attendees")), attendee_tokens(right.get("attendees")))
    location_score = max(jaccard(tokens(left.get("location")), tokens(right.get("location"))), similarity(left.get("location"), right.get("location")))
    score = 0.24 * date_score + 0.22 * time_score + 0.26 * title_score + 0.18 * attendee_score + 0.10 * location_score
    return DuplicateScore(
        source="calendar",
        record_a=str(left["event_id"]),
        record_b=str(right["event_id"]),
        score=round(score, 4),
        duplicate=score >= DUPLICATE_THRESHOLD,
        reasons={
            "date_score": round(date_score, 4),
            "date_delta_days": date_delta,
            "time_score": round(time_score, 4),
            "time_delta_minutes": time_delta,
            "title_score": round(title_score, 4),
            "attendee_score": round(attendee_score, 4),
            "location_score": round(location_score, 4),
        },
    )


def calendar_duplicates(calendar_records: list[dict[str, Any]]) -> list[DuplicateScore]:
    output: list[DuplicateScore] = []
    for index, left in enumerate(calendar_records):
        for right in calendar_records[index + 1 :]:
            score = calendar_duplicate_score(left, right)
            if score.duplicate:
                output.append(score)
    return sorted(output, key=lambda item: (-item.score, item.record_a, item.record_b))


def serialize_scores(scores: list[MatchScore | DuplicateScore]) -> list[dict[str, Any]]:
    return [asdict(score) for score in scores]
