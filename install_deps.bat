@echo off
cd /d "%~dp0"
echo Installing dependencies (including google-generativeai)...
py -m pip install -r requirements.txt
if errorlevel 1 (
    python -m pip install -r requirements.txt
)
if errorlevel 1 (
    echo.
    echo If both failed, run one of these manually:
    echo   py -m pip install google-generativeai
    echo   python -m pip install google-generativeai
    pause
    exit /b 1
)
echo.
echo Done. Run: python phase_2_themes_and_note\test_llm.py
pause
