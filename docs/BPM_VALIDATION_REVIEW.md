# BPM 검증 방식 재검토 및 개발 설계

작성일: 2026-12-04

## 목적
분석기의 음악적 BPM 적합도를 높이되, 음향적 반복 주기와 음악에서 사람이 기준으로 삼는 박 수준(metrical level)을 혼동하지 않는다. 기존 BPM/첫 박/박 타임코드를 보존하며 새로운 진단은 병렬 참고 자료로만 추가한다.

## 재검증 결과와 정정

### 현재 저장소 구현
- 기본 BPM은 지정 분석 구간의 HPSS percussive 오디오에 librosa.beat.beat_track을 적용해 얻는다.
- fold_bpm()이 raw BPM을 프로젝트 허용 범위로 접는다. 사용자 BPM override가 있으면 최종 BPM은 override를 사용한다.
- shadow_validate_bpm()은 half-rate librosa.onset.onset_strength envelope 하나를 사용한다. FFT 기반 ACF에서 최대 12개 피크를 추출하고, raw/final BPM과 각 값의 절반/두 배를 후보에 더한다.
- 후보별 ACF periodicity, 전체 onset alignment, 4개 구간의 periodicity와 phase/alignment 통계를 계산한다. 후보 정렬은 ACF periodicity, segment median, onset alignment의 사전식 정렬이다.
- 이 검증은 별도의 BPM 엔진 여러 개가 합의하는 구조가 아니다. onset strength 기반 한 경로의 여러 관측량이다. 기존 진단은 BPM/Offset/beat grid 생성에 피드백하지 않는다.
- validate_first_beat_phase()는 자동 첫 박 후보의 주변 onset 지지를 측정하는 별도 진단이며 BPM 후보의 음악적 기준 수준을 판정하지 않는다.

### 외부 프로그램/엔진 자료에서 확인된 점
- Serato: Fixed/Flexible beatgrid, 템포 변화 시 warp marker, BPM range, 수동 grid start 조정.
- rekordbox: Normal/Dynamic 분석, high-precision BeatGrid analysis, BPM range.
- Traktor: BPM range 및 Automatic 분석의 AI 기술 설명. 문서만으로 내부 알고리즘의 세부 구조는 알 수 없다.
- djay: half/double, 수동 BPM 입력, tap tempo, beatgrid 조정. 일부 장르에서 half/double 모두 음악적으로 가능한 해석임을 문서에서 명시한다.
- Essentia RhythmExtractor2013: multifeature/degara 방식, BPM, tick positions, confidence(multifeature), BPM estimates, beat intervals를 제공하며 44.1kHz 입력을 요구한다.
- Essentia 공식 PyPI 파일 목록에서 Windows wheel을 확인하지 못했고, upstream 라이선스는 AGPL-3.0이다. 따라서 현재 Windows Python 3.13+ 환경의 기본 의존성으로 채택하지 않는다. 별도 비교 환경 후보로만 남긴다.
- MIREX beat tracking은 tempo 숫자뿐 아니라 여러 청취자의 beat-time annotation과의 일치를 평가한다. 음악적 metrical level ambiguity도 고려해야 한다.

## 기존 검증의 한계
1. ACF는 반복 간격을 찾지만, 그 간격이 quarter-note인지 half-time인지 double-time인지 단독으로 결정하지 못한다.
2. onset strength 하나의 결과이므로 저역 킥, 스네어/클랩, 하이햇, harmonic accent의 독립적 합의를 제공하지 않는다.
3. ACF peak와 phase stability는 정답 확률이 아니다.
4. 4구간 통계는 구간 간 안정성을 보여주지만 실제 beat time이 각 박에서 얼마나 정확한지에 대한 ground-truth error는 아니다.
5. 고정 BPM 가정은 라이브 연주/템포 변화가 있는 곡에서 부정확할 수 있다.

## 설계 결정

### 축을 분리한다
- A. Acoustic periodicity: 현재 shadow ACF 진단 유지.
- B. Multi-band evidence: 주파수 대역별 onset feature가 후보 주기와 얼마나 맞는지 독립 계산.
- C. Beat-grid timing: 정답 beat timestamps가 있을 때 각 박의 시간 오차, 누적 drift, phase error 평가.
- D. Musical metrical interpretation: 사람의 청취/탭핑 및 downbeat/bar annotation을 기준으로 1박/반박/두 배 해석을 라벨링.

