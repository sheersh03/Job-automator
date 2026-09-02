"""Load and validate the master CV (single source of truth).

The master lives in the Obsidian vault (a separate git repo), so the path is an
external input via MASTER_CV_PATH or --master. We fail loudly if it is missing.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml

REQUIRED_TOP_KEYS = ("contact", "experience")


def resolve_master_path(explicit: str | None = None) -> Path:
    raw = explicit or os.getenv("MASTER_CV_PATH")
    if not raw:
        raise SystemExit(
            "MASTER_CV_PATH is not set. Point it at master-cv.yaml, e.g.\n"
            '  export MASTER_CV_PATH="$HOME/Documents/Obsidian Vault/1 Projects/Job search 2026/master-cv.yaml"'
        )
    path = Path(os.path.expanduser(raw))
    if not path.is_file():
        raise SystemExit(f"master CV not found at: {path}")
    return path


def load_master_cv(explicit: str | None = None) -> dict[str, Any]:
    path = resolve_master_path(explicit)
    with path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    if not isinstance(data, dict):
        raise SystemExit(f"master CV did not parse to a mapping: {path}")
    missing = [k for k in REQUIRED_TOP_KEYS if k not in data]
    if missing:
        raise SystemExit(f"master CV missing required keys {missing} in {path}")
    return data


def split_bullets(bullets: list[Any]) -> tuple[list[dict], list[dict]]:
    """Split experience bullets into (verified, unsure).

    A bullet is UNSURE unless verified is exactly True. This is deliberately
    strict: `verified: unsure`, missing, or any non-True value counts as unsure,
    so nothing unconfirmed ships by accident.
    """
    verified: list[dict] = []
    unsure: list[dict] = []
    for b in bullets or []:
        if isinstance(b, str):
            b = {"text": b, "verified": False, "tags": []}
        text = b.get("text", "")
        entry = {"text": text, "tags": b.get("tags", []) or []}
        if b.get("verified") is True:
            verified.append(entry)
        else:
            unsure.append(entry)
    return verified, unsure
