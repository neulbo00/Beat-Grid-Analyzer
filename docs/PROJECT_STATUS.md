# 프로젝트 현재 상태 (PROJECT STATUS)

기준일: 2026-12-12
기준 브랜치: GitHub 기본 브랜치 main  
목적: 새 대화/작업에서 전체 이력을 다시 읽지 않고 현재 상태와 다음 검증을 빠르게 파악하기 위한 요약이다.

> 이 문서는 상태 스냅샷이며 제품 요구사항의 원본이 아니다. 원칙은 [PROJECT_CHARTER.md](PROJECT_CHARTER.md), 현행 동작/요구사항은 [PROJECT_SPEC.md](PROJECT_SPEC.md), 작업 절차는 [AI_WORK_PROTOCOL.md](AI_WORK_PROTOCOL.md)를 따른다. 상세 과거 이력은 [WORK_LOG 아카이브](archive/WORK_LOG_2026-12-02_to_2026-12-05.md)에 보존되어 있다.

## 1. 프로젝트 목표

Windows 데스크톱 분석기에서 음원/영상의 BPM과 실제 박 시점을 계산하고, 첫 박 및 박별 보컬 판정을 사람이 검수·수정한 뒤 가사 싱크, 미리보기, 최종 MP4 번인까지 완료한다.

## 2. 현재 구현 상태

### 2026-12-12 | beta.40 파형 오류 진단 및 창 크기 고정
- 파형 FFmpeg 실패 시 종료 코드를 부호 변환하고 stderr 마지막 진단 행을 표시하도록 개선했다. 전체 명령줄은 사용자 로그에 노출하지 않는다.
- 툴바 토글로 분석기 현재 크기를 고정/해제하고 사용자 설정에 저장한다.
- 오류 형식 테스트 코드를 추가했다. 자동 테스트와 Windows GUI 실기동은 미실행/미검증이다.

### 2026-12-11 | beta.39 오디오 볼륨 창
- 두 영상 재생 창(별도 미리보기, 가사 편집)에 `오디오 볼륨` 버튼과 비모달 0~100% 슬라이더 창을 추가했다. 슬라이더는 각 창에 연결된 QAudioOutput 음량을 즉시 조절한다.
- 매핑 함수 단위 테스트를 추가했다. 자동 테스트 실행 및 Windows GUI 실기동은 미검증이다.

아래 상태는 2026-12-11 시점의 PROJECT_SPEC 및 WORK_LOG에 기록된 구현 상태를 요약한 것이다. 이번 문서 정리 작업에서 제품 코드를 다시 실행한 결과가 아니다.

### 구현되어 있다고 기록된 기능

- Windows용 PySide6 GUI, WAV/일반 오디오 및 영상 오디오 추출 분석, 다중 파일 처리
- librosa 기반 BPM 분석, raw/final BPM 별도 보존, BPM 수동 지정
- 음악 시작 감지와 첫 박 추정 분리, 수동 Offset 우선, 첫 박 이전 박 후보의 음수/0 번호 보존
- ACF 및 다중 주파수 대역/박 위계 보조 진단. 운영 BPM/beat grid를 자동 변경하지 않는 shadow 경로
- 정답 평가 CLI: accepted BPM, raw/final BPM, beat timestamp 및 선택적 downbeat 평가
- 파형 sidecar cache 및 메인 검수 패널, 기존 박자선 표시와 검수표 선택 연동. beta.29에서 유효한 캐시를 미리보기 하단 재생 위치 바에 읽기 전용으로 겹쳐 표시. beta.36에서 메인 파형 세로 진폭 배율 조정/초기화 추가
- 사용자별 QSettings 환경 설정 자동 저장/복원 및 창/분할 UI 상태 저장. 프로젝트별 출력 설정과 사용자 기본값을 분리
- 분석 프로젝트 저장/복원, 여러 프로젝트 로드, 수동 판정 및 첫 박 재지정 후 재출력
- 가사 TXT 편집, 줄별 싱크 JSON/SRT, JSON에서 가사·싱크 직접 복원/가져오기, 영상 미리보기, 가사/박자 동시 번인
- 복수 파일 번인 진행 창의 실제 FFmpeg 프로세스 일시정지/재개 및 안전 중단(완료 출력 보존, 현재 partial 정리, 대기 작업 skip)
- FFmpeg 기반 최종 MP4 출력 및 별도 BURN 출력 경로
- Windows 무콘솔 실행 진입점(VBS), pythonw GUI 실행, LocalAppData 실행/응용 로그 및 GUI 분석/번인 로그와 Python/스레드/Qt 예외 기록 코드 추가. GitHub 소스 확인 상태이며 Windows 실기동은 미검증
- 분석/번인 중 실행되는 FFmpeg/FFprobe 자식 프로세스에도 Windows `CREATE_NO_WINDOW` 적용 코드 추가. 정적 코드 확인 상태이며 Windows에서 실제 콘솔 깜박임이 해소되는지는 사용자 재실행 확인 전까지 미검증

