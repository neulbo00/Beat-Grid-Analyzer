@echo off
setlocal
cd /d "%~dp0"

echo ==========================================
echo Beat Grid Analyzer - Windows Launcher
echo ==========================================
echo.

where py >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Python Launcher (py) was not found.
  echo Install Python 3.13 64-bit and try again.
  goto :error
)

py -3.13 --version >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Python 3.13 was not found by the Python Launcher.
  echo Installed Python versions:
  py -0p
  echo.
  echo This project launcher currently requires Python 3.13 64-bit.
  goto :error
)

if not exist ".venv\Scripts\python.exe" (
  if exist ".venv" (
    echo [INFO] Removing an incomplete project virtual environment...
    rmdir /s /q ".venv"
    if errorlevel 1 goto :error
  )
  echo [INFO] Creating project virtual environment with Python 3.13...
  py -3.13 -m venv .venv
  if errorlevel 1 goto :error
)

if not exist ".venv\Scripts\python.exe" (
  echo [ERROR] Virtual environment creation failed. Python executable is missing.
  goto :error
)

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
