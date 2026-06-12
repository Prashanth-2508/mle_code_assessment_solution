from __future__ import annotations

import json
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"


def read_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def load_crm(data_dir: Path = DATA_DIR) -> list[dict[str, Any]]:
    return read_json(data_dir / "crm_events.json")


def load_calendar(data_dir: Path = DATA_DIR) -> list[dict[str, Any]]:
    return read_json(data_dir / "calendar_events.json")


def load_labels(data_dir: Path = DATA_DIR) -> dict[str, Any]:
    return read_json(data_dir / "evaluation_labels.json")


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, sort_keys=True)
        handle.write("\n")