- 2026-12-05 beta.31: 최소 유지 박 수를 4로 잘못 변경한 상태였으며, beta.32에서 기존 2로 복원한다. beta.31 당시 추가한 번인 진행 창 viewport/목록 항목 테마 보강은 유지한다.

### 아직 구현 전 또는 후속으로 기록된 항목

- 보컬/반주 판정의 현재 휴리스틱을 대체할 Singing Voice Detection 엔진
- 독립 실행형 EXE 패키징
- tempo map/가변 템포를 위한 별도 모델과 검증 체계
- reference annotation을 충분히 축적한 뒤 수행할 음악적 metrical-level 자동 추천/선택은 아직 확정 기능이 아니다.
- DOCX 가사집→XLSX 가사 카드 변환 및 오디오 기반 음악 구조 구간 후보 분석은 docs/LYRIC_DOCUMENT_AUTOMATION_REVIEW.md에 설계/외부 도구 비교와 음악 구성 용어집만 기록했으며, 제품 기능은 미구현이다. Beat/Bar/Phrase/Section/Form의 시간·구조 단위와 Verse/Pre-chorus/Chorus/Bridge 등 곡 구성 역할을 구분하고, RAP·보컬 태그·공연 큐를 별도 분류하도록 정리했다. 사용자가 해당 가사지의 S.B를 사비(일본어 サビ)로 확인했다. 이 문맥에서는 Chorus/후렴으로 정규화하되 Hook·Refrain·Bridge와 구분하며, S.B 자체가 업계 공통 표준 약어라는 뜻은 아니다. 제작사·레이블·프로그램·양식별 별칭 사전(profile)을 공통 표준 개념과 분리해 관리하는 설계를 검토 문서에 추가했다. 사용자 정의 사전 편집/가져오기/내보내기 및 문서별 매핑 기능은 미구현이며, 실제 양식 샘플 확보 후 스키마를 확정한다. TrackSense(djay Pro 6), Soundverse Section Analysis, Audial Segmentation의 공식 기능과 Sonic Visualiser/Vamp Segmentino의 구조 분석 접근을 확인했다. 이는 기능 소개/기술 설명 확인이며, 한국어 아이돌·공연 음원에서의 정확도 비교나 외부 서비스 실행은 미검증이다. 후속 단계는 동일 음원의 사람 기준 정답을 만든 뒤 접근 가능한 외부 도구와 자체 후보를 비교하는 것이다. 음악 섹션 라벨은 자동 확정하지 않고 사용자 검수를 전제로 한다. 기존 별도 프로젝트 hangul2kata의 순수 JavaScript 변환 코어 재사용 방식도 Python GUI/배포 구조와 Node 런타임 의존성을 확인하기 전까지 미결정이다.

