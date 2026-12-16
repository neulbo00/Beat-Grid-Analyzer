## 2026-12-16 | BPM 보정 실제 미디어 평가 기록

- 기준 자료: `I:\KYODO_VIDEO\261225-29_EVNNE FAN-CON\output_timecodes`의 검수 프로젝트 14개 중 단일 곡 12개. 메들리와 구간 분석 2개는 제외했다. 원본 미디어는 검수 후 `振付+TC` 하위 폴더로 이동돼 있어 같은 이름·크기 파일로 재분석했다.
- 수동 수정 기준 5곡(Role Model 108, PUT IT ON ME 117, RUDE 2개 버전 128, きゃわぽっぴんどぅー 150): 원값 평균 절대 오차 2.958 BPM, 보정값 1.003 BPM.
- 보정값 12곡 전부가 정수 BPM에서 0.13 이내, 10곡은 0.02 이내에 붙었다(135, 140, 140, 143, 145, 150 등). 제작 BPM이 정수인 곡들에서 이는 보정이 실제 템포를 찾고 있다는 강한 근거다. 자동 수용했던 원값 143.555(Fantastic Baby, Look at ma) 등은 보정 후 140.0으로 이동해, 자동 수용값이 기준값이 아님도 확인됐다.
- Role Model(검수 108, 보정 110.013)과 PUT IT ON ME(검수 117, 보정 119.985)는 수동값과 2~3 BPM 차이가 남는다. 사용자는 수동값 중 검색해서 입력한 공식 BPM이 있었다고 확인했다(2026-12-16). 따라서 이 두 곡의 차이는 보정 오류가 아니라 공식 BPM과 영상 실제 템포의 차이로 보는 것이 타당하며, 영상 기준으로는 보정값이 정답에 가깝다.
- 결론: 보정 탐색 범위 ±4%는 이 자료에서는 충분했고 확대하지 않는다. Windows 실기동에서 재분석 스크립트가 동작한 것도 함께 확인됐다.

## 2026-12-16 | 작업 완료 기록: 검증 지적 사항 수정 (beta.42)

- 상태: 완료. 단, 아래 미검증 항목과 구조적 남은 과제는 완료로 간주하지 않는다.
- 실제 변경 파일: `beatgrid/gui.py`, `beatgrid/analyzer.py`, `beatgrid/version.py`(1.2.0-beta.42), `run_windows.bat`, `requirements.txt`, `tests/test_bpm_refinement.py`(신규), `tests/test_window_size_lock.py`(신규), `tests/test_transport_shortcuts.py`(unittest 형식 전환), `tests/test_windows_launcher.py`(실행기/requirements 검사 추가), `README.md`, `docs/PROJECT_SPEC.md`, `docs/PROJECT_STATUS.md`, `docs/WORK_LOG.md`. 로컬 Git 작업 폴더와 실행 복사본 양쪽에 동일 내용을 반영했다. Git 커밋/푸시는 이 환경에서 수행하지 않았으므로 사용자가 확인 후 커밋해야 한다.
- 창 크기: 잠금 해제 시 최대 크기 상한을 제거하고, 시작 시 복원된 잠금 상태를 명시적으로 적용한다. 줄인 뒤 다시 키우거나 확대할 수 있으며, 저장 geometry가 다음 실행 상한이 되지 않는다. 긴 로그와 다중 구간 행 추가가 창을 자동으로 키우지 않는 것을 offscreen에서 확인했다.
- BPM 양자화 해결 방안: librosa 단계값을 버리고 다른 엔진으로 교체하는 대신, fold된 추정값 ±4% 범위에서 퍼커시브 onset envelope와 박자 격자 정렬 점수가 가장 좋은 BPM을 탐색해 자동 최종 BPM으로 사용한다. `raw_bpm` 원값 보존, 수동 BPM 우선, fold 정책 불변, 무음·4초 미만·정렬 개선 미미 시 단계값 유지. 첫 박 위상까지 onset 격자로 보정하는 방안은 합성 신호에서 onset envelope 피크가 약 150ms 늦게 나타나 첫 박을 악화시켜 채택하지 않았다. 다중 구간 분석에도 구간별 수동/default BPM이 없을 때 같은 보정을 적용한다.
- 실행기/의존성: BAT는 패키지 import가 가능하면 pip 설치를 건너뛰고, 실패 시 또는 `BGA_FORCE_INSTALL=1`일 때만 설치한다. 매 실행 pip 업그레이드는 제거했다. requirements에 메이저 버전 상한을 추가했다. BAT는 goto 라벨 사용을 위해 CRLF 줄바꿈으로 저장했다.
- 테스트 동기화: 실행 복사본에 없던 테스트 2개를 양쪽에 동일하게 넣고, pytest 형식이라 unittest에서 빠지던 운송 단축키 테스트를 unittest 형식으로 바꿨다.
- 메모리: 보컬 에너지 계산에서 전체 크기 magnitude 스펙트럼 복사본을 만들지 않고 보컬 대역 행만 선택해 계산한다. 기존 방식과 결과값이 완전히 동일함을 확인했다. 사용이 끝난 harmonic/percussive 복사본은 명시적으로 해제한다.
- 검증 [자동 테스트 실행]: Linux 복사본(Python 3.12.3, PySide6 6.12.1, librosa 1.0.1, numpy 2.5.5)에서 `python -m unittest discover -s tests` 112개 전부 통과(15.7초). 기존 95개에 운송 단축키 5개, 실행기 4개, BPM 보정 5개, 창 크기 3개가 포함된 수다.
- 검증 [합성/fixture]: 클릭·노이즈·킥·음악형 합성 신호 82~155 BPM 40개 조건에서 자동 BPM 평균 절대 오차가 보정 전 약 1.48 BPM에서 보정 후 약 0.03 BPM으로 줄었고 최대 오차는 약 0.08 BPM이었다. 추가 onset과 박 누락 조건, 6~16초 구간에서도 보정이 유지됐다. 합성 120 BPM WAV 분석 결과 BPM 119.996(raw 117.454), 다중 구간 각 119.94, 합성 MP4 분석 BPM 119.936, 프로젝트 저장/불러오기 왕복과 번인 결과 H.264/AAC MP4 생성을 확인했다.
- 검증 [GUI offscreen]: beta.42 창 시작 1250x820에서 1600x1000 확대, 1150x800 축소 후 1500x950 재확대, 잠금 시 크기 고정, 해제 후 재확대를 확인했다.
- 미검증: Windows 실기동(BAT/VBS 실행, 실제 창 조절, Python 3.14.3 환경 전체 테스트), 실제 미디어의 BPM·첫 박·보컬 판정 정확도, 긴 파일의 실제 메모리 사용량. 실제 미디어 reference set 평가가 축적되기 전에는 BPM 보정의 실제 곡 정확도 개선을 입증한 것으로 보지 않는다.
- 남은 과제(별도 설계/사용자 확인 필요): 전체 파일 청크 처리로 긴 파일 메모리 상한을 두는 재설계, `.venv`를 OneDrive 밖으로 옮기는 실행 구조 변경, 두 폴더(Git 작업 폴더/실행 복사본) 통합. 이번 작업에서는 폴더 이동·삭제를 하지 않았다.
- 다음 검증 단계: Windows에서 `run_windows.vbs`로 실행해 창 확대/축소와 오프라인 실행을 확인하고, 실제 곡 몇 개를 재분석해 보정 BPM과 기존 수동 검수 결과를 비교한다.

## 2026-12-16 | 작업 시작 기록: 검증에서 발견한 문제 수정 및 BPM 양자화 해결 방안

