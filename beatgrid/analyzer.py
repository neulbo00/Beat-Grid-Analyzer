from __future__ import annotations

import csv
import json
import math
import os
import re
from fractions import Fraction
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

import librosa
import numpy as np

from .waveform import save_waveform_cache
from .process_utils import no_console_kwargs
from .ffmpeg_utils import resolve_ffmpeg_binary
from .bpm_validation import BpmValidationCancelled, analyze_multiband_bpm_candidates
from .segments import normalize_segments, verify_first_beat_candidates

SR = 22050
HOP = 512
BPM_MIN, BPM_MAX = 70.0, 180.0
VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".avi", ".m4v", ".mxf", ".mts", ".m2ts", ".ts"}
AUDIO_EXTS = {".wav", ".mp3", ".flac", ".m4a", ".aac", ".ogg"}
SUPPORTED_EXTS = VIDEO_EXTS | AUDIO_EXTS


class AnalysisCancelled(Exception):
    """Raised when the user requests cancellation at a safe checkpoint."""


def _check_cancel(cancel_check):
    if cancel_check is not None and cancel_check():
        raise AnalysisCancelled("사용자가 분석 중단을 요청했습니다.")


@dataclass
class Analysis:
    path: Path
    bpm: float
    raw_bpm: float
    offset: float
    duration: float
    beat_times: list[float]
    vocal_flags: list[bool]
    energies: list[float]
    auto_vocal_flags: list[bool]
    first_beat_index: int = 0
    video_fps: float | None = None
    timecode_mode: str = "unknown"
    timecode_source: str = "없음"
    source_start_timecode: str | None = None
    source_start_seconds: float | None = None
    srt_export_warning: str | None = None
    music_start: float | None = None
    music_start_score: float | None = None
    detected_first_beat: float | None = None
    bpm_diagnostics: dict | None = None
    first_beat_diagnostics: dict | None = None
    sensitivity: float = 0.85
    min_run: int = 2
    bpm_range_start: float = 0.0
    bpm_range_duration: float = 0.0
    segments: list[dict] | None = None
    first_beat_verification: dict | None = None


PROJECT_FORMAT = "beat-grid-analyzer-project"
PROJECT_SCHEMA_VERSION = 1


def analysis_project_path(result: Analysis, output_dir: str | Path) -> Path:
    """Return the stable project-file path associated with an analysis."""
    tag = f"{result.path.stem}_{result.path.suffix.lstrip('.').lower()}"
    return Path(output_dir) / f"{tag}_분석프로젝트.bga.json"


def save_analysis_project(
    result: Analysis,
    project_path: str | Path,
    output_settings: dict | None = None,
) -> Path:
    """Atomically save the complete editable analysis state as a project JSON."""
    destination = Path(project_path)
    destination.parent.mkdir(parents=True, exist_ok=True)

    source_info = {"path": str(result.path.resolve()), "size": None, "mtime_ns": None}
    try:
        source_stat = result.path.stat()
        source_info["size"] = source_stat.st_size
        source_info["mtime_ns"] = source_stat.st_mtime_ns
    except OSError:
        pass

    payload = {
        "format": PROJECT_FORMAT,
        "schema_version": PROJECT_SCHEMA_VERSION,
        "source": source_info,
        "analysis": {
            "path": str(result.path.resolve()),
            "bpm": result.bpm,
            "raw_bpm": result.raw_bpm,
            "offset": result.offset,
            "duration": result.duration,
            "beat_times": result.beat_times,
            "vocal_flags": result.vocal_flags,
            "energies": result.energies,
            "auto_vocal_flags": result.auto_vocal_flags,
            "first_beat_index": result.first_beat_index,
            "video_fps": result.video_fps,
            "timecode_mode": result.timecode_mode,
            "timecode_source": result.timecode_source,
            "source_start_timecode": result.source_start_timecode,
            "source_start_seconds": result.source_start_seconds,
            "music_start": result.music_start,
            "music_start_score": result.music_start_score,
            "detected_first_beat": result.detected_first_beat,
            "bpm_diagnostics": result.bpm_diagnostics,
            "first_beat_diagnostics": result.first_beat_diagnostics,
            "sensitivity": result.sensitivity,
            "min_run": result.min_run,
            "bpm_range_start": result.bpm_range_start,
            "bpm_range_duration": result.bpm_range_duration,
            "segments": result.segments,
            "first_beat_verification": result.first_beat_verification,
        },
        "output_settings": {
            "beats_per_line": int((output_settings or {}).get("beats_per_line", 8)),
            "group_beats": int((output_settings or {}).get("group_beats", 4)),
            "srt_time_basis": (output_settings or {}).get("srt_time_basis", "media"),
        },
    }

    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=destination.parent,
            prefix=destination.name + ".",
            suffix=".tmp",
            delete=False,
        ) as handle:
            temporary_path = Path(handle.name)
            json.dump(payload, handle, ensure_ascii=False, indent=2, allow_nan=False)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_path, destination)
    except Exception:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
        raise
    return destination


def load_analysis_project(
    project_path: str | Path,
) -> tuple[Analysis, dict, str | None]:
    """Load and validate a saved analysis without opening or reanalyzing media."""
    project_file = Path(project_path)
    try:
        payload = json.loads(project_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"프로젝트 파일을 읽을 수 없습니다: {error}") from error

    if not isinstance(payload, dict) or payload.get("format") != PROJECT_FORMAT:
        raise ValueError("Beat Grid Analyzer 프로젝트 파일이 아닙니다.")
    schema_version = payload.get("schema_version")
    if (
        isinstance(schema_version, bool)
        or not isinstance(schema_version, int)
        or schema_version != PROJECT_SCHEMA_VERSION
    ):
        raise ValueError(
            f"지원하지 않는 프로젝트 형식 버전입니다: {payload.get('schema_version')}"
        )

    data = payload.get("analysis")
    if not isinstance(data, dict):
        raise ValueError("프로젝트에 분석 데이터가 없습니다.")

    def required_number(key: str) -> float:
        value = data.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"프로젝트 숫자 데이터가 올바르지 않습니다: {key}")
        value = float(value)
        if not math.isfinite(value):
            raise ValueError(f"프로젝트 숫자 데이터가 유효하지 않습니다: {key}")
        return value

    def optional_number(key: str) -> float | None:
        value = data.get(key)
        if value is None:
            return None
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"프로젝트 선택 숫자 데이터가 올바르지 않습니다: {key}")
        value = float(value)
        if not math.isfinite(value):
            raise ValueError(f"프로젝트 선택 숫자 데이터가 유효하지 않습니다: {key}")
        return value

    source_path = data.get("path")
    if not isinstance(source_path, str) or not source_path.strip():
        raise ValueError("프로젝트의 원본 미디어 경로가 없습니다.")

    beat_times = data.get("beat_times")
    energies = data.get("energies")
    vocal_flags = data.get("vocal_flags")
    auto_vocal_flags = data.get("auto_vocal_flags")
    if not all(isinstance(values, list) for values in (
        beat_times, energies, vocal_flags, auto_vocal_flags
    )):
        raise ValueError("프로젝트의 박별 데이터 배열이 올바르지 않습니다.")
    count = len(beat_times)
    if count == 0 or any(len(values) != count for values in (
        energies, vocal_flags, auto_vocal_flags
    )):
        raise ValueError("프로젝트의 박별 데이터 개수가 서로 다르거나 비어 있습니다.")

    def numeric_array(values: list, key: str) -> list[float]:
        converted = []
        for value in values:
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"프로젝트 박별 숫자 배열이 올바르지 않습니다: {key}")
            number = float(value)
            if not math.isfinite(number):
                raise ValueError(f"프로젝트 박별 숫자 값이 유효하지 않습니다: {key}")
            converted.append(number)
        return converted

    if any(type(value) is not bool for value in vocal_flags + auto_vocal_flags):
        raise ValueError("프로젝트의 보컬 판정 배열은 true/false만 허용합니다.")
    first_beat_index = data.get("first_beat_index")
    if isinstance(first_beat_index, bool) or not isinstance(first_beat_index, int):
        raise ValueError("프로젝트 첫 박 인덱스가 올바르지 않습니다.")
    if not 0 <= first_beat_index < count:
        raise ValueError("프로젝트 첫 박 인덱스가 박 데이터 범위를 벗어났습니다.")

    timecode_mode = data.get("timecode_mode", "unknown")
    timecode_source = data.get("timecode_source", "없음")
    source_start_timecode = data.get("source_start_timecode")
    if not isinstance(timecode_mode, str) or not isinstance(timecode_source, str):
        raise ValueError("프로젝트 영상 타임코드 메타데이터가 올바르지 않습니다.")
    if source_start_timecode is not None and not isinstance(source_start_timecode, str):
        raise ValueError("프로젝트 원본 시작 TC가 올바르지 않습니다.")

    sensitivity_value = optional_number("sensitivity") if data.get("sensitivity") is not None else 0.85
    min_run_value = data.get("min_run", 2)
    bpm_range_start_value = optional_number("bpm_range_start") if data.get("bpm_range_start") is not None else 0.0
    bpm_range_duration_value = optional_number("bpm_range_duration") if data.get("bpm_range_duration") is not None else 0.0
    if not 0.3 <= sensitivity_value <= 1.5:
        raise ValueError("프로젝트 보컬 민감도 설정이 범위를 벗어났습니다.")
    if isinstance(min_run_value, bool) or not isinstance(min_run_value, int) or not 1 <= min_run_value <= 16:
        raise ValueError("프로젝트 최소 유지 박 수 설정이 올바르지 않습니다.")
    if bpm_range_start_value < 0 or bpm_range_duration_value < 0:
        raise ValueError("프로젝트 BPM 분석 구간 설정이 올바르지 않습니다.")

    analysis = Analysis(
        path=Path(source_path),
        bpm=required_number("bpm"),
        raw_bpm=required_number("raw_bpm"),
        offset=required_number("offset"),
        duration=required_number("duration"),
        beat_times=numeric_array(beat_times, "beat_times"),
        vocal_flags=list(vocal_flags),
        energies=numeric_array(energies, "energies"),
        auto_vocal_flags=list(auto_vocal_flags),
        first_beat_index=first_beat_index,
        video_fps=optional_number("video_fps"),
        timecode_mode=timecode_mode,
        timecode_source=timecode_source,
        source_start_timecode=source_start_timecode,
        source_start_seconds=optional_number("source_start_seconds"),
        music_start=optional_number("music_start"),
        music_start_score=optional_number("music_start_score"),
        detected_first_beat=optional_number("detected_first_beat"),
        bpm_diagnostics=(data.get("bpm_diagnostics") if isinstance(data.get("bpm_diagnostics"), dict) else None),
        first_beat_diagnostics=(data.get("first_beat_diagnostics") if isinstance(data.get("first_beat_diagnostics"), dict) else None),
        sensitivity=sensitivity_value,
        min_run=min_run_value,
        bpm_range_start=bpm_range_start_value,
        bpm_range_duration=bpm_range_duration_value,
        segments=(data.get("segments") if isinstance(data.get("segments"), list) else None),
        first_beat_verification=(
            data.get("first_beat_verification")
            if isinstance(data.get("first_beat_verification"), dict)
            else None
        ),
    )

    settings = payload.get("output_settings", {})
    if not isinstance(settings, dict):
        raise ValueError("프로젝트 출력 설정이 올바르지 않습니다.")
    beats_per_line = settings.get("beats_per_line", 8)
    group_beats = settings.get("group_beats", 4)
    srt_time_basis = settings.get("srt_time_basis", "media")
    if isinstance(beats_per_line, bool) or not isinstance(beats_per_line, int):
        raise ValueError("프로젝트 한 줄 표시 그룹 수가 올바르지 않습니다.")
    if isinstance(group_beats, bool) or not isinstance(group_beats, int):
        raise ValueError("프로젝트 표시 그룹당 원본 박 수가 올바르지 않습니다.")
    if (
        not 1 <= beats_per_line <= 32
        or group_beats not in {2, 4}
        or srt_time_basis not in {"media", "source"}
    ):
        raise ValueError("프로젝트 출력 설정 값이 지원 범위를 벗어났습니다.")
    output_settings = {
        "beats_per_line": beats_per_line,
        "group_beats": group_beats,
        "srt_time_basis": srt_time_basis,
    }

    warnings = []
    source_info = payload.get("source", {})
    if isinstance(source_info, dict):
        recorded_size = source_info.get("size")
        recorded_mtime = source_info.get("mtime_ns")
        try:
            current_stat = analysis.path.stat()
        except OSError:
            warnings.append(
                "원본 미디어를 찾을 수 없습니다. 저장된 분석 데이터로 출력만 재생성합니다."
            )
        else:
            if (
                recorded_size is not None and recorded_size != current_stat.st_size
            ) or (
                recorded_mtime is not None and recorded_mtime != current_stat.st_mtime_ns
            ):
                warnings.append(
                    "원본 미디어의 크기 또는 수정 시각이 저장 당시와 다릅니다. "
                    "현재 프로젝트의 박자 데이터는 저장된 분석 기준으로 유지됩니다."
                )
    else:
        warnings.append("원본 미디어 식별 정보가 없어 파일 동일성을 확인하지 못했습니다.")

    return analysis, output_settings, ("\n".join(warnings) if warnings else None)


