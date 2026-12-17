@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"
title Smart Plant Disease Detection Web App

echo ====================================================================
echo  SMART PLANT DISEASE DETECTION USING DEEP LEARNING (Flask + MobileNetV2)
echo ====================================================================
echo.

set "PY_CMD="

:: 1. Check existing virtual environment
if exist ".venv\Scripts\python.exe" (
    set "PY_CMD=.venv\Scripts\python.exe"
    goto :CHECK_DEPS
)

:: 2. Check if global python has Flask & TensorFlow already installed
python -c "import flask, tensorflow, PIL, cv2" >nul 2>&1
if not errorlevel 1 (
    set "PY_CMD=python"
    echo Using system Python with pre-installed packages.
    goto :START_APP
)

:: 3. Check py -3.11
py -3.11 -c "import flask, tensorflow" >nul 2>&1
if not errorlevel 1 (
    set "PY_CMD=py -3.11"
    echo Using Python 3.11 with pre-installed packages.
    goto :START_APP
)

:: 4. If dependencies missing, create or use virtual environment
if not exist ".venv\Scripts\python.exe" (
    echo Setting up virtual environment...
    py -3.11 -m venv .venv 2>nul || python -m venv .venv
)

if exist ".venv\Scripts\python.exe" (
    set "PY_CMD=.venv\Scripts\python.exe"
    goto :INSTALL_DEPS
)

echo [ERROR] Python was not found. Please install Python 3.11 and add it to PATH.
pause
exit /b 1

:INSTALL_DEPS
echo Installing required packages...
%PY_CMD% -m pip install --upgrade pip
%PY_CMD% -m pip install -r requirements.txt
if errorlevel 1 (
    echo [ERROR] Package installation failed.
    pause
    exit /b 1
)
goto :START_APP

:CHECK_DEPS
%PY_CMD% -c "import flask, tensorflow" >nul 2>&1
if errorlevel 1 (
    goto :INSTALL_DEPS
)

:START_APP
echo.
echo ====================================================================
echo  Starting Flask Server on http://127.0.0.1:5000/
echo.
echo  Default Accounts:
echo  - Admin Portal : /admin/login  ^| User: admin     ^| Pass: admin123
echo  - Demo User    : /login        ^| User: 123456789 ^| Pass: 123456789
echo ====================================================================
echo.

start "" http://127.0.0.1:5000/
%PY_CMD% app.py
pause
