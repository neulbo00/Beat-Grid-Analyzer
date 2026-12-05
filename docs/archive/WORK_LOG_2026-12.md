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

## 2026-12-05 | 작업 시작 기록: 자동 첫 박 타임코드 사후 수정 및 박자 격자 재계산

- 요청: 클립의 미디어 시간축과 영상 원본 TC 메타데이터를 보존하고, 음악 시작점과 첫 박을 독립 관리하며, 자동 검출된 첫 박을 분석 이후에도 사용자가 수정할 수 있도록 한다. 영향 범위를 재검증한 뒤 문제를 방지하는 구현을 진행한다.
- 사전 확인: main의 PROJECT_CHARTER, PROJECT_STATUS, PROJECT_SPEC, AI_WORK_PROTOCOL, WORK_LOG, README 및 beatgrid/analyzer.py, beatgrid/gui.py, 관련 파형/출력 코드와 tests/test_prebeat_grid.py를 확인했다. 2026-12-05 이전 박자 후보 구현 기록과 현재 저장 프로젝트 구조를 대조했다.
- 현재 구현/명세 차이: 기존 검수표/파형에서 박 행을 선택해 1박 기준을 재지정하는 기능은 구현되어 있으나, 해당 박의 시간값을 편집하는 기능은 없다. GUI의 분석 전 Offset 입력은 사후 편집 기능이 아니다. PROJECT_SPEC은 저장 프로젝트에서 BPM/Offset을 바꿔 격자를 재계산하는 편집이 미구현이라고 명시한다.
- 설계 원칙: 자동 검출 원본(detected_first_beat)과 현재 적용 기준(offset 및 first_beat_index)을 분리 보존한다. 사후 시간 수정은 선택된 첫 박 기준을 미디어 상대 초 단위로 변경하고, BPM 위상에 맞춰 박자 시각과 박별 에너지/자동 판정을 함께 재계산한다. 기존 수동 보컬 판정은 가장 가까운 기존 박 시각에 매핑하되, 대응이 모호한 새 박은 새 자동 판정을 사용한다. 영상 원본 TC/FPS/DF-NDF, 음악 시작 감지 원본, BPM 및 진단 원본은 수정하지 않는다.
- 호환성/회귀 위험: 박자 수와 이전 후보 수가 바뀔 수 있으므로 배열 길이/인덱스/판정 매핑을 함께 갱신해야 한다. 저장 프로젝트에는 기존 필드가 유지되고 새 설정 필드는 선택적으로 읽혀야 한다. 이전 .bga.json은 기본값으로 로드한다. TXT/CSV/SRT, 미리보기, 번인은 갱신된 beat_times/first_beat_index를 통해 재생성되어야 한다. 재계산 중 원본 미디어/프로젝트 파일을 덮어쓰지 않고, 실패 시 기존 Analysis 객체와 출력 파일을 유지해야 한다.
- 변경 예정: beatgrid/analyzer.py, beatgrid/gui.py, 관련 tests, docs/PROJECT_SPEC.md, docs/PROJECT_STATUS.md, README.md, docs/WORK_LOG.md. 프로젝트 스키마 버전은 불필요한 breaking change 없이 선택 필드로 확장한다.
- 검증 계획: 기존 프로젝트 구버전 로드, 새 필드 저장/복원, 첫 박 앞/뒤/0초/미디어 길이 경계, BPM 격자 간격, 이전 박자 0/음수 번호, 배열 길이 일치, 수동 판정 보존/새 박 기본 판정, 원본 detected_first_beat 및 영상 TC 불변, TXT/CSV/SRT 기준점 및 프로젝트 재저장 경로를 자동 테스트/정적 검사로 확인한다. Windows GUI 실기동과 실제 영상·음원 분석은 해당 환경이 없어 미검증일 수 있으며 실행 여부를 별도 기록한다.


## 2026-12-05 | 작업 완료 기록: 자동 첫 박 타임코드 사후 수정 및 박자 격자 재계산

