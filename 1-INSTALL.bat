@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title 4LE Voice Clone Live - Install

echo ============================================================
echo   4LE VOICE CLONE LIVE - INSTALL
echo   Engine: Seed-VC tiny realtime model (GPL-3.0)
echo   Pehli baar internet lagega. Total download lagbhag 5-7 GB.
echo   Tumhari voice kahin upload nahi hogi, sab local hai.
echo ============================================================
echo.

REM ---------- GPU check ----------
echo [1/8] GPU check ho raha hai...
where nvidia-smi >nul 2>nul
if errorlevel 1 (
    echo   WARNING: nvidia-smi nahi mila. NVIDIA driver install hai ya nahi check karo.
    echo   Bina GPU ke live voice bahut slow chalegi. Install phir bhi aage badh raha hai.
) else (
    nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
)
echo.

REM ---------- Python 3.11 ----------
echo [2/8] Python 3.11 check ho raha hai...
py -3.11 --version >nul 2>nul
if errorlevel 1 (
    echo   Python 3.11 nahi mila. winget se install kar raha hu...
    winget install -e --id Python.Python.3.11 --accept-package-agreements --accept-source-agreements
    py -3.11 --version >nul 2>nul
    if errorlevel 1 (
        echo.
        echo   ERROR: Python 3.11 install nahi ho paya.
        echo   PC restart karke ye file dobara chalao, ya python.org se
        echo   Python 3.11 khud install karo - "Add python.exe to PATH" tick karke.
        pause
        exit /b 1
    )
)
py -3.11 --version
echo.

REM ---------- Git ----------
echo [3/8] Git check ho raha hai...
where git >nul 2>nul
if errorlevel 1 (
    echo   Git nahi mila. winget se install kar raha hu...
    winget install -e --id Git.Git --accept-package-agreements --accept-source-agreements
    where git >nul 2>nul
    if errorlevel 1 (
        echo.
        echo   ERROR: Git install nahi ho paya. PC restart karke dobara chalao.
        pause
        exit /b 1
    )
)
git --version
echo.

REM ---------- venv ----------
echo [4/8] Python environment (venv) ban raha hai...
if not exist "venv\Scripts\python.exe" (
    py -3.11 -m venv venv
    if errorlevel 1 (
        echo   ERROR: venv nahi bana. Upar wala error dekho.
        pause
        exit /b 1
    )
) else (
    echo   venv pehle se hai, wahi use hoga.
)
call "venv\Scripts\activate.bat"
python -m pip install --upgrade pip
if errorlevel 1 goto :fail
echo.

REM ---------- PyTorch CUDA ----------
echo [5/8] PyTorch CUDA install ho raha hai - GTX 1660 Super ke liye cu121 build.
echo   Ye bada download hai, time lagega. Window band mat karo.
python -m pip install torch==2.4.0 torchvision==0.19.0 torchaudio==2.4.0 --index-url https://download.pytorch.org/whl/cu121
if errorlevel 1 goto :fail
echo.

REM ---------- Seed-VC repo ----------
echo [6/8] Seed-VC engine download ho raha hai...
if exist "seed-vc\real-time-gui.py" (
    echo   seed-vc folder pehle se hai, dobara download nahi kar raha.
) else (
    git clone https://github.com/Plachtaa/seed-vc.git seed-vc
    if errorlevel 1 goto :fail
    pushd seed-vc
    git checkout 51383efd921027683c89e5348211d93ff12ac2a8
    popd
)
python "app\patch_autostart.py" "seed-vc"
if errorlevel 1 (
    echo   NOTE: Auto-start patch nahi laga. Engine chalega, lekin uski window me
    echo   "Start Voice Conversion" button khud dabana padega.
)
echo.

REM ---------- Baaki dependencies ----------
echo [7/8] Baaki zaroori libraries install ho rahi hain...
python -m pip install -r "app\requirements-4le.txt"
if errorlevel 1 goto :fail
echo.

REM ---------- Model download ----------
echo [8/8] Voice model files download ho rahi hain - lagbhag 1.5-2 GB.
python "app\download_models.py"
if errorlevel 1 goto :fail
echo.

echo ============================================================
echo   INSTALL HO GAYA
echo.
echo   Ek aur cheez - VB-CABLE (Discord/OBS route ke liye):
echo   Official site: https://vb-audio.com/Cable/
echo   Wahan se VB-CABLE download karke install karo, PC restart karo.
echo   iPhone cable route ke liye VB-CABLE zaroori nahi hai.
echo.
echo   Ab 2-RUN.bat chalao.
echo ============================================================
pause
exit /b 0

:fail
echo.
echo ============================================================
echo   ERROR: Install beech me ruk gaya. Upar wala error padho.
echo   Aam wajah: internet band, disk full, ya antivirus ne roka.
echo   Theek karke 1-INSTALL.bat dobara chalao - jo ho chuka hai
echo   wo dobara download nahi hoga.
echo ============================================================
pause
exit /b 1
