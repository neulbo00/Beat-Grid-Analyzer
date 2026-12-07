from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
import uuid
from pathlib import Path
from typing import Callable

from .burn_control import BurnControl, BurnCancelled

from .lyrics import LYRIC_FONT_FAMILY, lyrics_file_paths
from .process_utils import no_console_kwargs
from .ffmpeg_utils import resolve_ffmpeg_binary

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


def matching_project_path(video_path: str | Path) -> Path:
    """Return the saved analyzer project associated with this source video."""
    source = Path(video_path)
    tag = f"{source.stem}_{source.suffix.lstrip('.').lower()}"
    return (
        source.parent / "output_timecodes"
        / f"{tag}_분석프로젝트.bga.json"
    )


def _probe_duration(ffprobe: str, source: Path) -> float | None:
    command = [
        ffprobe, "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(source),
    ]
    try:
        completed = subprocess.run(
            command, capture_output=True, text=True, encoding="utf-8",
            errors="replace", check=False, timeout=30,
            **no_console_kwargs(),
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
    control: BurnControl | None = None,
) -> tuple[int, str]:
    stderr_path = work_dir / "ffmpeg-error.log"
    process = None
    try:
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
                **no_console_kwargs(),
            )
            if control is not None:
                control.attach(process)
            if process.stdout is not None:
                for line in process.stdout:
                    if control is not None and control.stop_requested:
                        break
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
            if control is not None and control.stop_requested and process.poll() is None:
                process.terminate()
            try:
                return_code = process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                process.kill()
                return_code = process.wait()
            if control is not None and control.stop_requested:
                raise BurnCancelled("사용자가 번인 중단을 요청했습니다.")
    finally:
        if control is not None and process is not None:
            control.detach(process)
        if process is not None and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()

    try:
        error_text = stderr_path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        error_text = ""
    return return_code, error_text[-6000:]

def burn_subtitles(
    video_path: str | Path,
    project_path: str | Path,
    progress: Callable[[int], None] | None = None,
    control: BurnControl | None = None,
) -> Path:
    """Burn a media-relative SRT regenerated from the saved analysis project."""
    source = Path(video_path).expanduser().resolve()
    project_file = Path(project_path).expanduser().resolve()

    if source.suffix.lower() not in VIDEO_EXTS:
        raise ValueError("자막 번인은 동영상 파일만 지원합니다.")
    if not source.is_file():
        raise FileNotFoundError(f"원본 동영상을 찾을 수 없습니다: {source}")
    if not project_file.is_file():
        raise FileNotFoundError(
            f"저장된 분석 프로젝트를 찾을 수 없습니다: {project_file}"
        )

    ffmpeg = resolve_ffmpeg_binary("ffmpeg")
    if not ffmpeg:
        raise RuntimeError(
            "FFmpeg를 찾을 수 없습니다. FFmpeg를 설치하고 PATH에 등록하세요."
        )
    ffprobe = resolve_ffmpeg_binary("ffprobe")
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
            # Re-export from the saved beat grid using media-relative time.
            # This deliberately ignores Premiere/source timecode metadata.
            from .analyzer import export_analysis, load_analysis_project

            analysis, output_settings, _warning = load_analysis_project(project_file)
            if analysis.path.resolve() != source:
                raise ValueError(
                    "선택한 동영상과 분석 프로젝트의 원본 경로가 일치하지 않습니다."
                )
            generated_files = export_analysis(
                analysis,
                work_dir,
                int(output_settings.get("beats_per_line", 8)),
                "media",
                int(output_settings.get("group_beats", 4)),
            )
            generated_srt = next(
                (path for path in generated_files if path.suffix.lower() == ".srt"),
                None,
            )
            if generated_srt is None or not generated_srt.is_file():
                raise RuntimeError("미디어 시작 기준 SRT를 생성하지 못했습니다.")
            srt_text = generated_srt.read_text(encoding="utf-8-sig")
            if not _SRT_CUE.search(srt_text):
                raise ValueError("생성된 SRT에서 유효한 타임코드 큐를 찾지 못했습니다.")
            local_srt = work_dir / "captions.srt"
            if generated_srt != local_srt:
                shutil.copyfile(generated_srt, local_srt)

            # Optional lyric SRT is maintained by the analyzer's integrated
            # lyric editor. Keep the two subtitle streams independent so each
            # can be positioned at its own lower corner.
            lyric_source = lyrics_file_paths(project_file)["srt"]
            lyric_srt = work_dir / "lyrics.srt"
            if lyric_source.is_file():
                lyric_text = lyric_source.read_text(encoding="utf-8-sig")
                if lyric_text.strip() and not _SRT_CUE.search(lyric_text):
                    raise ValueError(
                        f"가사 SRT에 유효한 타임코드가 없습니다: {lyric_source}"
                    )
                if lyric_text.strip() and _SRT_CUE.search(lyric_text):
                    shutil.copyfile(lyric_source, lyric_srt)
                    video_filter = (
                        "setpts=PTS-STARTPTS,"
                        "subtitles=captions.srt:force_style=Alignment=3\\,MarginV=30\\,MarginR=40,"
                        f"subtitles=lyrics.srt:force_style=FontName={LYRIC_FONT_FAMILY}\\,Bold=1\\,Alignment=1\\,MarginV=30\\,MarginL=40"
                    )
                else:
                    video_filter = (
                        "setpts=PTS-STARTPTS,"
                        "subtitles=captions.srt:force_style=Alignment=3\\,MarginV=30\\,MarginR=40"
                    )
            else:
                video_filter = (
                    "setpts=PTS-STARTPTS,"
                    "subtitles=captions.srt:force_style=Alignment=3\\,MarginV=30\\,MarginR=40"
                )

            common = [
                ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
                "-i", str(source),
                "-map", "0:v:0", "-map", "0:a?",
                "-vf", video_filter,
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
                command, work_dir, duration, progress, control
            )

            if control is not None and control.stop_requested:
                raise BurnCancelled("사용자가 번인 중단을 요청했습니다.")
            if return_code != 0:
                temporary_path.unlink(missing_ok=True)
                command = common + [
                    "-c:a", "aac", "-b:a", "192k", str(temporary_path)
                ]
                return_code, second_error = _run_ffmpeg(
                    command, work_dir, duration, progress, control
                )
                if control is not None and control.stop_requested:
                    raise BurnCancelled("사용자가 번인 중단을 요청했습니다.")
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
                **no_console_kwargs(),
            )
            if verify.returncode != 0 or not verify.stdout.strip():
                raise RuntimeError(
                    "출력 파일에서 정상적인 비디오 스트림을 확인하지 못했습니다."
                )

        if control is not None and control.stop_requested:
            raise BurnCancelled("사용자가 번인 중단을 요청했습니다.")

        os.replace(temporary_path, final_path)
        if progress is not None:
            progress(100)
        return final_path
    except Exception:
        temporary_path.unlink(missing_ok=True)
        final_path.unlink(missing_ok=True)
        raise
