import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from beatgrid.ffmpeg_utils import resolve_ffmpeg_binary


class FfmpegResolverTests(unittest.TestCase):
    def test_explicit_environment_file_takes_priority_over_path(self):
        with tempfile.TemporaryDirectory() as temporary:
            binary = Path(temporary) / "ffmpeg.exe"
            binary.write_text("test", encoding="utf-8")
            with patch("beatgrid.ffmpeg_utils.shutil.which", return_value="PATH_FFMPEG"):
                result = resolve_ffmpeg_binary(
                    "ffmpeg", {"BGA_FFMPEG_PATH": str(binary)}
                )
        self.assertEqual(result, str(binary.resolve()))

    def test_explicit_environment_directory_is_supported(self):
        with tempfile.TemporaryDirectory() as temporary:
            binary = Path(temporary) / "ffprobe.exe"
            binary.write_text("test", encoding="utf-8")
            result = resolve_ffmpeg_binary(
                "ffprobe", {"BGA_FFPROBE_PATH": temporary}, which=lambda _: None
            )
        self.assertEqual(result, str(binary.resolve()))

    def test_path_lookup_is_used_before_common_locations(self):
        with tempfile.TemporaryDirectory() as temporary:
            binary = Path(temporary) / "ffmpeg.exe"
            binary.write_text("test", encoding="utf-8")
            result = resolve_ffmpeg_binary(
                "ffmpeg", {}, which=lambda _: str(binary)
            )
        self.assertEqual(result, str(binary))

    def test_finds_versioned_build_under_onedrive_documents(self):
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary)
            binary = (
                home / "OneDrive" / "Documents" / "MediaConverter"
                / "ffmpeg-2026-test-full_build" / "bin" / "ffmpeg.exe"
            )
            binary.parent.mkdir(parents=True)
            binary.write_text("test", encoding="utf-8")
            result = resolve_ffmpeg_binary(
                "ffmpeg", {}, which=lambda _: None, home=home
            )
        self.assertEqual(result, str(binary.resolve()))

    def test_returns_none_when_binary_is_not_found(self):
        with tempfile.TemporaryDirectory() as temporary:
            result = resolve_ffmpeg_binary(
                "ffprobe", {}, which=lambda _: None, home=Path(temporary)
            )
        self.assertIsNone(result)

    def test_rejects_unsupported_executable_name(self):
        with self.assertRaises(ValueError):
            resolve_ffmpeg_binary("ffplay", {}, which=lambda _: None)


if __name__ == "__main__":
    unittest.main()
