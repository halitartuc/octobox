@echo off
setlocal enabledelayedexpansion

:: PyOctobox Pro Installer Build Script
echo Finding Inno Setup Compiler...

set "ISCC="

:: Check common locations
if exist "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" set "ISCC=C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
if "%ISCC%"=="" if exist "C:\Program Files\Inno Setup 6\ISCC.exe" set "ISCC=C:\Program Files\Inno Setup 6\ISCC.exe"
if "%ISCC%"=="" (
    for /f "tokens=*" %%i in ('where iscc.exe 2^>nul') do set "ISCC=%%i"
)

if "%ISCC%"=="" (
    echo [ERROR] Inno Setup Compiler (ISCC.exe) not found.
    echo Please install Inno Setup 6 or add its directory to your PATH.
    echo Download: https://jrsoftware.org/isdl.php
    pause
    exit /b 1
)

echo Using: "%ISCC%"
echo.
echo Building PyOctobox Pro Installer...

"%ISCC%" "OctoboxSetup.iss"

if %ERRORLEVEL% EQU 0 (
    echo.
    echo [SUCCESS] Installer created in c:\octobox\setup_output\
) else (
    echo.
    echo [FAILED] Installer creation failed.
)

pause
