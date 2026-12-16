from __future__ import annotations

import json
import logging
import os
import sys
import tempfile
from pathlib import Path
from threading import Event

from PySide6.QtCore import Qt, QThread, Signal, QSettings
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
    QGridLayout,
    QGroupBox,
    QHeaderView,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QInputDialog,
    QProgressBar,
    QPushButton,
    QSplitter,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QToolButton,
    QVBoxLayout,
    QHBoxLayout,
    QWidget,
)

from .analyzer import (
    AnalysisCancelled, SUPPORTED_EXTS, VIDEO_EXTS, _load_audio, analyze, export_analysis, read_overrides,
    analysis_project_path, load_analysis_project, save_analysis_project,
)
from .segments import detect_clip_segments, format_hms, parse_time_input
from .subtitle_burner import burn_subtitles, matching_project_path
from .burn_control import BurnControl, BurnCancelled
from .lyrics import LyricsEditorDialog
from .preview import PreviewDialog
from .version import VERSION
from .theme import BURN_DIALOG_STYLESHEET, SEGMENT_TABLE_EDIT_STYLESHEET
from .waveform_widget import WaveformCacheWorker, WaveformPanel
from .user_settings import (
    DEFAULT_USER_SETTINGS, SETTINGS_ORGANIZATION, SETTINGS_APPLICATION,
    load_user_settings, save_user_settings,
)
from .review_dataset import record_first_beat_change, record_vocal_changes


class PersistentLogTextEdit(QTextEdit):
    """Keep the existing GUI log visible and mirror it to the rotating file log."""

    def append(self, text: str):
        super().append(text)
        logging.getLogger("beatgrid.gui").info("%s", text)


class SegmentDetectWorker(QThread):
    completed = Signal(str, object, str)

    def __init__(self, path: str, parent=None):
        super().__init__(parent)
        self.path = path
        self.cancel_event = Event()

    def request_cancel(self):
        self.cancel_event.set()

    def run(self):
        temporary_path = None
        try:
            y, sr, temporary_path = _load_audio(Path(self.path), self.cancel_event.is_set)
            segments = detect_clip_segments(
                y, sr, cancel_check=self.cancel_event.is_set
            )
            self.completed.emit(self.path, segments, "")
        except Exception as error:
            self.completed.emit(self.path, None, str(error))
        finally:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)


class Worker(QThread):
    message = Signal(str)
    done = Signal(object, bool)

    def __init__(self, paths: list[str], settings: dict):
        super().__init__()
        self.paths = paths
        self.settings = settings
        self.cancel_event = Event()

    def request_cancel(self):
        self.cancel_event.set()

    def run(self):
        results = []
        total = len(self.paths)
        cancelled = False
        for index, path in enumerate(self.paths, start=1):
            if self.cancel_event.is_set():
                cancelled = True
                break
            self.message.emit(f"[{index}/{total}] 분석 중: {Path(path).name}")
            self.message.emit(
                "분석 설정 적용: "
                f"묶음당 원본 {self.settings['group_beats']}박 / "
                f"한 줄 {self.settings['beats_per_line']}개"
            )
            try:
                path_obj = Path(path)
                override = read_overrides(path_obj.parent).get(path_obj.name, {})
                if isinstance(override, (int, float)):
                    override = {"bpm": override}
                if not isinstance(override, dict):
                    override = {}
                file_segments = (
                    self.settings.get("segments_by_path", {}).get(path)
                    if isinstance(self.settings.get("segments_by_path"), dict)
                    else self.settings.get("segments")
                )
                analysis = analyze(
                    path,
                    bpm=override.get("bpm", self.settings["bpm"]),
                    offset=override.get("offset", self.settings["offset"]),
                    bpm_range_start=override.get(
                        "bpm_range_start", self.settings["bpm_range_start"]
                    ),
                    bpm_range_duration=override.get(
                        "bpm_range_duration", self.settings["bpm_range_duration"]
                    ),
                    sensitivity=self.settings["sensitivity"],
                    min_run=self.settings["min_run"],
                    cancel_check=self.cancel_event.is_set,
                    tc_fallback_mode=self.settings.get("tc_fallback_mode", "DF"),
                    segments=file_segments,
                )
                if self.cancel_event.is_set():
                    raise AnalysisCancelled("분석 중단 요청을 처리했습니다.")
                output_dir = Path(path).parent / "output_timecodes"
                outputs = export_analysis(
                    analysis,
                    output_dir,
                    self.settings["beats_per_line"],
                    self.settings.get("srt_time_basis", "media"),
                    self.settings["group_beats"],
                )
                project_file = analysis_project_path(analysis, output_dir)
                try:
                    save_analysis_project(
                        analysis,
                        project_file,
                        {
                            "beats_per_line": self.settings["beats_per_line"],
                            "group_beats": self.settings["group_beats"],
                            "srt_time_basis": self.settings.get("srt_time_basis", "media"),
                        },
                    )
                    outputs.append(project_file)
                    self.message.emit(f"분석 프로젝트 저장: {project_file.name}")
                except Exception as project_error:
                    self.message.emit(
                        f"경고: 분석 결과 출력은 완료했지만 프로젝트 저장 실패: {project_error}"
                    )
                results.append((analysis, outputs, None))
                if analysis.segments and len(analysis.segments) > 1:
                    seg_desc = ", ".join(
                        f"{s['label']}({s['bpm']:.1f} BPM)" for s in analysis.segments
                    )
                    self.message.emit(
                        f"완료(다중 구간 {len(analysis.segments)}개): {Path(path).name} / "
                        f"{seg_desc} / 총 {len(analysis.vocal_flags)}박"
                    )
                else:
                    self.message.emit(
                        f"완료: {Path(path).name} / BPM {analysis.bpm:.2f}"
                        f" / {len(analysis.vocal_flags)}박"
                    )
                verif = analysis.first_beat_verification or {}
                if verif.get("status") == "ok":
                    self.message.emit(
                        f"첫 박 검증[{verif.get('confidence', '?')}]: {verif.get('reason', '')}"
                    )
                diagnostics = analysis.bpm_diagnostics or {}
                if diagnostics.get("status") == "ok":
                    summaries = []
                    for candidate in diagnostics.get("candidates", [])[:5]:
                        phase_stability = candidate.get("phase_stability")
                        phase_text = (
                            f"{phase_stability:.2f}"
                            if isinstance(phase_stability, (int, float)) else "n/a"
                        )
                        local_bpms = " | ".join(
                            "/".join(f"{value:.1f}" for value in section[:3])
                            if section else "-"
                            for section in candidate.get("segment_peak_bpm", [])
                        )
                        multiband = diagnostics.get("multi_band", {})
                        band_candidates = multiband.get("candidates", [])
                        band_match = next(
                            (
                                item for item in band_candidates
                                if abs(float(item.get("bpm", -999.0)) - float(candidate["bpm"])) < 0.011
                            ),
                            None,
                        )
                        band_text = ""
                        if band_match is not None:
                            band_text = (
                                f", 대역ACF>0.10 {band_match.get('supported_band_count', 0)}/4"
                                f", 대역정렬 {band_match.get('mean_band_alignment', 0.0):.2f}"
                            )
                            group_values = {key: [] for key in ("2", "3", "4", "8")}
                            for band_data in band_match.get("bands", {}).values():
                                hierarchy = band_data.get("metrical_hierarchy", {})
                                for group, metrics in hierarchy.get("groups", {}).items():
                                    if group in group_values:
                                        value = metrics.get("accent_contrast")
                                        if isinstance(value, (int, float)):
                                            group_values[group].append(value)
                            group_text = " ".join(
                                f"{group}:{sum(values) / len(values):.2f}"
                                for group, values in group_values.items() if values
                            )
                            if group_text:
                                band_text += f", 박묶음 악센트 대비[{group_text}]"
                        summaries.append(
                            f"{candidate['bpm']:.2f} "
                            f"(ACF {candidate['acf_periodicity']:.3f}, "
                            f"구간편차 {candidate['segment_spread']:.3f}, "
                            f"위상안정 {phase_text}{band_text}, 구간BPM {local_bpms})"
                        )
                    self.message.emit(
                        f"Shadow BPM 진단(정답 판정 아님, 현재 {diagnostics.get('reference_bpm', analysis.bpm):.2f}): "
                        + " / ".join(summaries)
                    )
                elif diagnostics:
                    self.message.emit(
                        f"Shadow BPM 진단: {diagnostics.get('status', '결과 없음')}"
                    )
                phase = analysis.first_beat_diagnostics or {}
                if phase.get("status") == "ok":
                    self.message.emit(
                        "자동 첫 박 후보 위상 참고: 평균 onset 지지 "
                        f"{phase['mean_onset_support']:.3f} / "
                        f"중앙 onset 거리 "
                        f"{phase['median_nearest_onset_distance_seconds']:.3f}초"
                    )
                if analysis.srt_export_warning:
                    self.message.emit(analysis.srt_export_warning)
                elif self.settings.get("srt_time_basis") == "source":
                    self.message.emit(
                        f"원본 TC 기준 SRT: {analysis.source_start_timecode} "
                        f"({analysis.timecode_mode})"
                    )
                if analysis.music_start is not None:
                    self.message.emit(
                        f"음악 시작 자동 감지: {analysis.music_start:.3f}초"
                        f" / 박 주기성 점수 {analysis.music_start_score:.2f}"
                    )
                else:
                    self.message.emit(
                        "음악 시작 자동 감지: 신뢰 가능한 후보 없음 "
                        "/ 기존 첫 박 추정 방식으로 처리"
                    )
                effective_offset = override.get(
                    "offset", self.settings["offset"]
                )
                if effective_offset is None:
                    self.message.emit(
                        f"첫 박 자동 추정: {analysis.detected_first_beat:.3f}초"
                    )
                else:
                    self.message.emit(
                        f"수동 첫 박 Offset 적용: {analysis.offset:.3f}초"
                    )
                if analysis.video_fps is not None:
                    self.message.emit(
                        f"영상 메타데이터: {analysis.video_fps:.6f}fps / "
                        f"{analysis.timecode_mode} / {analysis.timecode_source}"
                        + (f" / 시작 TC {analysis.source_start_timecode}" if analysis.source_start_timecode else " / 시작 TC 미판독")
                    )
                elif Path(path).suffix.lower() in {".mp4", ".mov", ".mkv", ".avi", ".mxf", ".mts", ".m2ts", ".ts", ".m4v"}:
                    self.message.emit(
                        f"영상 메타데이터: 프레임레이트 판독 불가 / "
                        f"{analysis.timecode_mode} / {analysis.timecode_source}"
                    )
            except AnalysisCancelled:
                cancelled = True
                self.message.emit(
                    f"중단됨: {Path(path).name} (현재 파일 결과는 출력하지 않음)"
                )
                break
            except Exception as error:
                results.append((None, [], f"{Path(path).name}: {error}"))
                self.message.emit(f"실패: {Path(path).name}: {error}")
        if self.cancel_event.is_set():
            cancelled = True
        self.done.emit(results, cancelled)


