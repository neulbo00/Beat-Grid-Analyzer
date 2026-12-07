from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Callable, Mapping


def resolve_ffmpeg_binary(
    executable: str,
    environ: Mapping[str, str] | None = None,
    which: Callable[[str], str | None] | None = None,
    home: Path | None = None,
) -> str | None:
    """Find ffmpeg/ffprobe without requiring their directory to be on PATH.

    Resolution order:
    1. Explicit BGA_*_PATH / *_BINARY / *_PATH environment variable.
    2. Windows/Python PATH lookup.
    3. A bounded set of common install locations, including versioned
       FFmpeg builds under OneDrive/Documents/MediaConverter.
    """
    if executable not in {"ffmpeg", "ffprobe"}:
        raise ValueError("executable must be 'ffmpeg' or 'ffprobe'")

    env = os.environ if environ is None else environ
    finder = shutil.which if which is None else which
    explicit_keys = (
        f"BGA_{executable.upper()}_PATH",
        f"{executable.upper()}_BINARY",
        f"{executable.upper()}_PATH",
    )

    def existing_executable(value: str | Path) -> str | None:
        raw = str(value).strip().strip('"')
        if not raw:
            return None
        candidate = Path(raw).expanduser()
        if candidate.is_dir():
            candidate = candidate / f"{executable}.exe"
        if candidate.is_file() and candidate.name.lower() in {
            executable, f"{executable}.exe"
        }:
            return str(candidate.resolve())
        return None

    for key in explicit_keys:
        value = env.get(key)
        if value:
            found = existing_executable(value)
            if found:
                return found

    found_on_path = finder(executable)
    if found_on_path:
        return found_on_path

    user_home = Path(home) if home is not None else Path.home()
    roots: list[Path] = []
    for key in ("OneDrive", "OneDriveCommercial", "OneDriveConsumer"):
        value = env.get(key)
        if value:
            roots.append(Path(value).expanduser() / "Documents" / "MediaConverter")

    roots.extend((
        user_home / "OneDrive" / "Documents" / "MediaConverter",
        user_home / "Documents" / "MediaConverter",
        user_home / "MediaConverter",
        user_home / "ffmpeg" / "bin",
        user_home / "tools" / "ffmpeg" / "bin",
    ))

    local_app_data = env.get("LOCALAPPDATA")
    if local_app_data:
        roots.append(Path(local_app_data) / "Programs" / "ffmpeg" / "bin")
    program_files = env.get("ProgramFiles")
    if program_files:
        roots.append(Path(program_files) / "ffmpeg" / "bin")
    roots.extend((Path("C:/ffmpeg/bin"), Path("C:/tools/ffmpeg/bin")))

    checked: set[str] = set()
    for root in roots:
        normalized = os.path.normcase(str(root))
        if normalized in checked:
            continue
        checked.add(normalized)

        direct = existing_executable(root)
        if direct:
            return direct

        # MediaConverter commonly contains versioned folders such as
        # ffmpeg-2026-11-02-git-...-full_build/bin.
        if root.is_dir() and root.name.lower() == "mediaconverter":
            try:
                matches = sorted(
                    root.glob(f"ffmpeg*/bin/{executable}.exe"),
                    key=lambda item: str(item).lower(),
                    reverse=True,
                )
            except OSError:
                matches = []
            for candidate in matches:
                found = existing_executable(candidate)
                if found:
                    return found

    return None
