#!/usr/bin/env bash
# Double-click this (or run "./run_gui.sh") to open the Facebook Reels
# Downloader window. Works on Linux and macOS.
set -e
cd "$(dirname "$0")"

if [ ! -d venv ]; then
    echo "First-time setup: creating a virtual environment and installing requirements..."
    python3 -m venv venv
    ./venv/bin/python -m pip install --upgrade pip -q
    ./venv/bin/python -m pip install -r requirements.txt -q
fi

./venv/bin/python gui.py
