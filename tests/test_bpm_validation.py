import unittest

import numpy as np

from beatgrid.bpm_validation import (
    BpmValidationCancelled,
    analyze_multiband_bpm_candidates,
    score_multiband_candidates,
)


class MultiBandBpmEvidenceTests(unittest.TestCase):
    def make_pulse_envelope(self, frame_rate=100.0, bpm=120.0, duration=24.0, phase=0.0):
        length = int(frame_rate * duration)
        values = np.zeros(length, dtype=np.float64)
        period = frame_rate * 60.0 / bpm
        for beat in range(int(duration * bpm / 60.0) + 1):
            center = int(round(phase + beat * period))
            if 0 <= center < length:
                values[center] = 1.0 if beat % 4 == 0 else 0.65
                if center + 1 < length:
                    values[center + 1] = 0.2
        return values

    def test_half_and_double_candidates_are_both_preserved(self):
        envelope = self.make_pulse_envelope()
        candidates = [{"bpm": 60.0}, {"bpm": 120.0}, {"bpm": 240.0}]
        result = score_multiband_candidates(
            {"low": envelope, "high": envelope * 0.8}, 100.0, candidates
        )
        self.assertEqual(result["status"], "ok")
        self.assertEqual([item["bpm"] for item in result["candidates"]], [60.0, 120.0, 240.0])
        for item in result["candidates"]:
            self.assertIn("low", item["bands"])
            self.assertIn("high", item["bands"])
            self.assertGreaterEqual(item["supported_band_count"], 0)
            self.assertLessEqual(item["supported_band_count"], 2)
            self.assertTrue(np.isfinite(item["mean_band_periodicity"]))
            self.assertTrue(np.isfinite(item["mean_band_alignment"]))

    def test_metrical_hierarchy_reports_accent_groups_without_ranking(self):
        envelope = self.make_pulse_envelope(bpm=120.0, duration=24.0)
        candidates = [{"bpm": 60.0}, {"bpm": 120.0}, {"bpm": 240.0}]
        original = [dict(item) for item in candidates]
        result = score_multiband_candidates(
            {"low": envelope}, 100.0, candidates
        )
        self.assertEqual([item["bpm"] for item in result["candidates"]], [60.0, 120.0, 240.0])
        self.assertEqual(candidates, original)
        expected_groups = {60.0: "2", 120.0: "4", 240.0: "8"}
        for item in result["candidates"]:
            hierarchy = item["bands"]["low"]["metrical_hierarchy"]
            self.assertIn(hierarchy["status"], {"ok", "insufficient_data"})
            if hierarchy["status"] == "ok":
                self.assertTrue(set(hierarchy["groups"]).issubset({"2", "3", "4", "8"}))
                for group in hierarchy["groups"].values():
                    self.assertTrue(np.isfinite(group["accent_contrast"]))
                expected = expected_groups[item["bpm"]]
                if expected in hierarchy["groups"]:
                    self.assertGreater(hierarchy["groups"][expected]["accent_contrast"], 0.05)

    def test_does_not_mutate_input_candidates(self):
        candidates = [{"bpm": 100.0, "sources": ["baseline"]}]
        before = [{"bpm": 100.0, "sources": ["baseline"]}]
        envelope = self.make_pulse_envelope(bpm=100.0)
        score_multiband_candidates({"mid": envelope}, 100.0, candidates)
        self.assertEqual(candidates, before)

    def test_silent_and_short_envelopes_return_empty_status(self):
        silent = np.zeros(400, dtype=np.float64)
        short = np.ones(12, dtype=np.float64)
        result = score_multiband_candidates(
            {"silent": silent, "short": short}, 100.0, [{"bpm": 120.0}]
        )
        self.assertEqual(result["status"], "no_feature_activity")
        self.assertEqual(result["candidates"], [])

    def test_audio_analysis_builds_band_envelopes(self):
        sr = 22050
        duration = 8.0
        audio = np.zeros(int(sr * duration), dtype=np.float32)
        beat_period = int(sr * 0.5)
        pulse = np.hanning(81).astype(np.float32)
        for start in range(0, len(audio) - len(pulse), beat_period):
            audio[start:start + len(pulse)] += pulse
        result = analyze_multiband_bpm_candidates(
            audio, sr, [{"bpm": 120.0}], hop_length=512, chunk_frames=64
        )
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["candidate_count"], 1)
        self.assertGreaterEqual(result["candidates"][0]["supported_band_count"], 1)

    def test_cancel_request_raises_diagnostic_cancel_exception(self):
        envelope = self.make_pulse_envelope()
        with self.assertRaises(BpmValidationCancelled):
            score_multiband_candidates(
                {"low": envelope}, 100.0, [{"bpm": 120.0}], cancel_check=lambda: True
            )

    def test_invalid_frame_rate_is_rejected(self):
        result = score_multiband_candidates({"low": np.ones(100)}, 0.0, [{"bpm": 120.0}])
        self.assertEqual(result["status"], "invalid_frame_rate")


if __name__ == "__main__":
    unittest.main()
