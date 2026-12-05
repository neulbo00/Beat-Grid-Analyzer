# 가사지 문서 자동화 및 음악 구조 분석 실현 가능성 검토

- 검토일: 2026-12-05
- 상태: 타당성 검토 완료, 제품 기능 미구현
- 입력: 사용자 제공 DOCX 가사집 및 XLSX 가사 카드, GitHub main의 현행 문서/소스
- 범위: DOCX→XLSX 변환, 음악 구간 후보 분석, 기존 비트/가사 기능과의 통합

## 1. 결론

Beat Grid Analyzer를 장기적으로 **음악 분석 + 가사지 데이터 변환/편집 + 박자·가사 싱크 + 최종 영상 번인**을 연결하는 Windows 제작 도구로 발전시키는 것은 기술적으로 가능하다.

다만 자동화의 신뢰도를 위해 역할을 분리해야 한다.

| 기능 | 가능성 | 주의점 |
|---|---|---|
| DOCX 구조 추출 | 높음 | 문단만이 아니라 표/셀/순서/병합 구조를 읽어야 함 |
| DOCX→XLSX 변환 | 높음 | 원본 레이아웃의 병합/이미지/행 높이/열 너비를 별도 재현해야 함 |
| 음악 구간 경계 후보 검출 | 중간~높음 | 편곡 변화가 작거나 자연스럽게 연결된 곳은 경계가 모호 |
| VERSE/CHORUS/BRIDGE 등 의미 라벨 확정 | 제한적 | 파형만으로 섹션의 음악적 역할을 확정할 수 없음 |
| 가사/구간/박자 연결 | 높음 | 실제 발음과 공연 회차별 편곡 검수가 필요 |

권장 원칙은 **오디오가 후보를 제안하고 사람이 확정하며, 확정 데이터로 DOCX/XLSX/SRT/영상 등을 출력**하는 구조다.

## 2. 첨부 파일에서 확인한 구조

### DOCX

제공된 DOCX는 23페이지이며, python-docx 기준 문단 828개와 표 75개로 구성된다.

내용에는 곡 제목, INTRO/V1/V2/PRE/S.B/BRG/RAP/OUTRO 등의 섹션, 멤버별 파트, 한국어/일본어/발음 표기, 박자 칸, DANCE/F/X/NOTE, 멤버 IN/OUT, 대사, 에어샷, 필름 소리, 다음 곡 연결 메모가 함께 들어 있다.

2~3페이지 Role Model/TROUBLE에는 V1, PRE, S.B, V2, BRG, RAP와 멤버별 가사가 보인다. 1페이지 INTRO 표는 멤버 등장 순서, IN/OUT, 3/4 박자, 대사 후 퇴장 등의 공연 큐를 담고 있다.

따라서 문단 텍스트만 추출하면 표 안의 박자/진행 정보가 빠질 수 있다. 문단과 표를 문서 순서대로 함께 읽는 추출기가 필요하다.

### XLSX

제공된 XLSX는 15개 시트(M00, M01, M02, M03, M04-1, M04-2, M04-3, M05~M10, M0111, M12)다.

- 각 시트에 병합 셀이 9개씩 있다.
- 대부분 시트에는 이미지 3개, M01에는 이미지 16개가 포함된다.
- 셀에는 곡명, 섹션, 멤버, 가사, 반복/박자 배치용 텍스트가 서로 다른 열에 놓여 있다.
- 확인한 범위에서 수식보다 셀 위치, 서식, 병합 및 이미지에 대한 레이아웃 의존성이 크다.

즉, XLSX는 단순한 가사 표가 아니라 공연 제작용 레이아웃 문서다. DOCX의 텍스트를 셀에 붙이는 것만으로는 같은 결과를 만들 수 없다. 두 파일의 곡/시트/페이지가 1:1로 대응한다고 가정해서도 안 된다.

## 3. 음악 구간 분석의 가능 범위

파형은 진폭 변화이지 섹션의 의미가 아니다. 큰 peak가 후렴이라는 뜻도 아니고, 에너지가 낮아졌다고 브리지라는 뜻도 아니다.

자동 분석에서 활용할 수 있는 근거는 다음과 같다.

1. 에너지/다이내믹 변화(RMS, peak, 대역별 에너지): 조용한 구간, 강한 구간, 드롭/브레이크 후보
2. 음색/주파수 분포 변화(스펙트럼, MFCC, chroma 등): 악기 편성/화성/질감 변화
3. 온셋/리듬 밀도 변화: 타격음과 리듬 활동이 늘거나 줄어드는 지점
4. 반복 구조/자기유사도: 앞에서 나온 유사 구간의 재등장, 후렴 반복 후보
5. 구간 경계 novelty: 앞뒤 구간의 특징 변화량으로 경계 후보 추출

이 근거를 조합하면 '음악 구성이 바뀌는 지점', '앞 구간과 유사한 반복 구간'을 찾을 수 있다. 그러나 INTRO, VERSE, PRE-CHORUS, CHORUS, BRIDGE, RAP, OUTRO는 곡 안에서 맡는 역할이므로 오디오만으로 항상 정확히 구분할 수 없다. 같은 후렴도 매번 편곡이 달라질 수 있고, 브리지와 2절의 질감이 비슷할 수도 있다.

첫 구현은 의미 라벨 자동 확정이 아니라 다음을 제시해야 한다.

- 구간 경계 후보 시각
- 반복되는 다른 구간과의 유사도
- 에너지/리듬/음색 변화 요약
- 제한적인 추천 라벨(반복 후렴 후보, 전환/브레이크 후보, 미분류)
- 근거 수준과 사용자 검수 상태

공연 음원에는 관객 함성/박수/멘트, 필름 소리, 댄스 브레이크, 무음 없는 곡 연결, 회차별 편곡 차이가 있다. 따라서 **Music Section**과 **Performance Cue**(멤버 IN/OUT, 대사, 에어샷, 필름 소리, 곡 연결)는 별도 종류로 관리해야 한다.

## 4. DOCX→XLSX 권장 파이프라인

1. DOCX의 문단/표/셀 순서와 지원 가능한 이미지 정보를 추출한다.
2. 곡 제목, 섹션, 멤버, 가사, 박자 칸, 공연 큐를 파싱한다.
3. 문서 형식과 독립적인 내부 표준 데이터 모델을 만든다.
4. 추출 실패/중복/곡 매칭 실패/원본 위치를 검수 목록으로 표시한다.
5. XLSX 템플릿에 시트, 셀, 병합, 행 높이/열 너비, 서식, 필요한 이미지를 배치한다.
6. 곡 수, 섹션 수, 가사 행 수, 멤버 파트, 박자 배치, 메모를 전후 대조한다.
7. 미리보기와 사용자 확인 후 새 파일로 저장한다.

