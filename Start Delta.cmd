@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv311\Scripts\python.exe" (
    echo Missing the Delta Python environment. See README.md for setup.
    pause
    exit /b 1
)
".venv311\Scripts\python.exe" tools\delta_assistant.py --open
if errorlevel 1 pause
