from __future__ import annotations

import re
import tempfile
from bisect import bisect_right
from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtMultimediaWidgets import QVideoWidget
from PySide6.QtWidgets import (
    QDialog, QHBoxLayout, QLabel, QPushButton,
    QSlider, QVBoxLayout, QWidget,
)

from .analyzer import export_analysis, load_analysis_project
from .lyrics import LYRIC_FONT_FAMILY, lyrics_file_paths


class OverlayVideoWidget(QVideoWidget):
    """Video surface that keeps child overlay widgets above the native video surface."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._overlay = None

    def set_overlay(self, overlay: QWidget):
        self._overlay = overlay
        overlay.setParent(self)
        overlay.setGeometry(self.rect())
        overlay.raise_()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self._overlay is not None:
            self._overlay.setGeometry(self.rect())
            self._overlay.raise_()


_TIME = re.compile(r"^(\d{2}):(\d{2}):(\d{2}),(\d{3})$")


def _time_ms(value: str) -> int:
    match = _TIME.match(value.strip())
    if not match:
        raise ValueError(f"SRT 시간 형식이 올바르지 않습니다: {value}")
    hours, minutes, seconds, milliseconds = map(int, match.groups())
    if minutes > 59 or seconds > 59:
        raise ValueError(f"SRT 시간 범위가 올바르지 않습니다: {value}")
    return ((hours * 60 + minutes) * 60 + seconds) * 1000 + milliseconds


def parse_srt(path: str | Path) -> list[tuple[int, int, str]]:
    """Read SRT cues as media-relative millisecond intervals."""
    source = Path(path)
    if not source.is_file():
        return []
    raw = source.read_text(encoding="utf-8-sig")
    lines = raw.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    cues: list[tuple[int, int, str]] = []
    index = 0
    while index < len(lines):
        if not lines[index].strip():
            index += 1
            continue
        if lines[index].strip().isdigit():
            index += 1
        if index >= len(lines) or "-->" not in lines[index]:
            index += 1
            continue
        start_text, end_text = lines[index].split("-->", 1)
        start = _time_ms(start_text)
        end = _time_ms(end_text)
        index += 1
        body = []
        while index < len(lines) and lines[index].strip():
            body.append(lines[index].strip())
            index += 1
        text = "\n".join(body).strip()
        if end > start and text:
            cues.append((start, end, text))
    cues.sort(key=lambda item: (item[0], item[1]))
    return cues


def _format_time(milliseconds: int) -> str:
    total_seconds, ms = divmod(max(0, milliseconds), 1000)
    minutes, seconds = divmod(total_seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}.{ms:03d}"


class PreviewDialog(QDialog):
    """Play the original video with beat and lyric overlays for timing review."""

    def __init__(self, video_path: str | Path, project_path: str | Path, parent=None):
        super().__init__(parent)
        self.video_path = Path(video_path).expanduser().resolve()
        self.project_path = Path(project_path).expanduser().resolve()
        self._temporary = tempfile.TemporaryDirectory(prefix="bga_preview_")
        self._beat_cues: list[tuple[int, int, str]] = []
        self._lyric_cues: list[tuple[int, int, str]] = []
        self._beat_starts: list[int] = []
        self._lyric_starts: list[int] = []
        self._last_beat = None
        self._last_lyric = None
        self._seeking = False

        self.setWindowTitle(f"미리보기 | {self.video_path.name}")
        self.resize(1100, 700)
        self.setMinimumSize(800, 520)
        self.setStyleSheet("""
            QDialog, QWidget { background-color: #20242b; color: #f0f2f6; font-size: 10pt; }
            QLabel { color: #f0f2f6; background: transparent; }
            QPushButton {
                background-color: #344256; color: #ffffff;
                border: 1px solid #60738b; border-radius: 5px; padding: 7px 12px;
            }
            QPushButton:hover { background-color: #40536c; }
            QSlider::groove:horizontal { height: 6px; background: #46515f; border-radius: 3px; }
            QSlider::sub-page:horizontal { background: #6d9bc8; border-radius: 3px; }
            QSlider::handle:horizontal {
                background: #e4edf7; width: 13px; margin: -5px 0; border-radius: 6px;
            }
        """)

        analysis, output_settings, warning = load_analysis_project(self.project_path)
        if analysis.path.resolve() != self.video_path:
            raise ValueError("선택한 동영상과 분석 프로젝트의 원본 경로가 일치하지 않습니다.")

        generated = export_analysis(
            analysis,
            self._temporary.name,
            int(output_settings.get("beats_per_line", 8)),
            "media",
        )
        beat_srt = next(
            (item for item in generated if item.name.endswith("_보컬마커.srt")),
            None,
        )
        if beat_srt is not None:
            self._beat_cues = parse_srt(beat_srt)
        lyric_srt = lyrics_file_paths(self.project_path)["srt"]
        self._lyric_cues = parse_srt(lyric_srt)
        self._beat_starts = [cue[0] for cue in self._beat_cues]
        self._lyric_starts = [cue[0] for cue in self._lyric_cues]

        root = QVBoxLayout(self)
        self.video_widget = OverlayVideoWidget()
        self.video_widget.setAspectRatioMode(Qt.KeepAspectRatio)
        self.overlay = QWidget()
        self.overlay.setAttribute(Qt.WA_StyledBackground, False)
        self.overlay.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.overlay.setStyleSheet("background: transparent;")
        overlay_layout = QVBoxLayout(self.overlay)
        overlay_layout.setContentsMargins(40, 0, 40, 30)
        overlay_layout.addStretch(1)
        bottom_row = QHBoxLayout()
        bottom_row.setSpacing(20)
        self.lyric_label = QLabel("")
        self.lyric_label.setAlignment(Qt.AlignLeft | Qt.AlignBottom)
        self.lyric_label.setTextFormat(Qt.PlainText)
        self.lyric_label.setWordWrap(True)
        self.lyric_label.setStyleSheet(
            "QLabel { color: #ffffff; background-color: rgba(0, 0, 0, 190); "
            "border: 1px solid rgba(255,255,255,110); border-radius: 5px; "
            f'padding: 6px 10px; font-family: "{LYRIC_FONT_FAMILY}"; font-size: 20px; font-weight: 700; }}'
        )
        self.beat_label = QLabel("")
        self.beat_label.setAlignment(Qt.AlignRight | Qt.AlignBottom)
        self.beat_label.setTextFormat(Qt.PlainText)
        self.beat_label.setWordWrap(True)
        self.beat_label.setStyleSheet(
            "QLabel { color: #ffffff; background-color: rgba(0, 0, 0, 205); "
            "border: 1px solid rgba(255,255,255,125); border-radius: 5px; "
            "padding: 6px 10px; font-size: 17px; font-weight: 700; }"
        )
        bottom_row.addWidget(self.lyric_label, 1, Qt.AlignLeft | Qt.AlignBottom)
        bottom_row.addWidget(self.beat_label, 1, Qt.AlignRight | Qt.AlignBottom)
        overlay_layout.addLayout(bottom_row)

        self.video_widget.set_overlay(self.overlay)
        root.addWidget(self.video_widget, 1)

        controls = QHBoxLayout()
        self.play_button = QPushButton("재생")
        self.seek_slider = QSlider(Qt.Horizontal)
        self.seek_slider.setRange(0, 0)
        self.time_label = QLabel("00:00:00.000 / 00:00:00.000")
        self.time_label.setMinimumWidth(205)
        controls.addWidget(self.play_button)
        controls.addWidget(self.seek_slider, 1)
        controls.addWidget(self.time_label)
        root.addLayout(controls)

        self.status_label = QLabel(
            "원본 영상 미리보기 · 왼쪽 하단: 가사 · 오른쪽 하단: 박자 표시"
        )
        if warning:
            self.status_label.setText(f"프로젝트 주의: {warning}")
        root.addWidget(self.status_label)

        self.audio_output = QAudioOutput(self)
        self.player = QMediaPlayer(self)
        self.player.setAudioOutput(self.audio_output)
        self.player.setVideoOutput(self.video_widget)
        self.player.setSource(QUrl.fromLocalFile(str(self.video_path)))

        self.play_button.clicked.connect(self.toggle_playback)
        self.player.playbackStateChanged.connect(self.update_play_button)
        self.player.positionChanged.connect(self.update_position)
        self.player.durationChanged.connect(self.update_duration)
        self.player.errorOccurred.connect(self.player_error)
        self.seek_slider.sliderPressed.connect(self.begin_seek)
        self.seek_slider.sliderReleased.connect(self.finish_seek)
        self.seek_slider.valueChanged.connect(self.seek_from_slider)

        self.player.play()

    def _active_text(self, cues, starts, position):
        cue_index = bisect_right(starts, position) - 1
        if cue_index < 0:
            return ""
        start, end, text = cues[cue_index]
        return text if start <= position < end else ""

    def update_position(self, position: int):
        if not self._seeking:
            self.seek_slider.setValue(position)
        beat_text = self._active_text(self._beat_cues, self._beat_starts, position)
        lyric_text = self._active_text(self._lyric_cues, self._lyric_starts, position)
        if beat_text != self._last_beat:
            self.beat_label.setText(beat_text)
            self._last_beat = beat_text
        if lyric_text != self._last_lyric:
            self.lyric_label.setText(lyric_text)
            self._last_lyric = lyric_text
        self.time_label.setText(
            f"{_format_time(position)} / {_format_time(self.player.duration())}"
        )

    def update_duration(self, duration: int):
        self.seek_slider.setRange(0, max(0, duration))
        self.update_position(self.player.position())

    def toggle_playback(self):
        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.player.pause()
        else:
            self.player.play()

    def update_play_button(self, state):
        self.play_button.setText(
            "일시정지" if state == QMediaPlayer.PlaybackState.PlayingState else "재생"
        )

    def begin_seek(self):
        self._seeking = True

    def finish_seek(self):
        self.player.setPosition(self.seek_slider.value())
        self._seeking = False

    def seek_from_slider(self, value: int):
        if self._seeking:
            self.time_label.setText(
                f"{_format_time(value)} / {_format_time(self.player.duration())}"
            )

    def player_error(self, error, message):
        if error != QMediaPlayer.Error.NoError:
            self.status_label.setText(f"영상 재생 오류: {message}")

    def closeEvent(self, event):
        self.player.stop()
        self._temporary.cleanup()
        super().closeEvent(event)