원본 DOCX/XLSX는 읽기 전용으로 취급하고 덮어쓰지 않는다. 변환 중 지원하지 않는 도형/텍스트 상자/이미지/Excel 개체가 발견되면 조용히 버리지 말고 경고해야 한다. XLSX 저장 후 실제 Excel 또는 호환 프로그램에서 이미지/병합/행 높이/열 너비/인쇄 설정을 확인한다.

## 5. 표준 데이터 모델 초안

- **Project**: 공연/가사지 프로젝트 ID, 제목, 언어, 원본 파일 참조
- **Song**: 곡 ID, 곡명, 순서, 회차/버전
- **Section**: 곡 ID, 시작/종료(미디어 기준 초), 확정 라벨, 추천 라벨, 검수 상태
- **LyricLine**: 곡/섹션 ID, 원문, 언어/발음 종류, 멤버/ALL, 표시 순서, 시작/종료 싱크
- **BeatReference**: 기존 beat index/time 참조
- **Cue**: 멤버 IN/OUT, 대사, 에어샷, 필름 소리, 암전/곡 연결
- **SourceReference**: DOCX 페이지/표/행/셀 또는 XLSX 시트/셀 위치
- **ReviewState**: 자동 추출/자동 추천/사용자 확정/사용자 수정 상태

원문/번역/발음은 별도 필드로 보존한다. 회차별 편곡 차이도 원본 버전을 덮어쓰지 않고 구분한다.

## 6. 기존 분석기와 통합할 때의 불변 조건

현재 분석기는 BPM/raw BPM, Offset, beat_times, 첫 박 기준, 파형 sidecar, 가사 TXT/JSON/SRT, 미리보기 및 번인을 이미 갖고 있다. 새 기능은 이를 대체하지 않고 상위 데이터 층으로 추가한다.

- 섹션 시작/종료와 가사 싱크는 미디어 시작 기준 0초로 저장한다.
- BPM과 첫 박은 별개다. 섹션 시작을 첫 박으로 자동 재설정하지 않는다.
- 섹션 경계는 박자선에 맞지 않을 수 있으므로 자동 스냅하지 않는다.
- 기존 beat_times, 첫 박, Offset, 박별 사용자 판정은 읽기 전용 참조로 연결한다.
- 가사 싱크는 실제 발음의 시작/종료 기준을 유지한다.
- 구간 경계를 수정해도 기존 가사 시작/종료 시각을 자동 이동시키지 않는다.
- 첫 단계에서는 기존 .bga.json 스키마를 변경하지 않고 별도 sidecar JSON으로 저장한다. 예: *_구간구조.json, *_가사지프로젝트.json.
- 보조 분석 실패가 기존 BPM/박자/가사 편집/출력을 막지 않아야 한다.

GUI에서는 파형 위에 구간 경계 후보를 별도 마커/영역으로 표시한다. 기존 박자선과 다른 시각 기호를 사용하고, 구간 선택 시 추천 라벨과 근거를 보여준다. 사용자가 시작/끝과 라벨을 확정하도록 한다.

## 7. 권장 개발 순서

0. 표준 데이터 모델과 원본 위치 추적 규칙 확정
1. DOCX 구조 추출기: 문단/표 순서, 곡/섹션/멤버/가사/큐를 추출하고 JSON/CSV로 검수
2. XLSX 템플릿 변환기: 먼저 1곡만 변환하고 원본과 시각/데이터 대조
3. 파형 기반 구간 경계 후보: 기존 오디오를 재사용하는 별도 분석 모듈, BPM/첫 박/beat_times production 경로 비개입
4. 섹션 라벨 추천 및 수동 검수 UI: 미분류 허용, 사용자 확정
5. 가사지/싱크/번인 연동: 기존 시간축/출력 회귀 확인

## 8. 실패 위험 및 방지

| 위험 | 방지 |
|---|---|
| Word 표/Excel 병합 해석 오류 | 원본 위치 참조, 구조 검증, 전후 개수 대조 |
| 다국어/발음 표기 손실 | 원문/번역/발음 필드 분리, UTF-8 |
| 이미지/서식 손실 | 원본 보존, 별도 출력, Excel 실물 검수 |
| 경계 과다/누락 | 후보/확정 분리, 수동 수정 |
| 후렴/브리지 오인 | 추천만 제공, 미분류 허용, 사용자 확정 |
| 공연 멘트/관객 소음 오인 | Music Section과 Performance Cue 분리 |
| 회차별 편곡 덮어쓰기 | 곡 ID와 회차/버전 ID 분리 |
| 새 기능 오류가 기존 분석 중단 | 독립 모듈/sidecar, 실패 격리, 회귀 테스트 |

## 9. 미결정 항목

실제 구간 분석 모델/라이브러리, 라벨 정확도 목표, DOCX와 XLSX의 셀 좌표 매핑, 이미지의 의미/재사용 규칙, 최종 JSON 스키마, Excel 출력의 시각적 합격 기준은 이 한 세트만으로 확정하지 않는다. 다양한 곡/회차의 샘플과 변환 결과 검수가 필요하다.

## 10. 최종 권고

- 최종 목표를 '비트 분석기'에서 '음악 분석 기반 가사지 제작 자동화 도구'로 확장하는 것은 타당하다.
- 첫 구현은 음악 구조 AI보다 **DOCX/XLSX 공통 데이터 모델과 문서 구조 추출기**부터 시작한다. 제공 문서에는 이미 섹션/멤버/가사/박자 정보가 명시되어 있어 자동화의 출발점으로 적합하다.
- 음악 구조 분석은 파형 진폭만으로 라벨링하지 않고, 음향 특징과 반복 구조로 경계/반복 후보를 제안한다.
- 기존 BPM, 첫 박, 이전 박 음수/0, beat_times, 수동 수정, 가사 싱크, 번인 규칙은 그대로 유지한다.
- 모든 출력 형식은 하나의 표준 데이터 모델에서 생성하는 방향을 권장한다.

이번 작업은 타당성 검토다. 제품 코드, 기존 프로젝트 JSON, 원본 DOCX/XLSX는 변경하지 않았다. 실제 변환 품질과 음악 구간 분석 정확도는 아직 제품 테스트를 하지 않았으므로 미검증이다.


## 11. 기존 한글→가타카나 변환기 연계 검토 (2026-12-05)

사용자가 이미 별도 웹앱 https://neulbo00.github.io/hangul2kata/ 를 개발해 운영 중이며, 소스 저장소는 https://github.com/neulbo00/hangul2kata 이다. 해당 저장소 README와 AGENTS 및 소스 구조를 확인했다.

