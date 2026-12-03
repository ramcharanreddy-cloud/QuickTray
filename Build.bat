@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title QuickTray SelfBuild
color 0B

set "CLI_MODE=0"
if not "%~1"=="" (
    set "CLI_MODE=1"
    if /i "%~1"=="portable" goto portable
    if /i "%~1"=="desktop" goto desktop
    if /i "%~1"=="run" goto run
    echo Usage: %~nx0 [portable^|desktop^|run]
    exit /b 1
)

:menu
cls
echo.
echo  ==========================================
echo             QuickTray SelfBuild
echo  ==========================================
echo.
echo        Build locally. Use freely.
echo.
echo  [1] Build Portable EXE
echo      Single executable
echo.
echo  [2] Build Desktop Application
echo      Faster startup, one-directory build
echo.
echo  [3] Run without building
echo.
echo  [4] Exit
echo.
echo  ==========================================
echo.

choice /c 1234 /n /m "Select an option: "

if errorlevel 4 exit /b 0
if errorlevel 3 goto run
if errorlevel 2 goto desktop
if errorlevel 1 goto portable
goto menu

:setup
set "SETUP_MODE=%~1"
set "PY=.selfbuild\Scripts\python.exe"

echo.
echo [1/3] Checking Python...

if exist "%PY%" (
    "%PY%" -c "import sys; assert sys.version_info[:2] == (3,14)" >nul 2>&1
    if errorlevel 1 (
        echo Existing .selfbuild environment is invalid or not Python 3.14.
        echo Remove the .selfbuild folder and retry.
        exit /b 1
    )
) else (
    call :create_venv
    if errorlevel 1 exit /b 1
)

if not exist "requirements.txt" (
    echo Missing requirements.txt.
    exit /b 1
)

echo.
echo [2/3] Checking required dependencies...

echo Checking pip security baseline...
"%PY%" -c "import re, pip; m=re.fullmatch(r'(\d+)\.(\d+)(?:\.\d+)?', pip.__version__); assert m and tuple(map(int,m.groups())) >= (26,2)" >nul 2>&1
if errorlevel 1 (
    echo Updating pip to the supported security baseline...
    "%PY%" -m pip install --disable-pip-version-check --no-input --no-cache-dir --upgrade "pip>=26.2"
    if errorlevel 1 exit /b 1
)

"%PY%" -c "import re, pip; m=re.fullmatch(r'(\d+)\.(\d+)(?:\.\d+)?', pip.__version__); assert m and tuple(map(int,m.groups())) >= (26,2)" >nul 2>&1
if errorlevel 1 (
    echo pip security baseline verification failed.
    exit /b 1
)


if /i "%SETUP_MODE%"=="run" (
    "%PY%" -c "import importlib.metadata as m, pathlib, re; reqs=[l.strip() for l in pathlib.Path('requirements.txt').read_text(encoding='utf-8').splitlines() if l.strip() and not l.strip().startswith('#')]; assert all(m.version(re.split(r'[<>=!~]',r,maxsplit=1)[0].strip())==r.split('==',1)[1].strip() for r in reqs)" >nul 2>&1
    if errorlevel 1 (
        echo Installing runtime dependencies...
        "%PY%" -m pip install --disable-pip-version-check --no-input --no-cache-dir -r requirements.txt
        if errorlevel 1 exit /b 1
    )
) else (
    "%PY%" -c "import importlib.metadata as m, pathlib, re; reqs=[l.strip() for l in pathlib.Path('requirements.txt').read_text(encoding='utf-8').splitlines() if l.strip() and not l.strip().startswith('#')]+['PyInstaller==6.22.3']; assert all(m.version(re.split(r'[<>=!~]',r,maxsplit=1)[0].strip())==r.split('==',1)[1].strip() for r in reqs)" >nul 2>&1
    if errorlevel 1 (
        echo Installing build dependencies...
        "%PY%" -m pip install --disable-pip-version-check --no-input --no-cache-dir -r requirements.txt PyInstaller==6.22.3
        if errorlevel 1 exit /b 1
    )
)

echo Checking dependency consistency...

"%PY%" -m pip check
if errorlevel 1 (
    echo Dependency consistency check failed.
    exit /b 1
)

"%PY%" -c "from PySide6 import QtCore, QtGui, QtWidgets"
if errorlevel 1 (
    echo PySide6 import check failed.
    exit /b 1
)

if /i not "%SETUP_MODE%"=="run" (
    "%PY%" -c "import PyInstaller"
    if errorlevel 1 (
        echo PyInstaller import check failed.
        exit /b 1
    )
)

exit /b 0

:create_venv
call :find_python314
if errorlevel 1 (
    echo Python 3.14 is required.
    echo Download it from https://www.python.org/downloads/
    exit /b 1
)
%HOST_PY% -m venv .selfbuild
if errorlevel 1 exit /b 1
exit /b 0

:find_python314
set "HOST_PY="
python -c "import sys; assert sys.version_info[:2] == (3,14)" >nul 2>&1
if not errorlevel 1 (
    set "HOST_PY=python"
    exit /b 0
)
py -3.14 -c "import sys; assert sys.version_info[:2] == (3,14)" >nul 2>&1
if not errorlevel 1 (
    set "HOST_PY=py -3.14"
    exit /b 0
)
exit /b 1

:portable
if not exist "QuickTray-Portable.spec" (
    echo Missing QuickTray-Portable.spec.
    goto failed
)
call :setup build
if errorlevel 1 goto failed

echo.
echo [3/3] Building portable QuickTray...

"%PY%" tools\build_release.py portable
if errorlevel 1 goto failed

echo.
echo BUILD SUCCESSFUL
echo Portable executable:
echo %CD%\dist\selfbuild\portable\QuickTray.exe
echo SHA-256 checksums:
echo %CD%\dist\selfbuild\portable\SHA256SUMS.txt

if "%CLI_MODE%"=="1" exit /b 0
explorer "dist\selfbuild\portable"
pause
goto menu

:desktop
if not exist "QuickTray.spec" (
    echo Missing QuickTray.spec.
    goto failed
)
call :setup build
if errorlevel 1 goto failed

echo.
echo [3/3] Building desktop QuickTray...

"%PY%" tools\build_release.py desktop
if errorlevel 1 goto failed

echo.
echo BUILD SUCCESSFUL
echo Desktop application:
echo %CD%\dist\selfbuild\desktop\QuickTray
echo SHA-256 checksums:
echo %CD%\dist\selfbuild\desktop\QuickTray\SHA256SUMS.txt

if "%CLI_MODE%"=="1" exit /b 0
explorer "dist\selfbuild\desktop\QuickTray"
pause
goto menu

:run
if not exist "quicktray.py" (
    echo Missing quicktray.py.
    goto failed
)
call :setup run
if errorlevel 1 goto failed

echo.
echo [3/3] Launching QuickTray...

"%PY%" quicktray.py
if errorlevel 1 goto failed
if "%CLI_MODE%"=="1" exit /b 0
goto menu

:failed
echo.
echo ==========================================
echo Operation failed.
echo Review the error messages above.
echo ==========================================
if "%CLI_MODE%"=="1" exit /b 1
pause
goto menu