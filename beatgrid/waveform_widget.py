from __future__ import annotations

import subprocess
from bisect import bisect_left
from pathlib import Path

import numpy as np
from PySide6.QtCore import QPointF, Qt, QThread, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollBar,
    QDoubleSpinBox,
    QVBoxLayout,
    QWidget,
)

from .analyzer import _load_audio
from .waveform import load_waveform_cache, save_waveform_cache


def _format_waveform_error(error: Exception) -> str:
    """Show FFmpeg's useful diagnostic without dumping its long command line."""
    if not isinstance(error, subprocess.CalledProcessError):
        return str(error)

    return_code = int(error.returncode)
    if 0x80000000 <= return_code <= 0xFFFFFFFF:
        return_code -= 0x100000000
    message = f"FFmpeg 오디오 추출 실패 (종료 코드 {return_code})"

    details = error.stderr
    if isinstance(details, bytes):
        details = details.decode("utf-8", errors="replace")
    if details:
        lines = [line.strip() for line in str(details).splitlines() if line.strip()]
        if lines:
            message += "\n" + "\n".join(lines[-8:])
    return message


def _time_label(seconds: float) -> str:
    value = max(0, int(seconds))
    hours, remainder = divmod(value, 3600)
    minutes, secs = divmod(remainder, 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}" if hours else f"{minutes:02d}:{secs:02d}"

def _scrollbar_state(duration: float, view_span: float, view_start: float) -> tuple[int, int, int]:
    total = max(0.0, float(duration))
    span = min(max(float(view_span), 0.0), total) if total else 0.0
    max_start = max(0.0, total - span)
    page_step = (
        min(1000, max(1, int(round(1000 * span / total))))
        if total > 0 else 1000
    )
    scroll_max = max(0, 1000 - page_step)
    value = (
        int(round(scroll_max * min(max(float(view_start), 0.0), max_start) / max_start))
        if max_start > 0 and scroll_max > 0 else 0
    )
    return page_step, scroll_max, value


def _amplitude_y(value: float, baseline: int, amplitude_height: int,
                 amplitude_scale: float, gain: float) -> int:
    scale = max(float(amplitude_scale), 1e-6)
    normalized = max(-1.0, min(1.0, float(value) / scale * float(gain)))
    return baseline - int(round(normalized * amplitude_height))


class WaveformCacheWorker(QThread):
    completed = Signal(str, object, str)

    def __init__(self, media_path: str, parent=None):
        super().__init__(parent)
        self.media_path = str(Path(media_path))

    def run(self):
        temporary_path = None
        try:
            cache = load_waveform_cache(self.media_path)
            if cache is None:
                samples, sample_rate, temporary_path = _load_audio(
                    Path(self.media_path)
                )
                save_waveform_cache(
                    self.media_path, samples, sample_rate
                )
                cache = load_waveform_cache(self.media_path)
            if cache is None:
                raise RuntimeError("파형 캐시를 생성하거나 읽지 못했습니다.")
            self.completed.emit(self.media_path, cache, "")
        except Exception as error:
            self.completed.emit(
                self.media_path, None, _format_waveform_error(error)
            )
        finally:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)


