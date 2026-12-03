from __future__ import annotations

import csv
import json
import math
from fractions import Fraction
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

import librosa
import numpy as np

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


def _load_audio(path: Path, cancel_check=None) -> tuple[np.ndarray, int, Path | None]:
    _check_cancel(cancel_check)
    suffix = path.suffix.lower()

    # Raw AAC is not consistently supported by the installed soundfile/libsndfile
    # stack. Decode it through FFmpeg to a temporary PCM WAV, just like video audio.
    if suffix in AUDIO_EXTS and suffix != ".aac":
        y, sr = librosa.load(str(path), sr=SR, mono=True)
        _check_cancel(cancel_check)
        return y, sr, None

    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError(
            "AAC 및 동영상 분석에는 FFmpeg가 필요합니다. README의 설치 방법을 확인하세요."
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
                command, stdout=subprocess.DEVNULL, stderr=error_output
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


def probe_video_timing(path: Path, fallback_mode: str = "unknown") -> dict:
    """Read video frame rate and explicit embedded timecode notation via ffprobe."""
    result = {
        "fps": None,
        "timecode_mode": "unknown",
        "timecode_source": "메타데이터 없음",
    }
    if path.suffix.lower() not in VIDEO_EXTS:
        return result

    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        result["timecode_source"] = "ffprobe 없음"
        if fallback_mode in {"DF", "NDF"}:
            result["timecode_mode"] = fallback_mode
            result["timecode_source"] = "사용자 선택"
        return result

    command = [
        ffprobe, "-v", "error", "-show_streams", "-show_format",
        "-of", "json", str(path),
    ]
    try:
        completed = subprocess.run(
            command, capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=30, check=True,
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

    timecode_values = []
    for stream in streams:
        # MPEG GOP timecode may be exposed as a direct stream field;
        # MOV and other containers may expose it through stream tags.
        direct_timecode = stream.get("timecode")
        if direct_timecode:
            timecode_values.append(str(direct_timecode))
        tags = stream.get("tags", {}) or {}
        for key, value in tags.items():
            if key.lower() == "timecode" and value:
                timecode_values.append(str(value))
    format_tags = (metadata.get("format", {}) or {}).get("tags", {}) or {}
    for key, value in format_tags.items():
        if key.lower() == "timecode" and value:
            timecode_values.append(str(value))

    # A semicolon before the frame field is an explicit DF notation.
    # A colon-separated hh:mm:ss:ff value is treated as NDF notation.
    # Missing/ambiguous metadata is never guessed.
    for value in timecode_values:
        candidate = value.strip()
        if len(candidate.split(";")) == 2:
            result["timecode_mode"] = "DF"
            result["timecode_source"] = f"임베디드 타임코드: {candidate}"
            break
        parts = candidate.split(":")
        if len(parts) == 4 and all(part.isdigit() for part in parts):
            result["timecode_mode"] = "NDF"
            result["timecode_source"] = f"임베디드 타임코드: {candidate}"
            break

    if result["timecode_mode"] == "unknown" and fallback_mode in {"DF", "NDF"}:
        result["timecode_mode"] = fallback_mode
        result["timecode_source"] = "메타데이터 판별 불가, 사용자 선택"
    elif result["timecode_mode"] == "unknown":
        result["timecode_source"] = (
            "타임코드 메타데이터 없음 또는 DF/NDF 표기 불명확"
        )
    return result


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


def analyze(
    path: str | Path,
    bpm: float | None = None,
    offset: float | None = None,
    sensitivity: float = 0.85,
    min_run: int = 2,
    bpm_range_start: float = 0.0,
    bpm_range_duration: float = 0.0,
    cancel_check=None,
    tc_fallback_mode: str = "unknown",
) -> Analysis:
    path = Path(path)
    video_timing = probe_video_timing(path, tc_fallback_mode)
    y, sr, temporary_path = _load_audio(path, cancel_check)

    try:
        _check_cancel(cancel_check)
        if len(y) < sr * 2:
            raise ValueError("파일이 너무 짧습니다. 2초 이상의 음원을 사용하세요.")

        duration = len(y) / sr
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
        final_bpm = float(bpm) if bpm is not None else detected_bpm

        if not 30 <= final_bpm <= 300:
            raise ValueError("BPM은 30~300 사이여야 합니다.")

        detected_beat_times = librosa.frames_to_time(
            beat_frames, sr=sr, hop_length=HOP
        )
        detected_offset = (
            range_start + float(detected_beat_times[0])
            if len(detected_beat_times) else range_start
        )
        first_beat = float(offset) if offset is not None else detected_offset

        if first_beat < 0 or first_beat >= duration:
            raise ValueError("첫 박 위치는 곡 길이 안의 0초 이상 값이어야 합니다.")

        beat_length = 60.0 / final_bpm
        beat_count = max(0, int(math.floor((duration - first_beat) / beat_length)))
        if beat_count < 1:
            raise ValueError("분석할 박이 없습니다. BPM 또는 첫 박 위치를 확인하세요.")

        grid = first_beat + beat_length * np.arange(beat_count + 1)
        spectrum = np.abs(librosa.stft(harmonic, hop_length=HOP))
        _check_cancel(cancel_check)
        frequencies = librosa.fft_frequencies(sr=sr)
        vocal_band = (frequencies >= 300) & (frequencies <= 3400)
        frame_energy = spectrum[vocal_band].mean(axis=0)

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

        return Analysis(
            path=path,
            bpm=final_bpm,
            raw_bpm=raw_bpm,
            offset=first_beat,
            duration=duration,
            beat_times=grid[:-1].tolist(),
            vocal_flags=list(automatic_flags),
            energies=energies,
            auto_vocal_flags=list(automatic_flags),
            video_fps=video_timing["fps"],
            timecode_mode=video_timing["timecode_mode"],
            timecode_source=video_timing["timecode_source"],
        )
    finally:
        if temporary_path:
            temporary_path.unlink(missing_ok=True)


def export_analysis(
    result: Analysis,
    output_dir: str | Path,
    beats_per_line: int = 8,
) -> list[Path]:
    """Export two original beats as one display cell; BPM and CSV stay unchanged."""
    if beats_per_line < 1:
        raise ValueError("한 줄 표시 그룹 수는 1 이상이어야 합니다.")

    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    tag = f"{result.path.stem}_{result.path.suffix.lstrip('.').lower()}"
    text_path = output / f"{tag}_가사지용_똑딱{beats_per_line}개.txt"
    srt_path = output / f"{tag}_보컬마커.srt"
    csv_path = output / f"{tag}_박자데이터.csv"

    beat_count = len(result.vocal_flags)
    group_size = 2
    anchor = min(max(int(result.first_beat_index), 0), beat_count)

    # Make every two-beat display group start from the selected first beat.
    # The short remainder before the anchor is kept at the beginning.
    display_groups: list[tuple[int, int]] = []
    prefix_end = anchor
    while prefix_end > 0:
        prefix_start = max(0, prefix_end - group_size)
        display_groups.append((prefix_start, prefix_end))
        prefix_end = prefix_start
    display_groups.reverse()
    for start in range(anchor, beat_count, group_size):
        display_groups.append((start, min(start + group_size, beat_count)))

    group_count = len(display_groups)
    line_count = math.ceil(group_count / beats_per_line)
    beat_length = 60.0 / result.bpm

    with text_path.open("w", encoding="utf-8") as handle:
        handle.write(
            f"파일명: {result.path.name}\n"
            f"BPM: {result.bpm:.2f} (자동 원값 {result.raw_bpm:.2f})"
            f" | 기준 1박: {format_tc(result.beat_times[result.first_beat_index])}"
            f" | 원본 {beat_count}박 / 똑딱 {group_count}개 / {line_count}줄\n"
        )
        handle.write(
            "● 보컬  ○ 반주  · 빈 그룹  |  똑딱 1개 = 원본 2박"
            f" | 한 줄 {beats_per_line}개\n" + "=" * 65 + "\n"
        )
        for line in range(line_count):
            group_start = line * beats_per_line
            group_end = min(group_start + beats_per_line, group_count)
            line_groups = display_groups[group_start:group_end]
            first_beat_index = line_groups[0][0]
            beat_end = line_groups[-1][1]
            cells = [
                "●" if any(result.vocal_flags[start:end]) else "○"
                for start, end in line_groups
            ]
            cells.extend(["·"] * (beats_per_line - len(cells)))
            first_beat_number = first_beat_index - anchor + 1
            last_beat_number = beat_end - anchor
            handle.write(
                f"[{line + 1:03d}줄 | 박 {first_beat_number}~{last_beat_number}] "
                f"{format_tc(result.beat_times[first_beat_index])}"
                f" | {' '.join(cells)}\n"
            )

    # SRT progress display: one circle represents two original beats.
    # Each cue follows the same anchor-aligned groups as the TXT export.
    srt_circles_per_line = 8

    # SRT playback markers begin at the selected first beat. Earlier beat
    # data remains intact for TXT/CSV and analysis; only its SRT cues are hidden.
    srt_groups = [
        (start, end) for start, end in display_groups if start >= anchor
    ]

    with srt_path.open("w", encoding="utf-8") as handle:
        cue_number = 1
        for group_index, (first_beat_index, end_beat_index) in enumerate(
            srt_groups
        ):
            line_index = group_index // srt_circles_per_line
            circle_index = group_index % srt_circles_per_line
            start_time = align_to_video_frame(
                result.beat_times[first_beat_index], result.video_fps
            )
            end_time = min(
                align_to_video_frame(
                    result.beat_times[first_beat_index]
                    + (end_beat_index - first_beat_index) * beat_length,
                    result.video_fps,
                ),
                result.duration,
            )
            if end_time <= start_time:
                continue
            # Use plain text rather than font colors: subtitle players may
            # ignore or override inline SRT color tags. The arrow advances
            # once per two-beat group; circles show the eight display slots.
            slots = [
                f"▶○" if index == circle_index else "○"
                for index in range(srt_circles_per_line)
            ]

            handle.write(
                f"{cue_number}\n"
                f"{format_tc(start_time, True)} --> "
                f"{format_tc(end_time, True)}\n"
                f"BAR {line_index + 1:03d} / BPM {result.bpm:.0f}\n"
                f"{'  '.join(slots)}\n\n"
            )
            cue_number += 1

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

    return [text_path, srt_path, csv_path]


def read_overrides(folder: Path) -> dict:
    config_path = folder / "bpm.json"
    if not config_path.exists():
        return {}
    try:
        data = json.loads(config_path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}
