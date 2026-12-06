@echo off
setlocal
cd /d "%~dp0"

set "PY_EXE=python"
if exist ".venv\Scripts\python.exe" (
    set "PY_EXE=.venv\Scripts\python.exe"
) else if exist "venv\Scripts\python.exe" (
    set "PY_EXE=venv\Scripts\python.exe"
)

netstat -ano 2>nul | findstr /R /C:":8000 .*LISTENING" >nul
if %errorlevel%==0 (
    echo OmniVLA is already running on http://127.0.0.1:8000
    if exist "overlay-app\node_modules\electron\dist\electron.exe" (
        start "" "overlay-app\node_modules\electron\dist\electron.exe" "console-app"
        start "" "overlay-app\node_modules\electron\dist\electron.exe" "overlay-app"
    ) else (
        start "" "http://127.0.0.1:8000"
    )
    exit /b 0
)

title OmniVLA Local Server
echo Starting OmniVLA desktop app...
"%PY_EXE%" -u run_agent_gui.py
if errorlevel 1 (
    echo.
    echo OmniVLA exited with an error. Press any key to close...
    pause >nul
)