확인된 구현 특성:
- 한국어 문장을 일본어 가타카나 발음으로 표기하는 도구이며 번역기는 아니다.
- 브라우저 내 로컬 처리로 입력 문장을 외부 서버로 전송하지 않는 것을 목표/정책으로 명시한다.
- 비한글 문자는 원문을 보존한다.
- 변환 코어는 브라우저와 Node.js에서 함께 쓸 수 있는 순수 JavaScript 모듈(src/)로 분리되어 있다.
- 음운 처리(phonology.js)와 가타카나 매핑(converter.js)이 분리되어 있다.
- 사용자 사전은 브라우저 localStorage에 저장하고 JSON 내보내기/가져오기를 지원한다.
- Node 내장 테스트를 사용하며 README는 참조 사이트와 완전 일치가 아직 보장되지 않는 초기 구현 상태라고 명시한다.

통합 권고:
1. 가사지 표준 데이터 모델에 원문 lyric_text와 발음 katakana_text를 별도 필드로 둔다. 자동 재변환은 발음 필드에 사용자 수동 수정이 없는 경우에만 제안하고, 원문 변경 시에도 기존 발음/싱크를 무조건 덮어쓰지 않는다.
2. 현재 웹앱은 정적 GitHub Pages 사이트이므로 그 URL을 단순 호출하는 것만으로 데스크톱 분석기 내부의 안정적인 변환 API가 생기는 것은 아니다. 현재 공개된 README/구조에서 별도 HTTP API는 확인되지 않았다.
3. 기술적 재사용의 우선 후보는 웹 UI가 아니라 src/의 순수 JS 변환 코어다. 다만 Beat Grid Analyzer는 Python 데스크톱 앱이므로 Node 런타임 의존성을 새로 요구할지, JS 코어를 Python으로 이식할지, 앱 내부 WebView/브라우저 모듈로 사용할지는 앱의 실제 GUI/배포 구조와 Node 설치 보장 여부를 검토한 뒤 결정한다.
4. 초기에는 TXT/JSON 가져오기·내보내기로 데이터 교환을 검증할 수 있다. 이후 변환 코어의 재사용 경로를 선택한다.
5. hangul2kata 저장소의 별도 AGENTS.md는 Notion을 공식 결정/작업 기록 원천으로 지정하고 있으므로, 해당 저장소 자체를 수정하는 작업은 그 저장소의 Notion 지침을 먼저 확인해야 한다. 이번 검토에서는 hangul2kata 저장소를 읽기만 했고 수정하지 않았다.

검증 한계: GitHub Pages URL은 현재 웹 열람 도구에서 직접 렌더링되지 않아 UI 동작을 실시간 확인하지 못했다. GitHub 소스 README, AGENTS, package.json, src/ 및 tests/ 파일 목록을 확인했다. 이 프로젝트에서 hangul2kata 변환 코어를 실행하거나 통합 테스트한 것은 아니므로 실제 연계 가능성은 아키텍처 수준의 검토이며 미검증이다.


## 12. 외부 음악 구성 분석 도구 추가 검토 (2026-12-05)

### 12.1 확인한 외부 도구와 실제로 확인된 범위

| 도구 | 공식 자료에서 확인한 기능 | Beat Grid Analyzer에 참고할 점 | 확인하지 못한 점 |
|---|---|---|---|
| Algoriddim djay Pro 6 / TrackSense | 곡의 beat, bar, phrase, section을 구분하고 waveform에 intro/verse/chorus/buildup/drop 등을 색상 구간으로 표시한다. 섹션 기반 cue point와 phrase sync도 제공한다고 설명한다. Mac/Windows 지원을 안내한다. | 박자→마디→phrase→section의 계층 표현, 파형 위 섹션 표시, 섹션 시작점 cue 생성 UX의 참고 사례 | 분석 알고리즘의 상세 구현, 한국 아이돌/공연 음원별 정확도, 외부 데이터 내보내기/연동 계약은 공식 소개만으로 확인 불가 |
| Soundverse Section Analysis | 공식 기능 페이지는 곡의 intro/verse/chorus 등 섹션을 시작·종료 시각과 함께 매핑하고 tempo/beats도 제공한다고 설명한다. 별도 Audio Transcription/Audio to Prompt 기능도 안내한다. | 섹션 타임코드와 BPM/박자 결과를 한 분석 결과에서 함께 취급하는 출력 구조, 가사/전사 기능과의 후속 연결 가능성 | 실제 라벨 정확도, API의 안정성/요금/제한, 한국어 가창 및 공연 음원 적합성은 미검증 |
| Audial Song Segmentation | 공식 페이지/API 문서는 섹션별 start/end 초와 intro/verse/chorus 등의 type, 구간별 energy/loudness/danceability/tatum, tempo map을 안내한다. bass/beat/melody/vocal stem을 별도 분석 입력으로 제공할 수 있다고 설명한다. Python SDK와 API도 안내한다. | 섹션별 특징값과 tempo map을 함께 저장하는 데이터 모델, mix와 stem 분석 결과 비교, Python 연동 후보 | 구간 라벨의 실제 정밀도, stem이 성능을 얼마나 개선하는지, 사용자 음원에서의 처리시간/비용/보안 조건은 미검증 |
| Sonic Visualiser + Vamp Segmentino | Sonic Visualiser는 오디오 시각화/주석 및 Vamp feature extraction 플러그인을 지원한다. Segmentino는 beat-quantised chroma 및 여러 beat를 묶은 beat-shingle의 pairwise similarity를 활용하는 자동 음악 구조 segmentation 플러그인이라고 저장소에 설명되어 있다. | 자체 엔진의 반복 구조/유사 구간 분석 알고리즘을 연구하고, 후보 경계를 사람이 파형/스펙트로그램과 함께 검수하는 도구 | Segmentino가 VERSE/CHORUS 같은 의미 라벨을 항상 확정하는 것으로 볼 수 없음. 현재 Python GUI에 직접 포함할 수 있는지와 Windows 배포/라이선스 영향은 별도 조사 필요 |

공식 자료:
- TrackSense: https://www.algoriddim.com/tracksense 및 https://help.algoriddim.com/topic/using-djay/whats-new-djay-pro-6
- Soundverse: https://www.soundverse.ai/features
- Audial: https://www.audialmusic.ai/tools/segmentation 및 https://www.audialmusic.ai/resources/api-reference
- Sonic Visualiser: https://github.com/sonic-visualiser/sonic-visualiser
- Segmentino: https://github.com/c4dm/segmentino

### 12.2 용어와 분석 계층

외부 TrackSense 설명은 beat, bar, phrase, section을 서로 다른 단위로 구분한다. 따라서 제품 내부에서도 다음을 혼용하지 않는다.

- Beat: 기존 분석기가 계산하는 개별 박 시점
- Bar: 박자표와 마디 시작 기준을 바탕으로 묶은 마디 단위. 현재 beat grid만으로 downbeat/박자표가 확정되지 않은 경우 마디 번호를 확정값처럼 표시하지 않는다.
- Phrase: 반복/완결감을 갖는 음악적 구절 후보. 일반적인 4/8/16마디 규칙을 모든 곡에 강제하지 않는다.
- Section: INTRO, VERSE, PRE-CHORUS, CHORUS, BRIDGE, RAP, OUTRO 등 곡의 큰 구성 구간. 실제 곡에서는 명칭과 순서가 달라질 수 있다.

