@echo off
REM One-click launcher for the Skill Radar dashboard.
REM Run from anywhere: scripts resolves the project directory automatically.
cd /d "%~dp0"
python -m streamlit run web/app.py