- 2026-12-05: 가사 편집 창과 별도 미리보기 창에 공통 영상 재생 단축키(Space, ←/→ 1초, Shift+←/→ 0.5초)를 적용했다. 공통 helper와 경계/수정자 단위 테스트 코드를 추가했다. GitHub 소스 정적 확인 상태이며 테스트 실행 및 Windows Qt GUI/실제 영상 재생은 미검증이다. I/O는 가사 편집 창 전용으로 유지하고 가사 원문/시간 입력 위젯은 필터 대상에서 제외한다.

- 2026-12-05: 분석 설정의 DF/NDF 판별 불가 시 기본 대체값을 DF로 변경했다. 명시적인 메타데이터 구분자(DF `;`, NDF `:`)가 있으면 이를 우선하며, 불명확한 경우에만 DF fallback을 적용한다. GUI 및 analyzer 기본값/회귀 테스트 코드 반영 상태다. 실제 영상 컨테이너별 메타데이터 판독과 Windows GUI는 미검증이다.

- 2026-12-05 beta.30: 복수 파일 번인 진행 창에 다크 테마와 고대비 텍스트/진행률 스타일을 명시했다. 소스/테스트/문서 정적 반영 상태이며 Windows Qt GUI 실기동은 미검증이다.

- 2026-12-05 beta.33: `min_run`은 내부 고정값 2박으로 유지하고 분석기 기본설정 화면에서 숨긴다. 표시 단위 설정은 `묶음당 원본 박 수`로 노출하며 기본 4박, 선택 2/4박이다. 분석 TXT의 수량/범례도 '묶음'으로 통일한다. TXT/SRT/미리보기/가사 편집/최종 번인은 같은 묶음 크기를 사용하며 CSV/검수표는 원본 1박 데이터를 유지한다. 소스 정적 반영 상태이며 자동 테스트/Windows GUI/실제 미디어는 별도 검증이 필요하다.

- 2026-12-05 beta.34: 가사 편집 창의 Copy / Select All 컨텍스트 메뉴에 항목 기본 배경/글자색, 선택/비활성 상태 및 구분선 스타일을 명시했다. GitHub 소스/테스트 정적 확인 상태이며 Windows Qt 실기동은 미검증이다.
- 2026-12-05 beta.35: 가사 싱크 JSON의 lines fallback 및 파일 직접 가져오기, 미디어 경로 경고, TXT/JSON 행 불일치 시 싱크 자동 적용 방지 추가. 번인 진행 창에 psutil 기반 FFmpeg 일시정지/재개 및 현재/대기 작업 중단 추가. 코드/테스트/문서 반영 상태이며 자동 테스트 실행, Windows GUI, 실제 FFmpeg 제어 및 MP4 출력은 미검증이다.

- beta.37: 메인 검수 파형의 좌우 이동 조작을 보완했다. 하단 스크롤바는 표시 구간 비율에 맞는 손잡이 크기/범위를 사용하고, 파형 캔버스 드래그 및 Shift+휠/수평 휠 이동을 추가했다. 클릭은 기존 박 선택 동작을 유지한다. 코드/테스트 정적 반영 상태이며 Qt 이벤트 테스트와 Windows GUI 실기동은 별도 검증이 필요하다.

- beta.36: QSettings 사용자별 환경 설정(분석 기본값/한 줄 표시/묶음/TC/SRT/파형 진폭) 저장/복원, 프로젝트 설정 분리 및 창/분할 상태 저장. 테스트 코드 추가 및 GitHub 정적 확인 필요. Windows 저장소/Qt GUI 실기동은 미검증.

## 3. 현재 미검증 및 주의 사항

- beta.32: 스무딩 기본값 복원 및 4박 표시 그룹 분리. 테스트 코드는 추가했으나 Python 자동 테스트 실행, Windows Qt GUI, 실제 음원/영상 출력은 미검증이다. 기존 분석 프로젝트의 저장된 판정 배열은 재분석 전까지 기존 값 그대로 유지된다.