class WaveformCanvas(QWidget):
    beat_selected = Signal(int)
    cursor_changed = Signal(float)
    view_changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.minimum = None
        self.maximum = None
        self.bin_duration = 0.01
        self.duration = 0.0
        self.beat_times: list[float] = []
        self.first_beat_index = 0
        self.extra_first_beat_indices: set[int] = set()
        self.selected_beat_index = None
        self.recommended_beat_index: int | None = None
        self.segment_markers: list[tuple[float, str]] = []
        self.cursor_seconds = 0.0
        self.view_start = 0.0
        self.view_span = 1.0
        self.amplitude_scale = 1.0
        self.amplitude_gain = 1.0
        self._press_position: QPointF | None = None
        self._press_view_start = 0.0
        self._dragging = False
        self._drag_threshold = 6.0
        self.setMinimumHeight(105)
        self.setMouseTracking(True)

    def set_waveform(self, cache: dict | None):
        if cache is None:
            self.minimum = None
            self.maximum = None
            self.duration = 0.0
            self.update()
            return
        self.minimum = np.asarray(cache["minimum"], dtype=np.float32)
        self.maximum = np.asarray(cache["maximum"], dtype=np.float32)
        self.bin_duration = float(cache["bin_duration_seconds"])
        self.duration = float(cache["duration_seconds"])
        self.view_start = 0.0
        self.view_span = max(self.duration, 0.01)
        self.cursor_seconds = 0.0
        if self.minimum.size:
            sample = np.concatenate((np.abs(self.minimum), np.abs(self.maximum)))
            self.amplitude_scale = max(
                float(np.percentile(sample, 95)), 1e-6
            )
        else:
            self.amplitude_scale = 1.0
        self.update()

    def set_amplitude_gain(self, gain: float):
        self.amplitude_gain = min(4.0, max(0.25, float(gain)))
        self.update()

    def set_beats(
        self,
        beat_times: list[float],
        first_beat_index: int,
        segment_markers: list[tuple[float, str]] | None = None,
        extra_first_beat_indices: set[int] | None = None,
    ):
        self.beat_times = list(beat_times)
        self.first_beat_index = int(first_beat_index)
        self.segment_markers = list(segment_markers or [])
        self.extra_first_beat_indices = set(extra_first_beat_indices or set())
        self.update()

    def set_recommended_beat(self, index: int | None):
        self.recommended_beat_index = index
        self.update()

    def set_selected_beat(self, index: int | None):
        self.selected_beat_index = index
        self.update()

    def set_view(self, start: float, span: float):
        self.view_span = min(max(float(span), 0.05), max(self.duration, 0.05))
        self.view_start = min(
            max(float(start), 0.0),
            max(0.0, self.duration - self.view_span),
        )
        self.update()

    def zoom(self, factor: float):
        if self.duration <= 0:
            return
        center = self.view_start + self.view_span / 2.0
        new_span = min(max(self.view_span * factor, 0.5), self.duration)
        self.set_view(center - new_span / 2.0, new_span)

    def fit(self):
        if self.duration > 0:
            self.set_view(0.0, self.duration)

    def wheelEvent(self, event):
        if self.minimum is None or self.duration <= self.view_span:
            event.ignore()
            return
        delta = event.angleDelta()
        horizontal = delta.x()
        vertical = delta.y()
        if horizontal:
            steps = horizontal / 120.0
        elif event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
            steps = vertical / 120.0
        else:
            event.ignore()
            return
        distance = max(self.view_span * 0.08, 0.1) * steps
        self.set_view(self.view_start - distance, self.view_span)
        self.view_changed.emit()
        event.accept()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#11161d"))
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)

        if self.minimum is None or self.maximum is None:
            painter.setPen(QColor("#aeb8c5"))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter,
                             "파형 데이터가 없습니다. 원본 미디어가 있으면 '파형 생성'을 눌러주세요.")
            return

        width = max(1, self.width())
        height = max(1, self.height())
        top = 18
        bottom = height - 10
        baseline = (top + bottom) // 2
        amplitude_height = max(8, (bottom - top) // 2 - 3)
        start = self.view_start
        span = max(self.view_span, 0.001)
        end = min(self.duration, start + span)

        painter.setPen(QColor("#34404e"))
        painter.drawLine(0, baseline, width, baseline)

        painter.setPen(QPen(QColor("#718eaa"), 1))
        bin_count = len(self.minimum)
        for x in range(width):
            t0 = start + (x / width) * span
            t1 = start + ((x + 1) / width) * span
            first = min(bin_count - 1, max(0, int(t0 / self.bin_duration)))
            last = min(bin_count, max(first + 1, int(np.ceil(t1 / self.bin_duration))))
            low = float(np.min(self.minimum[first:last]))
            high = float(np.max(self.maximum[first:last]))
            y_top = _amplitude_y(
                max(0.0, high), baseline, amplitude_height,
                self.amplitude_scale, self.amplitude_gain,
            )
            y_bottom = _amplitude_y(
                min(0.0, low), baseline, amplitude_height,
                self.amplitude_scale, self.amplitude_gain,
            )
            painter.drawLine(x, y_top, x, y_bottom)

        visible_beats = []
        if self.beat_times:
            first_index = max(0, bisect_left(self.beat_times, start) - 1)
            for index in range(first_index, len(self.beat_times)):
                beat_time = self.beat_times[index]
                if beat_time > end:
                    break
                if beat_time >= start:
                    visible_beats.append((index, beat_time))

        pixels_per_second = width / span
        beat_pixel_gap = (
            abs(self.beat_times[1] - self.beat_times[0]) * pixels_per_second
            if len(self.beat_times) > 1 else 10.0
        )
        stride = max(1, int(np.ceil(3.0 / max(beat_pixel_gap, 0.01))))
        for index, beat_time in visible_beats:
            is_anchor = (
                index == self.first_beat_index
                or index in self.extra_first_beat_indices
            )
            if (
                not is_anchor
                and index not in {self.selected_beat_index, self.recommended_beat_index}
                and index % stride
            ):
                continue
            x = int(round((beat_time - start) * pixels_per_second))
            if is_anchor:
                painter.setPen(QPen(QColor("#ed7777"), 2))
            elif index == self.selected_beat_index:
                painter.setPen(QPen(QColor("#64c7d8"), 2))
            elif index == self.recommended_beat_index:
                painter.setPen(QPen(QColor("#f6c244"), 2, Qt.PenStyle.DashLine))
            else:
                painter.setPen(QPen(QColor("#c18b42"), 1))
            painter.drawLine(x, top, x, bottom)

        for seg_time, seg_label in self.segment_markers:
            if start <= seg_time <= end:
                sx = int(round((seg_time - start) * pixels_per_second))
                painter.setPen(QPen(QColor("#7dd3fc"), 2, Qt.PenStyle.DotLine))
                painter.drawLine(sx, top, sx, bottom)
                if seg_label:
                    painter.setPen(QColor("#bae6fd"))
                    painter.drawText(sx + 4, top + 14, seg_label)

        if start <= self.cursor_seconds <= end:
            x = int(round((self.cursor_seconds - start) * pixels_per_second))
            painter.setPen(QPen(QColor("#f0f0f0"), 1, Qt.PenStyle.DashLine))
            painter.drawLine(x, top, x, bottom)

        target_ticks = max(2, width // 115)
        raw_step = span / target_ticks
        magnitude = 10 ** np.floor(np.log10(max(raw_step, 0.001)))
        step = min(
            (1, 2, 5, 10),
            key=lambda value: abs(value * magnitude - raw_step),
        ) * magnitude
        first_tick = np.ceil(start / step) * step
        painter.setPen(QColor("#8f9baa"))
        tick = first_tick
        while tick <= end:
            x = int(round((tick - start) * pixels_per_second))
            painter.drawLine(x, top - 3, x, top + 2)
            painter.drawText(x + 3, 12, _time_label(tick))
            tick += step

    def mousePressEvent(self, event):
        if (
            self.minimum is None
            or self.duration <= 0
            or event.button() != Qt.MouseButton.LeftButton
        ):
            return
        self._press_position = event.position()
        self._press_view_start = self.view_start
        self._dragging = False
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        event.accept()

    def mouseMoveEvent(self, event):
        if self._press_position is None:
            return
        delta_x = float(event.position().x() - self._press_position.x())
        if not self._dragging and abs(delta_x) >= self._drag_threshold:
            self._dragging = True
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
        if self._dragging:
            seconds_per_pixel = self.view_span / max(1, self.width())
            self.set_view(
                self._press_view_start - delta_x * seconds_per_pixel,
                self.view_span,
            )
            self.view_changed.emit()
            event.accept()

    def mouseReleaseEvent(self, event):
        if (
            self._press_position is None
            or event.button() != Qt.MouseButton.LeftButton
        ):
            return
        was_dragging = self._dragging
        self._press_position = None
        self._dragging = False
        self.unsetCursor()
        if was_dragging:
            event.accept()
            return

        x = min(max(float(event.position().x()), 0.0), float(self.width()))
        seconds = self.view_start + (x / max(1, self.width())) * self.view_span
        self.cursor_seconds = min(max(seconds, 0.0), self.duration)
        nearest_index = None
        if self.beat_times:
            candidate = bisect_left(self.beat_times, self.cursor_seconds)
            options = [
                index for index in (candidate - 1, candidate)
                if 0 <= index < len(self.beat_times)
            ]
            if options:
                nearest_index = min(
                    options,
                    key=lambda index: abs(self.beat_times[index] - self.cursor_seconds),
                )
                period = (
                    self.beat_times[1] - self.beat_times[0]
                    if len(self.beat_times) > 1 else 0.5
                )
                tolerance = min(0.12, max(0.03, period * 0.20))
                self.cursor_changed.emit(self.cursor_seconds)
                if abs(self.beat_times[nearest_index] - self.cursor_seconds) <= tolerance:
                    self.beat_selected.emit(nearest_index)
            else:
                self.cursor_changed.emit(self.cursor_seconds)
        else:
            self.cursor_changed.emit(self.cursor_seconds)
        self.update()
        event.accept()



class WaveformPanel(QWidget):
    generate_requested = Signal()
    beat_selected = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.canvas = WaveformCanvas(self)
        self.status = QLabel("분석 결과를 선택하면 파형을 표시합니다.")
        self.position = QLabel("--:--")
        self.generate_button = QPushButton("파형 생성")
        self.generate_button.setEnabled(False)
        self.fit_button = QPushButton("전체 보기")
        self.zoom_in_button = QPushButton("확대 +")
        self.zoom_out_button = QPushButton("축소 −")
        self.gain_label = QLabel("진폭 ×")
        self.gain_control = QDoubleSpinBox()
        self.gain_control.setRange(0.25, 4.0)
        self.gain_control.setSingleStep(0.25)
        self.gain_control.setDecimals(2)
        self.gain_control.setValue(1.0)
        self.gain_control.setMaximumWidth(76)
        self.gain_control.setToolTip(
            "파형의 세로 진폭 표시 크기만 조절합니다. BPM·박자·시간 데이터는 바뀌지 않습니다."
        )
        self.gain_reset_button = QPushButton("진폭 초기화")
        self.scroll = QScrollBar(Qt.Orientation.Horizontal)
        self.scroll.setRange(0, 1000)
        self.scroll.setPageStep(1000)
        self.scroll.setSingleStep(10)
        self.scroll.setToolTip("확대된 파형의 좌우 시간 범위를 이동합니다. 파형을 마우스로 끌어도 이동할 수 있습니다.")
        self.scroll.setEnabled(False)

        controls = QHBoxLayout()
        controls.addWidget(self.generate_button)
        controls.addWidget(self.fit_button)
        controls.addWidget(self.zoom_in_button)
        controls.addWidget(self.zoom_out_button)
        controls.addWidget(self.gain_label)
        controls.addWidget(self.gain_control)
        controls.addWidget(self.gain_reset_button)
        controls.addWidget(self.status, 1)
        controls.addWidget(self.position)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        layout.addLayout(controls)
        layout.addWidget(self.canvas, 1)
        layout.addWidget(self.scroll)

        self.generate_button.clicked.connect(self.generate_requested.emit)
        self.fit_button.clicked.connect(self._fit)
        self.zoom_in_button.clicked.connect(self._zoom_in)
        self.zoom_out_button.clicked.connect(self._zoom_out)
        self.gain_control.valueChanged.connect(self.canvas.set_amplitude_gain)
        self.gain_reset_button.clicked.connect(lambda: self.gain_control.setValue(1.0))
        self.scroll.valueChanged.connect(self._scroll_changed)
        self.canvas.beat_selected.connect(self.beat_selected.emit)
        self.canvas.cursor_changed.connect(self._cursor_changed)
        self.canvas.view_changed.connect(self._sync_scrollbar)

    def set_status(self, message: str, can_generate: bool = False):
        self.status.setText(message)
        self.generate_button.setEnabled(can_generate)

    def set_waveform(
        self,
        cache: dict,
        beat_times: list[float],
        first_beat_index: int,
        segment_markers: list[tuple[float, str]] | None = None,
        extra_first_beat_indices: set[int] | None = None,
    ):
        self.canvas.set_waveform(cache)
        self.canvas.set_beats(
            beat_times,
            first_beat_index,
            segment_markers=segment_markers,
            extra_first_beat_indices=extra_first_beat_indices,
        )
        self.canvas.set_selected_beat(None)
        self.canvas.set_recommended_beat(None)
        self.status.setText(
            f"파형 준비 완료 · {_time_label(cache['duration_seconds'])} · "
            f"{len(beat_times)}박"
        )
        self.generate_button.setEnabled(False)
        self._sync_scrollbar()

    def set_beat_data(
        self,
        beat_times: list[float],
        first_beat_index: int,
        segment_markers: list[tuple[float, str]] | None = None,
        extra_first_beat_indices: set[int] | None = None,
    ):
        self.canvas.set_beats(
            beat_times,
            first_beat_index,
            segment_markers=segment_markers,
            extra_first_beat_indices=extra_first_beat_indices,
        )

    def set_recommended_beat(self, index: int | None):
        self.canvas.set_recommended_beat(index)

    def focus_time(self, seconds: float):
        if self.canvas.duration <= 0:
            return
        span = min(self.canvas.view_span, self.canvas.duration)
        self.canvas.set_view(seconds - span * 0.5, span)
        self._sync_scrollbar()

    def set_selected_beat(self, index: int | None):
        self.canvas.set_selected_beat(index)

    def clear(self, message: str, can_generate: bool = False):
        self.canvas.set_waveform(None)
        self.canvas.set_beats([], 0)
        self.status.setText(message)
        self.position.setText("--:--")
        self.generate_button.setEnabled(can_generate)
        self.scroll.setEnabled(False)

    def _fit(self):
        self.canvas.fit()
        self._sync_scrollbar()

    def _zoom_in(self):
        self.canvas.zoom(0.5)
        self._sync_scrollbar()

    def _zoom_out(self):
        self.canvas.zoom(2.0)
        self._sync_scrollbar()

    def _cursor_changed(self, seconds: float):
        self.position.setText(_time_label(seconds))
        self.canvas.cursor_seconds = seconds
        self.canvas.update()

    def _scroll_changed(self, value: int):
        duration = self.canvas.duration
        max_start = max(0.0, duration - self.canvas.view_span)
        scroll_max = max(1, self.scroll.maximum())
        self.canvas.set_view(
            max_start * value / scroll_max,
            self.canvas.view_span,
        )

    def _sync_scrollbar(self):
        duration = self.canvas.duration
        page_step, scroll_max, value = _scrollbar_state(
            duration, self.canvas.view_span, self.canvas.view_start
        )
        max_start = max(0.0, duration - self.canvas.view_span)
        self.scroll.blockSignals(True)
        self.scroll.setPageStep(page_step)
        self.scroll.setRange(0, scroll_max)
        self.scroll.setSingleStep(max(1, page_step // 10))
        self.scroll.setValue(value)
        self.scroll.setEnabled(max_start > 0)
        self.scroll.blockSignals(False)
