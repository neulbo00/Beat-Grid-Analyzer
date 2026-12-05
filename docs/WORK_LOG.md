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

## 현재 진행 중인 작업

## 2026-12-05 | 작업 시작 기록: 두 영상 창의 재생 단축키 통일

- 요청: 가사 입력/싱크 편집 창과 영상 미리보기 창에서 공통 재생/탐색 단축키를 사용할 수 있도록 한다. 구현 전 키 이벤트 충돌, 텍스트/시간 입력 간섭, 재생·탐색 동작 및 기존 가사 마커 단축키 영향을 검토하고 문제가 없으면 진행한다.
- 사전 확인: GitHub 기본 브랜치의 PROJECT_CHARTER, PROJECT_STATUS, PROJECT_SPEC, AI_WORK_PROTOCOL, WORK_LOG, README 및 `beatgrid/lyrics.py`, `beatgrid/preview.py`를 확인했다.
- 현재 동작:
  - 가사 편집 창은 영상 위젯/재생·탐색 컨트롤/가사 테이블 등 일부 위젯에 eventFilter를 설치한다. Space, 좌우 1초, Shift+좌우 0.5초, I/O 시작·종료 지정이 구현되어 있다.
  - 가사 원문 QTextEdit 및 시작/종료 시간 셀은 필터 설치 대상이 아니므로 입력 우선 구조다. 이 제외 동작을 유지한다.
  - 별도 미리보기 창은 QMediaPlayer/QVideoSink 기반이며 키보드 단축키가 없다. 영상 위젯/재생 버튼/탐색 슬라이더/시간 표시/상태 표시에서 공통 단축키를 제공할 수 있다.
  - 두 창의 재생은 각각 별도 QMediaPlayer 인스턴스이며 공통 상태를 공유하지 않는다. 단축키는 각 창의 현재 플레이어만 조작해야 한다.
- 영향 검토 및 변경 방향:
  - 공통 키 판정/실행을 작은 transport_shortcuts 모듈로 분리해 두 창의 키 의미와 경계 처리를 동일하게 한다.
  - 공통: Space 재생/일시정지, 좌우 1,000ms 이동, Shift+좌우 500ms 이동. 이동은 0ms 미만 및 duration 초과를 방지한다. Ctrl/Alt/Meta 조합은 기존 텍스트/OS 단축키와 충돌하지 않도록 통과시킨다.
  - I/O는 가사 편집 전용으로 유지하고 미리보기에는 추가하지 않는다.
  - 가사 원문 QTextEdit 및 숫자 시간 편집 셀에는 eventFilter를 설치하지 않는다. Preview에는 편집 입력 필드가 없으므로 영상/전송 컨트롤 영역에만 설치한다.
  - 분석/BPM/beat_times/Offset/첫 박/가사 싱크/프로젝트 JSON/SRT/번인/미디어 리소스 수명주기는 변경하지 않는다.
- 검증 계획: 공통 단축키 helper의 재생 토글, 좌우 이동, Shift 이동, 0/duration 경계, 수정자 차단을 단위 테스트한다. 소스 정적 검사로 양쪽 창 적용과 가사 텍스트/시간 입력 위젯 제외를 확인한다. 실행 가능한 테스트를 실제 실행하고, Qt GUI/Windows/실제 영상 재생은 실행하지 못하면 미검증으로 기록한다.
- 변경 예정: `beatgrid/transport_shortcuts.py`, `beatgrid/lyrics.py`, `beatgrid/preview.py`, 관련 테스트, `docs/PROJECT_SPEC.md`, `docs/PROJECT_STATUS.md`, README, WORK_LOG.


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


## 2026-12-05 | 작업 시작 기록: VBS 실행기 구문 오류 수정

