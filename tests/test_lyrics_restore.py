"""Tests for recovering lyric lines and timecodes from saved JSON."""

import json
import tempfile
import unittest
from pathlib import Path

from beatgrid.lyrics import LyricsEditorDialog


class LyricsRestoreTests(unittest.TestCase):
    def test_json_reader_preserves_lines_and_manual_and_linked_timings(self):
        payload = {
            "format": "beat-grid-analyzer-lyrics",
            "schema_version": 1,
            "media_path": "D:/media/source.mp4",
            "lines": ["first lyric", "second lyric"],
            "timings": [
                {"start": 1.25, "end": 2.5, "start_auto_linked": False, "end_auto_linked": True},
                {"start": 2.5, "end": 3.75, "start_auto_linked": True, "end_auto_linked": False},
            ],
        }
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "saved_가사.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            loaded, lines, timings = LyricsEditorDialog._read_lyrics_json(path)
        self.assertEqual(loaded["media_path"], payload["media_path"])
        self.assertEqual(lines, payload["lines"])
        self.assertEqual(timings, payload["timings"])

    def test_json_reader_rejects_wrong_format_or_invalid_lines(self):
        invalid = [
            {"format": "other", "lines": [], "timings": []},
            {"format": "beat-grid-analyzer-lyrics", "lines": "not a list", "timings": []},
            {"format": "beat-grid-analyzer-lyrics", "lines": ["ok"], "timings": {}},
            {"format": "beat-grid-analyzer-lyrics", "lines": ["ok"], "timings": [{}, {}]},
        ]
        with tempfile.TemporaryDirectory() as folder:
            for index, payload in enumerate(invalid):
                path = Path(folder) / f"invalid_{index}.json"
                path.write_text(json.dumps(payload), encoding="utf-8")
                with self.subTest(index=index), self.assertRaises(ValueError):
                    LyricsEditorDialog._read_lyrics_json(path)


if __name__ == "__main__":
    unittest.main()