- 2026-12-05 첫 박 사후 시간 수정 기능: GitHub 코드/문서 반영은 확인했으나 Python 자동 테스트 실행, 프로젝트 JSON 왕복, 실제 음원 재분석, Windows GUI 백그라운드 작업 및 TXT/SRT/CSV/미리보기/번인 회귀는 아직 미검증이다.

- 2026-12-05 사용자 보고: `run_windows.vbs` 실행 시 Windows Script Host 800A0409(Unterminated string constant) 컴파일 오류가 발생했다. VBS를 ASCII 전용 짧은 문장으로 재작성하고 정적 회귀 테스트를 추가했다. GitHub 소스 정적 확인은 가능하지만 Windows Script Host 실제 컴파일/실행은 아직 미검증이다.

- Python 3.13 환경의 저장소 전체 테스트를 이번 작업에서 실행하지 않았다. beta.35 가사 복원/번인 제어 회귀 테스트도 코드 추가 상태이며 실제 실행은 미검증이다. 이번 시작 로깅의 제한된 단위 테스트/정적 검사는 별도 실행 기록을 참조한다.
- Windows에서 run_windows.bat, GUI, FFmpeg 미리보기/번인 전체 경로의 현재 상태를 이번 작업에서 재실행하지 않았다.
- 파형 패널의 Windows GUI 실기동, 세로 진폭 조정/초기화, 1시간급 미디어 성능 및 캐시 복구 동작은 사용자 환경 검증이 필요하다.
- beta.36 사용자 환경 설정의 Windows QSettings 실제 저장/복원, 손상/범위 오류 fallback, 프로젝트 여러 개 선택 시 사용자 기본값 비오염, 창/분할 상태 복원은 실기동 검증이 필요하다.
- beta.29 미리보기 파형 탐색 바: GitHub 코드/문서 및 매핑 단위 테스트 코드 정적 반영 확인. 테스트 실행, Windows Qt 실기동, 실제 영상에서 캐시 로드/재생/드래그 탐색과 고해상도·장시간 미디어 성능은 아직 미검증이다.
- M01/M05 실제 미디어 정렬/BPM 비교 수치는 과거 WORK_LOG에 기록된 측정이다. 이번 작업에서 원본 파일을 재측정하지 않았으므로 독립 재현 완료로 취급하지 않는다.
- 실제 사용자 reference set을 이용한 raw/final BPM 및 beat-time 정확도 평가는 정답 annotation 축적이 필요하다.
- 저장소의 테스트 코드 존재는 테스트 통과를 의미하지 않는다. 각 작업 완료 기록에서 실제 실행 결과를 확인한다.

## 4. 다음 검증 순서

1. Python 3.13 64-bit 환경에서 전체 자동 테스트를 실행하고 실패를 분류한다.
2. Windows에서 run_windows.vbs로 콘솔 없는 실행과 로그 생성을 확인하고, 필요하면 run_windows.bat 직접 실행으로 준비 단계 오류를 진단한다. GUI 분석/저장/불러오기/첫 박 재지정/내보내기도 확인한다.
3. 사용자 미디어로 파형 GUI, 장시간 파일 처리, 미리보기 및 최종 번인 결과를 확인한다.
4. 사람이 검수한 reference annotation을 축적하고 raw/final BPM, beat timestamp, 필요 시 downbeat를 평가한다.
5. 실제 정답 평가 결과가 누적되기 전에는 fold 정책 또는 운영 BPM 엔진을 임의 변경하지 않는다.
6. 가사지 자동화는 표준 데이터 모델과 DOCX 구조 추출기부터 검증하고, 이후 XLSX 템플릿 출력 및 음악 구간 경계 후보 분석을 별도 단계로 진행한다. 기존 .bga.json/시간축/수동 편집 결과는 유지한다.

