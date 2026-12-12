from __future__ import annotations

import re
import tempfile
from bisect import bisect_right
from pathlib import Path

from PySide6.QtCore import QEvent, Qt, QUrl, QRectF
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPen
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer, QVideoFrame, QVideoSink
from PySide6.QtWidgets import (
    QDialog, QHBoxLayout, QLabel, QPushButton, QSlider, QStyle, QStyleOptionSlider,
    QVBoxLayout, QWidget,
)

from .analyzer import export_analysis, load_analysis_project
from .audio_volume import AudioVolumeDialog
from .lyrics import LYRIC_FONT_FAMILY, lyrics_file_paths
from .transport_shortcuts import handle_transport_shortcut
from .waveform import load_waveform_cache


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



def _waveform_column_range(bin_count: int, pixel_width: int, column: int) -> tuple[int, int]:
    """Map one visible pixel column to a non-empty range of waveform bins."""
    if bin_count <= 0 or pixel_width <= 0 or not 0 <= column < pixel_width:
        return (0, 0)
    start = (column * bin_count) // pixel_width
    end = ((column + 1) * bin_count) // pixel_width
    return start, max(start + 1, end)


class WaveformSeekSlider(QSlider):
    """Keep QSlider transport behavior while painting cached audio behind its handle."""

    def __init__(self, orientation=Qt.Horizontal, parent=None):
        super().__init__(orientation, parent)
        self._waveform_minimum = None
        self._waveform_maximum = None
        self._waveform_scale = 1.0
        self.setStyleSheet("""
            QSlider::groove:horizontal {
                height: 28px; background: #303a46; border: 1px solid #46515f;
                border-radius: 4px;
            }
            QSlider::sub-page:horizontal { background: transparent; }
            QSlider::add-page:horizontal { background: transparent; }
            QSlider::handle:horizontal {
                background: #e4edf7; width: 13px; margin: -3px 0;
                border: 1px solid #8fa6bd; border-radius: 6px;
            }
        """)

    def set_waveform_cache(self, cache: dict | None):
        self._waveform_minimum = None
        self._waveform_maximum = None
        self._waveform_scale = 1.0
        if cache is not None:
            minimum = cache.get("minimum")
            maximum = cache.get("maximum")
            if (
                minimum is not None and maximum is not None
                and len(minimum) > 0 and len(minimum) == len(maximum)
            ):
                self._waveform_minimum = minimum
                self._waveform_maximum = maximum
                self._waveform_scale = max(
                    float(max(abs(float(minimum.min())), abs(float(maximum.max())))),
                    1e-6,
                )
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        minimum = self._waveform_minimum
        maximum = self._waveform_maximum
        if minimum is None or maximum is None:
            return

        option = QStyleOptionSlider()
        self.initStyleOption(option)
        groove = self.style().subControlRect(
            QStyle.ComplexControl.CC_Slider,
            option,
            QStyle.SubControl.SC_SliderGroove,
            self,
        ).adjusted(5, 3, -5, -3)
        width = groove.width()
        if width <= 0 or groove.height() <= 4:
            return
        handle = self.style().subControlRect(
            QStyle.ComplexControl.CC_Slider,
            option,
            QStyle.SubControl.SC_SliderHandle,
            self,
        )

        painter = QPainter(self)
        painter.setClipRect(groove)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        painter.setPen(QPen(QColor(105, 194, 164, 210), 1))
        center = groove.center().y()
        amplitude = max(2, int(groove.height() * 0.43))
        scale = amplitude / self._waveform_scale
        bin_count = len(minimum)
        for column in range(width):
            x = groove.left() + column
            if handle.left() - 1 <= x <= handle.right() + 1:
                continue
            start, end = _waveform_column_range(bin_count, width, column)
            if start >= bin_count:
                break
            end = min(bin_count, end)
            low = min(float(value) for value in minimum[start:end])
            high = max(float(value) for value in maximum[start:end])
            y_top = int(round(center - high * scale))
            y_bottom = int(round(center - low * scale))
            painter.drawLine(x, y_top, x, y_bottom)
        painter.end()


