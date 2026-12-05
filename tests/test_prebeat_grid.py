import unittest

import numpy as np

from beatgrid.analyzer import (
    Analysis, _build_prebeat_times, _detect_first_beat_at_bpm,
    _preserve_manual_vocal_flags, reanchor_analysis,
)


class PrebeatGridTests(unittest.TestCase):
    def test_adds_phase_aligned_candidates_before_late_anchor(self):
        times = _build_prebeat_times(
            first_beat=2.6,
            bpm=120.0,
            reference_start=1.3,
        )
        self.assertEqual(len(times), 3)
        for actual, expected in zip(times, [1.1, 1.6, 2.1]):
            self.assertAlmostEqual(actual, expected, places=7)

    def test_keeps_candidates_within_media_start(self):
        times = _build_prebeat_times(
            first_beat=1.1,
            bpm=120.0,
            reference_start=0.1,
        )
        self.assertEqual(len(times), 2)
        self.assertAlmostEqual(times[0], 0.1, places=7)
        self.assertAlmostEqual(times[1], 0.6, places=7)
        self.assertTrue(all(value >= 0.0 for value in times))

    def test_returns_no_candidate_when_anchor_is_before_first_grid_point(self):
        self.assertEqual(
            _build_prebeat_times(
                first_beat=0.2,
                bpm=120.0,
                reference_start=0.0,
            ),
            [],
        )

    def test_first_beat_phase_is_stable_across_different_trim_points(self):
        sr = 22050
        bpm = 112.35
        period = 60.0 / bpm
        duration = 90.0
        audio = np.zeros(int(sr * duration), dtype=np.float32)
        rng = np.random.default_rng(17)
        pulse_length = int(0.03 * sr)
        decay = np.exp(-np.arange(pulse_length) / (sr * 0.006))
        for beat_time in np.arange(0.37, duration, period):
            start = int(round(beat_time * sr))
            pulse = (
                rng.normal(size=pulse_length) * decay * 0.4
            ).astype(np.float32)
            audio[start:start + pulse_length] += pulse

        # These clips share the same constant-tempo music but have different
        # extraction in-points. Their media-relative first beat must translate
        # back to the same source-time beat grid.
        clip_ranges = (
            (0.0, 90.0),
            (4.8, 82.0),
            (8.2, 68.0),
            (12.0, 75.0),
            (25.0, 60.0),
        )
        for clip_start, clip_end in clip_ranges:
            segment = audio[
                int(round(clip_start * sr)):int(round(clip_end * sr))
            ]
            local_first = _detect_first_beat_at_bpm(segment, sr, bpm)
            self.assertIsNotNone(local_first)
            self.assertGreater(local_first, 0.0)
            source_first = clip_start + local_first
            phase_error = (
                (source_first - 0.37 + period / 2.0) % period
            ) - period / 2.0
            self.assertLess(abs(phase_error), 0.08)

    def test_first_beat_tracker_rejects_short_or_silent_input(self):
        sr = 22050
        self.assertIsNone(
            _detect_first_beat_at_bpm(np.zeros(sr, dtype=np.float32), sr, 120.0)
        )
        self.assertIsNone(
            _detect_first_beat_at_bpm(
                np.zeros(sr * 8, dtype=np.float32), sr, 120.0
            )
        )

    def test_manual_vocal_flags_follow_beat_number_after_reanchor(self):
        from pathlib import Path
        original = Analysis(
            path=Path("source.wav"), bpm=120.0, raw_bpm=120.0,
            offset=2.0, duration=10.0, beat_times=[1.5, 2.0, 2.5, 3.0],
            vocal_flags=[False, True, False, True],
            energies=[1.0] * 4, auto_vocal_flags=[False] * 4,
            first_beat_index=1,
        )
        rebuilt = Analysis(
            path=Path("source.wav"), bpm=120.0, raw_bpm=120.0,
            offset=2.1, duration=10.0, beat_times=[1.6, 2.1, 2.6, 3.1],
            vocal_flags=[False] * 4, energies=[1.0] * 4,
            auto_vocal_flags=[False] * 4, first_beat_index=1,
        )
        preserved = _preserve_manual_vocal_flags(original, rebuilt)
        self.assertEqual(preserved, 2)
        self.assertEqual(rebuilt.vocal_flags, [False, True, False, True])

    def test_reanchor_rejects_invalid_times_before_decoding(self):
        from pathlib import Path
        analysis = Analysis(
            path=Path("missing.wav"), bpm=120.0, raw_bpm=120.0,
            offset=1.0, duration=10.0, beat_times=[1.0, 1.5, 2.0],
            vocal_flags=[False] * 3, energies=[1.0] * 3,
            auto_vocal_flags=[False] * 3, first_beat_index=0,
            detected_first_beat=1.0,
        )
        for value in (-0.1, 10.0, float("nan")):
            with self.assertRaises(ValueError):
                reanchor_analysis(analysis, value)

    def test_rejects_invalid_inputs(self):
        self.assertEqual(_build_prebeat_times(1.0, 0.0, 0.0), [])
        self.assertEqual(_build_prebeat_times(float("nan"), 120.0, 0.0), [])


if __name__ == "__main__":
    unittest.main()
