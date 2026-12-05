"""Ground-truth evaluation metrics for BPM and beat-time predictions."""
from __future__ import annotations

import math
from statistics import median
from collections.abc import Iterable


def _finite_positive(value, field: str) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{field} must be a positive finite number")
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise ValueError(f"{field} must be a positive finite number")
    return number


def _sorted_times(values: Iterable[float], field: str) -> list[float]:
    result = []
    for value in values:
        if isinstance(value, bool):
            raise ValueError(f"{field} must contain finite numbers")
        number = float(value)
        if not math.isfinite(number):
            raise ValueError(f"{field} must contain finite numbers")
        result.append(number)
    if any(right < left for left, right in zip(result, result[1:])):
        raise ValueError(f"{field} must be sorted in ascending order")
    return result


def _beat_matches(reference: list[float], predicted: list[float], tolerance: float) -> tuple[int, list[float]]:
    i = j = matches = 0
    errors = []
    while i < len(reference) and j < len(predicted):
        delta = predicted[j] - reference[i]
        if abs(delta) <= tolerance:
            matches += 1
            errors.append(abs(delta))
            i += 1
            j += 1
        elif delta < -tolerance:
            j += 1
        else:
            i += 1
    return matches, errors


def evaluate_track(reference: dict, prediction: dict, beat_tolerance_sec: float = 0.07) -> dict:
    """Evaluate one track. Multiple accepted reference tempos preserve ambiguity."""
    if reference.get("id") != prediction.get("id"):
        raise ValueError("reference and prediction ids do not match")
    tolerance = float(beat_tolerance_sec)
    if not math.isfinite(tolerance) or tolerance <= 0:
        raise ValueError("beat_tolerance_sec must be positive and finite")

    predicted_bpm = _finite_positive(prediction["bpm"], "prediction.bpm")
    accepted = reference.get("accepted_bpms")
    if not isinstance(accepted, list) or not accepted:
        raise ValueError("reference.accepted_bpms must be a non-empty list")
    reference_bpms = [_finite_positive(value, "reference.accepted_bpms") for value in accepted]
    def tempo_metrics(value: float) -> dict:
        exact = min(abs(value - bpm) / bpm for bpm in reference_bpms)
        octave = min(
            abs(value - bpm * factor) / (bpm * factor)
            for bpm in reference_bpms for factor in (0.5, 1.0, 2.0)
        )
        return {
            "tempo_relative_error": exact,
            "octave_equivalent_relative_error": octave,
            "tempo_match_2pct": exact <= 0.02,
            "octave_equivalent_match_2pct": octave <= 0.02,
        }

    final_metrics = tempo_metrics(predicted_bpm)
    result = {
        "id": reference["id"],
        "predicted_bpm": predicted_bpm,
        "accepted_reference_bpms": reference_bpms,
        **final_metrics,
        "beat_time_evaluated": False,
    }
    raw_value = prediction.get("raw_bpm")
    if raw_value is not None:
        raw_bpm = _finite_positive(raw_value, "prediction.raw_bpm")
        raw_metrics = tempo_metrics(raw_bpm)
        result.update({
            "raw_predicted_bpm": raw_bpm,
            "raw_bpm_evaluated": True,
            **{f"raw_{key}": value for key, value in raw_metrics.items()},
        })
    else:
        result["raw_bpm_evaluated"] = False
    reference_beats = reference.get("beat_times_sec")
    predicted_beats = prediction.get("beat_times_sec")
    if reference_beats is not None and predicted_beats is not None:
        reference_times = _sorted_times(reference_beats, "reference.beat_times_sec")
        predicted_times = _sorted_times(predicted_beats, "prediction.beat_times_sec")
        matches, errors = _beat_matches(reference_times, predicted_times, tolerance)
        precision = matches / len(predicted_times) if predicted_times else 0.0
        recall = matches / len(reference_times) if reference_times else 0.0
        f1 = (2.0 * precision * recall / (precision + recall)) if precision + recall else 0.0
        result.update({
            "beat_time_evaluated": True,
            "beat_tolerance_sec": tolerance,
            "reference_beat_count": len(reference_times),
            "predicted_beat_count": len(predicted_times),
            "matched_beat_count": matches,
            "beat_precision": precision,
            "beat_recall": recall,
            "beat_f1": f1,
            "median_absolute_beat_error_sec": median(errors) if errors else None,
        })
    reference_downbeats = reference.get("downbeat_times_sec")
    predicted_downbeats = prediction.get("downbeat_times_sec")
    if reference_downbeats is not None and predicted_downbeats is not None:
        reference_downbeat_times = _sorted_times(
            reference_downbeats, "reference.downbeat_times_sec"
        )
        predicted_downbeat_times = _sorted_times(
            predicted_downbeats, "prediction.downbeat_times_sec"
        )
        matches, errors = _beat_matches(
            reference_downbeat_times, predicted_downbeat_times, tolerance
        )
        precision = matches / len(predicted_downbeat_times) if predicted_downbeat_times else 0.0
        recall = matches / len(reference_downbeat_times) if reference_downbeat_times else 0.0
        f1 = (2.0 * precision * recall / (precision + recall)) if precision + recall else 0.0
        result.update({
            "downbeat_time_evaluated": True,
            "reference_downbeat_count": len(reference_downbeat_times),
            "predicted_downbeat_count": len(predicted_downbeat_times),
            "matched_downbeat_count": matches,
            "downbeat_precision": precision,
            "downbeat_recall": recall,
            "downbeat_f1": f1,
            "median_absolute_downbeat_error_sec": median(errors) if errors else None,
        })
    else:
        result["downbeat_time_evaluated"] = False
    return result