class BurnBatchWorker(QThread):
    progress = Signal(int, int)
    item_started = Signal(int)
    item_finished = Signal(int, object, object)
    done = Signal(object)

    def __init__(self, jobs: list[tuple[str, str]], control: BurnControl, parent=None):
        super().__init__(parent)
        self.jobs = jobs
        self.control = control

    def run(self):
        results = []
        total = len(self.jobs)
        for index, (video_path, project_path) in enumerate(self.jobs):
            if not self.control.wait_until_resumed():
                break
            self.item_started.emit(index)
            output_path = None
            error_text = None
            try:
                output_path = burn_subtitles(
                    video_path,
                    project_path,
                    lambda value, current=index: self.progress.emit(current, value),
                    self.control,
                )
                output_path = str(output_path)
            except BurnCancelled as error:
                error_text = f"중단: {error}"
            except Exception as error:
                error_text = str(error)
            results.append((video_path, output_path, error_text))
            self.item_finished.emit(index, output_path, error_text)
            if self.control.stop_requested:
                break
        if self.control.stop_requested:
            for index in range(len(results), total):
                video_path, _project_path = self.jobs[index]
                message = "중단: 사용자 요청으로 대기 작업을 건너뛰었습니다."
                results.append((video_path, None, message))
                self.item_finished.emit(index, None, message)
        self.done.emit(results)


