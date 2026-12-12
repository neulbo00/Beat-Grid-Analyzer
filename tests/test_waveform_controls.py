import unittest
import subprocess

from beatgrid.waveform_widget import (
    _amplitude_y, _format_waveform_error, _scrollbar_state,
)


class WaveformErrorFormattingTests(unittest.TestCase):
    def test_ffmpeg_error_shows_signed_windows_code_and_stderr(self):
        error = subprocess.CalledProcessError(
            4294967294,
            [r"C:\private\ffmpeg.exe", "-i", r"D:\private\video.mp4"],
            stderr="ffmpeg header\n[error] invalid media stream\n",
        )

        message = _format_waveform_error(error)

        self.assertIn("종료 코드 -2", message)
        self.assertIn("invalid media stream", message)
        self.assertNotIn("C:\\private", message)

    def test_non_subprocess_error_keeps_its_message(self):
        self.assertEqual(
            _format_waveform_error(RuntimeError("cache unavailable")),
            "cache unavailable",
        )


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
        self.assertEqual(_amplitude_y(0.5, 50, 40, 0.0, 1.0), 10)


class WaveformHorizontalScrollTests(unittest.TestCase):
    def test_fit_view_disables_horizontal_scroll(self):
        self.assertEqual(_scrollbar_state(120.0, 120.0, 0.0), (1000, 0, 0))

    def test_zoomed_view_uses_proportional_thumb_and_full_range(self):
        self.assertEqual(_scrollbar_state(120.0, 30.0, 45.0), (250, 750, 375))

    def test_scroll_position_is_clamped_to_both_ends(self):
        self.assertEqual(_scrollbar_state(120.0, 30.0, -5.0), (250, 750, 0))
        self.assertEqual(_scrollbar_state(120.0, 30.0, 200.0), (250, 750, 750))

    def test_zero_duration_has_safe_disabled_scroll_state(self):
        self.assertEqual(_scrollbar_state(0.0, 0.0, 0.0), (1000, 0, 0))

if __name__ == "__main__":
    unittest.main()
