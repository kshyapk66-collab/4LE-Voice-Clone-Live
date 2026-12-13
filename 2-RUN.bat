@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title 4LE Voice Clone Live

if not exist "venv\Scripts\python.exe" (
    echo Pehle 1-INSTALL.bat chalao. Install ke bina app nahi khulegi.
    pause
    exit /b 1
)
if not exist "seed-vc\real-time-gui.py" (
    echo Engine folder nahi mila. Pehle 1-INSTALL.bat chalao.
    pause
    exit /b 1
)
if not exist "logs" mkdir logs

REM Desktop window kholo, console peeche nahi dikhega.
REM Error logs\launcher.log aur logs\engine.log me jayenge.
if exist "venv\Scripts\pythonw.exe" (
    start "" "venv\Scripts\pythonw.exe" "app\launcher.py"
) else (
    start "" "venv\Scripts\python.exe" "app\launcher.py"
)
exit /b 0
