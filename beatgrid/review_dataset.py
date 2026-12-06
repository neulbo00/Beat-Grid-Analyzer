"""Local, privacy-minimizing capture of user review corrections.

The dataset stores correction metadata only. It never copies or uploads source media.
"""
from __future__ import annotations

import hashlib
import json
import os
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path


_LOCK = threading.Lock()
DATASET_FILENAME = "review_dataset.jsonl"


def default_dataset_path() -> Path:
    """Return a per-user local data path without requiring an extra dependency."""
    root = os.environ.get("LOCALAPPDATA")
    if root:
        base = Path(root)
    else:
        root = os.environ.get("XDG_DATA_HOME")
        base = Path(root) if root else Path.home() / ".local" / "share"
    return base / "BeatGridAnalyzer" / DATASET_FILENAME


def source_key_for_path(source_path: str | Path) -> tuple[str, dict]:
    """Create a path-free local key from path identity and available file metadata.

    This is deliberately not described as a content hash: hashing a multi-hour
    source file synchronously during a GUI edit would be expensive. The absolute
    path is hashed and never written to the dataset.
    """
    path = Path(source_path).expanduser()
    try:
        resolved = str(path.resolve())
    except (OSError, RuntimeError):
        resolved = str(path.absolute())
    metadata = {"size_bytes": None, "mtime_ns": None}
    try:
        stat = path.stat()
        metadata["size_bytes"] = int(stat.st_size)
        metadata["mtime_ns"] = int(stat.st_mtime_ns)
    except OSError:
        pass
    identity = json.dumps(
        {"path": resolved, **metadata},
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(identity.encode("utf-8")).hexdigest(), metadata


def append_review_event(event: dict, dataset_path: str | Path | None = None) -> Path:
    """Append one complete JSONL event and flush it to local storage."""
    destination = Path(dataset_path) if dataset_path is not None else default_dataset_path()
    destination.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(event, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    with _LOCK:
        with destination.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(line + "\n")
            handle.flush()
            os.fsync(handle.fileno())
    return destination


def _base_event(analysis, event_type: str, app_version: str) -> dict:
    source_key, source_metadata = source_key_for_path(analysis.path)
    return {
        "schema": "beat-grid-review-event-v1",
        "event_id": str(uuid.uuid4()),
        "event_type": event_type,
        "recorded_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_key": source_key,
        "source_metadata": source_metadata,
        "app_version": str(app_version),
        "analysis": {
            "raw_bpm": float(analysis.raw_bpm),
            "final_bpm": float(analysis.bpm),
            "music_start_sec": (
                float(analysis.music_start)
                if analysis.music_start is not None else None
            ),
            "detected_first_beat_sec": (
                float(analysis.detected_first_beat)
                if analysis.detected_first_beat is not None else None
            ),
            "duration_sec": float(analysis.duration),
        },
    }


def record_first_beat_change(
    analysis,
    previous_index: int,
    new_index: int,
    app_version: str,
    dataset_path: str | Path | None = None,
) -> Path | None:
    """Record an actual first-beat reassignment, preserving every correction."""
    if previous_index == new_index:
        return None
    count = len(analysis.beat_times)
    if not (0 <= previous_index < count and 0 <= new_index < count):
        raise ValueError("first-beat index is outside the beat grid")
    event = _base_event(analysis, "first_beat_reassigned", app_version)
    event["correction"] = {
        "previous_index": int(previous_index),
        "new_index": int(new_index),
        "previous_time_sec": float(analysis.beat_times[previous_index]),
        "new_time_sec": float(analysis.beat_times[new_index]),
        "automatic_time_sec": (
            float(analysis.detected_first_beat)
            if analysis.detected_first_beat is not None else None
        ),
    }
    return append_review_event(event, dataset_path)


def record_vocal_changes(
    analysis,
    previous_flags: list[bool],
    app_version: str,
    dataset_path: str | Path | None = None,
) -> Path | None:
    """Record changed manual vocal labels only; unchanged saves add no noise."""
    final_flags = list(analysis.vocal_flags)
    if len(previous_flags) != len(final_flags):
        raise ValueError("previous and final vocal label counts do not match")
    if len(analysis.auto_vocal_flags) != len(final_flags):
        raise ValueError("automatic and final vocal label counts do not match")
    if len(analysis.beat_times) != len(final_flags):
        raise ValueError("beat-time and vocal label counts do not match")
    changes = [
        {
            "beat_index": index,
            "beat_time_sec": float(analysis.beat_times[index]),
            "previous": bool(previous),
            "final": bool(final),
            "automatic": bool(analysis.auto_vocal_flags[index]),
        }
        for index, (previous, final) in enumerate(zip(previous_flags, final_flags))
        if bool(previous) != bool(final)
    ]
    if not changes:
        return None
    event = _base_event(analysis, "vocal_labels_changed", app_version)
    event["corrections"] = changes
    return append_review_event(event, dataset_path)
