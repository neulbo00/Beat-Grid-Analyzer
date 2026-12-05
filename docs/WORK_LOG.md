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

# 작업 일지

이 파일은 **현재 진행 중인 작업과 최근 작업 단위**만 기록한다. 오래된 이력은 삭제하지 않고 [전체 원본 작업 일지 아카이브](archive/WORK_LOG_2026-12-02_to_2026-12-05.md)에 보존한다. 아카이브는 이관 시점의 WORK_LOG 전체 원문 스냅샷이다. 이관 당시 진행 중이던 작업의 시작 기록은 현재 파일에도 재수록했으며, 완료 기록과 연결하기 위한 의도적인 중복이다.

## 기록 운영 기준

- 작업 단위마다 시작 기록과 완료 기록을 한 쌍으로 남긴다. 작업이 중단되거나 보류되면 완료 대신 중단/보류 기록을 남긴다.
- 하나의 요청 안에서 목적과 검증 범위가 같은 여러 파일 변경은 한 작업 단위로 묶는다. 목적 또는 검증 기준이 독립적이면 별도 작업 단위로 나눈다.
- 기록은 날짜가 아니라 작업 단위의 시작부터 종료까지 묶어 관리한다. 날짜별 일괄 이동이나 제목 개수 기준 자르기는 금지한다.
- 작업 중간 기록은 설계 결정, 범위 변경, 새로 발견된 위험, 검증 결과처럼 다음 작업자에게 필요한 변화가 있을 때만 남긴다. 단순 도구 호출/반복 진행 상황은 기록하지 않는다.
- 보관 기준은 현재 WORK_LOG가 40,000자를 초과하거나 종료된 작업 단위가 30개를 초과할 때 중 먼저 도달하는 시점이다. 가장 오래된 **종료된 작업 단위 전체**를 월별 아카이브로 이동하고, 진행 중인 작업 단위는 절대 분리하지 않는다. 정리 후 현재 파일은 최근 종료 작업 최대 10개와 모든 진행 중 작업을 포함한다.
- 아카이브는 원문을 보존하고 수정하지 않는다. 정정이 필요하면 원문을 고치지 말고 별도 정정 기록을 현재 WORK_LOG에 남긴다.
- 이관 후 현재 WORK_LOG에는 아카이브 파일명, 날짜 범위, 이관한 작업 단위 범위를 기록한다. 과거 원본은 삭제하지 않는다.



## 아카이브 이관 기록

- 2026-12-05 종료 작업 1개(자동 첫 박 타임코드 사후 수정 및 박자 격자 재계산과 후속 사용자 피드백 보완)의 시작/완료 및 후속 기록을 [2026년 12월 작업 아카이브](archive/WORK_LOG_2026-12.md) 끝에 함께 이관했다.

- 2026-12-05 종료 작업 1개(DF/NDF 판별 불가 시 기본값 DF 적용)의 시작/완료 원문을 [2026년 12월 작업 아카이브](archive/WORK_LOG_2026-12.md) 끝에 이관했다. 최근 종료 작업과 진행 중 작업은 현재 파일에 유지한다.

- 2026-12-05 초기 종료 작업 단위 3개(두 영상 창 재생 단축키 통일, VBS 실행기 구문 오류 수정, 프로젝트 절대 기준 및 작업 기록 체계 재설계)의 시작/완료 원문을 [2026년 12월 초기 작업 아카이브](archive/WORK_LOG_2026-12.md)로 함께 이관했다. 원문은 삭제하지 않고 보존했으며, 현재 WORK_LOG에는 최근 종료 작업과 진행 중 작업을 유지한다.

## 현재 진행 중인 작업

## 2026-12-05 | 작업 시작 기록: 스무딩 기본값 복원 및 4박 표시 그룹 분리

- 요청: 잘못 변경된 최소 유지 박 수 기본값을 기존 값으로 복원하고, 사용자가 요청한 원본 박자 묶음 단위를 별도 기능으로 정리한다. 현재 최소 유지 박 수 4를 사용해도 표시 결과가 이전과 같아 보이는 원인을 코드 경로에서 검증한다.
- 사전 확인: GitHub main의 WORK_LOG, PROJECT_SPEC, README, PROJECT_STATUS, analyzer.py, gui.py, lyrics.py, preview.py 및 최소 유지 박 수 회귀 테스트를 확인했다.
- 확인된 원인:
  - `min_run`은 보컬/반주 자동 판정 배열에 적용하는 후처리이며, GUI 값은 Worker를 거쳐 analyze()에 전달된다.
  - TXT/SRT 표시 그룹 크기는 `export_analysis()` 내부의 `group_size = 2`로 고정되어 있다. 따라서 최소 유지 박 수를 4로 바꿔도 가사지/박자 진행 마커는 계속 원본 2박 단위로 묶인다.
  - `min_run=4`가 실제 자동 판정에 미치는 변화는 해당 음원에 1~3박 길이의 짧은 판정 구간이 존재하는지에 달려 있다. 그런 구간이 없으면 판정 결과도 이전과 같을 수 있다. 기존 저장 프로젝트를 불러오는 경우에는 분석을 재실행하지 않고 저장된 판정 배열을 사용한다.
- 설계 결정: `min_run` 신규 기본값과 `Analysis`/`analyze()` 기본값은 기존 2로 복원한다. 표시 묶음은 별도 `group_beats` 설정으로 분리하고 기본 4박을 적용한다. 한 줄 표시 슬롯 수 8은 유지하며, TXT/SRT/미리보기/가사 편집/번인에서 동일한 그룹 단위를 사용한다. CSV와 박별 검수 데이터는 원본 1박 단위로 보존한다.
- 호환성: 기존 프로젝트에 표시 그룹 설정이 없으면 이전 동작을 유지하는 2박으로 읽을지, 새 기본값 4박으로 적용할지의 정책을 별도로 검토한다. 저장 프로젝트의 출력 설정을 통해 사용자가 선택한 그룹 크기를 보존하고, 기존 프로젝트 로드 시 조용히 기존 판정 데이터나 박자 데이터를 재계산하지 않는다.
- 비변경 범위: BPM, Offset, 첫 박 인덱스, beat_times, 박별 에너지, 자동/수동 보컬 판정 원본, CSV 행 단위, 가사 개별 싱크 데이터는 표시 그룹 변경으로 수정하지 않는다.
- 검증 계획: 그룹 생성 경계(첫 박 이전 불완전 그룹, 첫 박 이후 4박 그룹, 마지막 불완전 그룹), TXT/SRT cue 시간, 8칸 진행 마커 순환, 미리보기/가사 편집 전달값, 프로젝트 JSON 왕복, min_run 기본값/전달 경로를 회귀 테스트로 확인한다. 자동 테스트를 실제 실행하지 못하면 미검증으로 기록하고, Windows GUI/실제 미디어는 별도 미검증으로 남긴다.


## 2026-12-05 | 작업 시작 기록: 스무딩 설정 숨김 및 표시 묶음 용어 정리

- 요청: 스무딩(`min_run`)은 기존 기본값 2를 유지하되 분석기 기본설정 화면에서 표시하지 않는다. 사용자가 조절할 설정은 원본 박 개수 기준의 표시 묶음 크기이며 기본 4박이다. 결과 TXT의 '똑딱' 표현을 '묶음'으로 변경한다.
- 사전 확인: GitHub main의 WORK_LOG, PROJECT_SPEC, GUI/analyzer, preview/lyrics/subtitle_burner, 관련 회귀 테스트, README/PROJECT_STATUS/version을 확인했다.
- 현재 상태: beta.32 GUI에는 `min_run` SpinBox가 '최소 유지 박 수'로 노출되어 있고 Worker 로그에도 설정값이 표시된다. 표시 그룹 선택기는 별도로 있으나 라벨이 '한 그룹당 원본 박 수', 툴팁/결과 TXT 용어가 '똑딱'으로 남아 있다. 출력의 그룹 크기 및 프로젝트 저장/복원 전달 경로는 이미 구현되어 있다.
- 변경 범위: `min_run=2` 내부 기본값과 분석 전달은 유지하되 GUI 조절 행과 사용자 로그 노출을 제거한다. 별도 표시 선택기의 라벨을 '묶음당 원본 박 수'로 변경하고 기본 4박/선택 2·4박을 유지한다. TXT의 수량/범례를 '묶음 N개', '묶음 1개 = 원본 N박'으로 바꾼다. BPM, 첫 박, Offset, 박별 타임코드/판정/CSV 및 가사 싱크 데이터는 변경하지 않는다.
- 검증 계획: GUI 설정 행에서 min_run이 제거되고 내부값 2가 유지되는지, 묶음 선택 기본값 4와 프로젝트 전달 경로가 유지되는지, TXT 용어 변경 및 그룹 수/시간 계산 불변을 회귀 테스트로 확인한다. 코드/테스트/PROJECT_SPEC/README/PROJECT_STATUS/WORK_LOG/version을 함께 갱신하고 GitHub main에서 재조회한다. 테스트 실행 환경이 없으면 미실행으로 기록한다。

## 2026-12-05 | 작업 완료 기록: 스무딩 설정 숨김 및 표시 묶음 용어 정리

- 완료 상태: beta.33으로 갱신하고, 스무딩은 내부 기본값 2박으로 유지하면서 분석기 기본설정 화면에서 조절 항목을 제거했다. 사용자가 조절하는 표시 설정은 '묶음당 원본 박 수'이며 기본 4박, 선택 2박/4박이다.
- 코드 변경:
  - `beatgrid/gui.py`: 최소 유지 박 수 SpinBox는 내부 기본값 2로 유지하지만 설정 행에서 제거했다. Worker의 사용자 표시 로그에서도 min_run 수치를 노출하지 않는다. 묶음 선택 라벨/툴팁을 '묶음당 원본 박 수' 기준으로 변경하고 기존 설정 전달 및 저장 경로는 유지했다.
  - `beatgrid/analyzer.py`: 분석 TXT의 요약 수량을 '묶음 N개', 범례를 '묶음 1개 = 원본 N박'으로 변경했다. 실제 그룹 경계, 박별 시간, SRT cue 계산 및 CSV 1박 단위는 변경하지 않았다.
  - `tests/test_minimum_run_default.py`: min_run 내부 기본값 2, GUI에서 최소 유지 박 수 설정 행이 보이지 않는 점, 별도 4박 묶음 설정과 전달 경로를 검사하도록 갱신했다.
  - `tests/test_display_grouping.py`: TXT 출력의 새 '묶음' 문구와 그룹 개수 표기를 검사하도록 갱신했다.
  - `docs/PROJECT_SPEC.md`, README, PROJECT_STATUS, version.py 갱신. 버전은 `1.2.0-beta.33`.
- 영향 검토: 스무딩 알고리즘과 기본값은 변경하지 않았다. 사용자가 조절할 수 있던 min_run UI만 제거했다. 그룹 설정은 기존 `group_beats` 저장값/프로젝트 호환/미리보기/가사 편집/번인 전달 경로를 그대로 사용하므로 묶음 단위 변경이 BPM, 첫 박, Offset, beat_times, 박별 판정, 가사 싱크 및 CSV 행 수를 바꾸지 않는다.
- 검증:
  - GitHub main에서 변경된 9개 파일을 다시 읽어 확인했다. GUI의 min_run 기본값 2 유지, 설정 행 비노출, 묶음 선택/저장 전달, TXT 새 문구, 테스트 기대값, 명세/README/상태/버전/작업 일지 반영을 정적으로 확인했다.
  - 자동 테스트는 실행하지 않았다. 이 세션에서 저장소 실행 환경을 확보하지 않았으므로 테스트 통과로 간주하지 않는다.
  - Windows Qt GUI에서 실제 설정 화면, TXT/SRT 출력, 미리보기/가사 편집/최종 번인 및 사용자 미디어는 미검증이다.
