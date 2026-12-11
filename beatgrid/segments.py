"""Multi-segment (multi-song / tempo-change) detection and first-beat verification."""
from __future__ import annotations

import math
import re

import librosa
import numpy as np


def format_hms(seconds: float) -> str:
    """Format non-negative seconds as HH:MM:SS.mmm."""
    if not math.isfinite(seconds):
        return "00:00:00.000"
    total_ms = int(round(max(0.0, float(seconds)) * 1000.0))
    hours, rem = divmod(total_ms, 3_600_000)
    minutes, rem = divmod(rem, 60_000)
    secs, ms = divmod(rem, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}.{ms:03d}"


def parse_time_input(text: str, allow_negative: bool = False) -> float | None:
    """Parse HH:MM:SS(.mmm), MM:SS(.mmm), or plain seconds into float seconds."""
    raw = str(text or "").strip()
    if not raw:
        return None
    if raw in {"자동", "auto"}:
        return -1.0 if allow_negative else None
    if raw in {"끝", "파일 끝", "end"}:
        return 0.0
    if raw.endswith(("초", "s", "S")):
        raw = raw[:-1].strip()
    if ":" in raw:
        parts = raw.split(":")
        if len(parts) not in {2, 3}:
            return None
        try:
            nums = [float(p) for p in parts]
        except ValueError:
            return None
        if any(not math.isfinite(v) or v < 0 for v in nums):
            return None
        if len(nums) == 2:
            total = nums[0] * 60.0 + nums[1]
        else:
            total = nums[0] * 3600.0 + nums[1] * 60.0 + nums[2]
        return total
    match = re.fullmatch(r"[-+]?\d+(?:\.\d+)?", raw)
    if not match:
        return None
    val = float(raw)
    if not math.isfinite(val):
        return None
    if not allow_negative and val < 0:
        return None
    return val


def normalize_segments(
    segments: list[dict] | None, duration: float
) -> list[dict]:
    """Validate, sort, and clamp segment specs to [0, duration]."""
    if not segments or duration <= 0:
        return []
    cleaned: list[dict] = []
    for idx, raw in enumerate(segments, start=1):
        if not isinstance(raw, dict):
            continue
        try:
            start = max(0.0, float(raw.get("start", 0.0)))
            end_val = raw.get("end", duration)
            end = duration if end_val is None or float(end_val) <= 0 else min(duration, float(end_val))
        except (TypeError, ValueError):
            continue
        if not (math.isfinite(start) and math.isfinite(end)) or end - start < 2.0:
            continue
        label = str(raw.get("label") or f"구간 {idx}").strip() or f"구간 {idx}"
        bpm_val = raw.get("bpm")
        try:
            bpm = float(bpm_val) if bpm_val is not None and float(bpm_val) > 0 else None
        except (TypeError, ValueError):
            bpm = None
        offset_val = raw.get("offset")
        try:
            offset = (
                float(offset_val)
                if offset_val is not None and float(offset_val) >= 0.0
                else None
            )
        except (TypeError, ValueError):
            offset = None
        cleaned.append({
            "label": label,
            "start": round(start, 3),
            "end": round(end, 3),
            "bpm": bpm,
            "offset": offset,
        })

    cleaned.sort(key=lambda item: (item["start"], item["end"]))
    # Prevent overlapping segments by clamping each start to the previous end.
    non_overlapping: list[dict] = []
    prev_end = 0.0
    for item in cleaned:
        start = max(item["start"], prev_end)
        if item["end"] - start < 2.0:
            continue
        non_overlapping.append({
            **item,
            "start": round(start, 3),
            "end": round(item["end"], 3),
        })
        prev_end = item["end"]
    return non_overlapping


