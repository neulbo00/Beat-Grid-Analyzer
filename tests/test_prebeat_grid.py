import unittest

from beatgrid.analyzer import _build_prebeat_times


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

    def test_rejects_invalid_inputs(self):
        self.assertEqual(_build_prebeat_times(1.0, 0.0, 0.0), [])
        self.assertEqual(_build_prebeat_times(float("nan"), 120.0, 0.0), [])


if __name__ == "__main__":
    unittest.main()