- 주요 커밋: GUI `8fa41f6cd7eb260a9d1afe1d08a681d956e8eb7d`, analyzer `4635cd2c2b0cda196ee38116a7ba89ef9b3b2a16`, 테스트 `6fba33396a53c3606324bc7125531df14dbba2cc` / `2be28e5c246471fcac47bfd835936c03424fe973`, PROJECT_SPEC `3308f5cce667a21b72c6afe060cc8dd1369da422`, README `4281aa40684dce4df2f67e835f763393d6d8bc2a`, PROJECT_STATUS `2eae4a2252dd95b8f81103844829040c7b010b21`, version `b59f7e0884d3291c4e7f2fc41d8df592ac60e1c1`.
- 최종 확인: 본 완료 기록을 포함해 WORK_LOG를 GitHub main에서 다시 읽어 반영 여부를 확인한다.

## 2026-12-05 | 작업 완료 기록: 스무딩 기본값 복원 및 4박 표시 그룹 분리

- 완료 상태: 잘못 4박으로 변경했던 최소 유지 박 수(min_run) 기본값을 2박으로 복원하고, 별도 표시 그룹 설정(group_beats)을 도입했다. 신규 기본 표시 그룹은 4박이며, 사용자는 2박/4박을 선택할 수 있다. beta.32로 갱신했다.
- 원인 검증 결과:
  - GUI min_run 값은 start_analysis()에서 설정 딕셔너리에 담기고 Worker가 analyze(min_run=...)로 전달한다. 분석 엔진은 박별 에너지 판정 후 smooth_flags()를 자동 판정 및 첫 박 이전 후보 판정에 적용한다. 따라서 신규 분석에서 4는 실제로 전달되는 값이었으며, 해당 음원에 1~3박 길이의 짧은 판정 구간이 없으면 최종 자동 판정 배열은 2와 같을 수 있다.
  - 표시 그룹은 별도 로직이며 이전 export_analysis()의 group_size = 2 상수로 고정되어 있었다. min_run을 4로 바꾸어도 TXT/SRT 그룹 크기는 바뀌지 않는 것이 코드상 확정 원인이다.
  - 저장된 .bga.json을 불러오는 경로는 미디어를 재분석하지 않고 저장된 vocal_flags/auto_vocal_flags를 복원한다. 따라서 min_run 설정만 변경하거나 프로젝트를 다시 열어도 기존 판정 배열이 재계산되지 않는다.
- 코드 변경:
  - beatgrid/analyzer.py: Analysis.min_run 및 analyze() 기본값을 2로 복원. build_display_groups()를 추가해 첫 박 이전 불완전 그룹, 기준 이후 그룹, 마지막 잔여 그룹을 분리 계산. export_analysis()에 group_beats를 추가하고 TXT/SRT 모두 같은 그룹 크기를 사용하도록 변경. 프로젝트 output_settings에 그룹 크기를 저장/복원.
  - beatgrid/gui.py: 최소 유지 박 수 기본값 2 복원. 별도 '한 그룹당 원본 박 수' 선택(2박/4박, 기본 4박)을 추가. 분석 Worker의 실제 적용 설정을 로그에 남기고, 신규 분석/수동 수정/첫 박 재지정/프로젝트 로드/가사 편집에서 그룹 크기를 전달 및 저장.
  - beatgrid/lyrics.py, beatgrid/preview.py, beatgrid/subtitle_burner.py: 가사 편집 미리보기, 메인 미리보기, 최종 영상 번인도 프로젝트의 동일한 그룹 크기를 사용하도록 연결.
  - 기존 프로젝트에 group_beats가 없으면 새 기본값 4박을 적용한다. 표시만 재구성하며 기존 박별 타임코드/에너지/자동·수동 판정은 재분석하거나 변경하지 않는다. 기존 프로젝트의 min_run 저장값과 기존 판정 배열은 그대로 보존한다.
  - CSV 및 박 검수표는 원본 1박 단위를 계속 유지한다. 한 줄 8개 표시 슬롯은 유지하며, 4박 설정에서는 한 줄이 원본 32박을 나타낸다.
  - tests/test_minimum_run_default.py: 모델/엔진/GUI의 min_run=2, 별도 4박 표시 설정 및 미리보기/가사/번인 전달 경로 검사 추가.
  - tests/test_display_grouping.py: 첫 박 기준 그룹 경계, 마지막 잔여 그룹, TXT/SRT 그룹 수와 cue 수, CSV 원본 박 행 보존, 프로젝트 설정 왕복 및 구형 프로젝트 기본값 테스트 추가.
  - docs/PROJECT_SPEC.md, README, PROJECT_STATUS, 버전 파일 갱신.
- 회귀/영향 검토:
  - BPM, raw BPM, Offset, 첫 박 인덱스, beat_times, 박별 에너지, CSV 행 단위, 가사 개별 싱크 데이터는 표시 그룹 변경으로 수정하지 않는다.
  - 첫 박 이전 구간은 기존과 같이 앞쪽 불완전 그룹으로 보존하며, 첫 박 이후는 4박씩 묶는다. SRT 진행 마커는 첫 박부터 시작하고 8개 슬롯마다 다음 BAR로 순환한다.
  - min_run=2 복원은 신규 분석 기본값에 적용한다. beta.31에서 min_run=4로 이미 분석해 저장된 프로젝트의 자동/최종 판정 배열을 소급해 2박 기준으로 되돌리지는 않는다. 그 결과를 변경하려면 해당 미디어를 다시 분석해야 한다.
- 검증:
  - GitHub main에서 관련 코드 경로를 정적으로 확인했다. min_run GUI→Worker→analyze() 전달, TXT/SRT 그룹 생성, 프로젝트 설정 저장/복원, 가사 편집/미리보기/번인 전달 경로를 확인했다.
  - 테스트 코드는 추가했으나 이 세션에서 저장소를 체크아웃하거나 Python 3.13 테스트 실행 환경을 확보하지 못해 자동 테스트는 미실행/미검증이다. 따라서 테스트 통과를 주장하지 않는다.
  - Windows Qt GUI 실기동, 실제 음원에서 2/4박 자동 판정 차이, 실제 TXT/SRT 재생 및 최종 MP4 번인 출력은 미검증이다.
- 주요 커밋:
  - 작업 시작 기록: 2bbe6ad92f0bcb4deb4473cd9cf83d154afb2506
  - analyzer: f762ff4bda9d0879fbc552754e00b16e1313382a, 3601ca60108647852d06f8daeecf597cb554699f
  - GUI: 3ec93d164109e5b8f5d57b6099ea6579c62cc9fc, c632dfb2deb00b9c21396b66343f309c1b9c9a9c, aa435c3a08732f735fcd356faf22d443a21ded3b, f6ab2415faa1cc13dc5545630c6f524177e06343
  - 가사 편집/미리보기/번인: 21fe0d45e8b06d2b3febc24fc6a1d0a7583e2f77, 060d9754f0a19cf7df1a02fb32bd18e68afa3cc5, ed3000f1d57ec5de4e5965f90282f1b500606e88, 47774575a7a5cc2f64b2342d85edf90e6ca1774a, 5d78ed8e1e3d77bd0e920fbd8f781f4614025791
  - 테스트: da8f121fb550420be5c76bf4aed04cc10719108d, 23cb4e83c9a381fb919f153c531af1bdff5039c8, 16a74acfe3190986d6beec8bd1d62dd1d2232da6, 8caef0a36f3561232dc38dd40e4974ee4840612e, 28fb0492d2abcc326e04dea6115e32b31ed8e6de, 8c83ca39d11842b8f7b88616715cea111c72207b, cf34a7de6add209623cc466bb5a18378a36e1047, c6d790fcc9ebc6f13212f9f219dd6ce753b66870, 46a00c45d13295b58bd2814ce8ed630716044c3d
  - 문서/버전: README d36e90b24aefd8d9ffd76384d1fa7dc6bba64180, PROJECT_SPEC 9445b8b847c5c783a6ea43f837f9c1b3bbac6d45, PROJECT_STATUS 71882cac7f4d63abe395f16897e1c6020ee3354f, version f7c21fe4a37517e29fc97643ef97ecc3ab384679.
- 후속 보강 커밋: analyzer 출력 설정 허용값 검증 fc5246ab5066c7193c24619bc15531152b48bf09; README 최종 번인 반영 2b9fdb04d1209078414e6f7b24e4c38f40adb758; PROJECT_SPEC 최종 번인 반영 9a5e3453398ea970fe6b79c5b3957b369d6a0749; PROJECT_STATUS 최종 번인 반영 15fdd667e45eb90a5f4af6c748a7f2606a067ced.
- 최종 확인: 변경 코드 5개, 테스트 2개, PROJECT_SPEC, README, PROJECT_STATUS, version.py, WORK_LOG.md를 GitHub main에서 다시 읽어 핵심 설정값/전달 경로/기본값/문서 반영을 정적 확인했다. 해당 커밋의 push workflow run은 조회되지 않았다. Python 자동 테스트 및 Windows GUI/실제 미디어는 미실행/미검증이다.

## 2026-12-05 | 작업 시작 기록: 최소 유지 박 수 기본값 및 번인 창 가독성 재보완

- 요청: 분석 설정의 최소 유지 박 수 기본값을 2에서 4로 변경한다. 번인 진행 창의 글자/배경 대비가 여전히 낮게 보인다는 사용자 피드백에 따라 기존 편집·미리보기 창과 동일한 테마가 실제 모든 텍스트 표시 영역에 적용되도록 재점검한다.
- 사전 확인: GitHub main의 PROJECT_CHARTER, PROJECT_STATUS, PROJECT_SPEC, AI_WORK_PROTOCOL, README, WORK_LOG, beatgrid/gui.py, analyzer.py, theme.py, subtitle_burner.py, version.py 및 tests/test_burn_dialog_theme.py를 확인했다.
- 현재 상태:
  - GUI의 최소 유지 박 수 SpinBox, Analysis dataclass, analyze() 기본 인자는 2다. GUI에서 설정한 값은 Worker에 전달되어 실제 analyze(min_run=...)에 사용된다.
  - 과거 .bga.json에서 min_run 필드가 누락된 경우 load_analysis_project()가 2를 대체값으로 사용한다. 이는 구 프로젝트의 저장 시점 의미를 유지하기 위한 하위 호환 기본값이므로 변경하지 않는다.
  - BurnBatchDialog에는 BURN_DIALOG_STYLESHEET가 적용되어 있고 기본 글자색은 밝은 색, 바탕은 어두운 색이다. 다만 스크롤 영역의 viewport 등 내부 표시 면에 대한 명시가 부족해 Windows 스타일에 따라 기본 팔레트가 드러날 여지가 있다. 이를 포함해 스타일 적용 범위를 강화한다.
- 변경 예정: GUI/엔진의 신규 분석 기본값 4, 번인 창 및 내부 viewport의 배경·글자색 명시, 회귀 테스트, PROJECT_SPEC/README/PROJECT_STATUS/WORK_LOG, 버전 갱신.
- 비변경 범위: 기존 .bga.json에 저장된 min_run 값, 필드 누락 구 프로젝트의 호환 대체값, 박자/보컬 판정 알고리즘 자체, BPM/Offset/첫 박/beat_times/수동 판정, SRT/ASS 위치와 인코딩 설정은 변경하지 않는다.
- 영향 및 검증 계획: 신규 분석의 최소 유지 박 수만 4로 기본화한다. 명시적으로 다른 값을 선택하면 해당 값이 그대로 전달된다. GUI 테마는 번인 진행 창의 표시 계층에 한정한다. 관련 회귀 테스트를 추가하고 정적 구문/대비 검사를 수행한다. Windows Qt 실기동과 실제 번인 화면은 이 환경에서 실행하지 못하면 미검증으로 남긴다.


