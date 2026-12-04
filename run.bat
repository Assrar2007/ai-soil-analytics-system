@echo off
REM Start the Soil Analytics server. Close this window or press Ctrl+C to stop.
setlocal
cd /d "%~dp0"

if not exist venv\Scripts\python.exe (
  echo [X] No virtual environment found. Run setup.bat first.
  pause
  exit /b 1
)
if not exist .env (
  echo [X] No .env file found. Run setup.bat first, then set your database password in .env.
  pause
  exit /b 1
)

echo Starting Soil Analytics...
echo Open http://127.0.0.1:8000 in your browser.
echo.
venv\Scripts\python.exe run.py
pause
