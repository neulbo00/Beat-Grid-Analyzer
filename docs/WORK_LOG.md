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
