from __future__ import annotations

import json
import math
import os
import tempfile
from pathlib import Path

import numpy as np

WAVEFORM_CACHE_VERSION = 1
WAVEFORM_BINS_PER_SECOND = 100


def waveform_cache_path(media_path: str | Path) -> Path:
    """Return a sidecar cache path without changing the analysis project JSON."""
    source = Path(media_path)
    tag = f"{source.stem}_{source.suffix.lstrip('.').lower() or 'media'}"
    return (
        source.parent
        / "output_timecodes"
        / ".waveform_cache"
        / f"{tag}_waveform.npz"
    )


def build_waveform_envelope(
    samples: np.ndarray,
    sample_rate: int,
    bins_per_second: int = WAVEFORM_BINS_PER_SECOND,
) -> tuple[np.ndarray, np.ndarray, float]:
    """Reduce mono PCM into per-bin min/max values and the exact bin duration."""
    if sample_rate <= 0 or bins_per_second <= 0:
        raise ValueError("샘플레이트와 파형 해상도는 1 이상이어야 합니다.")
    values = np.asarray(samples, dtype=np.float32)
    if values.ndim != 1:
        raise ValueError("파형 생성 입력은 모노 1차원 오디오여야 합니다.")
    if values.size == 0:
        raise ValueError("파형을 생성할 오디오 샘플이 없습니다.")
    # Check long recordings in bounded chunks to avoid a file-sized
    # temporary boolean array during finite-value validation.
    for start in range(0, values.size, 1_000_000):
        if not np.all(np.isfinite(values[start:start + 1_000_000])):
            raise ValueError("오디오 샘플에 유효하지 않은 숫자가 포함되어 있습니다.")

    samples_per_bin = max(1, int(round(sample_rate / bins_per_second)))
    full_bin_count, remainder = divmod(values.size, samples_per_bin)
    if full_bin_count:
        complete = values[:full_bin_count * samples_per_bin].reshape(
            full_bin_count, samples_per_bin
        )
        minimum = np.min(complete, axis=1).astype(np.float32, copy=False)
        maximum = np.max(complete, axis=1).astype(np.float32, copy=False)
    else:
        minimum = np.empty(0, dtype=np.float32)
        maximum = np.empty(0, dtype=np.float32)

    if remainder:
        final_bin = values[full_bin_count * samples_per_bin:]
        minimum = np.concatenate((minimum, np.asarray([np.min(final_bin)], dtype=np.float32)))
        maximum = np.concatenate((maximum, np.asarray([np.max(final_bin)], dtype=np.float32)))
    return minimum, maximum, samples_per_bin / float(sample_rate)


def save_waveform_cache(
    media_path: str | Path,
    samples: np.ndarray,
    sample_rate: int,
    cancel_check=None,
) -> Path:
    """Atomically save a compact, rebuildable waveform cache for one source file."""
    source = Path(media_path).resolve()
    stat = source.stat()
    minimum, maximum, bin_duration = build_waveform_envelope(
        samples, sample_rate
    )
    if cancel_check is not None and cancel_check():
        raise RuntimeError("파형 캐시 저장이 취소되었습니다.")

    cache_path = waveform_cache_path(source)
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    metadata = {
        "format_version": WAVEFORM_CACHE_VERSION,
        "source_path": str(source),
        "source_size": stat.st_size,
        "source_mtime_ns": stat.st_mtime_ns,
        "duration_seconds": float(len(samples) / sample_rate),
        "sample_rate": int(sample_rate),
        "bin_duration_seconds": float(bin_duration),
        "bins_per_second": WAVEFORM_BINS_PER_SECOND,
    }

    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=cache_path.parent,
            prefix=cache_path.name + ".",
            suffix=".tmp",
            delete=False,
        ) as handle:
            temporary_path = Path(handle.name)
            np.savez(
                handle,
                metadata=np.asarray(json.dumps(metadata, ensure_ascii=False)),
                minimum=minimum,
                maximum=maximum,
            )
            handle.flush()
            os.fsync(handle.fileno())
        if cancel_check is not None and cancel_check():
            raise RuntimeError("파형 캐시 저장이 취소되었습니다.")
        os.replace(temporary_path, cache_path)
    except Exception:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
        raise
    return cache_path


def load_waveform_cache(media_path: str | Path) -> dict | None:
    """Load a cache only when it still belongs to the exact current source file."""
    source = Path(media_path).resolve()
    try:
        stat = source.stat()
    except OSError:
        return None

    cache_path = waveform_cache_path(source)
    if not cache_path.is_file():
        return None

    try:
        with np.load(cache_path, allow_pickle=False) as archive:
            metadata = json.loads(str(archive["metadata"].item()))
            minimum = np.asarray(archive["minimum"], dtype=np.float32)
            maximum = np.asarray(archive["maximum"], dtype=np.float32)

        if not isinstance(metadata, dict):
            return None
        if metadata.get("format_version") != WAVEFORM_CACHE_VERSION:
            return None
        if metadata.get("source_path") != str(source):
            return None
        if metadata.get("source_size") != stat.st_size:
            return None
        if metadata.get("source_mtime_ns") != stat.st_mtime_ns:
            return None
        bin_duration = float(metadata.get("bin_duration_seconds", 0))
        duration = float(metadata.get("duration_seconds", 0))
        if (
            minimum.ndim != 1
            or maximum.ndim != 1
            or minimum.size == 0
            or minimum.shape != maximum.shape
            or not np.all(np.isfinite(minimum))
            or not np.all(np.isfinite(maximum))
            or not math.isfinite(bin_duration)
            or bin_duration <= 0
            or not math.isfinite(duration)
            or duration <= 0
        ):
            return None
        return {
            "minimum": minimum,
            "maximum": maximum,
            "bin_duration_seconds": bin_duration,
            "duration_seconds": duration,
            "cache_path": cache_path,
        }
    except Exception:
        # Corrupt, truncated, or incompatible caches are disposable.
        return None
