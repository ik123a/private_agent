@echo off
setlocal
title Private Agent Launcher
pushd "%~dp0" || exit /b 1

set "AGENT_PYTHON="
if exist "%~dp0.venv\Scripts\python.exe" (
    set "AGENT_PYTHON=%~dp0.venv\Scripts\python.exe"
) else (
    where py >nul 2>nul
    if not errorlevel 1 (
        py -3.10 -c "import sys" >nul 2>nul
        if not errorlevel 1 (
            set "AGENT_PYTHON=py -3.10"
        )
    )
)

if not defined AGENT_PYTHON (
    where python >nul 2>nul
    if errorlevel 1 (
        echo FAIL: Neither .venv\Scripts\python.exe, py -3.10, nor python on PATH was found.
        echo Install Python 3.10+ and run: python -m venv .venv ^&^& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
        popd
        exit /b 1
    )
    set "AGENT_PYTHON=python"
)

if not exist "%~dp0data" mkdir "%~dp0data"

if /I "%~1"=="--doctor" (
    call %AGENT_PYTHON% "%~dp0scripts\doctor.py" %2 %3 %4 %5 %6 %7 %8 %9
    set "DOCTOR_EXIT=%ERRORLEVEL%"
    popd
    exit /b %DOCTOR_EXIT%
)

if /I "%~1"=="--cli" (
    call %AGENT_PYTHON% "%~dp0scripts\cli.py" %2 %3 %4 %5 %6 %7 %8 %9
    set "CLI_EXIT=%ERRORLEVEL%"
    popd
    exit /b %CLI_EXIT%
)

if /I "%~1"=="--terminal" (
    call %AGENT_PYTHON% "%~dp0scripts\cli.py" terminal %2 %3 %4 %5 %6 %7 %8 %9
    set "TERMINAL_EXIT=%ERRORLEVEL%"
    popd
    exit /b %TERMINAL_EXIT%
)

call %AGENT_PYTHON% "%~dp0scripts\preflight.py"
set "PREFLIGHT_EXIT=%ERRORLEVEL%"
if not "%PREFLIGHT_EXIT%"=="0" (
    popd
    exit /b %PREFLIGHT_EXIT%
)

if /I "%~1"=="--preflight" (
    popd
    exit /b 0
)

echo Starting Private Agent at http://127.0.0.1:8002/
call %AGENT_PYTHON% -m backend.api.main %*
set "AGENT_EXIT=%ERRORLEVEL%"
popd
exit /b %AGENT_EXIT%
