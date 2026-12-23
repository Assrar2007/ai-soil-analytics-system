@echo off
REM ============================================================================
REM  Push this project to GitHub.
REM
REM  Run this from the folder extracted from the zip. It clones the repository
REM  beside that folder, mirrors these files in, refuses to continue if a
REM  secret is about to be committed, then commits and pushes.
REM
REM  Your .env is never copied and never committed. The script checks twice.
REM
REM  NOTE ON STYLE: this file deliberately uses `goto` labels instead of
REM  parenthesised if-blocks. A folder name containing a bracket - such as
REM  "AI_Soil_Analytics_System (9)", which is what Windows calls the ninth
REM  download of the same zip - closes a parenthesised block early and the
REM  script dies with "was unexpected at this time". Labels have no such
REM  problem.
REM ============================================================================
setlocal EnableExtensions
cd /d "%~dp0"

set "REPO_URL=https://github.com/Assrar2007/ai-soil-analytics-system.git"

REM Resolve the parent folder to a full path, so no ".." survives into a
REM command line where a bracket could be mis-parsed.
for %%I in ("%~dp0..") do set "PARENT=%%~fI"
set "WORK=%PARENT%\soil-push"

echo.
echo  Source : %CD%
echo  Target : %WORK%
echo  Repo   : %REPO_URL%
echo.

where git >nul 2>&1
if errorlevel 1 goto :no_git

REM --- 1. Clone, or refresh an existing clone ---------------------------------
if exist "%WORK%\.git" goto :reuse

echo  [1/5] Cloning...
git clone "%REPO_URL%" "%WORK%"
if errorlevel 1 goto :clone_failed
goto :copy

:reuse
echo  [1/5] Reusing the clone at %WORK%
pushd "%WORK%"
git fetch origin
git reset --hard origin/main >nul 2>&1
popd

REM --- 2. Mirror the files in -------------------------------------------------
:copy
echo  [2/5] Copying files...
robocopy "%CD%" "%WORK%" /MIR /NFL /NDL /NJH /NJS /NP /XD .git venv storage __pycache__ .pytest_cache node_modules /XF .env *.pyc
REM Robocopy uses 0-7 for success; 8 and above are real failures.
if %ERRORLEVEL% GEQ 8 goto :copy_failed

REM --- 3. Stage, then refuse if a secret is staged -----------------------------
pushd "%WORK%"
echo  [3/5] Staging...
git add -A
if errorlevel 1 goto :stage_failed

git diff --cached --name-only > "%TEMP%\soil_staged.txt"

findstr /X /C:".env" "%TEMP%\soil_staged.txt" >nul
if not errorlevel 1 goto :secret_staged

echo.
echo  Files to be committed:
git diff --cached --stat
echo.

REM --- 4. Commit --------------------------------------------------------------
echo  [4/5] Committing...
git diff --cached --quiet
if not errorlevel 1 goto :nothing_to_do

git commit -m "Presentation demo data, Azure HTTPS config, phone layout fix, accurate model and voice status"
if errorlevel 1 goto :commit_failed

REM --- 5. Push ----------------------------------------------------------------
echo  [5/5] Pushing...
git push
if errorlevel 1 goto :push_failed

echo.
echo  ==========================================================================
echo   Pushed.
echo.
echo   Now open:
echo     https://github.com/Assrar2007/ai-soil-analytics-system/actions
echo.
echo   Two jobs run - "pytest" (254 tests) and "docker" (builds the image and
echo   runs it). About four minutes. Screenshot the result either way: a
echo   first-run failure is useful information, not a problem.
echo  ==========================================================================
echo.
popd
goto :done


REM ============================ failure messages ==============================

:no_git
echo  [X] Git is not installed, or not on PATH.
echo      Get it from https://git-scm.com/download/win then run this again.
goto :done

:clone_failed
echo.
echo  [X] Clone failed.
echo      If a browser sign-in window appeared, finish signing in and run this
echo      script again. Otherwise copy the message above and show it to Claude.
goto :done

:copy_failed
echo.
echo  [X] Copying failed with robocopy code %ERRORLEVEL%.
goto :done

:stage_failed
echo.
echo  [X] "git add" failed. Copy the message above and show it to Claude.
popd
goto :done

:secret_staged
echo.
echo  [X] STOPPED: .env is staged. It holds your database password and your
echo      Sarvam API key, and must never reach GitHub.
echo      Nothing was committed. Tell Claude this happened.
git reset >nul
popd
goto :done

:nothing_to_do
echo.
echo  Nothing has changed since the last push. Already up to date.
popd
goto :done

:commit_failed
echo.
echo  [X] Commit failed. If it says your identity is unknown, run these two
echo      lines, then run this script again:
echo.
echo        git config --global user.email "azizullahshabeena@gmail.com"
echo        git config --global user.name "Mohammed Assrarullah"
echo.
popd
goto :done

:push_failed
echo.
echo  [X] Push failed. Copy the message above and show it to Claude.
echo      If it mentions "rejected" or "non-fast-forward", do not force it -
echo      show Claude first.
popd
goto :done

:done
echo.
pause
endlocal