- 완료 상태: 분석 후 현재 첫 박 시간 직접 수정 UI, 원본 오디오 기반 전체 격자 재계산, 프로젝트 설정 보존, 수동 보컬 판정 매핑, 결과 파일 교체 보호를 코드/테스트/명세/README/상태 문서에 반영했다. GitHub main 재조회로 반영을 확인했다. Python 자동 테스트와 Windows/실제 미디어 검증은 실행하지 못해 미검증이다.
- 구현 내용:
  - beatgrid/analyzer.py: Analysis에 sensitivity, min_run, bpm_range_start, bpm_range_duration을 추가하고 프로젝트 JSON에 선택 필드로 저장/복원한다. 과거 프로젝트는 기본값으로 읽으며, 새 설정 값은 범위를 검사한다. 프로젝트 schema_version은 변경하지 않았다.
  - beatgrid/analyzer.py: reanchor_analysis()를 추가했다. 입력 시간을 검증한 뒤 기존 최종 BPM 및 저장된 분석 설정으로 원본 미디어를 다시 분석해 전체 beat_times, 박별 energies, 자동 판정을 재계산한다. 원본 자동 검출 detected_first_beat, music_start/score, BPM 진단, 영상 FPS/TC 메타데이터는 기존 결과값으로 보존한다.
  - beatgrid/analyzer.py: 기존 수동 보컬 판정은 현재 첫 박 기준의 박 번호가 같은 새 행에 유지한다. 새로 추가된 박은 새 자동 판정을 사용한다. 타임코드 변화량에 따른 단순 행 이동이나 에너지/판정 배열의 불일치가 생기지 않도록 전체 배열을 함께 재생성한다.
  - beatgrid/gui.py: 검수 영역에 '현재 첫 박 타임코드 직접 수정' 버튼을 추가했다. 미디어 시작 기준 초 단위로 값을 입력하고, 재계산은 FirstBeatReanchorWorker 백그라운드 스레드에서 실행한다. 재계산 중 결과 선택/수정 저장을 잠시 비활성화하고 진행 표시를 제공한다. 기존 분석 또는 번인 작업과 동시에 실행하지 않도록 진입을 차단한다.
  - beatgrid/gui.py: TXT/SRT/CSV와 분석 프로젝트를 같은 출력 폴더의 임시 staging 폴더에 먼저 생성한 뒤 교체한다. 파일 교체 중 실패하면 기존 파일 백업을 복원하도록 처리해 재계산/출력 실패가 기존 결과를 부분적으로 덮어쓰는 위험을 줄였다. 재계산 worker 실행 중 창을 닫지 못하도록 종료를 지연한다.
  - tests/test_prebeat_grid.py: 잘못된 첫 박 시간의 조기 거부와, 첫 박 기준 박 번호에 따른 수동 보컬 판정 보존 테스트를 추가했다.
  - docs/PROJECT_SPEC.md: 사후 첫 박 시간 수정, 원본 검출값/영상 TC 보존, 재계산 및 실패 보호, 과거 프로젝트 기본값 호환을 현행 요구사항으로 기록했다. BPM 변경 편집은 여전히 미구현으로 구분했다.
  - docs/PROJECT_STATUS.md, README.md, beatgrid/version.py: 기능/미검증 상태 및 사용법을 반영하고 버전을 1.2.0-beta.26으로 갱신했다.
- 영향 재검증:
  - 미디어 상대 시간축은 계속 0초 기준이며, 영상 임베디드 TC/DF-NDF는 분석 격자와 별도 메타데이터로 보존한다. 원본 TC를 박자 시간에 더하거나 미디어 시간축을 이동하지 않는다.
  - 음악 시작 감지값과 자동 검출 첫 박 원본은 수정값으로 덮어쓰지 않는다. 현재 적용 첫 박은 offset/first_beat_index 및 새 beat_times로 표현한다.
  - BPM 숫자와 raw_bpm 및 진단 결과는 변경하지 않는다. 재계산은 현재 최종 BPM을 고정 사용한다. BPM 자체를 변경하는 기능은 이번 범위에 포함하지 않았다.
  - 박자 수/이전 후보 수가 바뀔 수 있으므로 beat_times, energies, auto_vocal_flags, vocal_flags를 같은 새 격자 기준으로 다시 만든다. 기존 수동 판정은 같은 박 번호 기준으로 매핑한다.
  - 기존 .bga.json schema_version과 필수 필드는 유지하고 네 개 분석 설정을 선택 필드로 추가했다. 이전 프로젝트에는 기본값을 적용한다. 원본 미디어를 읽을 수 없으면 재계산을 거부하고 기존 Analysis 객체를 교체하지 않는다.
  - 출력은 임시 폴더에 모두 준비한 뒤 교체하고, 교체 실패 시 백업을 복원한다. 미리보기/번인은 기존 프로젝트의 beat_times/first_beat_index를 소비하므로 저장된 새 프로젝트를 기준으로 동작하도록 연결했다.