def format_tc(seconds: float, srt: bool = False) -> str:
    total_ms = int(round(max(seconds, 0) * 1000))
    hours, remainder = divmod(total_ms, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    seconds_part, milliseconds = divmod(remainder, 1000)
    if srt:
        return f"{hours:02d}:{minutes:02d}:{seconds_part:02d},{milliseconds:03d}"
    if hours:
        return f"{hours}:{minutes:02d}:{seconds_part:02d}.{milliseconds // 100}"
    return f"{minutes:02d}:{seconds_part:02d}.{milliseconds // 100}"


def fold_bpm(bpm: float) -> float:
    """Fold half/double-time estimates into the preferred BPM range."""
    if bpm <= 0:
        return bpm
    while bpm < BPM_MIN:
        bpm *= 2
    while bpm > BPM_MAX:
        bpm /= 2
    return bpm


def refine_bpm(
    percussive_segment: np.ndarray,
    sr: int,
    detected_bpm: float,
    cancel_check=None,
) -> float:
    """Refine librosa's quantized tempo estimate by onset-grid alignment.

    ``beat_track`` can only report tempos whose period is a whole number of
    analysis frames, so at hop 512 a true 120 BPM track is reported as
    117.45 BPM and a uniform grid built from that value drifts.  This search
    keeps the detected metrical level (it only looks within +/-4% of the
    folded estimate, which covers the widest half-bin spacing) and picks the
    BPM whose beat grid best aligns with the percussive onset envelope.
    The phase that maximises the score is used only for scoring; the first
    beat is still estimated separately at the refined BPM.  Any failure, a
    silent/too-short segment, or a score improvement too small to trust a
    large move falls back to the detected value unchanged.
    """
    if (
        sr <= 0
        or not math.isfinite(detected_bpm)
        or detected_bpm <= 0
        or percussive_segment is None
        or len(percussive_segment) < sr * 4
    ):
        return float(detected_bpm)
    try:
        _check_cancel(cancel_check)
        envelope = librosa.onset.onset_strength(
            y=np.asarray(percussive_segment, dtype=np.float32),
            sr=sr,
            hop_length=HOP,
        ).astype(np.float64)
    except AnalysisCancelled:
        raise
    except Exception:
        return float(detected_bpm)
    if len(envelope) < 16 or not np.isfinite(envelope).all():
        return float(detected_bpm)
    if float(envelope.max()) <= 0:
        return float(detected_bpm)

    frame_rate = sr / HOP
    frame_index = np.arange(len(envelope), dtype=np.float64)

    def grid_score(bpm: float) -> float:
        period_frames = 60.0 * frame_rate / bpm
        beat_count = int(len(envelope) / period_frames)
        if beat_count < 4:
            return 0.0
        beats = period_frames * np.arange(beat_count, dtype=np.float64)
        best = 0.0
        for step in range(24):
            phase = period_frames * step / 24.0
            score = float(np.interp(beats + phase, frame_index, envelope).mean())
            if score > best:
                best = score
        return best

    base_score = grid_score(float(detected_bpm))
    if base_score <= 0:
        return float(detected_bpm)
    best_bpm = float(detected_bpm)
    best_score = base_score
    # Coarse search across the neighbouring tempo bins, then a fine pass.
    for candidates in (
        np.arange(detected_bpm * 0.96, detected_bpm * 1.04 + 1e-9, 0.1),
        None,
    ):
        if candidates is None:
            candidates = np.arange(best_bpm - 0.1, best_bpm + 0.1 + 1e-9, 0.02)
        for candidate in candidates:
            _check_cancel(cancel_check)
            candidate = float(candidate)
            if not BPM_MIN * 0.9 <= candidate <= BPM_MAX * 1.1:
                continue
            score = grid_score(candidate)
            if score > best_score:
                best_score = score
                best_bpm = candidate
    move_ratio = abs(best_bpm - detected_bpm) / detected_bpm
    if move_ratio > 0.005 and best_score < base_score * 1.02:
        # A large move without a clear alignment gain is not trustworthy
        # (for example speech or noise without a stable beat).
        return float(detected_bpm)
    return float(best_bpm)


def _vocal_frame_energy(harmonic: np.ndarray, sr: int) -> np.ndarray:
    """Mean harmonic magnitude in the vocal band, one value per STFT frame.

    The vocal-band rows are selected before taking magnitudes so a full
    magnitude spectrogram copy is never materialised; the result is the
    same mean the previous full-spectrum calculation produced.
    """
    spectrum = librosa.stft(harmonic, hop_length=HOP)
    frequencies = librosa.fft_frequencies(sr=sr)
    vocal_band = (frequencies >= 300) & (frequencies <= 3400)
    return np.abs(spectrum[vocal_band]).mean(axis=0)

def _build_prebeat_times(first_beat: float, bpm: float) -> list[float]:
    """Build phase-aligned review candidates from media time zero to the anchor.

    These are theoretical BPM-grid candidates, not independent acoustic
    detections. Keeping the full pre-anchor grid lets the user inspect earlier
    beats and choose the correct first beat. Candidates never precede media 0.
    """
    if (
        not math.isfinite(first_beat)
        or not math.isfinite(bpm)
        or first_beat <= 0
        or bpm <= 0
    ):
        return []

    period = 60.0 / bpm
    count = int(math.floor((first_beat + 1e-9) / period))
    if count <= 0:
        return []

    return [
        max(0.0, first_beat - period * index)
        for index in range(count, 0, -1)
        if first_beat - period * index >= -1e-9
    ]


def _detect_first_beat_at_bpm(
    percussive_segment: np.ndarray,
    sr: int,
    bpm: float,
    cancel_check=None,
) -> float | None:
    """Find the first beat at/after a segment boundary on the chosen BPM grid.

    A one-period zero prefix on the onset envelope gives the tracker
    pre-boundary context. Without it, librosa may emit frame zero as a beat even
    when the file was cut between beats. The tempo is fixed to the already
    selected analysis BPM so the phase tracker cannot silently use a different
    tempo from the generated grid. Padding the compact envelope avoids copying
    an entire long audio segment. The returned time is relative to the original
    segment, not the padded envelope.
    """
    if (
        sr <= 0
        or not math.isfinite(bpm)
        or bpm <= 0
        or len(percussive_segment) < sr * 2
    ):
        return None

    _check_cancel(cancel_check)
    period = 60.0 / bpm
    onset_envelope = librosa.onset.onset_strength(
        y=np.asarray(percussive_segment, dtype=np.float32),
        sr=sr,
        hop_length=HOP,
    )
    _check_cancel(cancel_check)
    pad_frames = max(1, int(round(period * sr / HOP)))
    padded_envelope = np.concatenate((
        np.zeros(pad_frames, dtype=np.float32),
        np.asarray(onset_envelope, dtype=np.float32),
    ))
    _, beat_frames = librosa.beat.beat_track(
        onset_envelope=padded_envelope,
        sr=sr,
        hop_length=HOP,
        bpm=float(bpm),
        trim=False,
    )
    _check_cancel(cancel_check)

    beat_times = librosa.frames_to_time(
        beat_frames, sr=sr, hop_length=HOP
    ) - (pad_frames * HOP / sr)
    valid_times = beat_times[beat_times >= 0.0]
    if len(valid_times) == 0:
        return None
    return float(valid_times[0])


def _load_audio(path: Path, cancel_check=None) -> tuple[np.ndarray, int, Path | None]:
    _check_cancel(cancel_check)
    suffix = path.suffix.lower()

    # Raw AAC is not consistently supported by the installed soundfile/libsndfile
    # stack. Decode it through FFmpeg to a temporary PCM WAV, just like video audio.
    if suffix in AUDIO_EXTS and suffix != ".aac":
        y, sr = librosa.load(str(path), sr=SR, mono=True)
        _check_cancel(cancel_check)
        return y, sr, None

    ffmpeg = resolve_ffmpeg_binary("ffmpeg")
    if not ffmpeg:
        raise RuntimeError(
            "AAC 및 동영상 분석에는 FFmpeg가 필요합니다. FFmpeg 설치 후 PATH 등록 또는 BGA_FFMPEG_PATH 환경 변수 지정을 확인하세요."
        )

    temporary = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    temporary.close()
    temporary_path = Path(temporary.name)
    command = [
        ffmpeg, "-y", "-i", str(path), "-vn", "-ac", "1",
        "-ar", str(SR), "-c:a", "pcm_s16le", str(temporary_path),
    ]
    try:
        with tempfile.TemporaryFile() as error_output:
            process = subprocess.Popen(
                command, stdout=subprocess.DEVNULL, stderr=error_output,
                **no_console_kwargs(),
            )
            while process.poll() is None:
                if cancel_check is not None and cancel_check():
                    process.terminate()
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()
                    raise AnalysisCancelled("FFmpeg 오디오 추출을 중단했습니다.")
                try:
                    process.wait(timeout=0.2)
                except subprocess.TimeoutExpired:
                    pass

            if process.returncode:
                error_output.seek(0)
                detail = error_output.read().decode("utf-8", errors="replace")
                raise subprocess.CalledProcessError(
                    process.returncode, command, stderr=detail
                )

        _check_cancel(cancel_check)
        y, sr = librosa.load(str(temporary_path), sr=SR, mono=True)
        _check_cancel(cancel_check)
        return y, sr, temporary_path
    except Exception:
        temporary_path.unlink(missing_ok=True)
        raise



def _parse_rate(value: str | None) -> float | None:
    if not value or value in {"0/0", "N/A"}:
        return None
    try:
        rate = float(Fraction(value))
    except (ValueError, ZeroDivisionError):
        return None
    return rate if math.isfinite(rate) and 1.0 <= rate <= 240.0 else None


def probe_video_timing(path: Path, fallback_mode: str = "DF") -> dict:
    """Read video frame rate and explicit embedded timecode notation via ffprobe."""
    result = {
        "fps": None,
        "timecode_mode": "unknown",
        "timecode_source": "메타데이터 없음",
        "source_start_timecode": None,
        "source_start_seconds": None,
    }
    if path.suffix.lower() not in VIDEO_EXTS:
        return result

    ffprobe = resolve_ffmpeg_binary("ffprobe")
    if not ffprobe:
        result["timecode_source"] = "ffprobe 없음"
        if fallback_mode in {"DF", "NDF"}:
            result["timecode_mode"] = fallback_mode
            result["timecode_source"] = "사용자 선택"
        return result

    command = [
        ffprobe, "-v", "error", "-export_all", "1",
        "-show_streams", "-show_format", "-of", "json", str(path),
    ]
    try:
        completed = subprocess.run(
            command, capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=30, check=True,
            **no_console_kwargs(),
        )
        metadata = json.loads(completed.stdout)
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError):
        result["timecode_source"] = "메타데이터 판독 실패"
        if fallback_mode in {"DF", "NDF"}:
            result["timecode_mode"] = fallback_mode
            result["timecode_source"] = "사용자 선택"
        return result

    streams = metadata.get("streams", [])
    video_streams = [stream for stream in streams if stream.get("codec_type") == "video"]
    if video_streams:
        video = video_streams[0]
        result["fps"] = (
            _parse_rate(video.get("avg_frame_rate"))
            or _parse_rate(video.get("r_frame_rate"))
        )

    # Prefer standard stream/container timecode fields. Some MP4 files
    # (including Adobe-exported files) store their source TC in QuickTime
    # user-data atoms ©TIM/©TSC/©TSZ, exposed by ffprobe only with -export_all.
    timecode_values = []
    for stream in video_streams:
        direct_timecode = stream.get("timecode")
        if direct_timecode:
            timecode_values.append(str(direct_timecode))
        tags = stream.get("tags", {}) or {}
        for key, value in tags.items():
            if key.lower() == "timecode" and value:
                timecode_values.append(str(value))
    format_tags = (metadata.get("format", {}) or {}).get("tags", {}) or {}
    if not timecode_values:
        for key, value in format_tags.items():
            if key.lower() == "timecode" and value:
                timecode_values.append(str(value))

    for value in timecode_values:
        candidate = value.strip()
        parsed = parse_timecode_seconds(
            candidate, result["fps"], fallback_mode=fallback_mode
        )
        if parsed is None:
            continue
        result["source_start_timecode"] = candidate
        result["source_start_seconds"] = parsed
        result["timecode_mode"] = "DF" if ";" in candidate else "NDF"
        result["timecode_source"] = f"임베디드 타임코드: {candidate}"
        break

    # QuickTime user-data tags are not exposed by ffprobe unless export_all
    # is enabled. TIM uses four semicolon-separated fields regardless of
    # whether the underlying timecode is DF or NDF, so never infer the mode
    # from those separators. TSC/TSZ provide a rational rate to cross-check.
    if result["source_start_seconds"] is None:
        quicktime_values = {}
        for key, value in format_tags.items():
            normalized_key = re.sub(r"-[A-Za-z]{3}$", "", str(key)).upper()
            for suffix in ("TIM", "TSC", "TSZ"):
                if normalized_key.endswith(suffix) and value not in (None, ""):
                    quicktime_values.setdefault(suffix, str(value).strip())
        raw_tim = quicktime_values.get("TIM")
        raw_tsc = quicktime_values.get("TSC")
        raw_tsz = quicktime_values.get("TSZ")
        if raw_tim and raw_tsc and raw_tsz:
            try:
                start_scale = int(raw_tsc)
                sample_size = int(raw_tsz)
                tag_rate = start_scale / sample_size
            except (TypeError, ValueError, ZeroDivisionError):
                tag_rate = None
            if (
                tag_rate is not None
                and result["fps"] is not None
                and abs(tag_rate - result["fps"]) <= 0.01
            ):
                fields = re.split(r"[;:]", raw_tim)
                if len(fields) == 4 and all(field.isdigit() for field in fields):
                    result["source_start_timecode"] = raw_tim
                    if fallback_mode in {"DF", "NDF"}:
                        hours, minutes, seconds, frames = fields
                        frame_separator = ";" if fallback_mode == "DF" else ":"
                        normalized_tc = (
                            f"{hours}:{minutes}:{seconds}"
                            f"{frame_separator}{frames}"
                        )
                        parsed = parse_timecode_seconds(
                            normalized_tc, result["fps"],
                            fallback_mode=fallback_mode,
                        )
                        if parsed is not None:
                            result["source_start_seconds"] = parsed
                            result["timecode_mode"] = fallback_mode
                            result["timecode_source"] = (
                                f"QuickTime TIM: {raw_tim} "
                                f"(TSC/TSZ {raw_tsc}/{raw_tsz}, 사용자 {fallback_mode})"
                            )
                        else:
                            result["timecode_source"] = (
                                f"QuickTime TIM 판독, {fallback_mode} 변환 실패: {raw_tim}"
                            )
                    else:
                        result["timecode_source"] = (
                            f"QuickTime TIM 확인: {raw_tim} "
                            f"(TSC/TSZ {raw_tsc}/{raw_tsz}); DF/NDF 선택 필요"
                        )
            else:
                result["timecode_source"] = (
                    "QuickTime TIM 시간축과 영상 FPS 불일치 또는 판독 불가"
                )

    if result["timecode_mode"] == "unknown" and fallback_mode in {"DF", "NDF"}:
        result["timecode_mode"] = fallback_mode
        if result["source_start_timecode"] is None:
            result["timecode_source"] = "메타데이터 판별 불가, 사용자 선택"
    elif result["timecode_mode"] == "unknown" and result["source_start_timecode"] is None:
        result["timecode_source"] = (
            "타임코드 메타데이터 없음 또는 DF/NDF 표기 불명확"
        )
    return result

