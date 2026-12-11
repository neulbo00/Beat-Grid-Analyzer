import json
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from beatgrid.analyzer import probe_video_timing


class TimecodeDefaultTests(unittest.TestCase):
    def test_missing_ffprobe_uses_df_fallback_by_default(self):
        with patch("beatgrid.analyzer.resolve_ffmpeg_binary", return_value=None):
            result = probe_video_timing(Path("sample.mp4"))
        self.assertEqual(result["timecode_mode"], "DF")
        self.assertEqual(result["timecode_source"], "사용자 선택")

    def test_unmarked_metadata_uses_df_fallback_by_default(self):
        metadata = {
            "streams": [{
                "codec_type": "video",
                "avg_frame_rate": "30000/1001",
                "r_frame_rate": "30000/1001",
                "tags": {},
            }],
            "format": {"tags": {}},
        }
        completed = SimpleNamespace(stdout=json.dumps(metadata))
        with patch("beatgrid.analyzer.resolve_ffmpeg_binary", return_value="ffprobe"), \
             patch("beatgrid.analyzer.subprocess.run", return_value=completed):
            result = probe_video_timing(Path("sample.mp4"))
        self.assertAlmostEqual(result["fps"], 30000 / 1001)
        self.assertEqual(result["timecode_mode"], "DF")
        self.assertIsNone(result["source_start_seconds"])

    def test_explicit_embedded_ndf_overrides_df_default(self):
        metadata = {
            "streams": [{
                "codec_type": "video",
                "avg_frame_rate": "30000/1001",
                "r_frame_rate": "30000/1001",
                "timecode": "01:00:00:00",
                "tags": {},
            }],
            "format": {"tags": {}},
        }
        completed = SimpleNamespace(stdout=json.dumps(metadata))
        with patch("beatgrid.analyzer.resolve_ffmpeg_binary", return_value="ffprobe"), \
             patch("beatgrid.analyzer.subprocess.run", return_value=completed):
            result = probe_video_timing(Path("sample.mp4"))
        self.assertEqual(result["timecode_mode"], "NDF")
        self.assertEqual(result["timecode_source"], "임베디드 타임코드: 01:00:00:00")

    def test_explicit_embedded_df_overrides_user_ndf_fallback(self):
        metadata = {
            "streams": [{
                "codec_type": "video",
                "avg_frame_rate": "30000/1001",
                "r_frame_rate": "30000/1001",
                "timecode": "01:00:00;00",
                "tags": {},
            }],
            "format": {"tags": {}},
        }
        completed = SimpleNamespace(stdout=json.dumps(metadata))
        with patch("beatgrid.analyzer.resolve_ffmpeg_binary", return_value="ffprobe"), \
             patch("beatgrid.analyzer.subprocess.run", return_value=completed):
            result = probe_video_timing(Path("sample.mp4"), "NDF")
        self.assertEqual(result["timecode_mode"], "DF")
        self.assertEqual(result["timecode_source"], "임베디드 타임코드: 01:00:00;00")

    def test_explicit_user_ndf_fallback_is_preserved(self):
        with patch("beatgrid.analyzer.resolve_ffmpeg_binary", return_value=None):
            result = probe_video_timing(Path("sample.mp4"), "NDF")
        self.assertEqual(result["timecode_mode"], "NDF")


if __name__ == "__main__":
    unittest.main()