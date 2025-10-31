@echo off
SETLOCAL

:: -----------------------------
:: Configuration
:: -----------------------------
set "PY_FILE=NonSenseHUD.py"
set "CS2_PATH=C:\Program Files (x86)\Steam\steamapps\common\Counter-Strike 2\cs2.exe"
set "PYTHON_INSTALL_URL=https://www.python.org/ftp/python/3.12.1/python-3.12.1-amd64.exe"

:: -----------------------------
:: Check for Python
:: -----------------------------
python --version >nul 2>&1
IF %ERRORLEVEL% NEQ 0 (
    echo Python is not installed. Installing Python...
    echo Downloading Python installer...
    powershell -Command "Invoke-WebRequest -Uri '%PYTHON_INSTALL_URL%' -OutFile 'python_installer.exe'"
    echo Installing Python silently...
    start /wait python_installer.exe /quiet InstallAllUsers=1 PrependPath=1 Include_test=0
    del python_installer.exe
) ELSE (
    echo Python is installed.
)

:: Refresh environment variables to get python in PATH
SET "PATH=%PATH%;C:\Python312\Scripts\;C:\Python312\"
python --version

:: -----------------------------
:: Install dependencies
:: -----------------------------
echo Installing required Python packages...
python -m pip install --upgrade pip
python -m pip install pygame pynput

:: -----------------------------
:: Launch CS2 (optional)
:: -----------------------------
IF EXIST "%CS2_PATH%" (
    echo Launching CS2...
    start "" "%CS2_PATH%"
)

:: -----------------------------
:: Launch NonSenseHUD
:: -----------------------------
echo Launching NonSenseHUD...
start "" python "%PY_FILE%"

pause