- 요청: 사용자가 run_windows.vbs 실행 중 Windows Script Host의 800A0409(9행 128번째 문자, Unterminated string constant) 컴파일 오류를 보고했다. 원인을 재확인하고 재발 가능성을 줄인 뒤 코드/문서/테스트/작업 기록을 정합화한다.
- 사전 확인: GitHub main의 PROJECT_CHARTER, PROJECT_STATUS, PROJECT_SPEC, AI_WORK_PROTOCOL, WORK_LOG, README, run_windows.vbs, run_windows.bat를 확인했다. VBS 현재본에는 긴 한글 문자열과 여러 줄 문자열 연결이 있으며, Windows Script Host에서 실제 파싱되는지 Windows 환경에서 검증한 기록은 없다.
- 사용자 증거: 오류는 BAT/Python/GUI 실행 전 VBScript 컴파일 단계에서 발생한다. 사용자의 로컬 파일은 GitHub 현재본과 동일한지 아직 확인할 수 없다.
- 변경 예정: VBS 문자열을 ASCII 전용으로 단순화하고, 긴 문장/연속 줄 연결을 제거해 여러 짧은 할당문으로 구성한다. 실행 흐름과 BAT 호출/숨김 실행/종료 코드 전달은 유지한다. PROJECT_SPEC, PROJECT_STATUS, README 및 WORK_LOG에 원인과 검증 한계를 기록한다.
- 영향 범위: 실행 진입점만 변경한다. BAT의 Python 3.13+ 검사, 가상환경/의존성 설치, pythonw GUI 실행, 분석 엔진/프로젝트/미디어 데이터는 변경하지 않는다.
- 위험 및 검증: VBS 문자열/따옴표/행 길이 정적 검사를 수행한다. 현재 실행 환경에서 Windows Script Host를 실제 구동할 수 없으므로 WSH 컴파일/실기동은 미검증으로 남기며, 이를 통과로 표현하지 않는다. GitHub 반영 후 수정 파일을 다시 읽는다.


## 2026-12-05 | 작업 완료 기록: VBS 실행기 구문 오류 수정

- 완료 상태: VBS 실행기 단순화, 정적 회귀 테스트 추가, 사용자 안내/명세/상태/작업 기록 갱신을 GitHub main에 반영했다. Windows Script Host 실기동은 여전히 미검증이다.
- 오류 판단:
  - 사용자 스크린샷은 VBS 컴파일 단계의 800A0409 오류를 보여준다. BAT/Python/GUI까지 실행되지 않은 오류다.
  - GitHub에서 다시 읽은 기존 VBS에는 한글 문자열, 긴 메시지, 명시적 줄 연결이 포함되어 있었다. 이 구성이 실제 사용자 PC의 WSH 파싱 오류 원인이라고 단정할 증거는 없으며, 사용자의 로컬 파일이 GitHub 당시 파일과 동일한지도 확인할 수 없다.
  - 재발 위험을 낮추기 위해 VBS를 ASCII 전용으로 바꾸고 긴 문자열/줄 연결을 제거해 짧은 독립 할당문으로 분리했다. 명령 실행 구조(배치 파일 존재 확인, 숨김 실행, 완료 대기, 종료 코드 전달)는 유지했다.
- 실제 변경 파일:
  - `run_windows.vbs`: ASCII 전용, 짧은 명령문으로 재작성. 실행 준비 실패 시 LocalAppData와 TEMP의 launcher.log 후보 경로를 모두 표시한다.
  - `tests/test_windows_launcher.py`: ASCII/행 길이/줄 연결 금지 및 숨김 BAT 실행/대기/종료 코드 전달을 검사하는 정적 테스트 2개 추가.
  - `docs/PROJECT_SPEC.md`: WSH 호환 소스 제약 및 정적 테스트 기준 추가.
  - `docs/PROJECT_STATUS.md`: 사용자 보고 오류, 코드 수정 및 WSH 미검증 상태 기록.
  - `README.md`: 800A0409 발생 시 Git 동기화 후 최신 VBS 사용 안내 추가.
  - `docs/WORK_LOG.md`: 시작/완료 기록 추가.
