"""Regression checks for cancellable FFmpeg execution."""

import unittest
from pathlib import Path

from beatgrid.burn_control import BurnCancelled


class BurnCancellationContractTests(unittest.TestCase):
    def test_cancel_is_a_distinct_exception_from_encoding_failure(self):
        error = BurnCancelled("stopped")
        self.assertIsInstance(error, Exception)
        self.assertNotIsInstance(error, RuntimeError)

    def test_burner_has_controlled_primary_and_fallback_invocations(self):
        source = Path(__file__).parents[1] / "beatgrid" / "subtitle_burner.py"
        text = source.read_text(encoding="utf-8")
        self.assertGreaterEqual(text.count("progress, control"), 2)
        self.assertIn("raise BurnCancelled", text)
        self.assertIn("if control is not None and control.stop_requested:", text)
        self.assertLess(
            text.index("if control is not None and control.stop_requested:\\n            raise BurnCancelled"),
            text.index("os.replace(temporary_path, final_path)"),
        )


if __name__ == "__main__":
    unittest.main()
