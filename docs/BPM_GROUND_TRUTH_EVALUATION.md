# BPM 정답 데이터 및 평가 도구

## 목적
이 도구는 분석 결과를 사람이 검수한 정답 데이터와 비교한다. tempo 숫자 정확도, octave-equivalent tempo, beat timestamp 정확도, downbeat timestamp 정확도를 별도로 보고한다. 데이터에 복수의 accepted BPM을 넣으면 half/double 해석의 모호성을 보존한다.

## 정답 JSONL
UTF-8 JSON Lines 형식이며 한 줄에 한 트랙의 JSON 객체를 둔다.

필수 필드:
- `id`: 원본 미디어 파일명과 정확히 일치하는 식별자(예: `song01.wav`).
- `accepted_bpms`: 사람이 확인한 허용 BPM 숫자 배열. 모호한 곡은 `[70, 140]`처럼 여러 값을 기록한다.

선택 필드:
- `beat_times_sec`: 사람이 확인한 박 시각(미디어 시작 기준 초, 오름차순).
- `downbeat_times_sec`: 사람이 확인한 마디 첫 박 시각(미디어 시작 기준 초, 오름차순).
- `source`, `notes`: 라벨 출처와 메모.

정답 예시:

```json
{"id":"song01.wav","accepted_bpms":[70,140],"beat_times_sec":[0.42,0.849,1.278,1.706],"downbeat_times_sec":[0.42,2.134],"source":"human-reviewed","notes":"half/double interpretation both accepted"}
```

## 분석 결과 평가

### 방법 A: 저장된 프로젝트 폴더 직접 평가
분석기에서 저장한 `.bga.json` 프로젝트 파일이 들어 있는 폴더를 지정한다. 프로젝트의 `analysis.path` 파일명을 정답 `id`와 일치시킨다.

```bat
evaluate_bpm_windows.bat --reference labels.jsonl --prediction "D:\project\output_timecodes" --output report.json
```

또는 명령 프롬프트/PowerShell에서 직접 실행할 수 있다.

```powershell
.venv\Scripts\python.exe tools\evaluate_bpm.py --reference labels.jsonl --prediction "D:\project\output_timecodes" --output report.json
```

단일 프로젝트 파일도 지정할 수 있다.

```bat
evaluate_bpm_windows.bat --reference labels.jsonl --prediction "D:\project\song01_분석프로젝트.bga.json"
```

### 방법 B: 예측 JSONL 사용
각 줄에 `id`, `bpm`, 선택적으로 `beat_times_sec`, `downbeat_times_sec`를 넣는다.

```json
{"id":"song01.wav","bpm":140.0,"raw_bpm":70.0,"beat_times_sec":[0.42,0.849,1.278,1.706],"downbeat_times_sec":[0.42,2.134]}
```

```powershell
python tools/evaluate_bpm.py --reference labels.jsonl --prediction predictions.jsonl --tolerance-ms 70 --output report.json
```

## 지표 해석

- `tempo_match_2pct`: accepted BPM 중 하나와 2% 이내로 일치한 비율. 음악적 기준 BPM의 정답성 평가에 우선 참고한다.
- `octave_equivalent_match_2pct`: accepted BPM의 0.5배/1배/2배 중 하나와 2% 이내로 일치한 비율. octave ambiguity를 별도로 본다.
- prediction에 선택 필드 `raw_bpm`이 있으면 `raw_*` 지표와 dataset summary의 `raw_*` 지표를 추가로 산출한다. 저장 프로젝트는 보정 전 `raw_bpm`과 최종 `bpm`을 나란히 평가한다. raw 값이 없는 과거 JSONL도 기존 방식으로 평가한다.
- `beat_precision`, `beat_recall`, `beat_f1`: 지정한 허용 오차 안에서 1:1 대응되는 박 시각의 정확도. 기본 허용 오차는 70ms다.
- `downbeat_precision`, `downbeat_recall`, `downbeat_f1`: 마디 첫 박 시각의 별도 정확도.
- `median_absolute_*_error_sec`: 일치한 타임코드의 중앙 절대 오차. 일치가 없으면 null이다.

Tempo match와 octave-equivalent match는 다른 질문에 답한다. 70 BPM과 140 BPM을 모두 허용한 곡은 정답에 둘 다 기록해야 하며, 하나만 정답으로 고정하지 않는다.

## 라벨링 주의

1. BPM 태그/파일명만 보고 정답으로 간주하지 않는다. 가능하면 청취와 파형/그리드 검수를 거친다.
2. beat_times는 일정한 박 간격의 이론값을 복사하지 말고 실제 음악의 박 위치를 기록한다. 템포가 변하는 곡은 실제 박 위치를 그대로 보존한다.
3. downbeat는 박과 별도 라벨이다. 첫 번째 검출 onset이나 가장 큰 킥을 자동으로 downbeat라 부르지 않는다.
4. 구간별 tempo 변화가 있는 곡은 현재 단일 BPM 지표만으로 충분히 평가되지 않는다. 해당 곡은 별도 메모를 남기고 추후 tempo-map 평가 대상으로 분리한다.
5. 사람이 라벨링한 음원 집합이 확보되기 전에는 점수만으로 새 알고리즘이 기존 엔진보다 낫다고 결론 내리지 않는다.

## 현재 한계

다중 대역 metrical hierarchy는 2/3/4/8박 묶음에서 악센트 대비와 반복성을 보여주는 휴리스틱이다. 박자표, 다운비트, 곡의 의도된 음악적 BPM을 분류하는 학습 모델은 아니다. 점수는 자동 후보 선택이나 기존 BPM 교체에 사용하지 않는다.

평가 도구는 annotation과 prediction의 `id`가 정확히 일치하는 트랙만 평가하며, 누락/미라벨 ID는 결과에 따로 보고한다. Beat/downbeat timestamp 비교는 지정 tolerance 안에서 1:1 greedy matching을 사용한다.
