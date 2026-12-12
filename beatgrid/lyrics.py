from __future__ import annotations

import json
import math
import re
import tempfile
from bisect import bisect_right
from pathlib import Path

from PySide6.QtCore import QEvent, Qt, QUrl
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtMultimediaWidgets import QVideoWidget
from .analyzer import export_analysis
from .audio_volume import AudioVolumeDialog
from .transport_shortcuts import handle_transport_shortcut

from PySide6.QtWidgets import (
    QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QMessageBox,
    QCheckBox, QFileDialog, QPushButton, QSlider, QSplitter, QTableWidget,
    QTableWidgetItem, QTextEdit, QVBoxLayout, QWidget, QStyle,
)

from .theme import CONTEXT_MENU_STYLESHEET


LYRIC_FONT_FAMILY = "Meiryo"


def lyrics_file_paths(project_path: str | Path) -> dict[str, Path]:
    project = Path(project_path)
    suffix = "_분석프로젝트.bga.json"
    tag = project.name[:-len(suffix)] if project.name.endswith(suffix) else project.stem
    return {
        "txt": project.parent / f"{tag}_가사.txt",
        "json": project.parent / f"{tag}_가사.json",
        "srt": project.parent / f"{tag}_가사.srt",
    }


def format_srt_time(seconds: float) -> str:
    total_ms = int(round(seconds * 1000))
    hours, remainder = divmod(total_ms, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    whole_seconds, milliseconds = divmod(remainder, 1000)
    return f"{hours:02d}:{minutes:02d}:{whole_seconds:02d},{milliseconds:03d}"


def build_lyrics_srt(lines: list[str], timings: list[dict], duration: float) -> str:
    cues = []
    for index, (line, timing) in enumerate(zip(lines, timings), start=1):
        text = line.strip()
        if not text:
            continue
        start = timing.get("start")
        end = timing.get("end")
        if start is None or end is None:
            continue
        if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in (start, end)):
            raise ValueError(f"{index}번 가사의 시간값이 올바르지 않습니다.")
        if start < 0 or end <= start or end > duration + 0.05:
            raise ValueError(f"{index}번 가사의 시작/종료 시간이 유효하지 않습니다.")
        cues.append((float(start), float(end), text))

    cues.sort(key=lambda cue: (cue[0], cue[1]))
    blocks = []
    for cue_number, (start, end, text) in enumerate(cues, start=1):
        blocks.append(
            f"{cue_number}\n{format_srt_time(start)} --> {format_srt_time(end)}\n{text}"
        )
    return "\n\n".join(blocks) + ("\n" if blocks else "")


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


def _read_srt_cues(path: Path) -> list[tuple[int, int, str]]:
    """Read SRT cues as media-relative millisecond intervals."""
    if not path.is_file():
        return []
    raw = path.read_text(encoding="utf-8-sig")
    lines = raw.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    cues = []
    index = 0
    pattern = re.compile(r"^(\d{2}):(\d{2}):(\d{2}),(\d{3})$")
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
        def to_ms(value):
            match = pattern.match(value.strip())
            if not match:
                raise ValueError(f"박자 SRT 시간 형식 오류: {value}")
            h, m, sec, ms = map(int, match.groups())
            return ((h * 60 + m) * 60 + sec) * 1000 + ms
        start, end = to_ms(start_text), to_ms(end_text)
        index += 1
        body = []
        while index < len(lines) and lines[index].strip():
            body.append(lines[index].strip())
            index += 1
        text = "\n".join(body).strip()
        if end > start and text:
            cues.append((start, end, text))
    cues.sort(key=lambda cue: (cue[0], cue[1]))
    return cues


class LyricsPlainTextEdit(QTextEdit):
    """Paste clipboard text only, ignoring Excel/office rich HTML table formatting."""

    def insertFromMimeData(self, source):
        if source is not None and source.hasText():
            text = source.text()
            # Normalize line endings and Excel cell separators. Keep row breaks,
            # because one text line represents one lyric cue.
            text = text.replace("\\r\\n", "\\n").replace("\\r", "\\n")
            text = text.replace("\\t", " ")
            super().insertPlainText(text)
            return
        super().insertFromMimeData(source)


