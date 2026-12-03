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

if /i "%SETUP_MODE%"=="run" (
    "%PY%" -c "import importlib.metadata as m, pathlib, re; reqs=[l.strip() for l in pathlib.Path('requirements.txt').read_text(encoding='utf-8').splitlines() if l.strip() and not l.strip().startswith('#')]; assert all(m.version(re.split(r'[<>=!~]',r,maxsplit=1)[0].strip())==r.split('==',1)[1].strip() for r in reqs)" >nul 2>&1
    if errorlevel 1 (
        echo Installing runtime dependencies...
        "%PY%" -m pip install --disable-pip-version-check --no-input -r requirements.txt
        if errorlevel 1 exit /b 1
    )
) else (
    "%PY%" -c "import importlib.metadata as m, pathlib, re; reqs=[l.strip() for l in pathlib.Path('requirements.txt').read_text(encoding='utf-8').splitlines() if l.strip() and not l.strip().startswith('#')]+['PyInstaller==6.22.3']; assert all(m.version(re.split(r'[<>=!~]',r,maxsplit=1)[0].strip())==r.split('==',1)[1].strip() for r in reqs)" >nul 2>&1
    if errorlevel 1 (
        echo Installing build dependencies...
        "%PY%" -m pip install --disable-pip-version-check --no-input -r requirements.txt PyInstaller==6.22.3
        if errorlevel 1 exit /b 1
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

:write_sha256
set "HASH_DIR=%~1"
set "HASH_FILE=%~2"
set "TARGET_PATH=%HASH_DIR%\%HASH_FILE%"
set "SUMS_PATH=%HASH_DIR%\SHA256SUMS.txt"

if not exist "%TARGET_PATH%" (
    echo Checksum target not found: %TARGET_PATH%
    exit /b 1
)

set "TMP_HASH=%TEMP%\quicktray_sha256_%RANDOM%.tmp"
certutil -hashfile "%TARGET_PATH%" SHA256 > "%TMP_HASH%" 2>nul
if errorlevel 1 (
    del /f /q "%TMP_HASH%" >nul 2>&1
    echo Failed to compute SHA-256 checksum for %HASH_FILE%.
    exit /b 1
)

set "SHA256="
for /f "usebackq skip=1 delims=" %%H in ("%TMP_HASH%") do (
    if not defined SHA256 set "SHA256=%%H"
)
del /f /q "%TMP_HASH%" >nul 2>&1

if not defined SHA256 (
    echo Failed to parse SHA-256 checksum for %HASH_FILE%.
    exit /b 1
)
set "SHA256=%SHA256: =%"
if "%SHA256:~63,1%"=="" (
    echo Invalid SHA-256 checksum length for %HASH_FILE%.
    exit /b 1
)
if not "%SHA256:~64,1%"=="" (
    echo Invalid SHA-256 checksum length for %HASH_FILE%.
    exit /b 1
)

> "%SUMS_PATH%" (echo %SHA256%  %HASH_FILE%)
if errorlevel 1 (
    echo Failed to write %SUMS_PATH%.
    exit /b 1
)
exit /b 0

:prepare_exe
set "EXE_PATH=%~1"
set "STALE_DIR=build\selfbuild\_stale"
if exist "%STALE_DIR%" (
    for %%F in ("%STALE_DIR%\*.old") do del /f /q "%%~fF" >nul 2>&1
)
if not exist "%EXE_PATH%" exit /b 0
del /f /q "%EXE_PATH%" >nul 2>&1
if not exist "%EXE_PATH%" exit /b 0
if not exist "%STALE_DIR%" mkdir "%STALE_DIR%" >nul 2>&1
move /y "%EXE_PATH%" "%STALE_DIR%\%~nx1.%RANDOM%.old" >nul 2>&1
if exist "%EXE_PATH%" (
    echo Target executable is locked and cannot be replaced: %EXE_PATH%
    echo Exit any running QuickTray instance and retry.
    exit /b 1
)
exit /b 0

:portable
if not exist "QuickTray-Portable.spec" (
    echo Missing QuickTray-Portable.spec.
    goto failed
)
call :setup build
if errorlevel 1 goto failed

echo.
echo [3/3] Building portable QuickTray...

if exist "dist\selfbuild\portable\SHA256SUMS.txt" del /f /q "dist\selfbuild\portable\SHA256SUMS.txt" >nul 2>&1
call :prepare_exe "dist\selfbuild\portable\QuickTray.exe"
if errorlevel 1 goto failed
"%PY%" -m PyInstaller --noconfirm --clean --distpath "dist\selfbuild\portable" --workpath "build\selfbuild\portable" QuickTray-Portable.spec
if errorlevel 1 goto failed
if not exist "dist\selfbuild\portable\QuickTray.exe" goto failed

call :write_sha256 "dist\selfbuild\portable" "QuickTray.exe"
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

if exist "dist\selfbuild\desktop\QuickTray\SHA256SUMS.txt" del /f /q "dist\selfbuild\desktop\QuickTray\SHA256SUMS.txt" >nul 2>&1
call :prepare_exe "dist\selfbuild\desktop\QuickTray\QuickTray.exe"
if errorlevel 1 goto failed
"%PY%" -m PyInstaller --noconfirm --clean --distpath "dist\selfbuild\desktop" --workpath "build\selfbuild\desktop" QuickTray.spec
if errorlevel 1 goto failed
if not exist "dist\selfbuild\desktop\QuickTray\QuickTray.exe" goto failed
if not exist "dist\selfbuild\desktop\QuickTray\_internal" goto failed

call :write_sha256 "dist\selfbuild\desktop\QuickTray" "QuickTray.exe"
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