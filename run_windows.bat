@echo off
setlocal
cd /d "%~dp0"

echo ==========================================
echo Beat Grid Analyzer - Windows Launcher
echo ==========================================
echo.

where py >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Python Launcher was not found.
  echo Install Python 3.13 64-bit or newer and try again.
  goto :error
)

echo [INFO] Checking the latest installed Python 3 runtime...
py -3 --version
if errorlevel 1 (
  echo [ERROR] No Python 3 runtime was found by the Python Launcher.
  echo Installed Python versions:
  py -0p
  goto :error
)

py -3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 13) and sys.maxsize > 2**32 else 1)" >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Python 3.13 64-bit or newer is required.
  echo The selected Python 3 runtime is too old, 32-bit, or unavailable.
  echo Installed Python versions:
  py -0p
  goto :error
)

if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 13) and sys.maxsize > 2**32 else 1)" >nul 2>nul
  if errorlevel 1 (
    echo [INFO] Existing .venv is below Python 3.13, 32-bit, or unusable.
    echo [INFO] Recreating the project virtual environment...
    rmdir /s /q ".venv"
    if errorlevel 1 goto :error
  ) else (
    echo [INFO] Reusing the existing compatible .venv.
  )
) else (
  if exist ".venv" (
    echo [INFO] Removing an incomplete project virtual environment...
    rmdir /s /q ".venv"
    if errorlevel 1 goto :error
  )
)

if not exist ".venv\Scripts\python.exe" (
  echo [INFO] Creating project virtual environment...
  py -3 -m venv .venv
  if errorlevel 1 goto :error
)

if not exist ".venv\Scripts\python.exe" (
  echo [ERROR] Virtual environment creation failed. Python executable is missing.
  goto :error
)

".venv\Scripts\python.exe" -c "import sys; print('[INFO] Virtual environment Python:', sys.version.split()[0])"
".venv\Scripts\python.exe" -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 13) and sys.maxsize > 2**32 else 1)"
if errorlevel 1 (
  echo [ERROR] The created virtual environment does not meet Python 3.13 64-bit or newer.
  goto :error
)

echo.
echo [INFO] Updating pip...
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto :error

echo.
echo [INFO] Installing project requirements...
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto :error

echo.
echo [INFO] Starting Beat Grid Analyzer...
".venv\Scripts\python.exe" main.py
if errorlevel 1 goto :error

echo.
echo [INFO] Program closed.
exit /b 0

:error
echo.
echo [ERROR] Setup or launch failed. The details are shown above.
echo Please take a screenshot of this window and share it.
pause
exit /b 1
