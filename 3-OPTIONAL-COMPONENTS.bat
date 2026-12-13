@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title 4LE Voice Clone Live - Optional Components

:menu
echo ============================================================
echo   4LE VOICE CLONE LIVE v2.0.0 - OPTIONAL COMPONENTS
echo   Har cheez official jagah se aayegi. Koi cracked cheez nahi.
echo   Jo chahiye wahi number dabao, ek-ek karke.
echo ============================================================
echo.
echo   1. iPhoneMirror (USB + WiFi mirroring, free open-source)
echo   2. uxplay-windows (sirf WiFi AirPlay mirroring, free)
echo   3. VB-CABLE (Discord/OBS virtual mic, official freeware)
echo   4. OBS Studio (official download page)
echo   5. pymobiledevice3 (USB iPhone check pakka karne ke liye)
echo   6. DeepFilterNet (recorded audio noise safai, optional)
echo   0. Band karo
echo.
set /p CHOICE=Number dabao aur Enter karo:

if "%CHOICE%"=="1" goto :iphonemirror
if "%CHOICE%"=="2" goto :uxplay
if "%CHOICE%"=="3" goto :vbcable
if "%CHOICE%"=="4" goto :obs
if "%CHOICE%"=="5" goto :pymobile
if "%CHOICE%"=="6" goto :deepfilter
if "%CHOICE%"=="0" exit /b 0
echo Galat number. Dobara try karo.
echo.
goto :menu

:iphonemirror
echo Official release page khul raha hai...
echo Setup exe download karke install karo. Driver manager se
echo driver lagao (admin puchega). SmartScreen aaye to
echo More info - Run anyway.
start "" "https://github.com/RayrenSX/iPhoneMirror/releases"
pause
goto :menu

:uxplay
echo Official release page khul raha hai...
echo Latest release install karo. Firewall puche to Allow karo.
echo iPhone me Screen Mirroring me naam "uxplay-windows" dikhega.
start "" "https://github.com/leapbtw/uxplay-windows/releases"
pause
goto :menu

:vbcable
echo Official VB-Audio page khul raha hai...
echo VB-CABLE download karke install karo, phir PC restart karo.
start "" "https://vb-audio.com/Cable/"
pause
goto :menu

:obs
echo Official OBS download page khul raha hai...
echo OBS install karo. Phir app ke card 9 se canvas check karo.
start "" "https://obsproject.com/download"
pause
goto :menu

:pymobile
echo pymobiledevice3 venv me install ho raha hai...
if not exist "venv\Scripts\python.exe" (
    echo ERROR: Pehle 1-INSTALL.bat chalao, venv nahi mila.
    pause
    goto :menu
)
"venv\Scripts\python.exe" -m pip install pymobiledevice3
if errorlevel 1 (
    echo ERROR: Install nahi hua. Internet check karke dobara try karo.
) else (
    echo Ho gaya. App me "iPhone USB check karo" ab pakka jawab dega.
)
pause
goto :menu

:deepfilter
echo DeepFilterNet venv me install ho raha hai...
echo Ye recorded audio ki noise safai ke liye hai, live par
echo apne aap nahi lagta. Thoda time aur download lagega.
if not exist "venv\Scripts\python.exe" (
    echo ERROR: Pehle 1-INSTALL.bat chalao, venv nahi mila.
    pause
    goto :menu
)
"venv\Scripts\python.exe" -m pip install DeepFilterNet
if errorlevel 1 (
    echo ERROR: Install nahi hua. Internet check karke dobara try karo.
) else (
    echo Ho gaya. Safai ka tareeka modules\clean\README.md me hai.
)
pause
goto :menu