- 정적 GitHub 확인: 설정 저장/복원 및 과거 프로젝트 기본값, 원본 detected_first_beat/TC 메타데이터 보존, 고정 BPM 재계산, 수동 판정 번호 매핑, GUI 백그라운드 worker, 출력 staging/rollback, 테스트 코드 연결, Spec/Status/README/버전 일치를 소스 문자열로 확인했다. 이 검사는 Python 실행이나 Qt 실행을 대체하지 않는다.
- 테스트 및 미검증:
  - 테스트 2개(잘못된 시간값 거부, 수동 판정 번호 매핑)를 추가했으나 이 환경에서 저장소를 체크아웃하거나 Python unittest/pytest를 실행하지 못했다. 새 테스트와 기존 테스트 전체는 미검증이다.
  - Python 3.13에서 analyzer/gui 구문 컴파일, 프로젝트 JSON 구버전/신버전 왕복, 재계산 성공/실패, 출력 rollback 실행은 미검증이다.
  - Windows Qt GUI에서 버튼/입력창/백그라운드 worker, 실제 WAV/AAC/영상 재분석, 실제 TC/FPS/DF-NDF 보존, 가사 싱크/미리보기/번인 및 장시간 파일 성능은 미검증이다.
  - 과거 .bga.json에는 당시 보컬 민감도/최소 유지 박 수/BPM 분석 구간이 저장되지 않았으므로, 사후 재계산은 문서에 명시한 기본값을 사용한다. 이 경우 자동 보컬 판정 및 음악 시작 감지 실패 시 fallback 기준이 이전 결과와 달라질 수 있다. 사용자가 저장된 프로젝트를 처음 수정할 때 확인해야 하는 호환성 한계다.
  - 분석 중 원본 미디어가 바뀌었는지 해시로 대조하는 기능은 이번 범위에 추가하지 않았다. 원본 경로의 미디어가 교체된 상태에서 사용자가 수정을 실행하면 현재 경로의 파일을 다시 분석할 수 있으므로, 파일 변경 경고/해시 대조는 후속 안전 개선 항목이다.
- 주요 GitHub 커밋:
  - 작업 시작 기록: 3cf38826f5b9999b4ef2fc39f0b85a3d9c7e2b7b
  - 설계 보정: 초기 검토에는 수동 판정을 시간상 가장 가까운 박에 매핑하는 안을 적었으나, 첫 박 위상 자체를 변경하는 작업에서 절대 시간 근접 매핑은 박 번호 의미를 바꿀 수 있어 최종 구현은 현재 첫 박 기준의 동일한 박 번호를 기준으로 보존하도록 바꿨다.
  - analyzer 재계산/설정 저장: a8de07f31f1ff2ae4705bafcffc0e0a8cdbf1387; 수동 판정 매핑 보완: 49c31ef4cd11ce0900190d0e7cb85451331068ab, a5a1f842f6fe1f30d6fa10d9de7acba4393c305a; 프로젝트 설정 검증: 91d8feb375bf58a6b266010c148f674db22cdd6b
  - GUI 입력/worker/설정 보존/문구: c6928c4b2bf80b135bcc4cca6f120866838bc798, 614f45413521fc13ddc43072b980d19b03048b61, d7f338f77eb3818cfbd782399ebbdbf38254fad4, 8e691731c439da88558f57a3bb5e3201dc216001; staging/rollback: 523e1f472bfd17493b3a43e9bf3b72b29c340c2c; 재계산 중 창 닫기 방지: 9c717232e0ed20843e349b0826992df4640bea26; 분석/번인과 중복 실행 차단: 3a62fb57fc2dce51a7972082c33b696ae22e0950
  - 테스트: 94c687ce68ea590b0e501ba36d464293e6661c8d, 9cf7e232f67df9d5329723b2b4bb8840b241c2d9
  - PROJECT_SPEC: 67e870e6bde733bd3dc0ccb175d31e8271cd7f9d, e1241504081df90198078ed95e92f7392ffedecd, a7f76678b34c803253f0299070869e63696a5ea0
  - PROJECT_STATUS: d7c18d20c23e69c18d0153d64145f3bbe7a449be, 69efa95d25f7c02247c01a45f8ce31ada5464631
  - README: fde24e1f5955ec624cb86c7354a06f420538be42, 83983314be3a95f602f5f2d9b32efb31dc7523c9, 24c5a1399784addb340b012ff48dbc853534e96b; version: 9eb8fbeb057b3551ef8802d97bdc90b6a617e9e6
  - 초기 작업 단위 아카이브: 52dc4070c5d9a84eb2cbb7e25a525585fe372ac9; 현재 WORK_LOG 정리: d9e02944230563a0a0ab167a3b29963ed660df1c; 완료 기록/레거시 한계 보충: d01d31745f31a6265c681e7d5f7ca5617b15ed61, 4f7a4bc1000b11405f05f501a217c8b276602ab0, 22da4744dccebdadf426fb02aeb337e78b5d985b
