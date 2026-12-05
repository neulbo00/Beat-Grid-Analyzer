import unittest
from pathlib import Path

from beatgrid.process_utils import no_console_kwargs


class NoConsoleProcessTests(unittest.TestCase):
    def test_no_console_options_are_platform_appropriate(self):
        options = no_console_kwargs()
        self.assertIsInstance(options, dict)
        if __import__("os").name == "nt":
            import subprocess
            self.assertEqual(
                options["creationflags"],
                getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000),
            )
        else:
            self.assertEqual(options, {})

    def test_all_media_subprocess_calls_use_shared_options(self):
        root = Path(__file__).resolve().parents[1]
        analyzer = (root / "beatgrid" / "analyzer.py").read_text(encoding="utf-8")
        burner = (root / "beatgrid" / "subtitle_burner.py").read_text(encoding="utf-8")

        self.assertEqual(analyzer.count("**no_console_kwargs()"), 2)
        self.assertEqual(burner.count("**no_console_kwargs()"), 3)


if __name__ == "__main__":
    unittest.main()