## 2026-12-05 | 작업 완료 기록: 최소 유지 박 수 기본값 및 번인 창 가독성 재보완

- 완료 상태: 신규 분석의 최소 유지 박 수 기본값을 4박으로 변경하고, 번인 진행 창의 내부 스크롤 표시 영역까지 다크 테마 대비를 명시했다. beta.31 및 관련 코드/테스트/명세/README/상태/작업 기록을 GitHub main에 반영했다.
- 변경:
  - `beatgrid/gui.py`: 최소 유지 박 수 SpinBox 초기값을 4로 변경.
  - `beatgrid/analyzer.py`: `Analysis.min_run` 및 `analyze()` 기본 인자를 4로 변경해 GUI 외부 호출도 동일한 신규 기본값을 사용.
  - `load_analysis_project()`에서 `min_run` 필드가 누락된 구형 프로젝트의 대체값 2는 유지. 기존 저장 데이터의 의미를 조용히 바꾸지 않기 위한 하위 호환 처리다.
  - `beatgrid/theme.py`: 번인 진행 창의 QAbstractScrollArea 및 QListWidget/QTextEdit viewport, 목록 항목에 배경 #15191f와 밝은 글자 #f4f6fb를 명시하고 선택 항목 대비도 지정.
  - `tests/test_minimum_run_default.py` 신규 추가: GUI/Analysis/analyze() 신규 기본값이 4인지 AST 기반 회귀 검사.
  - `tests/test_burn_dialog_theme.py`: 내부 viewport 및 목록 항목 스타일 적용 여부 검사 추가.
  - `docs/PROJECT_SPEC.md`, README, PROJECT_STATUS, 버전을 beta.31로 갱신.
- 영향/회귀 검토:
  - 신규 분석에서만 기본 최소 유지 박 수가 2→4로 변경된다. 사용자가 GUI에서 직접 다른 값을 고르면 기존처럼 Worker를 통해 해당 값이 분석 엔진에 전달된다.
  - 과거 .bga.json에 저장된 min_run 값과 필드 누락 구 프로젝트의 기본 대체값 2는 유지한다. 프로젝트 로드/재출력에서 과거 데이터가 새 기본값으로 변형되지 않는다.
  - 최소 유지 박 수는 보컬/반주 연속 구간의 smoothing에 사용된다. 4로 높이면 1~3박 길이의 짧은 구간이 더 많이 정리될 수 있으므로, 보컬 판정 결과의 실제 변화는 사용자 음원으로 검수해야 한다. BPM/beat_times/Offset/첫 박 및 타임코드 계산은 변경하지 않았다.
  - 번인 창 변경은 Qt 표시 스타일만 다루며 QThread, 작업 큐, 진행률 신호, FFmpeg 명령, SRT/ASS 자막 렌더링 및 출력 데이터에는 영향이 없다.
- 검증:
  - GitHub main에서 관련 소스와 기존 테마 적용 경로를 정적으로 확인했다. BurnBatchDialog가 BURN_DIALOG_STYLESHEET를 직접 적용하는 구조는 유지하고, viewport 스타일 선언을 추가했다.
  - 회귀 테스트를 추가/수정했으나 이 세션에서 저장소 체크아웃 및 Python/pytest 실행을 하지 않았다. 따라서 자동 테스트는 미실행/미검증이다.
  - Windows 10/11 Qt GUI의 실제 번인 진행 창 표시, OS/DPI별 viewport 스타일 적용, 실제 음원에서 최소 유지 4박의 보컬 판정 영향 및 최종 번인 출력은 미검증이다.
- 주요 커밋:
  - 작업 시작 기록: 1697a2e51f0119489d8eb2a44d76a148e66c8d37
  - GUI 기본값: f1bbe84ad8ac43e98afa6236c626d63a010245e1
  - 분석 모델/엔진 기본값: f629d6c670e76a8c002bfb823991bb771237ddde
  - 번인 viewport 테마: 0bb88975124bd084fefdd2d24755d3b139eef6a7
  - 버전 beta.31: d297f95274d082f098c81650dcdd157a7fa84f24
  - 테마 회귀 테스트: 6d002df34ac9f56f526fbacab22fc1ac4c7e40e1
  - 최소 유지 박 수 회귀 테스트: 39633e87a9d82df136fa6ac8da6e8f975ed36baa
  - PROJECT_SPEC: 42aa2700d49768063b631b8205d51bac5953a246
  - README: a6995513b5a5d5e9ac7ce91e4a309a164b7cd0ab
  - PROJECT_STATUS: 458836b5e183d8511913fed1e52c0f7b5b32dc52
- 최종 확인: 수정 파일을 GitHub main에서 다시 읽어 코드/테스트/명세/README/상태/버전/작업 기록의 반영 여부를 확인한다. 사용자 PC의 Windows GUI 및 미디어 실기동 확인은 다음 단계다.

## 2026-12-05 | 작업 완료 기록: 번인 진행 창 가독성 테마 통일

- 완료 상태: 복수 파일 번인 진행 창에 다른 편집·미리보기 창과 같은 다크 테마를 적용하고, 목록/로그/진행률 막대/버튼의 색상을 명시했다. 코드/테스트/명세/README/상태/작업 기록을 GitHub main에 반영했다.
- 원인 및 변경:
  - 기존 BurnBatchDialog에는 별도 stylesheet가 없어 Windows 기본 위젯 테마에 글자와 배경색 선택을 맡기고 있었다.
  - beatgrid/theme.py에 번인 진행 창 전용 고대비 스타일을 분리하고 gui.py에서 적용했다. 배경 #20242b, 목록/로그 #15191f, 본문 글자 #e8eaf0/#f4f6fb, 진행률 채움 #6d9bc8을 명시했다.
  - 버전을 1.2.0-beta.30으로 올렸다.
- 영향/회귀 검토:
  - BurnBatchDialog의 위젯 표시 스타일만 변경했다. 작업 큐, QThread, 진행률 signal, 완료/실패 판정, 닫기 제어, 로그 내용, FFmpeg 명령/인코딩, SRT/ASS 자막 스타일, 분석 결과/시간축/프로젝트 JSON에는 변경이 없다.
  - 새 테마 모듈은 GUI 코드에서만 import하며 분석 엔진이나 미디어 처리 경로는 참조하지 않는다.
  - 기존 편집/미리보기 창의 스타일을 수정하지 않고 번인 진행 창에만 같은 색상 기준을 적용했다.
- 검증:
  - GitHub main에서 수정 소스/테스트/명세/README/상태/버전/아카이브를 다시 읽어 반영 여부를 확인했다.
  - 회귀 테스트 3개(다크 패널/밝은 글자 지정, 본문 패널 10:1 이상 및 진행률 채움 4.5:1 이상 대비, 목록·로그·진행률·버튼 스타일 명시)를 추가했다. 이 세션에서는 저장소 체크아웃 및 Python/pytest 실행을 하지 않았으므로 자동 테스트는 미실행/미검증이다.
  - Windows 10/11 Qt GUI에서 실제 글자 대비, DPI 배율, 진행률 표시 및 로그 스크롤은 실기동하지 않았다. 사용자 PC에서 확인이 필요하다.
- 주요 커밋:
  - 이전 종료 작업 DF/NDF 기록 아카이브: 1bb79955171084281f4f611560046f6b750022fe
  - 작업 시작 기록: fe7bd054ca1acf0190d9320c9e5ca6f4ed56b861
  - 번인 창 테마 적용: b8cf44bf6f6b4f0c51eccfe9547380b786af201e
  - 공통 테마 모듈: 6b805fb2974811b00ce3ce72bb01d53abfdd54d4, 진행률 채움 대비 보강: fe17baf56f3ecfcac5d5aeedf523f00fd4834006
  - 회귀 테스트: d5fff3188d2e6c3ed8deda2fdc6c36007a170051
  - 테스트 정리 및 진행률 채움 대비 검증 추가: c1ffa9c390476b96c70424d6af0762d33a25e464, 15d45cd328f16078f61c190085a5a5b2ce95cfd0
  - 버전: ef0f4e2ed3ac69c695ac36f47a16fcc65fd23e18
  - PROJECT_SPEC: c451ec79abd11408f5f87ea99b3459d72420a57e
  - README: 28c5fd20ff716a695fc35ea1dd70fac908e9618c
  - PROJECT_STATUS: ff988e4419d87bd6e5d9d4515cdcbcfba48f9065
- 최종 확인: 다음 작업에서 GitHub main의 현재 WORK_LOG와 관련 소스를 기준으로 이어간다. 이번 변경은 원격 main에 반영되었으며, 사용자 PC에서의 실제 표시 확인은 미검증 상태다.

## 2026-12-05 | 작업 시작 기록: 번인 진행 창 가독성 테마 통일

- 요청: 복수 파일 번인 진행 창의 글자/배경 대비가 낮아 내용을 읽기 어렵다는 문제를 수정하고 다른 편집·미리보기 창과 다크 테마를 통일한다.
- 사전 확인: PROJECT_CHARTER, AI_WORK_PROTOCOL, PROJECT_SPEC, PROJECT_STATUS, README, WORK_LOG 및 gui.py의 BurnBatchDialog, lyrics.py/preview.py의 기존 스타일을 확인했다.
- 원인: BurnBatchDialog에는 setStyleSheet가 없어 Windows 기본 위젯 테마가 적용된다. 다른 편집·미리보기 창은 배경 #20242b, 패널 #15191f, 밝은 글자 #e8eaf0/#f4f6fb을 명시한다.
- 변경 범위: 번인 진행 창의 대화상자/라벨/목록/로그/진행률 막대/버튼/스크롤바 스타일만 통일한다. 번인 인코딩, 자막 SRT/ASS 스타일, 분석 데이터 및 미리보기 영상 오버레이는 변경하지 않는다.
- 검증 계획: 테마 상수 단위 테스트, Python 정적 컴파일 가능 여부, 관련 코드·문서 정적 회귀 검토. Windows Qt GUI 실기동은 미실행 시 미검증으로 기록한다.


## 2026-12-05 | 작업 완료 기록: 미리보기 탐색 바에 기존 분석 파형 표시

- 완료 상태: beta.29 코드/테스트/명세/README/상태/파형 설계 검토/작업 기록을 GitHub main에 반영했다.
- 구현:
  - beatgrid/preview.py: 기존 QSlider 동작을 유지하는 WaveformSeekSlider를 추가했다. QSlider의 기존 positionChanged, sliderPressed/released, valueChanged 연결과 seek_slider 속성명을 그대로 사용한다.
  - 미리보기 생성 시 waveform.load_waveform_cache(video_path)로 원본 파일 경로/크기/수정 시각/캐시 버전을 검증한 캐시만 읽는다. 캐시 생성이나 오디오 재디코딩은 하지 않는다.
  - 파형 min/max envelope는 화면의 groove 픽셀 폭에 맞춰 축약해 그린다. 재생 위치는 기존 슬라이더 핸들이 나타내며 핸들 영역 위에는 파형을 그리지 않는다.
  - 캐시가 없거나 무효/손상되었거나 읽기 실패 시 파형 레이어 없이 기존 탐색 바가 동작한다.
  - tests/test_preview_waveform.py: 화면 픽셀 열과 파형 bin의 매핑, 빈 차원/범위 밖 열을 확인하는 테스트 3개를 추가했다.