- 요청: 2026-12-16 프로그램 검증에서 지적한 문제점을 모두 수정하고 작업 일지를 갱신한다. BPM 양자화 문제(문제 2)는 해결 방법을 검토해 반영한다.
- 사전 확인: `docs/PROJECT_CHARTER.md`, `docs/PROJECT_STATUS.md`, `docs/PROJECT_SPEC.md` 관련 절, `docs/AI_WORK_PROTOCOL.md`, 최근 `docs/WORK_LOG.md`, `beatgrid/gui.py`, `beatgrid/analyzer.py`, `run_windows.bat`, `requirements.txt`, 관련 테스트를 확인했다. GitHub 원격은 이 작업 환경에서 직접 확인하지 못했고, 로컬 Git 작업 폴더(`Beat-Grid-Analyzer`)와 실행 복사본(`Beat-Grid-Analyzer-main`)의 핵심 소스가 해시 동일함을 확인한 상태다.
- 검증에서 확인된 현재 상태: beta.41 창 최대 크기 상한 때문에 기본 크기보다 크게 조절할 수 없고 줄인 크기가 다음 실행 상한이 된다. 자동 BPM은 librosa 템포 단계값(합성 120 BPM → 117.45 BPM)을 보정 없이 균일 격자에 사용한다. 실행 BAT는 매번 pip 업그레이드와 패키지 설치를 수행하고 requirements에 상한이 없다. 테스트 파일 2개가 실행 복사본에 없고, 그중 하나는 pytest 형식이라 unittest 실행에서 빠진다. 긴 파일은 전체 파형과 STFT 복사본을 메모리에 유지한다.
- 변경 예정 범위: 창 크기 잠금 해제 시 최대 크기 제한 제거, BPM 단계값 보정(원값 `raw_bpm` 보존, 수동 BPM 우선 유지), 실행 BAT의 불필요한 pip 반복 제거와 requirements 상한, 누락 테스트 동기화 및 unittest 형식 전환, 보컬 에너지 계산의 메모리 복사 축소, 관련 테스트·명세·README·상태 문서·버전 갱신.
- 변경하지 않을 범위: 폴더 구조 통합과 `.venv` 위치 이동, 전체 파일 청크 처리로의 재설계, fold 정책과 반박/두 배 템포 해석, 수동 사용자 결정의 우선순위, 기존 `.bga.json` 스키마와 출력 형식. 이 항목들은 별도 설계와 사용자 확인이 필요해 완료 기록에 남은 과제로 남긴다.
- 영향/위험: 자동 BPM 최종값이 기존 단계값에서 보정값으로 바뀌므로 재분석 시 박자 격자가 달라질 수 있다. `raw_bpm`은 기존 librosa 원값으로 보존하고 수동 BPM은 덮어쓰지 않는다. 실제 미디어 reference set 평가가 아직 없으므로 합성 회귀 결과와 실제 정확도를 구분해 기록한다.
- 검증 계획: 합성 클릭/음악형 신호에서 BPM 보정 전후 오차 비교, 전체 단위 테스트, GUI offscreen 스모크와 창 크기 조절 확인, 합성 MP4 분석→프로젝트→번인 확인. Windows 실기동과 실제 미디어 정확도는 이 환경에서 검증할 수 없어 미검증으로 남긴다.

## 2026-12-12 | 작업 시작 기록: 창 자동 확장 억제, 다중 구간 편집 대비 및 영상 제어 아이콘

- 요청: 창 크기 고정 토글을 켜지 않아도 로그/다중 구간 선택으로 분석기 창이 자동 확장되지 않게 한다. 다중 구간 시간 편집 시 입력 글자와 배경을 구분하고, 영상 창의 재생/오디오 볼륨 버튼은 한글 텍스트 대신 아이콘으로 표시한다.
- 사전 확인: GitHub main의 WORK_LOG, PROJECT_SPEC, AI_WORK_PROTOCOL 및 `beatgrid/gui.py`, `beatgrid/preview.py`, `beatgrid/lyrics.py`, `beatgrid/theme.py`, 관련 테스트를 확인했다.
- 현재 상태: main window는 저장 geometry만 복원하고 content-driven 최소 크기 증가를 제한하지 않는다. 다중 구간 QTableWidget 편집기 색 규칙이 없다. 영상 창의 재생 및 볼륨 버튼은 한글 텍스트를 표시한다.
- 변경 범위: 저장된 분석기 geometry를 기본 최대 크기로 적용하고 lock 토글은 그 크기 상한 아래 현재 크기를 고정한다. 다중 구간 셀 편집기의 foreground/background/selection 색을 지정한다. 별도 미리보기와 가사 편집창의 재생/볼륨 버튼을 Qt 표준 아이콘으로 바꾼다.
- 영향/검증: 분석 데이터와 미디어 출력은 변경하지 않는다. 화면 UI 및 사용자 설정만 변경한다. 실제 Windows 창 크기 동작/스타일 렌더링은 실행 여부를 완료 기록에 남긴다.

## 2026-12-12 | 작업 완료 기록: 창 자동 확장 방지, 다중 구간 편집 대비 및 영상 아이콘

- 완료 상태: beta.41. 창 잠금 토글이 꺼져 있어도 분석기 창의 현재/복원 크기를 최대 크기로 적용해 긴 오류 로그나 다중 구간 UI에 따른 자동 확장을 막는다. 잠금 토글은 기존처럼 현재 크기를 고정한다.
- UI 변경: 다중 구간 표 셀 편집기의 입력 글자/배경/선택 색을 명시했다. 미리보기·가사 편집창에서 재생/일시정지와 볼륨 버튼은 표준 미디어 아이콘으로 표시하고 한국어 툴팁 및 접근성 이름을 제공한다.
- 문서/버전: PROJECT_SPEC, PROJECT_STATUS, README와 버전을 beta.41로 갱신했다.
- 검증: `python -m py_compile` 및 `git diff --check` 통과. 자동 테스트와 Windows GUI 실기동은 실행하지 않았으며 창의 실제 크기 동작, 색 대비 및 아이콘 렌더링은 미검증이다.
- 영향/남은 확인: 분석 데이터/미디어 출력은 변경하지 않는다. 기본 상태에서는 저장된 현재 크기보다 크게 수동 조절할 수 없고, 사용자는 작게 조정할 수 있다. 더 크게 조정하려면 크기 고정/기본 크기 동작을 별도로 조정해야 한다.

## 2026-12-12 | 작업 완료 기록: 파형 오류 진단 및 창 크기 고정

- 완료 상태: beta.40 변경을 반영했다. 파형 FFmpeg 실패 메시지는 긴 전체 명령줄을 제외하고 부호가 복원된 종료 코드 및 stderr 마지막 8개 진단 행을 표시한다.
- GUI 변경: 메인 툴바의 `창 크기 고정` 토글은 현재 창 너비와 높이를 잠그거나 다시 조절할 수 있게 한다. 잠금 여부는 QSettings에 저장하고 재실행 때 geometry 복원 후 적용한다.
- 테스트/문서: `tests/test_waveform_controls.py`에 stderr 표시, Windows 종료 코드 변환, 긴 경로 생략 테스트를 추가했다. PROJECT_SPEC, PROJECT_STATUS, README 및 버전을 beta.40으로 갱신했다.
- 검증: Python 구문 컴파일 및 `git diff --check`를 수행한다. 자동 테스트는 실행하지 않았으며 Windows GUI 실기동과 DAY1_M12.mp4 FFmpeg stderr 원인 확인은 미검증이다.
- 영향/남은 확인: 진단을 표시하면 FFmpeg 실패가 난 정확한 원인을 사용자 로그에서 확인할 수 있다. 특정 MP4의 디코딩 실패를 이 변경만으로 해결했다고 단정하지 않는다.

## 2026-12-11 | 작업 시작 기록: 두 영상 창의 오디오 볼륨 조절 창 추가

- 요청: 영상 분석기의 별도 미리보기 창과 가사 편집창에서 사용할 오디오 볼륨 조절 창을 만든다.
- 사전 확인: GitHub `docs/WORK_LOG.md`, `docs/PROJECT_SPEC.md`, `docs/PROJECT_STATUS.md`, `docs/AI_WORK_PROTOCOL.md`, `README.md` 및 `beatgrid/preview.py`, `beatgrid/lyrics.py`, 관련 테스트를 확인했다. Notion 검색에서는 이 저장소에 직접 연결되는 설계 자료를 찾지 못했다.
- 현재 동작: 두 창 모두 자체 `QMediaPlayer`/`QAudioOutput`를 사용하나 음량 조절 UI가 없다.
- 변경 범위: 공유 재사용 `AudioVolumeDialog`를 추가하고 각 영상 창에서 비모달로 열 수 있게 연결한다. 0~100%를 Qt 출력 범위에 매핑하는 테스트를 추가하고 PROJECT_SPEC, PROJECT_STATUS, README, 버전 및 작업 기록을 갱신한다.
- 영향/검증: 각 볼륨 창은 자신이 속한 영상 창의 오디오 출력만 조절한다. 분석 데이터, 영상 프레임, 싱크/내보내기에는 영향을 주지 않는다. 자동 테스트와 Windows GUI 실기동은 실행 여부를 완료 기록에 정확히 남긴다.

## 2026-12-11 | 작업 완료 기록: 두 영상 창의 오디오 볼륨 조절 창 추가

