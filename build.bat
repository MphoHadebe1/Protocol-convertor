@echo off
rem build.bat - Builds Protocol Monitor into a Windows app you can send to another PC.
rem
rem How to use: double-click this file (or run it from Command Prompt) while it
rem sits in the protocol_monitor folder, next to main.py.
rem
rem What you get:
rem   dist\Protocol Monitor\Protocol Monitor.exe   the app (run it from inside its folder)
rem   dist\Protocol Monitor.zip                    the same folder zipped, ready to send
rem
rem Optional: put an icon called app.ico next to this file and it is used for the exe.

setlocal
cd /d "%~dp0"

echo.
echo === Protocol Monitor: build ===
echo.

where python >nul 2>nul
if errorlevel 1 (
    echo Python was not found. Install Python 3 from python.org and tick "Add Python to PATH", then run this again.
    goto :fail
)

echo [1/4] Installing the packages...
python -m pip install --upgrade -r requirements.txt pyinstaller
if errorlevel 1 goto :fail

echo.
echo [2/4] Removing the previous build...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

echo.
echo [3/4] Building the app (this takes a minute or two)...
set ICON_OPTION=
if exist app.ico set ICON_OPTION=--icon app.ico
python -m PyInstaller --noconfirm --noconsole --name "Protocol Monitor" --collect-all customtkinter %ICON_OPTION% main.py
if errorlevel 1 goto :fail

echo.
echo [4/4] Making the zip to send...
powershell -NoProfile -Command "Compress-Archive -Path 'dist\Protocol Monitor' -DestinationPath 'dist\Protocol Monitor.zip' -Force"
if errorlevel 1 goto :fail

echo.
echo === Done ===
echo App:  %~dp0dist\Protocol Monitor\Protocol Monitor.exe
echo Send: %~dp0dist\Protocol Monitor.zip
echo.
echo On the other PC: unzip, keep the exe inside its folder, double-click it.
echo That PC also needs the CH344 USB driver so the COM ports appear.
echo.
pause
exit /b 0

:fail
echo.
echo The build failed. Read the messages above to see why.
echo.
pause
exit /b 1