class TCCueMonitorDialog(QDialog):
    """Show the exact lyric and beat overlay content for the current media TC."""

    def __init__(self, parent=None, seek_callback=None):
        super().__init__(parent)
        self._seek_callback = seek_callback
        self.setWindowTitle("TC 기준 가사·박자 표시 모니터")
        self.resize(760, 520)
        self.setMinimumSize(620, 400)
        self.setStyleSheet("""
            QDialog, QWidget { background: #20242b; color: #f0f2f6; }
            QLabel { color: #f0f2f6; }
            QTableWidget { background: #15191f; color: #f4f6fb; gridline-color: #46515f; }
            QHeaderView::section { background: #303946; color: #ffffff; padding: 6px; }
            QTableWidget::item:selected { background: #34577d; color: #ffffff; }
        """)
        layout = QVBoxLayout(self)
        self.tc_label = QLabel("현재 영상 TC: 00:00:00.000")
        self.tc_label.setStyleSheet("font-size: 16px; font-weight: 700;")
        layout.addWidget(self.tc_label)

        current = QHBoxLayout()
        lyric_box = QVBoxLayout()
        lyric_box.addWidget(QLabel("현재 가사 오버레이"))
        self.lyric_value = QLabel("표시할 가사 없음")
        self.lyric_value.setWordWrap(True)
        self.lyric_value.setMinimumHeight(72)
        self.lyric_value.setStyleSheet(
            "background: #080a0d; color: white; border: 1px solid #718096; "
            "border-radius: 5px; padding: 10px; font-family: \"Meiryo\"; font-size: 18px; font-weight: 700;"
        )
        lyric_box.addWidget(self.lyric_value)
        beat_box = QVBoxLayout()
        beat_box.addWidget(QLabel("현재 박자 오버레이"))
        self.beat_value = QLabel("표시할 박자 없음")
        self.beat_value.setWordWrap(True)
        self.beat_value.setMinimumHeight(72)
        self.beat_value.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.beat_value.setStyleSheet(
            "background: #080a0d; color: white; border: 1px solid #718096; "
            "border-radius: 5px; padding: 10px; font-size: 18px; font-weight: 700;"
        )
        beat_box.addWidget(self.beat_value)
        current.addLayout(lyric_box, 1)
        current.addLayout(beat_box, 1)
        layout.addLayout(current)

        layout.addWidget(QLabel("TC별 표시 목록 (행을 더블클릭하면 해당 TC로 이동)"))
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["시작 TC", "종료 TC", "종류", "표시 내용"])
        self.table.setColumnWidth(0, 125)
        self.table.setColumnWidth(1, 125)
        self.table.setColumnWidth(2, 75)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        # This is a navigation-only monitor. Prevent Qt's default double-click cell editing.
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.cellDoubleClicked.connect(self._seek_to_row)
        layout.addWidget(self.table, 1)

    @staticmethod
    def _format_tc(milliseconds: int) -> str:
        total_seconds, ms = divmod(max(0, int(milliseconds)), 1000)
        seconds = total_seconds % 60
        minutes = (total_seconds // 60) % 60
        hours = total_seconds // 3600
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}.{ms:03d}"

    def update_timeline(self, lyric_cues, beat_cues):
        rows = []
        for start, end, text in lyric_cues:
            rows.append((start, end, "가사", text))
        for start, end, text in beat_cues:
            rows.append((start, end, "박자", text))
        rows.sort(key=lambda cue: (cue[0], 0 if cue[2] == "박자" else 1))
        self.table.setRowCount(len(rows))
        for row, (start, end, kind, text) in enumerate(rows):
            values = (self._format_tc(start), self._format_tc(end), kind, text)
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                if column == 0:
                    item.setData(Qt.UserRole, int(start))
                self.table.setItem(row, column, item)

    def update_state(self, position_ms: int, lyric_text: str, beat_text: str):
        self.tc_label.setText(f"현재 영상 TC: {self._format_tc(position_ms)}")
        self.lyric_value.setText(lyric_text or "표시할 가사 없음")
        self.beat_value.setText(beat_text or "표시할 박자 없음")

    def _seek_to_row(self, row: int, column: int):
        item = self.table.item(row, 0)
        if item is not None and self._seek_callback is not None:
            start = item.data(Qt.UserRole)
            if start is not None:
                self._seek_callback(int(start))