구간 분석의 출력은 적어도 start_seconds, end_seconds, candidate_label, confidence/evidence, related/repeated_section_id, review_state를 분리해 표현하는 것이 바람직하다. confidence는 검증된 통계적 확률이 아니라면 '확률'이라고 부르지 않고 점수/근거 수준으로 표시한다.

### 12.3 분석 접근별 역할과 한계

1. 경계/변화 탐지: RMS·대역 에너지·스펙트럼/MFCC·chroma·온셋/리듬 밀도 등의 변화로 전환 후보를 찾는다. 음량 peak 하나만으로 섹션을 결정하지 않는다.
2. 반복 구조 탐지: beat-synchronous chroma 또는 다른 음악 특징의 자기유사도/반복 패턴으로 다시 등장하는 구간 후보를 찾는다. 반복 구간을 찾았다는 사실만으로 해당 구간을 후렴이라고 확정하지 않는다.
3. 구간 특징 요약: energy/loudness/danceability/tatum 등 구간별 값을 함께 보관해 사용자가 판단할 근거를 제공한다. 이 값들도 라벨의 정답을 보장하지 않는다.
4. stem 보조 분석: 보컬/드럼/베이스 등 분리 신호를 추가 분석할 수 있지만, 분리 오류/누음/위상 및 계산 비용이 추가된다. 원본 mix 분석을 대체하지 않고 비교용 보조 입력으로 취급한다.
5. 의미 라벨 추천: 위 근거와 반복 관계를 종합해 제한적인 후보를 제안한다. 근거가 약하면 미분류를 허용하고, 최종 라벨은 사용자 검수로 확정한다.

### 12.4 기존 비트 분석 결과와 연결하는 원칙

- 구성 분석은 기존 비트 분석이 끝난 뒤 실행하는 독립 보조 단계로 설계한다. 비트 분석 전/중에 구성 분석이 실패해도 BPM 분석과 기존 결과 저장/출력을 막지 않는다.
- beat_times, raw/final BPM, Offset, 첫 박, 이전 박의 음수/0 번호 및 사용자 수정값은 읽기 전용 참조다. 구성 분석이 이를 수정하거나 재계산 결과로 덮어쓰지 않는다.
- Section의 시작/끝은 미디어 시작 기준 초 단위의 독립 시간값이다. 박/마디에 자동 스냅하지 않으며, 필요할 때 가장 가까운 beat/bar 참조를 별도 필드로 표시할 수 있다.
- Section 경계를 수정해도 가사 시작/종료 싱크는 이동하지 않는다. 가사-섹션 연결은 별도 관계로 저장한다.
- 첫 구현은 기존 .bga.json을 변경하지 않는 sidecar를 우선한다. 원본 mix/stem, 분석 모델/버전, 분석 설정, 후보/확정 상태를 추적할 수 있어야 한다.
- Music Section과 Performance Cue(멤버 IN/OUT, 대사, 에어샷, 필름 소리, 관객 함성/박수, 곡 연결)는 분리한다. 공연 큐를 곡의 음악 구조 라벨로 오인하지 않는다.

### 12.5 실제 음원 검증 계획

외부 제품의 홍보 문구만으로 정확도를 판단하지 않는다. 도입/자체 구현 전에 같은 음원 집합으로 다음 비교를 수행한다.

1. 사용자 가사지와 실제 공연/원곡 음원을 포함하되, 곡 버전·편곡·라이브 여부를 구분한 테스트 세트를 만든다.
2. 사람이 구간 시작/끝과 섹션 라벨을 검수한 reference annotation을 만든다. 애매한 경계는 단일 정답으로 강제하지 않고 허용 구간 또는 복수 검수 기록을 둔다.
3. 동일 음원을 기존 비트 분석기, TrackSense/djay, Soundverse, Audial 등 접근 가능한 도구에 입력해 결과를 보존한다. 도구별 지원 포맷/계정/비용/업로드 정책을 확인하고, 접근하지 못한 기능은 비교 미실시로 기록한다.
4. 경계 오차(초/ms), 경계 precision/recall 또는 허용 오차 내 검출률, 섹션 라벨별 precision/recall/F1, 반복 구간 매칭, 미분류 비율을 각각 비교한다. BPM 정확도와 섹션 정확도를 하나의 점수로 합치지 않는다.
5. 일반 음원 외에 관객 소음, 멘트, 필름 사운드, 댄스 브레이크, 무음 없는 곡 연결, 라이브 편곡, 짧은 랩/애드리브가 포함된 사례를 별도 확인한다.
6. 동일 곡의 스튜디오/라이브/리믹스 버전은 섹션 경계가 달라질 수 있으므로 버전별 결과를 덮어쓰지 않는다.

현재 이 검토에서는 외부 도구의 공식 기능 설명과 공개 기술 설명을 확인했을 뿐, 계정을 이용한 음원 업로드/실행, 결과 파일 추출, 한국어 아이돌 곡 비교, 실제 정확도 측정은 수행하지 않았다. 따라서 외부 도구는 참고 후보이며 우열이나 정확도 순위를 확정하지 않는다.

### 12.6 권장 후속 순서

1. 먼저 동일 음원 3~5곡을 선정하고 사람이 섹션 경계/라벨 reference를 작성한다.
2. 접근 가능한 외부 도구 중 TrackSense 또는 Soundverse와 Audial을 실제 실행해 타임코드/라벨/출력 구조를 비교한다. 사용 가능 여부와 비용/개인 음원 업로드 조건도 함께 확인한다.
3. 자체 구현 검토 시 Segmentino의 beat-synchronous chroma 반복 구조 접근과 novelty 기반 경계 탐지를 별도 실험한다.
4. 외부 결과와 자체 후보를 같은 파형 화면에서 비교하는 오프라인 검증 도구를 먼저 만들고, 기준 성능을 확인하기 전에는 production 분석기 GUI/엔진에 통합하지 않는다.
5. 기준을 통과한 뒤에만 독립 Section sidecar 및 수동 검수 UI를 설계한다.

이 항목은 타당성/외부 도구 조사 기록이다. 제품 기능은 여전히 미구현이며, 실제 음원 정확도 및 외부 서비스 연동은 미검증이다.

## 13. 음악 구성 단위와 용어 체계 정리 (2026-12-05)

### 13.1 먼저 구분해야 할 두 축

음악을 분석할 때는 서로 다른 두 축을 구분한다.

- 시간/구조 단위: Beat → Beat division/subdivision → Bar/Measure → Motive/Motif → Phrase → Period/Phrase group → Section → 전체 Form의 관계를 참고할 수 있다. 단, 모든 음악에서 이 단위가 고정된 길이나 엄격한 포함 관계로 나타나는 것은 아니다.
- 곡 구성의 기능/명칭: Intro, Verse, Pre-chorus, Chorus, Post-chorus, Bridge, Outro 등 곡의 흐름에서 각 부분이 맡는 역할을 나타낸다. 이들은 Beat/Bar 같은 계량 단위가 아니며 길이를 일정한 마디 수로 고정할 수 없다.

