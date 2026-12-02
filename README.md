# Beat Grid Analyzer

Windows용 음원·동영상 BPM 분석 및 가사지 박자표 제작 도구입니다.

현재 버전은 **MVP 1.1**이며, 자동 분석 결과를 박 단위로 직접 검수한 뒤 TXT/SRT/CSV로 내보낼 수 있습니다.

## 주요 기능

- WAV, MP3, FLAC, M4A, AAC, OGG 오디오 파일 분석
- MP4, MOV, MKV, AVI, M4V, MXF, MTS, M2TS, TS 동영상 분석
- 여러 파일 또는 폴더 단위 일괄 분석
- BPM 자동 추정 및 BPM 수동 지정
- 첫 박 위치(Offset) 수동 지정
- 기본 8박 단위 가사지 격자 생성
- 중음역 에너지 기반 보컬/반주 자동 초안 판정
- 박별 최종 판정을 직접 수정
- TXT / SRT / CSV 내보내기
- 폴더별 bpm.json 설정 저장

## 빠른 시작 (Windows)

### 요구 사항

- Windows 10/11 64-bit
- Python 3.13 64-bit
- 동영상 파일 분석 시 FFmpeg

### 설치

1. 저장소를 다운로드하거나 Git으로 복제합니다.
2. Python 3.13 64-bit를 설치합니다.
3. 동영상 분석이 필요하면 FFmpeg를 설치하고 PATH에 등록합니다.
4. 프로젝트 폴더에서 `run_windows.bat`을 실행합니다.

배치 파일이 가상환경 `.venv`를 만들고 의존성을 설치한 다음 프로그램을 실행합니다.

### 수동 실행

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```
## 사용 방법

1. **파일 추가** 또는 **폴더 추가**로 분석할 미디어를 등록합니다.
2. BPM을 자동 추정하려면 BPM을 0(자동)으로 둡니다.
3. 첫 박을 자동 추정하려면 Offset을 자동으로 둡니다. 직접 지정하려면 초 단위 값을 입력합니다.
4. 한 줄 박 수는 기본 8박입니다.
5. **분석 시작 및 결과 출력**을 누릅니다.
6. 분석이 끝나면 결과 선택 상자에서 파일을 선택합니다.
7. 박별 **최종 판정**을 `○ 반주` 또는 `● 보컬`로 수정합니다.
8. **수정한 박자 판정 저장 및 TXT/SRT/CSV 다시 출력**을 누릅니다.

## 표시 규칙

| 기호 | 의미 |
|---|---|
| `●` | 해당 박에 보컬이 있다고 추정 또는 직접 판정 |
| `○` | 해당 박은 반주로 판정 |
| `·` | 마지막 줄의 곡 종료 이후 빈 박 |

보컬이 한 박의 일부 구간에만 등장하더라도 해당 박 전체를 `●`로 표시합니다.

## 결과 파일

각 원본 미디어 파일이 있는 폴더 아래 `output_timecodes` 폴더에 생성됩니다.

- `*_가사지용_8박격자.txt`: 가사지 제작용 박자 격자
- `*_보컬마커.srt`: 줄 단위 타임코드 및 박자 표시
- `*_박자데이터.csv`: 박 번호, 초 단위 시간, 타임코드, 최종 판정, 에너지

## 파일별 BPM/Offset 설정 예시

원본 파일이 있는 폴더에 `bpm.json`을 둘 수 있습니다.

```json
{
  "song1.mp4": { "bpm": 128, "offset": 2.35 },
  "song2.wav": { "bpm": null, "offset": null }
}
```

현재 GUI의 설정 저장 옵션은 선택한 파일들에 대한 공통 BPM/Offset 값을 폴더별 설정 파일에 기록합니다.

## 분석 방식과 한계

- BPM은 librosa의 비트 추정 결과를 바탕으로 계산하며, 반박/두 배로 추정된 값은 70~180 범위로 접어 보정합니다.
- 보컬/반주 판정은 AI 보컬 분리가 아니라 하모닉 성분의 300~3400Hz 평균 에너지를 이용한 **초안용 휴리스틱**입니다. 악기, 코러스, 함성 등이 보컬로 잡힐 수 있습니다.
- 곡 전체에 일정한 BPM이 유지된다고 가정합니다. 템포 변화나 루바토가 있는 곡은 수동 검수가 필요합니다.
- 영상은 FFmpeg로 오디오를 추출해 분석합니다. 현재 GUI에는 영상 미리보기와 파형 편집 기능이 없습니다.
- 이 저장소는 Python 소스 실행 버전입니다. 독립 실행형 EXE는 아직 제공하지 않습니다.

## 개발 로드맵

- [x] Windows용 PySide6 GUI 기본 구성
- [x] 단일/일괄 파일 분석
- [x] BPM 및 Offset 입력
- [x] 박 단위 보컬/반주 수동 검수
- [x] TXT / SRT / CSV 출력
- [ ] 파형 표시 및 파형 클릭으로 첫 박 지정
- [ ] 영상 미리보기와 재생 위치 연동
- [ ] 편집 판정 및 프로젝트 설정 재호출
- [ ] 보컬 분리 모델 연동
- [ ] PyInstaller 기반 EXE 패키징

## 프로젝트 문서 및 작업 기록

- [프로젝트 목표 및 요구사항](docs/PROJECT_SPEC.md)
- [작업 일지](docs/WORK_LOG.md)
- [AI 작업 전후 기록 규칙](docs/AI_WORK_PROTOCOL.md)
- [Windows 실행 문제 해결](docs/WINDOWS_TROUBLESHOOTING.md)

프로젝트의 코드/문서 변경은 작업 전후로 `docs/WORK_LOG.md`에 기록합니다. AI 작업 기록 규칙은 `docs/AI_WORK_PROTOCOL.md`를 따릅니다.

## 프로젝트 구조

```text
Beat-Grid-Analyzer/
├─ beatgrid/
│  ├─ __init__.py
│  ├─ analyzer.py
│  └─ gui.py
├─ .gitignore
├─ main.py
├─ requirements.txt
├─ run_windows.bat
└─ README.md
```
