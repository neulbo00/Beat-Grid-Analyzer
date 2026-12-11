"""Reusable non-modal audio volume controls for video dialogs."""

from PySide6.QtCore import Qt
from PySide6.QtMultimedia import QAudioOutput
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QPushButton, QSlider, QVBoxLayout


def volume_fraction(percent: int) -> float:
    """Convert a displayed percentage to Qt's 0.0-1.0 audio volume range."""
    return max(0, min(100, int(percent))) / 100.0


class AudioVolumeDialog(QDialog):
    """Adjust one video's QAudioOutput while its video dialog remains usable."""

    def __init__(self, audio_output: QAudioOutput, parent=None):
        super().__init__(parent, Qt.Tool)
        self.audio_output = audio_output
        self.setWindowTitle("오디오 볼륨 조절")
        self.setModal(False)
        self.setFixedWidth(340)
        self.setStyleSheet("""
            QDialog, QWidget { background: #20242b; color: #f0f2f6; font-size: 10pt; }
            QLabel { background: transparent; }
            QPushButton {
                background: #344256; color: #ffffff; border: 1px solid #60738b;
                border-radius: 5px; padding: 6px 12px;
            }
            QSlider::groove:horizontal { height: 6px; background: #46515f; border-radius: 3px; }
            QSlider::sub-page:horizontal { background: #6d9bc8; border-radius: 3px; }
            QSlider::handle:horizontal {
                background: #e4edf7; width: 13px; margin: -5px 0; border-radius: 6px;
            }
        """)

        self.volume_label = QLabel()
        self.volume_slider = QSlider(Qt.Horizontal)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setSingleStep(1)
        self.volume_slider.setPageStep(10)
        self.volume_slider.setValue(round(audio_output.volume() * 100))
        self.volume_slider.valueChanged.connect(self.set_volume)

        row = QHBoxLayout()
        row.addWidget(QLabel("음량"))
        row.addWidget(self.volume_slider, 1)
        row.addWidget(self.volume_label)
        close_button = QPushButton("닫기")
        close_button.clicked.connect(self.hide)

        root = QVBoxLayout(self)
        root.addLayout(row)
        root.addWidget(close_button, 0, Qt.AlignRight)
        self.set_volume(self.volume_slider.value())

    def set_volume(self, percent: int):
        self.audio_output.setVolume(volume_fraction(percent))
        self.volume_label.setText(f"{percent}%")

