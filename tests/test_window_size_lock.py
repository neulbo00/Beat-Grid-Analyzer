"""Regression checks for the analyzer window size lock.

beta.41 capped the unlocked window's maximum size at its startup size, so
the window could only shrink and each smaller size became the next cap.
These source checks pin the unlocked state to "no maximum" without
instantiating the main window (which would read/write user settings).
"""

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class WindowSizeLockTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = (ROOT / "beatgrid" / "gui.py").read_text(encoding="utf-8")

    def test_unlocked_window_has_no_maximum_size_cap(self):
        self.assertNotIn("self.setMaximumSize(self.size())", self.source)
        self.assertIn("self.setMaximumSize(16777215, 16777215)", self.source)

    def test_lock_fixes_current_size(self):
        self.assertIn("self.setFixedSize(self.size())", self.source)

    def test_restored_lock_state_is_applied_at_startup(self):
        self.assertIn(
            "self._set_window_size_locked(self.window_size_lock_btn.isChecked())",
            self.source,
        )


if __name__ == "__main__":
    unittest.main()