- 다음 검증 단계: (1) Python 3.13에서 새 테스트와 저장소 전체 테스트 실행, (2) 과거 .bga.json 로드 후 사후 수정 및 새 필드 저장/복원, (3) 첫 박을 앞/뒤/0초 근처로 수정해 번호/박 간격/배열 길이 확인, (4) 수동 보컬 판정이 같은 박 번호에 유지되는지 확인, (5) 실제 영상의 임베디드 TC/FPS와 SRT/미리보기/번인 싱크를 확인한다. 원본 파일 변경 감지/확인 절차는 별도 후속 개선으로 남긴다.


## 2026-12-05 | 사용자 피드백 반영: 첫 박 수정 흐름 단순화 및 이전 후보 표시 범위 보완

- 사용자 지적: 별도 타임코드 입력 버튼은 원래 목적보다 사용 절차를 복잡하게 만들었다. 필요한 기능은 자동 첫 박 이전 박을 검수 표에 표시하고, 그중 실제 첫 박을 선택해 기존 방식으로 재지정하는 것이다.
- 재확인한 기존 설계: `set_selected_as_first_beat()`는 선택 행의 시간값/박 데이터/보컬 판정을 그대로 유지하고 `first_beat_index`만 이동한다. 따라서 BPM이나 자동 검출 원본값을 재분석하거나 변경할 필요가 없다.
- 원인/보완: 이전 후보 생성은 자동 첫 박과 음악 시작/분석 구간 경계 사이의 제한된 범위만 생성했다. 이를 미디어 시작 0초까지의 BPM 위상 후보로 확장한다. 이 값은 개별 음향 검출 결과가 아니며 무음 구간에도 후보가 나타날 수 있음을 명세/README에 명시한다.
- 코드 변경: 검수 화면의 '현재 첫 박 타임코드 직접 수정' 버튼, 관련 입력/백그라운드 재계산 UI 및 전용 worker를 제거했다. 기존 '선택한 박을 첫 박(1박)으로 지정' 기능을 유일한 사후 첫 박 변경 흐름으로 유지한다. 분석기는 자동 첫 박 이전의 위상 후보를 미디어 0초까지 생성한다.
- 데이터 영향: 기존 BPM/raw BPM, 자동 검출 첫 박, beat_times의 기존 양의 박, 박별 보컬 판정 및 영상 TC 메타데이터를 재분석/덮어쓰지 않는다. 이전 후보는 동일 BPM 위상으로 앞쪽에 추가된다. 사용자가 행을 선택하면 기존 동작대로 번호 기준만 변경한다.
- 검증: GitHub 소스/문서 정적 확인 예정. 자동 테스트, Python 구문 검사, Windows GUI 및 실제 미디어 검증은 이 작업 환경에서 실행하지 않았으며 미검증으로 기록한다.
