import unittest
from pathlib import Path
from beatgrid.startup import resolve_log_directory

class StartupLoggingTests(unittest.TestCase):
    def test_uses_local_app_data_when_available(self):
        result = resolve_log_directory({"LOCALAPPDATA": r"C:\Users\Example\AppData\Local"})
        self.assertEqual(result, Path(r"C:\Users\Example\AppData\Local") / "BeatGridAnalyzer" / "logs")

    def test_falls_back_to_home_when_local_app_data_is_missing(self):
        result = resolve_log_directory({}, Path("/home/example"))
        self.assertEqual(result, Path("/home/example") / "AppData" / "Local" / "BeatGridAnalyzer" / "logs")

if __name__ == "__main__":
    unittest.main()
