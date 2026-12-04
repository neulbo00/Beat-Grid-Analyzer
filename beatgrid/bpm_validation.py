"""Supplementary multi-band evidence for BPM candidates.

This module reports acoustic evidence only. It never chooses or changes a BPM.
"""
from __future__ import annotations

import math

import librosa
import numpy as np


BANDS = (
    ("low", 30.0, 160.0),
    ("low_mid", 160.0, 500.0),
    ("mid_high", 500.0, 2000.0),
    ("high", 2000.0, 5000.0),
)


class BpmValidationCancelled(Exception):
    """Raised when supplementary BPM diagnostics are cancelled."""


def _check_cancel(cancel_check):
    if cancel_check is not None and cancel_check():
        raise BpmValidationCancelled("다중 대역 BPM 진단이 취소되었습니다.")


def _normalized_acf(values: np.ndarray, lag: int) -> float:
    if lag < 1 or len(values) <= lag + 2:
        return 0.0
    signal = np.asarray(values, dtype=np.float64)
    signal = signal - float(np.mean(signal))
    energy = float(np.dot(signal, signal))
    if energy <= 1e-12:
        return 0.0
    return float(np.dot(signal[:-lag], signal[lag:]) / energy)


def _phase_alignment(values: np.ndarray, lag: float, scale: float) -> float:
    if len(values) < 8 or lag <= 1.0 or scale <= 1e-12:
        return 0.0
    count = max(1, int((len(values) - lag) / lag))
    beat_numbers = np.arange(count, dtype=np.float64)
    best = 0.0
    for phase_index in range(16):
        phase = phase_index * lag / 16.0
        positions = np.rint(phase + beat_numbers * lag).astype(int)
        positions = positions[(positions >= 0) & (positions < len(values))]
        if len(positions):
            best = max(best, float(np.mean(np.maximum(values[positions], 0.0))))
    return float(best / scale)


def score_multiband_candidates(
    envelopes: dict[str, np.ndarray],
    frame_rate: float,
    candidates: list[dict],
    cancel_check=None,
) -> dict:
    """Score supplied BPMs against independent band envelopes without ranking them."""
    if not math.isfinite(frame_rate) or frame_rate <= 0:
        return {"status": "invalid_frame_rate", "candidates": []}
    usable = {}
    for name, values in envelopes.items():
        signal = np.asarray(values, dtype=np.float64)
        if len(signal) >= 32 and np.all(np.isfinite(signal)) and float(np.std(signal)) > 1e-10:
            usable[name] = signal
    if not usable:
        return {"status": "no_feature_activity", "candidates": []}

    results = []
    for candidate in candidates:
        _check_cancel(cancel_check)
        try:
            bpm = float(candidate["bpm"])
        except (KeyError, TypeError, ValueError):
            continue
        if not math.isfinite(bpm) or not 30.0 <= bpm <= 300.0:
            continue
        lag_float = frame_rate * 60.0 / bpm
        lag = int(round(lag_float))
        band_results = {}
        for name, signal in usable.items():
            _check_cancel(cancel_check)
            scale = max(float(np.percentile(np.maximum(signal, 0.0), 95)), 1e-9)
            periodicity = _normalized_acf(signal, lag)
            alignment = _phase_alignment(signal, lag_float, scale)
            segment_scores = []
            segment_size = len(signal) // 4
            for section in range(4):
                start = section * segment_size
                end = (section + 1) * segment_size if section < 3 else len(signal)
                if end - start > lag + 3:
                    segment_scores.append(_normalized_acf(signal[start:end], lag))
            band_results[name] = {
                "periodicity": periodicity,
                "phase_alignment": alignment,
                "segment_periodicity": segment_scores,
                "segment_spread": float(np.std(segment_scores)) if segment_scores else None,
            }
        periodicities = [item["periodicity"] for item in band_results.values()]
        alignments = [item["phase_alignment"] for item in band_results.values()]
        results.append({
            "bpm": bpm,
            "bands": band_results,
            "supported_band_count": sum(value > 0.10 for value in periodicities),
            "mean_band_periodicity": float(np.mean(periodicities)),
            "mean_band_alignment": float(np.mean(alignments)),
            "interpretation": "음향 대역별 관측값이며 음악적 BPM 정답 확률이 아닙니다.",
        })
    return {
        "status": "ok" if results else "no_candidates",
        "method": "four_band_spectral_flux",
        "frame_rate": float(frame_rate),
        "band_definitions_hz": {name: [low, high] for name, low, high in BANDS},
        "candidate_count": len(results),
        "support_periodicity_threshold": 0.10,
        "candidates": results,
        "interpretation": "대역별 반복성과 위상 정렬 참고값입니다. half/double 및 마디 수준은 별도 음악적 검증이 필요합니다.",
    }


def analyze_multiband_bpm_candidates(
    y: np.ndarray,
    sr: int,
    candidates: list[dict],
    hop_length: int,
    cancel_check=None,
) -> dict:
    """Build low-cost half-rate spectral-flux envelopes and score BPM candidates."""
    if sr <= 0 or len(y) < sr * 4 or hop_length <= 0:
        return {"status": "insufficient_audio", "candidates": []}
    _check_cancel(cancel_check)
    half_rate_audio = np.asarray(y[::2], dtype=np.float32)
    half_sr = sr / 2.0
    spectrum = np.abs(librosa.stft(
        half_rate_audio, n_fft=2048, hop_length=hop_length
    )).astype(np.float32)
    _check_cancel(cancel_check)
    frequencies = librosa.fft_frequencies(sr=int(half_sr), n_fft=2048)
    log_spectrum = np.log1p(spectrum)
    positive_flux = np.maximum(np.diff(log_spectrum, axis=1), 0.0)
    envelopes = {}
    for name, low, high in BANDS:
        _check_cancel(cancel_check)
        mask = (frequencies >= low) & (frequencies < high)
        if int(np.count_nonzero(mask)) < 2:
            continue
        band_flux = positive_flux[mask].mean(axis=0)
        if len(band_flux):
            band_flux = np.concatenate(([0.0], band_flux)).astype(np.float64)
            scale = max(float(np.percentile(band_flux, 95)), 1e-9)
            envelopes[name] = band_flux / scale
    return score_multiband_candidates(
        envelopes, half_sr / hop_length, candidates, cancel_check
    )