- 영향 재검증:
  - QMediaPlayer, 재생/일시정지, slider drag/click 탐색, 현재/전체 시간 라벨, 기존 eventFilter/단축키 연결은 동일한 slider 객체와 신호를 사용하므로 연결 구조를 변경하지 않았다.
  - 영상 프레임 QVideoSink/QPainter 합성, 박자·가사 SRT 큐와 표시, 분석 결과/BPM/Offset/beat_times/첫 박/보컬 판정, 프로젝트 JSON, DF/NDF 및 타임코드 계산, TXT/SRT/CSV 내보내기, FFmpeg 번인에는 코드 변경이 없다.
  - 캐시를 읽기만 하므로 미리보기 진입 시 장시간 영상의 추가 FFmpeg 디코딩이나 캐시 생성으로 UI가 멈추는 경로를 새로 만들지 않는다. 렌더링은 슬라이더 폭 수준의 픽셀 열만 처리하며 전체 캐시 bin을 개별 QPainter 명령으로 그리지 않는다.
  - 캐시 무효화/누락/손상은 기존 탐색 기능의 실패로 전파하지 않고 파형 없는 fallback으로 격리한다.
- 버전: 1.2.0-beta.29.
- GitHub 커밋:
  - 작업 시작 기록: aa286f9dabd77f84393cd058d889b3ed67677809
  - 미리보기 파형 탐색 바 구현: 690f9260597283eed8af026bf4ccbc91190f09e6
  - 재생 핸들 가림 방지: 2638e8cdbf5814549a750f778b8bc02689d36f3b
  - 매핑 회귀 테스트: 2def3e29891eaae288350358abe24d90524b236b
  - PROJECT_SPEC: ed51850662c1053b03ccd6165deb36825bc4751d
  - README: 01e5062ea9e8ce55514ec8c57362a77d6bd7ceff
  - PROJECT_STATUS: eb9b8b472b13276ec29ce764cb61d2a19973caf5
  - WAVEFORM_DESIGN_REVIEW: 45d708fe58fb8135266903c1389aae17c1cd7110
  - version.py: 445869cf7e6700d65c6d330d611fff32932fbde6
- 검증:
  - GitHub 소스 정적 검토: 캐시 검증 함수 사용, 기존 QSlider 신호 연결 유지, 기존 video widget/overlay 경로 비변경, 캐시 fallback, 핸들 영역 제외 렌더링을 확인했다.
  - 테스트 코드 3개를 추가했으나 이 세션에서 저장소를 체크아웃해 Python 테스트를 실행하지 못했다. 따라서 자동 테스트 결과는 미실행/미검증이다.
  - Windows 10/11 Python 3.13/PySide6 GUI 실기동, 실제 영상의 캐시 표시, 재생 중 헤드 동기화, 드래그/클릭 탐색, 단축키, 고해상도/1시간급 영상 성능 및 전체 회귀는 미검증이다.
- 최종 확인: 변경 파일을 GitHub main에서 다시 읽어 코드/테스트/명세/README/상태/설계 검토/버전/작업 기록의 반영 여부와 내용 일치를 확인한다. 사용자 PC의 실제 동작 확인은 다음 검증 단계로 남긴다.


## 2026-12-05 | 작업 시작 기록: 미리보기 탐색 바에 기존 분석 파형 표시

- 요청: 미리보기 창 하단의 기존 재생 위치/탐색 바에 분석된 파형을 겹쳐 표시한다. 이미 구현된 영상 위 박자·가사 오버레이와 시간 표시는 유지한다.
- 사전 확인: GitHub main의 WORK_LOG, PROJECT_SPEC, README, PROJECT_STATUS, beatgrid/preview.py, beatgrid/waveform.py, beatgrid/waveform_widget.py, 관련 테스트와 버전 파일을 확인했다.
- 현재 구조: PreviewDialog는 QMediaPlayer.positionChanged를 기존 QSlider와 시간 라벨에 연결하고, 영상 프레임에는 별도 CompositeVideoWidget이 박자/가사 텍스트를 합성한다. 파형은 waveform.py의 검증 가능한 sidecar 캐시에 저장되며 메인 검수 패널은 load_waveform_cache()로 읽는다. 캐시는 원본 경로/크기/수정 시각/포맷 버전을 확인하므로 미리보기에서도 같은 검증 함수를 재사용할 수 있다.
- 설계 결정: 기존 탐색 슬라이더의 재생/드래그/클릭/키보드 포커스/시간 라벨 신호 구조는 유지하고, 사용자 정의 슬라이더의 paint 단계에서 기존 캐시 파형만 배경 레이어로 그린다. 미리보기 진입 시 캐시만 읽으며, 캐시가 없거나 무효하면 오디오 재분석/디코딩을 시작하지 않고 기존 슬라이더 외형으로 동작한다. 파형은 슬라이더 전체 미디어 구간에 정규화하고 재생 헤드는 기존 슬라이더 핸들을 그대로 사용한다.
- 비변경 범위: 영상 프레임 합성, 박자 SRT, 가사 SRT, BPM/Offset/beat_times, 프로젝트 JSON, DF/NDF 타임코드 로직, 번인 코드는 변경하지 않는다.
- 영향/회귀 위험과 대응: 캐시가 없는 구 프로젝트 또는 손상/원본 변경 캐시는 기존 탐색 바 fallback. 장시간 파일은 전체 envelope를 매 프레임 그리지 않고 화면 픽셀 폭으로 축약. 슬라이더 드래그 중 재생 위치 이벤트를 막는 기존 _seeking 제어, event filter, 재생/일시정지 연결 대상은 유지한다.
- 검증 계획: 파형 캐시 픽셀 축약 범위 테스트, 미리보기 슬라이더 표시/시간축/기존 시그널의 정적 회귀 확인, 관련 자동 테스트 실행 가능 여부 확인. Windows Qt/실영상 실기동은 실행하지 못하면 미검증으로 명시한다.


## 2026-12-05 | 작업 완료 기록: 분석 중 외부 콘솔 창 숨김

- 완료 상태: 분석/번인 코드가 직접 실행하는 FFmpeg 및 FFprobe subprocess에 Windows 콘솔 숨김 옵션을 적용했고, 공통 헬퍼/회귀 테스트/명세/README/상태/작업 기록을 GitHub main에 반영했다.
- 원인 확인: GUI는 `.venv\\Scripts\\pythonw.exe`로 실행되지만, 분석 및 번인 경로의 `subprocess.Popen`/`subprocess.run`에는 `CREATE_NO_WINDOW` 또는 동등한 시작 옵션이 없었다. Windows에서 콘솔 서브시스템 자식 프로세스가 별도 콘솔 창을 만들 수 있는 구조였다. 사용자 보고의 깜박임이 FFmpeg/FFprobe에서 비롯되었을 가능성이 코드상 높지만, 실제 Windows 프로세스 추적을 수행한 것은 아니다.
- 구현:
  - `beatgrid/process_utils.py`: Windows에서 `CREATE_NO_WINDOW` 플래그를 반환하는 공통 헬퍼 추가. 비 Windows에서는 빈 옵션을 반환해 기존 동작 유지.
  - `beatgrid/analyzer.py`: AAC/영상 오디오 추출 FFmpeg Popen 및 영상 메타데이터 FFprobe run에 공통 옵션 적용.
  - `beatgrid/subtitle_burner.py`: 영상 길이 조회/출력 검증 FFprobe run 및 번인 FFmpeg Popen에 공통 옵션 적용.
  - `tests/test_process_launch.py`: 플랫폼별 옵션 및 관련 5개 subprocess 호출의 공통 옵션 사용 여부를 확인하는 테스트 2개 추가.
  - `docs/PROJECT_SPEC.md`, README, PROJECT_STATUS, WORK_LOG 갱신.
- 영향/회귀 검토:
  - 분석 알고리즘, BPM/beat_times/Offset/첫 박 시간축, 프로젝트 저장 형식, FFmpeg 인코딩 명령/코덱/품질, 진행률 파이프, stdout/stderr 캡처, 취소/타임아웃, 로그 파일 경로는 변경하지 않았다.
  - `CREATE_NO_WINDOW`는 콘솔 창 생성만 억제한다. FFmpeg의 stdout/stderr는 기존처럼 pipe 또는 로그 파일로 수집되므로 오류 메시지와 진행률 전달 경로를 유지한다.
  - GUI가 실행하는 것으로 확인된 모든 미디어 관련 subprocess 호출 5곳에 적용했다. 저장소 내 다른 외부 프로세스 호출 여부는 소스 검색 범위에서 추가 확인이 필요할 수 있다.
- 검증:
  - GitHub 소스 정적 확인: analyzer 2곳, subtitle_burner 3곳에 `**no_console_kwargs()` 전달을 확인했다.
  - 자동 테스트 파일 2개를 추가했으나 이 환경에서 GitHub 저장소 전체를 체크아웃해 테스트를 실행하지 않았다. 따라서 테스트 실행 결과는 미검증이다.
  - Windows 10/11에서 FFmpeg/FFprobe 콘솔 창이 실제로 사라지는지, 분석 취소/번인/미디어 출력이 정상인지 실기동 미검증이다. 사용자의 재실행 결과가 필요하다.
- 주요 커밋:
  - 작업 시작 기록: a288f29cef044c21678f73dbdab5bba9e5913a61
  - 공통 subprocess 옵션: 222ec2a590aef22aeb9469f0f287574056da6c88
  - analyzer 적용: 75dccd6bd70d76dc89cc462d1357daa952afdddf
  - subtitle burner 적용: fda19f7077d7fae7481faf48f94627f3530524f8
  - 회귀 테스트: 2895a62f1f20afaf4bf2f9f7e2a3c424cde09a37
  - PROJECT_SPEC: 886b7afd2d516bcd9fdf73a199f1877f5af4dc2c
  - README: 12b15ea8203075bf79ebe754ce6b4bd148312f6d
  - PROJECT_STATUS: f897eb697b31c6b39d16e8da6697192bdc37a318
- 최종 확인: 수정한 소스/테스트/문서를 GitHub 기본 브랜치에서 다시 읽어 최종 상태를 확인한다.
- 사용자 확인 단계: GitHub 동기화 후 `run_windows.vbs`로 실행해 음원 분석을 시작한다. 분석 중 창이 깜박이지 않는지 확인하고, 영상 분석 및 번인에서도 같은지 확인한다. 콘솔이 계속 나타나면 발생 시점과 대상 파일 형식을 구분해 추가 프로세스 경로를 추적한다.


## 2026-12-05 | 작업 시작 기록: 분석 중 외부 콘솔 창 숨김

- 요청: VBS로 GUI를 실행할 때 초기 콘솔은 숨겨졌지만 곡 분석 중 터미널 창이 깜박이는 현상을 수정할 수 있는지 확인하고 개선한다.
- 사전 확인: GitHub main의 PROJECT_CHARTER, PROJECT_STATUS, PROJECT_SPEC, AI_WORK_PROTOCOL, WORK_LOG, README 및 관련 실행/분석 소스를 확인했다.
- 코드 경로 확인:
  - `beatgrid/analyzer.py`: AAC/영상 오디오 추출용 FFmpeg `subprocess.Popen`, 영상 메타데이터 판독용 FFprobe `subprocess.run`이 있다.
  - `beatgrid/subtitle_burner.py`: 영상 길이/출력 검증용 FFprobe `subprocess.run`, 최종 번인 FFmpeg `subprocess.Popen`이 있다.
  - 위 프로세스 생성 호출에 Windows 콘솔 억제 플래그가 지정되어 있지 않다. GUI는 `pythonw.exe`로 실행되지만, 별도로 실행되는 콘솔 프로그램은 자체 콘솔 창을 만들 수 있다.
- 변경 방향: 공통 프로세스 실행 옵션을 추가해 Windows에서는 `CREATE_NO_WINDOW`를 적용하고, 다른 운영체제에서는 기존 동작을 유지한다. 분석 취소, 타임아웃, 표준 출력/오류 캡처, FFmpeg 진행률 파이프 및 로그 파일 기록은 바꾸지 않는다.
- 영향 범위: 분석 중 FFmpeg/FFprobe 및 번인 중 FFmpeg/FFprobe 자식 프로세스의 콘솔 창 표시만 변경한다. 분석 알고리즘, BPM/박자/시간축, 프로젝트 데이터, 출력 인코딩 옵션은 변경하지 않는다.
- 검증 계획: 공통 실행 옵션 단위 테스트와 관련 subprocess 호출에 옵션이 전달되는지 확인하는 회귀 테스트를 추가한다. 실행 가능한 테스트를 실제 실행하고, Windows 실기동/FFmpeg 미디어 분석은 실행하지 못하면 미검증으로 구분한다. GitHub 반영 후 수정 파일을 다시 읽는다.


