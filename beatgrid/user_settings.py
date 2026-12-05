"""Persistent per-user application preferences, separate from media projects."""
from __future__ import annotations

from typing import Any

from PySide6.QtCore import QSettings


SETTINGS_ORGANIZATION = "BeatGridAnalyzer"
SETTINGS_APPLICATION = "BeatGridAnalyzer"

DEFAULT_USER_SETTINGS: dict[str, Any] = {
    "bpm": 0.0,
    "offset": -1.0,
    "bpm_range_start": 0.0,
    "bpm_range_duration": 0.0,
    "sensitivity": 0.85,
    "beats_per_line": 8,
    "group_beats": 4,
    "tc_fallback_mode": "DF",
    "srt_time_basis": "media",
    "waveform_gain": 1.0,
}

def _number(value: Any, default: float, minimum: float, maximum: float) -> float:
    if isinstance(value, bool):
        return default
    try:
        result = float(value)
    except (TypeError, ValueError):
        return default
    if not minimum <= result <= maximum:
        return default
    return result

def normalize_user_settings(values: dict | None) -> dict:
    """Validate persisted values and fall back field-by-field to safe defaults."""
    values = values if isinstance(values, dict) else {}
    result = dict(DEFAULT_USER_SETTINGS)
    result["bpm"] = _number(values.get("bpm"), 0.0, 0.0, 300.0)
    result["offset"] = _number(values.get("offset"), -1.0, -1.0, 86400.0)
    result["bpm_range_start"] = _number(
        values.get("bpm_range_start"), 0.0, 0.0, 86400.0
    )
    result["bpm_range_duration"] = _number(
        values.get("bpm_range_duration"), 0.0, 0.0, 86400.0
    )
    result["sensitivity"] = _number(
        values.get("sensitivity"), 0.85, 0.3, 1.5
    )
    beats = values.get("beats_per_line", 8)
    if isinstance(beats, int) and not isinstance(beats, bool) and 1 <= beats <= 32:
        result["beats_per_line"] = beats
    group = values.get("group_beats", 4)
    if isinstance(group, int) and not isinstance(group, bool) and group in (2, 4):
        result["group_beats"] = group
    if values.get("tc_fallback_mode") in ("DF", "NDF", "unknown"):
        result["tc_fallback_mode"] = values["tc_fallback_mode"]
    if values.get("srt_time_basis") in ("media", "source"):
        result["srt_time_basis"] = values["srt_time_basis"]
    result["waveform_gain"] = _number(
        values.get("waveform_gain"), 1.0, 0.25, 4.0
    )
    return result

def load_user_settings(store: QSettings | None = None) -> dict:
    if store is None:
        store = QSettings(SETTINGS_ORGANIZATION, SETTINGS_APPLICATION)
    values = {
        key: store.value(f"analysis/{key}", default)
        for key, default in DEFAULT_USER_SETTINGS.items()
    }
    return normalize_user_settings(values)

def save_user_settings(values: dict, store: QSettings | None = None) -> dict:
    if store is None:
        store = QSettings(SETTINGS_ORGANIZATION, SETTINGS_APPLICATION)
    normalized = normalize_user_settings(values)
    for key, value in normalized.items():
        store.setValue(f"analysis/{key}", value)
    store.sync()
    return normalized