def evaluate_dataset(references: list[dict], predictions: list[dict], beat_tolerance_sec: float = 0.07) -> dict:
    """Evaluate matching JSON records and return per-track plus aggregate metrics."""
    reference_by_id = {}
    prediction_by_id = {}
    for record, destination, label in (
        (references, reference_by_id, "reference"),
        (predictions, prediction_by_id, "prediction"),
    ):
        for item in record:
            if not isinstance(item, dict) or not isinstance(item.get("id"), str) or not item["id"]:
                raise ValueError(f"each {label} record requires a non-empty string id")
            if item["id"] in destination:
                raise ValueError(f"duplicate {label} id: {item['id']}")
            destination[item["id"]] = item
    common = sorted(set(reference_by_id) & set(prediction_by_id))
    missing_predictions = sorted(set(reference_by_id) - set(prediction_by_id))
    unlabelled_predictions = sorted(set(prediction_by_id) - set(reference_by_id))
    per_track = [
        evaluate_track(reference_by_id[key], prediction_by_id[key], beat_tolerance_sec)
        for key in common
    ]
    tempo_values = [item["tempo_relative_error"] for item in per_track]
    octave_values = [item["octave_equivalent_relative_error"] for item in per_track]
    raw_rows = [item for item in per_track if item.get("raw_bpm_evaluated")]
    raw_tempo_values = [item["raw_tempo_relative_error"] for item in raw_rows]
    raw_octave_values = [item["raw_octave_equivalent_relative_error"] for item in raw_rows]
    beat_rows = [item for item in per_track if item["beat_time_evaluated"]]
    downbeat_rows = [item for item in per_track if item.get("downbeat_time_evaluated")]
    total_matches = sum(item["matched_beat_count"] for item in beat_rows)
    total_reference = sum(item["reference_beat_count"] for item in beat_rows)
    total_predicted = sum(item["predicted_beat_count"] for item in beat_rows)
    precision = total_matches / total_predicted if total_predicted else 0.0
    recall = total_matches / total_reference if total_reference else 0.0
    total_downbeat_matches = sum(item["matched_downbeat_count"] for item in downbeat_rows)
    total_reference_downbeats = sum(item["reference_downbeat_count"] for item in downbeat_rows)
    total_predicted_downbeats = sum(item["predicted_downbeat_count"] for item in downbeat_rows)
    downbeat_precision = total_downbeat_matches / total_predicted_downbeats if total_predicted_downbeats else 0.0
    downbeat_recall = total_downbeat_matches / total_reference_downbeats if total_reference_downbeats else 0.0
    return {
        "schema": "beat-grid-bpm-evaluation-v1",
        "beat_tolerance_sec": float(beat_tolerance_sec),
        "matched_track_count": len(per_track),
        "missing_prediction_ids": missing_predictions,
        "unlabelled_prediction_ids": unlabelled_predictions,
        "summary": {
            "exact_tempo_match_rate_2pct": (sum(item["tempo_match_2pct"] for item in per_track) / len(per_track)) if per_track else None,
            "octave_equivalent_match_rate_2pct": (sum(item["octave_equivalent_match_2pct"] for item in per_track) / len(per_track)) if per_track else None,
            "mean_tempo_relative_error": (sum(tempo_values) / len(tempo_values)) if tempo_values else None,
            "mean_octave_equivalent_relative_error": (sum(octave_values) / len(octave_values)) if octave_values else None,
            "raw_bpm_track_count": len(raw_rows),
            "raw_exact_tempo_match_rate_2pct": (sum(item["raw_tempo_match_2pct"] for item in raw_rows) / len(raw_rows)) if raw_rows else None,
            "raw_octave_equivalent_match_rate_2pct": (sum(item["raw_octave_equivalent_match_2pct"] for item in raw_rows) / len(raw_rows)) if raw_rows else None,
            "mean_raw_tempo_relative_error": (sum(raw_tempo_values) / len(raw_tempo_values)) if raw_tempo_values else None,
            "mean_raw_octave_equivalent_relative_error": (sum(raw_octave_values) / len(raw_octave_values)) if raw_octave_values else None,
            "beat_time_track_count": len(beat_rows),
            "micro_beat_precision": precision if beat_rows else None,
            "micro_beat_recall": recall if beat_rows else None,
            "micro_beat_f1": (2 * precision * recall / (precision + recall)) if precision + recall else 0.0 if beat_rows else None,
            "downbeat_time_track_count": len(downbeat_rows),
            "micro_downbeat_precision": downbeat_precision if downbeat_rows else None,
            "micro_downbeat_recall": downbeat_recall if downbeat_rows else None,
            "micro_downbeat_f1": (2 * downbeat_precision * downbeat_recall / (downbeat_precision + downbeat_recall)) if downbeat_precision + downbeat_recall else 0.0 if downbeat_rows else None,
        },
        "tracks": per_track,
    }
