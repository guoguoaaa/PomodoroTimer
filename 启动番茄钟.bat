@echo off
cd /d "%~dp0"
python pomodoro.py
if errorlevel 1 (
    py -3 pomodoro.py
)
if errorlevel 1 (
    echo.
    echo [ERROR] Failed to start Pomodoro Timer.
    echo Please install Python 3.8+ from https://www.python.org/downloads/
    echo During install, check "Add Python to PATH"
    echo.
    pause
)
