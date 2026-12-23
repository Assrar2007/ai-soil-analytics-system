@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo ====================================================================
echo   Soil Analytics - load demonstration data
echo ====================================================================
echo.

rem ---- find a Python ------------------------------------------------
rem No parenthesised IF blocks anywhere in this file: the project folder
rem name contains "(11)", and a closing bracket inside a parenthesised
rem block ends it early. That bug cost us an evening once already.

set "PY="
py -3 --version >nul 2>&1
if not errorlevel 1 set "PY=py -3"
if defined PY goto havepy

python --version >nul 2>&1
if not errorlevel 1 set "PY=python"
if defined PY goto havepy

echo Python was not found on this computer.
echo Install it from https://python.org and tick "Add Python to PATH".
goto theend

:havepy
echo Using Python: %PY%
%PY% -c "import httpx" >nul 2>&1
if not errorlevel 1 goto haveclient
echo Installing httpx (one time only)...
%PY% -m pip install httpx
%PY% -c "import httpx" >nul 2>&1
if errorlevel 1 goto nohttpx

:haveclient
echo.
echo Which deployment do you want to fill?
echo    1   Azure    https://soil-analytics.eastasia.cloudapp.azure.com
echo    2   Render   https://soil-analytics.onrender.com
echo.
set "CHOICE="
set /p "CHOICE=Enter 1 or 2: "

set "URL="
if "%CHOICE%"=="1" set "URL=https://soil-analytics.eastasia.cloudapp.azure.com"
if "%CHOICE%"=="2" set "URL=https://soil-analytics.onrender.com"
if not defined URL goto badchoice

echo.
echo The demo account is created if it does not already exist.
set "EMAIL="
set /p "EMAIL=Email for the demo account: "
if not defined EMAIL goto noemail

set "PASSWORD="
set /p "PASSWORD=Password: "
if not defined PASSWORD goto nopassword

echo.
set "RESETQ="
set /p "RESETQ=Delete this account's existing farms and tests first? (y/N): "
set "EXTRA="
if /i "%RESETQ%"=="y" set "EXTRA=--reset"

echo.
echo Seeding %URL% ...
echo.
%PY% "tools\seed_presentation_data.py" --url "%URL%" --email "%EMAIL%" --password "%PASSWORD%" %EXTRA%

echo.
echo ====================================================================
echo   Done. Open %URL% and log in as %EMAIL%
echo ====================================================================
goto theend

:badchoice
echo.
echo That was not 1 or 2. Run this again.
goto theend

:noemail
echo.
echo No email entered. Run this again.
goto theend

:nopassword
echo.
echo No password entered. Run this again.
goto theend

:nohttpx
echo.
echo httpx could not be installed. Try manually:
echo    %PY% -m pip install httpx
goto theend

:theend
echo.
pause
endlocal
