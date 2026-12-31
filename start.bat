@echo off
rem Windows: double click this file to install (only when needed) and run the application
cd /d "%~dp0"

python --version >nul 2>&1
if errorlevel 1 (
  echo Python is not found. Install Python 3.11 or newer from https://www.python.org/downloads/
  echo and tick "Add python.exe to PATH" during the installation.
) else (
  python setup\start.py
)
pause
