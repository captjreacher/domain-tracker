@echo off
setlocal
set /p INSTALL="Install Python dependencies with pip? (y/N): "
if /I "%INSTALL%"=="y" (
    pip install -r requirements.txt
)
python dotcomseekr_gui.py
