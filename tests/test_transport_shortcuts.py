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


def test_space_toggles_playback_once():
    player = FakePlayer()
    calls = []
    handled = handle_transport_shortcut(
        Qt.Key_Space, Qt.NoModifier, player, lambda: calls.append("toggle")
    )
    assert handled is True
    assert calls == ["toggle"]
    assert player.set_calls == []


def test_left_and_right_seek_one_second():
    player = FakePlayer()
    assert handle_transport_shortcut(Qt.Key_Left, Qt.NoModifier, player, lambda: None)
    assert player.set_calls[-1] == 4000
    assert handle_transport_shortcut(Qt.Key_Right, Qt.NoModifier, player, lambda: None)
    assert player.set_calls[-1] == 5000


def test_shift_arrow_seeks_half_second():
    player = FakePlayer()
    assert handle_transport_shortcut(
        Qt.Key_Right, Qt.ShiftModifier, player, lambda: None
    )
    assert player.set_calls == [5500]


def test_seek_is_clamped_to_media_boundaries():
    player = FakePlayer(position=250, duration=10000)
    handle_transport_shortcut(Qt.Key_Left, Qt.NoModifier, player, lambda: None)
    assert player.set_calls[-1] == 0

    player = FakePlayer(position=9750, duration=10000)
    handle_transport_shortcut(Qt.Key_Right, Qt.NoModifier, player, lambda: None)
    assert player.set_calls[-1] == 10000


def test_unknown_and_control_modified_keys_are_not_consumed():
    player = FakePlayer()
    assert not handle_transport_shortcut(Qt.Key_I, Qt.NoModifier, player, lambda: None)
    assert not handle_transport_shortcut(
        Qt.Key_Left, Qt.ControlModifier, player, lambda: None
    )
    assert not handle_transport_shortcut(
        Qt.Key_Right, Qt.AltModifier, player, lambda: None
    )
    assert player.set_calls == []