## 5. 핵심 문서 빠른 이동

- [프로젝트 절대 기준](PROJECT_CHARTER.md)
- [현행 제품 요구사항](PROJECT_SPEC.md)
- [AI 작업 절차](AI_WORK_PROTOCOL.md)
- [현재 작업 일지](WORK_LOG.md)
- [전체 과거 작업 일지](archive/WORK_LOG_2026-12-02_to_2026-12-05.md)
- [BPM 정답 데이터 및 평가 도구](BPM_GROUND_TRUTH_EVALUATION.md)
- [BPM 검증 설계/구현 이력](BPM_VALIDATION_REVIEW.md)
- [파형 검수 설계](WAVEFORM_DESIGN_REVIEW.md)
- [보컬 판정 개선 설계](VOCAL_DETECTION_REVIEW.md)
- [가사지 문서 자동화 및 음악 구조 분석 검토](LYRIC_DOCUMENT_AUTOMATION_REVIEW.md)


- 첫 박 검수 보완: 자동 첫 박 이전의 BPM 위상 후보를 미디어 0초까지 검수 표/파형에 표시하고, 기존 행 선택 방식으로 첫 박을 재지정한다. 후보는 음향 개별 검출값이 아니며 무음 구간 후보가 포함될 수 있다. 별도 시간 입력 버튼은 제거했다.

## 2026-12-07 | 신규 확장 설계: 자동 검수 데이터 및 라이브 전체 분석

- 상태: 설계 문서 작성 및 GitHub 반영 완료. 신규 기능 코드는 아직 구현되지 않았다.
- 사전 확인: docs/PROJECT_CHARTER.md, docs/PROJECT_SPEC.md, docs/PROJECT_STATUS.md, docs/WORK_LOG.md, docs/AI_WORK_PROTOCOL.md, beatgrid/analyzer.py, beatgrid/gui.py, beatgrid/bpm_evaluation.py, 관련 평가 테스트와 저장소 트리를 확인했다.
- 현재 확인:
  - Analysis와 .bga.json에는 raw_bpm/bpm, music_start, detected_first_beat, first_beat_index, beat_times, 자동/최종 보컬 판정이 저장된다.
  - 현재 저장값으로 자동 감지 첫 박과 최종 선택 첫 박의 차이를 일부 비교할 수 있지만, 첫 박을 여러 번 바꾼 순서와 각 변경 이벤트는 별도 이력으로 보존되지 않는다.
  - 기존 bpm_evaluation.py는 BPM, beat timestamp, downbeat timestamp 평가의 기반을 제공한다.
  - 현재 오디오 로딩은 전체 파일 메모리 로딩 경로를 사용하므로 3시간 라이브 입력은 청크 처리 기반 없이 직접 확장하지 않는다.
  - 음악 시작점 감지는 존재하지만 라이브 전체의 다중 음악 구간/곡 경계 목록과 곡 내부 tempo map은 구현되어 있지 않다.
- 설계 원칙:
  - 사용자는 평소처럼 분석·검수·저장하며 별도 정답 파일 작성이나 매번 파일 전달을 하지 않는다.
  - 자동 검수 데이터는 로컬에만 저장하고 원본 오디오/영상은 자동 업로드하지 않는다.
  - 최초 자동 결과, 최종 수정 결과, 중간 수정 이벤트를 분리 보존한다.
  - 음악/비음악 경계와 곡/세트 경계, 곡 내부 템포 변화는 서로 다른 분석 계층으로 취급한다.
  - 라이브 세션 프로젝트를 기존 단일 곡 .bga.json과 분리하고 원본 미디어 상대 시간축을 유지한다.
  - 새 분석은 우선 shadow 후보로 제공하고 기존 운영 BPM/beat grid 및 수동 결정을 자동 변경하지 않는다.
