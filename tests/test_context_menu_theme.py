"""Regression checks for the lyric editor context menu theme."""

import unittest

from beatgrid.theme import CONTEXT_MENU_STYLESHEET


class ContextMenuThemeTests(unittest.TestCase):
    def test_menu_and_items_use_the_application_dark_palette(self):
        self.assertIn("QMenu {", CONTEXT_MENU_STYLESHEET)
        self.assertIn("QMenu::item {", CONTEXT_MENU_STYLESHEET)
        self.assertIn("background-color: #20242b", CONTEXT_MENU_STYLESHEET)
        self.assertIn("color: #f4f6fb", CONTEXT_MENU_STYLESHEET)
        self.assertIn("border: 1px solid #536174", CONTEXT_MENU_STYLESHEET)

    def test_selected_and_disabled_items_have_explicit_colors(self):
        self.assertIn("QMenu::item:selected", CONTEXT_MENU_STYLESHEET)
        self.assertIn("background-color: #34577d", CONTEXT_MENU_STYLESHEET)
        self.assertIn("QMenu::item:disabled", CONTEXT_MENU_STYLESHEET)
        self.assertIn("color: #858d99", CONTEXT_MENU_STYLESHEET)

    def test_separator_is_styled(self):
        self.assertIn("QMenu::separator", CONTEXT_MENU_STYLESHEET)
        self.assertIn("background-color: #46515f", CONTEXT_MENU_STYLESHEET)


if __name__ == "__main__":
    unittest.main()
