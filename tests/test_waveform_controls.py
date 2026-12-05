import unittest

from beatgrid.waveform_widget import _amplitude_y


class WaveformAmplitudeControlTests(unittest.TestCase):
    def test_gain_changes_vertical_display_only(self):
        normal = _amplitude_y(0.5, 50, 40, 1.0, 1.0)
        amplified = _amplitude_y(0.5, 50, 40, 1.0, 2.0)
        reduced = _amplitude_y(0.5, 50, 40, 1.0, 0.5)
        self.assertEqual(normal, 30)
        self.assertEqual(amplified, 10)
        self.assertEqual(reduced, 40)

    def test_gain_clamps_at_display_bounds(self):
        self.assertEqual(_amplitude_y(2.0, 50, 40, 1.0, 4.0), 10)
        self.assertEqual(_amplitude_y(-2.0, 50, 40, 1.0, 4.0), 90)

    def test_invalid_base_scale_is_safe(self):
        self.assertEqual(_amplitude_y(0.5, 50, 40, 0.0, 1.0), 30)


if __name__ == "__main__":
    unittest.main()
