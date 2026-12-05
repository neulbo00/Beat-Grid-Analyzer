from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtMultimedia import QMediaPlayer


def handle_transport_shortcut(
    key: int,
    modifiers: Qt.KeyboardModifiers,
    player: QMediaPlayer,
    toggle_playback: Callable[[], None],
) -> bool:
    """Handle shared video transport keys; return True when consumed."""
    blocked = Qt.ControlModifier | Qt.AltModifier | Qt.MetaModifier
    if modifiers & blocked:
        return False

    if key == Qt.Key_Space:
        toggle_playback()
        return True

    if key not in (Qt.Key_Left, Qt.Key_Right):
        return False

    step_ms = 500 if modifiers & Qt.ShiftModifier else 1000
    direction = -1 if key == Qt.Key_Left else 1
    target = max(0, int(player.position()) + direction * step_ms)
    duration = int(player.duration())
    if duration > 0:
        target = min(duration, target)
    player.setPosition(target)
    return True