- 검증:
  - 새 정적 테스트 2개를 임시 격리 폴더에 복사한 VBS/테스트 파일로 실행: 2/2 통과. 이는 저장소 전체 테스트 스위트 실행이 아니며, 실제 WSH parser를 실행한 결과도 아니다.
  - VBS 소스의 ASCII 전용/최대 행 길이 120자/줄 연결 제거 및 숨김 실행 구조를 확인했다.
  - Python 실행 환경에서 Windows Script Host를 사용할 수 없어 WSH 컴파일, 실제 BAT 호출, Windows 10/11 무콘솔 실행은 미검증이다.
- 회귀 영향: BAT, Python 버전 정책, 가상환경, 의존성 설치, pythonw 실행, 분석 엔진, 프로젝트 데이터, 미디어 출력은 변경하지 않았다. 실행기 파일만 교체되며 기존 사용자 프로젝트/미디어 데이터에 대한 변경은 없다.
- 주요 GitHub 커밋:
  - 작업 시작 기록: 83556a522e17b4b1a203a541ddd22eab6def1d7e
  - VBS 실행기 단순화: 115467a7666a85f2f0c76400bd6b57253c0ddca8
  - VBS ASCII/줄 연결 제거: 1ce3094a0a0f153e3278e94f764e50a14790ce2e
  - 정적 테스트: ce225b08e37cfd286d4d06bad5ef4def248898ca
  - PROJECT_SPEC: e8b8ed38629a6737c91da6b6298259d82af15755
  - README: 60bf88a8776f40819044026478709b390689ae19
  - PROJECT_STATUS: 71ba97ac6301ae266b07a16334a51781c836d85a
  - 오류 로그 경로 안내 보강: 7f412ea0fef77404da34f1f812462d26d4b22892
  - VBS 경로 구분자 최종 정리: 80cb87e83df2f91a0e6c8667247a502cd68e4e02
- 최종 GitHub 재확인: 다음 파일을 기본 브랜치에서 다시 읽어 수정 내용을 확인한다: run_windows.vbs, tests/test_windows_launcher.py, docs/PROJECT_SPEC.md, docs/PROJECT_STATUS.md, README.md, docs/WORK_LOG.md.
- 다음 단계: GitHub 동기화가 끝난 뒤 `run_windows.vbs`를 다시 더블클릭한다. 동일 오류가 재발하면 로컬 VBS의 1~15행을 텍스트로 공유해 GitHub 파일과 실제 동기화 상태를 대조한다.




## 2026-12-05 | 작업 시작 기록: 프로젝트 절대 기준 및 작업 기록 체계 재설계

- 요청: 기존에 제안한 PROJECT_STATUS/PROJECT_SPEC/WORK_LOG/archive 구조가 오류를 유발할 가능성을 검증하고, 작업 기록 기준을 재설계해 프로젝트 공통 절대 기준으로 공식화한다. 사용자 추가 승인 없이 진행한다.
- 사전 확인: GitHub 기본 브랜치의 WORK_LOG(2,139줄/207,145자/142개 제목), PROJECT_SPEC(324줄/25,376자), AI_WORK_PROTOCOL(81줄/2,960자), README 및 BPM 평가/파형/보컬 설계 문서를 확인했다. PROJECT_STATUS는 아직 없다.
- 확인된 위험: 단순 최근 10개 제목/날짜 기준으로 자르면 시작·완료·추가 검증 기록이 분리될 수 있다. PROJECT_SPEC은 과거 로그가 아니라 현행 요구사항과 기술 제약을 포함하므로 길이만으로 축약/아카이브하면 안 된다.
- 변경 예정: 기존 WORK_LOG 전체를 원문 그대로 날짜 범위 아카이브로 보존하고 현재 WORK_LOG를 새 기록 기준으로 전환한다. PROJECT_CHARTER(프로젝트 절대 기준), PROJECT_STATUS(현재 상태 요약), AI_WORK_PROTOCOL(기록/문서 우선순위 규칙), README 문서 안내를 추가/수정한다. PROJECT_SPEC의 기술 요구사항은 축약하지 않고 문서 역할과 기준 우선순위만 명확히 한다.
- 핵심 불변 조건 후보: BPM과 첫 박 분리, 미디어 시작 기준 시간축, 이전 박 음수/0 보존, 수동 사용자 결정 우선, raw/final BPM 분리, shadow 진단의 production 경로 비개입, 기존 프로젝트/출력 호환성, 원본·사용자 편집 데이터 보존, 검증 증거 수준 구분.
- 영향 범위: 문서/기록 체계만 변경한다. 분석 엔진, GUI, 프로젝트 데이터 구조, 출력 포맷, 실행 파일은 변경하지 않는다.
- 검증 계획: 아카이브 원문이 기존 WORK_LOG와 바이트 수준으로 동일한지 확인하고, 새 문서 링크/문서 간 우선순위/기록 기준을 상호 점검한다. 모든 수정 파일을 GitHub 기본 브랜치에서 다시 읽는다. 제품 테스트는 문서 전용 변경이므로 실행 대상이 아니다.



