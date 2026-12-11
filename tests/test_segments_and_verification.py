import tempfile
import unittest
from pathlib import Path

import numpy as np
import soundfile as sf

from beatgrid.analyzer import (
    analyze,
    export_analysis,
    load_analysis_project,
    save_analysis_project,
)
from beatgrid.segments import (
    detect_clip_segments,
    format_hms,
    normalize_segments,
    parse_time_input,
    verify_first_beat_candidates,
)


def _click_track(
    sr: int,
    duration_sec: float,
    bpm: float,
    start_sec: float = 0.0,
    accent_every_4: bool = True,
) -> np.ndarray:
    samples = np.zeros(int(round(sr * duration_sec)), dtype=np.float32)
    period = 60.0 / bpm
    click_len = max(1, int(round(0.02 * sr)))
    t = np.arange(click_len, dtype=np.float32) / sr
    base_click = np.sin(2.0 * np.pi * 1200.0 * t) * np.exp(-t * 80.0)
    beat_idx = 0
    while True:
        pos_sec = start_sec + beat_idx * period
        if pos_sec >= duration_sec - 0.03:
            break
        sample_pos = int(round(pos_sec * sr))
        gain = 0.9 if (not accent_every_4 or beat_idx % 4 == 0) else 0.35
        end_pos = min(len(samples), sample_pos + click_len)
        samples[sample_pos:end_pos] += gain * base_click[:end_pos - sample_pos]
        beat_idx += 1
    return samples


class SegmentAndVerificationTests(unittest.TestCase):
    def test_normalize_segments_sorts_clamps_and_resolves_overlaps(self):
        raw = [
            {"label": "곡2", "start": 25.0, "end": 60.0, "bpm": 140},
            {"label": "곡1", "start": -2.0, "end": 30.0, "bpm": 0},
            {"label": "짧음", "start": 30.0, "end": 31.0},
        ]
        normalized = normalize_segments(raw, duration=50.0)
        self.assertEqual(len(normalized), 2)
        self.assertEqual(normalized[0]["label"], "곡1")
        self.assertEqual(normalized[0]["start"], 0.0)
        self.assertEqual(normalized[0]["end"], 30.0)
        self.assertIsNone(normalized[0]["bpm"])
        self.assertEqual(normalized[1]["label"], "곡2")
        self.assertEqual(normalized[1]["start"], 30.0)
        self.assertEqual(normalized[1]["end"], 50.0)
        self.assertEqual(normalized[1]["bpm"], 140.0)

    def test_detect_clip_segments_splits_on_silence_gap(self):
        sr = 22050
        part1 = _click_track(sr, 12.0, 110.0, start_sec=0.2)
        gap = np.zeros(int(sr * 2.5), dtype=np.float32)
        part2 = _click_track(sr, 12.0, 140.0, start_sec=0.2)
        y = np.concatenate((part1, gap, part2))
        segments = detect_clip_segments(y, sr, min_silence_sec=1.5, min_segment_sec=8.0)
        self.assertGreaterEqual(len(segments), 2)
        self.assertAlmostEqual(segments[0]["start"], 0.0, places=2)
        self.assertTrue(11.5 <= segments[0]["end"] <= 15.0)
        self.assertAlmostEqual(segments[-1]["end"], len(y) / sr, places=2)

    def test_verify_first_beat_flags_off_phase_and_prefers_downbeat(self):
        sr = 22050
        y = _click_track(sr, 20.0, 120.0, start_sec=0.5, accent_every_4=True)
        beat_times = [0.5 + 0.5 * i for i in range(38)]
        # Aligned to strong beat 0 -> high/moderate confidence on index 0
        ok_verif = verify_first_beat_candidates(y, sr, beat_times, 0, 120.0)
        self.assertEqual(ok_verif["status"], "ok")
        self.assertEqual(ok_verif["recommended_beat_index"], 0)
        self.assertIn(ok_verif["confidence"], {"높음", "보통"})

        # Shifted to weak beat 1 -> should flag low confidence & recommend beat 0 or 4
        shifted = verify_first_beat_candidates(y, sr, beat_times, 1, 120.0)
        self.assertEqual(shifted["status"], "ok")
        self.assertEqual(shifted["confidence"], "낮음")
        self.assertEqual(shifted["recommended_beat_index"] % 4, 0)

    def test_multi_segment_analyze_export_and_project_roundtrip(self):
        sr = 22050
        part1 = _click_track(sr, 10.0, 100.0, start_sec=0.3)
        part2 = _click_track(sr, 10.0, 150.0, start_sec=0.2)
        y = np.concatenate((part1, part2))

        with tempfile.TemporaryDirectory() as tmp:
            wav_path = Path(tmp) / "medley.wav"
            sf.write(str(wav_path), y, sr)
            segments = [
                {"label": "1번곡", "start": 0.0, "end": 10.0, "bpm": 100.0},
                {"label": "2번곡", "start": 10.0, "end": 20.0, "bpm": 150.0},
            ]
            result = analyze(wav_path, segments=segments)
            self.assertIsNotNone(result.segments)
            self.assertEqual(len(result.segments), 2)
            self.assertAlmostEqual(result.segments[0]["bpm"], 100.0, places=2)
            self.assertAlmostEqual(result.segments[1]["bpm"], 150.0, places=2)
            self.assertIsNotNone(result.first_beat_verification)

            out_dir = Path(tmp) / "out"
            outputs = export_analysis(result, out_dir, beats_per_line=8, group_beats=4)
            txt_content = outputs[0].read_text(encoding="utf-8")
            srt_content = outputs[1].read_text(encoding="utf-8")
            self.assertIn("[1번곡]", txt_content)
            self.assertIn("[2번곡]", txt_content)
            self.assertIn("BPM 100", srt_content)
            self.assertIn("BPM 150", srt_content)

            proj_path = out_dir / "medley.bga.json"
            save_analysis_project(result, proj_path)
            loaded, _, _ = load_analysis_project(proj_path)
            self.assertEqual(len(loaded.segments), 2)
            self.assertAlmostEqual(loaded.segments[1]["bpm"], 150.0, places=2)
            self.assertIsNotNone(loaded.first_beat_verification)

    def test_format_hms_and_parse_time_input(self):
        self.assertEqual(format_hms(0.0), "00:00:00.000")
        self.assertEqual(format_hms(83.45), "00:01:23.450")
        self.assertEqual(format_hms(3661.2), "01:01:01.200")
        self.assertAlmostEqual(parse_time_input("00:01:23.450"), 83.45, places=3)
        self.assertAlmostEqual(parse_time_input("03:45.2"), 225.2, places=3)
        self.assertAlmostEqual(parse_time_input("12.5"), 12.5, places=3)
        self.assertEqual(parse_time_input("자동", allow_negative=True), -1.0)
        self.assertIsNone(parse_time_input("잘못된값"))


if __name__ == "__main__":
    unittest.main()