class LyricsEditorDialog(QDialog):
    """Edit line-based lyrics and their media-relative timings while watching the source video."""

    def __init__(
        self, analysis, project_path: str | Path, parent=None,
        beats_per_line: int = 8, group_beats: int = 4,
    ):
        super().__init__(parent)
        self._media_shutdown = False
        self.analysis = analysis
        self.project_path = Path(project_path)
        self.files = lyrics_file_paths(project_path)
        self._seeking = False
        self._sync_update = False
        self._duration_ms = max(0, int(float(analysis.duration) * 1000))
        self._temporary = tempfile.TemporaryDirectory(prefix="bga_lyrics_preview_")
        self._beat_cues: list[tuple[int, int, str]] = []
        self._beat_starts: list[int] = []
        self._last_beat_text = None
        self.tc_monitor = None
        generated = export_analysis(
            analysis, self._temporary.name, max(1, int(beats_per_line)),
            "media", group_beats,
        )
        beat_srt = next(
            (item for item in generated if item.name.endswith("_보컬마커.srt")),
            None,
        )
        if beat_srt is not None:
            self._beat_cues = _read_srt_cues(beat_srt)
            self._beat_starts = [cue[0] for cue in self._beat_cues]

        self.setWindowTitle(f"가사 편집 및 싱크 | {analysis.path.name}")
        self.resize(1180, 850)
        self.setMinimumSize(900, 650)
        self.setStyleSheet("""
            QDialog, QWidget { background-color: #20242b; color: #e8eaf0; font-size: 10pt; }
            QLabel { color: #e8eaf0; background: transparent; }
            QTextEdit, QTableWidget, QSlider {
                background-color: #15191f; color: #f4f6fb;
                border: 1px solid #4b5563; selection-background-color: #34577d;
                selection-color: #ffffff;
            }
            QTextEdit { padding: 7px; }
            QTableWidget { gridline-color: #394352; }
            QHeaderView::section {
                background-color: #303946; color: #f4f6fb;
                border: 1px solid #4b5563; padding: 6px;
            }
            QTableWidget::item { padding: 5px; }
            QTableWidget::item:selected { background-color: #34577d; color: #ffffff; }
            QPushButton {
                background-color: #344256; color: #f4f6fb;
                border: 1px solid #53657d; border-radius: 5px;
                padding: 7px 11px;
            }
            QPushButton:hover { background-color: #40536c; }
            QPushButton:pressed { background-color: #26384c; }
            QPushButton:disabled { color: #858d99; background-color: #292f38; }
            QSlider::groove:horizontal { height: 6px; background: #46515f; border-radius: 3px; }
            QSlider::sub-page:horizontal { background: #6d9bc8; border-radius: 3px; }
            QSlider::handle:horizontal {
                background: #dce8f5; width: 13px; margin: -5px 0;
                border-radius: 6px;
            }
            QScrollBar:vertical { background: #20242b; width: 12px; margin: 0; }
            QScrollBar::handle:vertical { background: #536174; min-height: 24px; border-radius: 5px; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
            QToolTip { background-color: #303946; color: #ffffff; border: 1px solid #718096; }
        """ + CONTEXT_MENU_STYLESHEET)

        root = QVBoxLayout(self)
        root.addWidget(QLabel(
            "영상을 재생하면서 가사 행을 선택하고, 현재 재생 위치를 시작/종료 시각으로 지정하세요. "
            "모든 시간은 영상 시작 기준 초입니다."
        ))

        top = QSplitter(Qt.Horizontal)
        top.setChildrenCollapsible(False)

        video_panel = QWidget()
        video_layout = QVBoxLayout(video_panel)
        video_layout.setContentsMargins(0, 0, 0, 0)
        self.video_widget = OverlayVideoWidget()
        self.video_widget.setAspectRatioMode(Qt.KeepAspectRatio)
        self.overlay = QWidget()
        self.overlay.setAttribute(Qt.WA_StyledBackground, False)
        self.overlay.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.overlay.setStyleSheet("background: transparent;")
        overlay_layout = QVBoxLayout(self.overlay)
        overlay_layout.setContentsMargins(22, 10, 22, 18)
        overlay_layout.addStretch(1)
        bottom_row = QHBoxLayout()
        bottom_row.setSpacing(14)
        self.preview_lyric = QLabel("")
        self.preview_lyric.setAlignment(Qt.AlignLeft | Qt.AlignBottom)
        self.preview_lyric.setWordWrap(True)
        self.preview_lyric.setTextFormat(Qt.PlainText)
        self.preview_lyric.setStyleSheet(
            "QLabel { color: #ffffff; background-color: rgba(0, 0, 0, 185); "
            "border: 1px solid rgba(255,255,255,100); border-radius: 5px; "
            f'padding: 6px 10px; font-family: "{LYRIC_FONT_FAMILY}"; font-size: 20px; font-weight: 700; }}'
        )
        self.preview_beat = QLabel("")
        self.preview_beat.setAlignment(Qt.AlignRight | Qt.AlignBottom)
        self.preview_beat.setWordWrap(True)
        self.preview_beat.setTextFormat(Qt.PlainText)
        self.preview_beat.setStyleSheet(
            "QLabel { color: #ffffff; background-color: rgba(0, 0, 0, 195); "
            "border: 1px solid rgba(255,255,255,120); border-radius: 5px; "
            "padding: 6px 10px; font-size: 17px; font-weight: 700; }"
        )
        bottom_row.addWidget(self.preview_lyric, 1, Qt.AlignLeft | Qt.AlignBottom)
        bottom_row.addWidget(self.preview_beat, 1, Qt.AlignRight | Qt.AlignBottom)
        overlay_layout.addLayout(bottom_row)
        self.video_widget.set_overlay(self.overlay)
        video_layout.addWidget(self.video_widget, 1)

        transport = QHBoxLayout()
        self.play_button = QPushButton()
        self.play_button.setToolTip("재생")
        self.play_button.setAccessibleName("재생")
        self.seek_slider = QSlider(Qt.Horizontal)
        self.seek_slider.setRange(0, self._duration_ms)
        self.time_label = QLabel("00:00:00.000 / 00:00:00.000")
        self.time_label.setMinimumWidth(205)
        transport.addWidget(self.play_button)
        transport.addWidget(self.seek_slider, 1)
        transport.addWidget(self.time_label)
        video_layout.addLayout(transport)
        self.video_status = QLabel("원본 영상 미리보기")
        video_layout.addWidget(self.video_status)
        self.tc_monitor_btn = QPushButton("TC 기준 가사·박자 표시 모니터 열기")
        video_layout.addWidget(self.tc_monitor_btn)

        text_panel = QWidget()
        text_layout = QVBoxLayout(text_panel)
        text_layout.setContentsMargins(0, 0, 0, 0)
        text_layout.addWidget(QLabel("가사 원문 (줄바꿈 한 줄 = 가사 한 항목)"))
        self.text = LyricsPlainTextEdit()
        self.text.setPlaceholderText("가사를 붙여넣으세요. 한 줄이 SRT 한 항목이 됩니다.")
        text_layout.addWidget(self.text, 1)
        self.refresh_btn = QPushButton("TXT 내용으로 가사 목록 갱신")
        text_layout.addWidget(self.refresh_btn)
        self.import_lyrics_btn = QPushButton("기존 가사·싱크 불러오기")
        text_layout.addWidget(self.import_lyrics_btn)
        self.import_lyrics_btn = QPushButton("기존 가사·싱크 불러오기")
        text_layout.addWidget(self.import_lyrics_btn)

        top.addWidget(video_panel)
        top.addWidget(text_panel)
        top.setStretchFactor(0, 3)
        top.setStretchFactor(1, 2)
        top.setSizes([680, 440])
        root.addWidget(top, 3)

        self.volume_button = QPushButton()
        self.volume_button.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_MediaVolume))
        self.volume_button.setToolTip("가사 편집 영상의 재생 음량을 조절합니다.")
        self.volume_button.setAccessibleName("오디오 볼륨")
        root.addWidget(self.volume_button, 0, Qt.AlignLeft)

        root.addWidget(QLabel("가사별 시작 / 종료 싱크"))
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["가사", "시작(초)", "종료(초)"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setColumnWidth(0, 650)
        self.table.setColumnWidth(1, 125)
        self.table.setColumnWidth(2, 125)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.SingleSelection)
        root.addWidget(self.table, 2)

        self.auto_link_checkbox = QCheckBox("인접 가사 자동 연결 (시작 → 앞 줄 종료 / 종료 → 다음 줄 시작)")
        self.auto_link_checkbox.setChecked(True)
        self.auto_link_checkbox.setToolTip(
            "켜면 현재 줄의 시작을 지정할 때 앞 줄 종료를, 현재 줄의 종료를 지정할 때 다음 줄 시작을 같은 시각으로 연결합니다. "
            "이미 직접 입력한 이웃 시간은 덮어쓰지 않습니다. 자동 입력된 시간은 표에서 직접 수정할 수 있습니다."
        )
        root.addWidget(self.auto_link_checkbox)

        timing_controls = QHBoxLayout()
        self.seek_line_btn = QPushButton("선택 가사 시작으로 이동")
        self.set_start_btn = QPushButton("현재 위치를 시작으로")
        self.set_end_btn = QPushButton("현재 위치를 종료로")
        timing_controls.addWidget(self.seek_line_btn)
        timing_controls.addStretch(1)
        timing_controls.addWidget(self.set_start_btn)
        timing_controls.addWidget(self.set_end_btn)
        root.addLayout(timing_controls)

        self.status = QLabel("")
        root.addWidget(self.status)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Save).setText("TXT / 싱크 / SRT 저장")
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

        self.audio_output = QAudioOutput(self)
        self.audio_volume_dialog = AudioVolumeDialog(self.audio_output, self)
        self.player = QMediaPlayer(self)
        self.player.setAudioOutput(self.audio_output)
        self.player.setVideoOutput(self.video_widget)
        media_path = Path(analysis.path).expanduser().resolve()
        if media_path.is_file():
            self.player.setSource(QUrl.fromLocalFile(str(media_path)))
        else:
            self.video_status.setText(f"원본 영상을 찾을 수 없습니다: {media_path}")

        self.play_button.clicked.connect(self.toggle_playback)
        self.volume_button.clicked.connect(self.open_audio_volume)
        self.player.playbackStateChanged.connect(self.update_play_button)
        self.player.positionChanged.connect(self.update_position)
        self.player.durationChanged.connect(self.update_duration)
        self.player.errorOccurred.connect(self.player_error)
        self.seek_slider.sliderPressed.connect(self.begin_seek)
        self.seek_slider.sliderReleased.connect(self.finish_seek)
        self.seek_slider.valueChanged.connect(self.seek_from_slider)
        self.refresh_btn.clicked.connect(self.refresh_rows)
        self.import_lyrics_btn.clicked.connect(self.import_existing_lyrics)
        self.set_start_btn.clicked.connect(lambda: self.set_current_time("start"))
        self.set_end_btn.clicked.connect(lambda: self.set_current_time("end"))
        self.seek_line_btn.clicked.connect(self.seek_to_selected_line)
        self.table.itemSelectionChanged.connect(self.update_preview_lyric)
        self.table.itemChanged.connect(self._on_timing_item_changed)
        self.tc_monitor_btn.clicked.connect(self.open_tc_monitor)

        # Keyboard transport/marking shortcuts are installed only on non-text
        # editing widgets so I/O and arrow keys remain usable inside text inputs.
        self.video_widget.setFocusPolicy(Qt.StrongFocus)
        for widget in (
            self.video_widget, self.play_button, self.seek_slider,
            self.time_label, self.video_status, self.tc_monitor_btn,
            self.table, self.auto_link_checkbox, self.seek_line_btn,
            self.set_start_btn, self.set_end_btn, self.refresh_btn,
            self.import_lyrics_btn, self.status,
        ):
            widget.installEventFilter(self)

        self._load_existing()

    def eventFilter(self, watched, event):
        if event.type() != QEvent.KeyPress:
            return super().eventFilter(watched, event)

        key = event.key()
        modifiers = event.modifiers()
        if handle_transport_shortcut(key, modifiers, self.player, self.toggle_playback):
            return True

        blocked_modifiers = Qt.ControlModifier | Qt.AltModifier | Qt.MetaModifier
        if modifiers & blocked_modifiers:
            return super().eventFilter(watched, event)

        if key == Qt.Key_I:
            self.set_current_time("start")
            return True

        if key == Qt.Key_O:
            self.set_current_time("end")
            return True

        return super().eventFilter(watched, event)

    def open_audio_volume(self):
        self.audio_volume_dialog.show()
        self.audio_volume_dialog.raise_()
        self.audio_volume_dialog.activateWindow()

    @staticmethod
    def _read_lyrics_json(path: str | Path):
        source = Path(path)
        payload = json.loads(source.read_text(encoding="utf-8-sig"))
        if not isinstance(payload, dict) or payload.get("format") != "beat-grid-analyzer-lyrics":
            raise ValueError("Beat Grid Analyzer 가사 싱크 JSON 형식이 아닙니다.")
        lines = payload.get("lines")
        timings = payload.get("timings", [])
        if not isinstance(lines, list) or not all(isinstance(line, str) for line in lines):
            raise ValueError("가사 JSON의 lines 항목이 올바르지 않습니다.")
        if not isinstance(timings, list):
            raise ValueError("가사 JSON의 timings 항목이 올바르지 않습니다.")
        if len(timings) > len(lines) or not all(isinstance(item, dict) for item in timings):
            raise ValueError("가사 JSON의 시간 데이터가 올바르지 않습니다.")
        return payload, lines, timings

    def _load_existing(self):
        lines = []
        timings = []
        if self.files["txt"].is_file():
            lines = self.files["txt"].read_text(encoding="utf-8-sig").splitlines()
        if self.files["json"].is_file():
            try:
                payload, json_lines, candidate = self._read_lyrics_json(self.files["json"])
                if not lines:
                    lines = json_lines
                if lines != json_lines:
                    self.status.setText("가사 TXT와 JSON의 줄 내용이 달라 싱크 시간은 적용하지 않았습니다. 기존 가사 파일을 확인하세요.")
                elif payload.get("media_path") and Path(payload["media_path"]).resolve() != self.analysis.path.resolve():
                    self.status.setText("다른 원본 미디어에 연결된 싱크 파일입니다. 시간값은 자동 적용하지 않습니다.")
                else:
                    timings = candidate
            except (OSError, json.JSONDecodeError, TypeError, ValueError):
                self.status.setText("기존 가사 싱크 파일을 읽지 못했습니다. TXT/JSON을 확인하세요.")
        self.text.setPlainText("\n".join(lines))
        self._set_rows(lines, timings)

    def import_existing_lyrics(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "기존 가사 싱크 JSON 선택", str(self.files["json"].parent),
            "가사 싱크 JSON (*.json)",
        )
        if not path:
            return
        if self.text.toPlainText().strip() or any(
            (self.table.item(row, column) and self.table.item(row, column).text().strip())
            for row in range(self.table.rowCount()) for column in (1, 2)
        ):
            answer = QMessageBox.question(
                self, "현재 편집 내용 교체",
                "현재 가사 또는 싱크 입력 내용이 있습니다. 선택한 파일의 내용으로 교체할까요?",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
            )
            if answer != QMessageBox.Yes:
                return
        try:
            payload, lines, timings = self._read_lyrics_json(path)
            source_media = payload.get("media_path")
            if source_media and Path(source_media).expanduser().resolve() != self.analysis.path.expanduser().resolve():
                answer = QMessageBox.warning(
                    self, "원본 미디어 불일치",
                    "선택한 싱크 파일은 현재 영상과 다른 원본 미디어에 연결되어 있습니다.\n"
                    "시간값을 현재 영상에 적용하면 싱크가 어긋날 수 있습니다. 그래도 가져올까요?",
                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
                )
                if answer != QMessageBox.Yes:
                    return
            self.text.setPlainText("\n".join(lines))
            self._set_rows(lines, timings)
            self.status.setText(
                f"불러오기 완료: {Path(path).name} / 가사 {len(lines)}줄. 저장 전까지 현재 프로젝트 파일은 변경되지 않습니다."
            )
        except (OSError, json.JSONDecodeError, TypeError, ValueError) as error:
            QMessageBox.warning(self, "가사 싱크 불러오기 실패", str(error))

    def _set_rows(self, lines: list[str], timings: list[dict] | None = None):
        timings = timings or []
        self.table.blockSignals(True)
        self.table.setRowCount(len(lines))
        for row, line in enumerate(lines):
            text_item = QTableWidgetItem(line)
            text_item.setFlags(text_item.flags() & ~Qt.ItemIsEditable)
            self.table.setItem(row, 0, text_item)
            timing = timings[row] if row < len(timings) and isinstance(timings[row], dict) else {}
            for column, key in ((1, "start"), (2, "end")):
                value = timing.get(key)
                try:
                    display_value = "" if value is None else f"{float(value):.3f}"
                except (TypeError, ValueError):
                    display_value = ""
                item = QTableWidgetItem(display_value)
                item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                item.setData(Qt.UserRole, bool(timing.get(f"{key}_auto_linked", False)))
                self.table.setItem(row, column, item)
        self.table.blockSignals(False)
        if lines:
            self.table.selectRow(0)
        self.update_preview_lyric()

    def refresh_rows(self):
        old = []
        for row in range(self.table.rowCount()):
            start_item = self.table.item(row, 1)
            end_item = self.table.item(row, 2)
            old.append({
                "start": start_item.text() if start_item else "",
                "end": end_item.text() if end_item else "",
                "start_auto_linked": bool(start_item.data(Qt.UserRole)) if start_item else False,
                "end_auto_linked": bool(end_item.data(Qt.UserRole)) if end_item else False,
            })
        lines = self.text.toPlainText().splitlines()
        timings = []
        try:
            for row in range(len(lines)):
                previous = old[row] if row < len(old) else {}
                timings.append({
                    "start": self._parse_optional(previous.get("start", "")),
                    "end": self._parse_optional(previous.get("end", "")),
                    "start_auto_linked": previous.get("start_auto_linked", False),
                    "end_auto_linked": previous.get("end_auto_linked", False),
                })
        except ValueError:
            QMessageBox.warning(self, "시간 형식 오류", "시작/종료 시간은 숫자 초 단위로 입력하세요.")
            return
        self._set_rows(lines, timings)
        self.status.setText(f"가사 {len(lines)}줄을 목록에 반영했습니다.")

    @staticmethod
    def _parse_optional(value: str):
        value = (value or "").strip()
        return None if not value else float(value)

    def _set_timing_value(self, row: int, key: str, seconds: float, auto_linked: bool):
        column = 1 if key == "start" else 2
        item = self.table.item(row, column)
        if item is None:
            item = QTableWidgetItem()
            self.table.setItem(row, column, item)
        self._sync_update = True
        item.setText(f"{seconds:.3f}")
        item.setData(Qt.UserRole, bool(auto_linked))
        self._sync_update = False

    def _timing_value(self, row: int, key: str):
        column = 1 if key == "start" else 2
        item = self.table.item(row, column)
        try:
            return self._parse_optional(item.text() if item else "")
        except ValueError:
            return None

    def _on_timing_item_changed(self, item):
        if not self._sync_update and item.column() in (1, 2):
            # A user edit converts an automatically linked value into an independent manual value.
            item.setData(Qt.UserRole, False)
        self.refresh_tc_monitor_timeline()
        self.update_preview_lyric()

    def set_current_time(self, key: str):
        row = self.table.currentRow()
        if row < 0:
            self.status.setText("먼저 싱크를 지정할 가사 행을 선택하세요.")
            return
        seconds = self.player.position() / 1000.0
        self._set_timing_value(row, key, seconds, False)
        linked_message = ""

        if self.auto_link_checkbox.isChecked() and key == "start" and row > 0:
            previous_end = self.table.item(row - 1, 2)
            previous_start = self._timing_value(row - 1, "start")
            may_update = (
                previous_end is not None
                and (not previous_end.text().strip() or bool(previous_end.data(Qt.UserRole)))
            )
            if may_update and (previous_start is None or previous_start < seconds):
                self._set_timing_value(row - 1, "end", seconds, True)
                linked_message = f" · 앞 {row:03d}번 종료도 연결"
            elif may_update:
                linked_message = " · 앞 줄 시간 역전으로 자동 연결 생략"

        elif self.auto_link_checkbox.isChecked() and key == "end" and row < self.table.rowCount() - 1:
            next_start = self.table.item(row + 1, 1)
            next_end = self._timing_value(row + 1, "end")
            may_update = (
                next_start is not None
                and (not next_start.text().strip() or bool(next_start.data(Qt.UserRole)))
            )
            if may_update and (next_end is None or next_end > seconds):
                self._set_timing_value(row + 1, "start", seconds, True)
                linked_message = f" · 다음 {row + 2:03d}번 시작도 연결"
            elif may_update:
                linked_message = " · 다음 줄 시간 역전으로 자동 연결 생략"

        self.table.setCurrentCell(row, 1 if key == "start" else 2)
        self.status.setText(
            f"{row + 1:03d}번 가사 {('시작' if key == 'start' else '종료')} 지정: "
            f"{seconds:.3f}초{linked_message}"
        )
        self.update_preview_lyric()
        self.refresh_tc_monitor_timeline()

    def seek_to_selected_line(self):
        row = self.table.currentRow()
        if row < 0:
            self.status.setText("먼저 이동할 가사 행을 선택하세요.")
            return
        item = self.table.item(row, 1)
        if item is None or not item.text().strip():
            self.status.setText("선택한 가사에 시작 시간이 아직 지정되지 않았습니다.")
            return
        try:
            position = int(round(float(item.text()) * 1000))
        except ValueError:
            self.status.setText("시작 시간 값이 숫자가 아닙니다.")
            return
        self.player.setPosition(max(0, position))
        self.status.setText(f"{row + 1:03d}번 가사 시작 위치로 이동했습니다.")

    def update_preview_lyric(self):
        position = self.player.position() / 1000.0
        active_text = ""
        for row in range(self.table.rowCount()):
            start_item = self.table.item(row, 1)
            end_item = self.table.item(row, 2)
            text_item = self.table.item(row, 0)
            if not start_item or not end_item or not text_item:
                continue
            try:
                start = float(start_item.text())
                end = float(end_item.text())
            except (ValueError, TypeError):
                continue
            if start <= position < end:
                active_text = text_item.text()
                break
        self.preview_lyric.setText(active_text)
        if self.tc_monitor is not None:
            self.tc_monitor.update_state(
                self.player.position(), active_text, self.preview_beat.text()
            )

    def _current_lyric_cues(self):
        cues = []
        for row in range(self.table.rowCount()):
            text_item = self.table.item(row, 0)
            start_item = self.table.item(row, 1)
            end_item = self.table.item(row, 2)
            if text_item is None or start_item is None or end_item is None:
                continue
            try:
                start = int(round(float(start_item.text()) * 1000))
                end = int(round(float(end_item.text()) * 1000))
            except (ValueError, TypeError):
                continue
            if start >= 0 and end > start:
                cues.append((start, end, text_item.text()))
        return cues

    def refresh_tc_monitor_timeline(self):
        if self.tc_monitor is not None:
            self.tc_monitor.update_timeline(
                self._current_lyric_cues(), self._beat_cues
            )

    def open_tc_monitor(self):
        if self.tc_monitor is None:
            self.tc_monitor = TCCueMonitorDialog(
                self, seek_callback=self.player.setPosition
            )
        self.refresh_tc_monitor_timeline()
        self.update_position(self.player.position())
        self.tc_monitor.show()
        self.tc_monitor.raise_()
        self.tc_monitor.activateWindow()

    def update_position(self, position: int):
        if not self._seeking:
            self.seek_slider.setValue(position)
        self.time_label.setText(
            f"{self._format_time(position)} / {self._format_time(self.player.duration())}"
        )
        self.update_preview_lyric()
        cue_index = bisect_right(self._beat_starts, position) - 1
        beat_text = ""
        if cue_index >= 0:
            start, end, text = self._beat_cues[cue_index]
            if start <= position < end:
                beat_text = text
        if beat_text != self._last_beat_text:
            self.preview_beat.setText(beat_text)
            self._last_beat_text = beat_text
        if self.tc_monitor is not None:
            active_lyric = self.preview_lyric.text()
            self.tc_monitor.update_state(position, active_lyric, beat_text)

    def update_duration(self, duration: int):
        self._duration_ms = duration
        self.seek_slider.setRange(0, max(0, duration))
        self.update_position(self.player.position())

    @staticmethod
    def _format_time(milliseconds: int) -> str:
        total_seconds, ms = divmod(max(0, milliseconds), 1000)
        minutes, seconds = divmod(total_seconds, 60)
        hours, minutes = divmod(minutes, 60)
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}.{ms:03d}"

    def toggle_playback(self):
        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.player.pause()
        else:
            self.player.play()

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
                f"{self._format_time(value)} / {self._format_time(self.player.duration())}"
            )

    def player_error(self, error, message):
        if error != QMediaPlayer.Error.NoError:
            self.video_status.setText(f"영상 재생 오류: {message}")

    def save(self):
        lines = self.text.toPlainText().splitlines()
        if len(lines) != self.table.rowCount():
            QMessageBox.information(
                self, "가사 목록 갱신 필요",
                "가사 줄 수가 변경되었습니다. 먼저 TXT 내용으로 가사 목록 갱신을 눌러주세요."
            )
            return
        timings = []
        try:
            for row, line in enumerate(lines):
                start_text = self.table.item(row, 1).text() if self.table.item(row, 1) else ""
                end_text = self.table.item(row, 2).text() if self.table.item(row, 2) else ""
                start = self._parse_optional(start_text)
                end = self._parse_optional(end_text)
                for label, value in (("시작", start), ("종료", end)):
                    if value is not None and (
                        not math.isfinite(value) or value < 0 or value > self.analysis.duration + 0.05
                    ):
                        raise ValueError(f"{row + 1}번 가사의 {label} 시간이 올바르지 않습니다.")
                if start is not None and end is not None and end <= start:
                    raise ValueError(f"{row + 1}번 가사의 종료 시간은 시작 시간보다 늦어야 합니다.")
                start_item = self.table.item(row, 1)
                end_item = self.table.item(row, 2)
                timings.append({
                    "start": start,
                    "end": end,
                    "start_auto_linked": bool(start_item.data(Qt.UserRole)) if start_item else False,
                    "end_auto_linked": bool(end_item.data(Qt.UserRole)) if end_item else False,
                })
            srt = build_lyrics_srt(lines, timings, self.analysis.duration)
            self.files["txt"].parent.mkdir(parents=True, exist_ok=True)
            self.files["txt"].write_text(self.text.toPlainText().rstrip("\n") + "\n", encoding="utf-8")
            payload = {
                "format": "beat-grid-analyzer-lyrics",
                "schema_version": 1,
                "analysis_project": str(self.project_path.resolve()),
                "media_path": str(self.analysis.path.resolve()),
                "time_basis": "media",
                "lines": lines,
                "timings": timings,
            }
            temporary = self.files["json"].with_suffix(self.files["json"].suffix + ".tmp")
            temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            temporary.replace(self.files["json"])
            self.files["srt"].write_text(srt, encoding="utf-8")
        except (OSError, ValueError, TypeError) as error:
            QMessageBox.warning(self, "가사 저장 실패", str(error))
            return
        active_count = sum(1 for item in timings if item["start"] is not None and item["end"] is not None)
        self.status.setText(
            f"저장 완료: TXT {self.files['txt'].name} / SRT {active_count}개 항목 생성"
        )
        QMessageBox.information(
            self, "가사 저장 완료",
            f"가사 원문과 싱크 정보를 저장했습니다.\n\n"
            f"TXT: {self.files['txt']}\nJSON: {self.files['json']}\nSRT: {self.files['srt']}\n\n"
            "시작과 종료가 모두 입력된 가사만 SRT에 출력됩니다. 한쪽만 지정한 임시 싱크도 JSON에 저장됩니다."
        )
        self.accept()

    def _shutdown_media(self):
        """Stop playback and release media resources on every dialog exit path."""
        if self._media_shutdown:
            return
        self._media_shutdown = True

        self.player.stop()
        self.player.setSource(QUrl())
        self.player.setVideoOutput(None)
        self.player.setAudioOutput(None)
        self._temporary.cleanup()

    def done(self, result):
        # accept() and reject() call done() without necessarily sending
        # closeEvent(), so stop playback here as well as on window-close.
        self._shutdown_media()
        super().done(result)

    def closeEvent(self, event):
        self._shutdown_media()
        super().closeEvent(event)