## 2026-12-05 | 작업 완료 기록: 프로젝트 절대 기준 및 작업 기록 체계 재설계

- 완료 상태: 문서/기록 체계 변경 완료. 제품 코드와 실행 동작은 변경하지 않았다.
- 기존 제안 재검증:
  - WORK_LOG는 2,139줄/207,145자/142개 제목으로 확인했다. 단순 최근 10개 제목 또는 날짜로 자르면 시작/완료/추가 검증 기록이 분리될 위험이 있어 해당 방식은 폐기했다.
  - PROJECT_SPEC은 324줄/25,376자이며 현행 기능/시간축/데이터 계약을 포함한다. 길이만으로 축약하거나 과거 문서로 이동하지 않도록 정책을 변경했다.
  - WAVEFORM_DESIGN_REVIEW.md의 첫머리는 기능 미구현으로 표시되어 있었으나 PROJECT_SPEC/WORK_LOG에는 beta.23 1차 구현이 기록되어 있어 상태 표현을 정정했다. Windows 실기동/장시간 미디어 성능은 미검증으로 남겼다.
- 실제 변경:
  - docs/PROJECT_CHARTER.md 신규 생성: 목적, BPM/첫 박/시간축/수동 결정/데이터 호환성/검증 증거/문서 우선순위를 프로젝트 절대 기준으로 규정.
  - docs/PROJECT_STATUS.md 신규 생성: 구현 기록, 미구현, 미검증, 다음 검증 순서를 요약. 이번 문서 작업에서 제품 코드를 실행한 것처럼 표현하지 않았다.
  - docs/archive/WORK_LOG_2026-12-02_to_2026-12-05.md 생성: 기존 WORK_LOG 전체 원문(시작 기록 포함)을 이관 시점 스냅샷으로 보존.
  - docs/WORK_LOG.md를 현재/최근 작업용으로 전환하고, 시작·완료 짝 기준, 중간 기록 기준, 40,000자 또는 종료 작업 30개 트리거, 최근 종료 작업 최대 10개 유지, 작업 단위 전체 이관 및 원문 보존 정책을 명시.
  - docs/AI_WORK_PROTOCOL.md에 문서 역할/우선순위, 새 대화 확인 순서, 시작/중간/완료 기록 필드, 아카이브 기준, PROJECT_SPEC/PROJECT_STATUS 갱신 정책을 추가.
  - docs/PROJECT_SPEC.md 상단에 현행 제품 명세의 역할과 Charter와의 관계를 명시. 기술 요구사항/제약은 축약하지 않았다.
  - README.md에 Charter/Status/Spec/Protocol/현재 일지/아카이브 링크와 문서 구조를 추가.
  - docs/WAVEFORM_DESIGN_REVIEW.md의 beta.23 구현 상태를 반영해 오래된 '기능 미구현' 문구를 정정.