### 13.2 시간 및 음악 구조의 기본 단위

| 용어 | 한국어 권장 표기 | 정의/역할 | 분석기에서의 취급 |
|---|---|---|---|
| Pulse | 맥박/기본 박동 | 음악에서 일정하게 느껴지는 시간적 흐름 | Beat와 거의 동의어로 쓰이는 문맥이 많지만, 구분이 필요할 때만 별도 사용 |
| Beat | 박 | 음악의 기본적인 규칙적 시간 단위. 청자가 발을 구르거나 손뼉 치며 따라갈 수 있는 기준 | 기존 분석기의 개별 박 시점. BPM과 beat_times의 핵심 단위 |
| Tempo | 빠르기/템포 | Beat 또는 pulse가 진행되는 속도. BPM은 분당 박 수 | BPM 숫자와 실제 박 시점 정확도를 별도 관리 |
| Beat division | 박의 분할 | 한 박을 둘 또는 셋 등으로 나누는 것 | 박 사이의 세부 위치를 표현. 박 자체와 혼동하지 않음 |
| Subdivision | 세분박/세부 분할 | 박 또는 박의 분할을 더 작은 균등 단위로 나눈 것 | 8분/16분 단위 등을 설명할 때 사용. 모든 곡을 16분 그리드에 강제하지 않음 |
| Meter | 박자/박자 조직 | 강약이 있는 박들이 반복적으로 묶이는 조직 원리 | 2박/3박/4박 계열, 단순/복합, 불규칙/혼합 박자 등을 표현 |
| Time signature | 박자표 | 악보에서 마디의 박 구성과 기준 음표를 나타내는 표기 | 실제 청감 박/다운비트와 자동으로 동일시하지 않음 |
| Bar / Measure | 마디 | 박자 조직에 따라 박들이 묶인 한 단위. 일반적으로 동의어 | 마디 번호는 박자표와 마디 시작점이 확인된 경우에만 확정 |
| Downbeat | 마디 첫 박/강박 | 마디의 첫 박. 일반적으로 해당 마디에서 가장 강한 계량적 위치 | 곡 전체의 첫 Beat와 각 마디의 Downbeat를 구분 |
| Upbeat / Anacrusis | 여린내기/못갖춘마디 시작 | 첫 완전한 마디의 강박보다 앞서 시작하는 선행 박/음형 | 곡 시작 전 pickup과 기존 프로젝트의 음수 박 번호는 같은 개념이 아님 |
| Offbeat | 박 사이 위치/엇박 | 주요 박 위치가 아닌 박의 분할 위치에 놓이는 리듬 | Beat 번호와 세분 위치를 분리해 표시 |

Meter의 강약은 분석의 단서이지, 파형에서 가장 큰 peak가 곧 Downbeat라는 뜻은 아니다. 4/4가 모든 곡의 기본값인 것도 아니다. 단순박/복합박, 2·3·4박 계열, 비대칭/불규칙 및 박자 변경을 허용한다.

### 13.3 선율 및 형식의 중간 단위

| 용어 | 한국어 권장 표기 | 정의/역할 | 주의점 |
|---|---|---|---|
| Motive / Motif | 동기 | 반복·변형되며 곡의 정체성에 기여하는 짧고 특징적인 음악 아이디어 | 짧은 음표 묶음 모두를 동기라고 부르지 않음 |
| Figure | 음형/리듬형 | 반복되거나 식별 가능한 짧은 리듬·선율 패턴 | Motive와 겹칠 수 있으나 더 중립적인 패턴 이름으로 사용 가능 |
| Theme | 주제 | 곡의 중요한 부분을 이루며 인식·반복·발전되는 음악적 아이디어 | 하나의 Phrase 또는 여러 Phrase로 구성될 수 있음 |
| Phrase | 악구 | 시작부터 도착점까지 하나의 음악적 생각을 이루는 선율/화성 단위 | 흔히 4마디로 설명되지만 길이는 가변적이며 종지감/도착감과 문맥을 고려 |
| Period | 악절/기간구조 | 흔히 서로 연관된 두 Phrase가 질문과 응답처럼 결합한 더 큰 단위 | 전통 조성 음악의 설명 모델이며 모든 팝 섹션이 정형 Period를 갖는 것은 아님 |
| Phrase group | 악구군 | 여러 Phrase가 더 큰 묶음으로 조직된 단위 | Period처럼 균형 잡힌 두 Phrase 구조일 필요는 없음 |
| Section | 대구간/구성 구간 | Phrase·Period 등으로 이루어진 곡의 주요 구조 단위 | 이 프로젝트에서는 곡 구성 단위라는 뜻으로 명시 |
| Form | 형식/전체 구성 | Section들의 배열, 반복, 대비 및 전체적인 관계 | Verse-Chorus form, AABA, strophic 등 전체 배열 유형을 설명 |

이 표는 보편적으로 유용한 개념을 정리한 것이며 하나의 보편적인 고정 트리로 강제하지 않는다. Phrase/Period의 마디 수는 규칙이 아니다.

### 13.4 대중음악에서 자주 쓰는 Section 명칭