- 완료 상태: beta.39. 별도 미리보기와 가사 편집창에 `오디오 볼륨` 버튼을 추가하고, 재생 중에도 조작 가능한 비모달 볼륨 창을 공통 구현으로 연결했다.
- 코드/테스트: `beatgrid/audio_volume.py`에 0~100% 슬라이더와 QAudioOutput 실시간 제어를 추가했다. `beatgrid/preview.py` 및 `beatgrid/lyrics.py`에서 해당 창을 열도록 연결했다. `tests/test_audio_volume.py`에 퍼센트 변환과 범위 제한 테스트를 추가했다.
- 문서/버전: PROJECT_SPEC, PROJECT_STATUS, README 및 버전을 1.2.0-beta.39로 갱신했다.
- 검증: 자동 테스트를 실행하지 않았다. 따라서 추가 테스트는 미검증이다. Windows에서 두 영상 창의 실제 재생 음량, 비모달 창 표시, GUI 종료 동작도 미검증이다.
- 영향 범위: 각 볼륨 창은 그 창의 영상 재생에 연결된 QAudioOutput만 제어한다. 분석 데이터와 저장 파일 형식은 변경하지 않았다.

## 2026-12-11 | 작업 완료 기록: 테스트 오류 수정, 클립 내 다중 구간 분석, 첫 박 검증 및 선택 파일 분석 UI 개선

- 완료 상태: 로컬 작업 폴더(`Beat-Grid-Analyzer-main`)에 코드·테스트·문서 반영 완료. (`.git` 미포함 폴더이므로 데스크탑/GitHub 저장소 반영은 사용자 수동 동기화 필요)
- 주요 작업 내용:
  1. **기존 실패/에러 테스트 8건 및 버전 표기 수정**:
     - `tests/test_timecode_defaults.py`: `beatgrid.analyzer.shutil.which` 대신 `beatgrid.analyzer.resolve_ffmpeg_binary`를 mock하도록 수정 (5건).
     - `tests/test_burn_cancellation.py`: 이스케이프 오타(`\\n` → `\n`) 수정 (1건).
     - `tests/test_waveform_controls.py`: `_amplitude_y` 클램프(`10`) 및 `_scrollbar_state` 중앙 스크롤(`375`) 기대값 정정 (2건).
     - `README.md`: 본문·버전 정보의 `1.2.0-beta.36`을 `1.2.0-beta.38`로 통일.
  2. **클립 내 다중 구간(다중 곡/템포 변화) 분석 기능 추가**:
     - `beatgrid/segments.py` 신규: 구간 정규화(`normalize_segments`), 무음 구간 및 로컬 템포 변화 기반 자동 구간 후보 탐지(`detect_clip_segments`).
     - `beatgrid/analyzer.py`: 단일 오디오 로딩·HPSS·STFT 공유 후 구간별 독립 BPM/첫 박/보컬 판정을 계산해 통합하는 `_analyze_segments_internal` 추가. 다중 구간 시 TXT 구간별 헤더 및 SRT 구간별 BPM 출력, `.bga.json` 저장/복원 지원(기존 단일 곡 스키마 하위 호환).
  3. **첫 박 지정 검증 및 대안 후보 추천 추가**:
     - `verify_first_beat_candidates`: 현재 1박 앞뒤 ±3박의 국소 타격 지지 및 4박 주기 강박 비율을 계산해 신뢰도(`높음`/`보통`/`낮음`)와 대안 후보를 산출.
     - `beatgrid/gui.py` 및 `beatgrid/waveform_widget.py`: 검수 상단 첫 박 검증 바 및 `추천 대안 박으로 이동` 버튼, 파형 대안 후보선·구간 경계선/라벨 표시 추가.
  4. **선택 파일 전용 분석 및 파일별 다중 구간 격리 UI 개선**:
     - `beatgrid/gui.py`: 전체 목록 일괄 분석 대신 왼쪽 목록에서 **선택한 파일만** 분석하도록 변경(단일 파일 목록 시 자동 선택).
     - 파일별 다중 구간 상태(`file_segments`)를 분리 저장해 다른 파일에 영향을 주지 않도록 격리.
     - 파일명 중심 표시(`[다중구간 N개]` 배지, 전체 경로 툴팁), 고대비 선택 스타일, `전체 선택`/`선택 해제` 버튼, 하단 선택 상태 라벨 및 분석 버튼 실시간 대상 표기 추가.
  5. **시간 표시 시:분:초(`HH:MM:SS.mmm`) 통일**:
     - `beatgrid/segments.py`: `format_hms`, `parse_time_input` 추가 (`HH:MM:SS.mmm`, `MM:SS.mmm`, 일반 초 입력 모두 호환).
     - `beatgrid/gui.py`: 박 단위 검수 표(`타임코드`), 다중 구간 표(`시작`/`끝`/`Offset`), 첫 박 검증 안내 및 로그의 시간 표시를 `HH:MM:SS.mmm` 형식으로 통일.
- 변경/신규 파일:
  - 신규: `beatgrid/segments.py`, `tests/test_segments_and_verification.py`
  - 수정: `beatgrid/analyzer.py`, `beatgrid/waveform_widget.py`, `beatgrid/gui.py`, `README.md`, `tests/test_timecode_defaults.py`, `tests/test_burn_cancellation.py`, `tests/test_waveform_controls.py`, `docs/WORK_LOG.md`
- 검증:
  - `.\.venv\Scripts\python.exe -m unittest discover -s tests` → **90개 테스트 전체 통과 (`OK`)**
  - `QT_QPA_PLATFORM=offscreen` 환경에서 `MainWindow` 생성, 선택 파일 라벨/버튼 갱신 및 파일별 다중 구간 격리 스모크 테스트 통과.
  - 실제 Windows GUI 실기동, 장시간 라이브 실음원/영상 번인은 데스크탑 환경에서 확인 필요.

## 2026-12-07 | 작업 완료 기록: FFmpeg/FFprobe 경로 자동 탐색 개선

- 완료 상태: 공통 실행 파일 탐색기와 분석/번인 연결, 테스트 코드 및 문서 반영을 GitHub main에 완료했다.
- 원인 확인: 사용자 PC의 `where.exe ffmpeg` / `where.exe ffprobe`는 미발견이었고, 일반 경로에도 없었다. 실제 실행 파일은 OneDrive/Documents/MediaConverter의 버전 폴더 안에 있었으며 사용자 제공 버전 출력으로 ffmpeg와 ffprobe 모두 정상 실행(FFmpeg 종료 코드 0)을 확인했다. PATH 미등록이 기존 탐색 실패의 직접 원인이었다.
- 변경 파일: `beatgrid/ffmpeg_utils.py` 신규, `beatgrid/analyzer.py`, `beatgrid/subtitle_burner.py`, `tests/test_ffmpeg_utils.py` 신규, `docs/PROJECT_SPEC.md`, `docs/PROJECT_STATUS.md`, `README.md`.
- 설계: 명시 환경 변수 경로 → PATH → 제한된 일반 설치 위치/OneDrive Documents MediaConverter의 버전별 FFmpeg 폴더 순으로 탐색한다. 전체 디스크 검색은 하지 않는다.
- 비변경 범위: BPM/beat_times/첫 박/보컬 판정, 미디어 시간축, FFmpeg 변환/인코딩 옵션, 취소·타임아웃·무콘솔 처리, 출력 포맷은 변경하지 않았다.
- 검증: 사용자 제공 PowerShell 결과로 설치 파일 존재 및 ffmpeg/ffprobe 실행을 확인했다. resolver 테스트 코드를 추가했으나 자동 테스트는 실행하지 않았다. Windows GUI 실행, OneDrive 경로 자동 탐색의 실제 실행, DAY2_M04_RUDE.mp4 분석 및 실제 MP4 번인은 미검증이다.
- GitHub 커밋: 시작 기록 `81f9ddd582abeb144a9caf8cbc8a313c00f17793`; resolver `c12fde2299c05138b18d045274d26ab0a79194c1`; 테스트 `b5866822c0f59ee42999073c2eb5801aa5eddcf0`; analyzer `ec385189e9d19d8259cc9dad2a1e47eb0ac3291d`; subtitle burner `e20c55145c1fc91d674f7e22d77bc55df9d7d25a`; 문서 최종 커밋은 아래 GitHub 변경 이력 참조.
- 다음 단계: 사용자 PC에서 Git 동기화 후 DAY2_M04_RUDE.mp4 분석을 재실행해 resolver 실제 동작을 확인한다.

## 2026-12-07 | 작업 시작 기록: FFmpeg/FFprobe 경로 자동 탐색 개선

