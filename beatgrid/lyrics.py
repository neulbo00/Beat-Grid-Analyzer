from __future__ import annotations

import json
import math
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QMessageBox,
    QPushButton, QTableWidget, QTableWidgetItem, QTextEdit, QVBoxLayout,
)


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


class LyricsEditorDialog(QDialog):
    """Simple line-based lyric and media-relative timing editor embedded in the analyzer."""

    def __init__(self, analysis, project_path: str | Path, parent=None):
        super().__init__(parent)
        self.analysis = analysis
        self.project_path = Path(project_path)
        self.files = lyrics_file_paths(project_path)
        self.setWindowTitle(f"가사 편집 및 싱크 | {analysis.path.name}")
        self.resize(900, 650)

        root = QVBoxLayout(self)
        root.addWidget(QLabel(
            "TXT의 줄바꿈을 그대로 사용합니다. 각 줄의 시작/종료는 영상 시작 기준 초입니다."
        ))
        self.text = QTextEdit()
        self.text.setPlaceholderText("가사를 붙여넣으세요. 한 줄이 SRT 한 항목이 됩니다.")
        root.addWidget(QLabel("가사 원문"))
        root.addWidget(self.text, 1)

        controls = QHBoxLayout()
        self.refresh_btn = QPushButton("TXT 내용으로 가사 목록 갱신")
        controls.addWidget(self.refresh_btn)
        controls.addWidget(QLabel("시간 입력: 초 단위 (예: 12.450)"))
        controls.addStretch(1)
        root.addLayout(controls)

        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["가사", "시작(초)", "종료(초)"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setColumnWidth(0, 520)
        root.addWidget(self.table, 2)

        self.status = QLabel("")
        root.addWidget(self.status)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Save).setText("TXT / 싱크 / SRT 저장")
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

        self.refresh_btn.clicked.connect(self.refresh_rows)
        self._load_existing()

    def _load_existing(self):
        lines = []
        timings = []
        if self.files["txt"].is_file():
            lines = self.files["txt"].read_text(encoding="utf-8-sig").splitlines()
        if self.files["json"].is_file():
            try:
                payload = json.loads(self.files["json"].read_text(encoding="utf-8"))
                if not isinstance(payload, dict) or payload.get("format") != "beat-grid-analyzer-lyrics":
                    self.status.setText("가사 싱크 파일 형식이 올바르지 않습니다. TXT를 기준으로 다시 구성하세요.")
                elif payload.get("media_path") and Path(payload["media_path"]).resolve() != self.analysis.path.resolve():
                    self.status.setText("다른 원본 미디어에 연결된 싱크 파일입니다. 시간값은 불러오지 않습니다.")
                else:
                    candidate = payload.get("timings", [])
                    timings = candidate if isinstance(candidate, list) else []
            except (OSError, json.JSONDecodeError, TypeError, ValueError):
                self.status.setText("기존 가사 싱크 파일을 읽지 못했습니다. TXT를 기준으로 다시 구성하세요.")
        self.text.setPlainText("\n".join(lines))
        self._set_rows(lines, timings)

    def _set_rows(self, lines: list[str], timings: list[dict] | None = None):
        timings = timings or []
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
                self.table.setItem(row, column, item)

    def refresh_rows(self):
        old = []
        for row in range(self.table.rowCount()):
            old.append({
                "start": self.table.item(row, 1).text() if self.table.item(row, 1) else "",
                "end": self.table.item(row, 2).text() if self.table.item(row, 2) else "",
            })
        lines = self.text.toPlainText().splitlines()
        timings = []
        try:
            for row in range(len(lines)):
                previous = old[row] if row < len(old) else {}
                timings.append({
                    "start": self._parse_optional(previous.get("start", "")),
                    "end": self._parse_optional(previous.get("end", "")),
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
                if (start is None) != (end is None):
                    raise ValueError(f"{row + 1}번 가사는 시작과 종료 시간을 모두 입력하거나 모두 비워야 합니다.")
                if start is not None and (
                    start < 0 or end <= start or end > self.analysis.duration + 0.05
                ):
                    raise ValueError(f"{row + 1}번 가사의 시간 범위가 올바르지 않습니다.")
                timings.append({"start": start, "end": end})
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
        active_count = sum(1 for item in timings if item["start"] is not None)
        self.status.setText(
            f"저장 완료: TXT {self.files['txt'].name} / SRT {active_count}개 항목 생성"
        )
        QMessageBox.information(
            self, "가사 저장 완료",
            f"가사 원문과 싱크 정보를 저장했습니다.\n\n"
            f"TXT: {self.files['txt']}\nJSON: {self.files['json']}\nSRT: {self.files['srt']}\n\n"
            "시간을 입력한 가사만 SRT에 출력됩니다."
        )
        self.accept()
