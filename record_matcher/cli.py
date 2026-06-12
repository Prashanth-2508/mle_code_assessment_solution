from __future__ import annotations
import argparse
import sys
from pathlib import Path

if __package__ is None:
    from pathlib import Path as _Path

    sys.path.insert(0, str(_Path(__file__).resolve().parents[1]))
    __package__ = "record_matcher"

from .data import DATA_DIR, load_calendar, load_crm, load_labels, write_json
from .evaluate import evaluate_cross_source, evaluate_duplicates
from .matcher import best_matches, calendar_duplicates, score_all_pairs, serialize_scores


def run_pipeline(data_dir: Path, output_dir: Path) -> dict:
    crm = load_crm(data_dir)
    calendar = load_calendar(data_dir)
    labels = load_labels(data_dir)
    scores = score_all_pairs(crm, calendar)
    matches = best_matches(scores)
    duplicates = calendar_duplicates(calendar)
    evaluation = {
        "cross_source": evaluate_cross_source(labels, scores),
        "intra_source_duplicates": evaluate_duplicates(labels, duplicates),
    }
    payload = {
        "matches": serialize_scores(matches),
        "top_scores": serialize_scores(scores[:30]),
        "calendar_duplicates": serialize_scores(duplicates),
        "evaluation": evaluation,
    }
    write_json(output_dir / "predictions.json", payload)
    return payload


def main() -> None:
    parser = argparse.ArgumentParser(description="Run CRM/calendar record matching.")
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR)
    parser.add_argument("--output-dir", type=Path, default=Path("outputs"))
    args = parser.parse_args()
    payload = run_pipeline(args.data_dir, args.output_dir)
    metrics = payload["evaluation"]["cross_source"]["metrics"]
    dup_metrics = payload["evaluation"]["intra_source_duplicates"]["metrics"]
    print("Cross-source metrics:", metrics)
    print("Duplicate metrics:", dup_metrics)
    print(f"Wrote {args.output_dir / 'predictions.json'}")


if __name__ == "__main__":
    main()