- 요청 및 목표: 회사 PC에서 AAC/동영상 분석이 FFmpeg 미탐지로 실패한 원인을 확인했다. FFmpeg/FFprobe 실행 파일은 OneDrive 문서의 MediaConverter 하위 폴더에 존재하고 두 실행 파일 모두 정상 실행되지만 PATH에는 등록되지 않았다. PATH 등록 여부에 관계없이 분석기에서 설치된 실행 파일을 탐색하도록 개선한다.
- 기준 브랜치: main. 사전 확인: `docs/WORK_LOG.md`, `docs/PROJECT_SPEC.md`, `docs/AI_WORK_PROTOCOL.md`, `docs/PROJECT_STATUS.md`, `README.md`, `beatgrid/analyzer.py`, `beatgrid/subtitle_burner.py`, `beatgrid/startup.py`, `beatgrid/process_utils.py`, `run_windows.bat`, `run_windows.vbs`, 관련 테스트.
- 현행 구현: 분석기 AAC/영상 오디오 추출은 `shutil.which("ffmpeg")`, 영상 메타데이터 판독은 `shutil.which("ffprobe")`, 번인은 `shutil.which`로 두 실행 파일을 찾는다. PATH 외부 설치 위치를 탐색하지 않는다. README는 FFmpeg 설치 후 PATH 등록을 요구한다.
- 설계 방향: 공통 실행 파일 resolver를 추가한다. 우선순위는 명시적 환경 변수 경로, PATH, 사용자 문서의 일반적인 MediaConverter/FFmpeg 배포 폴더 등 제한된 후보 탐색으로 한다. FFmpeg와 FFprobe를 동일한 bin 폴더에서 찾고, 사용자별 절대 경로를 코드에 고정하지 않는다. 기존 subprocess 명령, 취소/타임아웃, 무콘솔 실행 및 미디어 처리 로직은 유지한다.
- 변경 예정: 신규 `beatgrid/ffmpeg_utils.py`, analyzer.py, subtitle_burner.py, 관련 단위 테스트, PROJECT_SPEC/PROJECT_STATUS/README/WORK_LOG. BAT/VBS 실행기 및 BPM/박자 분석 알고리즘, 출력 포맷, 타임코드 계산은 변경하지 않는다.
- 위험 및 회귀 검토: 환경 변수에 디렉터리 또는 실행 파일 경로가 지정된 경우 처리, PATH 우선순위 유지, ffmpeg/ffprobe 버전 폴더 이름이 달라도 탐색, OneDrive가 없는 PC에서 예외 없이 동작, PATH에 한쪽만 있고 다른 한쪽은 같은 설치 폴더에 있는 경우를 테스트한다. 임의의 전체 디스크 검색은 성능/권한 문제로 수행하지 않는다.
- 검증 계획: resolver의 PATH/환경변수/일반 폴더 탐색과 미발견 테스트를 추가하고 가능한 경우 자동 테스트를 실행한다. GitHub main에서 변경 파일을 다시 읽어 반영 여부를 확인한다. 이 실행 환경에서 Windows 미디어 디코딩/GUI 실기동은 사용자 PC에서 별도 확인이 필요하며 실제 실행 전까지 미검증으로 남긴다.

## 2026-12-06 | 작업 완료 기록: 전역 환경 설정 관리 및 파형 조작 UI

- 완료 상태: beta.36 구현/문서/테스트 코드 GitHub 반영. 테스트 실행 및 Windows 실기동은 미검증.
- 사전 검토 결과:
  - 기존 GUI는 분석 설정을 위젯의 코드 기본값으로 초기화하고 QSettings 사용자 환경 저장을 하지 않았다.
  - 폴더별 `bpm.json`은 opt-in으로 BPM/Offset/분석 구간 override만 보관했다.
  - `.bga.json`은 프로젝트별 출력 설정(`beats_per_line`, `group_beats`, `srt_time_basis`)을 보관하고 프로젝트 선택 시 GUI 설정 위젯을 덮어썼다. 사용자 환경 저장이 없어 재실행 시 한 줄 표시 값 등이 유지되지 않았다.
  - 프로젝트 로드/선택 시 위젯 변경 신호가 사용자 기본값 저장에 연결되면 환경값이 프로젝트 값으로 오염될 위험이 있어, 프로젝트 설정 적용 시 signal blocker를 적용했다.
  - 파형은 이미 가로 Fit/Zoom/Scroll 및 beat row 선택을 지원했으나 세로 진폭 배율 조정은 없었다.
- 변경 파일:
  - `beatgrid/user_settings.py` 신규: QSettings 기반 사용자 환경 저장/복원, 기본값, 항목별 범위/enum 검증 및 필드 단위 fallback.
  - `beatgrid/gui.py`: BPM/Offset/분석 구간/민감도/한 줄 표시/묶음/DF-NDF/SRT 설정 자동 저장, 다음 실행 복원, 기본값 복원 버튼, 창 크기/위치 및 좌우·검수 분할/설정 펼침/bpm.json 체크 상태 저장. 프로젝트 출력 설정 적용 시 위젯 signal을 차단해 사용자 기본값을 덮어쓰지 않는다.
  - `beatgrid/waveform_widget.py`: 파형 세로 진폭 0.25~4.0배 조절과 1배 초기화 추가. 0선 기준 양/음 envelope를 유지하며 시각화 계산에만 적용.
  - `tests/test_user_settings.py`: 기본값, QSettings round-trip, 잘못된 값 fallback, bool을 박수 정수로 오인하지 않는 테스트 추가.
  - `tests/test_waveform_controls.py`: 세로 배율, clamp 및 표시 매핑 테스트 추가.
  - `docs/PROJECT_SPEC.md`, `docs/PROJECT_STATUS.md`, `docs/WAVEFORM_DESIGN_REVIEW.md`, `README.md`, `beatgrid/version.py` 갱신. 버전 1.2.0-beta.36.
- 설정 관리 정책:
  - 사용자 기본값은 이 PC의 사용자별 QSettings에 저장한다.
  - 프로젝트별 출력 설정은 해당 프로젝트를 선택했을 때만 출력 UI에 반영하고 사용자 기본값에 자동 저장하지 않는다.
  - 폴더별 bpm.json의 기존 파일별 BPM/Offset/분석 구간 override 구조는 변경하지 않는다.
  - 기본값 복원은 사용자 환경 설정만 바꾸고 기존 분석 프로젝트/bpm.json/미디어/출력은 건드리지 않는다.
  - 내부 고정 `min_run=2`는 저장/노출하지 않는다.
- 외부 UX 참고: Audacity 공식 매뉴얼의 peak envelope 표시, 시간축 확대와 독립된 수직 진폭 zoom/reset 원칙을 참고했다. dB/RMS/클리핑/오디오 편집은 범위 밖으로 유지했다.
- 비변경 범위: 분석 알고리즘, BPM/Offset 계산, beat_times/첫 박/수동 판정, .bga.json schema, TXT/SRT/CSV 시간축/포맷, 가사 편집/번인 코드는 변경하지 않았다.
- 검증:
  - GitHub에서 모든 변경 파일을 재조회해 핵심 구현/문서/테스트 포함 여부를 정적 확인했다.
  - 자동 테스트 실행은 하지 않았다. 실행 환경에 PySide6가 설치되어 있지 않아 GUI 의존 테스트를 시작할 수 없었다. QSettings round-trip 및 파형 계산 테스트는 코드만 추가된 상태이며 통과로 간주하지 않는다.
  - Windows Qt GUI, QSettings 실제 사용자 저장소, 재실행 복원, 복수 프로젝트 선택 시 기본값 비오염, 창/분할 상태 복원, 실제 파형 시각 확인 및 장시간 파일 성능은 미검증이다.
- 남은 위험:
  - Qt QSettings의 Windows 사용자별 실제 저장 경로/권한 및 이전 설치 환경과의 사용자 계정 경계 확인 필요.
  - 프로젝트를 선택한 상태에서 사용자가 설정 위젯을 직접 변경하면 그 값은 의도적으로 새 사용자 기본값이 된다. 프로젝트별 출력값 저장은 기존 저장/재출력 흐름을 통해 별도로 수행해야 한다.
  - QSettings 저장소가 OS 수준에서 읽기/쓰기 불가할 때 GUI 상태 표시와 fallback은 실기동 확인 필요.
