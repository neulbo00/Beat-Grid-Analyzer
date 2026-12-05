# 2026-12-05 초기 작업 단위 아카이브

이 파일은 현재 WORK_LOG의 보관 기준(40,000자 초과 전 정리 및 최근 종료 작업 최대 10개 유지)에 따라 종료된 초기 작업 단위를 원문 그대로 이관한 것이다. 각 작업의 시작/완료 기록은 함께 보존한다.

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

## 2026-12-05 | 작업 시작 기록: DF/NDF 판별 불가 시 기본값 DF 적용

- 요청: 분석 설정의 DF/NDF 판별 기본값을 DF로 변경한다. 메타데이터에 명확한 표기가 없을 때 사용자 작업 환경의 기본값인 DF를 적용하되, 명시된 메타데이터와 수동 NDF 선택은 보존한다.
- 사전 확인: 프로젝트 절대 기준/작업 프로토콜/최근 작업 기록과 PROJECT_SPEC, PROJECT_STATUS, README, analyzer.py/gui.py의 메타데이터 판독 및 설정 전달 경로를 확인한다.
- 검증할 위험: 기본 DF가 명시적 NDF 메타데이터를 덮어쓰지 않는지, QuickTime TIM처럼 구분자가 없는 값에서만 fallback이 적용되는지, SRT 미디어 시간 기준과 BPM/박자 시간축에 영향이 없는지 확인한다.
- 변경 범위: GUI 기본 선택, analyzer 기본 인자, 회귀 테스트, PROJECT_SPEC/README/PROJECT_STATUS/WORK_LOG 및 버전 표기. DF/NDF 해석 알고리즘 자체와 기존 프로젝트 데이터는 변경하지 않는다.
- 검증 계획: FFprobe 없음/메타데이터에 구분자 없음/명시적 NDF 선택의 회귀 테스트를 추가한다. 테스트 실행과 Windows/실영상 검증 여부를 별도로 기록하고, 변경 파일을 GitHub에서 다시 읽는다.
## 2026-12-05 | 작업 완료 기록: DF/NDF 판별 불가 시 기본값 DF 적용

- 요청: 분석 설정의 DF/NDF 판별 기본값을 DF로 지정한다. 사용자 영상의 기본 제작 환경이 DF이며, 일부 파일은 메타데이터에서 DF/NDF 구분을 명확히 읽지 못할 수 있다.
- 사전 확인: PROJECT_CHARTER, AI_WORK_PROTOCOL, WORK_LOG, PROJECT_SPEC, PROJECT_STATUS, README 및 analyzer.py/gui.py의 타임코드 판독/분석 설정 전달 경로를 확인했다.
- 원인 및 동작 확인:
  - GUI의 기존 첫 선택 항목은 '자동 판별만 사용(unknown)'이었고, 이 값이 분석 worker의 tc_fallback_mode로 전달됐다.
  - analyzer는 표준 timecode 문자열의 구분자('; '=DF, ':'=NDF)를 우선 사용한다. 구분 표기가 없는 QuickTime TIM 등 판별 불가 메타데이터에서만 fallback_mode가 필요하다.
  - 따라서 기본값 변경은 명시적인 메타데이터 판독 결과를 덮어쓰지 않으며, 불명확한 경우의 대체 선택에만 영향을 준다.
- 구현:
  - GUI DF/NDF 설정의 기본 선택을 '판별 불가 시 DF'로 변경하고, NDF 및 자동 판별만 사용 선택지는 유지했다.
  - analyzer의 probe_video_timing 및 analyze 기본 fallback 인자도 DF로 통일했다.
  - 회귀 테스트 3개를 추가했다: FFprobe 없음, 구분 표기 없는 29.97fps 메타데이터, 명시적 NDF fallback 유지.
  - PROJECT_SPEC, README, PROJECT_STATUS 및 버전을 1.2.0-beta.28로 갱신했다.
- 영향/회귀 검토:
  - 명시적 `;`/`:`가 있는 임베디드 타임코드 해석은 기존 우선순위를 유지한다.
  - BPM, beat_times, Offset, first_beat_index, 보컬 판정, 미디어 시간축 및 기본 SRT 미디어 시간 기준은 변경하지 않는다.
  - QuickTime TIM처럼 시간코드 숫자만 있고 DF/NDF 표기가 없는 경우에만 기본 DF 가정을 적용한다. 실제 원본이 NDF라면 사용자가 분석 설정에서 NDF를 선택해야 한다.
  - DF는 29.97/59.94 계열에서만 유효하다. 그 외 FPS에서 DF 변환이 자동으로 성립한다고 가정하지 않는다.
- 검증:
  - GitHub 소스 정적 확인 및 변경 파일 재조회 완료.
  - 회귀 테스트 코드는 추가했으나 이 작업 세션에서 Python 3.13 테스트를 실행하지 않았다. 자동 테스트는 미검증이다.
  - Windows GUI, 실제 사용자 영상의 FFprobe 태그 구조, QuickTime TIM/TSC/TSZ별 원본 TC 변환 및 외부 편집기 SRT 싱크는 미검증이다.
- 관련 파일: beatgrid/analyzer.py, beatgrid/gui.py, tests/test_timecode_defaults.py, docs/PROJECT_SPEC.md, docs/PROJECT_STATUS.md, README.md, beatgrid/version.py, docs/WORK_LOG.md.