## 2026-12-05 | 작업 시작 기록: Windows 무콘솔 실행 및 오류 로그

- 요청: 분석기 실행 시 함께 나타나는 터미널 창을 일반 GUI 앱처럼 숨기되, 설치/실행 오류가 발생해도 원인을 잃지 않도록 실패 경로를 재검증하고 코드 수정까지 진행한다. 사용자 추가 승인 없이 수행한다.
- 사전 확인: main 브랜치의 PROJECT_CHARTER, PROJECT_STATUS, PROJECT_SPEC, AI_WORK_PROTOCOL, WORK_LOG, README, run_windows.bat, main.py, beatgrid/gui.py, requirements.txt, version.py, .gitignore를 확인했다.
- 현재 구조: run_windows.bat가 Python Launcher/가상환경/의존성 설치 후 콘솔용 python.exe로 main.py를 실행한다. GUI는 PySide6이며 진행 로그는 GUI 내부에 표시한다. 별도 시작 오류 파일 로그나 무콘솔 실행기가 없다.
- 위험 재검증: BAT만 숨기면 설치 실패 메시지가 사라질 수 있고, pythonw만 사용하면 GUI 초기화 전 예외가 콘솔 없이 유실될 수 있다. BAT 자체를 직접 더블클릭하면 콘솔이 나타날 수 있다. pythonw는 stdout/stderr 콘솔을 제공하지 않으며, Qt/스레드 예외도 별도 수집이 필요하다. VBS 숨김 실행만 추가하면 VBS/배치 실행 경로 또는 의존성 설치 실패 진단이 약해질 수 있다.
- 설계 결정: 기존 BAT의 Python 3.13 64-bit 검사, .venv 관리, pip 설치 절차는 유지한다. VBS를 사용자 기본 실행 진입점으로 추가해 BAT 전체를 숨김 실행하고, BAT는 LOCALAPPDATA 아래 launcher.log에 전체 설치/실행 출력을 기록하며 실패 시 로그 경로를 포함한 Windows 메시지 상자를 표시한다. GUI는 pythonw.exe로 실행한다. main.py에서 PySide6 GUI를 불러오기 전에 회전 로그를 구성하고, 최상위/스레드/Qt 예외를 기록하며 초기화 실패 시 메시지 상자를 표시한다.
- 변경 예정: beatgrid/startup.py 신규, main.py, run_windows.bat, run_windows.vbs 신규, README.md, docs/PROJECT_SPEC.md, docs/PROJECT_STATUS.md, docs/WORK_LOG.md.
- 비변경 범위: 분석 알고리즘, BPM/첫 박/Offset, 프로젝트 JSON, 수동 편집 데이터, 출력 형식, GUI 화면/분석 진행 동작, 의존성 버전은 변경하지 않는다.
- 회귀 위험 및 대응: pythonw 경로 누락은 BAT에서 명시적으로 실패 처리한다. pip/런타임/가상환경 실패는 launcher.log에 남기고 팝업으로 알린다. GUI 시작 후 Python 예외와 Qt 메시지는 별도 application.log에 보존한다. VBS는 경로 공백을 처리하고 cmd.exe /c로 BAT를 호출한다. 직접 BAT 실행은 기존처럼 콘솔 진단 경로로 유지한다.
- 검증 계획: Python 정적 컴파일 및 시작 로거 단위 테스트, BAT/VBS 문법·경로·실패 분기 정적 검사, 문서 링크/실행 절차 일치 확인. 이 실행 환경은 Windows가 아니므로 Windows 실기동, WScript/VBS 동작, pythonw/Qt 실기동은 미검증으로 남긴다. GitHub 반영 후 변경 파일을 다시 읽는다.


## 2026-12-05 | 작업 완료 기록: Windows 무콘솔 실행 및 오류 로그

- 완료 상태: 코드/실행 스크립트/문서/테스트 반영 완료. Windows 실기동은 미검증으로 유지한다.
- 실패 가능성 재검증 및 설계 대응:
  - BAT만 숨겨 실행하면 설치/의존성 오류가 사용자에게 보이지 않을 수 있음 → VBS가 BAT를 숨김 실행하되, BAT가 전체 준비 출력을 파일로 기록하고 실패 시 오류 대화상자를 띄우도록 했다.
  - pythonw만 실행하면 GUI 모듈 import 전 예외가 콘솔 없이 유실될 수 있음 → main.py에서 GUI import보다 먼저 로그를 초기화하고, 로거 초기화 실패 자체도 별도 Windows 메시지 상자로 알린다.
  - pythonw.exe가 가상환경에 없거나 Python 버전/비트수가 잘못된 경우 → BAT가 기존 Python 3.13 64-bit 검사를 유지하고 pythonw.exe 존재를 별도로 검사해 중단한다.
  - LocalAppData 로그 폴더를 만들 수 없는 경우 → BAT는 TEMP 경로로 대체하고, 두 위치 모두 만들 수 없으면 실행을 중단하며 오류 창을 표시한다. Python 앱 로그도 LocalAppData 실패 시 사용자 홈 경로로 대체한다.
  - 경로에 공백/특수문자가 있는 경우 → VBS에서 cmd.exe와 BAT 경로를 따옴표로 감싸고, PowerShell 오류 창에는 경로를 명령문에 직접 삽입하지 않고 환경 변수로 전달한다.
  - GUI에서 기존에만 보이던 분석/번인 오류 및 메시지 → 기존 GUI 로그 위젯 동작은 유지하면서 application.log에도 기록하도록 연결했다.
  - Windows Script Host 정책 차단, PowerShell 오류 대화상자 실행 실패, 네이티브 Qt 충돌/강제 종료, 디스크 장애 등은 현재 환경에서 재현할 수 없거나 Python 예외 처리 밖의 위험이다. BAT 직접 실행은 콘솔 진단 대안으로 유지하며, 강제 종료까지 로그가 보장된다고 주장하지 않는다.
- 실제 변경 파일:
  - 신규 beatgrid/startup.py: 사용자별 로그 디렉터리 결정, 2MB×3개 회전 로그, 최상위 Python/스레드/Qt 예외 기록, pythonw용 오류 메시지 상자.
  - main.py: Qt GUI import 전에 로깅을 준비하고 시작/실행 오류를 로그와 메시지 상자로 안내. 로깅 초기화 실패도 별도 처리.
  - beatgrid/gui.py: 기존 분석 로그와 번인 로그를 화면에 계속 표시하면서 파일 로그에도 기록하는 PersistentLogTextEdit 적용.
  - run_windows.bat: 기존 Python 3.13 64-bit 검사와 가상환경/의존성 설치 흐름 유지, launcher.log 기록, pythonw.exe 실행, 실패 대화상자 및 TEMP 로그 fallback 추가.
  - 신규 run_windows.vbs: 기본 무콘솔 실행 진입점. BAT 파일 누락 검사, 숨김 실행, 종료 대기.
  - 신규 tests/test_startup.py, tests/__init__.py: LocalAppData 및 홈 경로 fallback 테스트.
  - README, PROJECT_SPEC, PROJECT_STATUS: 실행 절차/로그 위치/실패 한계/Windows 후속 검증 순서 갱신.
- 검증:
  - 임시 격리 환경에서 python -m unittest -v test_startup: 2개 테스트 통과(LocalAppData 경로, 환경변수 누락 시 홈 fallback). 테스트 소스/핵심 모듈을 임시 환경에 복사해 실행했으며, 저장소 전체 테스트 스위트 실행과는 구분한다.
  - Python AST 구문 검사: startup/main 코드 조각 통과.
  - Windows 실행 스크립트 구조 검사: VBS의 파일 확인/숨김 실행/종료 대기, BAT의 pythonw/launcher.log 경로 확인 통과. 이는 실제 Windows Script Host/BAT 실행 검증이 아니다.
  - GitHub 기본 브랜치에서 변경 파일을 다시 읽어 반영 내용을 확인했다.
- 미검증 및 남은 위험:
  - Windows 10/11에서 VBS 더블클릭 시 콘솔이 실제로 보이지 않는지, 경로 공백이 포함된 폴더에서 정상 실행되는지, WSH/PowerShell 정책과 권한별 오류 대화상자가 동작하는지 미검증.
  - Python 3.13 64-bit의 실제 pythonw/Qt 초기화, 로그 회전, 스레드/Qt 예외 기록, 기존 분석·취소·파형·프로젝트 저장/복원·가사 편집·미리보기·번인 회귀 미검증.
  - 저장소 전체 자동 테스트 및 실제 미디어 분석/번인 미실행.
  - 로그에는 파일명, 경로 일부 및 오류 메시지가 포함될 수 있다. 로그는 사용자 PC의 로컬 폴더에만 기록하며 공유 시 개인정보/경로를 확인해야 한다.
- 주요 GitHub 커밋:
  - 작업 시작 기록: d5f3cb00fcc80b6d42b5471e115fb397a6570b60
  - startup 로깅 모듈: c6b143042064c73118dde3f0ee5ebcea5508ffbb
  - GUI 시작 예외 처리 보강: c8ab774dcce11448526f5a605ffe7063b71e09e9
  - GUI 로그 파일 기록: b467a9cb4baa5dcb1fdac44e815fe4c73aaeeaa9
  - 최종 BAT: e82bbf08fbca613ee7eac5121ee5da1c0740c891
  - 최종 VBS: cff70c6b393439dce7966c35d6109a2137f5d73d
  - 시작 테스트: 8c2167f66356739425b0153866c5e23a574ba1d2
  - README: 640dbf721e7d30eddbc5d630c166886218e53a2c
  - PROJECT_SPEC: 2187186fb663aa47ef3e8c6ca861123b8610ec83
  - PROJECT_STATUS: 6318faf03467f89f712b7cce5637ebd73632dd34
- 최종 재확인: main 브랜치에서 main.py, beatgrid/startup.py, beatgrid/gui.py, run_windows.bat, run_windows.vbs, tests/test_startup.py, tests/__init__.py, README.md, PROJECT_SPEC.md, PROJECT_STATUS.md, WORK_LOG.md를 다시 읽었다. VBS 경로 검사에서 발견한 이중 역슬래시도 단일 경로 구분자로 수정 후 재확인했다.
- 다음 단계: Windows PC에서 run_windows.vbs를 더블클릭해 콘솔 비표시/로그 생성/정상 종료를 확인한다. 오류 재현은 Python Launcher 부재 또는 의존성 설치 실패 등 비파괴 조건으로 수행하고, 원본 프로젝트/미디어는 변경하지 않는다.


## 2026-12-05 | 작업 시작 기록: 가사지 문서 자동화 및 음악 구조 구간 분석 실현 가능성 검토