- 단계 계획: A 자동 검수 데이터 보존 → B 자동 평가 → C 청크 기반 장시간 처리 → D 음악 구간/곡 경계 후보 탐지 → E tempo map → F 파라미터 자동 튜닝 및 데이터가 충분할 경우 ML 모델 검토.
- 신규 설계 문서: docs/LIVE_AUDIO_AND_LEARNING_DESIGN.md.
- 검증 상태: 이번 단계는 GitHub 소스 정적 확인 및 설계 문서 작성만 수행했다. 자동 테스트, 3시간 파일 처리, 음악 구간 탐지, Windows GUI는 아직 실행/구현하지 않았으므로 미검증/미구현이다.
- 다음 구현 우선순위: 기존 프로젝트 저장과 첫 박 재지정/보컬 수정 경로에 자동 검수 이벤트를 추가하되, 저장 실패가 기존 프로젝트 저장을 방해하지 않도록 독립 로컬 저장소와 하위 호환 테스트부터 구현한다.


## 2026-12-07 | beta.38 자동 검수 이벤트 수집 1차 구현

- 코드 반영: beatgrid/review_dataset.py 신규. 사용자별 LocalAppData의 review_dataset.jsonl에 첫 박 재지정 및 박별 보컬 판정 변경 이벤트를 JSONL로 자동 기록한다.
- GUI 연동: 첫 박 재지정 시 이전/새 인덱스와 시각, 자동 감지 기준을 기록한다. 수동 보컬 판정 저장 시 변경된 박만 기록한다. 데이터셋 기록 오류는 경고 로그로 격리하고 기존 편집/출력 흐름을 계속한다.
- 개인정보 최소화: 원본 경로/파일명/미디어 내용은 기록하지 않는다. source_key는 로컬 경로+파일 메타데이터 해시이며 콘텐츠 해시가 아니므로 파일 이동/복사 시 동일 파일을 확정 식별하지 못한다.
- 테스트 코드: tests/test_review_dataset.py 추가. 실행 여부: 미실행. Python 3.13 전체 테스트 및 Windows GUI 실기동도 미검증.
- 범위 제한: 현재는 correction event 수집 기반만 반영. 자동 reference 승격/평가 연결/관리 UI/라이브 전체 파일 청크 분석/음악 구간 탐지/tempo map은 미구현.

- beta.38 최종 코드/테스트/문서 커밋은 WORK_LOG의 2026-12-07 완료 기록에 파일별 SHA로 기록했다. 이번 재조회 시점의 main HEAD: 1557787f7aeca6a601ebee1defc6b6143f6764c3.


## 2026-12-07 | FFmpeg/FFprobe 경로 자동 탐색 개선

- 회사 PC에서 FFmpeg/FFprobe가 PATH에 없지만 OneDrive/Documents/MediaConverter의 버전 폴더 안에 존재하고 양쪽 실행 파일이 정상 실행됨을 사용자 PowerShell 결과로 확인했다.
- 기존 구현은 analyzer.py와 subtitle_burner.py에서 `shutil.which`만 사용해 PATH 외부 설치본을 찾지 못했다.
- 공통 resolver `beatgrid/ffmpeg_utils.py`를 추가했다. 명시 경로 환경 변수, PATH, 제한된 일반 설치 위치 및 OneDrive/Documents/MediaConverter의 버전 폴더 순으로 찾는다.
- AAC/영상 오디오 추출, 영상 FFprobe 메타데이터 판독, 최종 MP4 번인에서 공통 resolver를 사용한다.
- 테스트 코드 추가: 환경 변수의 파일/폴더 지정, PATH 우선, OneDrive 버전 폴더, 미발견, 미지원 실행 파일명을 다룬다.
- 코드/테스트/문서의 GitHub 반영은 완료했으나 테스트 실행 및 Windows 실기동은 아직 하지 않았다. 사용자 PC의 실제 DAY2_M04_RUDE.mp4 분석과 번인 연동은 미검증이다.