def parse_timecode_seconds(
    value: str, fps: float | None, fallback_mode: str = "unknown"
) -> float | None:
    """Convert HH:MM:SS:FF or HH:MM:SS;FF source TC to elapsed seconds."""
    if fps is None or fps <= 0:
        return None
    match = re.fullmatch(r"(\d{2,}):(\d{2}):(\d{2})([:;])(\d{2})", value.strip())
    if not match:
        return None
    hours, minutes, seconds, separator, frames = match.groups()
    hours, minutes, seconds, frames = map(int, (hours, minutes, seconds, frames))
    if minutes >= 60 or seconds >= 60:
        return None
    mode = "DF" if separator == ";" else "NDF"
    nominal_fps = round(fps)
    if frames >= nominal_fps:
        return None
    total_minutes = hours * 60 + minutes
    frame_number = (
        ((hours * 3600 + minutes * 60 + seconds) * nominal_fps) + frames
    )
    if mode == "DF":
        if nominal_fps not in {30, 60}:
            return None
        expected = 30000 / 1001 if nominal_fps == 30 else 60000 / 1001
        if abs(fps - expected) > 0.01:
            return None
        drop_count = 2 if nominal_fps == 30 else 4
        frame_number -= drop_count * (total_minutes - total_minutes // 10)
        if seconds == 0 and minutes % 10 != 0 and frames < drop_count:
            return None
    return frame_number / fps


def align_to_video_frame(seconds: float, fps: float | None) -> float:
    """Snap elapsed seconds to the nearest video-frame boundary when known."""
    if fps is None or fps <= 0:
        return seconds
    return round(seconds * fps) / fps


def smooth_flags(flags: list[bool], min_run: int) -> list[bool]:
    """Merge short classification runs into their neighboring state."""
    result = list(flags)
    if min_run <= 1:
        return result

    while True:
        runs = []
        start = 0
        for index in range(1, len(result) + 1):
            if index == len(result) or result[index] != result[start]:
                runs.append((start, index))
                start = index

        short_runs = [run for run in runs if run[1] - run[0] < min_run]
        if not short_runs:
            return result

        start, end = min(short_runs, key=lambda run: run[1] - run[0])
        left = result[start - 1] if start > 0 else None
        right = result[end] if end < len(result) else None
        replacement = left if left is not None else right
        if replacement is None:
            return result
        result[start:end] = [replacement] * (end - start)


def detect_music_start(
    y: np.ndarray, sr: int
) -> tuple[float | None, float | None]:
    """Estimate music onset from sustained energy and periodic onset strength.

    This is deliberately conservative: if a stable beat pattern is not found,
    return no candidate and let the existing whole-range beat tracker run.
    """
    if len(y) < sr * 6:
        return None, None

    # Half-rate analysis with a smaller FFT limits extra memory on long
    # concert recordings while retaining enough resolution for beat timing.
    onset_y = y[::2]
    onset_sr = sr / 2.0
    rms = librosa.feature.rms(
        y=onset_y, frame_length=1024, hop_length=HOP
    )[0]
    onset = librosa.onset.onset_strength(
        y=onset_y, sr=onset_sr, hop_length=HOP, n_fft=1024
    )
    frame_count = min(len(rms), len(onset))
    if frame_count < int(5 * onset_sr / HOP):
        return None, None
    rms = rms[:frame_count]
    onset = onset[:frame_count]

    frames_per_second = onset_sr / HOP
    window = int(round(8.0 * frames_per_second))
    step = max(1, int(round(0.5 * frames_per_second)))
    min_lag = max(2, int(round(60.0 / 180.0 * frames_per_second)))
    max_lag = min(
        window // 2,
        int(round(60.0 / 65.0 * frames_per_second)),
    )
    if frame_count < window or max_lag <= min_lag:
        return None, None

    # A low absolute floor handles digital silence; the local comparison
    # detects a rise from room tone without assuming the file starts silent.
    absolute_floor = max(float(np.percentile(rms, 99)) * 0.015, 1e-6)
    best_candidate = None

    for window_start in range(0, frame_count - window + 1, step):
        window_end = window_start + window
        onset_segment = onset[window_start:window_end].astype(float)
        onset_segment -= float(np.median(onset_segment))
        energy = float(np.dot(onset_segment, onset_segment))
        if energy <= 1e-10:
            continue

        fft_size = 1 << (2 * window - 1).bit_length()
        spectrum = np.fft.rfft(onset_segment, n=fft_size)
        autocorrelation = np.fft.irfft(
            spectrum * np.conjugate(spectrum), n=fft_size
        )[:window]
        periodicity = float(
            np.max(autocorrelation[min_lag:max_lag + 1])
            / max(float(autocorrelation[0]), 1e-12)
        )
        if periodicity < 0.12:
            continue

        rms_segment = rms[window_start:window_end]
        prior_start = max(0, window_start - int(2 * frames_per_second))
        prior = rms[prior_start:window_start]
        prior_level = (
            float(np.median(prior)) if len(prior)
            else float(np.percentile(rms, 10))
        )
        threshold = max(absolute_floor, prior_level * 1.35)
        active = np.flatnonzero(rms_segment > threshold)

        sustain = max(1, int(round(1.5 * frames_per_second)))
        if len(active):
            # Music may be made of short drum transients rather than a
            # continuously loud signal. Require repeated activity across a
            # wider window so one isolated clap does not qualify as music.
            active_start = None
            for frame in active:
                if frame + sustain <= len(rms_segment):
                    active_ratio = float(np.mean(
                        rms_segment[frame:frame + sustain] > threshold
                    ))
                    if active_ratio >= 0.10:
                        active_start = int(frame)
                        break
            if active_start is None:
                continue
            candidate_frame = window_start + active_start
        else:
            # Only accept a zero start when the opening itself contains
            # sustained activity; later music must not make a silent opening
            # look like an onset at time zero.
            if window_start != 0:
                continue
            opening = rms_segment[:sustain]
            if len(opening) == 0 or float(np.mean(opening > threshold)) < 0.10:
                continue
            candidate_frame = 0

        periodicity_score = min(1.0, max(0.0, (periodicity - 0.08) / 0.42))
        best_candidate = (
            candidate_frame / frames_per_second,
            periodicity_score,
        )
        # Windows are scanned from the beginning, so the first qualifying
        # onset is preferred over a later, stronger chorus or drum entrance.
        break

    return best_candidate if best_candidate is not None else (None, None)



def _autocorrelation_periodicity(envelope: np.ndarray, lag: int) -> float:
    """Return normalized onset-envelope autocorrelation at one lag."""
    if lag < 1 or len(envelope) <= lag + 2:
        return 0.0
    segment = np.asarray(envelope, dtype=np.float64)
    segment = segment - float(np.mean(segment))
    energy = float(np.dot(segment, segment))
    if energy <= 1e-12:
        return 0.0
    return float(np.dot(segment[:-lag], segment[lag:]) / energy)


def shadow_validate_bpm(
    y: np.ndarray,
    sr: int,
    raw_bpm: float,
    final_bpm: float,
    cancel_check=None,
    onset_envelope: np.ndarray | None = None,
) -> dict:
    """Collect onset-periodicity evidence without changing BPM or beat times."""
    _check_cancel(cancel_check)
    if sr <= 0 or len(y) < sr * 4:
        return {"status": "insufficient_audio", "candidates": []}

    onset_sr = sr / 2.0
    if onset_envelope is None:
        # Half-rate onset analysis limits memory for long concert recordings.
        onset_y = np.asarray(y[::2], dtype=np.float32)
        envelope = librosa.onset.onset_strength(
            y=onset_y, sr=onset_sr, hop_length=HOP
        ).astype(np.float64)
    else:
        envelope = np.asarray(onset_envelope, dtype=np.float64).copy()
    _check_cancel(cancel_check)
    if len(envelope) < 32 or not np.all(np.isfinite(envelope)):
        return {"status": "invalid_onset_envelope", "candidates": []}

    envelope -= float(np.mean(envelope))
    if float(np.dot(envelope, envelope)) <= 1e-10:
        return {"status": "no_onset_periodicity", "candidates": []}

    frame_rate = onset_sr / HOP
    fft_size = 1 << (2 * len(envelope) - 1).bit_length()
    spectrum = np.fft.rfft(envelope, n=fft_size)
    autocorrelation = np.fft.irfft(
        spectrum * np.conjugate(spectrum), n=fft_size
    )[:len(envelope)]
    if autocorrelation[0] <= 1e-12:
        return {"status": "no_onset_periodicity", "candidates": []}
    autocorrelation /= autocorrelation[0]

    min_lag = max(2, int(math.floor(frame_rate * 60.0 / 300.0)))
    max_lag = min(
        len(envelope) // 4,
        int(math.ceil(frame_rate * 60.0 / 30.0)),
    )
    if max_lag <= min_lag + 2:
        return {"status": "insufficient_duration", "candidates": []}

    peaks = []
    for lag in range(min_lag + 1, max_lag):
        if (
            autocorrelation[lag] > 0.05
            and autocorrelation[lag] >= autocorrelation[lag - 1]
            and autocorrelation[lag] > autocorrelation[lag + 1]
        ):
            peaks.append((float(autocorrelation[lag]), lag))
    peaks.sort(reverse=True)

    candidate_sources = {}
    for _strength, lag in peaks[:12]:
        bpm_value = 60.0 * frame_rate / lag
        candidate_sources.setdefault(round(bpm_value, 2), set()).add("onset_acf")
    related = (
        (raw_bpm, "librosa_raw"),
        (final_bpm, "existing_final"),
        (raw_bpm / 2.0, "raw_half"),
        (raw_bpm * 2.0, "raw_double"),
        (final_bpm / 2.0, "final_half"),
        (final_bpm * 2.0, "final_double"),
    )
    for value, source in related:
        if math.isfinite(value) and 30.0 <= value <= 300.0:
            candidate_sources.setdefault(round(float(value), 2), set()).add(source)

    positive_scale = max(
        float(np.percentile(np.maximum(envelope, 0.0), 95)), 1e-9
    )
    candidates = []
    segment_count = 4
    segment_size = len(envelope) // segment_count

    # Compute section-local dominant periodicities once, not once per candidate.
    segment_peak_bpms = []
    segment_peak_strengths = []
    for segment_index in range(segment_count):
        start = segment_index * segment_size
        end = (
            (segment_index + 1) * segment_size
            if segment_index < segment_count - 1 else len(envelope)
        )
        segment = envelope[start:end]
        if len(segment) > max_lag + 3:
            local_peaks = []
            for local_lag in range(min_lag + 1, min(max_lag, len(segment) - 1)):
                local_strength = _autocorrelation_periodicity(segment, local_lag)
                if (
                    local_strength > 0.05
                    and local_strength >= _autocorrelation_periodicity(segment, local_lag - 1)
                    and local_strength > _autocorrelation_periodicity(segment, local_lag + 1)
                ):
                    local_peaks.append((local_strength, local_lag))
            local_peaks.sort(reverse=True)
            top_peaks = local_peaks[:3]
            segment_peak_bpms.append([
                float(60.0 * frame_rate / local_lag)
                for _strength, local_lag in top_peaks
            ])
            segment_peak_strengths.append([
                float(strength) for strength, _local_lag in top_peaks
            ])
        else:
            segment_peak_bpms.append([])
            segment_peak_strengths.append([])
    for bpm_value, sources in candidate_sources.items():
        _check_cancel(cancel_check)
        lag_float = frame_rate * 60.0 / bpm_value
        lag = int(round(lag_float))
        if lag < min_lag or lag > max_lag:
            continue
        periodicity = float(autocorrelation[lag])

        # Search phase separately: this is not used to select a BPM winner.
        phase_values = []
        phase_steps = 24
        sample_count = max(1, int((len(envelope) - lag_float) / lag_float))
        beat_numbers = np.arange(sample_count, dtype=np.float64)
        for phase_index in range(phase_steps):
            phase = phase_index * lag_float / phase_steps
            positions = np.rint(phase + beat_numbers * lag_float).astype(int)
            positions = positions[positions < len(envelope)]
            if len(positions):
                phase_values.append(
                    float(np.mean(np.maximum(envelope[positions], 0.0)))
                )
        onset_alignment = (
            max(phase_values) / positive_scale if phase_values else 0.0
        )

        segment_values = []
        segment_alignment_values = []
        segment_phase_values = []
        for segment_index in range(segment_count):
            start = segment_index * segment_size
            end = (
                (segment_index + 1) * segment_size
                if segment_index < segment_count - 1 else len(envelope)
            )
            segment = envelope[start:end]
            segment_values.append(
                _autocorrelation_periodicity(
                    segment, int(round(lag_float))
                )
            )

            # Independently optimize phase inside each segment. The phase is
            # expressed on the same global time origin so agreement across
            # sections can be measured without shifting each section to zero.
            local_phase_scores = []
            for phase_index in range(phase_steps):
                phase = phase_index * lag_float / phase_steps
                first_n = int(math.ceil((start - phase) / lag_float))
                last_n = int(math.floor((end - 1 - phase) / lag_float))
                if last_n < first_n:
                    continue
                positions = np.rint(
                    phase + np.arange(first_n, last_n + 1) * lag_float
                ).astype(int)
                positions = positions[(positions >= start) & (positions < end)]
                if len(positions):
                    local_phase_scores.append((
                        float(np.mean(np.maximum(envelope[positions], 0.0))),
                        float(phase),
                    ))
            if local_phase_scores:
                best_score, best_phase = max(local_phase_scores, key=lambda item: item[0])
                segment_alignment_values.append(best_score / positive_scale)
                segment_phase_values.append(best_phase)

        if len(segment_phase_values) >= 2:
            phase_angles = (
                2.0 * np.pi * np.asarray(segment_phase_values, dtype=np.float64)
                / lag_float
            )
            phase_stability = float(abs(np.mean(np.exp(1j * phase_angles))))
        else:
            phase_stability = None

        candidates.append({
            "bpm": float(bpm_value),
            "sources": sorted(sources),
            "acf_periodicity": periodicity,
            "onset_alignment": onset_alignment,
            "segment_periodicity": segment_values,
            "segment_median": float(np.median(segment_values)),
            "segment_spread": float(np.std(segment_values)),
            "segment_onset_alignment": segment_alignment_values,
            "segment_alignment_spread": (
                float(np.std(segment_alignment_values))
                if segment_alignment_values else None
            ),
            "phase_stability": phase_stability,
            "segment_peak_bpm": segment_peak_bpms,
            "segment_peak_acf": segment_peak_strengths,
        })

    candidates.sort(
        key=lambda item: (
            item["acf_periodicity"],
            item["segment_median"],
            item["onset_alignment"],
        ),
        reverse=True,
    )
    return {
        "status": "ok" if candidates else "no_candidates",
        "method": "onset_strength_acf",
        "frame_rate": float(frame_rate),
        "duration_seconds": float(len(y) / sr),
        "reference_bpm": float(final_bpm),
        "candidate_count": len(candidates),
        "candidates": candidates[:18],
        "interpretation": (
            "관측 지표이며 BPM 정답 확률이 아닙니다. "
            "박/반박 및 마디 수준은 음악적 해석이 필요합니다."
        ),
    }


def validate_first_beat_phase(
    y: np.ndarray,
    sr: int,
    detected_first_beat: float | None,
    bpm: float,
    cancel_check=None,
    onset_envelope: np.ndarray | None = None,
) -> dict:
    """Measure onset support around the detected anchor, apart from BPM ranking."""
    if detected_first_beat is None or not math.isfinite(detected_first_beat):
        return {"status": "no_anchor"}
    if not 30.0 <= bpm <= 300.0 or len(y) < sr * 2:
        return {"status": "insufficient_audio"}
    _check_cancel(cancel_check)
    onset_sr = sr / 2.0
    if onset_envelope is None:
        onset_y = np.asarray(y[::2], dtype=np.float32)
        envelope = librosa.onset.onset_strength(
            y=onset_y, sr=onset_sr, hop_length=HOP
        ).astype(np.float64)
    else:
        envelope = np.asarray(onset_envelope, dtype=np.float64)
    _check_cancel(cancel_check)
    if len(envelope) == 0 or float(np.max(envelope)) <= 1e-10:
        return {"status": "no_onset_activity"}

    period = 60.0 / bpm
    frame_rate = onset_sr / HOP
    anchor_frame = int(round(detected_first_beat * frame_rate))
    tolerance = max(1, int(round(0.10 * frame_rate)))
    support = []
    distances = []
    beat_count = int(max(
        0.0, (len(y) / sr - detected_first_beat) / period
    ))
    for beat_number in range(beat_count):
        if beat_number % 128 == 0:
            _check_cancel(cancel_check)
        expected = anchor_frame + int(round(beat_number * period * frame_rate))
        if expected >= len(envelope):
            break
        left = max(0, expected - tolerance)
        right = min(len(envelope), expected + tolerance + 1)
        local = envelope[left:right]
        peak_index = int(np.argmax(local)) + left
        support.append(float(max(0.0, envelope[peak_index])))
        distances.append(abs(peak_index - expected) / frame_rate)

    if not support:
        return {"status": "no_beat_samples"}
    scale = max(
        float(np.percentile(np.maximum(envelope, 0.0), 95)), 1e-9
    )
    return {
        "status": "ok",
        "anchor_seconds": float(detected_first_beat),
        "bpm_reference": float(bpm),
        "sample_count": len(support),
        "mean_onset_support": float(np.mean(support) / scale),
        "median_nearest_onset_distance_seconds": float(np.median(distances)),
        "tolerance_seconds": float(tolerance / frame_rate),
        "interpretation": "첫 박 위상 참고 지표이며 첫 박 정답 확률이 아닙니다.",
    }


def _compute_beat_energies(
    frame_energy: np.ndarray,
    beat_times: list[float],
    beat_length: float,
    sr: int,
) -> list[float]:
    energies = []
    for beat_time in beat_times:
        frame_start = int(librosa.time_to_frames(beat_time, sr=sr, hop_length=HOP))
        frame_end = int(librosa.time_to_frames(beat_time + beat_length, sr=sr, hop_length=HOP))
        frame_start = min(max(frame_start, 0), len(frame_energy))
        frame_end = min(max(frame_end, frame_start + 1), len(frame_energy))
        value = (
            float(frame_energy[frame_start:frame_end].mean())
            if frame_end > frame_start else 0.0
        )
        energies.append(value)
    return energies


def _analyze_segments_internal(
    path: Path,
    y: np.ndarray,
    sr: int,
    duration: float,
    video_timing: dict,
    segments: list[dict],
    default_bpm: float | None,
    sensitivity: float,
    min_run: int,
    cancel_check=None,
) -> Analysis:
    normalized = normalize_segments(segments, duration)
    if not normalized:
        raise ValueError("유효한 분석 구간이 없습니다. 각 구간은 최소 2초 이상이어야 합니다.")

    _check_cancel(cancel_check)
    harmonic, percussive = librosa.effects.hpss(y)
    _check_cancel(cancel_check)
    frame_energy = _vocal_frame_energy(harmonic, sr)
    del harmonic
    _check_cancel(cancel_check)

    all_beat_times: list[float] = []
    all_energies: list[float] = []
    all_vocal_flags: list[bool] = []
    all_auto_flags: list[bool] = []
    segment_results: list[dict] = []

    for seg in normalized:
        _check_cancel(cancel_check)
        seg_start = float(seg["start"])
        seg_end = float(seg["end"])
        start_sample = max(0, int(round(seg_start * sr)))
        end_sample = min(len(y), int(round(seg_end * sr)))
        if end_sample - start_sample < sr * 2:
            continue

        seg_y = y[start_sample:end_sample]
        seg_perc = percussive[start_sample:end_sample]
        tempo, beat_frames = librosa.beat.beat_track(
            y=seg_perc, sr=sr, hop_length=HOP, start_bpm=120
        )
        _check_cancel(cancel_check)
        raw_bpm = float(np.atleast_1d(tempo)[0])
        detected_bpm = fold_bpm(raw_bpm)
        if seg.get("bpm") is None and default_bpm is None:
            detected_bpm = refine_bpm(seg_perc, sr, detected_bpm, cancel_check)
        seg_bpm = (
            float(seg["bpm"]) if seg.get("bpm") is not None
            else (float(default_bpm) if default_bpm is not None else detected_bpm)
        )
        if not 30 <= seg_bpm <= 300:
            raise ValueError(f"{seg['label']} BPM은 30~300 사이여야 합니다.")

        seg_music_start, _ = detect_music_start(seg_y, sr)
        detected_offset: float | None = None
        if seg_music_start is not None:
            ms_sample = min(max(int(round(seg_music_start * sr)), 0), len(seg_perc) - 1)
            ms_seg = seg_perc[ms_sample:]
            if len(ms_seg) >= sr * 2:
                local_fb = _detect_first_beat_at_bpm(ms_seg, sr, seg_bpm, cancel_check)
                if local_fb is not None:
                    detected_offset = seg_start + seg_music_start + local_fb
        if detected_offset is None:
            fallback_fb = _detect_first_beat_at_bpm(seg_perc, sr, seg_bpm, cancel_check)
            if fallback_fb is not None:
                detected_offset = seg_start + fallback_fb
            else:
                detected_times = librosa.frames_to_time(beat_frames, sr=sr, hop_length=HOP)
                detected_offset = seg_start + (float(detected_times[0]) if len(detected_times) else 0.0)

        manual_offset = seg.get("offset")
        first_beat = (
            float(manual_offset)
            if manual_offset is not None and seg_start <= float(manual_offset) < seg_end
            else min(max(detected_offset, seg_start), seg_end - 0.05)
        )

        beat_length = 60.0 / seg_bpm
        beat_count = max(1, int(math.floor((seg_end - first_beat) / beat_length)))
        forward_times = (first_beat + beat_length * np.arange(beat_count)).tolist()
        # Prebeats strictly within [seg_start, first_beat)
        pre_count = int(math.floor((first_beat - seg_start + 1e-9) / beat_length))
        pre_times = [
            first_beat - beat_length * idx
            for idx in range(pre_count, 0, -1)
            if first_beat - beat_length * idx >= seg_start - 1e-9
        ]
        seg_beat_times = pre_times + forward_times
        local_first_idx = len(pre_times)

        seg_energies = _compute_beat_energies(frame_energy, seg_beat_times, beat_length, sr)
        positive = [v for v in seg_energies if v > 0]
        threshold = float(np.median(positive) * sensitivity) if positive else 0.0
        seg_flags = smooth_flags([v >= threshold for v in seg_energies], min_run)

        beat_start_idx = len(all_beat_times)
        global_first_idx = beat_start_idx + local_first_idx

        local_rel_times = [t - seg_start for t in seg_beat_times]
        verif = verify_first_beat_candidates(
            seg_y, sr, local_rel_times, local_first_idx, seg_bpm
        )
        if verif.get("status") == "ok":
            verif["current_beat_index"] = global_first_idx
            verif["current_time_seconds"] = float(seg_beat_times[local_first_idx])
            verif["recommended_beat_index"] = beat_start_idx + int(verif["recommended_beat_index"])
            verif["recommended_time_seconds"] = float(seg_start + verif["recommended_time_seconds"])
            for cand in verif.get("candidates", []):
                cand["beat_index"] = beat_start_idx + int(cand["beat_index"])
                cand["time_seconds"] = float(seg_start + cand["time_seconds"])

        all_beat_times.extend(seg_beat_times)
        all_energies.extend(seg_energies)
        all_vocal_flags.extend(seg_flags)
        all_auto_flags.extend(seg_flags)
        beat_end_idx = len(all_beat_times)

        segment_results.append({
            "label": seg["label"],
            "start": seg_start,
            "end": seg_end,
            "bpm": seg_bpm,
            "raw_bpm": raw_bpm,
            "offset": first_beat,
            "first_beat_index": global_first_idx,
            "beat_start_index": beat_start_idx,
            "beat_end_index": beat_end_idx,
            "first_beat_verification": verif,
        })

    if not segment_results or not all_beat_times:
        raise ValueError("분석 가능한 구간에서 박자를 추출하지 못했습니다.")

    first_seg = segment_results[0]
    return Analysis(
        path=path,
        bpm=first_seg["bpm"],
        raw_bpm=first_seg["raw_bpm"],
        offset=first_seg["offset"],
        duration=duration,
        beat_times=all_beat_times,
        vocal_flags=list(all_vocal_flags),
        energies=all_energies,
        auto_vocal_flags=list(all_auto_flags),
        first_beat_index=first_seg["first_beat_index"],
        video_fps=video_timing["fps"],
        timecode_mode=video_timing["timecode_mode"],
        timecode_source=video_timing["timecode_source"],
        source_start_timecode=video_timing["source_start_timecode"],
        source_start_seconds=video_timing["source_start_seconds"],
        music_start=first_seg["offset"],
        detected_first_beat=first_seg["offset"],
        sensitivity=float(sensitivity),
        min_run=int(min_run),
        segments=segment_results,
        first_beat_verification=first_seg["first_beat_verification"],
    )


def analyze(
    path: str | Path,
    bpm: float | None = None,
    offset: float | None = None,
    sensitivity: float = 0.85,
    min_run: int = 2,
    bpm_range_start: float = 0.0,
    bpm_range_duration: float = 0.0,
    cancel_check=None,
    tc_fallback_mode: str = "DF",
    segments: list[dict] | None = None,
) -> Analysis:
    path = Path(path)
    video_timing = probe_video_timing(path, tc_fallback_mode)
    y, sr, temporary_path = _load_audio(path, cancel_check)

    try:
        _check_cancel(cancel_check)
        if len(y) < sr * 2:
            raise ValueError("파일이 너무 짧습니다. 2초 이상의 음원을 사용하세요.")

        duration = len(y) / sr
        if segments:
            analysis = _analyze_segments_internal(
                path=path,
                y=y,
                sr=sr,
                duration=duration,
                video_timing=video_timing,
                segments=segments,
                default_bpm=bpm,
                sensitivity=sensitivity,
                min_run=min_run,
                cancel_check=cancel_check,
            )
            try:
                save_waveform_cache(path, y, sr, cancel_check)
            except RuntimeError:
                if cancel_check is not None and cancel_check():
                    raise AnalysisCancelled("파형 캐시 생성 중 분석이 취소되었습니다.")
            except Exception:
                pass
            return analysis
        range_start = float(bpm_range_start)
        range_duration = float(bpm_range_duration)
        if not math.isfinite(range_start) or range_start < 0 or range_start >= duration:
            raise ValueError("BPM 분석 시작 위치는 파일 길이 안의 0초 이상 값이어야 합니다.")
        if not math.isfinite(range_duration) or range_duration < 0:
            raise ValueError("BPM 분석 길이는 0초 이상이어야 합니다.")

        range_end = duration if range_duration == 0 else range_start + range_duration
        if range_end > duration:
            raise ValueError("BPM 분석 시작 위치와 길이가 파일 전체 길이를 초과합니다.")
        if range_end - range_start < 2.0:
            raise ValueError("BPM 분석 구간은 최소 2초 이상이어야 합니다.")

        range_start_sample = int(round(range_start * sr))
        range_end_sample = int(round(range_end * sr))
        harmonic, percussive = librosa.effects.hpss(y)
        _check_cancel(cancel_check)
        bpm_segment = percussive[range_start_sample:range_end_sample]
        tempo, beat_frames = librosa.beat.beat_track(
            y=bpm_segment, sr=sr, hop_length=HOP, start_bpm=120
        )
        _check_cancel(cancel_check)
        raw_bpm = float(np.atleast_1d(tempo)[0])
        detected_bpm = fold_bpm(raw_bpm)
        if bpm is None:
            # raw_bpm keeps the original librosa value; only the automatic
            # final BPM is refined. A manual BPM is never overridden.
            detected_bpm = refine_bpm(bpm_segment, sr, detected_bpm, cancel_check)
        final_bpm = float(bpm) if bpm is not None else detected_bpm

        if not 30 <= final_bpm <= 300:
            raise ValueError("BPM은 30~300 사이여야 합니다.")

        # Detect the musical entrance independently from the beat anchor.
        # The onset detector is conservative; if it cannot find a stable
        # periodic region, retain the previous BPM-range-based fallback.
        _check_cancel(cancel_check)
        music_start, music_start_score = detect_music_start(y, sr)
        _check_cancel(cancel_check)
        music_segment_is_usable = False
        music_segment = None
        if music_start is not None:
            music_start_sample = min(
                max(int(round(music_start * sr)), 0), len(percussive) - 1
            )
            music_segment = percussive[music_start_sample:]
            music_segment_is_usable = len(music_segment) >= sr * 2
        if music_segment_is_usable:
            _check_cancel(cancel_check)
            music_first_beat = _detect_first_beat_at_bpm(
                music_segment, sr, final_bpm, cancel_check
            )
            if music_first_beat is not None:
                detected_offset = music_start + music_first_beat
            else:
                music_start = None
                music_start_score = None
        elif music_start is not None:
            # Too little audio remains after the candidate to estimate a beat.
            music_start = None
            music_start_score = None

        if music_start is None:
            # The fallback range can also begin between beats. Use the same
            # fixed-BPM, padded phase tracker before falling back to the
            # original range-relative tracker output.
            fallback_first_beat = _detect_first_beat_at_bpm(
                bpm_segment, sr, final_bpm, cancel_check
            )
            if fallback_first_beat is not None:
                detected_offset = range_start + fallback_first_beat
            else:
                detected_beat_times = librosa.frames_to_time(
                    beat_frames, sr=sr, hop_length=HOP
                )
                detected_offset = (
                    range_start + float(detected_beat_times[0])
                    if len(detected_beat_times) else range_start
                )

        first_beat = float(offset) if offset is not None else detected_offset

        # Shadow diagnostics never feed back into the established BPM,
        # first-beat anchor, or generated beat grid.
        bpm_diagnostics = None
        first_beat_diagnostics = None
        try:
            # Reuse one half-rate onset envelope for BPM and phase diagnostics.
            shared_onset = librosa.onset.onset_strength(
                y=np.asarray(y[::2], dtype=np.float32),
                sr=sr / 2.0,
                hop_length=HOP,
            ).astype(np.float64)
            _check_cancel(cancel_check)
            onset_frame_rate = (sr / 2.0) / HOP
            onset_start = int(round(range_start * onset_frame_rate))
            onset_end = int(round(range_end * onset_frame_rate))
            bpm_onset_segment = shared_onset[onset_start:onset_end]
            bpm_diagnostics = shadow_validate_bpm(
                bpm_segment, sr, raw_bpm, final_bpm, cancel_check,
                onset_envelope=bpm_onset_segment,
            )
            first_beat_diagnostics = validate_first_beat_phase(
                y, sr, detected_offset, final_bpm, cancel_check,
                onset_envelope=shared_onset,
            )
        except AnalysisCancelled:
            raise
        except Exception as diagnostic_error:
            bpm_diagnostics = {
                "status": "diagnostic_failed",
                "error": str(diagnostic_error)[:500],
                "candidates": [],
            }
            first_beat_diagnostics = {"status": "diagnostic_failed"}

        # Supplement the existing single-envelope ACF diagnostics with
        # independent frequency-band evidence. This must never affect BPM/grid.
        if bpm_diagnostics and bpm_diagnostics.get("status") == "ok":
            try:
                bpm_diagnostics["multi_band"] = analyze_multiband_bpm_candidates(
                    y[range_start_sample:range_end_sample],
                    sr,
                    bpm_diagnostics.get("candidates", []),
                    HOP,
                    cancel_check,
                )
            except BpmValidationCancelled as multiband_cancelled:
                raise AnalysisCancelled(str(multiband_cancelled)) from multiband_cancelled
            except AnalysisCancelled:
                raise
            except Exception as multiband_error:
                bpm_diagnostics["multi_band"] = {
                    "status": "diagnostic_failed",
                    "error": str(multiband_error)[:500],
                    "candidates": [],
                }

        if first_beat < 0 or first_beat >= duration:
            raise ValueError("첫 박 위치는 곡 길이 안의 0초 이상 값이어야 합니다.")

        beat_length = 60.0 / final_bpm
        beat_count = max(0, int(math.floor((duration - first_beat) / beat_length)))
        if beat_count < 1:
            raise ValueError("분석할 박이 없습니다. BPM 또는 첫 박 위치를 확인하세요.")

        # Keep the original detected anchor and its forward grid unchanged.
        grid = first_beat + beat_length * np.arange(beat_count + 1)
        frame_energy = _vocal_frame_energy(harmonic, sr)
        del harmonic, percussive, bpm_segment, music_segment
        _check_cancel(cancel_check)

        energies = []
        for index in range(beat_count):
            if index % 64 == 0:
                _check_cancel(cancel_check)
            frame_start = int(
                librosa.time_to_frames(grid[index], sr=sr, hop_length=HOP)
            )
            frame_end = int(
                librosa.time_to_frames(grid[index + 1], sr=sr, hop_length=HOP)
            )
            frame_start = min(max(frame_start, 0), len(frame_energy))
            frame_end = min(max(frame_end, frame_start + 1), len(frame_energy))
            value = (
                float(frame_energy[frame_start:frame_end].mean())
                if frame_end > frame_start else 0.0
            )
            energies.append(value)

        _check_cancel(cancel_check)
        positive_energies = [value for value in energies if value > 0]
        threshold = (
            float(np.median(positive_energies) * sensitivity)
            if positive_energies else 0.0
        )
        automatic_flags = smooth_flags(
            [value >= threshold for value in energies], min_run
        )

        # Add the complete phase-aligned review grid before the automatic
        # anchor, back to media time zero. These are candidates for user review,
        # not independent acoustic beat detections.
        prebeat_times = _build_prebeat_times(first_beat, final_bpm)
        prebeat_energies = []
        for index, beat_time in enumerate(prebeat_times):
            if index % 64 == 0:
                _check_cancel(cancel_check)
            next_beat_time = beat_time + beat_length
            frame_start = int(
                librosa.time_to_frames(beat_time, sr=sr, hop_length=HOP)
            )
            frame_end = int(
                librosa.time_to_frames(next_beat_time, sr=sr, hop_length=HOP)
            )
            frame_start = min(max(frame_start, 0), len(frame_energy))
            frame_end = min(max(frame_end, frame_start + 1), len(frame_energy))
            value = (
                float(frame_energy[frame_start:frame_end].mean())
                if frame_end > frame_start else 0.0
            )
            prebeat_energies.append(value)

        prebeat_flags = smooth_flags(
            [value >= threshold for value in prebeat_energies], min_run
        )
        first_beat_index = len(prebeat_times)
        all_beat_times = prebeat_times + grid[:-1].tolist()
        all_energies = prebeat_energies + energies
        all_automatic_flags = prebeat_flags + automatic_flags

        first_beat_verification = None
        try:
            first_beat_verification = verify_first_beat_candidates(
                y, sr, all_beat_times, first_beat_index, final_bpm
            )
        except Exception:
            first_beat_verification = None

        analysis = Analysis(
            path=path,
            bpm=final_bpm,
            raw_bpm=raw_bpm,
            offset=first_beat,
            duration=duration,
            beat_times=all_beat_times,
            vocal_flags=list(all_automatic_flags),
            energies=all_energies,
            auto_vocal_flags=list(all_automatic_flags),
            first_beat_index=first_beat_index,
            video_fps=video_timing["fps"],
            timecode_mode=video_timing["timecode_mode"],
            timecode_source=video_timing["timecode_source"],
            source_start_timecode=video_timing["source_start_timecode"],
            source_start_seconds=video_timing["source_start_seconds"],
            music_start=music_start,
            music_start_score=music_start_score,
            detected_first_beat=detected_offset,
            bpm_diagnostics=bpm_diagnostics,
            first_beat_diagnostics=first_beat_diagnostics,
            sensitivity=float(sensitivity),
            min_run=int(min_run),
            bpm_range_start=range_start,
            bpm_range_duration=range_duration,
            first_beat_verification=first_beat_verification,
        )
        # The compact waveform is derived from the PCM already loaded for
        # analysis. Cache failures must never invalidate the beat analysis.
        try:
            save_waveform_cache(path, y, sr, cancel_check)
        except RuntimeError:
            if cancel_check is not None and cancel_check():
                raise AnalysisCancelled("파형 캐시 생성 중 분석이 취소되었습니다.")
        except Exception:
            pass
        return analysis
    finally:
        if temporary_path:
            temporary_path.unlink(missing_ok=True)



def build_display_groups(
    beat_count: int, anchor: int, group_beats: int
) -> list[tuple[int, int]]:
    """Group original beat indices around the selected first-beat anchor."""
    if beat_count < 0 or not 0 <= anchor <= beat_count:
        raise ValueError("박 개수 또는 첫 박 기준 인덱스가 올바르지 않습니다.")
    if not 1 <= group_beats <= 16:
        raise ValueError("표시 그룹당 원본 박 수는 1~16 사이여야 합니다.")

    groups: list[tuple[int, int]] = []
    prefix_end = anchor
    while prefix_end > 0:
        prefix_start = max(0, prefix_end - group_beats)
        groups.append((prefix_start, prefix_end))
        prefix_end = prefix_start
    groups.reverse()
    for start in range(anchor, beat_count, group_beats):
        groups.append((start, min(start + group_beats, beat_count)))
    return groups


def export_analysis(
    result: Analysis,
    output_dir: str | Path,
    beats_per_line: int = 8,
    srt_time_basis: str = "media",
    group_beats: int = 4,
) -> list[Path]:
    """Export beat data and an SRT using media-relative or source-TC time."""
    result.srt_export_warning = None
    if srt_time_basis not in {"media", "source"}:
        raise ValueError("알 수 없는 SRT 시간 기준입니다.")
    source_base = 0.0
    skip_srt = False
    if srt_time_basis == "source":
        if result.path.suffix.lower() in AUDIO_EXTS:
            result.srt_export_warning = (
                "음원 파일에는 원본 영상 TC가 없어 미디어 시작 기준으로 SRT를 출력합니다."
            )
        elif result.source_start_timecode is None or result.source_start_seconds is None:
            result.srt_export_warning = (
                "원본 TC 기준 SRT 생략: 영상 시작 TC를 읽지 못했거나 "
                "FPS/DF-NDF 변환이 불가능합니다."
            )
            skip_srt = True
        else:
            source_base = result.source_start_seconds
    if beats_per_line < 1:
        raise ValueError("한 줄 표시 그룹 수는 1 이상이어야 합니다.")

    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    tag = f"{result.path.stem}_{result.path.suffix.lstrip('.').lower()}"
    text_path = output / f"{tag}_가사지용_똑딱{beats_per_line}개.txt"
    srt_path = output / f"{tag}_보컬마커.srt"
    csv_path = output / f"{tag}_박자데이터.csv"

    beat_count = len(result.vocal_flags)
    if not 1 <= group_beats <= 16:
        raise ValueError("표시 그룹당 원본 박 수는 1~16 사이여야 합니다.")
    anchor = min(max(int(result.first_beat_index), 0), beat_count)

    # Build per-segment export descriptors when multi-segment metadata is present.
    has_segments = bool(result.segments and len(result.segments) > 1)
    if has_segments:
        export_sections = []
        for seg in result.segments:
            b_start = max(0, int(seg["beat_start_index"]))
            b_end = min(beat_count, int(seg["beat_end_index"]))
            if b_end <= b_start:
                continue
            seg_len = b_end - b_start
            seg_anchor = min(max(int(seg["first_beat_index"]) - b_start, 0), seg_len)
            seg_groups = [
                (b_start + gs, b_start + ge)
                for gs, ge in build_display_groups(seg_len, seg_anchor, group_beats)
            ]
            export_sections.append({
                "label": seg.get("label", "구간"),
                "bpm": float(seg.get("bpm", result.bpm)),
                "raw_bpm": float(seg.get("raw_bpm", result.raw_bpm)),
                "anchor": b_start + seg_anchor,
                "groups": seg_groups,
                "start": float(seg.get("start", result.beat_times[b_start])),
                "end": float(seg.get("end", result.duration)),
            })
    else:
        display_groups = build_display_groups(beat_count, anchor, group_beats)
        export_sections = [{
            "label": None,
            "bpm": float(result.bpm),
            "raw_bpm": float(result.raw_bpm),
            "anchor": anchor,
            "groups": display_groups,
            "start": 0.0,
            "end": float(result.duration),
        }]

    total_groups = sum(len(sec["groups"]) for sec in export_sections)
    total_lines = sum(math.ceil(len(sec["groups"]) / beats_per_line) for sec in export_sections)

    with text_path.open("w", encoding="utf-8") as handle:
        bpm_summary = (
            f"다중 구간 {len(export_sections)}개 (대표 {result.bpm:.2f} BPM)"
            if has_segments
            else f"BPM: {result.bpm:.2f} (자동 원값 {result.raw_bpm:.2f})"
        )
        handle.write(
            f"파일명: {result.path.name}\n"
            f"{bpm_summary}"
            f" | 기준 1박: {format_tc(result.beat_times[anchor])}"
            f" | 원본 {beat_count}박 / 묶음 {total_groups}개 / {total_lines}줄\n"
        )
        handle.write(
            "● 보컬  ○ 반주  · 빈 그룹  |  묶음 1개 = 원본 "
            f"{group_beats}박 | 한 줄 {beats_per_line}개\n" + "=" * 65 + "\n"
        )
        global_line = 0
        for sec in export_sections:
            sec_groups = sec["groups"]
            sec_anchor = sec["anchor"]
            if sec["label"] is not None:
                handle.write(
                    f"\n--- [{sec['label']}] {format_tc(sec['start'])}~{format_tc(sec['end'])}"
                    f" | BPM {sec['bpm']:.2f} (원값 {sec['raw_bpm']:.2f})"
                    f" | 기준 1박: {format_tc(result.beat_times[sec_anchor])} ---\n"
                )
            sec_line_count = math.ceil(len(sec_groups) / beats_per_line)
            for line in range(sec_line_count):
                global_line += 1
                group_start = line * beats_per_line
                group_end = min(group_start + beats_per_line, len(sec_groups))
                line_groups = sec_groups[group_start:group_end]
                first_beat_index = line_groups[0][0]
                beat_end = line_groups[-1][1]
                cells = [
                    "●" if any(result.vocal_flags[start:end]) else "○"
                    for start, end in line_groups
                ]
                cells.extend(["·"] * (beats_per_line - len(cells)))
                first_beat_number = first_beat_index - sec_anchor + 1
                last_beat_number = beat_end - sec_anchor
                handle.write(
                    f"[{global_line:03d}줄 | 박 {first_beat_number}~{last_beat_number}] "
                    f"{format_tc(result.beat_times[first_beat_index])}"
                    f" | {' '.join(cells)}\n"
                )

    # SRT progress display uses the same original-beat group size as TXT.
    # Each cue follows the same anchor-aligned groups as the TXT export.
    srt_circles_per_line = 8

    if not skip_srt:
        with srt_path.open("w", encoding="utf-8") as handle:
            cue_number = 1
            global_bar_offset = 0
            for sec in export_sections:
                sec_anchor = sec["anchor"]
                sec_bpm = sec["bpm"]
                sec_beat_length = 60.0 / sec_bpm
                srt_groups = [
                    (start, end) for start, end in sec["groups"] if start >= sec_anchor
                ]
                for group_index, (first_beat_index, end_beat_index) in enumerate(
                    srt_groups
                ):
                    line_index = global_bar_offset + (group_index // srt_circles_per_line)
                    circle_index = group_index % srt_circles_per_line
                    start_elapsed = align_to_video_frame(
                        result.beat_times[first_beat_index], result.video_fps
                    )
                    end_elapsed = min(
                        align_to_video_frame(
                            result.beat_times[first_beat_index]
                            + (end_beat_index - first_beat_index) * sec_beat_length,
                            result.video_fps,
                        ),
                        result.duration,
                    )
                    start_time = source_base + start_elapsed
                    end_time = source_base + end_elapsed
                    if end_time <= start_time:
                        continue
                    slots = [
                        "▶" if index == circle_index else "○"
                        for index in range(srt_circles_per_line)
                    ]
                    handle.write(
                        f"{cue_number}\n"
                        f"{format_tc(start_time, True)} --> "
                        f"{format_tc(end_time, True)}\n"
                        f"BAR {line_index + 1:03d} / BPM {sec_bpm:.0f}\n"
                        f"{'  '.join(slots)}\n\n"
                    )
                    cue_number += 1
                if srt_groups:
                    global_bar_offset += math.ceil(len(srt_groups) / srt_circles_per_line)

    # CSV intentionally retains every original beat and its exact timecode.
    with csv_path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.writer(handle)
        writer.writerow([
            "beat", "time_seconds", "timecode",
            "vocal_auto", "vocal_final", "energy",
        ])
        for index, (time_value, auto_flag, final_flag, energy) in enumerate(
            zip(
                result.beat_times,
                result.auto_vocal_flags,
                result.vocal_flags,
                result.energies,
            ),
            start=1,
        ):
            writer.writerow([
                index - result.first_beat_index, f"{time_value:.3f}", format_tc(time_value),
                int(auto_flag), int(final_flag), f"{energy:.6f}",
            ])

    return [text_path, csv_path] if skip_srt else [text_path, srt_path, csv_path]


def read_overrides(folder: Path) -> dict:
    config_path = folder / "bpm.json"
    if not config_path.exists():
        return {}
    try:
        data = json.loads(config_path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}
