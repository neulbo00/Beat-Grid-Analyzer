# Windows 실행 문제 해결

## 증상: 검정 창이 반복해서 열리고 닫힘
정상 동작이 아니다. 실행 방식, 바로가기/재실행 설정, Python Launcher 및 Python 3.13 설치 상태, 의존성 설치 오류 등을 확인해야 한다. 오류 문구를 확보하기 전에는 원인을 확정하지 않는다.

## 1. 반복 실행 중지
열려 있는 반복 창을 닫는다. 작업 관리자에서 반복 실행되는 `cmd.exe`, `powershell.exe`, `python.exe` 프로세스가 남아 있다면 실행 상황을 확인하고 종료한다.

## 2. PowerShell에서 Python 설치 확인
프로젝트 폴더에서 PowerShell을 열고 실행한다.

```powershell
py -0p
```

Python 3.13 64-bit 설치 경로가 목록에 있는지 확인한다.

## 3. 배치 파일을 유지한 채 오류 확인
같은 폴더에서 다음을 실행한다.

```powershell
cmd /k run_windows.bat
```

`/k` 옵션은 명령 실행 후 창을 유지해 오류 메시지를 확인하기 위한 것이다. 마지막 오류 메시지 전체를 기록한다.

## 4. 수동 설치 및 실행으로 단계 분리
프로젝트 폴더에서 아래 명령을 한 줄씩 실행한다.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

PowerShell 실행 정책으로 가상환경 활성화가 차단되면 활성화 단계는 건너뛰고 가상환경의 Python을 직접 호출한다.

```powershell
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

## 진단 시 수집할 정보
- `py -0p` 출력
- `cmd /k run_windows.bat` 실행 후 전체 오류 문구
- Windows 버전
- 프로젝트 폴더 경로 및 다운로드/압축 해제 여부

## 참고
- 영상 파일 분석에는 FFmpeg가 별도로 필요하다.
- 현재 배치 파일은 Python Launcher의 `py -3.13`을 사용한다. Python 3.13이 없거나 Launcher가 해당 버전을 찾지 못하면 설치 단계에서 실패할 수 있다.
- 실행 창이 반복적으로 다시 나타나는 현상은 배치 파일 자체의 정상 동작으로 설계된 것이 아니다. 바로가기나 외부 자동 재실행 설정이 있는지도 확인해야 한다.
