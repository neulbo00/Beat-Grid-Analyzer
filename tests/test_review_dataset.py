import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from beatgrid.review_dataset import (
    record_first_beat_change,
    record_vocal_changes,
)


class ReviewDatasetTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.root = Path(self.temp_dir.name)
        self.media = self.root / "private concert recording.wav"
        self.media.write_bytes(b"test media placeholder")
        self.dataset = self.root / "review_dataset.jsonl"
        self.analysis = SimpleNamespace(
            path=self.media,
            bpm=120.0,
            raw_bpm=119.8,
            offset=0.25,
            duration=12.0,
            music_start=0.1,
            detected_first_beat=0.5,
            first_beat_index=1,
            beat_times=[0.0, 0.5, 1.0, 1.5],
            vocal_flags=[False, False, True, False],
            auto_vocal_flags=[False, True, True, False],
        )

    def read_events(self):
        return [
            json.loads(line)
            for line in self.dataset.read_text(encoding="utf-8").splitlines()
        ]

    def test_each_first_beat_reassignment_is_preserved_without_source_path(self):
        record_first_beat_change(
            self.analysis, 1, 2, "test-version", self.dataset
        )
        record_first_beat_change(
            self.analysis, 2, 0, "test-version", self.dataset
        )

        events = self.read_events()
        self.assertEqual(len(events), 2)
        self.assertEqual(
            [event["correction"]["new_index"] for event in events],
            [2, 0],
        )
        self.assertEqual(
            [event["correction"]["previous_index"] for event in events],
            [1, 2],
        )
        self.assertEqual(events[0]["correction"]["new_time_sec"], 1.0)
        self.assertEqual(events[1]["correction"]["new_time_sec"], 0.0)
        serialized = self.dataset.read_text(encoding="utf-8")
        self.assertNotIn(str(self.media), serialized)
        self.assertNotIn(self.media.name, serialized)

    def test_same_first_beat_does_not_create_an_event(self):
        result = record_first_beat_change(
            self.analysis, 1, 1, "test-version", self.dataset
        )
        self.assertIsNone(result)
        self.assertFalse(self.dataset.exists())

    def test_vocal_change_records_only_changed_labels(self):
        previous = list(self.analysis.vocal_flags)
        self.analysis.vocal_flags = [False, True, True, True]

        record_vocal_changes(
            self.analysis, previous, "test-version", self.dataset
        )

        events = self.read_events()
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["event_type"], "vocal_labels_changed")
        self.assertEqual(
            [item["beat_index"] for item in events[0]["corrections"]],
            [1, 3],
        )
        self.assertFalse(events[0]["corrections"][0]["previous"])
        self.assertTrue(events[0]["corrections"][0]["final"])

    def test_unchanged_vocal_labels_do_not_create_noise(self):
        result = record_vocal_changes(
            self.analysis,
            list(self.analysis.vocal_flags),
            "test-version",
            self.dataset,
        )
        self.assertIsNone(result)
        self.assertFalse(self.dataset.exists())

    def test_invalid_first_beat_index_is_rejected(self):
        with self.assertRaises(ValueError):
            record_first_beat_change(
                self.analysis, 1, 9, "test-version", self.dataset
            )

    def test_mismatched_vocal_arrays_are_rejected(self):
        self.analysis.auto_vocal_flags = [False]
        with self.assertRaises(ValueError):
            record_vocal_changes(
                self.analysis,
                list(self.analysis.vocal_flags),
                "test-version",
                self.dataset,
            )


if __name__ == "__main__":
    unittest.main()
