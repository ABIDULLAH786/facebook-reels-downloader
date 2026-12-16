@echo off
REM Double-click this to open the Facebook Reels Downloader window on Windows.
cd /d "%~dp0"

if not exist venv (
    echo First-time setup: creating a virtual environment and installing requirements...
    python -m venv venv
    venv\Scripts\python -m pip install --upgrade pip -q
    venv\Scripts\python -m pip install -r requirements.txt -q
)

venv\Scripts\python gui.py
pause
