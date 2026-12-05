"""Regression checks for the burn progress dialog's readable theme."""

import unittest

from beatgrid.theme import BURN_DIALOG_STYLESHEET


def _rgb(hex_color):
    value = hex_color.lstrip("#")
    return tuple(int(value[index:index + 2], 16) / 255 for index in (0, 2, 4))


def _luminance(rgb):
    channels = [
        channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4
        for channel in rgb
    ]
    return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]


class BurnDialogThemeTests(unittest.TestCase):
    def test_dialog_uses_dark_surface_and_light_text(self):
        self.assertIn("QDialog, QWidget", BURN_DIALOG_STYLESHEET)
        self.assertIn("#20242b", BURN_DIALOG_STYLESHEET)
        self.assertIn("#e8eaf0", BURN_DIALOG_STYLESHEET)
        self.assertIn("#15191f", BURN_DIALOG_STYLESHEET)
        self.assertIn("#f4f6fb", BURN_DIALOG_STYLESHEET)

    def test_primary_text_contrast_is_high(self):
        foreground = _luminance(_rgb("#f4f6fb"))
        for background, minimum_ratio in (
            ("#15191f", 10.0),
            ("#20242b", 10.0),
            ("#34577d", 4.5),
        ):
            luminance = _luminance(_rgb(background))
            lighter, darker = max(foreground, luminance), min(foreground, luminance)
            ratio = (lighter + 0.05) / (darker + 0.05)
            self.assertGreaterEqual(ratio, minimum_ratio)

    def test_progress_and_list_controls_have_explicit_styles(self):
        for selector in ("QAbstractScrollArea::viewport", "QListWidget::viewport", "QTextEdit::viewport", "QListWidget::item", "QListWidget", "QTextEdit", "QProgressBar", "QProgressBar::chunk", "QPushButton"):
            self.assertIn(selector, BURN_DIALOG_STYLESHEET)


if __name__ == "__main__":
    unittest.main()