- 환경 기본값 복원 버튼을 누른 상태에서 프로젝트가 선택되어 있으면 사용자 기본값만 저장한 뒤 현재 프로젝트의 출력 설정 표시를 복원하도록 보완했다. 진폭 배율을 복원할 때 차단된 위젯 신호 대신 캔버스 표시값도 직접 갱신한다. gui.py 최종 reset 보완 커밋 `fe4daec7b3af749e494d371253a476982387ec6b`.
- GitHub 커밋:
  - user_settings.py `7be2abfa58e29a329eb2e6a408bcfb1288a774af`, 최종 보완 `cc8c031a7c6141e26bedcd2d08b61dd1de9b882d`
  - gui.py `3d6f36e6878f8613d446bbc8d94913fd4a2f6ad8`, splitter 저장 보완 `156e63eeb64f14070afe4f766cdbb92231ed45fc`
  - waveform_widget.py `bbcae07106105a82165f1b3b3e7ddedf1bdb7192`, 0선 렌더링 보완 `9527f99bea337a5db5b721d0794d576372174351`
  - tests `095ce6f015f4eee82699f55c1c332afda7c9c08b`, `81d68896c6d2eb6fc1974f827ae6585ba16717a2`
  - PROJECT_SPEC `3bd375d83e9a02cc6ec0a172da537566c2ece510`; README `bc76075a33b29ffbdb1f629783d55eeb92c92bb5`; PROJECT_STATUS `6dc21bc83a169becc2a53e71e658239034344a40`; version `4f52b01c40334af1805d197d9b68ecc7ec2f43f0`.
- 후속 보완: 사용자가 프로젝트를 선택한 상태에서 출력 설정을 직접 변경한 뒤 다른 프로젝트로 전환하면 변경값이 세션에서 사라질 수 있음을 발견했다. `_save_environment_settings`에서 현재 선택 프로젝트의 메모리 내 출력 설정도 함께 갱신하도록 보완했다. 프로젝트 파일에 영구 반영하는 기존 저장/재출력 동작은 유지한다. gui.py 최종 커밋 `f51fa60633e9298870cc8607b0dc1e70c4d2afc0`.
- 최종 확인 커밋: user_settings.py `b53174a85d3d337a9ed4c7e48f6117ca4c7f2bf1`; waveform_widget.py `9527f99bea337a5db5b721d0794d576372174351`; GUI splitter state `156e63eeb64f14070afe4f766cdbb92231ed45fc`. 앞서 기록한 초도 커밋 이후의 보완 커밋까지 포함한다.
- 다음 단계: Windows Python 3.13 환경에서 테스트 실행 후, GUI에서 한 줄 표시 칸 수를 4로 변경→종료→재실행→4 복원 확인. 프로젝트별 8/4 값이 사용자 기본값을 오염시키지 않는지 확인. 파형 진폭 0.5/1/2/4배와 Fit/Zoom/Scroll, 첫 박 강조 및 beat row 선택의 실제 화면을 확인한다.

## 2026-12-06 | 작업 시작 기록: 전역 환경 설정 관리 및 파형 조작 UI 통합 검토

- 요청: 분석기 전체 환경 설정의 저장/복원/우선순위와 UI 구성을 검증하고, 효율적인 관리 체계를 설계·개발한다. 이전에 보류한 파형 제어도 함께 확인해 필요한 기능을 포함한다. 외부 프로그램의 검증된 UX 아이디어는 제품 구조에 맞게 적용한다.
- 기준 브랜치: 기본 브랜치(main). 사전 확인: PROJECT_CHARTER, PROJECT_STATUS, PROJECT_SPEC, AI_WORK_PROTOCOL, WORK_LOG, README, WAVEFORM_DESIGN_REVIEW 및 gui.py, analyzer.py, waveform.py, waveform_widget.py, preview.py, 관련 테스트와 version.py/requirements.txt.
- 현재 확인: GUI는 분석 설정을 코드 기본값으로 생성하며 QSettings 기반 사용자 환경 저장은 없다. bpm.json은 체크박스 선택 시 파일 폴더별 BPM/Offset/분석 구간만 저장한다. .bga.json은 프로젝트별 출력 설정을 저장하고 프로젝트 로드 시 GUI 설정 위젯을 덮어쓴다. 따라서 한 줄 표시 칸 수는 신규 분석 작업에 전달되지만 프로그램 기본 환경값으로 영구 저장되지 않으며 프로젝트 선택에 따라 바뀔 수 있다.
- 파형 현황: 메인 검수 파형에는 Fit/확대/축소/수평 스크롤과 박자선 선택이 구현되어 있다. 미리보기 탐색 바는 캐시 파형 표시만 제공한다. 파형의 세로 진폭 스케일 조정, 명확한 현재 뷰 초기화/상태 피드백 등은 별도 구현 여부와 사용자 요청 맥락을 추가 확인한다. 기존 설계상 파형은 읽기 전용 검수이며 BPM/Offset/beat_times를 직접 변경하지 않는다.
- 변경 예정: 전역 사용자 환경 설정 모듈 신규, GUI 초기화/저장/프로젝트 적용 경로, 설정 UI/파형 제어 UI, 관련 테스트, PROJECT_SPEC/PROJECT_STATUS/README/버전/WORK_LOG. 사용자별 설정과 프로젝트별 설정, 폴더별 bpm.json의 우선순위를 명확히 분리한다.
- 변경하지 않을 범위: 분석 알고리즘, BPM/Offset 산출, beat_times/첫 박/수동 판정 데이터, .bga.json schema, TXT/SRT/CSV 시간축/포맷, 가사 편집/번인 동작. 기존 프로젝트 설정을 자동으로 재저장하거나 bpm.json의 의미를 변경하지 않는다.
- 영향 및 위험: QSettings 키 누락/형식 오류/범위 밖 값, 프로젝트 로드 시 설정 저장 신호 누출, 여러 프로젝트 선택 시 프로젝트 값과 사용자 기본값의 혼선, 설정 저장 시점/앱 비정상 종료, 파형 캐시 없는 구 프로젝트, 장시간 파형 렌더링 성능을 검토한다. 프로젝트 설정 적용은 signal blocker로 전역 기본값을 오염시키지 않으며, 사용자가 직접 조정한 환경 기본값만 영구 저장한다.
- 검증 계획: 설정 serialize/validate/default/fallback 단위 테스트, QSettings 임시 저장소 round-trip 및 손상값 fallback, 프로젝트 설정 적용과 사용자 기본값 분리 정적/단위 테스트, 파형 세로 스케일/줌/스크롤 좌표 매핑 테스트, 기존 waveform/preview 및 분석/프로젝트 출력 회귀 테스트를 추가한다. 가능한 테스트는 실행하고 실행 불가 시 명시한다. GitHub main 재조회로 모든 변경 파일을 확인한다.
- 외부 UX 참고: DAW/오디오 편집기에서 널리 쓰이는 비파괴 확대/축소, Fit, 수평 탐색, 세로 진폭 확대, 재생헤드/마커와 편집 데이터 분리 원칙을 적용한다. 파형을 클릭하거나 확대 조정해도 분석 결과가 자동 수정되지 않는 기존 Charter 기준을 유지한다.

# 작업 일지

이 파일은 현재 진행 중인 작업과 최근 완료 작업을 기록한다. 전체 과거 이력은 아래 원문 아카이브에서 확인한다.

## 아카이브 이관 기록

- 2026-12-05 beta.35 작업 종료 시점의 기존 WORK_LOG 전체 원문(51KB)을 [작업 일지 스냅샷 아카이브](archive/WORK_LOG_2026-12-05_beta35_snapshot.md)로 보존했다. 현재 파일은 beta.35 및 beta.34의 작업 시작/완료 기록을 유지하며, 이전 기록의 내용은 변경 없이 아카이브에서 확인할 수 있다.

## 최근 작업 기록

## 2026-12-05 | 작업 중 보완: 번인 최종 파일 확정 직전 중단 확인

- 추가 위험 검토: FFmpeg 인코딩이 끝난 뒤 FFprobe 출력 검증 중 중단 버튼이 눌리는 경계에서는 자식 FFmpeg가 이미 종료/분리되어 있어 프로세스 종료만으로 중단을 반영할 수 없다.
- 보완: `subtitle_burner.py`에서 임시 MP4 검증 후 최종 `os.replace` 직전에 stop 상태를 다시 확인한다. 중단 요청이면 `BurnCancelled`로 정리 경로에 진입해 임시 파일과 예약 파일을 제거한다.
- 회귀 테스트: `test_burn_cancellation.py`에 중단 상태 확인이 최종 파일 확정보다 먼저 수행되는 정적 순서 검사를 추가했다.
- 검증 수준: GitHub 코드/테스트 재조회 예정. 테스트 실행과 Windows 실제 FFmpeg 경계 타이밍은 미검증이다.

