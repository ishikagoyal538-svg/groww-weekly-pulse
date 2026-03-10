@echo off
title Groww Weekly Pulse
cd /d "%~dp0"
echo Current folder: %CD%
echo.
echo Running pipeline...
python "%~dp0run_weekly_pulse.py"
echo.
echo Exit code: %errorlevel%
echo.
pause
