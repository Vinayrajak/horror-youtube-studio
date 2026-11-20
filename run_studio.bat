@echo off
title AI Horror Story Video Studio
cd /d "%~dp0"

echo ======================================================================
echo           🎬 AI HORROR STORY YOUTUBE VIDEO STUDIO 💀
echo ======================================================================
echo.
echo Starting local video production studio...
echo Opening dashboard in your web browser: http://localhost:8501
echo.

start "" cmd /c "timeout /t 2 /nobreak >nul & start http://localhost:8501"
".\venv\Scripts\python.exe" -m streamlit run horror_automation\app.py --server.port 8501

pause