- 문서 우선순위:
  - PROJECT_CHARTER: 비타협적 목적/원칙
  - PROJECT_SPEC: 현재 제품 요구사항/데이터 계약
  - 전문 설계·검증 문서: 세부 기준
  - AI_WORK_PROTOCOL: 작업 절차
  - PROJECT_STATUS: 상태 스냅샷
  - 소스/테스트: 실제 구현 및 검증 증거
  - README: 사용자 안내
  - WORK_LOG/archive: 시간순 이력이며 현재 요구사항을 자동 변경하지 않음
- GitHub 커밋:
  - 원본 WORK_LOG 시작 기록: 277379ec5f66a3eb727b10c1cca1a877fd6c8136
  - 원본 아카이브: c060d5568002864d56718e1e4c6af9a26fd8d115
  - 현재 WORK_LOG 전환: facc4a63c51e2e4830d3911751b19ffbcab632a1
  - PROJECT_CHARTER: 2690d9593fedbce1f3d5b1e03ef1e0a5be09084e
  - PROJECT_STATUS: 2f2fcc74069d78beb62b7e33f06808ec831b4cbf
  - AI_WORK_PROTOCOL: 8a44ad715a8988cc2dc8d88c75fcfd12f48e6fe1
  - PROJECT_SPEC: cd749a90084220225a43c986f1acf00eec931524
  - README: 3425e4a12a6534bd6735fdff3615e95dfb48f5a1
  - WAVEFORM_DESIGN_REVIEW 상태 정정: 2a8014e62fa86296df0c807c32c5f3f12c6a96d1
- 최종 GitHub 재확인: PROJECT_CHARTER, PROJECT_STATUS, PROJECT_SPEC, AI_WORK_PROTOCOL, WORK_LOG, archive, README, WAVEFORM_DESIGN_REVIEW를 기본 브랜치에서 다시 읽었다. README의 문서 링크와 구조 목록도 재확인하고 중복된 PROJECT_SPEC/WORK_LOG 항목을 제거했다.
- 아카이브 무결성: 아카이브 파일 내용과 이관 직전 커밋 `277379ec5f66a3eb727b10c1cca1a877fd6c8136`의 WORK_LOG 원문을 전체 문자열로 비교했으며 완전히 일치했다(208,279자, 2,150줄). 원문 손실/변형 없음.
- 문서 정합성 확인: Charter 핵심 원칙, Protocol의 문서 우선순위/아카이브 정책, Status의 미검증 표기, README 링크, PROJECT_SPEC의 문서 역할, 파형 설계 문서의 beta.23 구현 상태를 확인했다.
- 테스트: 제품 코드/실행 파일 변경 없음. Python 단위 테스트, Windows GUI/BAT, 실제 미디어 테스트는 이번 문서 변경의 실행 대상이 아니며 이번 작업에서 실행하지 않았다.
- 다음 단계: 다음 개발 작업부터 PROJECT_CHARTER → PROJECT_STATUS → PROJECT_SPEC/관련 설계 → AI_WORK_PROTOCOL → WORK_LOG → 관련 코드/테스트 순서로 확인한다. 실제 제품 검증은 PROJECT_STATUS의 다음 검증 순서를 따른다.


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

## 2026-12-05 | 작업 완료 기록: 두 영상 창의 재생 단축키 통일

