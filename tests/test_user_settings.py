import tempfile
import unittest
from pathlib import Path

from PySide6.QtCore import QSettings

from beatgrid.user_settings import (
    DEFAULT_USER_SETTINGS,
    load_user_settings,
    normalize_user_settings,
    save_user_settings,
)


class UserSettingsTests(unittest.TestCase):
    def test_defaults_are_stable_and_independent(self):
        result = normalize_user_settings(None)
        self.assertEqual(result["beats_per_line"], 8)
        self.assertEqual(result["group_beats"], 4)
        self.assertEqual(result["tc_fallback_mode"], "DF")
        self.assertEqual(result["waveform_gain"], 1.0)
        self.assertEqual(result["offset"], -1.0)
        self.assertEqual(DEFAULT_USER_SETTINGS["sensitivity"], 0.85)

    def test_round_trip_persists_user_environment(self):
        with tempfile.TemporaryDirectory() as temporary:
            store = QSettings(
                str(Path(temporary) / "settings.ini"),
                QSettings.Format.IniFormat,
            )
            values = dict(DEFAULT_USER_SETTINGS)
            values.update(beats_per_line=4, group_beats=2, waveform_gain=1.75)
            saved = save_user_settings(values, store)
            store.sync()
            loaded = load_user_settings(store)
            self.assertEqual(loaded, saved)
            self.assertEqual(loaded["beats_per_line"], 4)
            self.assertEqual(loaded["group_beats"], 2)
            self.assertEqual(loaded["waveform_gain"], 1.75)

    def test_invalid_values_fall_back_per_field(self):
        result = normalize_user_settings({
            "beats_per_line": 99,
            "group_beats": 3,
            "sensitivity": "broken",
            "tc_fallback_mode": "invalid",
            "waveform_gain": 99,
            "offset": -2,
        })
        self.assertEqual(result["beats_per_line"], 8)
        self.assertEqual(result["group_beats"], 4)
        self.assertEqual(result["sensitivity"], 0.85)
        self.assertEqual(result["tc_fallback_mode"], "DF")
        self.assertEqual(result["waveform_gain"], 1.0)
        self.assertEqual(result["offset"], -1.0)

    def test_bool_is_not_accepted_as_integer_beat_count(self):
        result = normalize_user_settings({"beats_per_line": True})
        self.assertEqual(result["beats_per_line"], 8)


if __name__ == "__main__":
    unittest.main()
