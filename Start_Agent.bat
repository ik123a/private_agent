@echo off
setlocal
title Private Agent Launcher
pushd "%~dp0" || exit /b 1
if exist "%~dp0.venv\Scripts\python.exe" (
    set "AGENT_PYTHON=%~dp0.venv\Scripts\python.exe"
) else (
    where python >nul 2>nul
    if errorlevel 1 (
        echo Python not found. Create .venv or add Python to PATH.
        popd
        exit /b 1
    )
    set "AGENT_PYTHON=python"
)
echo Starting Private Agent at http://127.0.0.1:8002/
"%AGENT_PYTHON%" -m backend.api.main %*
set "AGENT_EXIT=%ERRORLEVEL%"
popd
exit /b %AGENT_EXIT%