- 완료 상태: 공통 재생/탐색 단축키 helper를 추가하고 가사 편집 창 및 별도 미리보기 창에 적용했다. 코드, 단위 테스트 코드, PROJECT_SPEC, PROJECT_STATUS, README, WORK_LOG를 GitHub 기본 브랜치에 반영했다.
- 사전 영향 검증:
  - 두 창은 독립된 QMediaPlayer를 사용하므로 공통 helper에는 현재 창의 player만 전달한다. 두 창 사이의 재생 위치/상태 공유는 추가하지 않았다.
  - 가사 편집 창의 QTextEdit 원문 입력창은 기존처럼 eventFilter 대상에서 제외했다. 시간값 편집은 테이블의 편집 delegate child에서 수행되며 해당 편집 입력 위젯에 필터를 설치하지 않는다.
  - I/O는 가사 편집 창에서만 유지한다. 미리보기 창에는 가사 싱크 편집 기능이 없으므로 추가하지 않았다.
  - 이동은 현재 위치 기준 1,000ms 또는 Shift 조합 500ms이며 0ms 미만/재생 duration 초과를 제한한다. duration이 아직 0으로 보고되는 미디어 준비 전에는 하한만 제한한다.
  - Ctrl/Alt/Meta 조합은 공통 helper에서 처리하지 않는다. 기존 가사 I/O 단축키의 수정자 차단 순서도 보존하도록 후속 정적 검토에서 확인/보완했다.
  - 분석 알고리즘, BPM/beat_times/Offset/첫 박, 가사 싱크 데이터, 프로젝트 JSON, SRT, 번인 및 미디어 종료/정리 경로는 변경하지 않았다.
- 실제 변경:
  - `beatgrid/transport_shortcuts.py`: Space/좌우/Shift+좌우 공통 처리 및 범위 제한.
  - `beatgrid/lyrics.py`: 기존 transport 처리를 helper로 위임. 기존 I/O 동작 및 텍스트/시간 입력 보호 유지.
  - `beatgrid/preview.py`: 영상 표면과 재생/탐색 컨트롤에만 eventFilter 설치, 공통 단축키 적용. 전역 단축키로 만들지 않아 다른 창/입력 위젯에 영향 없음.
  - `tests/test_transport_shortcuts.py`: 재생 토글, 1초/0.5초 이동, 시작/끝 경계, 미지원 키 및 Ctrl/Alt 차단 테스트 5개 추가.
  - `docs/PROJECT_SPEC.md`, `docs/PROJECT_STATUS.md`, README: 단축키 동작 및 현재 검증 상태 기록.
- 검증:
  - GitHub 기본 브랜치에서 최종 소스/테스트/문서를 다시 읽었다.
  - 정적 확인: 두 창 모두 같은 helper를 호출한다. 가사 편집 창의 원문 QTextEdit는 eventFilter 설치 목록에 없고, I/O는 해당 창에만 남아 있다. 미리보기 eventFilter는 영상/전송 컨트롤에만 설치된다.
  - 공통 helper의 자동 테스트 5개를 작성했으나 이 환경에서 저장소를 체크아웃하거나 Python/pytest를 실행하지 않았다. 따라서 테스트 실행 결과는 미검증이다.
  - Windows Qt GUI에서 실제 키보드 포커스/재생/탐색, 영상 디코딩 및 미디어 끝 경계 동작은 실기동하지 않았다. 사용자 환경 검증이 필요하다.
- 주요 커밋:
  - 작업 시작 기록: c861be22135d503786948e731c04594ba7a32a92
  - 공통 helper: dd9e4beaddd2e1208087d3794e653ddf0512919b
  - 가사 편집 창 공통화: c612a6080d23e5da44b354307e509eb679dd9ae7
  - 미리보기 단축키: 4b816120326361494b47b770c13176cd49fa8e4d
  - 단위 테스트: d1ac72d1079fd54a97fa17278f5289588f87c433
  - I/O 수정자 회귀 보완: 47a9425dfd78105db7e92bfcb5ea6ac595e1693f
  - PROJECT_SPEC: de73c9550704a46f6149d5964d3e9c1c5b1e4f9f
  - README: eff25dc4b78a35d8fff3bd5d268913ab5e0f0bd8
  - PROJECT_STATUS: 33b8ffcf30bf7a2f347679c59c774e8a56644542
- 최종 GitHub 재확인: transport helper, lyrics.py, preview.py, 단위 테스트, PROJECT_SPEC, PROJECT_STATUS, README를 기본 브랜치에서 다시 읽고 적용 내용을 확인했다.
- 다음 검증: Git 동기화 후 두 창에서 Space/좌우/Shift+좌우를 확인한다. 가사 창에서는 원문 입력 중 스페이스/화살표가 텍스트 편집으로 남는지, 숫자 시간 셀 편집 중에도 숫자 입력/커서 이동이 되는지, I/O가 기존대로 동작하는지 확인한다. 미리보기 창에서는 영상 표면/재생 버튼/탐색 슬라이더에 포커스를 두고 공통 단축키를 확인한다.