- 요청: 현재 비트 분석기를 장기적으로 가사지 변환/제작 자동화 도구로 발전시키는 방향을 검토한다. DOCX 가사집을 XLSX로 변환하는 자동화와, 파형/오디오 분석을 통해 INTRO·VERSE·PRE·CHORUS·RAP·BRIDGE·OUTRO 등 음악 구간을 구분하는 기능의 실현 가능성을 확인하고 근거와 설계를 기록한다.
- 사전 확인: GitHub main의 PROJECT_CHARTER, PROJECT_STATUS, PROJECT_SPEC, AI_WORK_PROTOCOL, WORK_LOG, README 및 관련 beatgrid/lyrics.py, analyzer.py, waveform.py, tests/test_waveform.py를 확인했다. 기존 기능은 박자/BPM 분석, 파형 검수, 가사 TXT/JSON/SRT 싱크 및 영상 번인을 포함한다. 현재 분석 프로젝트 JSON은 BPM/beat_times/보컬 판정/진단/출력 설정을 저장하며 음악 구조 구간 및 가사집 문서 구조는 아직 데이터 계약으로 정의되어 있지 않다.
- 입력 자료 확인: 제공된 DOCX는 23페이지, 828개 문단, 75개 표로 구성된다. 곡별 가사, INTRO/V1/V2/PRE/S.B/BRG/RAP/OUTRO 등의 섹션, 멤버 파트, 박자표/진행 메모 및 표 형태의 박자 배치가 혼재한다. 제공된 XLSX는 15개 시트이며, 곡별 시트/행 구조, 병합 셀 및 이미지가 포함되어 있다. 두 파일은 텍스트만 단순 복사하는 동일 포맷이 아니므로 변환 규칙/대응 관계를 먼저 정의해야 한다.
- 핵심 가설 및 제한: 오디오의 반복성·에너지·음색·자기유사도 분석으로 구간 경계 후보와 반복 구조를 제안할 수 있다. 그러나 파형 진폭만으로 구간 이름(VERSE/CHORUS 등)의 의미를 확정할 수 없다. 반복 후렴 후보와 실제 후렴의 의미 라벨은 구분하고, 자동 결과는 검수 가능한 제안으로 취급한다.
- 설계 방향: 기존 BPM/첫 박/beat_times/Offset/수동 판정/가사 싱크 및 기존 .bga.json 호환을 유지한다. 음악 구조 분석은 별도 모듈·선택적 프로젝트 데이터로 격리하고, 구간은 미디어 시작 기준 초 단위 start/end와 label/source/confidence/review 상태를 갖는 구조를 검토한다. 문서 변환은 DOCX/XLSX 원본을 덮어쓰지 않고 내부 표준 데이터 모델을 거쳐 별도 출력하는 방향을 검토한다.
- 변경 예정: 우선 검토 문서 docs/LYRIC_DOCUMENT_AUTOMATION_REVIEW.md 신규 작성, PROJECT_STATUS의 후속 로드맵 반영 여부 검토, WORK_LOG 완료 기록. 제품 코드/기존 프로젝트 JSON/출력 포맷은 이번 실현 가능성 검토에서 변경하지 않는다.
- 위험/회귀 고려: DOCX의 표·병합·텍스트 상자·이미지·페이지 배치, XLSX의 병합 셀/이미지/행 높이/열 너비/인쇄 레이아웃은 변환 손실 위험이 있다. 자동 구간 라벨 오판은 가사 배치 및 후속 편집에 전파될 수 있다. 원본 보존, 변환 미리보기, 불일치 보고, 사용자 확정 단계가 필요하다.
- 검증 계획: 두 첨부 파일의 구조와 실제 셀/문단 내용을 확인하고, 기존 프로젝트 명세 및 구현과 충돌하는지 검토한다. 이번 작업은 타당성/설계 문서 작성이므로 음악 구조 분류 정확도나 DOCX→XLSX 변환 품질의 제품 테스트는 실행하지 않는다. GitHub 반영 후 신규 문서와 작업 일지를 다시 읽어 확인한다.


### 보충 기록: 숨김 실행 실패 알림 경로 최종 보강

- 추가 재검증에서 BAT가 실패 팝업을 표시한 뒤 VBS도 실패 팝업을 표시할 경우 중복 알림이 발생할 수 있음을 확인했다.
- VBS가 실행 환경에 BGA_HIDDEN_LAUNCH 플래그를 전달하고, BAT는 숨김 실행 중 자체 PowerShell 팝업을 생략하도록 조정했다. VBS가 종료 코드를 확인해 자체 오류 팝업을 표시하며, BAT를 직접 실행하면 BAT가 기존 PowerShell 오류 팝업을 표시한다.
- 로그 폴더 생성 자체가 실패한 경우에도 숨김 실행에서는 VBS가 실패를 알리도록 분기했다. 직접 BAT 실행에서는 BAT가 알림을 담당한다.
- 최종 수정 커밋: run_windows.bat a5c74ab562b37e9580f0b2e1f2d97bc7ea28f7fc, run_windows.vbs fd3b82d554c0e5c1d4ee5602865765ecb462d110.
- 기본 브랜치에서 두 파일을 다시 읽어 BGA_HIDDEN_LAUNCH 전달/해제, 중복 팝업 방지, VBS 종료 코드 팝업 및 pythonw 실행 경로를 확인했다. Windows Script Host의 실제 환경변수 상속과 팝업 동작은 여전히 Windows 실기동 미검증이다.


### 문서 보충: 앱 로그 fallback 경로 명시

- README의 application.log 경로 설명에 LocalAppData 생성 실패 시 사용자 홈의 BeatGridAnalyzer/logs로 대체되는 조건을 추가했다. launcher.log의 TEMP fallback과 Python 앱 로그의 사용자 홈 fallback이 서로 다른 점을 명확히 했다.
- README 커밋: 00e9fbe059054404ec4057951e7899d4348c72f6.

## 2026-12-05 | 작업 완료 기록: 가사지 문서 자동화 및 음악 구조 구간 분석 실현 가능성 검토

- 완료 상태: 타당성 검토와 설계 문서 기록 완료. 제품 코드/프로젝트 데이터/원본 파일은 변경하지 않았다.
- 첨부 자료 검토: DOCX 23페이지, 828개 문단, 75개 표. XLSX 15개 시트, 시트당 병합 셀 9개, 대부분 이미지 3개 및 M01 이미지 16개. 문서의 곡/섹션/멤버/가사/박자/공연 큐 구조를 확인했다.
- 확인된 결론: DOCX 구조 추출과 XLSX 템플릿 기반 변환은 높은 실현 가능성이 있다. 단, 단순 문단 복사로는 부족하며 문단/표/셀의 순서와 병합/이미지/레이아웃을 다뤄야 한다. 오디오 기반 구간 경계/반복 후보 분석은 가능하지만 파형 진폭만으로 VERSE/CHORUS/BRIDGE 같은 의미 라벨을 확정할 수 없다.
- 설계 결정: Music Section과 Performance Cue를 분리한다. 경계 후보/반복 유사도/음향 근거를 제시하고 사용자가 라벨과 경계를 확정한다. 표준 Project/Song/Section/LyricLine/BeatReference/Cue/SourceReference 모델을 제안한다. 기존 BPM, 첫 박, beat_times, Offset, 이전 박 음수/0, 수동 판정, 가사 싱크 및 번인 시간축은 변경하지 않는다. 초기 구현은 기존 .bga.json 스키마를 변경하지 않고 별도 sidecar를 사용한다.
- 실제 변경 파일: docs/LYRIC_DOCUMENT_AUTOMATION_REVIEW.md 신규, docs/PROJECT_STATUS.md 후속 계획/미구현 상태 추가, README.md 문서 링크 추가, docs/WORK_LOG.md 완료 기록 추가.
- PROJECT_SPEC 변경 여부: 이번 검토는 구현 요구사항을 확정한 것이 아니므로 PROJECT_SPEC의 현행 제품 계약은 변경하지 않았다. 신규 기능은 설계 검토 단계로 남긴다.
- 검증: 첨부 DOCX/XLSX를 Python으로 읽어 구조/시트/표/병합/이미지 수와 실제 섹션 라벨을 확인했다. GitHub 기존 Charter/Status/Spec/Protocol/README/WORK_LOG와 lyrics.py/analyzer.py/waveform.py/test_waveform.py를 확인했다. 제품 테스트, 자동 구간 분류, DOCX→XLSX 실제 변환, Windows Excel 시각 검수는 실행하지 않았다(미검증).
- GitHub 반영: 신규 검토 문서 커밋 fca20fb778f971e9e6ff28b375348b55c0343660. 작업 시작 기록은 2cfdb0bad13be9765d71dda3d05a97ebf10b570c. README/PROJECT_STATUS/WORK_LOG 갱신은 이번 완료 커밋 후 기본 브랜치에서 재확인한다.
- 다음 단계: 다양한 실제 가사집 샘플을 대상으로 표준 데이터 모델을 확정하고, DOCX 1곡 추출 → 검수용 JSON/CSV → XLSX 1곡 템플릿 출력 순서로 검증한다. 음악 구간 분석은 별도 fixture와 수동 annotation이 마련된 뒤 경계 후보 검출부터 평가한다.


## 2026-12-05 | 기존 hangul2kata 웹앱 연계 검토

- 사용자 제공 자산: https://neulbo00.github.io/hangul2kata/ 및 소스 저장소 https://github.com/neulbo00/hangul2kata.
- 소스 확인: README.md, AGENTS.md, package.json, src/ 및 tests/ 디렉터리 구조를 확인했다. 순수 JavaScript 코어가 브라우저/Node 공용으로 분리되어 있고, 음운 처리와 가타카나 변환이 분리되어 있다. 브라우저 로컬 처리, 비한글 문자 보존, 사용자 사전(localStorage 및 JSON 교환), Node 내장 테스트 구조를 확인했다.
- 통합 판단: 기존 웹앱 URL을 호출하는 방식보다는 src/의 변환 코어를 재사용하는 것이 우선 후보. 다만 Beat Grid Analyzer의 Python GUI/배포 구조와 Node 런타임 보장 여부를 확인하지 않고 직접 의존성을 추가하면 설치/실행 실패 위험이 있다. 초기에는 원문과 가타카나를 별도 필드로 보존하고 TXT/JSON 교환으로 검증한 뒤, JS 코어 재사용/이식/WebView 중 하나를 선택한다.
- 데이터 보호: 원문 가사와 사용자 사전은 기존 hangul2kata 저장소의 정책대로 공개 저장소에 업로드하지 않는다. 원문 lyric_text와 katakana_text를 분리하고, 수동 발음 수정 및 싱크를 자동 변환이 덮어쓰지 않도록 한다.
- 변경: docs/LYRIC_DOCUMENT_AUTOMATION_REVIEW.md에 11절 추가, docs/PROJECT_STATUS.md에 기존 변환기 연계 검토 상태 추가, docs/WORK_LOG.md 기록 추가.
- 제한: 웹앱 UI는 브라우저 도구에서 직접 열리지 않아 실시간 사용 검증은 하지 못했다. 소스 구조를 읽었으나 hangul2kata 테스트 실행/Beat Grid Analyzer와의 통합 테스트는 미실행, 미검증. hangul2kata 저장소의 AGENTS.md가 Notion 작업 기록을 공식 원천으로 지정하므로 그 저장소는 수정하지 않았다.


## 2026-12-05 | 작업 시작 기록: 음악 구성 분석 외부 도구 및 통합 방향 추가 검증

