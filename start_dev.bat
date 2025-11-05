@echo off
REM Launch helper: defaults to the new web app but preserves an option to run the legacy desktop app.
echo DotcomSeekr - Launch options:
echo 1) Web (recommended) - React + Vite (web/)
echo 2) Legacy desktop (Python GUI)
set /p CHOICE="Choose 1 or 2 (default 1): "
if "%CHOICE%"=="" set CHOICE=1
if "%CHOICE%"=="1" (
    cd web
    if not exist node_modules (
        set /p INSTALLWEB="Install Node dependencies (web)? (y/N): "
        if /I "%INSTALLWEB%"=="y" npm install
    )
    npm run dev
    exit /b
)
if "%CHOICE%"=="2" (
    set /p INSTALLPY="Install Python dependencies with pip? (y/N): "
    if /I "%INSTALLPY%"=="y" pip install -r requirements.txt
    python dotcomseekr_gui.py
    exit /b
)
echo Invalid choice. Exiting.
exit /b
