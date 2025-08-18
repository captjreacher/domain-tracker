#!/usr/bin/env bash
set -e
read -p "Install Python dependencies with pip? (y/N): " INSTALL
if [[ "$INSTALL" == "y" || "$INSTALL" == "Y" ]]; then
    pip install -r requirements.txt
fi
python dotcomseekr_gui.py