class BurnBatchDialog(QDialog):
    started = Signal()
    completed = Signal(object)

    def __init__(self, jobs: list[tuple[str, str]], parent=None):
        super().__init__(parent)
        self.jobs = jobs
        self.results = []
        self.control = BurnControl()
        self.setWindowTitle("복수 파일 번인")
        self.resize(760, 520)
        self.setStyleSheet(BURN_DIALOG_STYLESHEET)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(
            f"선택한 동영상 {len(jobs)}개를 순서대로 번인합니다. "
            "동시에 여러 파일을 인코딩하지 않아 PC 부하를 줄입니다."
        ))

        self.queue = QListWidget()
        self.queue_items = []
        for video_path, project_path in jobs:
            item = QListWidgetItem(f"{Path(video_path).name}  |  대기")
            item.setToolTip(
                f"원본: {video_path}\n분석 프로젝트: {project_path}"
            )
            self.queue.addItem(item)
            self.queue_items.append(item)
        layout.addWidget(self.queue, 1)

        self.current_label = QLabel("번인 대기")
        layout.addWidget(self.current_label)
        self.current_progress = QProgressBar()
        self.current_progress.setRange(0, 100)
        self.current_progress.setValue(0)
        layout.addWidget(self.current_progress)

        self.total_label = QLabel(f"전체 진행률: 0 / {len(jobs)}")
        layout.addWidget(self.total_label)
        self.total_progress = QProgressBar()
        self.total_progress.setRange(0, 100)
        self.total_progress.setValue(0)
        layout.addWidget(self.total_progress)

        self.log = PersistentLogTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumHeight(105)
        layout.addWidget(self.log)

        controls = QHBoxLayout()
        self.pause_button = QPushButton("일시정지")
        self.pause_button.setEnabled(False)
        self.pause_button.clicked.connect(self.toggle_pause)
        self.stop_button = QPushButton("번인 중단")
        self.stop_button.setEnabled(False)
        self.stop_button.clicked.connect(self.stop_burn)
        self.close_button = QPushButton("닫기")
        self.close_button.setEnabled(False)
        self.close_button.clicked.connect(self.close)
        controls.addWidget(self.pause_button)
        controls.addWidget(self.stop_button)
        controls.addStretch(1)
        controls.addWidget(self.close_button)
        layout.addLayout(controls)

        self.worker = BurnBatchWorker(jobs, self.control, self)
        self.worker.item_started.connect(self._item_started)
        self.worker.progress.connect(self._progress_changed)
        self.worker.item_finished.connect(self._item_finished)
        self.worker.done.connect(self._worker_done)
        self.worker.finished.connect(self._thread_finished)

    def start(self):
        self.pause_button.setEnabled(True)
        self.stop_button.setEnabled(True)
        self.started.emit()
        self.worker.start()

    def toggle_pause(self):
        try:
            if self.control.paused:
                self.control.resume()
                self.pause_button.setText("일시정지")
                self.current_label.setText("번인 재개")
                self.log.append("번인 재개")
            else:
                self.control.pause()
                self.pause_button.setText("재개")
                self.current_label.setText("번인 일시정지")
                self.log.append("번인 일시정지")
        except Exception as error:
            QMessageBox.warning(self, "번인 제어 실패", str(error))

    def stop_burn(self):
        if self.control.stop_requested:
            return
        answer = QMessageBox.question(
            self, "번인 중단",
            "현재 인코딩을 중단하고 대기 중인 나머지 번인도 건너뛸까요?\n"
            "이미 완료된 영상은 유지됩니다.",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if answer != QMessageBox.Yes:
            return
        try:
            self.control.request_stop()
            self.stop_button.setEnabled(False)
            self.pause_button.setEnabled(False)
            self.current_label.setText("번인 중단 요청")
            self.log.append("번인 중단 요청: 현재 파일 정리 후 대기 작업을 건너뜁니다.")
        except Exception as error:
            QMessageBox.warning(self, "번인 중단 실패", str(error))

    def _item_started(self, index: int):
        video_path = self.jobs[index][0]
        self.current_label.setText(
            f"[{index + 1}/{len(self.jobs)}] 번인 중: {Path(video_path).name}"
        )
        self.current_progress.setValue(0)
        self.queue_items[index].setText(
            f"{Path(video_path).name}  |  번인 중"
        )

    def _progress_changed(self, index: int, value: int):
        self.current_progress.setValue(value)
        total = len(self.jobs)
        overall = int((index * 100 + value) / total) if total else 100
        self.total_progress.setValue(overall)
        self.total_label.setText(
            f"전체 진행률: {index + 1} / {total}개 처리 중"
        )

    def _item_finished(self, index: int, output_path, error_text):
        video_path = self.jobs[index][0]
        total = len(self.jobs)
        self.current_progress.setValue(100)
        self.total_progress.setValue(
            int((index + 1) * 100 / total) if total else 100
        )
        self.total_label.setText(
            f"처리 완료: {index + 1} / {total}개"
        )
        if error_text and str(error_text).startswith("중단:"):
            self.queue_items[index].setText(
                f"{Path(video_path).name}  |  중단"
            )
            self.queue_items[index].setToolTip(
                f"원본: {video_path}\n상태: {error_text}"
            )
            self.log.append(f"중단: {Path(video_path).name}")
        elif error_text:
            self.queue_items[index].setText(
                f"{Path(video_path).name}  |  실패"
            )
            self.queue_items[index].setToolTip(
                f"원본: {video_path}\n오류: {error_text}"
            )
            self.log.append(
                f"실패: {Path(video_path).name}\n{error_text}"
            )
        else:
            self.queue_items[index].setText(
                f"{Path(video_path).name}  |  완료"
            )
            self.queue_items[index].setToolTip(
                f"원본: {video_path}\n출력: {output_path}"
            )
            self.log.append(f"완료: {output_path}")

    def _worker_done(self, results):
        self.results = results

    def _thread_finished(self):
        success_count = sum(1 for _source, output, error in self.results if output and not error)
        cancelled_count = sum(1 for _source, output, error in self.results if error and str(error).startswith("중단:"))
        failure_count = len(self.results) - success_count - cancelled_count
        self.current_label.setText("일괄 번인 작업 종료")
        self.current_progress.setValue(100)
        self.total_progress.setValue(100)
        self.total_label.setText(
            f"전체 종료: 성공 {success_count} / 실패 {failure_count} / 중단 {cancelled_count} / 전체 {len(self.jobs)}"
        )
        self.pause_button.setEnabled(False)
        self.stop_button.setEnabled(False)
        self.close_button.setEnabled(True)
        self.pause_button.setText("일시정지")
        self.completed.emit(self.results)

    def closeEvent(self, event):
        if self.worker.isRunning():
            event.ignore()
            return
        super().closeEvent(event)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"Beat Grid Analyzer v{VERSION} | 가사지용 비트 분석기")
        self.resize(1250, 820)
        self.paths: list[str] = []
        self.last_results = []
        self.analysis_project_files = {}
        self.analysis_output_settings = {}
        self.beats_per_line = 8
        self.worker = None
        self.burn_dialog = None
        self.selected_first_beat_row = None
        self.waveform_worker = None
        self.waveform_worker_path = None
        self.waveform_worker_result = None
        self.segment_worker = None
        self._recommended_first_beat_row: int | None = None
        self.file_segments: dict[str, dict] = {}
        self._active_segment_path: str | None = None

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)

        toolbar = QHBoxLayout()
        self.add_files_btn = QPushButton("파일 추가")
        self.add_folder_btn = QPushButton("폴더 추가")
        self.remove_btn = QPushButton("선택 제거")
        self.clear_btn = QPushButton("목록 비우기")
        for button in (
            self.add_files_btn, self.add_folder_btn,
            self.remove_btn, self.clear_btn,
        ):
            toolbar.addWidget(button)
        self.window_size_lock_btn = QPushButton("창 크기 고정")
        self.window_size_lock_btn.setCheckable(True)
        self.window_size_lock_btn.setToolTip(
            "현재 분석기 창의 가로·세로 크기를 고정하거나 다시 조절할 수 있게 합니다."
        )
        toolbar.addWidget(self.window_size_lock_btn)
        root.addLayout(toolbar)

        splitter = QSplitter(Qt.Horizontal)
        self.main_splitter = splitter

        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        file_header = QHBoxLayout()
        file_header.addWidget(QLabel("파일 목록 (선택한 파일만 분석)"))
        self.select_all_btn = QPushButton("전체 선택")
        self.deselect_all_btn = QPushButton("선택 해제")
        file_header.addWidget(self.select_all_btn)
        file_header.addWidget(self.deselect_all_btn)
        left_layout.addLayout(file_header)

        self.file_list = QListWidget()
        self.file_list.setSelectionMode(QListWidget.ExtendedSelection)
        left_layout.addWidget(self.file_list, 1)

        self.file_selection_label = QLabel("선택된 파일 없음 (분석할 파일을 클릭하세요)")
        self.file_selection_label.setWordWrap(True)
        left_layout.addWidget(self.file_selection_label)
        splitter.addWidget(left_panel)

        right = QWidget()
        right_layout = QVBoxLayout(right)

        self.settings_toggle = QToolButton()
        self.settings_toggle.setText("분석 설정")
        self.settings_toggle.setCheckable(True)
        self.settings_toggle.setChecked(False)
        self.settings_toggle.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        self.settings_toggle.setArrowType(Qt.RightArrow)

        self.settings_container = QWidget()
        self.settings_container.setVisible(False)
        settings_layout = QVBoxLayout(self.settings_container)
        settings_layout.setContentsMargins(0, 0, 0, 0)

        settings = QGroupBox("기본 분석값")
        form = QGridLayout(settings)
        form.setHorizontalSpacing(12)
        form.setVerticalSpacing(6)
        self.bpm = QDoubleSpinBox()
        self.bpm.setRange(0, 300)
        self.bpm.setDecimals(2)
        self.bpm.setSpecialValueText("자동")
        self.offset = QDoubleSpinBox()
        self.offset.setRange(-1, 86400)
        self.offset.setDecimals(3)
        self.offset.setSpecialValueText("자동")
        # QDoubleSpinBox otherwise starts at 0, which the analysis worker
        # interprets as an explicit manual first-beat offset.
        self.offset.setValue(-1)
        self.bpm_range_start = QDoubleSpinBox()
        self.bpm_range_start.setRange(0, 86400)
        self.bpm_range_start.setDecimals(3)
        self.bpm_range_duration = QDoubleSpinBox()
        self.bpm_range_duration.setRange(0, 86400)
        self.bpm_range_duration.setDecimals(3)
        self.bpm_range_duration.setSpecialValueText("파일 끝까지")
        self.beats = QSpinBox()
        self.beats.setRange(1, 32)
        self.beats.setValue(8)
        self.sensitivity = QDoubleSpinBox()
        self.sensitivity.setRange(0.3, 1.5)
        self.sensitivity.setSingleStep(0.05)
        self.sensitivity.setValue(0.85)
        self.group_beats = QComboBox()
        self.group_beats.addItem("2박", 2)
        self.group_beats.addItem("4박", 4)
        self.group_beats.setCurrentIndex(self.group_beats.findData(4))
        self.group_beats.setToolTip(
            "원본 박 몇 개를 하나의 묶음으로 표시할지 결정합니다."
        )
        self.min_run = QSpinBox()
        self.min_run.setRange(1, 16)
        self.min_run.setValue(2)
        self.min_run.setToolTip(
            "보컬/반주 자동 판정에서 이 값보다 짧게 이어진 구간을 정리합니다. "
            "표시 그룹의 박 수와는 별개입니다."
        )

        self.tc_fallback = QComboBox()
        self.tc_fallback.addItem("판별 불가 시 DF (기본)", "DF")
        self.tc_fallback.addItem("판별 불가 시 NDF", "NDF")
        self.tc_fallback.addItem("자동 판별만 사용", "unknown")
        self.tc_fallback.setCurrentIndex(0)

        self.srt_time_basis = QComboBox()
        self.srt_time_basis.addItem("미디어 시작 기준 (기본)", "media")
        self.srt_time_basis.addItem("원본 TC 기준 (외부 편집용)", "source")

        # Two settings per row to preserve vertical space for beat review.
        settings_rows = [
            ("BPM (0=자동)", self.bpm, "첫 박 Offset 초 (자동)", self.offset),
            ("곡 시작 TC (초)", self.bpm_range_start, "곡 길이 (초, 0=파일 끝)", self.bpm_range_duration),
            ("한 줄 표시 칸 수", self.beats, "묶음당 원본 박 수", self.group_beats),
            ("보컬 민감도", self.sensitivity, None, None),
            ("DF/NDF 판별 불가 시", self.tc_fallback, None, None),
        ]
        for row, (left_label, left_widget, right_label, right_widget) in enumerate(settings_rows):
            form.addWidget(QLabel(left_label), row, 0)
            form.addWidget(left_widget, row, 1)
            if right_label is not None:
                form.addWidget(QLabel(right_label), row, 2)
                form.addWidget(right_widget, row, 3)
        form.setColumnStretch(1, 1)
        form.setColumnStretch(3, 1)
        form.addWidget(QLabel("SRT 시간 기준"), 5, 0)
        form.addWidget(self.srt_time_basis, 5, 1, 1, 3)
        settings_layout.addWidget(settings)

        self.save_settings = QCheckBox(
            "현재 BPM/Offset/분석 구간을 파일 폴더의 bpm.json에 저장"
        )
        settings_layout.addWidget(self.save_settings)
        environment_row = QHBoxLayout()
        self.environment_status = QLabel(
            "환경 설정은 이 PC 사용자 계정에 자동 저장됩니다."
        )
        self.reset_environment_btn = QPushButton("환경 기본값 복원")
        environment_row.addWidget(self.environment_status, 1)
        environment_row.addWidget(self.reset_environment_btn)
        settings_layout.addLayout(environment_row)

        right_layout.addWidget(self.settings_toggle)
        right_layout.addWidget(self.settings_container)

        self.segments_toggle = QToolButton()
        self.segments_toggle.setText("다중 구간(곡/템포 변화) 설정")
        self.segments_toggle.setCheckable(True)
        self.segments_toggle.setChecked(False)
        self.segments_toggle.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        self.segments_toggle.setArrowType(Qt.RightArrow)

        self.segments_container = QWidget()
        self.segments_container.setVisible(False)
        seg_layout = QVBoxLayout(self.segments_container)
        seg_layout.setContentsMargins(0, 0, 0, 0)

        seg_top = QHBoxLayout()
        self.use_segments_cb = QCheckBox(
            "클립 내 다중 구간(곡별/템포 변화) 분석 사용"
        )
        self.segments_target_label = QLabel("대상: 파일 선택 필요")
        self.auto_segments_btn = QPushButton("자동 구간 후보 찾기")
        self.split_cursor_btn = QPushButton("파형 커서로 분할")
        self.add_segment_btn = QPushButton("구간 추가")
        self.remove_segment_btn = QPushButton("선택 삭제")
        seg_top.addWidget(self.use_segments_cb, 1)
        seg_top.addWidget(self.segments_target_label)
        for btn in (
            self.auto_segments_btn,
            self.split_cursor_btn,
            self.add_segment_btn,
            self.remove_segment_btn,
        ):
            seg_top.addWidget(btn)
        seg_layout.addLayout(seg_top)

        self.segment_table = QTableWidget(0, 5)
        self.segment_table.setStyleSheet(SEGMENT_TABLE_EDIT_STYLESHEET)
        self.segment_table.setHorizontalHeaderLabels([
            "구간명", "시작(시:분:초)", "끝(시:분:초, 0=끝)", "BPM(0=자동)", "Offset(시:분:초, 자동)",
        ])
        self.segment_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.segment_table.verticalHeader().setVisible(False)
        self.segment_table.setMaximumHeight(130)
        seg_layout.addWidget(self.segment_table)

        right_layout.addWidget(self.segments_toggle)
        right_layout.addWidget(self.segments_container)

        def set_segments_expanded(expanded: bool):
            self.segments_container.setVisible(expanded)
            self.segments_toggle.setArrowType(
                Qt.DownArrow if expanded else Qt.RightArrow
            )

        self.segments_toggle.toggled.connect(set_segments_expanded)

        def set_settings_expanded(expanded: bool):
            self.settings_container.setVisible(expanded)
            self.settings_toggle.setArrowType(
                Qt.DownArrow if expanded else Qt.RightArrow
            )

        self.settings_toggle.toggled.connect(set_settings_expanded)

        action_row = QHBoxLayout()
        self.analyze_btn = QPushButton("분석 시작 및 결과 출력")
        self.analyze_btn.setMinimumHeight(42)
        self.cancel_btn = QPushButton("분석 중단")
        self.cancel_btn.setMinimumHeight(42)
        self.cancel_btn.setEnabled(False)
        action_row.addWidget(self.analyze_btn, 2)
        action_row.addWidget(self.cancel_btn, 1)
        self.preview_btn = QPushButton("미리보기")
        self.preview_btn.setMinimumHeight(42)
        self.preview_btn.setEnabled(False)
        action_row.addWidget(self.preview_btn, 1)
        self.burn_btn = QPushButton("최종 영상 만들기 (번인)")
        self.burn_btn.setMinimumHeight(42)
        self.burn_btn.setEnabled(False)
        action_row.addWidget(self.burn_btn, 2)
        right_layout.addLayout(action_row)

        self.load_project_btn = QPushButton("분석 프로젝트 여러 개 불러오기")
        right_layout.addWidget(self.load_project_btn)
        self.lyrics_btn = QPushButton("선택 프로젝트 가사 입력 / 싱크 편집")
        self.lyrics_btn.setEnabled(False)
        right_layout.addWidget(self.lyrics_btn)

        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.hide()
        right_layout.addWidget(self.progress)

        right_layout.addWidget(QLabel("분석 로그"))
        self.log = QTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumHeight(115)
        right_layout.addWidget(self.log)
        self.log.append(f"Beat Grid Analyzer v{VERSION} 시작")

        edit_header = QHBoxLayout()
        edit_header.addWidget(QLabel("박 단위 보컬 구간 검수"))
        self.result_select = QComboBox()
        self.result_select.setMinimumWidth(250)
        edit_header.addWidget(self.result_select, 1)
        right_layout.addLayout(edit_header)

        verify_row = QHBoxLayout()
        self.first_beat_verify_label = QLabel(
            "첫 박 검증: 분석 결과를 선택하면 신뢰도와 대안 후보를 표시합니다."
        )
        self.first_beat_verify_label.setWordWrap(True)
        self.jump_recommended_beat_btn = QPushButton("추천 대안 박으로 이동")
        self.jump_recommended_beat_btn.setEnabled(False)
        self.jump_recommended_beat_btn.setVisible(False)
        verify_row.addWidget(self.first_beat_verify_label, 1)
        verify_row.addWidget(self.jump_recommended_beat_btn)
        right_layout.addLayout(verify_row)

        self.beat_table = QTableWidget(0, 4)
        self.beat_table.setHorizontalHeaderLabels([
            "박 번호", "타임코드", "자동 판정", "최종 판정",
        ])
        self.beat_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )
        self.beat_table.verticalHeader().setVisible(False)

        self.waveform_panel = WaveformPanel()
        self.waveform_panel.setMinimumHeight(150)
        self.review_splitter = QSplitter(Qt.Vertical)
        self.review_splitter.addWidget(self.waveform_panel)
        self.review_splitter.addWidget(self.beat_table)
        self.review_splitter.setStretchFactor(0, 1)
        self.review_splitter.setStretchFactor(1, 2)
        self.review_splitter.setSizes([220, 300])
        right_layout.addWidget(self.review_splitter, 1)

        self.set_first_beat_btn = QPushButton(
            "선택한 박을 첫 박(1박)으로 지정하고 이후 번호 재정렬"
        )
        self.set_first_beat_btn.setEnabled(False)
        right_layout.addWidget(self.set_first_beat_btn)

        self.save_edits_btn = QPushButton(
            "수정한 박자 판정 저장 및 TXT/SRT/CSV 다시 출력"
        )
        self.save_edits_btn.setEnabled(False)
        right_layout.addWidget(self.save_edits_btn)

        splitter.addWidget(right)
        splitter.setSizes([340, 900])
        root.addWidget(splitter, 1)

        self.file_list.itemSelectionChanged.connect(self._on_file_selection_changed)
        self.select_all_btn.clicked.connect(self.file_list.selectAll)
        self.deselect_all_btn.clicked.connect(self.file_list.clearSelection)
        self.use_segments_cb.toggled.connect(self._sync_active_file_segments)
        self.preview_btn.clicked.connect(self.preview_selected_video)
        self.burn_btn.clicked.connect(self.burn_selected_video)
        self.add_files_btn.clicked.connect(self.add_files)
        self.add_folder_btn.clicked.connect(self.add_folder)
        self.remove_btn.clicked.connect(self.remove_selected)
        self.clear_btn.clicked.connect(self.clear_files)
        self.analyze_btn.clicked.connect(self.start_analysis)
        self.cancel_btn.clicked.connect(self.cancel_analysis)
        self.load_project_btn.clicked.connect(self.load_projects)
        self.lyrics_btn.clicked.connect(self.edit_selected_lyrics)
        self.result_select.currentIndexChanged.connect(
            self.show_selected_result
        )
        self.save_edits_btn.clicked.connect(self.save_manual_edits)
        self.beat_table.cellClicked.connect(self.select_first_beat_row)
        self.waveform_panel.generate_requested.connect(
            self.generate_waveform_for_selected
        )
        self.waveform_panel.beat_selected.connect(
            self.select_beat_from_waveform
        )
        self.set_first_beat_btn.clicked.connect(self.set_selected_as_first_beat)
        self.auto_segments_btn.clicked.connect(self.auto_detect_segments)
        self.split_cursor_btn.clicked.connect(self.split_segment_at_cursor)
        self.add_segment_btn.clicked.connect(self.add_segment_row)
        self.remove_segment_btn.clicked.connect(self.remove_selected_segment)
        self.jump_recommended_beat_btn.clicked.connect(self.jump_to_recommended_first_beat)

        self.setStyleSheet("""
            QMainWindow { background: #20242b; }
            QWidget { color: #e8eaf0; font-size: 10pt; }
            QGroupBox {
                border: 1px solid #505866;
                border-radius: 6px;
                margin-top: 10px;
                padding: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 4px;
            }
            QListWidget, QTextEdit, QDoubleSpinBox, QSpinBox,
            QTableWidget, QComboBox {
                background: #15191f;
                border: 1px solid #4b5563;
                padding: 5px;
            }
            QTableWidget::item:selected { background: #344f70; }
            QListWidget::item { padding: 6px 8px; border-bottom: 1px solid #262c36; }
            QListWidget::item:selected {
                background: #2563eb;
                color: #ffffff;
                font-weight: bold;
                border-left: 4px solid #93c5fd;
            }
            QPushButton {
                background: #344256;
                border: 1px solid #53657d;
                border-radius: 5px;
                padding: 8px 12px;
            }
            QPushButton:hover { background: #40536c; }
            QPushButton:disabled { color: #888; }

            QMessageBox {
                background-color: #20242b;
            }
            QMessageBox QLabel {
                color: #f4f6fb;
                background-color: transparent;
            }
            QMessageBox QPushButton {
                color: #f4f6fb;
                background-color: #344256;
                border: 1px solid #718096;
                border-radius: 5px;
                padding: 6px 18px;
                min-width: 72px;
            }
            QMessageBox QPushButton:hover {
                background-color: #40536c;
            }
        """)

        self._settings_store = QSettings(
            SETTINGS_ORGANIZATION, SETTINGS_APPLICATION
        )
        self.window_size_lock_btn.toggled.connect(self._set_window_size_locked)
        self._restore_environment_settings()
        self._connect_environment_autosave()
        self.reset_environment_btn.clicked.connect(
            self._reset_environment_settings
        )

    def _environment_values_from_widgets(self) -> dict:
        return {
            "bpm": self.bpm.value(),
            "offset": self.offset.value(),
            "bpm_range_start": self.bpm_range_start.value(),
            "bpm_range_duration": self.bpm_range_duration.value(),
            "sensitivity": self.sensitivity.value(),
            "beats_per_line": self.beats.value(),
            "group_beats": int(self.group_beats.currentData()),
            "tc_fallback_mode": self.tc_fallback.currentData(),
            "srt_time_basis": self.srt_time_basis.currentData(),
            "waveform_gain": self.waveform_panel.gain_control.value(),
        }

    def _restore_environment_settings(self):
        values = load_user_settings(self._settings_store)
        self.bpm.setValue(values["bpm"])
        self.offset.setValue(values["offset"])
        self.bpm_range_start.setValue(values["bpm_range_start"])
        self.bpm_range_duration.setValue(values["bpm_range_duration"])
        self.sensitivity.setValue(values["sensitivity"])
        self.beats.setValue(values["beats_per_line"])
        self.group_beats.setCurrentIndex(
            self.group_beats.findData(values["group_beats"])
        )
        self.tc_fallback.setCurrentIndex(
            self.tc_fallback.findData(values["tc_fallback_mode"])
        )
        self.srt_time_basis.setCurrentIndex(
            self.srt_time_basis.findData(values["srt_time_basis"])
        )
        self.waveform_panel.gain_control.setValue(values["waveform_gain"])
        self.save_settings.setChecked(
            self._settings_store.value("ui/save_bpm_json", False, type=bool)
        )
        geometry = self._settings_store.value("ui/window_geometry")
        if geometry:
            self.restoreGeometry(geometry)
        self.window_size_lock_btn.setChecked(
            self._settings_store.value("ui/window_size_locked", False, type=bool)
        )
        # Apply the restored lock state explicitly. An unlocked window must
        # stay freely resizable in both directions; capping the maximum at
        # the startup size (beta.41) made the window only ever shrink.
        self._set_window_size_locked(self.window_size_lock_btn.isChecked())
        splitter_state = self._settings_store.value("ui/main_splitter")
        if splitter_state:
            self.main_splitter.restoreState(splitter_state)
        review_state = self._settings_store.value("ui/review_splitter")
        if review_state:
            self.review_splitter.restoreState(review_state)
        expanded = self._settings_store.value(
            "ui/analysis_settings_expanded", False, type=bool
        )
        self.settings_toggle.setChecked(expanded)
        self.beats_per_line = values["beats_per_line"]

    def _connect_environment_autosave(self):
        for widget in (
            self.bpm, self.offset, self.bpm_range_start,
            self.bpm_range_duration, self.sensitivity, self.beats,
        ):
            widget.valueChanged.connect(self._save_environment_settings)
        for widget in (self.group_beats, self.tc_fallback, self.srt_time_basis):
            widget.currentIndexChanged.connect(self._save_environment_settings)
        self.waveform_panel.gain_control.valueChanged.connect(
            self._save_environment_settings
        )
        self.save_settings.toggled.connect(
            lambda checked: self._settings_store.setValue(
                "ui/save_bpm_json", checked
            )
        )
        self.settings_toggle.toggled.connect(
            lambda expanded: self._settings_store.setValue(
                "ui/analysis_settings_expanded", expanded
            )
        )

    def _save_environment_settings(self, *_args):
        save_user_settings(
            self._environment_values_from_widgets(), self._settings_store
        )
        self.beats_per_line = self.beats.value()
        selected_analysis = self._current_selected_analysis()
        if selected_analysis is not None:
            self.analysis_output_settings[id(selected_analysis)] = {
                "beats_per_line": self.beats.value(),
                "group_beats": int(self.group_beats.currentData()),
                "srt_time_basis": self.srt_time_basis.currentData(),
            }
        self.environment_status.setText("환경 설정 저장됨")

    def _apply_project_output_settings(self, values: dict):
        widgets = (self.beats, self.group_beats, self.srt_time_basis)
        previous = [widget.blockSignals(True) for widget in widgets]
        try:
            self.beats.setValue(int(values.get("beats_per_line", 8)))
            self.group_beats.setCurrentIndex(
                self.group_beats.findData(int(values.get("group_beats", 4)))
            )
            self.srt_time_basis.setCurrentIndex(
                self.srt_time_basis.findData(
                    values.get("srt_time_basis", "media")
                )
            )
        finally:
            for widget, was_blocked in zip(widgets, previous):
                widget.blockSignals(was_blocked)
        self.beats_per_line = self.beats.value()

    def _reset_environment_settings(self):
        answer = QMessageBox.question(
            self, "환경 기본값 복원",
            "분석 환경 설정을 기본값으로 되돌릴까요?\n"
            "개별 분석 프로젝트와 폴더별 bpm.json은 변경하지 않습니다.",
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        widgets = (
            self.bpm, self.offset, self.bpm_range_start,
            self.bpm_range_duration, self.sensitivity, self.beats,
            self.group_beats, self.tc_fallback, self.srt_time_basis,
            self.waveform_panel.gain_control,
        )
        previous = [widget.blockSignals(True) for widget in widgets]
        try:
            defaults = DEFAULT_USER_SETTINGS
            self.bpm.setValue(defaults["bpm"])
            self.offset.setValue(defaults["offset"])
            self.bpm_range_start.setValue(defaults["bpm_range_start"])
            self.bpm_range_duration.setValue(defaults["bpm_range_duration"])
            self.sensitivity.setValue(defaults["sensitivity"])
            self.beats.setValue(defaults["beats_per_line"])
            self.group_beats.setCurrentIndex(
                self.group_beats.findData(defaults["group_beats"])
            )
            self.tc_fallback.setCurrentIndex(
                self.tc_fallback.findData(defaults["tc_fallback_mode"])
            )
            self.srt_time_basis.setCurrentIndex(
                self.srt_time_basis.findData(defaults["srt_time_basis"])
            )
            self.waveform_panel.gain_control.setValue(defaults["waveform_gain"])
        finally:
            for widget, was_blocked in zip(widgets, previous):
                widget.blockSignals(was_blocked)
        self.waveform_panel.canvas.set_amplitude_gain(
            defaults["waveform_gain"]
        )
        save_user_settings(
            self._environment_values_from_widgets(), self._settings_store
        )
        self.beats_per_line = defaults["beats_per_line"]
        self.environment_status.setText("환경 기본값 복원 및 저장 완료")
        selected_analysis = self._current_selected_analysis()
        if selected_analysis is not None:
            project_values = self.analysis_output_settings.get(
                id(selected_analysis)
            )
            if project_values is not None:
                self._apply_project_output_settings(project_values)
        self.log.append(
            "환경 기본값을 복원했습니다. 프로젝트 파일과 폴더별 bpm.json은 유지됩니다."
        )

    def _save_window_state(self):
        self._settings_store.setValue("ui/window_geometry", self.saveGeometry())
        self._settings_store.setValue(
            "ui/window_size_locked", self.window_size_lock_btn.isChecked()
        )
        self._settings_store.setValue(
            "ui/main_splitter", self.main_splitter.saveState()
        )
        self._settings_store.setValue(
            "ui/review_splitter", self.review_splitter.saveState()
        )
        self._settings_store.sync()

    def _set_window_size_locked(self, locked: bool):
        if locked:
            self.setFixedSize(self.size())
            self.window_size_lock_btn.setText("크기 고정 해제")
        else:
            self.setMinimumSize(0, 0)
            # QWIDGETSIZE_MAX: no maximum, so the user can enlarge the
            # window again after shrinking it or on a larger display.
            self.setMaximumSize(16777215, 16777215)
            self.window_size_lock_btn.setText("창 크기 고정")
        if hasattr(self, "_settings_store"):
            self._settings_store.setValue("ui/window_size_locked", bool(locked))

    def edit_selected_lyrics(self):
        selected = self.file_list.selectedItems()
        if len(selected) != 1:
            QMessageBox.information(
                self, "동영상 선택", "왼쪽 파일 목록에서 가사를 편집할 파일 하나를 선택하세요."
            )
            return

        selected_path = Path(self._item_path(selected[0])).expanduser().resolve()
        successful = self._successful()
        matching = [
            (index, item[0])
            for index, item in enumerate(successful)
            if item[0].path.expanduser().resolve() == selected_path
        ]
        if not matching:
            QMessageBox.information(
                self, "분석 프로젝트 없음",
                "왼쪽에서 선택한 파일에 해당하는 분석 프로젝트가 없습니다.\n"
                "먼저 파일을 분석하거나 저장된 분석 프로젝트를 불러오세요."
            )
            return

        # If several projects reference the same media, keep the currently
        # selected result when it matches; otherwise use the first matching one.
        result_index = self.result_select.currentIndex()
        analysis = next(
            (candidate for index, candidate in matching if index == result_index),
            matching[0][1],
        )
        project_path = self.analysis_project_files.get(id(analysis))
        if project_path is None:
            project_path = self._persist_project(
                analysis, self._output_dir_for(analysis)
            )
        dialog = LyricsEditorDialog(
            analysis, project_path, self,
            beats_per_line=self.beats.value(),
            group_beats=int(self.group_beats.currentData()),
        )
        if dialog.exec():
            self.log.append(
                f"가사 저장 완료: {analysis.path.name} / "
                f"{dialog.files['srt'].name}"
            )

    def update_burn_button(self):
        selected = self.file_list.selectedItems()
        selected_videos = [
            item for item in selected
            if Path(self._item_path(item)).suffix.lower() in VIDEO_EXTS
        ]
        busy = (
            (self.worker is not None and self.worker.isRunning())
            or (
                self.burn_dialog is not None
                and self.burn_dialog.worker.isRunning()
            )
        )
        self.burn_btn.setEnabled(bool(selected_videos) and not busy)
        self.preview_btn.setEnabled(
            len(selected) == 1
            and len(selected_videos) == 1
            and not busy
        )

    def _project_for_preview(self, video_path: Path) -> Path:
        project_path = matching_project_path(video_path)
        successful = self._successful()
        selected_index = self.result_select.currentIndex()
        selected_analysis = None
        selected_is_match = False
        if 0 <= selected_index < len(successful):
            candidate = successful[selected_index][0]
            if candidate.path.resolve() == video_path.resolve():
                selected_analysis = candidate
                selected_is_match = True
        if selected_analysis is None:
            for analysis, _outputs, _error in successful:
                if analysis.path.resolve() == video_path.resolve():
                    selected_analysis = analysis
                    break
        if selected_analysis is not None:
            if selected_is_match:
                # Preserve the currently visible manual beat edits before preview.
                for row in range(min(self.beat_table.rowCount(), len(selected_analysis.vocal_flags))):
                    choice = self.beat_table.cellWidget(row, 3)
                    if choice is not None:
                        selected_analysis.vocal_flags[row] = choice.currentIndex() == 1
            saved_project = self.analysis_project_files.get(id(selected_analysis))
            if saved_project is not None:
                project_path = Path(saved_project)
            if selected_is_match:
                project_path = self._persist_project(
                    selected_analysis, self._output_dir_for(selected_analysis)
                )
        if not project_path.is_file():
            raise FileNotFoundError(
                "이 동영상의 저장된 분석 프로젝트를 찾지 못했습니다. 먼저 동영상을 분석하거나 프로젝트를 불러오세요.\n"
                f"예상 경로: {project_path}"
            )
        return project_path

    def preview_selected_video(self):
        selected = self.file_list.selectedItems()
        if len(selected) != 1:
            QMessageBox.information(
                self, "동영상 선택", "목록에서 미리보기할 동영상 하나를 선택하세요."
            )
            return
        video_path = Path(self._item_path(selected[0]))
        if video_path.suffix.lower() not in VIDEO_EXTS:
            QMessageBox.information(
                self, "동영상 선택", "미리보기는 동영상 파일만 지원합니다."
            )
            return
        try:
            project_path = self._project_for_preview(video_path)
            self.preview_dialog = PreviewDialog(video_path, project_path, self)
            self.preview_dialog.show()
            self.log.append(
                f"미리보기 시작: {video_path.name} / 원본 영상 + 가사·박자 오버레이"
            )
        except Exception as error:
            self.log.append(f"미리보기 실행 실패: {error}")
            QMessageBox.critical(self, "미리보기 실행 실패", str(error))

    def _project_for_burn(self, video_path: Path) -> Path:
        video_path = video_path.expanduser().resolve()
        project_path = matching_project_path(video_path)
        successful = self._successful()
        selected_result = self.result_select.currentIndex()

        if 0 <= selected_result < len(successful):
            selected_analysis = successful[selected_result][0]
            if selected_analysis.path.expanduser().resolve() == video_path:
                saved_project = self.analysis_project_files.get(id(selected_analysis))
                if saved_project is not None:
                    return Path(saved_project).expanduser().resolve()

        for analysis, _outputs, _error in successful:
            if analysis.path.expanduser().resolve() == video_path:
                saved_project = self.analysis_project_files.get(id(analysis))
                if saved_project is not None:
                    return Path(saved_project).expanduser().resolve()
                break
        return project_path

    def burn_selected_video(self):
        selected = self.file_list.selectedItems()
        videos = []
        seen = set()
        for item in selected:
            video_path = Path(self._item_path(item)).expanduser().resolve()
            if video_path.suffix.lower() not in VIDEO_EXTS:
                continue
            normalized = str(video_path).casefold()
            if normalized not in seen:
                videos.append(video_path)
                seen.add(normalized)

        if not videos:
            QMessageBox.information(
                self, "동영상 선택",
                "왼쪽 파일 목록에서 번인할 동영상을 하나 이상 선택하세요."
            )
            return

        jobs = [
            (str(video_path), str(self._project_for_burn(video_path)))
            for video_path in videos
        ]
        skipped = len(selected) - len(videos)
        self.burn_dialog = BurnBatchDialog(jobs, self)
        self.burn_dialog.started.connect(self._set_burn_busy)
        self.burn_dialog.completed.connect(self.burn_batch_finished)
        self.burn_dialog.show()
        self.burn_dialog.start()

        self.log.append(
            f"복수 파일 번인 시작: 동영상 {len(videos)}개 / 순차 처리"
            + (f" / 동영상이 아닌 파일 {skipped}개 제외" if skipped else "")
        )

    def _set_burn_busy(self):
        self.analyze_btn.setEnabled(False)
        self.load_project_btn.setEnabled(False)
        self.save_edits_btn.setEnabled(False)
        self.burn_btn.setEnabled(False)
        self.preview_btn.setEnabled(False)
        self.lyrics_btn.setEnabled(False)
        self.set_first_beat_btn.setEnabled(False)
        self.result_select.setEnabled(False)

    def burn_batch_finished(self, results):
        success = []
        failures = []
        cancelled = []
        for video_path, output_path, error_text in results:
            if error_text and str(error_text).startswith("중단:"):
                cancelled.append(video_path)
                self.log.append(
                    f"최종 영상 번인 중단: {Path(video_path).name}: {error_text}"
                )
            elif error_text or not output_path:
                failures.append((video_path, error_text or "출력 파일을 확인하지 못했습니다."))
                self.log.append(
                    f"최종 영상 번인 실패: {Path(video_path).name}: "
                    f"{error_text or '출력 파일 없음'}"
                )
            else:
                success.append((video_path, output_path))
                self.log.append(f"최종 영상 출력 완료: {output_path}")

        self.analyze_btn.setEnabled(self.worker is None or not self.worker.isRunning())
        self.load_project_btn.setEnabled(True)
        self.result_select.setEnabled(True)
        successful = self._successful()
        result_index = self.result_select.currentIndex()
        has_result = 0 <= result_index < len(successful)
        self.save_edits_btn.setEnabled(bool(successful))
        self.lyrics_btn.setEnabled(has_result)
        self.set_first_beat_btn.setEnabled(
            has_result and self.selected_first_beat_row is not None
        )
        self.update_burn_button()

        summary = (
            f"일괄 번인 종료: 성공 {len(success)} / "
            f"실패 {len(failures)} / 중단 {len(cancelled)} / 전체 {len(results)}"
        )
        self.log.append(summary)
        if failures:
            self.log.append(
                "실패 파일: " + ", ".join(Path(path).name for path, _error in failures)
            )

    def closeEvent(self, event):
        if (
            self.burn_dialog is not None
            and self.burn_dialog.worker.isRunning()
        ):
            QMessageBox.information(
                self, "번인 진행 중",
                "복수 파일 번인이 끝난 뒤 프로그램을 종료할 수 있습니다."
            )
            event.ignore()
            return
        if self.waveform_worker is not None and self.waveform_worker.isRunning():
            QMessageBox.information(
                self, "파형 준비 중",
                "파형 캐시 생성 또는 불러오기가 끝난 뒤 프로그램을 종료할 수 있습니다."
            )
            event.ignore()
            return
        self._save_window_state()
        super().closeEvent(event)

    @staticmethod
    def _item_path(item: QListWidgetItem) -> str:
        stored = item.data(Qt.UserRole)
        return str(stored) if stored else item.text()

    def _format_file_item_text(self, path: str) -> str:
        name = Path(path).name
        seg_state = self.file_segments.get(path)
        if seg_state and seg_state.get("enabled") and seg_state.get("segments"):
            return f"{name}  [다중구간 {len(seg_state['segments'])}개]"
        return name

    def _refresh_file_list_labels(self):
        for row in range(self.file_list.count()):
            item = self.file_list.item(row)
            path = self._item_path(item)
            item.setText(self._format_file_item_text(path))

    def _sync_active_file_segments(self):
        if self._active_segment_path is None:
            return
        self.file_segments[self._active_segment_path] = {
            "enabled": self.use_segments_cb.isChecked(),
            "segments": self._collect_segments_from_table(),
        }
        self._refresh_file_list_labels()

    def _load_active_file_segments(self, path: str | None):
        self._active_segment_path = path
        self.use_segments_cb.blockSignals(True)
        try:
            if path is None:
                self.use_segments_cb.setChecked(False)
                self.segments_target_label.setText("대상: 파일 선택 필요")
                self.segment_table.setRowCount(0)
                return
            self.segments_target_label.setText(f"대상: {Path(path).name}")
            state = self.file_segments.get(path)
            if state:
                self.use_segments_cb.setChecked(bool(state.get("enabled")))
                self._populate_segment_table(state.get("segments", []))
            else:
                self.use_segments_cb.setChecked(False)
                self.segment_table.setRowCount(0)
        finally:
            self.use_segments_cb.blockSignals(False)

    def _on_file_selection_changed(self):
        self._sync_active_file_segments()
        selected = self.file_list.selectedItems()
        selected_paths = [self._item_path(item) for item in selected]
        total = len(self.paths)
        count = len(selected_paths)

        if count == 0:
            self.file_selection_label.setText(
                f"목록 {total}개 · 선택된 파일 없음 (분석할 파일을 클릭하세요)"
            )
            if total == 1:
                self.analyze_btn.setText(f"분석 시작 ({Path(self.paths[0]).name})")
            else:
                self.analyze_btn.setText("선택 파일 분석 시작")
            self._load_active_file_segments(None)
        elif count == 1:
            name = Path(selected_paths[0]).name
            self.file_selection_label.setText(f"목록 {total}개 · 선택됨: {name}")
            self.analyze_btn.setText(f"선택 파일 분석 시작 (1개: {name})")
            self._load_active_file_segments(selected_paths[0])
        else:
            first_name = Path(selected_paths[0]).name
            self.file_selection_label.setText(
                f"목록 {total}개 · {count}개 선택됨 ({first_name} 외 {count - 1}개)"
            )
            self.analyze_btn.setText(f"선택 파일 분석 시작 ({count}개)")
            self._load_active_file_segments(selected_paths[0])

        self.update_burn_button()

    def add_paths(self, values: list[str]):
        known = set(self.paths)
        first_added_row = None
        for value in values:
            path = str(Path(value).resolve())
            if Path(path).suffix.lower() in SUPPORTED_EXTS and path not in known:
                self.paths.append(path)
                item = QListWidgetItem(self._format_file_item_text(path))
                item.setData(Qt.UserRole, path)
                item.setToolTip(path)
                self.file_list.addItem(item)
                if first_added_row is None:
                    first_added_row = self.file_list.count() - 1
                known.add(path)
        if first_added_row is not None and not self.file_list.selectedItems():
            self.file_list.setCurrentRow(first_added_row)
        self._on_file_selection_changed()

    def add_files(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self,
            "음원/동영상 선택",
            "",
            "미디어 파일 (*.mp3 *.wav *.flac *.m4a *.aac *.ogg "
            "*.mp4 *.mov *.mkv *.avi *.mxf *.mts *.m2ts *.ts)",
        )
        self.add_paths(paths)

    def add_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "미디어 폴더 선택")
        if folder:
            self.add_paths([
                str(path)
                for path in sorted(Path(folder).iterdir())
                if path.is_file()
            ])

    def remove_selected(self):
        for item in self.file_list.selectedItems():
            path = self._item_path(item)
            if path in self.paths:
                self.paths.remove(path)
            self.file_segments.pop(path, None)
            if self._active_segment_path == path:
                self._active_segment_path = None
            self.file_list.takeItem(self.file_list.row(item))
        self._on_file_selection_changed()

    def clear_files(self):
        self.paths.clear()
        self.file_segments.clear()
        self._active_segment_path = None
        self.file_list.clear()
        self._on_file_selection_changed()

    def start_analysis(self):
        if not self.paths:
            QMessageBox.information(
                self, "파일 필요", "먼저 음원 또는 동영상을 추가하세요."
            )
            return

        self._sync_active_file_segments()
        selected_items = self.file_list.selectedItems()
        if selected_items:
            target_paths = [self._item_path(item) for item in selected_items]
        elif len(self.paths) == 1:
            self.file_list.setCurrentRow(0)
            target_paths = list(self.paths)
        else:
            QMessageBox.information(
                self,
                "파일 선택 필요",
                "왼쪽 파일 목록에서 분석할 파일을 선택하세요.\n"
                "(목록 전체를 분석하려면 '전체 선택' 버튼을 누르세요.)",
            )
            return

        self._save_environment_settings()
        segments_by_path = {}
        for target in target_paths:
            seg_state = self.file_segments.get(target)
            if seg_state and seg_state.get("enabled") and seg_state.get("segments"):
                segments_by_path[target] = seg_state["segments"]

        settings = {
            "bpm": self.bpm.value() or None,
            "offset": (
                self.offset.value() if self.offset.value() >= 0 else None
            ),
            "bpm_range_start": self.bpm_range_start.value(),
            "bpm_range_duration": self.bpm_range_duration.value(),
            "sensitivity": self.sensitivity.value(),
            "min_run": self.min_run.value(),
            "beats_per_line": self.beats.value(),
            "group_beats": int(self.group_beats.currentData()),
            "tc_fallback_mode": self.tc_fallback.currentData(),
            "srt_time_basis": self.srt_time_basis.currentData(),
            "segments_by_path": segments_by_path,
        }

        if self.save_settings.isChecked():
            for parent in {str(Path(path).parent) for path in target_paths}:
                config = {}
                for path in target_paths:
                    if str(Path(path).parent) == parent:
                        config[Path(path).name] = {
                            "bpm": settings["bpm"],
                            "offset": settings["offset"],
                            "bpm_range_start": settings["bpm_range_start"],
                            "bpm_range_duration": settings["bpm_range_duration"],
                        }
                (Path(parent) / "bpm.json").write_text(
                    json.dumps(config, ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )

        self.beats_per_line = settings["beats_per_line"]
        self.analyze_btn.setEnabled(False)
        self.cancel_btn.setEnabled(True)
        self.cancel_btn.setText("분석 중단")
        self.load_project_btn.setEnabled(False)
        self.save_edits_btn.setEnabled(False)
        self.burn_btn.setEnabled(False)
        self.progress.show()
        self.log.clear()
        self.result_select.clear()
        self.beat_table.setRowCount(0)
        self.analysis_project_files.clear()
        self.analysis_output_settings.clear()

        self.log.append(
            f"선택 파일 {len(target_paths)}개 분석 시작: "
            + ", ".join(Path(p).name for p in target_paths)
        )
        self.worker = Worker(target_paths, settings)
        self.worker.message.connect(self.log.append)
        self.worker.done.connect(self.finished)
        self.worker.start()

    def cancel_analysis(self):
        if self.worker is None or not self.worker.isRunning():
            return
        self.worker.request_cancel()
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.setText("중단 요청 중...")
        self.log.append(
            "중단 요청: 현재 계산 단계가 끝나는 안전한 지점에서 중단합니다."
        )

    def finished(self, results, cancelled=False):
        self.last_results = results
        self.progress.hide()
        self.analyze_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.setText("분석 중단")
        self.load_project_btn.setEnabled(True)
        success_count = 0

        for analysis, outputs, error in results:
            if analysis is not None:
                success_count += 1
                self.result_select.addItem(analysis.path.name)
                self.result_select.setItemData(self.result_select.count() - 1, str(analysis.path), Qt.ToolTipRole)
                project_files = [
                    Path(output) for output in outputs
                    if str(output).endswith(".bga.json")
                ]
                self.analysis_output_settings[id(analysis)] = {
                    "beats_per_line": self.worker.settings["beats_per_line"],
                    "group_beats": self.worker.settings["group_beats"],
                    "srt_time_basis": self.worker.settings.get("srt_time_basis", "media"),
                }
                if project_files:
                    self.analysis_project_files[id(analysis)] = project_files[-1]

        if cancelled:
            self.log.append(
                f"\n분석 중단: 성공 {success_count} / 처리 완료 {len(results)}"
                f" / 전체 {len(self.paths)} (나머지 파일은 대기 상태)"
            )
        else:
            self.log.append(
                f"\n작업 종료: 성공 {success_count} / 전체 {len(self.paths)}"
            )
        self.save_edits_btn.setEnabled(success_count > 0)
        self.update_burn_button()

        if success_count:
            self.result_select.setCurrentIndex(0)
            self.show_selected_result(0)

        if cancelled:
            QMessageBox.information(
                self,
                "분석 중단",
                f"분석을 중단했습니다.\n"
                f"완료된 파일: {success_count}\n"
                f"처리된 파일 수: {len(results)} / 전체 {len(self.paths)}\n"
                "완료된 파일의 출력 결과는 유지됩니다.\n"
                "나머지 파일은 분석하지 않았습니다.",
            )
        else:
            QMessageBox.information(
                self,
                "분석 완료",
                f"분석 완료: 성공 {success_count} / 전체 {len(self.paths)}\n"
                "각 파일 폴더의 output_timecodes를 확인하세요.",
            )

    def _successful(self):
        return [
            item for item in self.last_results
            if item[0] is not None
        ]

    def _current_output_settings(self) -> dict:
        self.beats_per_line = self.beats.value()
        return {
            "beats_per_line": self.beats_per_line,
            "group_beats": int(self.group_beats.currentData()),
            "srt_time_basis": self.srt_time_basis.currentData(),
        }

    def _output_dir_for(self, analysis) -> Path:
        project_file = self.analysis_project_files.get(id(analysis))
        if project_file is not None:
            return project_file.parent
        return analysis.path.parent / "output_timecodes"

    def _persist_project(self, analysis, output_dir: Path) -> Path:
        project_file = self.analysis_project_files.get(id(analysis))
        if project_file is None:
            project_file = analysis_project_path(analysis, output_dir)
        saved_path = save_analysis_project(
            analysis, project_file, self._current_output_settings()
        )
        self.analysis_project_files[id(analysis)] = saved_path
        self.analysis_output_settings[id(analysis)] = self._current_output_settings()
        return saved_path

    def load_projects(self):
        project_files, _ = QFileDialog.getOpenFileNames(
            self,
            "분석 프로젝트 여러 개 불러오기",
            "",
            "Beat Grid Analyzer 프로젝트 복수 선택 (*.bga.json);;JSON 파일 (*.json)",
        )
        if not project_files:
            return

        loaded = 0
        existing_projects = {
            str(Path(value).resolve()) for value in self.analysis_project_files.values()
        }
        for project_file in project_files:
            normalized_project = str(Path(project_file).resolve())
            if normalized_project in existing_projects:
                self.log.append(f"이미 불러온 프로젝트이므로 건너뜀: {Path(project_file).name}")
                continue
            try:
                analysis, output_settings, warning = load_analysis_project(project_file)
            except Exception as error:
                self.log.append(
                    f"프로젝트 불러오기 실패: {Path(project_file).name}: {error}"
                )
                continue

            self.last_results.append((analysis, [Path(project_file)], None))
            self.analysis_project_files[id(analysis)] = Path(project_file)
            existing_projects.add(normalized_project)
            self.analysis_output_settings[id(analysis)] = output_settings
            self.result_select.addItem(analysis.path.name)
            self.result_select.setItemData(self.result_select.count() - 1, str(Path(project_file).resolve()), Qt.ToolTipRole)
            if analysis.path.exists():
                self.add_paths([str(analysis.path)])

            self._apply_project_output_settings(output_settings)
            self.log.append(f"프로젝트 불러오기 완료: {Path(project_file).name}")
            if warning:
                self.log.append(f"주의: {warning}")
            loaded += 1

        if loaded:
            self.save_edits_btn.setEnabled(True)
            selected_index = self.result_select.count() - 1
            self.result_select.setCurrentIndex(selected_index)
            self.show_selected_result(selected_index)
            self.log.append(
                f"저장된 분석 데이터 {loaded}개를 불러왔습니다. "
                "원본 미디어를 다시 분석하지 않고 출력만 재생성할 수 있습니다."
            )

    def show_selected_result(self, index: int):
        successful = self._successful()
        self.beat_table.setRowCount(0)
        self.selected_first_beat_row = None
        self.set_first_beat_btn.setEnabled(False)
        self.lyrics_btn.setEnabled(0 <= index < len(successful))
        if index < 0 or index >= len(successful):
            self.waveform_panel.clear("분석 결과를 선택하면 파형을 표시합니다.")
            self._update_first_beat_verification_ui(None)
            return

        analysis = successful[index][0]
        segment_markers, extra_anchors = self._waveform_segment_overlays(analysis)
        self.waveform_panel.set_beat_data(
            analysis.beat_times,
            analysis.first_beat_index,
            segment_markers=segment_markers,
            extra_first_beat_indices=extra_anchors,
        )
        self._update_first_beat_verification_ui(analysis)
        self._load_waveform_for_analysis(analysis)
        saved_settings = self.analysis_output_settings.get(id(analysis))
        if saved_settings is not None:
            self._apply_project_output_settings(saved_settings)
        self.beat_table.setUpdatesEnabled(False)
        try:
            self.beat_table.setRowCount(len(analysis.vocal_flags))
            for row, (time_sec, auto_flag, current_flag) in enumerate(zip(
                analysis.beat_times,
                analysis.auto_vocal_flags,
                analysis.vocal_flags,
            )):
                beat_label = self._beat_row_label(analysis, row)
                self.beat_table.setItem(row, 0, QTableWidgetItem(beat_label))
                self.beat_table.setItem(
                    row, 1, QTableWidgetItem(format_hms(time_sec))
                )
                self.beat_table.setItem(
                    row, 2,
                    QTableWidgetItem("● 보컬" if auto_flag else "○ 반주"),
                )
                choice = QComboBox()
                choice.addItems(["○ 반주", "● 보컬"])
                choice.setCurrentIndex(1 if current_flag else 0)
                self.beat_table.setCellWidget(row, 3, choice)
        finally:
            self.beat_table.setUpdatesEnabled(True)

    def _current_selected_analysis(self):
        successful = self._successful()
        index = self.result_select.currentIndex()
        if index < 0 or index >= len(successful):
            return None
        return successful[index][0]

    def _load_waveform_for_analysis(self, analysis):
        path = str(analysis.path)
        if self.waveform_worker is not None and self.waveform_worker.isRunning():
            self.waveform_panel.clear("다른 파형 작업이 끝나기를 기다리는 중입니다.")
            return
        self._start_waveform_worker(path)

    def _start_waveform_worker(self, path: str):
        self.waveform_panel.clear("파형 캐시 확인/생성 중...", False)
        self.waveform_worker_result = None
        self.waveform_worker_path = path
        worker = WaveformCacheWorker(path, self)
        worker.completed.connect(self._waveform_worker_completed)
        worker.finished.connect(self._waveform_worker_finished)
        self.waveform_worker = worker
        worker.start()

    def _waveform_worker_completed(self, path: str, cache, error: str):
        self.waveform_worker_result = (path, cache, error)

    def _waveform_worker_finished(self):
        result = self.waveform_worker_result
        self.waveform_worker = None
        self.waveform_worker_path = None
        self.waveform_worker_result = None
        self.segment_worker = None
        self._recommended_first_beat_row: int | None = None
        self.file_segments: dict[str, dict] = {}
        self._active_segment_path: str | None = None

        current = self._current_selected_analysis()
        if current is None:
            self.waveform_panel.clear("분석 결과를 선택하면 파형을 표시합니다.")
            return
        current_path = str(current.path)
        if result is None or result[0] != current_path:
            self._start_waveform_worker(current_path)
            return

        _path, cache, error = result
        if cache is None:
            can_generate = current.path.exists()
            self.waveform_panel.clear(
                f"파형을 준비하지 못했습니다: {error}",
                can_generate,
            )
            self.log.append(f"파형 준비 실패: {current.path.name}: {error}")
            return
        segment_markers, extra_anchors = self._waveform_segment_overlays(current)
        self.waveform_panel.set_waveform(
            cache,
            current.beat_times,
            current.first_beat_index,
            segment_markers=segment_markers,
            extra_first_beat_indices=extra_anchors,
        )
        self.waveform_panel.set_recommended_beat(self._recommended_first_beat_row)
        self.waveform_panel.set_selected_beat(self.selected_first_beat_row)

    def generate_waveform_for_selected(self):
        current = self._current_selected_analysis()
        if current is None:
            return
        if not current.path.exists():
            self.waveform_panel.clear(
                "원본 미디어가 없어 파형을 생성할 수 없습니다."
            )
            return
        if self.waveform_worker is not None and self.waveform_worker.isRunning():
            return
        self._start_waveform_worker(str(current.path))

    def select_beat_from_waveform(self, row: int):
        if row < 0 or row >= self.beat_table.rowCount():
            return
        self.beat_table.selectRow(row)
        self.select_first_beat_row(row, 0)

    def select_first_beat_row(self, row: int, column: int):
        self.selected_first_beat_row = row
        self.set_first_beat_btn.setEnabled(True)
        self.waveform_panel.set_selected_beat(row)
        analysis = self._current_selected_analysis()
        beat_number = (
            row - analysis.first_beat_index + 1
            if analysis is not None else row + 1
        )
        self.log.append(
            f"첫 박 후보 선택: {beat_number}번 "
            f"({self.beat_table.item(row, 1).text()})"
        )

    def set_selected_as_first_beat(self):
        successful = self._successful()
        result_index = self.result_select.currentIndex()
        row = self.selected_first_beat_row
        if (
            result_index < 0 or result_index >= len(successful)
            or row is None
        ):
            return

        analysis = successful[result_index][0]
        if row < 0 or row >= len(analysis.beat_times):
            return

        # Keep every original beat and its analysis arrays.
        # Only move the numbering anchor; preceding beats become negative/zero.
        previous_vocal_flags = list(analysis.vocal_flags)
        for table_row in range(self.beat_table.rowCount()):
            choice = self.beat_table.cellWidget(table_row, 3)
            if choice is not None:
                analysis.vocal_flags[table_row] = choice.currentIndex() == 1

        selected_beat_time = analysis.beat_times[row]
        previous_first_beat_index = analysis.first_beat_index
        if previous_first_beat_index != row:
            try:
                record_first_beat_change(
                    analysis, previous_first_beat_index, row, VERSION
                )
            except Exception as error:
                self.log.append(f"검수 데이터 기록 경고(첫 박): {error}")
        try:
            record_vocal_changes(analysis, previous_vocal_flags, VERSION)
        except Exception as error:
            self.log.append(f"검수 데이터 기록 경고(보컬): {error}")
        analysis.first_beat_index = row
        if analysis.segments:
            for seg in analysis.segments:
                if int(seg["beat_start_index"]) <= row < int(seg["beat_end_index"]):
                    seg["first_beat_index"] = row
                    seg["offset"] = selected_beat_time
                    if seg is analysis.segments[0]:
                        analysis.offset = selected_beat_time
                    break

        output_dir = self._output_dir_for(analysis)
        output_settings = self._current_output_settings()
        outputs = export_analysis(
            analysis,
            output_dir,
            output_settings["beats_per_line"],
            output_settings["srt_time_basis"],
            output_settings["group_beats"],
        )
        project_warning = None
        try:
            project_file = self._persist_project(analysis, output_dir)
            outputs.append(project_file)
        except Exception as error:
            project_warning = f"결과 파일은 출력했지만 프로젝트 저장에 실패했습니다: {error}"
            self.log.append(f"경고: {project_warning}")
        self.last_results = [
            (item[0], outputs if item[0] is analysis else item[1], item[2])
            for item in self.last_results
        ]
        self.selected_first_beat_row = None
        self.set_first_beat_btn.setEnabled(False)
        self.show_selected_result(result_index)
        self.log.append(
            f"첫 박 재설정 완료: {analysis.path.name} / "
            f"새 1박 {format_hms(selected_beat_time)} / "
            f"전체 {len(analysis.beat_times)}박 보존"
        )
        if analysis.srt_export_warning:
            self.log.append(analysis.srt_export_warning)
        QMessageBox.information(
            self,
            "첫 박 재설정 완료",
            "선택한 박을 1박으로 지정했습니다.\n"
            "이전 박의 타임코드와 분석 데이터도 모두 보존했습니다.\n"
            "이전 박은 음수 및 0번으로 표시하고, 결과 파일을 다시 출력했습니다.\n"
            + (analysis.srt_export_warning if analysis.srt_export_warning else "SRT 시간 기준: " + str(self.srt_time_basis.currentText()))
            + ("\n" + project_warning if project_warning else ""),
        )


    def save_manual_edits(self):
        successful = self._successful()
        index = self.result_select.currentIndex()
        if index < 0 or index >= len(successful):
            return

        analysis = successful[index][0]
        previous_vocal_flags = list(analysis.vocal_flags)
        for row in range(self.beat_table.rowCount()):
            choice = self.beat_table.cellWidget(row, 3)
            analysis.vocal_flags[row] = choice.currentIndex() == 1

        try:
            record_vocal_changes(analysis, previous_vocal_flags, VERSION)
        except Exception as error:
            self.log.append(f"검수 데이터 기록 경고(보컬): {error}")

        output_dir = self._output_dir_for(analysis)
        output_settings = self._current_output_settings()
        outputs = export_analysis(
            analysis,
            output_dir,
            output_settings["beats_per_line"],
            output_settings["srt_time_basis"],
            output_settings["group_beats"],
        )
        project_warning = None
        try:
            outputs.append(self._persist_project(analysis, output_dir))
            self.log.append(f"분석 프로젝트 갱신: {outputs[-1].name}")
        except Exception as error:
            project_warning = f"출력은 완료했지만 프로젝트 저장 실패: {error}"
            self.log.append(f"경고: {project_warning}")
        if analysis.srt_export_warning:
            self.log.append(analysis.srt_export_warning)
        self.log.append(f"수정 판정 저장 완료: {analysis.path.name}")
        QMessageBox.information(
            self,
            "저장 완료",
            "수정한 박 단위 판정을 반영해 결과를 다시 출력했습니다.\n"
            + (analysis.srt_export_warning if analysis.srt_export_warning else "SRT 시간 기준: " + str(self.srt_time_basis.currentText()))
            + ("\n" + project_warning if project_warning else ""),
        )


    def _beat_row_label(self, analysis, row: int) -> str:
        if analysis.segments and len(analysis.segments) > 1:
            for seg in analysis.segments:
                if int(seg["beat_start_index"]) <= row < int(seg["beat_end_index"]):
                    beat_num = row - int(seg["first_beat_index"]) + 1
                    return f"[{seg['label']}] {beat_num}"
        return str(row - analysis.first_beat_index + 1)

    def _waveform_segment_overlays(self, analysis):
        if not analysis.segments or len(analysis.segments) <= 1:
            return [], set()
        markers = [
            (float(seg["start"]), f"{seg['label']} ({float(seg['bpm']):.0f} BPM)")
            for seg in analysis.segments
        ]
        anchors = {int(seg["first_beat_index"]) for seg in analysis.segments}
        return markers, anchors

    def _update_first_beat_verification_ui(self, analysis):
        self._recommended_first_beat_row = None
        self.waveform_panel.set_recommended_beat(None)
        if analysis is None:
            self.first_beat_verify_label.setText(
                "첫 박 검증: 분석 결과를 선택하면 신뢰도와 대안 후보를 표시합니다."
            )
            self.jump_recommended_beat_btn.setEnabled(False)
            self.jump_recommended_beat_btn.setVisible(False)
            return

        verif = analysis.first_beat_verification or {}
        if verif.get("status") != "ok":
            self.first_beat_verify_label.setText(
                "첫 박 검증: 정보 없음 (기존 프로젝트이거나 검증 데이터가 없습니다.)"
            )
            self.jump_recommended_beat_btn.setEnabled(False)
            self.jump_recommended_beat_btn.setVisible(False)
            return

        confidence = verif.get("confidence", "보통")
        reason = verif.get("reason", "")
        rec_idx = verif.get("recommended_beat_index")
        cur_idx = verif.get("current_beat_index", analysis.first_beat_index)
        color = {"높음": "#6ee7b7", "보통": "#fcd34d", "낮음": "#fca5a5"}.get(confidence, "#e8eaf0")
        self.first_beat_verify_label.setText(
            f"첫 박 검증 [<span style='color:{color}; font-weight:bold;'>신뢰도 {confidence}</span>]: {reason}"
        )
        if isinstance(rec_idx, int) and rec_idx != cur_idx and 0 <= rec_idx < len(analysis.beat_times):
            self._recommended_first_beat_row = rec_idx
            self.waveform_panel.set_recommended_beat(rec_idx)
            self.jump_recommended_beat_btn.setEnabled(True)
            self.jump_recommended_beat_btn.setVisible(True)
        else:
            self.jump_recommended_beat_btn.setEnabled(False)
            self.jump_recommended_beat_btn.setVisible(False)

    def jump_to_recommended_first_beat(self):
        row = self._recommended_first_beat_row
        analysis = self._current_selected_analysis()
        if row is None or analysis is None or not (0 <= row < self.beat_table.rowCount()):
            return
        self.beat_table.selectRow(row)
        self.beat_table.scrollToItem(self.beat_table.item(row, 0))
        self.select_first_beat_row(row, 0)
        self.waveform_panel.focus_time(analysis.beat_times[row])

    def _populate_segment_table(self, segments: list[dict]):
        self.segment_table.setRowCount(0)
        for seg in segments:
            self.add_segment_row(
                label=str(seg.get("label", "")),
                start=float(seg.get("start", 0.0)),
                end=float(seg.get("end", 0.0) or 0.0),
                bpm=float(seg.get("bpm") or 0.0),
                offset=float(seg.get("offset") if seg.get("offset") is not None else -1.0),
            )

    def add_segment_row(
        self,
        _checked: bool = False,
        label: str | None = None,
        start: float | None = None,
        end: float = 0.0,
        bpm: float = 0.0,
        offset: float = -1.0,
    ):
        row = self.segment_table.rowCount()
        if start is None:
            if row > 0:
                prev_end_item = self.segment_table.item(row - 1, 2)
                parsed_prev = parse_time_input(prev_end_item.text()) if prev_end_item else None
                start = parsed_prev if parsed_prev is not None else 0.0
            else:
                start = 0.0
        self.segment_table.insertRow(row)
        self.segment_table.setItem(row, 0, QTableWidgetItem(label or f"구간 {row + 1}"))
        self.segment_table.setItem(row, 1, QTableWidgetItem(format_hms(start)))
        self.segment_table.setItem(
            row, 2, QTableWidgetItem(format_hms(end) if end > 0 else "00:00:00.000")
        )
        self.segment_table.setItem(row, 3, QTableWidgetItem(f"{bpm:.2f}"))
        self.segment_table.setItem(
            row, 4, QTableWidgetItem(format_hms(offset) if offset >= 0 else "자동")
        )

    def remove_selected_segment(self):
        rows = sorted({item.row() for item in self.segment_table.selectedItems()}, reverse=True)
        for row in rows:
            self.segment_table.removeRow(row)

    def split_segment_at_cursor(self):
        cursor = float(self.waveform_panel.canvas.cursor_seconds)
        if cursor <= 2.0:
            QMessageBox.information(
                self, "파형 분할",
                "먼저 파형에서 2초 이후의 분할 지점을 클릭한 뒤 다시 눌러주세요."
            )
            return
        self.use_segments_cb.setChecked(True)
        self.segments_toggle.setChecked(True)
        current_segments = self._collect_segments_from_table()
        if not current_segments:
            duration = float(self.waveform_panel.canvas.duration or 0.0)
            self._populate_segment_table([
                {"label": "구간 1", "start": 0.0, "end": cursor, "bpm": 0.0, "offset": -1.0},
                {"label": "구간 2", "start": cursor, "end": duration, "bpm": 0.0, "offset": -1.0},
            ])
            return
        updated = []
        split_done = False
        for seg in current_segments:
            s_start = float(seg["start"])
            s_end = float(seg["end"] or 0.0)
            if not split_done and s_start + 2.0 <= cursor and (s_end <= 0.0 or cursor + 2.0 <= s_end):
                updated.append({**seg, "end": cursor})
                updated.append({
                    "label": f"구간 {len(updated) + 1}",
                    "start": cursor,
                    "end": s_end,
                    "bpm": 0.0,
                    "offset": -1.0,
                })
                split_done = True
            else:
                updated.append(seg)
        if split_done:
            self._populate_segment_table(updated)
        else:
            self.add_segment_row(start=cursor)

    def auto_detect_segments(self):
        selected_items = self.file_list.selectedItems()
        if selected_items:
            target_path = self._item_path(selected_items[0])
        elif len(self.paths) == 1:
            target_path = self.paths[0]
        else:
            QMessageBox.information(
                self,
                "자동 구간 탐지",
                "왼쪽 목록에서 구간을 찾을 파일 하나를 선택하세요.",
            )
            return
        if self.segment_worker is not None and self.segment_worker.isRunning():
            return
        self.auto_segments_btn.setEnabled(False)
        self.auto_segments_btn.setText("구간 탐색 중...")
        self.log.append(f"다중 구간 후보 탐색 시작: {Path(target_path).name}")
        worker = SegmentDetectWorker(target_path, self)
        worker.completed.connect(self._segment_detect_completed)
        self.segment_worker = worker
        worker.start()

    def _segment_detect_completed(self, path: str, segments, error: str):
        self.auto_segments_btn.setEnabled(True)
        self.auto_segments_btn.setText("자동 구간 후보 찾기")
        self.segment_worker = None
        if error or not segments:
            self.log.append(f"구간 후보 탐색 실패: {error or '결과 없음'}")
            return
        self.file_segments[path] = {
            "enabled": True,
            "segments": segments,
        }
        if self._active_segment_path is None or self._active_segment_path == path:
            self._load_active_file_segments(path)
        self._refresh_file_list_labels()
        self.segments_toggle.setChecked(True)
        self.log.append(
            f"구간 후보 {len(segments)}개 탐지 완료 ({Path(path).name}) - 필요 시 표에서 시작/끝 시간을 조정하세요."
        )

    def _collect_segments_from_table(self) -> list[dict]:
        segments = []
        for row in range(self.segment_table.rowCount()):
            label_item = self.segment_table.item(row, 0)
            start_item = self.segment_table.item(row, 1)
            end_item = self.segment_table.item(row, 2)
            bpm_item = self.segment_table.item(row, 3)
            offset_item = self.segment_table.item(row, 4)
            start = parse_time_input(start_item.text()) if start_item else 0.0
            end = parse_time_input(end_item.text()) if end_item else 0.0
            offset = (
                parse_time_input(offset_item.text(), allow_negative=True)
                if offset_item else -1.0
            )
            try:
                bpm = float(bpm_item.text()) if bpm_item else 0.0
            except ValueError:
                bpm = 0.0
            if start is None or end is None:
                continue
            segments.append({
                "label": (label_item.text().strip() if label_item else "") or f"구간 {row + 1}",
                "start": max(0.0, start),
                "end": end if end > 0 else None,
                "bpm": bpm if bpm > 0 else None,
                "offset": offset if (offset is not None and offset >= 0) else None,
            })
        return segments


def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