### 1차 구현
- 기존 의존성 librosa/NumPy만 사용한다. 새 패키지나 대형 모델을 추가하지 않는다.
- half-rate 오디오의 STFT magnitude에서 저역(30–160Hz), 저중역(160–500Hz), 중고역(500–2000Hz), 고역(2000–5000Hz) spectral-flux envelope를 계산한다. 1시간급 파일에서 전체 STFT를 메모리에 쌓지 않도록 2048 프레임 청크 단위로 처리한다.
- 후보별로 대역별 ACF 주기성, onset phase alignment, 4구간 안정성 및 유효 대역 수를 계산한다.
- 기존 후보 집합과 BPM 후보 값은 유지하고, 신규 결과를 bpm_diagnostics의 보조 하위 항목으로 저장한다.
- 각 대역의 ACF가 0.10을 초과하는지로 지지 대역 수를 표시한다. 0.10은 초기 관찰용 휴리스틱이며 학습/검증으로 최적화한 임계값이 아니다. 평균 주기성과 위상 정렬도 함께 제공하지만 확률/정답률/음악적 적합도라고 부르지 않는다.
- 새 지표는 기존 후보 순서나 최종 BPM에 반영하지 않는다. 자동 변경은 금지한다.

### 2차 이후
- 정답 세트에 파일별 기준 BPM, 허용 metrical level(예: 70/140), beat timestamps, downbeat/bar phase, confidence/ambiguity, 수동 검수 출처를 저장한다.
- Tempo error와 beat-time error를 별도 계산한다. half/double 관계를 단일 오류로만 집계하지 않는다.
- 후보별 multi-band evidence와 사람 정답을 비교하고, 장르/악기/템포 구간별 실패를 기록한다.
- Essentia 또는 다른 독립 beat tracker는 Windows 설치/라이선스/속도/메모리/샘플레이트를 별도 검증한 뒤 비교한다.
- 충분한 라벨 데이터가 확보되기 전까지 metrical-level classifier나 자동 BPM 추천은 구현하지 않는다.

## 기존 기능 보호
- BPM 추정 및 사용자 BPM override: 변경 금지.
- 첫 박 자동 감지 및 Offset: 변경 금지.
- beat_times, beat_count, first_beat_index: 변경 금지.
- TC/DF/NDF 및 원본 TC 변환: 변경 금지.
- 프로젝트의 기존 필드, TXT/SRT/CSV, 가사 싱크, 미리보기, 번인: 변경 금지.
- 진단 실패 시 기존 분석은 정상 진행해야 한다.

## 평가 및 검증 계획
- 합성 신호: 일정 BPM 펄스열, accent가 매 2/4박 반복되는 half/double 모호성, 대역별 악센트, 무음, 짧은 신호, 비정상 샘플레이트/NaN.
- 회귀: 기존 분석 결과의 BPM, Offset, beat_times가 새 진단을 연결하기 전후 동일한지 확인.
- 실제 음원: 사용자가 검수한 BPM/beat-time 라벨을 확보해 후보 recall, tempo error, beat-time tolerance, phase error를 측정.
- Windows Python 3.13+ BAT 실행, GUI 출력, 장시간 영상 처리 성능은 사용자 환경에서 별도 확인해야 한다.

