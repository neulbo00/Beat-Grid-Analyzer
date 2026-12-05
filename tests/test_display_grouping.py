"""Regression tests for original-beat display grouping."""

import tempfile
import unittest
from pathlib import Path

from beatgrid.analyzer import (
    Analysis, build_display_groups, export_analysis,
    load_analysis_project, save_analysis_project,
)


class DisplayGroupingTests(unittest.TestCase):
    def test_four_beat_groups_align_to_selected_first_beat(self):
        self.assertEqual(
            build_display_groups(10, 3, 4),
            [(0, 3), (3, 7), (7, 10)],
        )

    def test_first_beat_zero_and_final_remainder(self):
        self.assertEqual(
            build_display_groups(10, 0, 4),
            [(0, 4), (4, 8), (8, 10)],
        )

    def test_project_round_trip_persists_group_size(self):
        analysis = Analysis(
            path=Path("missing-source.wav"),
            bpm=120.0,
            raw_bpm=120.0,
            offset=0.0,
            duration=4.0,
            beat_times=[index * 0.5 for index in range(8)],
            vocal_flags=[False] * 8,
            energies=[0.0] * 8,
            auto_vocal_flags=[False] * 8,
        )
        with tempfile.TemporaryDirectory() as directory:
            project_path = Path(directory) / "sample.bga.json"
            save_analysis_project(
                analysis, project_path,
                {"beats_per_line": 8, "group_beats": 4, "srt_time_basis": "media"},
            )
            _loaded, settings, _warning = load_analysis_project(project_path)
        self.assertEqual(settings["group_beats"], 4)

    def test_legacy_project_without_group_size_uses_four_beat_groups(self):
        import json

        analysis = Analysis(
            path=Path("missing-source.wav"),
            bpm=120.0,
            raw_bpm=120.0,
            offset=0.0,
            duration=4.0,
            beat_times=[index * 0.5 for index in range(8)],
            vocal_flags=[False] * 8,
            energies=[0.0] * 8,
            auto_vocal_flags=[False] * 8,
        )
        with tempfile.TemporaryDirectory() as directory:
            project_path = Path(directory) / "legacy.bga.json"
            save_analysis_project(
                analysis, project_path,
                {"beats_per_line": 8, "srt_time_basis": "media"},
            )
            payload = json.loads(project_path.read_text(encoding="utf-8"))
            payload["output_settings"].pop("group_beats")
            project_path.write_text(json.dumps(payload), encoding="utf-8")
            _loaded, settings, _warning = load_analysis_project(project_path)
        self.assertEqual(settings["group_beats"], 4)

    def test_export_uses_four_beats_per_display_group_but_csv_keeps_each_beat(self):
        beat_times = [index * 0.5 for index in range(10)]
        analysis = Analysis(
            path=Path("sample.wav"),
            bpm=120.0,
            raw_bpm=120.0,
            offset=0.5,
            duration=5.0,
            beat_times=beat_times,
            vocal_flags=[False, True, False, False, False, True, False, False, False, False],
            energies=[0.0] * 10,
            auto_vocal_flags=[False, True, False, False, False, True, False, False, False, False],
            first_beat_index=1,
        )
        with tempfile.TemporaryDirectory() as directory:
            outputs = export_analysis(
                analysis, directory, beats_per_line=8,
                srt_time_basis="media", group_beats=4,
            )
            text_path = next(path for path in outputs if path.suffix == ".txt")
            srt_path = next(path for path in outputs if path.suffix == ".srt")
            csv_path = next(path for path in outputs if path.suffix == ".csv")
            text = text_path.read_text(encoding="utf-8")
            srt = srt_path.read_text(encoding="utf-8")
            csv_lines = csv_path.read_text(encoding="utf-8-sig").splitlines()

        self.assertIn("묶음 1개 = 원본 4박", text)
        self.assertIn("원본 10박 / 묶음 4개", text)
        self.assertNotIn("똑딱", text)
        self.assertEqual(srt.count("-->"), 3)
        self.assertEqual(len(csv_lines), 11)
        self.assertIn("BAR 001", srt)


if __name__ == "__main__":
    unittest.main()