| 표준 영문 | 권장 한국어 | 일반적인 기능 | 필수 여부/주의 |
|---|---|---|---|
| Intro / Introduction | 인트로/도입부 | 곡의 분위기·리듬·주요 소재를 소개 | 생략 가능. 보컬이 들어갈 수도 있음 |
| Verse (V1, V2...) | 벌스/절 | 가사와 이야기·상황을 전개. 반복 시 음악적 틀은 유사하고 가사가 달라지는 경우가 많음 | 곡에 따라 생략·변형 가능 |
| Pre-chorus (Pre) | 프리코러스/후렴 전개부 | Verse와 Chorus를 연결하고 후렴 도착을 준비 | 선택적. 모든 곡에 존재하지 않음 |
| Chorus (C) | 코러스/후렴 | 중심 훅·핵심 메시지가 반복되는 주요 구간 | Verse와 가사/멜로디가 완전히 같아야 하는 것은 아님 |
| Refrain | 반복구/후렴구 | 반복되는 짧은 가사·선율 구절. Verse 끝에 포함되기도 함 | Chorus와 겹쳐 쓰이지만 항상 독립 Section은 아님 |
| Post-chorus | 포스트코러스/후렴 후 구간 | Chorus 직후 훅·리듬·에너지를 이어감 | 선택적. Chorus와 경계가 모호할 수 있음 |
| Bridge | 브리지/전환부 | 기존 반복 구조에 대비를 주고 다른 화성·선율·가사 관점을 제시 | 핵심 Verse-Chorus 반복 바깥의 대비 구간. 8마디 고정 규칙 없음 |
| Outro / Coda | 아웃트로/종결부 | 곡을 마무리하거나 기존 소재를 반복·축소·해결 | Outro는 대중음악의 종료 구간, Coda는 형식 분석의 종결부 개념으로 완전한 동의어가 아님 |
| Interlude | 간주/중간 연결부 | 두 주요 구간 사이에 삽입되는 연결·휴식 구간 | Instrumental일 수 있으나 반드시 보컬이 없는 것은 아님 |
| Instrumental break | 간주/연주 구간 | 보컬 가사 대신 악기 중심으로 진행 | 곡 중간/후반 어디든 위치 가능 |
| Solo | 솔로 | 특정 악기가 독립적인 선율을 전면에 내세우는 구간 | 독립 Section일 수도 짧은 삽입일 수도 있음 |
| Breakdown | 브레이크다운/편성 축소 구간 | 악기·리듬 요소를 덜어내 밀도나 에너지를 낮추는 편곡 구간 | 장르별 의미 차이가 크고 별도 Section일 수도 있음 |
| Build-up | 빌드업/고조 구간 | 리듬·밀도·긴장감을 점차 높여 다음 구간을 준비 | Pre-chorus와 겹칠 수 있으나 편곡 관점의 명칭 |
| Drop | 드롭 | 빌드업 뒤 강한 비트/베이스/훅이 진입하는 댄스 계열의 도착 구간 | Chorus와 같은 말이 아님. 보컬 Chorus와 겹칠 수도 있고 Instrumental일 수도 있음 |
| Tag / Ending tag | 태그/후렴 반복 꼬리 | 후렴 끝의 짧은 문구·음형을 반복해 마무리 | 별도 Section인지 Chorus 일부인지는 곡마다 다름 |

곡의 실제 배열은 자유롭다. Intro–Verse–Pre-chorus–Chorus–Verse–Pre-chorus–Chorus–Bridge–Final Chorus–Outro는 가능한 패턴이지 강제 순서가 아니다. Verse/Chorus가 없는 곡, Chorus로 시작하는 곡, 반복 구간이 변형되는 곡도 허용한다.

### 13.5 가사지/현장 제작 표기와 음악 이론 용어의 분리

가사지에 기록되는 모든 태그가 음악 형식의 Section은 아니다.

- RAP: 보컬 전달 방식/파트 성격을 나타내는 태그로 쓰이는 경우가 많다. 랩 파트가 Verse나 Bridge 안에 포함될 수 있으므로 자동으로 독립 Section으로 확정하지 않는다.
- VOCAL / ADLIB / HARMONY / UNISON: 보컬 편성·표현 태그다. 독립 구간이 아니라 Section 안의 Cue 또는 파트 속성일 수 있다.
- DANCE / F/X / NOTE / MEMBER IN·OUT / AIR SHOT / FILM SOUND / MC: 공연·영상 제작 큐 또는 메모로 취급한다. Music Section과 별도 데이터로 관리한다.
- S.B: 사용자가 이 가사지/제작 현장의 표기를 **사비(일본어 サビ, sabi)**로 이해하고 있다고 확인했다. 따라서 이 프로젝트의 원본 표기 해석은 우선 `S.B → サビ(사비)`로 기록하고, 표준 Section 기능 라벨은 일반적인 J-pop 문맥에서 `Chorus(후렴)`에 대응하는 것으로 정규화한다. 다만 `S.B`라는 영문 점표기가 업계 전체에서 통용되는 공식 약어라는 근거는 확인되지 않았으므로, 원본 표기(raw_label)는 그대로 보존한다. 원본 범례/작성자 확인이 확보되면 그 자료를 추가 근거로 연결한다.
- V1/V2, C1/C2, PRE, BRG: 제작자가 곡 내부 파트를 식별하기 위한 축약 표기일 수 있다. 원본 문서 표기와 사용자 확인값을 보존하고 표준 라벨로 정규화할 때 원문 태그를 별도 보관한다.

권장 데이터 모델은 한 구간에 단일 라벨 하나만 강제하지 않는 것이다. section_type(곡 구성 역할), vocal_delivery(sing/rap/spoken 등), arrangement_tags(instrumental/build-up/breakdown 등), performance_cues(멤버 IN/OUT, DANCE, F/X 등)를 별도 필드/관계로 둔다. 실제 구현 스키마는 샘플 가사지와 사용자 용어 확인 후 확정한다.

### 13.6 Beat Grid Analyzer에서 사용할 권장 용어 계층

1. 박자 기준: Beat → Beat division/subdivision → Bar/Measure → Meter/Downbeat.
2. 음악적 구절: Motive/Figure → Phrase → Period/Phrase group → Section.
3. 곡 전체 형식: Form 및 Section 배열/반복 관계.
4. Section 라벨: Intro, Verse, Pre-chorus, Chorus, Post-chorus, Bridge, Interlude, Instrumental, Solo, Outro/Coda 등.
5. 별도 태그: Rap/Vocal/Adlib, Breakdown/Build-up/Drop 등의 편곡/표현 속성, 그리고 제작용 Performance Cue.

이것은 사용자 인터페이스와 데이터 모델을 위한 권장 구분이며 음악 이론의 모든 학파가 같은 위계/용어를 사용하는 것으로 주장하지 않는다. 기존 분석기의 첫 박/음수 박 번호 개념과 음악 이론의 Downbeat/Anacrusis는 별개로 유지한다.

### 13.7 출처와 검증 범위

- University of California, Santa Barbara, Music 160A: Motive, Phrase, Period, Section의 정의 및 Phrase 길이의 가변성. https://rothfarb.faculty.music.ucsb.edu/courses/160A/formal-units.html
- University of Oxford, Some Basic Formal Functions: 음악 형식의 위계적 grouping structure, sections/themes/phrases/motives의 관계. https://www.some.ox.ac.uk/wp-content/uploads/2020/08/28.-Caplin-1998-Some-basic-formal-functions.pdf
- Texas A&M University, Steps to Music Theory: Beat division, Meter, Bar/Measure, Downbeat 및 마디 개념. https://odp.library.tamu.edu/stepstomusictheory/chapter/simple-meters/
- University of Puget Sound, Music Theory for the 21st-Century Classroom: Beat/Pulse, tempo, meter 분류. https://musictheory.pugetsound.edu/hw/MusicTheory-May-2022.pdf
- NSW Department of Education, KASCA Music: Intro, Verse, Pre-chorus, Chorus, Bridge, Instrumental, Outro의 교육용 기능 설명 및 순서가 고정되지 않는다는 점. https://education.nsw.gov.au/content/dam/main-education/teaching-and-learning/curriculum/key-learning-areas/creative-arts/media/documents/creative-arts-s4-s5-kasca-music.pdf
- Yamaha Creator Pass: Verse/Chorus/Pre-chorus/Post-chorus/Bridge/Outro 등 현대 대중음악 구성 설명. https://yamahacreators.com/resources/how-to-structure-a-song
- Oxford University Press, Drew Nobile, Form as Harmony in Rock Music, Chapter 4: Pre-chorus와 Bridge의 기능 차이 및 auxiliary sections. https://academic.oup.com/book/33667/chapter-abstract/288217003

