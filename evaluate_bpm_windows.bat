@echo off
setlocal
cd /d "%~dp0"

echo ==========================================
echo Beat Grid Analyzer - BPM Evaluation
echo ==========================================
echo.

if not exist ".venv\Scripts\python.exe" (
  echo [ERROR] The project Python environment was not found.
  echo Run run_windows.bat once to create it, then retry.
  pause
  exit /b 1
)

".venv\Scripts\python.exe" "%~dp0tools\evaluate_bpm.py" %*
if errorlevel 1 (
  echo.
  echo [ERROR] BPM evaluation failed. Check the message above.
  pause
  exit /b 1
)

endlocal