- 요청: 비트 분석 후 음악 구성(INTRO/VERSE/PRE-CHORUS/CHORUS/BRIDGE/RAP/OUTRO 등)을 파악할 수 있는지, 외부 유사 프로그램과 기술을 더 검증하고 관련 설계 기록에 반영한다.
- 사전 확인: main의 PROJECT_CHARTER, PROJECT_STATUS, PROJECT_SPEC, AI_WORK_PROTOCOL, WORK_LOG, README, LYRIC_DOCUMENT_AUTOMATION_REVIEW 및 가사 싱크 소스를 확인했다. 기존 검토 문서에는 오디오 특징/반복 구조 기반 구간 경계 후보 분석과 사용자 확정 원칙이 이미 있다. 현재 제품 기능은 미구현이다.
- 외부 근거 재확인: Algoriddim TrackSense 공식 페이지는 섹션/phrase/bar/beat 개념과 waveform 표시, 자동 cue point를 설명한다. Soundverse 공식 기능 페이지는 섹션별 시작/종료 시간과 tempo/beats를 함께 제공한다고 안내한다. Audial 공식 segmentation 페이지/API 문서는 섹션 start/end/type, section feature, tempo map 및 optional stems 분석 경로를 안내한다. Sonic Visualiser와 Segmentino 공식 저장소는 시각화/주석과 beat-quantised chroma 기반 구조 세그멘테이션 플러그인임을 확인한다.
- 검증 한계: 각 제품의 공식 설명은 기능 존재/입출력 형태의 근거이지, 한국어 아이돌 곡/공연 음원에서의 라벨 정확도나 Beat Grid Analyzer와의 호환성 증거가 아니다. 유료/API 접근, 업로드 정책, 처리 제한, 실제 음원 결과 및 라이선스/배포 조건은 별도 확인이 필요하다.
- 변경 예정: docs/LYRIC_DOCUMENT_AUTOMATION_REVIEW.md에 외부 도구 비교, 알고리즘별 역할, 정확도 검증 계획, 데이터/시간축 불변 조건을 추가한다. PROJECT_STATUS에는 미구현/미검증 상태와 다음 단계만 갱신하고, README에는 필요 시 전문 문서 링크를 확인한다. PROJECT_SPEC은 현행 요구사항을 바꾸지 않는 설계 검토이므로 제품 계약 변경이 없으면 수정하지 않는다.
- 영향 범위: 문서만 변경한다. BPM/첫 박/Offset/beat_times, 분석 엔진, 프로젝트 JSON, 가사 싱크, GUI 및 출력 동작은 변경하지 않는다.
- 검증 계획: 외부 공식 문서의 기능 주장과 현재 설계 문서의 범위를 대조하고, 중복/과장/미확인 성능 주장을 제거한다. 문서 내부 링크/표현 및 Charter 불변 조건과의 정합성을 점검한다. 변경 후 GitHub main에서 수정 파일을 다시 읽는다. 제품 테스트는 문서 전용 작업이므로 실행하지 않으며, 실제 음원 분석/외부 서비스 품질 비교는 미검증으로 남긴다.

## 2026-12-05 | 작업 완료 기록: 음악 구성 분석 외부 도구 및 통합 방향 추가 검증

- 완료 상태: 외부 도구의 공식 기능/기술 설명을 추가 확인하고 전문 검토 문서와 상태 요약을 갱신했다. 제품 코드는 변경하지 않았다.
- 추가로 확인한 근거:
  - Algoriddim TrackSense 공식 페이지와 djay Pro 6 지원 문서: beat/bar/phrase/section 개념, waveform의 색상 섹션 표시, cue point/phrase 기능, Mac/Windows 안내 확인.
  - Soundverse 공식 기능 페이지: Section Analysis가 intro/verse/chorus 등의 시작·종료 시각과 tempo/beats를 제공한다고 안내하는 점 확인. 실제 결과/정확도는 확인하지 않았다.
  - Audial 공식 segmentation 페이지와 API reference: section start/end/type, 구간별 feature, tempo map, optional bass/beat/melody/vocal components, Python SDK/API 안내 확인.
  - Sonic Visualiser 공식 저장소: 오디오 시각화/주석 및 Vamp 플러그인 기반 feature extraction 확인.
  - Segmentino 공식 저장소: beat-quantised chroma 및 beat-shingle 유사도 기반 음악 구조 segmentation 접근 설명 확인. 의미 라벨의 정답성을 보장하는 것으로 해석하지 않았다.
- 설계 재검증:
  - beat/bar/phrase/section은 별도 계층으로 취급한다. 현재 beat grid만으로 downbeat/박자표가 확정되지 않으면 마디 번호도 확정값처럼 만들지 않는다.
  - 음향 변화 탐지, 반복 구조 탐지, 구간 특징 요약, stem 보조 분석은 서로 다른 증거다. 어떤 하나도 후렴/브리지 등 의미 라벨을 자동 확정하지 않는다.
  - 기존 BPM/raw BPM, Offset, 첫 박, 이전 박 음수/0, beat_times 및 수동 판정은 읽기 전용 참조로 유지한다. Section 경계는 미디어 기준 초 단위로 독립 보관하고 박자선에 스냅하지 않는다.
  - 구성 분석 실패는 기존 BPM/가사/프로젝트/출력 경로에 영향을 주지 않아야 하며, 최초 구현은 별도 sidecar와 수동 검수를 전제로 한다.
  - Music Section과 Performance Cue를 분리해 관객 소음/멘트/멤버 IN·OUT 등을 음악 섹션으로 오인하지 않도록 했다.
- 실제 변경 파일:
  - docs/LYRIC_DOCUMENT_AUTOMATION_REVIEW.md: 외부 도구 비교표, 분석 계층/접근별 역할, 데이터 원칙, 동일 음원 검증 지표 및 권장 순서 추가.
  - docs/PROJECT_STATUS.md: 기능 미구현/외부 정확도 미검증 상태와 다음 비교 단계 갱신.
  - docs/WORK_LOG.md: 본 작업의 시작/완료 기록 추가.
  - README.md, docs/PROJECT_SPEC.md: 사용자 실행 안내나 현행 제품 계약 변경이 없으므로 수정하지 않았다. README의 전문 검토 문서 링크는 기존 항목을 유지한다.
- 외부 근거 링크: https://www.algoriddim.com/tracksense ; https://help.algoriddim.com/topic/using-djay/whats-new-djay-pro-6 ; https://www.soundverse.ai/features ; https://www.audialmusic.ai/tools/segmentation ; https://www.audialmusic.ai/resources/api-reference ; https://github.com/sonic-visualiser/sonic-visualiser ; https://github.com/c4dm/segmentino
- 검증 결과: 공식 공개 페이지/저장소 설명과 문서의 기능 범위를 대조했다. 외부 제품의 실제 실행, 계정/API 호출, 사용자 음원 업로드, 결과 export, 한국어/라이브 음원 정확도 비교는 수행하지 않았다. 따라서 정확도 순위나 제품 우열은 결론 내리지 않았다.
- 제품 테스트: 문서 전용 변경으로 제품 테스트는 실행하지 않았다. Python 테스트, Windows GUI/BAT, 실제 음원 분석은 이번 작업에서 실행하지 않았으며 해당 영역은 미검증이다.
- GitHub 커밋:
  - 작업 시작 기록: f661a9598fc831420e8ac01b23e034933596223
  - 외부 도구/설계 검토 문서: dcea1bcb19d8ec1db7f211f0f4de4a3b2ea94475
  - PROJECT_STATUS: 8e662dc6b477f873662664b5085b9d4c30b5e3d9
  - WORK_LOG: 이 완료 기록을 포함하는 현재 커밋
- 다음 단계: 동일 음원 3~5곡에 대해 사람이 구간 경계/라벨 reference를 만든다. 그 뒤 접근 가능한 외부 도구의 결과를 같은 음원으로 비교하고, 경계 오차/라벨별 precision·recall·F1/반복 구간 매칭/미분류 비율을 별도로 평가한다. 기준 성능을 확인하기 전에는 production 분석기 엔진이나 GUI에 통합하지 않는다.

## 2026-12-05 | 음악 구성 단위/용어 정의 조사 및 기록

- 요청 취지: 외부 음악 구성 분석 프로그램을 비교하기 전에 음악 구성의 단위, 용어, 종류와 상하/기능 관계부터 정의해야 한다는 사용자 지적을 반영한다.
- 사전 확인: 현재 main의 WORK_LOG, PROJECT_SPEC, PROJECT_STATUS, LYRIC_DOCUMENT_AUTOMATION_REVIEW를 재확인했다. 기존 문서의 Beat/Bar/Phrase/Section 구분은 요약 수준이었고, 대중음악 Section 역할과 가사지 제작 태그가 충분히 분리되어 있지 않았다.
- 외부 자료 확인: UCSB Music 160A의 Motive/Phrase/Period/Section 정의, Oxford의 형식 위계/그룹 구조, Texas A&M의 Beat division/Meter/Bar/Downbeat, Puget Sound의 Beat/Pulse/Tempo/Meter, NSW 교육 자료의 Intro/Verse/Pre-chorus/Chorus/Bridge/Instrumental/Outro, Yamaha Creator Pass의 대중음악 섹션 설명, Oxford University Press의 Pre-chorus와 Bridge 기능 차이를 확인했다.
- 핵심 정리: (1) 시간·계량 단위 Beat/Division/Subdivision/Bar/Meter와 (2) 음악적 구절·형식 단위 Motive/Phrase/Period/Section/Form, (3) Verse/Chorus/Bridge 등 곡 구성 역할을 분리한다. 세 분류를 같은 레벨의 태그로 취급하지 않는다.
- 용어집 범위: Pulse, Beat, Tempo, Beat division, Subdivision, Meter, Time signature, Bar/Measure, Downbeat, Upbeat/Anacrusis, Offbeat, Motive/Motif, Figure, Theme, Phrase, Period, Phrase group, Section, Form, Intro, Verse, Pre-chorus, Chorus, Refrain, Post-chorus, Bridge, Outro/Coda, Interlude, Instrumental break, Solo, Breakdown, Build-up, Drop, Tag를 정의/주의점과 함께 기록했다.
- 사용자 가사지 표기 보호: RAP는 보컬 전달 방식일 수 있고, VOCAL/ADLIB/HARMONY/UNISON은 보컬 속성, DANCE/F/X/MEMBER IN·OUT/AIR SHOT/FILM SOUND/MC는 Performance Cue일 수 있으므로 Music Section과 분리한다. S.B는 현재 자료만으로 표준 약어 의미를 확인할 수 없어 임의 해석하지 않는다. V1/V2/C1/C2/PRE/BRG 등 원문 태그는 보존한다.
- 기존 설계와의 정합성: 음악 이론의 Downbeat/Anacrusis를 기존 프로젝트의 첫 박/음수 박 번호와 혼동하지 않는다. Beat grid만으로 박자표·마디 시작점이 확인되지 않으면 Bar 번호를 확정하지 않는다. Phrase가 흔히 4마디라는 설명을 고정 규칙으로 쓰지 않는다. Section 경계는 박자선에 강제 스냅하지 않는다.
- 변경 파일: docs/LYRIC_DOCUMENT_AUTOMATION_REVIEW.md 13절 추가, docs/PROJECT_STATUS.md 용어집 기록 상태 반영, docs/WORK_LOG.md 작업 기록 추가. PROJECT_SPEC/README는 현재 제품 기능 계약/사용법 변경이 없으므로 수정하지 않는다.
- 코드/테스트: 코드 변경 없음. 문서 전용 작업이므로 제품 테스트는 실행하지 않았다. 외부 자료의 정의를 교차 대조했으나 실제 음원에서 자동 분류 성능을 검증한 것은 아니다.
- 남은 확인: S.B 등 가사지 내부 약어는 원본 문서 범례/제작 관행을 확인해야 한다. 용어집은 보편적 단일 표준이 아니라 프로젝트 작업용 정의이며, 실제 가사지 샘플을 대조해 조정할 수 있다.
- 커밋: 용어집 문서 dc4a4b9fab6b656220e6edd96eeec5485d3f107a; PROJECT_STATUS ecb0a804d916d05e8d813c10b548602b8eecb555; WORK_LOG 현재 완료 기록 커밋.


## 2026-12-05 | 작업 시작 기록: S.B 표기의 사비(サビ) 의미 재검증

