@echo off
REM Run the automated test suite (needs the test database from README section 3).
setlocal
cd /d "%~dp0"

if not exist venv\Scripts\python.exe (
  echo [X] No virtual environment found. Run setup.bat first.
  pause
  exit /b 1
)
venv\Scripts\python.exe -m pytest backend/tests -v
pause
