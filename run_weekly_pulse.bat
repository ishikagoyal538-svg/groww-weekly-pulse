@echo off
cd /d "%~dp0"
python "%~dp0run_weekly_pulse.py"
if errorlevel 1 pause