출처 간 정의가 다를 수 있으므로 본 문서는 Beat Grid Analyzer에서 사용할 작업용 용어집이다. 음악 이론 전체의 유일한 표준 정의라고 주장하지 않는다. 특히 RAP의 독립 Section 여부와 그 밖의 가사지 내부 약어는 원본 범례/사용자 확인 전까지 미확정이다. S.B는 사용자의 확인에 따라 이 가사지 문맥에서 サビ(사비)로 해석하되, 업계 공통 약어로 일반화하지 않는다.

### 13.8 S.B / サビ(사비)와 Chorus·Hook·Refrain의 구분

이번 검토에서 사용자는 가사지의 `S.B`가 사비를 뜻한다고 확인했다. 이에 따라 이 프로젝트의 작업용 해석은 `S.B = サビ(sabi, 사비)`로 정정한다. 단, 이는 사용자가 해당 가사지/현장 표기의 뜻을 확인한 것이며, `S.B`라는 영문 약어가 일본/한국 음악 업계 전체의 공식 표준이라는 뜻은 아니다. 데이터에는 원문 `S.B`를 raw label로 보존하고, 정규화된 section_type은 문맥에 따라 `chorus`로 저장한다.

| 용어 | 중심 의미 | 분석기에서의 구분 |
|---|---|---|
| サビ / 사비 | 일본 대중음악에서 곡의 가장 들려주고 싶은 부분·하이라이트를 가리키는 관용적 명칭 | 일본식 현장 라벨. 일반적인 J-pop 편곡 문맥에서는 Chorus/후렴에 가장 가깝지만, 단어 자체는 기능적·청감적 범위가 넓을 수 있음 |
| Chorus | 곡 구조상 반복되는 중심 구간. 핵심 가사/멜로디가 되돌아오는 경우가 많음 | 구조 구간(section_type=chorus)의 기본 표준 라벨 |
| Hook | 청자의 귀에 남도록 만드는 인상적인 음악 요소/짧은 구절 | 구간이 아니라 요소/기능일 수 있음. Chorus 안에 있을 수 있지만 Intro·Verse 등 다른 위치에도 존재 가능 |
| Refrain | 반복되는 가사·선율 문구 또는 후렴구 | Chorus 전체와 동일하지 않을 수 있음. Verse 끝에 붙는 짧은 반복구도 Refrain일 수 있음 |
| Bridge | 반복되는 Verse/Chorus 구조에 대비를 주는 별도 구간 | Chorus/사비의 동의어가 아님. 일본어 용어 사전의 일부 역사적 정의에서 サビ가 AABA의 B 부분(bridge)을 가리키는 예외적 용례가 있으므로 문맥 확인 필요 |

**중요한 문맥 차이**

- 현대 J-pop 제작/가요 설명에서 サビ는 대체로 곡의 핵심 후렴·가장 인상적인 하이라이트를 뜻하며, 교육 자료는 이를 Chorus에 대응시킨다.
- サビ를 단순히 “가장 음량이 큰 곳”으로 정의하면 안 된다. 편곡이 절제된 落ちサビ(오치사비)처럼 사비의 정체성을 유지하면서 반주를 줄이는 변형도 있다. 또한 サビ始まり(사비 시작), 大サビ(대사비), ラスサビ(마지막 사비) 등 위치/전개에 따른 하위 표현이 있다.
- 일본의 Aメロ/Bメロ/サビ 구분은 영어권 Verse/Pre-chorus/Chorus와 대체로 대응하지만 완전히 일대일인 보편 규칙은 아니다. 곡과 제작자에 따라 Bメロ·Cメロ·大サビ의 범위/명칭이 달라질 수 있다.
- Yamaha Music Media의 용어사전에는 サビ를 A+B+A'의 B 부분, 즉 bridge로 설명하는 별도 용례가 남아 있다. 이는 역사적/형식적 문맥에서의 용법이며, 현대 J-pop 제작 현장의 일반적인 サビ=후렴 용례와 혼동하지 않는다.
- 따라서 자동 분류기는 문자열 `S.B`만 보고 경계를 추정하지 않는다. 원본 표기, 곡 내 반복 위치, 멜로디/가사 반복, 전후 구간의 기능 및 사용자 검수를 함께 사용한다.

**분석기 정규화 권장안**

1. `raw_label = "S.B"`로 원본 제작 표기를 보존한다.
2. 사용자 확인된 이 가사지 문맥에서는 `local_term = "サビ"`, `section_type = "chorus"`, `display_label = "사비(후렴)"`로 해석한다.
3. `hook`은 section_type으로 자동 변환하지 않고 별도 hook marker/feature로 표현한다.
4. `refrain`은 짧은 반복구가 Chorus 전체와 다른 경우를 위해 별도 개념으로 유지한다.
5. `bridge`는 대비 구간으로 별도 유지한다. 단, 원본 자료에서 S.B가 bridge로 쓰였다는 구체적 근거가 나오면 그 문서의 로컬 규칙을 우선 기록하고 전역 매핑을 바꾸지 않는다.
6. 落ちサビ/大サビ/ラスサビ 등은 Chorus의 하위 변형/속성으로 다룰 수 있으며, 별도 section_type을 만들지는 실제 가사지 샘플과 사용 목적을 확인한 뒤 결정한다.

**교차 확인 출처**

- 小学館『デジタル大辞泉』(コトバンク): サビ를 일본 가요곡/팝 등 대중음악에서 곡의 “聞かせどころ”로 정의하며 어원은 불명으로 설명. https://kotobank.jp/word/%E3%81%95%E3%81%B3-69542
- 島村楽器 Update!, 「オリジナル音源を作ってみよう #2」(2025): Aメロ=Verse, Bメロ=Pre-chorus, サビ=Chorus, Cメロ=Bridge라는 실무 교육용 대응을 설명하면서 명칭과 구분은 사람마다 다를 수 있다고 명시. https://www.shimamura.co.jp/update/dtm-recording/2025/10/dl-161911/
- 杉原・岡田, 認知科学 (2025), 32(1), 113–128: 일본 대중음악에서 Aメロ/Bメロ/サビ 형식이 반복되는 관행과 サビ의 C 표기 사례를 학술 논문에서 설명. https://www.jstage.jst.go.jp/article/jcss/32/1/32_2024.059/_pdf
- Yamaha Music Entertainment Holdings, 音楽用語ダス「サビ [bridge]」: A+B+A'의 B 부분을 サビ라 부르는 형식적/역사적 용례. 현대 J-pop 현장 용법과 구분해 참고. https://www.ymm.co.jp/word/data.php?key=%E3%82%B5%E3%83%93+%5Bbridge%5D
- 日本軽音楽部協会系『軽音楽部 Magazine』「セクションとリハーサルマーク」: 악보/리허설 마크의 A/B/C 표기가 관행에 따라 달라지고 C를 サビ/Chorus로 쓰는 예를 설명. https://keionkyo.org/image/keiongakubu_Magazine_61_b.pdf
- SING YOUR HEART, 「曲のサビとは」: Chorus·Hook·Refrain의 일반적 차이를 설명. 교육용 2차 자료로 참고하며, 구조적 구분은 위 사전·학술·악기 교육 자료와 함께 판단. https://www.singyourheart.com/article/chorus

