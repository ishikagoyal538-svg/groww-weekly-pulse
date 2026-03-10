@echo off
cd /d "%~dp0"
if not exist "phase_3_email_and_artifacts\send_via_smtp.py" (
    echo ERROR: send_via_smtp.py not found in phase_3_email_and_artifacts
    pause
    exit /b 1
)
python phase_3_email_and_artifacts\send_via_smtp.py %*
pause
