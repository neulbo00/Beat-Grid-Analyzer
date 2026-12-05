from pathlib import Path
import unittest


class WindowsLauncherSourceTests(unittest.TestCase):
    def test_vbs_source_is_ascii_and_uses_short_lines(self):
        path = Path(__file__).resolve().parents[1] / "run_windows.vbs"
        source = path.read_text(encoding="ascii")
        lines = source.splitlines()

        self.assertTrue(lines)
        self.assertLessEqual(max(map(len, lines)), 120)
        self.assertTrue(all(line.isascii() for line in lines))
        self.assertFalse(any(line.rstrip().endswith("_") for line in lines))

    def test_vbs_keeps_hidden_waiting_bat_launch(self):
        path = Path(__file__).resolve().parents[1] / "run_windows.vbs"
        source = path.read_text(encoding="ascii")

        self.assertIn('processEnv("BGA_HIDDEN_LAUNCH") = "1"', source)
        self.assertIn("shell.Run(command, 0, True)", source)
        self.assertIn('scriptDir & "\\run_windows.bat"', source)
        self.assertIn("WScript.Quit exitCode", source)


if __name__ == "__main__":
    unittest.main()