이 결론은 `S.B`의 이 프로젝트 가사지 내 의미를 사용자의 현장 지식으로 확인한 결과다. 다른 문서/제작자에서 같은 표기가 쓰일 때는 동일 의미라고 자동 가정하지 않는다.

### 13.9 제작사/양식별 용어 사전 관리 설계 (제품 기능 미구현)

제작사·레이블·프로그램·담당자·문서 버전에 따라 가사지 양식과 약어가 달라질 수 있으므로, 하나의 전역 약어표를 모든 문서에 강제 적용하지 않는다. 용어 사전은 **공통 표준 개념 + 적용 범위가 있는 별칭 사전(profile)** 구조로 관리한다.

**개념 모델**

| 필드/개념 | 역할 | 예시 |
|---|---|---|
| raw_label | 원본 문서에 실제 기록된 표기. 항상 보존 | `S.B`, `サビ`, `C1`, `BRG` |
| normalized_label | 공통 용어 사전의 표준 개념 ID | `section.chorus`, `section.bridge`, `vocal.rap`, `cue.member_in` |
| display_name | UI에 표시할 언어별 이름 | 후렴, 사비, 브리지 |
| aliases | 같은 의미로 확인된 표기/철자 변형 | `CH`, `CHORUS`, `サビ` 등. 실제 확인된 것만 등록 |
| scope/profile | 매핑이 유효한 제작사·레이블·프로그램·양식·문서 버전 | 특정 제작사 + 특정 양식 버전 |
| status | 매핑의 근거 수준 | proposed / user_confirmed / source_confirmed / deprecated |
| evidence/note | 확인 근거, 범례/샘플 문서, 적용 예외 | 사용자 확인, 문서 범례, 작성자 확인 |

표준 개념은 최소한 다음 분류 축을 분리한다.

- `section.*`: Intro, Verse, Pre-chorus, Chorus, Bridge, Outro 등 곡의 구조적 구간
- `vocal.*`: sing, rap, spoken, adlib, harmony, unison 등 보컬 전달/편성 특성
- `arrangement.*`: instrumental, breakdown, build-up, drop 등 편곡/에너지 특성
- `cue.*`: member IN/OUT, dance, F/X, air shot, film sound, MC 등 공연/영상 제작 큐
- `document.*`: 페이지, 파트 번호, 가사 줄 번호 등 문서 운영용 표기. 음악 의미와 혼합하지 않음

**용어 매핑 적용 우선순위**

1. 해당 문서에서 사용자가 직접 지정/수정한 매핑
2. 해당 문서에 연결된 명시적 양식 프로파일
3. 제작사·레이블·프로그램 등 더 좁은 범위의 프로파일
4. 사용자가 선택한 일반 공통 사전
5. 어떤 사전에도 없으면 원본 표기를 유지하고 `unknown/unmapped`로 남김

동일 표기가 서로 다른 scope에서 다른 의미를 가질 수 있다. 예를 들어 `S.B`가 한 프로파일에서는 사비(サビ), 다른 프로파일에서는 다른 제작 큐일 가능성을 허용해야 한다. 반대로 여러 원본 표기가 동일한 표준 개념으로 연결되는 것도 허용한다. 범위가 겹치고 동일 우선순위에서 상충하면 자동 선택하지 않고 충돌로 표시해 사용자가 결정하도록 한다.

**사용자 관리 방식 권장**

- 용어 사전은 분석기 기본 내장 공통 사전과 사용자 정의 프로파일로 분리한다.
- 사용자는 새 표기를 발견했을 때 원본 표기, 의미, 분류 축, 적용 제작사/양식, 근거를 등록할 수 있어야 한다.
- 문서 가져오기 과정에서 미등록 표기는 자동으로 표준 용어에 끼워 맞추지 않고 미분류 목록으로 모아 일괄 매핑할 수 있게 한다.
- 프로파일을 선택하지 않은 새 문서에는 특정 제작사 사전을 추정 적용하지 않는다. 문서에 포함된 범례/헤더/사용자 선택 등 근거가 있어야 한다.
- 사용자 사전은 JSON을 기본 교환 형식으로 하고, 사람이 검토하기 쉬운 CSV 내보내기는 보조로 고려한다. 가져오기 시 스키마 버전, 중복 ID, 충돌, 알 수 없는 표준 개념을 검증하며 기존 프로파일을 조용히 덮어쓰지 않는다.
- 프로파일 변경은 이후 가져오는 문서에 적용하는 것을 기본으로 한다. 이미 분석/검수한 문서의 저장된 매핑과 사용자 수정 결과는 자동 재해석하지 않는다. 재적용은 미리보기와 변경 내역을 제공하는 명시적 작업으로 분리한다.
- 원본 문서의 표기와 위치(파일/시트/페이지/행/열 또는 문단 등)를 추적할 수 있게 한다. 용어 매핑을 바꿔도 원본 텍스트는 변경하지 않는다.

**S.B 사례 적용**

현재 사용자가 확인한 `S.B → サビ(사비) → section.chorus`는 사용자 확인된 현재 가사지/현장 문맥의 매핑으로 기록한다. 이를 공통 사전의 전역 규칙으로 승격하지 않는다. 다른 제작사/양식에서 같은 표기가 발견되면 별도 scope로 등록하고, 의미가 확인되지 않으면 unknown으로 둔다.

**도입 순서**

1. 실제 제작사별 가사지 샘플을 확보하고 원본 표기/범례/문서 구조를 수집한다.
2. 공통 표준 개념 ID와 분류 축을 먼저 안정화한다.
3. 사용자 정의 프로파일 및 별칭 매핑 파일(JSON) 구조를 설계하고 샘플 데이터로 충돌/우선순위 테스트를 만든다.
4. 문서 가져오기 화면에서 프로파일 선택, 미등록 용어 검토, 매핑 저장 기능을 구현한다.
5. 기존 문서/프로젝트는 자동 재매핑하지 않고, 선택적으로 미리보기 후 적용한다.

이 절은 설계 권고이며 현재 제품에 용어 사전 편집 UI, 프로파일 저장, 자동 매핑 기능이 구현되었다는 뜻이 아니다. 실제 데이터 스키마와 화면은 여러 제작사 샘플을 확인한 뒤 확정한다.