def _local_peak_bpm(envelope: np.ndarray, frame_rate: float) -> float | None:
    """Estimate dominant BPM in a short onset envelope window via ACF."""
    if len(envelope) < 16 or frame_rate <= 0:
        return None
    sig = np.asarray(envelope, dtype=np.float64)
    sig = sig - float(np.mean(sig))
    energy = float(np.dot(sig, sig))
    if energy <= 1e-10:
        return None
    min_lag = max(2, int(round(frame_rate * 60.0 / 185.0)))
    max_lag = min(len(sig) // 2, int(round(frame_rate * 60.0 / 65.0)))
    if max_lag <= min_lag:
        return None
    fft_size = 1 << (2 * len(sig) - 1).bit_length()
    spec = np.fft.rfft(sig, n=fft_size)
    acf = np.fft.irfft(spec * np.conjugate(spec), n=fft_size)[:len(sig)]
    if acf[0] <= 1e-12:
        return None
    acf = acf / acf[0]
    best_lag = int(np.argmax(acf[min_lag:max_lag + 1])) + min_lag
    if float(acf[best_lag]) < 0.14:
        return None
    return float(60.0 * frame_rate / best_lag)


def _merge_close_boundaries(
    boundaries: list[float], duration: float, min_segment_sec: float
) -> list[float]:
    """Keep sorted interior boundaries separated by at least min_segment_sec."""
    accepted: list[float] = []
    for pos in sorted(boundaries):
        if pos < min_segment_sec or duration - pos < min_segment_sec:
            continue
        if accepted and pos - accepted[-1] < min_segment_sec:
            continue
        accepted.append(round(pos, 3))
    return accepted


def detect_clip_segments(
    y: np.ndarray,
    sr: int,
    hop_length: int = 512,
    min_silence_sec: float = 1.5,
    min_segment_sec: float = 10.0,
    tempo_change_ratio: float = 0.08,
    cancel_check=None,
) -> list[dict]:
    """Detect candidate song/tempo-change segments within a single audio clip.

    Combines two lightweight cues:
    1. Quiet/silence gaps (>= min_silence_sec) between songs.
    2. Sustained local BPM shifts (>= tempo_change_ratio) across 8s windows.
    """
    if sr <= 0 or len(y) < sr * 4:
        return []
    duration = len(y) / float(sr)
    if duration < min_segment_sec * 1.5:
        return [{"label": "구간 1", "start": 0.0, "end": round(duration, 3), "bpm": None, "offset": None}]

    if cancel_check is not None and cancel_check():
        return []

    rms = librosa.feature.rms(y=y, hop_length=hop_length)[0]
    frame_rate = sr / float(hop_length)
    peak_rms = float(np.percentile(rms, 98)) if len(rms) else 0.0
    silence_threshold = max(peak_rms * 0.04, 1e-5)

    # 1. Silence/break boundaries (midpoint of each sustained quiet gap).
    boundaries: list[float] = []
    min_silence_frames = max(1, int(round(min_silence_sec * frame_rate)))
    is_quiet = rms < silence_threshold
    run_start: int | None = None
    for idx, quiet in enumerate(is_quiet):
        if quiet and run_start is None:
            run_start = idx
        elif not quiet and run_start is not None:
            if idx - run_start >= min_silence_frames:
                mid_frame = (run_start + idx) / 2.0
                boundaries.append(mid_frame / frame_rate)
            run_start = None

    if cancel_check is not None and cancel_check():
        return []

    # 2. Local tempo-shift boundaries (using half-rate onset envelope for speed).
    onset_sr = sr / 2.0
    onset_env = librosa.onset.onset_strength(
        y=np.asarray(y[::2], dtype=np.float32), sr=onset_sr, hop_length=hop_length
    )
    onset_fps = onset_sr / float(hop_length)
    win_frames = max(16, int(round(8.0 * onset_fps)))
    step_frames = max(4, int(round(2.0 * onset_fps)))

    window_bpms: list[tuple[float, float]] = []
    for start_f in range(0, max(0, len(onset_env) - win_frames + 1), step_frames):
        if cancel_check is not None and cancel_check():
            return []
        est_bpm = _local_peak_bpm(onset_env[start_f:start_f + win_frames], onset_fps)
        if est_bpm is not None:
            center_sec = (start_f + win_frames * 0.5) / onset_fps
            window_bpms.append((center_sec, est_bpm))

    # Compare consecutive stable windows (ignoring 2x/0.5x octave jumps).
    if len(window_bpms) >= 4:
        for i in range(1, len(window_bpms) - 1):
            t_curr, bpm_prev = window_bpms[i - 1]
            t_next, bpm_curr = window_bpms[i]
            _, bpm_after = window_bpms[i + 1]
            # Normalize octave ratio to [0.71, 1.41] so half/double-time alone doesn't false-trigger.
            ratio_curr = bpm_curr / max(bpm_prev, 1e-6)
            while ratio_curr > 1.45:
                ratio_curr /= 2.0
            while ratio_curr < 0.69:
                ratio_curr *= 2.0
            ratio_after = bpm_after / max(bpm_prev, 1e-6)
            while ratio_after > 1.45:
                ratio_after /= 2.0
            while ratio_after < 0.69:
                ratio_after *= 2.0
            if (
                abs(ratio_curr - 1.0) >= tempo_change_ratio
                and abs(ratio_after - 1.0) >= tempo_change_ratio
            ):
                boundaries.append((t_curr + t_next) * 0.5)

    merged = _merge_close_boundaries(boundaries, duration, min_segment_sec)
    points = [0.0] + merged + [round(duration, 3)]
    segments: list[dict] = []
    for idx in range(len(points) - 1):
        start, end = points[idx], points[idx + 1]
        if end - start >= 2.0:
            segments.append({
                "label": f"구간 {len(segments) + 1}",
                "start": round(start, 3),
                "end": round(end, 3),
                "bpm": None,
                "offset": None,
            })
    return segments


def verify_first_beat_candidates(
    y: np.ndarray,
    sr: int,
    beat_times: list[float],
    first_beat_index: int,
    bpm: float,
    max_shift: int = 3,
    onset_envelope: np.ndarray | None = None,
) -> dict:
    """Evaluate phase/downbeat support around first_beat_index to flag ambiguity.

    Returns a diagnostic summary with confidence ('높음' / '보통' / '낮음'),
    candidate scores, and an optional recommended alternative beat index.
    """
    if (
        sr <= 0
        or not beat_times
        or not (0 <= first_beat_index < len(beat_times))
        or not math.isfinite(bpm)
        or bpm <= 0
        or len(y) < sr * 2
    ):
        return {
            "status": "insufficient_data",
            "confidence": "낮음",
            "reason": "첫 박 검증을 위한 오디오 또는 박 데이터가 부족합니다.",
            "candidates": [],
        }

    hop = 512
    onset_sr = sr / 2.0
    if onset_envelope is None:
        onset_y = np.asarray(y[::2], dtype=np.float32)
        envelope = librosa.onset.onset_strength(
            y=onset_y, sr=onset_sr, hop_length=hop
        ).astype(np.float64)
    else:
        envelope = np.asarray(onset_envelope, dtype=np.float64)

    if len(envelope) == 0 or float(np.max(envelope)) <= 1e-10:
        return {
            "status": "no_onset_activity",
            "confidence": "낮음",
            "reason": "타격(onset) 신호가 약해 첫 박 검증이 어렵습니다.",
            "candidates": [],
        }

    frame_rate = onset_sr / hop
    scale = max(float(np.percentile(np.maximum(envelope, 0.0), 95)), 1e-9)
    tol_frames = max(1, int(round(0.06 * frame_rate)))

    # Precompute local peak onset support at each beat index.
    beat_support = np.zeros(len(beat_times), dtype=np.float64)
    for idx, t_sec in enumerate(beat_times):
        center = int(round(t_sec * frame_rate))
        if 0 <= center < len(envelope):
            left = max(0, center - tol_frames)
            right = min(len(envelope), center + tol_frames + 1)
            beat_support[idx] = float(np.max(np.maximum(envelope[left:right], 0.0))) / scale

    min_idx = max(0, first_beat_index - max_shift)
    max_idx = min(len(beat_times) - 1, first_beat_index + max_shift)

    candidates: list[dict] = []
    for cand_idx in range(min_idx, max_idx + 1):
        # Measure 4-beat downbeat accent: beats at cand_idx + 4*k vs other beats after cand_idx.
        downbeat_vals = beat_support[cand_idx::4]
        if len(downbeat_vals) == 0:
            continue
        other_mask = np.ones(len(beat_times) - cand_idx, dtype=bool)
        other_mask[::4] = False
        other_vals = beat_support[cand_idx:][other_mask]
        downbeat_mean = float(np.mean(downbeat_vals))
        other_mean = float(np.mean(other_vals)) if len(other_vals) else downbeat_mean
        accent_ratio = downbeat_mean / max(other_mean, 1e-4)
        local_strength = float(beat_support[cand_idx])
        # Combine sustained 4-beat accent ratio with immediate onset presence at the candidate beat.
        score = 0.65 * accent_ratio + 0.35 * min(2.0, local_strength)
        candidates.append({
            "beat_index": int(cand_idx),
            "beat_number": int(cand_idx - first_beat_index + 1),
            "time_seconds": float(beat_times[cand_idx]),
            "local_onset": round(local_strength, 3),
            "downbeat_accent_ratio": round(accent_ratio, 3),
            "score": round(score, 4),
            "is_current": cand_idx == first_beat_index,
        })

    if not candidates:
        return {
            "status": "no_candidates",
            "confidence": "낮음",
            "reason": "후보 박을 평가할 수 없습니다.",
            "candidates": [],
        }

    ranked = sorted(candidates, key=lambda c: c["score"], reverse=True)
    best = ranked[0]
    current = next((c for c in candidates if c["is_current"]), best)
    second = ranked[1] if len(ranked) > 1 else None

    margin = (best["score"] - second["score"]) / max(best["score"], 1e-6) if second else 1.0
    if best["beat_index"] == first_beat_index and margin >= 0.12 and current["local_onset"] >= 0.25:
        confidence = "높음"
        reason = f"현재 1박({format_hms(current['time_seconds'])})의 강박 및 어택 지지가 뚜렷합니다."
    elif best["beat_index"] == first_beat_index and margin >= 0.04:
        confidence = "보통"
        reason = (
            f"현재 1박({format_hms(current['time_seconds'])})이 가장 유력하지만 "
            f"인접 박({format_hms(second['time_seconds'])})과 차이가 크지 않습니다."
            if second else "현재 1박이 무난합니다."
        )
    else:
        confidence = "낮음"
        if best["beat_index"] != first_beat_index:
            reason = (
                f"현재 1박({format_hms(current['time_seconds'])})보다 "
                f"{format_hms(best['time_seconds'])}(강박비 {best['downbeat_accent_ratio']:.2f}x)가 "
                "첫 박 후보로 더 강하게 나타납니다. 수동 확인을 권장합니다."
            )
        else:
            reason = "인접 박들과 강박 차이가 작아 첫 박 위치가 애매합니다. 파형으로 확인하세요."

    return {
        "status": "ok",
        "confidence": confidence,
        "reason": reason,
        "current_beat_index": int(first_beat_index),
        "current_time_seconds": float(beat_times[first_beat_index]),
        "recommended_beat_index": int(best["beat_index"]),
        "recommended_time_seconds": float(best["time_seconds"]),
        "candidates": ranked,
    }
