#!/bin/sh
set -eu
cd "$(dirname "$0")"
python3 install.py --check
python3 install.py
python3 "$HOME/MR-FreeMirror/smoke.py"
