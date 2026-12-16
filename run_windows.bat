@echo off
setlocal
cd /d "%~dp0"
set "LOG_DIR=%LOCALAPPDATA%\BeatGridAnalyzer\logs"
if not defined LOCALAPPDATA set "LOG_DIR=%USERPROFILE%\AppData\Local\BeatGridAnalyzer\logs"
if not exist "%LOG_DIR%" mkdir "%LOG_DIR%" 2>nul
if not exist "%LOG_DIR%" (
  set "LOG_DIR=%TEMP%\BeatGridAnalyzer\logs"
  if not exist "%LOG_DIR%" mkdir "%LOG_DIR%" 2>nul
)
if not exist "%LOG_DIR%" (
  if not "%BGA_HIDDEN_LAUNCH%"=="1" (
    powershell -NoProfile -ExecutionPolicy Bypass -Command "Add-Type -AssemblyName PresentationFramework; [System.Windows.MessageBox]::Show('로그 폴더를 만들 수 없어 프로그램을 실행하지 못했습니다. 사용자 폴더 권한과 디스크 여유 공간을 확인해 주세요.','Beat Grid Analyzer 실행 오류','OK','Error') | Out-Null" >nul 2>nul
  )
  exit /b 1
)
set "LOG_FILE=%LOG_DIR%\launcher.log"

call :main >> "%LOG_FILE%" 2>&1
set "RESULT=%ERRORLEVEL%"
if not "%RESULT%"=="0" (
  if not "%BGA_HIDDEN_LAUNCH%"=="1" (
    set "BGA_LOG_FILE=%LOG_FILE%"
    powershell -NoProfile -ExecutionPolicy Bypass -Command "Add-Type -AssemblyName PresentationFramework; $p=$env:BGA_LOG_FILE; [System.Windows.MessageBox]::Show(('Beat Grid Analyzer 실행 준비에 실패했습니다.' + [Environment]::NewLine + [Environment]::NewLine + '상세 기록: ' + $p),'Beat Grid Analyzer 실행 오류','OK','Error') | Out-Null" >nul 2>nul
  )
)
exit /b %RESULT%

:main
echo ==========================================
echo Beat Grid Analyzer - Windows Launcher
echo ==========================================
echo Log: "%LOG_FILE%"
echo.
where py >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Python Launcher was not found. Install Python 3.13 64-bit or newer.
  exit /b 1
)
echo [INFO] Checking the latest installed Python 3 runtime...
py -3 --version
if errorlevel 1 (
  echo [ERROR] No Python 3 runtime was found by the Python Launcher.
  py -0p
  exit /b 1
)
py -3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 13) and sys.maxsize > 2**32 else 1)" >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Python 3.13 64-bit or newer is required.
  py -0p
  exit /b 1
)
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 13) and sys.maxsize > 2**32 else 1)" >nul 2>nul
  if errorlevel 1 (
    echo [INFO] Existing .venv is below Python 3.13, 32-bit, or unusable. Recreating it...
    rmdir /s /q ".venv"
    if errorlevel 1 exit /b 1
  ) else (
    echo [INFO] Reusing the existing compatible .venv.
  )
) else (
  if exist ".venv" (
    echo [INFO] Removing an incomplete project virtual environment...
    rmdir /s /q ".venv"
    if errorlevel 1 exit /b 1
  )
)
if not exist ".venv\Scripts\python.exe" (
  echo [INFO] Creating project virtual environment...
  py -3 -m venv .venv
  if errorlevel 1 exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  echo [ERROR] Virtual environment creation failed. Python executable is missing.
  exit /b 1
)
if not exist ".venv\Scripts\pythonw.exe" (
  echo [ERROR] pythonw.exe is missing from the project virtual environment.
  exit /b 1
)
".venv\Scripts\python.exe" -c "import sys; print('[INFO] Virtual environment Python:', sys.version.split()[0])"
".venv\Scripts\python.exe" -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 13) and sys.maxsize > 2**32 else 1)"
if errorlevel 1 (
  echo [ERROR] The created virtual environment does not meet Python 3.13 64-bit or newer.
  exit /b 1
)
echo.
if "%BGA_FORCE_INSTALL%"=="1" goto install_requirements
".venv\Scripts\python.exe" -c "import PySide6, librosa, numpy, soundfile, psutil" >nul 2>nul
if not errorlevel 1 (
  echo [INFO] Required packages are already available. Skipping pip install.
  goto requirements_ready
)
:install_requirements
echo [INFO] Installing project requirements...
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 exit /b 1
:requirements_ready
echo.
echo [INFO] Starting Beat Grid Analyzer without a console...
".venv\Scripts\pythonw.exe" main.py
if errorlevel 1 (
  echo [ERROR] The GUI process returned a failure exit code.
  exit /b 1
)
echo [INFO] Program closed.
exit /b 0
