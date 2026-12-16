"""Transport shortcut tests.

Written as unittest cases so the project's usual
``python -m unittest discover -s tests`` run includes them; the previous
pytest-style functions were silently skipped by unittest discovery.
"""

import unittest

from PySide6.QtCore import Qt

from beatgrid.transport_shortcuts import handle_transport_shortcut


class FakePlayer:
    def __init__(self, position=5000, duration=10000):
        self.current = position
        self.total = duration
        self.set_calls = []

    def position(self):
        return self.current

    def duration(self):
        return self.total

    def setPosition(self, value):
        self.set_calls.append(value)
        self.current = value


class TransportShortcutTests(unittest.TestCase):
    def test_space_toggles_playback_once(self):
        player = FakePlayer()
        calls = []
        handled = handle_transport_shortcut(
            Qt.Key_Space, Qt.NoModifier, player, lambda: calls.append("toggle")
        )
        self.assertTrue(handled)
        self.assertEqual(calls, ["toggle"])
        self.assertEqual(player.set_calls, [])

    def test_left_and_right_seek_one_second(self):
        player = FakePlayer()
        self.assertTrue(
            handle_transport_shortcut(Qt.Key_Left, Qt.NoModifier, player, lambda: None)
        )
        self.assertEqual(player.set_calls[-1], 4000)
        self.assertTrue(
            handle_transport_shortcut(Qt.Key_Right, Qt.NoModifier, player, lambda: None)
        )
        self.assertEqual(player.set_calls[-1], 5000)

    def test_shift_arrow_seeks_half_second(self):
        player = FakePlayer()
        self.assertTrue(
            handle_transport_shortcut(
                Qt.Key_Right, Qt.ShiftModifier, player, lambda: None
            )
        )
        self.assertEqual(player.set_calls, [5500])

    def test_seek_is_clamped_to_media_boundaries(self):
        player = FakePlayer(position=250, duration=10000)
        handle_transport_shortcut(Qt.Key_Left, Qt.NoModifier, player, lambda: None)
        self.assertEqual(player.set_calls[-1], 0)

        player = FakePlayer(position=9750, duration=10000)
        handle_transport_shortcut(Qt.Key_Right, Qt.NoModifier, player, lambda: None)
        self.assertEqual(player.set_calls[-1], 10000)

    def test_unknown_and_control_modified_keys_are_not_consumed(self):
        player = FakePlayer()
        self.assertFalse(
            handle_transport_shortcut(Qt.Key_I, Qt.NoModifier, player, lambda: None)
        )
        self.assertFalse(
            handle_transport_shortcut(
                Qt.Key_Left, Qt.ControlModifier, player, lambda: None
            )
        )
        self.assertFalse(
            handle_transport_shortcut(
                Qt.Key_Right, Qt.AltModifier, player, lambda: None
            )
        )
        self.assertEqual(player.set_calls, [])


if __name__ == "__main__":
    unittest.main()
