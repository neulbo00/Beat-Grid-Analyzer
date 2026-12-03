from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
import uuid
from pathlib import Path
from typing import Callable

VIDEO_EXTS = {
    ".mp4", ".mov", ".mkv", ".avi", ".m4v", ".mxf",
    ".mts", ".m2ts", ".ts",
}
SRT_NAME_SUFFIX = "_보컬마커.srt"
_SRT_CUE = re.compile(
    r"^\d{2}:\d{2}:\d{2},\d{3}\s+-->\s+"
    r"\d{2}:\d{2}:\d{2},\d{3}\s*$",
    re.MULTILINE,
)


def matching_srt_path(video_path: str | Path) -> Path:
    """Return the SRT exported by Beat Grid Analyzer for this source video."""
    source = Path(video_path)
    tag = f"{source.stem}_{source.suffix.lstrip('.').lower()}"
    return source.parent / "output_timecodes" / f"{tag}{SRT_NAME_SUFFIX}"


def _probe_duration(ffprobe: str, source: Path) -> float | None:
    command = [
        ffprobe, "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(source),
    ]
    try:
        completed = subprocess.run(
            command, capture_output=True, text=True, encoding="utf-8",
            errors="replace", check=False, timeout=30,
        )
        value = float(completed.stdout.strip())
        return value if completed.returncode == 0 and value > 0 else None
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def _reserve_output(folder: Path, stem: str) -> Path:
    """Atomically reserve a non-existing output name without overwriting files."""
    index = 0
    while True:
        suffix = "" if index == 0 else f"_{index:03d}"
        candidate = folder / f"{stem}{suffix}.mp4"
        try:
            descriptor = os.open(
                candidate, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o666
            )
            os.close(descriptor)
            return candidate
        except FileExistsError:
            index += 1


def _run_ffmpeg(
    command: list[str],
    work_dir: Path,
    duration: float | None,
    progress: Callable[[int], None] | None,
) -> tuple[int, str]:
    stderr_path = work_dir / "ffmpeg-error.log"
    with stderr_path.open("w", encoding="utf-8", errors="replace") as error_log:
        process = subprocess.Popen(
            command,
            cwd=work_dir,
            stdout=subprocess.PIPE,
            stderr=error_log,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
        )
        if process.stdout is not None:
            for line in process.stdout:
                key, separator, value = line.strip().partition("=")
                if not separator or duration is None or duration <= 0:
                    continue
                if key in {"out_time_us", "out_time_ms"}:
                    try:
                        elapsed = int(value) / 1_000_000
                    except ValueError:
                        continue
                    percent = max(0, min(99, int(elapsed / duration * 100)))
                    if progress is not None:
                        progress(percent)
                elif key == "progress" and value == "end":
                    if progress is not None:
                        progress(100)
        return_code = process.wait()
    try:
        error_text = stderr_path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        error_text = ""
    return return_code, error_text[-6000:]


def burn_subtitles(
    video_path: str | Path,
    srt_path: str | Path,
    progress: Callable[[int], None] | None = None,
) -> Path:
    """Burn an analyzer SRT into a new H.264 MP4 without modifying source files."""
    source = Path(video_path).expanduser().resolve()
    subtitles = Path(srt_path).expanduser().resolve()

    if source.suffix.lower() not in VIDEO_EXTS:
        raise ValueError("자막 번인은 동영상 파일만 지원합니다.")
    if not source.is_file():
        raise FileNotFoundError(f"원본 동영상을 찾을 수 없습니다: {source}")
    if not subtitles.is_file():
        raise FileNotFoundError(f"연결할 SRT 파일을 찾을 수 없습니다: {subtitles}")
    if subtitles.stat().st_size == 0:
        raise ValueError("SRT 파일이 비어 있습니다.")
    srt_text = subtitles.read_text(encoding="utf-8-sig")
    if not _SRT_CUE.search(srt_text):
        raise ValueError("유효한 SRT 타임코드 큐를 찾을 수 없습니다.")

    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError(
            "FFmpeg를 찾을 수 없습니다. FFmpeg를 설치하고 PATH에 등록하세요."
        )
    ffprobe = shutil.which("ffprobe")
    duration = _probe_duration(ffprobe, source) if ffprobe else None

    output_dir = source.parent / "BURN"
    output_dir.mkdir(parents=True, exist_ok=True)
    final_path = _reserve_output(output_dir, f"{source.stem}_BURN")
    temporary_path = output_dir / (
        f".{source.stem}_BURN_{uuid.uuid4().hex}.partial.mp4"
    )

    try:
        with tempfile.TemporaryDirectory(
            prefix=".burn_work_", dir=output_dir
        ) as temporary_directory:
            work_dir = Path(temporary_directory)
            local_srt = work_dir / "captions.srt"
            shutil.copyfile(subtitles, local_srt)

            common = [
                ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
                "-i", str(source),
                "-map", "0:v:0", "-map", "0:a?",
                "-vf", "subtitles=captions.srt",
                "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                "-pix_fmt", "yuv420p", "-fps_mode", "passthrough",
                "-map_metadata", "0", "-map_chapters", "0",
                "-movflags", "+faststart",
                "-progress", "pipe:1", "-nostats",
            ]

            if progress is not None:
                progress(0)
            command = common + ["-c:a", "copy", str(temporary_path)]
            return_code, first_error = _run_ffmpeg(
                command, work_dir, duration, progress
            )

            if return_code != 0:
                temporary_path.unlink(missing_ok=True)
                command = common + [
                    "-c:a", "aac", "-b:a", "192k", str(temporary_path)
                ]
                return_code, second_error = _run_ffmpeg(
                    command, work_dir, duration, progress
                )
                if return_code != 0:
                    raise RuntimeError(
                        "FFmpeg 인코딩에 실패했습니다. "
                        f"음성 복사 시도: {first_error[-1800:]} "
                        f"AAC 재인코딩 시도: {second_error[-3000:]}"
                    )

        if not temporary_path.is_file() or temporary_path.stat().st_size < 1024:
            raise RuntimeError("FFmpeg 출력 파일이 없거나 비정상적으로 작습니다.")

        if ffprobe:
            verify = subprocess.run(
                [
                    ffprobe, "-v", "error", "-select_streams", "v:0",
                    "-show_entries", "stream=codec_name",
                    "-of", "default=noprint_wrappers=1:nokey=1",
                    str(temporary_path),
                ],
                capture_output=True, text=True, encoding="utf-8",
                errors="replace", check=False, timeout=30,
            )
            if verify.returncode != 0 or not verify.stdout.strip():
                raise RuntimeError(
                    "출력 파일에서 정상적인 비디오 스트림을 확인하지 못했습니다."
                )

        os.replace(temporary_path, final_path)
        if progress is not None:
            progress(100)
        return final_path
    except Exception:
        temporary_path.unlink(missing_ok=True)
        final_path.unlink(missing_ok=True)
        raise
