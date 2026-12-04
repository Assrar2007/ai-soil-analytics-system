@echo off
REM One-time setup for Windows. Run this from the project folder by double-clicking it.
setlocal
cd /d "%~dp0"

echo ============================================
echo  Soil Analytics - setup
echo ============================================
echo.

python --version >nul 2>&1
if errorlevel 1 (
  echo [X] Python was not found on PATH.
  echo     Install Python 3.10 or newer from python.org and tick
  echo     "Add python.exe to PATH" during installation.
  pause
  exit /b 1
)
echo [OK] Python found:
python --version

if not exist venv (
  echo [..] Creating virtual environment in venv\
  python -m venv venv
  if errorlevel 1 (
    echo [X] Could not create the virtual environment.
    pause
    exit /b 1
  )
) else (
  echo [OK] Virtual environment already exists
)

echo [..] Installing dependencies ^(this can take a few minutes^)
venv\Scripts\python.exe -m pip install --upgrade pip --quiet
venv\Scripts\python.exe -m pip install -r requirements-dev.txt
if errorlevel 1 (
  echo [X] Installing dependencies failed. Check your internet connection and the message above.
  pause
  exit /b 1
)
echo [OK] Dependencies installed

if not exist .env (
  copy /Y .env.example .env >nul
  echo [OK] Created .env from .env.example
  echo.
  echo  NEXT STEP: open .env in Notepad and set your PostgreSQL password
  echo  in DATABASE_URL and TEST_DATABASE_URL, then run run.bat
) else (
  echo [OK] .env already exists ^(left unchanged^)
)

echo.
echo Setup finished. Create the databases ^(see README section 3^), then run run.bat
echo.
pause