## 참고 자료
- Serato Fixed/Flexible beatgrids: https://support.serato.com/hc/en-us/articles/17557222838543-Fixed-and-Flexible-beatgrids
- Serato BPM range: https://support.serato.com/hc/en-us/articles/17922743137295-Analysis-setting
- rekordbox 7.2.14 manual: https://cdn.rekordbox.com/files/20260409151936/rekordbox7.214_manual_EN.pdf
- Traktor Analyze Options: https://docs.native-instruments.com/ni-tech-manuals/traktor-pro-manual/en/preferences
- djay BPM adjustment: https://help.algoriddim.com/user-manual/djay-ios/dj-tools/beatgrids-bpm-sync/adjusting-bpm
- Essentia RhythmExtractor2013: https://essentia.upf.edu/reference/std_RhythmExtractor2013.html
- Essentia rhythm tutorial: https://essentia.upf.edu/tutorial_rhythm_beatdetection.html
- Essentia PyPI wheels: https://pypi.org/project/essentia/
- Essentia license/repository: https://github.com/MTG/essentia
- MIREX 2026 Beat Tracking: https://music-ir.org/mirex/wiki/2026:Audio_Beat_Tracking
- MIREX 2006 beat-level ambiguity: https://www.music-ir.org/mirex/wiki/2006:Audio_Beat_Tracking

## 구현 상태
- 2026-12-04: 기존 ACF 진단과 병렬로 작동하는 4개 주파수 대역 spectral-flux 진단 모듈을 추가했다. 기존 후보마다 대역별 ACF, phase alignment, 4구간 periodicity/spread, 지지 대역 수를 기록한다.
- 신규 진단은 bpm_diagnostics의 multi_band 하위 항목으로 저장되며 기존 프로젝트 데이터 구조의 기존 필드 및 schema version은 변경하지 않았다.
- STFT는 2048 프레임 단위로 계산하며, 오디오 전체 길이의 padding 복사본이나 전체 스펙트럼/flux 배열을 만들지 않는다. 최종 보관 데이터는 네 개의 짧은 onset envelope이다.
- GUI 분석 로그에는 기존 ACF 지표와 함께 대역 ACF 지지 개수(ACF>0.10) 및 평균 대역 정렬값을 보조 표시한다. 이 수치는 정답 확률이 아니며 후보를 자동 정렬/선택하지 않는다.
- 6개 신규 단위 테스트를 Python 3.13.5 환경에서 실행해 통과시켰다. 테스트는 합성 펄스, half/double 후보 보존, 입력 불변성, 무음/짧은 입력, 오디오 spectral-flux 추출, 취소, 잘못된 frame rate를 확인한다.
- 전체 저장소 회귀 테스트, 실제 사용자 음원, Windows GUI/BAT, 장시간 영상 성능은 미검증이다.


## 2026-12-04 추가 개발: 정답 평가 및 박 위계 관측
- 신규 `beatgrid/bpm_evaluation.py`는 복수 허용 BPM을 보존해 exact tempo match와 octave-equivalent match를 분리한다. 실제 beat timestamps와 downbeat timestamps는 각각 1:1 tolerance matching으로 precision/recall/F1 및 median absolute error를 계산한다.
- 신규 `tools/evaluate_bpm.py`는 annotation JSONL을 받아 prediction JSONL, 단일 `.bga.json`, 또는 `.bga.json` 프로젝트 폴더를 평가한다. 기본 시간 허용 오차는 70ms다.
- 신규 `docs/BPM_GROUND_TRUTH_EVALUATION.md` 및 `docs/examples/bpm_reference.example.jsonl`에 라벨 포맷과 실행법을 기록했다. 정답 `id`는 원본 미디어 basename과 일치시킨다.
- `bpm_validation.py`는 후보별로 2/3/4/8박 묶음의 악센트 대비와 묶음 주기성을 계산한다. GUI 로그에 대역 평균 악센트 대비를 표시한다. 이 수치는 음악적 BPM 분류 확률이 아니며 자동 후보 선택에 사용하지 않는다.
- 합성 데이터로 평가 지표와 octave ambiguity, beat/downbeat 분리, 누락 ID 및 라벨 정렬 검증 시나리오를 확인했다. 120 BPM의 4박 악센트 펄스에서 60/120/240 BPM 후보가 각각 2/4/8박 묶음에서 악센트 대비를 보일 수 있음을 확인했다. 이 현상 자체가 배수 BPM을 음향 지표만으로 단일 정답으로 결정하면 안 된다는 점을 보여준다.
- 실제 검수 음원 annotation은 아직 제공되지 않았으므로 현실 음원의 정확도/일반화는 미검증이다. 전체 저장소 테스트와 Windows BAT/GUI 실기동도 이 환경에서는 미실행이다.