## 2026-12-05 | 작업 시작 기록: 자동 첫 박 타임코드 사후 수정 및 박자 격자 재계산

- 요청: 클립의 미디어 시간축과 영상 원본 TC 메타데이터를 보존하고, 음악 시작점과 첫 박을 독립 관리하며, 자동 검출된 첫 박을 분석 이후에도 사용자가 수정할 수 있도록 한다. 영향 범위를 재검증한 뒤 문제를 방지하는 구현을 진행한다.
- 사전 확인: main의 PROJECT_CHARTER, PROJECT_STATUS, PROJECT_SPEC, AI_WORK_PROTOCOL, WORK_LOG, README 및 beatgrid/analyzer.py, beatgrid/gui.py, 관련 파형/출력 코드와 tests/test_prebeat_grid.py를 확인했다. 2026-12-05 이전 박자 후보 구현 기록과 현재 저장 프로젝트 구조를 대조했다.
- 현재 구현/명세 차이: 기존 검수표/파형에서 박 행을 선택해 1박 기준을 재지정하는 기능은 구현되어 있으나, 해당 박의 시간값을 편집하는 기능은 없다. GUI의 분석 전 Offset 입력은 사후 편집 기능이 아니다. PROJECT_SPEC은 저장 프로젝트에서 BPM/Offset을 바꿔 격자를 재계산하는 편집이 미구현이라고 명시한다.
- 설계 원칙: 자동 검출 원본(detected_first_beat)과 현재 적용 기준(offset 및 first_beat_index)을 분리 보존한다. 사후 시간 수정은 선택된 첫 박 기준을 미디어 상대 초 단위로 변경하고, BPM 위상에 맞춰 박자 시각과 박별 에너지/자동 판정을 함께 재계산한다. 기존 수동 보컬 판정은 가장 가까운 기존 박 시각에 매핑하되, 대응이 모호한 새 박은 새 자동 판정을 사용한다. 영상 원본 TC/FPS/DF-NDF, 음악 시작 감지 원본, BPM 및 진단 원본은 수정하지 않는다.
- 호환성/회귀 위험: 박자 수와 이전 후보 수가 바뀔 수 있으므로 배열 길이/인덱스/판정 매핑을 함께 갱신해야 한다. 저장 프로젝트에는 기존 필드가 유지되고 새 설정 필드는 선택적으로 읽혀야 한다. 이전 .bga.json은 기본값으로 로드한다. TXT/CSV/SRT, 미리보기, 번인은 갱신된 beat_times/first_beat_index를 통해 재생성되어야 한다. 재계산 중 원본 미디어/프로젝트 파일을 덮어쓰지 않고, 실패 시 기존 Analysis 객체와 출력 파일을 유지해야 한다.
- 변경 예정: beatgrid/analyzer.py, beatgrid/gui.py, 관련 tests, docs/PROJECT_SPEC.md, docs/PROJECT_STATUS.md, README.md, docs/WORK_LOG.md. 프로젝트 스키마 버전은 불필요한 breaking change 없이 선택 필드로 확장한다.
- 검증 계획: 기존 프로젝트 구버전 로드, 새 필드 저장/복원, 첫 박 앞/뒤/0초/미디어 길이 경계, BPM 격자 간격, 이전 박자 0/음수 번호, 배열 길이 일치, 수동 판정 보존/새 박 기본 판정, 원본 detected_first_beat 및 영상 TC 불변, TXT/CSV/SRT 기준점 및 프로젝트 재저장 경로를 자동 테스트/정적 검사로 확인한다. Windows GUI 실기동과 실제 영상·음원 분석은 해당 환경이 없어 미검증일 수 있으며 실행 여부를 별도 기록한다.
