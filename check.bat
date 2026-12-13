@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title 4LE Voice Clone Live - Check

echo ============================================================
echo   4LE VOICE CLONE LIVE - SAB THEEK HAI YA NAHI, CHECK
echo ============================================================
echo.

echo [GPU]
where nvidia-smi >nul 2>nul
if errorlevel 1 (
    echo   nvidia-smi NAHI mila - NVIDIA driver check karo.
) else (
    nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader
)
echo.

echo [Python 3.11]
py -3.11 --version 2>nul
if errorlevel 1 echo   Python 3.11 NAHI mila - 1-INSTALL.bat chalao.
echo.

echo [venv + PyTorch + CUDA]
if exist "venv\Scripts\python.exe" (
    "venv\Scripts\python.exe" -c "import torch; print('  torch', torch.__version__); print('  CUDA available:', torch.cuda.is_available()); print('  GPU:', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'nahi mila')"
    if errorlevel 1 echo   torch import FAIL - 1-INSTALL.bat dobara chalao.
) else (
    echo   venv NAHI mila - 1-INSTALL.bat chalao.
)
echo.

echo [Engine files]
if exist "seed-vc\real-time-gui.py" (echo   seed-vc\real-time-gui.py  OK) else (echo   seed-vc engine NAHI mila)
if exist "seed-vc\configs" (echo   seed-vc\configs           OK) else (echo   seed-vc\configs NAHI mila)
findstr /c:"FOURLE_AUTOSTART" "seed-vc\real-time-gui.py" >nul 2>nul
if errorlevel 1 (
    echo   auto-start patch NAHI laga - engine window me Start khud dabana padega.
) else (
    echo   auto-start patch          OK
)
echo.

echo [Model files]
dir /s /b "seed-vc\checkpoints\*.pth" 2>nul | findstr /i "DiT_uvit" >nul
if errorlevel 1 (
    echo   Tiny model NAHI mila - 1-INSTALL.bat ka last step dobara chalao.
) else (
    echo   Seed-VC tiny model        OK
)
echo.

echo [Reference voice]
if exist "reference\my_voice.wav" (echo   reference\my_voice.wav    OK) else (echo   reference voice NAHI mili)
echo.

echo [Audio devices]
if exist "venv\Scripts\python.exe" (
    "venv\Scripts\python.exe" -m sounddevice
    if errorlevel 1 echo   sounddevice FAIL - 1-INSTALL.bat dobara chalao.
) else (
    echo   venv nahi hai, devices check nahi ho paye.
)
echo.
echo Upar ki list me "CABLE Input" dikhe to VB-CABLE install hai.
echo USB sound card dikhe to iPhone cable route ready hai.
echo.
pause
exit /b 0
