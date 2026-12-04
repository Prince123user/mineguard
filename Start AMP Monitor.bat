@echo off
rem Starts the AMP Compliance Risk Monitor. Keep this window open while using the system.
rem MySQL must be running (XAMPP Control Panel).
cd /d "%~dp0"
start "" http://localhost:8000
".venv\Scripts\python.exe" serve.py
pause
