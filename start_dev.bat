@echo off
setlocal enableextensions

REM Automatically start the web experience and bypass the legacy desktop app.
set "SCRIPT_DIR=%~dp0"
if "%SCRIPT_DIR%"=="" set "SCRIPT_DIR=."

if not exist "%SCRIPT_DIR%web" (
    echo [ERROR] The web directory was not found next to start_dev.bat.
    exit /b 1
)

pushd "%SCRIPT_DIR%web" >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Failed to change into the web directory.
    exit /b 1
)

if not exist node_modules ( 
    echo Installing web dependencies...
    call npm install
    if errorlevel 1 (
        echo [ERROR] npm install failed.
        popd >nul
        exit /b 1
    )
)

echo Starting the Vite development server...
call npm run dev
set "EXIT_CODE=%errorlevel%"

popd >nul

exit /b %EXIT_CODE%