class CompositeVideoWidget(QWidget):
    """Paint decoded video frames and subtitle graphics in one QWidget surface."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._frame: QVideoFrame | None = None
        self._lyric_text = ""
        self._beat_text = ""
        self._render_error = ""
        self.setMinimumSize(480, 270)
        self.setAutoFillBackground(False)

    def set_frame(self, frame: QVideoFrame):
        if frame is None or not frame.isValid():
            return
        self._frame = frame
        self._render_error = ""
        self.update()

    def set_overlay_texts(self, lyric_text: str, beat_text: str):
        lyric_text = lyric_text or ""
        beat_text = beat_text or ""
        if lyric_text == self._lyric_text and beat_text == self._beat_text:
            return
        self._lyric_text = lyric_text
        self._beat_text = beat_text
        self.update()

    @staticmethod
    def _video_rect(frame: QVideoFrame, bounds: QRectF) -> QRectF:
        size = frame.size()
        width = float(size.width())
        height = float(size.height())
        try:
            rotation = int(frame.rotation())
        except (TypeError, ValueError):
            rotation = 0
        if rotation % 180:
            width, height = height, width
        if width <= 0 or height <= 0 or bounds.width() <= 0 or bounds.height() <= 0:
            return QRectF(bounds)
        scale = min(bounds.width() / width, bounds.height() / height)
        draw_width = width * scale
        draw_height = height * scale
        return QRectF(
            bounds.x() + (bounds.width() - draw_width) / 2,
            bounds.y() + (bounds.height() - draw_height) / 2,
            draw_width,
            draw_height,
        )

    @staticmethod
    def _draw_caption(
        painter: QPainter,
        text: str,
        video_rect: QRectF,
        side: str,
        font_family: str,
        relative_size: float,
    ):
        if not text:
            return
        margin = max(12, int(video_rect.width() * 0.02))
        padding_x = max(9, int(video_rect.width() * 0.012))
        padding_y = max(6, int(video_rect.height() * 0.012))
        max_width = max(150, int(video_rect.width() * 0.46))
        font = QFont(font_family)
        font.setBold(True)
        font.setPixelSize(max(14, int(video_rect.height() * relative_size)))
        metrics = QFontMetrics(font)
        text_bounds = metrics.boundingRect(
            0, 0, max_width - padding_x * 2,
            max(40, int(video_rect.height() * 0.38)),
            Qt.TextWordWrap, text,
        )
        box_width = min(max_width, max(150, text_bounds.width() + padding_x * 2))
        box_height = max(metrics.height() + padding_y * 2, text_bounds.height() + padding_y * 2)
        box_height = min(box_height, int(video_rect.height() * 0.42))
        x = (
            video_rect.left() + margin
            if side == "left"
            else video_rect.right() - margin - box_width
        )
        y = video_rect.bottom() - margin - box_height
        box = QRectF(x, y, box_width, box_height)

        painter.setPen(QPen(QColor(255, 255, 255, 150), 1))
        painter.setBrush(QColor(0, 0, 0, 205))
        painter.drawRoundedRect(box, 5, 5)
        painter.setFont(font)
        painter.setPen(QColor(255, 255, 255))
        painter.drawText(
            box.adjusted(padding_x, padding_y, -padding_x, -padding_y),
            Qt.AlignLeft | Qt.AlignVCenter | Qt.TextWordWrap,
            text,
        )

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.fillRect(self.rect(), QColor("#000000"))

        frame = self._frame
        if frame is None or not frame.isValid():
            painter.setPen(QColor("#c7cbd1"))
            painter.drawText(self.rect(), Qt.AlignCenter, "영상 프레임을 기다리는 중...")
            return

        bounds = QRectF(self.rect())
        video_rect = self._video_rect(frame, bounds)
        try:
            options = QVideoFrame.PaintOptions()
            options.aspectRatioMode = Qt.IgnoreAspectRatio
            options.backgroundColor = QColor("#000000")
            frame.paint(painter, video_rect, options)
        except Exception as error:
            self._render_error = str(error)
            painter.setPen(QColor("#ffb4a9"))
            painter.drawText(
                self.rect().adjusted(20, 20, -20, -20),
                Qt.AlignCenter | Qt.TextWordWrap,
                f"영상 프레임 렌더링 실패\n{self._render_error}",
            )
            return

        # Video and both overlays are painted by this same QWidget/QPainter.
        # No child QLabel is stacked over a native QVideoWidget surface.
        self._draw_caption(
            painter, self._lyric_text, video_rect, "left",
            LYRIC_FONT_FAMILY, 0.035,
        )
        self._draw_caption(
            painter, self._beat_text, video_rect, "right",
            "Arial", 0.030,
        )


class PreviewDialog(QDialog):
    """Play source video with beat and lyric graphics composited into each frame."""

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
            int(output_settings.get("group_beats", 4)),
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
        self.video_widget = CompositeVideoWidget()
        self.video_widget.setFocusPolicy(Qt.StrongFocus)
        root.addWidget(self.video_widget, 1)

        controls = QHBoxLayout()
        self.play_button = QPushButton()
        self.play_button.setToolTip("재생")
        self.play_button.setAccessibleName("재생")
        self.seek_slider = WaveformSeekSlider(Qt.Horizontal)
        self.seek_slider.setRange(0, 0)
        # Reuse only a valid existing cache. Preview must never trigger audio decoding.
        try:
            self.seek_slider.set_waveform_cache(load_waveform_cache(self.video_path))
        except Exception:
            self.seek_slider.set_waveform_cache(None)
        self.time_label = QLabel("00:00:00.000 / 00:00:00.000")
        self.time_label.setMinimumWidth(205)
        controls.addWidget(self.play_button)
        self.volume_button = QPushButton()
        self.volume_button.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_MediaVolume))
        self.volume_button.setToolTip("미리보기 영상의 재생 음량을 조절합니다.")
        self.volume_button.setAccessibleName("오디오 볼륨")
        controls.addWidget(self.volume_button)
        controls.addWidget(self.seek_slider, 1)
        controls.addWidget(self.time_label)
        root.addLayout(controls)

        self.status_label = QLabel(
            f"프레임 합성 미리보기 · 박자 큐 {len(self._beat_cues)}개 · 왼쪽 하단: 가사 · 오른쪽 하단: 박자"
        )
        if warning:
            self.status_label.setText(
                f"프로젝트 주의: {warning} · 박자 큐 {len(self._beat_cues)}개"
            )
        if not self._beat_cues:
            self.status_label.setText(
                "주의: 박자 SRT 큐가 없습니다. 분석 프로젝트의 첫 박/출력 상태를 확인하세요."
            )
        root.addWidget(self.status_label)

        self.audio_output = QAudioOutput(self)
        self.audio_volume_dialog = AudioVolumeDialog(self.audio_output, self)
        self.player = QMediaPlayer(self)
        self.player.setAudioOutput(self.audio_output)
        self.video_sink = QVideoSink(self.player)
        self.video_sink.videoFrameChanged.connect(self.video_widget.set_frame)
        self.player.setVideoSink(self.video_sink)
        self.player.setSource(QUrl.fromLocalFile(str(self.video_path)))

        self.play_button.clicked.connect(self.toggle_playback)
        self.volume_button.clicked.connect(self.open_audio_volume)
        self.player.playbackStateChanged.connect(self.update_play_button)
        self.player.positionChanged.connect(self.update_position)
        self.player.durationChanged.connect(self.update_duration)
        self.player.errorOccurred.connect(self.player_error)
        self.seek_slider.sliderPressed.connect(self.begin_seek)
        self.seek_slider.sliderReleased.connect(self.finish_seek)
        self.seek_slider.valueChanged.connect(self.seek_from_slider)

        # Keep keyboard transport scoped to video controls, not global dialog shortcuts.
        for widget in (self.video_widget, self.play_button, self.seek_slider, self.time_label, self.status_label):
            widget.installEventFilter(self)

        self.update_position(self.player.position())
        self.player.play()

    def eventFilter(self, watched, event):
        if event.type() == QEvent.KeyPress and handle_transport_shortcut(
            event.key(), event.modifiers(), self.player, self.toggle_playback
        ):
            return True
        return super().eventFilter(watched, event)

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
        if beat_text != self._last_beat or lyric_text != self._last_lyric:
            self.video_widget.set_overlay_texts(lyric_text, beat_text)
            self._last_beat = beat_text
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

    def open_audio_volume(self):
        self.audio_volume_dialog.show()
        self.audio_volume_dialog.raise_()
        self.audio_volume_dialog.activateWindow()

    def update_play_button(self, state):
        playing = state == QMediaPlayer.PlaybackState.PlayingState
        icon = QStyle.StandardPixmap.SP_MediaPause if playing else QStyle.StandardPixmap.SP_MediaPlay
        label = "일시정지" if playing else "재생"
        self.play_button.setText("")
        self.play_button.setIcon(self.style().standardIcon(icon))
        self.play_button.setToolTip(label)
        self.play_button.setAccessibleName(label)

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
