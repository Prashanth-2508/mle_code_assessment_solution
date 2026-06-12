from __future__ import annotations

from dataclasses import asdict
from typing import Any

from .matcher import DuplicateScore, MatchScore


def confusion(labels: list[dict[str, Any]], predictions: dict[tuple[str, str], bool]) -> dict[str, int]:
    counts = {"tp": 0, "fp": 0, "tn": 0, "fn": 0}
    for label in labels:
        key = (label["crm_id"], label["calendar_id"])
        actual = bool(label["match"])
        predicted = bool(predictions.get(key, False))
        if actual and predicted:
            counts["tp"] += 1
        elif actual and not predicted:
            counts["fn"] += 1
        elif not actual and predicted:
            counts["fp"] += 1
        else:
            counts["tn"] += 1
    return counts


def metrics_from_counts(counts: dict[str, int]) -> dict[str, float | int]:
    tp, fp, tn, fn = counts["tp"], counts["fp"], counts["tn"], counts["fn"]
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    accuracy = (tp + tn) / (tp + fp + tn + fn) if tp + fp + tn + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        **counts,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "accuracy": round(accuracy, 4),
    }


def evaluate_cross_source(labels: dict[str, Any], scores: list[MatchScore]) -> dict[str, Any]:
    score_by_pair = {(score.crm_id, score.calendar_id): score for score in scores}
    predictions = {key: value.match for key, value in score_by_pair.items()}
    counts = confusion(labels["cross_source_pairs"], predictions)
    rows = []
    for label in labels["cross_source_pairs"]:
        key = (label["crm_id"], label["calendar_id"])
        score = score_by_pair[key]
        rows.append(
            {
                "crm_id": key[0],
                "calendar_id": key[1],
                "label": bool(label["match"]),
                "prediction": score.match,
                "score": score.score,
                "correct": bool(label["match"]) == score.match,
                "reasons": score.reasons,
            }
        )
    return {"metrics": metrics_from_counts(counts), "labeled_pairs": rows}


def evaluate_duplicates(labels: dict[str, Any], duplicates: list[DuplicateScore]) -> dict[str, Any]:
    predicted = {(item.source, item.record_a, item.record_b): item for item in duplicates}
    rows = []
    counts = {"tp": 0, "fp": 0, "tn": 0, "fn": 0}
    for label in labels.get("intra_source_duplicates", []):
        key = (label["source"], label["record_a"], label["record_b"])
        alt_key = (label["source"], label["record_b"], label["record_a"])
        score = predicted.get(key) or predicted.get(alt_key)
        actual = bool(label["duplicate"])
        prediction = bool(score.duplicate) if score else False
        if actual and prediction:
            counts["tp"] += 1
        elif actual and not prediction:
            counts["fn"] += 1
        elif not actual and prediction:
            counts["fp"] += 1
        else:
            counts["tn"] += 1
        rows.append(
            {
                "source": label["source"],
                "record_a": label["record_a"],
                "record_b": label["record_b"],
                "label": actual,
                "prediction": prediction,
                "score": score.score if score else 0.0,
                "correct": actual == prediction,
                "reasons": asdict(score)["reasons"] if score else {},
            }
        )
    return {"metrics": metrics_from_counts(counts), "labeled_pairs": rows}