## 2026-12-05 | 작업 완료 기록: 가사 싱크 복원 및 번인 일시정지·중단

- GitHub 반영 커밋(파일별): gui.py `0d410dc5042901bcf0081b01d46287bd027b9e5a`; subtitle_burner.py 최종 `ff203b50d8bf1cd28c81014a9a2b4bd53cd69025`; burn_control.py 최종 `c10f68dcf4372d3e06bab462ad3e0e076b24c90d`; lyrics.py 최종 `3b2ebd4f76904ad8da13df69a14db7c091bf1c66`; requirements.txt `6ec21632666bfb143cde35729ee8b29c17adaf93`; 테스트 `66489206b1fdb9b0daffc8bd62ce633f18024575`, `20694a4a83bdba2784bb5503b176c0c248909623`, `8e6d170aec741465d6881afb448e443847db8b95`, `7171fb544af514f4a8236c5221ad8c1043c337f2`; PROJECT_SPEC `ad677c473053324aea6760b991a98225000b2267`; PROJECT_STATUS `49969c095c4c946575412ccdaa72bf9bc40d37e6`; README `d4a1741c4790629eca00be66e30e9302a8cc1c7c`; version `49d79813cad390ea910703dc5e139336219bb635`. WORK_LOG의 완료/보완 기록도 별도 커밋으로 반영했다.

- 완료 상태: beta.35 코드/테스트/명세/사용자 문서 반영 완료. 실행 검증은 미완료로 분리한다.
- 가사 복원:
  - `beatgrid/lyrics.py`: TXT가 없으면 기존 가사 JSON의 `lines`로 원문 복원. TXT와 JSON lines가 다르면 잘못된 행에 시간이 적용되지 않도록 timings 자동 적용을 보류한다.
  - 가사 편집 창에 `기존 가사·싱크 불러오기` 버튼을 추가해 JSON을 직접 선택할 수 있다. 기존 편집 내용 교체 전 확인, 다른 미디어 경로일 때 경고/확인, JSON 형식/lines/timings 검증을 수행한다. 불러오기는 현재 메모리 편집기만 변경하고 저장 전까지 현재 프로젝트 파일은 수정하지 않는다.
  - `tests/test_lyrics_restore.py`: JSON의 가사/수동·자동 연결 시간 보존과 잘못된 형식 거부 테스트 추가.
- 번인 제어:
  - `beatgrid/burn_control.py`: psutil 기반 자식 FFmpeg 프로세스 suspend/resume/terminate 및 batch pause 상태/stop 상태 제어 구현.
  - `beatgrid/subtitle_burner.py`: `_run_ffmpeg`에 제어 객체를 전달하고 종료 시 process detach/terminate/kill 정리. 명시적 중단은 `BurnCancelled`로 분리해 오디오 copy 실패 시 AAC fallback이 실행되지 않도록 했다. 기존 partial/reservation cleanup 경로를 유지한다.
  - `beatgrid/gui.py`: 번인 진행 창에 일시정지/재개, 중단 버튼과 확인 대화상자를 추가. 중단 후 현재 미완성 출력 정리 및 대기 파일 skip, 완료 파일 보존을 표시한다.
  - `requirements.txt`: psutil>=5.9 추가.
  - `tests/test_burn_control.py`, `tests/test_burn_cancellation.py`: 제어 상태 전이/중단 계약 테스트 추가.
- 비변경 범위: 가사 JSON schema_version 1, media-relative 타임코드, SRT 생성 규칙, BPM/Offset/첫 박/beat_times/보컬 판정, FFmpeg 필터/품질/오디오 copy→AAC fallback 정책 및 출력 명명은 변경하지 않았다.
- 문서: PROJECT_SPEC, PROJECT_STATUS, README, version.py 갱신. 버전 1.2.0-beta.35.
- 검증 결과: GitHub에 변경 파일을 반영했다. 자동 테스트를 실행하지 않았고, psutil 의존성 설치, Windows Qt GUI, Windows 프로세스 suspend/resume, 실제 FFmpeg 취소/정리, 다중 파일 일괄 번인 및 실제 MP4 재생 검증은 미검증이다.
- 남은 위험/확인: psutil suspend 권한/보안 제품 간섭, 프로세스 일시정지와 종료의 Windows 타이밍, 매우 짧은 인코딩에서 pause/stop 클릭 경쟁은 실기동 확인이 필요하다. 중단된 현재 파일의 미완성/예약 파일 제거와 완료 파일 보존을 실제 BURN 폴더에서 확인한다.

## 2026-12-05 | 작업 시작 기록: 가사 싱크 복원 및 번인 일시정지·중단

- 요청: 가사 편집 창에서 이전에 저장한 가사/시작·종료 싱크를 안정적으로 복원하고, 번인 진행 창에서 현재 인코딩 일시정지/재개 및 전체 작업 중단을 제공한다.
- 사전 확인: PROJECT_CHARTER, PROJECT_STATUS, PROJECT_SPEC, AI_WORK_PROTOCOL, WORK_LOG, README, lyrics.py, subtitle_burner.py, gui.py, theme.py, process_utils.py, requirements.txt 및 기존 테스트 디렉터리 목록을 확인했다.
- 현행 가사 동작/결함: `_load_existing()`은 TXT에서만 가사 원문을 읽고 JSON에서는 timings만 읽는다. TXT가 없고 JSON에 lines가 남아 있어도 가사 원문은 복원되지 않는다. 미디어 경로가 다르면 JSON의 timings 전체를 건너뛴다. 외부 싱크 파일을 직접 선택해 가져오는 UI도 없다. 저장 JSON은 format/schema_version/media_path/lines/timings를 이미 보유하므로 포맷 마이그레이션 없이 복원·가져오기가 가능하다.
- 현행 번인 동작/위험: BurnBatchWorker는 순차 실행, BurnBatchDialog는 진행률/닫기만 제공한다. `_run_ffmpeg()`는 Popen stdout의 progress line을 읽고 `wait()`한다. 작업 스레드만 pause하면 자식 FFmpeg는 계속 동작하므로 실제 프로세스 일시정지가 필요하다. FFmpeg 오디오 copy 실패 시 AAC 재시도를 하므로 중단 요청은 첫 시도/재시도 모두에 전달되어야 하며 중단을 인코딩 실패로 오인해 AAC 재시도를 해서는 안 된다. 출력은 임시 `.partial.mp4` 후 검증/원자 교체하며 실패 시 예약 파일/임시 파일을 제거한다. 일괄 중단 시 이미 완료된 출력은 보존하고 현재 출력의 partial/reservation을 제거하며 대기 작업은 실행하지 않는다.
- 설계: 가사는 TXT가 없으면 JSON `lines`를 fallback으로 사용한다. `기존 가사·싱크 불러오기` 버튼으로 JSON을 선택하고, 미저장 편집 내용 덮어쓰기 확인, 다른 미디어 경로 경고/확인, 선택 JSON의 lines/timings 검증 후 현재 편집기에 가져온다. 원본 JSON은 읽기만 하며 자동 수정/삭제하지 않는다. 저장 시 현재 프로젝트의 TXT/JSON/SRT 경로에 정상 저장한다.
- 번인은 psutil을 명시 의존성으로 추가하고 현재 FFmpeg PID를 suspend/resume한다. 중단은 현재 FFmpeg 프로세스를 terminate하고 필요 시 kill, BurnCancelled로 분리해 AAC fallback을 막는다. pause/resume/stop 상태는 batch control object가 관리하며 pause 상태는 다음 FFmpeg 실행 전에도 유지한다. 중단 시 대기 작업은 건너뛰고 완료 출력은 보존한다. 진행 창에 일시정지/재개 및 번인 중단 버튼을 추가한다.
- 영향/비변경 범위: 가사 JSON schema, media-relative 시간축, 가사 SRT 포맷, beat grid/BPM/Offset/첫 박/보컬 판정은 변경하지 않는다. FFmpeg 필터/인코딩 품질/오디오 copy→AAC fallback/출력 명명 및 원자 검증 경로는 변경하지 않는다. psutil suspend/resume 실패 시 작업을 정상인 것처럼 계속하지 않고 사용자에게 제어 실패를 알린다.
- 검증 계획: JSON fallback/import 파싱, 미디어 경로 경고/확인, timing preservation, BurnCancelled가 AAC fallback을 막는지, pause/resume/stop 제어와 batch pending skip, partial/reservation cleanup을 단위 테스트한다. GitHub 재조회로 변경 내용을 확인한다. 실제 FFmpeg 프로세스 pause/resume 및 Windows GUI/실제 MP4는 Windows 실기동이 필요하며 실행하지 못하면 미검증으로 기록한다.

