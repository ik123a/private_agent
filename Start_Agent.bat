@echo off
title Private Agent Launcher
echo ===================================================
echo             Starting Private Agent...
echo ===================================================
echo.

:: Change directory to the project folder
cd /d "C:\Users\SKV\Desktop\private_agent"

:: Start default web browser to the local agent URL
echo Launching browser to http://127.0.0.1:8002/
start "" "http://127.0.0.1:8002/"
echo.

:: Run the FastAPI app using the configured conda environment Python executable
echo Running Private Agent server...
"C:\Users\SKV\.conda\envs\py310\python.exe" -m backend.api.main

pause