- 요청: 사용자가 S.B를 사비로 알고 있다고 알려왔다. 기존 문서의 미확정 판단을 재검증하고, 일본 대중음악의 サビ와 Chorus/Hook/Refrain/Bridge의 차이, 가사지 S.B 약어의 확정 범위를 외부 자료로 조사해 정리한다.
- 사전 확인: PROJECT_CHARTER, PROJECT_SPEC, AI_WORK_PROTOCOL, PROJECT_STATUS, LYRIC_DOCUMENT_AUTOMATION_REVIEW, WORK_LOG 및 관련 음악 구조 용어집을 확인했다. 기존 문서는 S.B를 범례 확인 전 미확정으로 기록했으며 제품 코드는 음악 구조 구간 기능을 구현하지 않았다.
- 사용자 근거: 사용자는 S.B가 사비를 뜻한다고 알고 있다고 명시했다. 이는 해당 가사지/현장 표기의 해석을 확정하는 중요한 사용자 제공 근거로 취급하되, S.B가 업계 전체의 보편적 표준 약어라는 주장과는 구분한다.
- 외부 조사: 일본어 사전의 サビ 정의, 일본 악기/DTM 교육 자료의 Aメロ・Bメロ・サビ 기능, 학술 논문에서의 J-pop A/B/サビ 관행, Hook/Refrain과 Chorus의 기능 차이, 일본 음악 용어 사전의 역사적 bridge 용례를 대조한다.
- 변경 예정: 전문 검토 문서의 S.B 항목을 사용자 확인 기반의 サビ로 수정하고, 권장 표준 의미는 Chorus/후렴으로 연결하되 Hook은 별도 기능 개념으로 구분한다. サビ의 역사적/문맥적 의미 차이와 S.B가 비표준 축약일 수 있음을 함께 기록한다. PROJECT_STATUS와 본 작업 일지를 갱신한다. 제품 코드와 PROJECT_SPEC은 기능 계약 변경이 없으므로 수정하지 않는다.
- 영향 범위: 용어 문서와 상태/작업 기록만 변경한다. BPM, 첫 박, beat_times, Offset, 가사 싱크, 기존 .bga.json, 출력 및 분석 엔진에는 영향이 없다.
- 검증 계획: 서로 성격이 다른 일본어 사전/교육/학술 자료를 교차 확인하고, Chorus·Hook·Refrain·Bridge를 같은 말로 뭉뚱그리지 않았는지 검토한다. 변경 후 GitHub main에서 수정 문서를 다시 읽는다. 제품 테스트는 실행하지 않으며, 원본 가사지의 S.B 표기 위치별 실제 구간을 재검토하지 못한 경우 그 한계를 남긴다.


## 2026-12-05 | 작업 완료 기록: S.B 표기의 사비(サビ) 의미 재검증

- 완료 상태: 사용자의 확인을 반영해 이 가사지 문맥의 `S.B`를 `サビ(사비)`로 정리하고, Chorus/Hook/Refrain/Bridge의 차이 및 문맥상 예외를 전문 검토 문서에 기록했다. 제품 코드는 변경하지 않았다.
- 판단 근거:
  - 小学館『デジタル大辞泉』은 サビ를 일본 가요곡/팝 등 대중음악의 곡에서 가장 들려주고 싶은 부분(聞かせどころ)으로 설명한다.
  - 島村楽器의 DTM/작곡 교육 자료는 일반적인 현대 J-pop 구성에서 Aメロ=Verse, Bメロ=Pre-chorus, サビ=Chorus, Cメロ=Bridge로 설명한다. 동시에 명칭과 구분이 사람마다 달라질 수 있다고 명시한다.
  - 2025년 認知科学 학술 논문은 일본 대중음악의 Aメロ/Bメロ/サビ 관행과 サビ를 C로 표기하는 사례를 설명한다.
  - Yamaha Music Media 용어사전에는 サビ를 A+B+A'의 B 부분(bridge)으로 설명하는 별도 용례가 있다. 이를 현대 J-pop 현장의 일반적인 サビ=후렴 용법과 혼합하지 않고 역사적/형식적 예외로 기록했다.
  - Hook은 청자의 귀에 남는 요소/짧은 프레이즈로서 Chorus 내부뿐 아니라 다른 구간에도 존재할 수 있다. Refrain은 반복되는 문구/선율로 Chorus 전체와 동일하지 않을 수 있다. Bridge는 반복 구조에 대비를 주는 별도 구간이다.
- 정규화 결정:
  - 해당 사용자 가사지의 `raw_label="S.B"`를 그대로 보존한다.
  - 사용자 확인된 로컬 의미를 `local_term="サビ"`, 일반적인 J-pop 기능 대응을 `section_type="chorus"`, 표시명을 `사비(후렴)`로 기록한다.
  - `S.B`가 업계 전체에서 통용되는 공식 약어라고 주장하지 않는다. 다른 제작자/문서의 S.B는 해당 문서의 범례와 작성 관행을 확인한다.
  - Hook/Refrain/Bridge를 Chorus와 같은 라벨로 합치지 않는다. 落ちサビ/大サビ/ラスサビ는 우선 Chorus의 하위 변형/속성 후보로 두고 실제 샘플 검토 후 스키마를 결정한다.
- 실제 변경 파일:
  - `docs/LYRIC_DOCUMENT_AUTOMATION_REVIEW.md`: 13.5 S.B 항목 수정, 13.7 미확정 문구 정정, 13.8 S.B/サビ와 Chorus·Hook·Refrain 구분 및 정규화 권장안/출처 추가.
  - `docs/PROJECT_STATUS.md`: S.B 미확정 상태를 사용자 확인 기반의 사비(サビ) 해석으로 수정.
  - `docs/WORK_LOG.md`: 본 작업 시작/완료 기록 및 근거/한계 추가.
  - `docs/PROJECT_SPEC.md`, README, 코드/테스트: 현행 제품 기능/사용법/코드 동작이 바뀌지 않아 수정하지 않았다.
- 외부 근거: https://kotobank.jp/word/%E3%81%95%E3%81%B3-69542 ; https://www.shimamura.co.jp/update/dtm-recording/2025/10/dl-161911/ ; https://www.jstage.jst.go.jp/article/jcss/32/1/32_2024.059/_pdf ; https://www.ymm.co.jp/word/data.php?key=%E3%82%B5%E3%83%93+%5Bbridge%5D ; https://keionkyo.org/image/keiongakubu_Magazine_61_b.pdf ; https://www.singyourheart.com/article/chorus
- 검증: 일본어 사전, 악기/작곡 교육 자료, 학술 논문, 음악 용어사전의 설명을 상호 대조했다. GitHub 문서 변경은 반영 후 다시 읽어 확인한다. 제품 테스트/오디오 분석은 실행하지 않았다. 원본 가사지의 S.B 표기 전체 위치와 각 위치의 실제 음악 구간을 이번 작업에서 재생 대조하지 않았으므로, 문서별 적용 위치의 구체적인 구간 경계는 미검증이다.
- 회귀 영향: 문서의 용어 해석만 수정했다. BPM, 첫 박, Offset, beat_times, 기존 프로젝트 JSON, 가사 싱크, GUI 및 출력에는 영향이 없다.


## 2026-12-05 | 작업 시작 기록: 제작사별 가사지 용어 사전 관리 설계

- 요청: 제작사마다 가사지 양식과 약어가 다르므로 용어를 별도로 업데이트/관리해야 할 수 있다는 사용자 의견을 반영해 확장 가능한 용어 관리 방식을 설계한다.
- 사전 확인: PROJECT_CHARTER, PROJECT_SPEC, AI_WORK_PROTOCOL, PROJECT_STATUS, WORK_LOG, LYRIC_DOCUMENT_AUTOMATION_REVIEW 및 기존 가사지 자동화 설계/용어 구분을 확인했다.
- 핵심 판단: 하나의 전역 용어표에 모든 제작사 표기를 강제 매핑하면 동음 약어 충돌과 문서별 의미 차이를 오분류할 위험이 있다. 원본 표기 보존, 적용 범위(scope), 별칭(alias), 표준 개념(canonical concept), 사용자 확인 상태를 분리해야 한다.
- 변경 예정: 전문 검토 문서에 제작사/양식별 용어 사전 프로파일 설계, 매핑 우선순위, 충돌 처리, 사용자 수정/가져오기·내보내기, 원본 보존 및 미확정 상태 정책을 추가한다. PROJECT_STATUS에 설계만 완료/제품 기능 미구현임을 표시하고 WORK_LOG를 완료 기록으로 갱신한다.
- 영향 범위: 설계 문서만 변경한다. 제품 코드, 기존 .bga.json, BPM/첫 박/beat_times/Offset, 가사 싱크 및 출력 포맷은 변경하지 않는다.
- 검증 계획: 서로 다른 제작사에서 동일 약어가 다른 뜻을 가질 때와 한 의미가 여러 표기로 쓰일 때를 포함해 매핑 우선순위를 검토한다. 기본값에서 기존 파일의 의미가 임의로 바뀌지 않는지, 모호한 매핑이 자동 확정되지 않는지 확인한다. GitHub 반영 후 수정 파일을 재조회한다. 제품 테스트는 실행하지 않는다.


## 2026-12-05 | 작업 완료 기록: 제작사별 가사지 용어 사전 관리 설계

- 완료 상태: 제작사/레이블/프로그램/양식별 별칭을 공통 표준 개념과 분리해 관리하는 설계안을 전문 검토 문서에 추가하고 프로젝트 상태에 설계 완료/제품 미구현을 기록했다.
- 핵심 설계:
  - 원본 표기(raw_label)는 항상 보존하고, 공통 표준 개념(normalized_label), 표시명, 별칭(alias), 적용 범위(scope/profile), 근거 및 확인 상태를 분리한다.
  - section/vocal/arrangement/performance cue/document의 분류 축을 나눈다.
  - 문서별 사용자 지정 → 문서에 지정된 양식 → 좁은 제작사/레이블 프로파일 → 사용자가 선택한 공통 사전 순으로 매핑한다. 미등록 표기는 unknown으로 유지하고, 같은 범위/우선순위의 충돌은 자동 선택하지 않는다.
  - 사용자 사전 JSON 교환을 기본으로 고려하고 CSV는 검토용 보조 형식으로 둔다. 기존 문서에 대한 사전 변경의 자동 소급 적용은 금지하며, 재적용은 미리보기/변경 내역이 있는 명시적 작업으로 분리한다.
  - 현재 S.B → サビ → section.chorus는 사용자가 확인한 해당 문맥의 로컬 매핑이며 전역 규칙으로 승격하지 않는다.
- 실제 변경 파일:
  - docs/LYRIC_DOCUMENT_AUTOMATION_REVIEW.md: 13.9 제작사/양식별 용어 사전 관리 설계 추가.
  - docs/PROJECT_STATUS.md: 설계 기록 및 제품 기능 미구현 상태 추가.
  - docs/WORK_LOG.md: 본 작업 시작/완료 이력 추가.
  - docs/PROJECT_SPEC.md, docs/PROJECT_CHARTER.md, README, 코드/테스트: 제품 요구사항이나 동작을 확정/변경하는 단계가 아니므로 수정하지 않았다.
- 설계 재검증: 동일 약어가 다른 제작사에서 다른 뜻일 수 있는 경우, 동일 의미가 여러 별칭으로 표기되는 경우, 프로파일 중첩/충돌, 미등록 용어, 사전 변경 후 기존 문서 재해석 위험을 검토했다. 제안 구조는 원본 보존과 문서별 의미 차이를 허용하며, 모호한 경우 자동 매핑하지 않는다.
- 검증: GitHub main에서 수정 파일을 다시 읽어 반영 여부를 확인한다. 제품 코드/테스트/실제 DOCX·XLSX 양식 분석은 실행하지 않았다. 실제 제작사별 양식 샘플을 충분히 수집하지 않았으므로 필드/화면/파일 스키마는 잠정 설계다.
- 회귀 영향: 문서만 변경했다. BPM, 첫 박, Offset, beat_times, .bga.json, 가사 싱크, GUI 및 기존 출력에는 영향이 없다.