## 2026-12-05 | 작업 완료 기록: 가사 편집 컨텍스트 메뉴 다크 테마 보강

- 완료 상태: beta.34로 갱신하고 가사 편집 창의 Copy / Select All 컨텍스트 메뉴를 기존 다크 UI 팔레트로 통일했다.
- 코드 변경:
  - `beatgrid/theme.py`: `CONTEXT_MENU_STYLESHEET`를 추가해 메뉴 배경(#20242b), 기본 글자(#f4f6fb), 테두리(#536174), 선택 배경(#34577d), 비활성 글자(#858d99), 구분선(#46515f)을 명시했다.
  - `beatgrid/lyrics.py`: 가사 편집 창에 공통 컨텍스트 메뉴 스타일을 적용했다. QTextEdit의 기본 컨텍스트 메뉴와 QAction/단축키 동작은 변경하지 않았다.
  - `tests/test_context_menu_theme.py`: 기본/선택/비활성 상태와 구분선 스타일 회귀 검사를 추가했다.
  - PROJECT_SPEC, PROJECT_STATUS, README, version.py를 beta.34 기준으로 갱신했다.
- 영향 검토: UI 스타일만 변경한다. 복사/전체 선택 기능, Ctrl+C/Ctrl+A, 클립보드, 가사 내용, 분석 데이터 및 출력에는 변경이 없다.
- 검증:
  - GitHub 반영 후 관련 코드/테스트/문서 파일을 다시 읽어 스타일 상수 연결과 색상 규칙을 정적 확인한다.
  - 자동 테스트 실행 여부와 Windows Qt GUI 실기동 여부는 실제 수행 결과에 따라 별도 표기한다.
  - 현재 작업 환경에서는 Windows 실기동을 수행하지 않았다. 우클릭 메뉴의 실제 표시 결과는 사용자 환경에서 확인이 필요하다.

## 2026-12-05 | 작업 시작 기록: 가사 편집 컨텍스트 메뉴 다크 테마 보강

- 요청: 가사 편집 영역에서 우클릭했을 때 표시되는 Copy / Select All 컨텍스트 메뉴 아이콘의 의미를 설명하고, 밝게 표시되는 메뉴 배경을 기존 다크 UI 테마와 통일한다.
- 사전 확인: PROJECT_CHARTER, PROJECT_SPEC, WORK_LOG, PROJECT_STATUS, README 및 `beatgrid/lyrics.py`, `beatgrid/theme.py`, `beatgrid/gui.py`를 확인했다.
- 확인된 원인: 가사 편집 창에는 `QMenu` 배경색(#20242b)과 선택색(#34577d)이 선언되어 있지만, 개별 메뉴 항목의 기본 배경/글자색, 패딩 및 구분선 스타일은 명시하지 않았다. Windows Qt 스타일에 따라 항목이 운영체제 기본 밝은 색으로 렌더링될 여지가 있다.
- 변경 범위: 컨텍스트 메뉴와 메뉴 항목의 기본/선택/비활성 상태, 구분선, 테두리를 명시해 가사 편집 창의 기존 다크 테마와 통일한다. Copy / Select All의 기능과 단축키, 편집 동작은 변경하지 않는다.
- 영향 검토: 스타일시트만 변경하며 QTextEdit의 기본 컨텍스트 메뉴 생성 및 QAction 동작을 유지한다. 사용자 편집 내용, 클립보드, 단축키, 분석/박자 데이터에는 영향이 없어야 한다.
- 검증 계획: 메뉴 스타일 상수의 색상/상태 규칙을 단위 테스트로 확인하고, GitHub 반영 후 관련 파일을 재조회한다. PySide6 Windows GUI에서 실제 우클릭 메뉴 렌더링은 별도 실기동 확인이 필요하다.



## 2026-12-06 | 작업 시작 기록: 메인 파형 좌우 탐색 조작 보완

- 요청: 사용자가 메인 검수창 파형의 좌우 스크롤이 작동하지 않는다고 보고했다. 기존 문서의 '수평 스크롤 구현' 표기와 실제 사용성이 일치하지 않는 문제를 해결한다.
- 기준 브랜치: main. 확인 문서: PROJECT_SPEC, PROJECT_STATUS, AI_WORK_PROTOCOL, README, WORK_LOG, WAVEFORM_DESIGN_REVIEW. 확인 코드/테스트: `beatgrid/waveform_widget.py`, `beatgrid/gui.py`의 파형 패널 배치, `tests/test_waveform.py`, `tests/test_waveform_controls.py`.
- 현재 구현 확인: 하단 QScrollBar는 연결되어 있으나 range가 고정 0..1000이고 pageStep이 지정되지 않는다. 파형 캔버스에는 클릭 탐색만 있고 드래그 이동/휠 수평 이동이 없다. 클릭 처리도 mousePress 시점에 즉시 실행되어 드래그 탐색을 단순 추가하면 박 선택과 충돌한다.
- 변경 예정: `waveform_widget.py`에서 비례형 스크롤바 thumb/range를 적용하고, 캔버스 좌클릭은 클릭/드래그를 구분해 클릭은 기존 박 선택, 드래그는 수평 팬으로 처리한다. Shift+휠 또는 수평 휠도 이동 입력으로 지원한다. `tests/test_waveform_controls.py`에 스크롤 매핑/범위 계산 회귀 테스트를 추가한다. PROJECT_SPEC, PROJECT_STATUS, README, WAVEFORM_DESIGN_REVIEW, version.py, WORK_LOG를 동기화한다.
- 비변경 범위: 파형 캐시, BPM/Offset/beat_times/첫 박, 박 선택 신호의 의미, 분석 및 TXT/SRT/CSV/프로젝트 데이터는 변경하지 않는다. 파형 이동은 표시 범위만 변경한다.
- 위험/검증: Qt 이벤트의 클릭/드래그 경계, 좌우 끝 clamp, 줌/전체 보기와 스크롤바 thumb 동기화, 선택 박 클릭 회귀를 검토한다. 가능한 단위 테스트를 실행하고, PySide6 미설치 등으로 실행하지 못하면 미검증으로 기록한다. Windows GUI 실기동은 별도 사용자 확인 대상으로 남긴다.

## 2026-12-06 | 작업 완료 기록: 메인 파형 좌우 탐색 조작 보완

- 완료 상태: beta.37 코드/테스트/명세/README/상태/설계 문서 반영 완료. GitHub main에서 변경 파일을 재조회했다.
- 코드 변경:
  - `beatgrid/waveform_widget.py`: 하단 수평 스크롤바의 pageStep과 최대값을 현재 표시 구간/전체 길이 비율로 계산해 손잡이 크기와 이동 범위를 연동했다.
  - 파형 캔버스 좌클릭은 누른 뒤 이동 거리를 확인해 6px 이상 이동하면 드래그 팬, 그 미만이면 기존 커서 이동/근접 박 선택으로 분리했다. 드래그는 beat_selected 신호를 내보내지 않는다.
  - Shift+수직 휠과 장치의 수평 휠을 통한 좌우 이동을 추가했다. 이동은 view_start만 바꾸며 분석 데이터는 수정하지 않는다.
  - `tests/test_waveform_controls.py`: 전체 보기/확대 상태의 스크롤바 비율, 양 끝 clamp, 0 길이 fallback 테스트를 추가했다.
- 문서/버전: PROJECT_SPEC, PROJECT_STATUS, README, WAVEFORM_DESIGN_REVIEW, WORK_LOG 갱신. 버전 1.2.0-beta.37.
- 검증:
  - GitHub main에서 소스/테스트/명세/상태/README/설계 문서/버전/작업 기록을 다시 조회해 반영 내용을 확인했다.
  - 실행 환경에서 PySide6가 설치되어 있지 않아 `python -m unittest tests.test_waveform_controls` 및 GUI 이벤트 테스트를 실행하지 못했다. 테스트는 미실행이며 통과로 간주하지 않는다.
  - Windows GUI 실기동, 실제 마우스 드래그/Shift+휠/수평 휠, 스크롤바 손잡이 조작은 미검증이다.
- 영향/남은 위험: BPM, Offset, beat_times, 첫 박, 파형 캐시, 프로젝트 JSON, TXT/SRT/CSV에는 변경을 가하지 않는다. 실제 Windows 환경에서 드래그 임계값(6px)과 휠 방향/감도를 확인할 필요가 있다.
- 주요 커밋: waveform_widget.py 최종 `cb0ac79438e1a0c04b4f7eea4372efea22f4fd72`; tests/test_waveform_controls.py `d93563511862b6aa6d7d3c875abab47208d7d7bc`; PROJECT_SPEC `576da1cc1d2c44d1575b9736ed4748f47c869a87`; PROJECT_STATUS 최종 `a89ac36457913f931d7a2da23f73506e1003a2a2`; README `e117cdeb9783e3dacd660db9cbaff2da7a9fb026`; WAVEFORM_DESIGN_REVIEW 최종 `efc7d8ac27921ff0f063ef35ba93618314a69e6a`; version.py `10ff2c52c140041291a0abbbd3f7e0009d5ba029`.
- 다음 단계: 사용자의 Windows 환경에서 beta.37을 동기화해 확대 후 (1) 하단 스크롤바 드래그, (2) 파형 좌클릭 드래그, (3) Shift+휠/수평 휠, (4) 짧은 클릭 박 선택을 각각 확인한다. 하나라도 반응하지 않으면 application.log와 함께 이벤트 경로를 재검토한다.

## 2026-12-07 | 작업 시작 및 설계 반영: 자동 검수 데이터·라이브 전체 분석 확장

- 요청: 기존 첫 박 수동 수정 결과를 자동으로 축적해 분석기 개선에 활용하고, 개별 클립이 아닌 장시간 라이브 전체 파일에서 음악 구간을 찾아 각 구간의 비트를 분석하며 곡 내부 템포 변화도 탐지할 수 있도록 설계하고 진행한다. 사용자가 별도 데이터 파일을 만들거나 매번 자료를 전달하는 흐름은 허용하지 않는다.
- 사전 확인: GitHub 기본 브랜치 main의 docs/PROJECT_CHARTER.md, docs/PROJECT_SPEC.md, docs/PROJECT_STATUS.md, docs/WORK_LOG.md, docs/AI_WORK_PROTOCOL.md, README.md, beatgrid/analyzer.py, beatgrid/gui.py, beatgrid/bpm_evaluation.py, tests/test_bpm_evaluation.py 및 저장소 트리를 확인했다.
- 현재 저장 구조 확인:
  - Analysis 및 .bga.json은 raw_bpm/bpm, music_start, detected_first_beat, first_beat_index, beat_times, vocal_flags, auto_vocal_flags 등을 보존한다.
  - 최초 자동 첫 박과 현재 최종 첫 박은 일부 비교 가능하나, 여러 차례 수정한 이벤트 이력은 저장하지 않는다.
  - 기존 평가 모듈은 BPM/beat/downbeat reference 비교 기반이 있으나 사용자 수정 이벤트를 자동 수집하는 저장소와 연결되어 있지 않다.
  - 현재 분석 오디오 로딩은 파일 전체를 읽는 경로이므로 3시간 라이브 분석에는 청크 디코딩/특징 처리 구조가 선행되어야 한다.
  - 음악 시작 후보 감지는 있으나 라이브 전체 다중 구간, 곡 경계 후보 및 tempo map 관리 기능은 없다.
- 설계 결정:
  - 사용자 작업 흐름은 기존처럼 분석·검수·저장으로 유지하고 검수 데이터는 로컬에서 자동 수집한다. 원본 미디어는 자동 업로드하지 않는다.
  - 최초 자동값, 최종 사용자 값, 중간 수정 이벤트를 분리한다. 데이터셋 기록 실패는 기존 프로젝트 저장/출력 실패로 전파하지 않는다.
  - 음악 존재 구간과 곡 경계, 곡 내부 템포 변화는 별도 계층으로 탐지한다. 연속 메들리/무음 없는 전환은 음악 감지만으로 곡 경계를 확정할 수 없으므로 후보 및 사용자 검수 방식으로 설계한다.
  - 라이브 세션은 기존 단일 곡 .bga.json과 별도 프로젝트 모델을 사용하며 모든 beat timestamp는 원본 미디어 시작 기준 상대시간을 유지한다.
  - 곡 내부 템포 변화는 우선 구간별 BPM tempo map 후보로 분석하고, 기존 운영 grid/수동 수정은 shadow 검증 및 사용자 확인 없이 변경하지 않는다.
- 상세 설계: docs/LIVE_AUDIO_AND_LEARNING_DESIGN.md 신규 작성. PROJECT_SPEC, PROJECT_STATUS, README에 향후 확장 범위와 미구현 상태를 기록했다. Charter 원칙과 충돌하지 않으므로 Charter 자체는 변경하지 않았다.
- 이번 단계의 완료 범위: GitHub 문서 설계 반영. 기능 코드, 자동 테스트, 실제 3시간 파일, 음악 경계/tempo map, Windows GUI 검증은 아직 수행하지 않았다.
- 다음 단계: 첫 박 재지정과 박별 보컬 수정 경로를 추적해 사용자 작업을 늘리지 않는 로컬 검수 이벤트 수집을 구현한다. 저장소는 append-safe/중복 방지/복구 가능/개인정보 최소화로 설계하고, 기존 .bga.json 하위 호환과 데이터 저장 실패 격리를 우선 테스트한다.


## 2026-12-07 | 작업 완료 기록: 자동 검수 이벤트 수집 1차 구현 (beta.38)

- 변경 파일:
  - beatgrid/review_dataset.py 신규: 사용자별 LocalAppData/BeatGridAnalyzer/review_dataset.jsonl에 JSONL 이벤트 append. 원본 경로/파일명/미디어를 저장하지 않고 로컬 source_key(경로+파일 메타데이터 해시)만 기록한다.
  - beatgrid/gui.py: 첫 박 재지정 시 이전/새 인덱스 및 타임코드/자동 감지 첫 박을 기록한다. 보컬 판정 저장 및 첫 박 변경 과정에서 실제 변경된 박별 보컬 라벨도 기록한다.
  - tests/test_review_dataset.py 신규: 반복 첫 박 수정 이력, 동일값 무기록, 보컬 변경, 무변경, 잘못된 인덱스/배열 길이 검증 코드를 추가했다.
  - version.py 및 README: beta.38과 변경 범위를 기록했다.
- 안전성: 데이터셋 기록 실패는 GUI 경고 로그로만 처리하고 기존 첫 박 변경/보컬 수정/출력/프로젝트 저장을 중단시키지 않는다. 이벤트에는 원본 경로/파일명 및 음원 콘텐츠를 포함하지 않는다.
- 검증: GitHub에 코드/테스트/문서를 반영하고 관련 파일을 재조회했다. Python 자동 테스트는 실행하지 않았다. 따라서 테스트 통과가 아니다. Python 3.13 환경, Windows GUI, LocalAppData 실제 쓰기 권한/경로, 연속 수정 후 JSONL 복원, 기존 프로젝트/출력 회귀는 미검증이다.
- 한계: source_key는 경로와 파일 크기/수정시각의 해시이며 실제 미디어 콘텐츠 해시가 아니다. 미디어 이동/복사 시 새 key가 생성될 수 있다. 데이터셋을 평가 CLI와 연결하거나 자동으로 정답 데이터로 승격하는 기능은 아직 없다.
- 다음 단계: 로컬 데이터셋 읽기/검증/복구 및 기존 .bga.json과의 매칭을 구현하고, 최초 자동값/최종값과 수정 이벤트를 평가용 레코드로 만드는 절차를 추가한다. 이후 별도 브랜치/모듈로 장시간 청크 처리 기반을 구축한다.

- GitHub 반영 파일별 최종 커밋: review_dataset.py 1557787f7aeca6a601ebee1defc6b6143f6764c3; gui.py 3eda1ce87d63b7c5722a65ac143cbfab0af8156c; tests/test_review_dataset.py 059cc26e5ae06cc405b7b8e24d96122637f2f255; version.py 3ccd0f816d83a50262dde5c5f4d81a305a27f0ae; README.md 1e55c111586fa8c368dbccb810558bb5f4380ad6; LIVE_AUDIO_AND_LEARNING_DESIGN.md cc075a867d4301bb551b2ff3791c3e91a160ab99; PROJECT_SPEC.md 2bff7e48f9a36111579cb3e6f74cb593bfa53673; PROJECT_STATUS.md a16f40cd275f5555acd985490a2d4526eeb8886a. WORK_LOG 최종 반영 후 main 재조회로 확인한다.
