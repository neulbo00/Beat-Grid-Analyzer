import json
import tempfile
import unittest
from pathlib import Path

from tools.evaluate_bpm import _read_predictions
from beatgrid.bpm_evaluation import evaluate_dataset, evaluate_track


class BpmEvaluationTests(unittest.TestCase):
    def test_octave_equivalent_tempo_is_separate_from_exact_tempo(self):
        result = evaluate_track(
            {"id": "song-a", "accepted_bpms": [120.0]},
            {"id": "song-a", "bpm": 60.0},
        )
        self.assertFalse(result["tempo_match_2pct"])
        self.assertTrue(result["octave_equivalent_match_2pct"])

    def test_raw_and_folded_bpm_are_evaluated_separately(self):
        result = evaluate_track(
            {"id": "song-a", "accepted_bpms": [60.0]},
            {"id": "song-a", "raw_bpm": 60.0, "bpm": 120.0},
        )
        self.assertTrue(result["raw_tempo_match_2pct"])
        self.assertFalse(result["tempo_match_2pct"])
        self.assertTrue(result["raw_bpm_evaluated"])

    def test_ambiguous_reference_preserves_multiple_valid_tempos(self):
        result = evaluate_track(
            {"id": "song-a", "accepted_bpms": [60.0, 120.0]},
            {"id": "song-a", "bpm": 120.0},
        )
        self.assertTrue(result["tempo_match_2pct"])
        self.assertEqual(result["accepted_reference_bpms"], [60.0, 120.0])

    def test_beat_time_precision_recall_and_f1(self):
        result = evaluate_track(
            {"id": "song-a", "accepted_bpms": [120.0], "beat_times_sec": [0.0, 0.5, 1.0]},
            {"id": "song-a", "bpm": 120.0, "beat_times_sec": [0.01, 0.51, 1.5]},
            beat_tolerance_sec=0.07,
        )
        self.assertEqual(result["matched_beat_count"], 2)
        self.assertAlmostEqual(result["beat_precision"], 2 / 3)
        self.assertAlmostEqual(result["beat_recall"], 2 / 3)
        self.assertAlmostEqual(result["beat_f1"], 2 / 3)

    def test_downbeat_metrics_are_separate(self):
        result = evaluate_track(
            {
                "id": "song-a",
                "accepted_bpms": [120.0],
                "beat_times_sec": [0.0, 0.5, 1.0, 1.5],
                "downbeat_times_sec": [0.0, 2.0],
            },
            {
                "id": "song-a",
                "bpm": 120.0,
                "beat_times_sec": [0.0, 0.5, 1.0, 1.5],
                "downbeat_times_sec": [0.0, 2.0],
            },
        )
        self.assertEqual(result["beat_f1"], 1.0)
        self.assertEqual(result["downbeat_f1"], 1.0)

    def test_dataset_reports_missing_and_unlabelled_ids(self):
        report = evaluate_dataset(
            [{"id": "a", "accepted_bpms": [100.0]}, {"id": "b", "accepted_bpms": [120.0]}],
            [{"id": "a", "bpm": 100.0}, {"id": "c", "bpm": 90.0}],
        )
        self.assertEqual(report["missing_prediction_ids"], ["b"])
        self.assertEqual(report["unlabelled_prediction_ids"], ["c"])
        self.assertEqual(report["matched_track_count"], 1)

    def test_saved_project_file_is_loaded_as_prediction(self):
        payload = {
            "analysis": {
                "path": "/media/song-a.wav",
                "bpm": 123.0,
                "raw_bpm": 61.5,
                "beat_times": [0.1, 0.59, 1.08],
            }
        }
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory) / "song-a_분석프로젝트.bga.json"
            project.write_text(json.dumps(payload), encoding="utf-8")
            result = _read_predictions(project)
        self.assertEqual(result[0]["id"], "song-a.wav")
        self.assertEqual(result[0]["bpm"], 123.0)
        self.assertEqual(result[0]["raw_bpm"], 61.5)
        self.assertEqual(result[0]["beat_times_sec"], [0.1, 0.59, 1.08])

    def test_saved_project_directory_is_loaded(self):
        payload = {
            "analysis": {
                "path": "/media/song-b.wav",
                "bpm": 100.0,
                "beat_times": [0.2, 0.8, 1.4],
            }
        }
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory) / "song-b_분석프로젝트.bga.json"
            project.write_text(json.dumps(payload), encoding="utf-8")
            result = _read_predictions(Path(directory))
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["id"], "song-b.wav")

    def test_unsorted_reference_beats_are_rejected(self):
        with self.assertRaises(ValueError):
            evaluate_track(
                {"id": "a", "accepted_bpms": [120.0], "beat_times_sec": [0.5, 0.0]},
                {"id": "a", "bpm": 120.0, "beat_times_sec": [0.0, 0.5]},
            )


if __name__ == "__main__":
    unittest.main()
