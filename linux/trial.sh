#!/bin/sh
set -eu
cd "$(dirname "$0")"
root="$HOME/MR-FreeMirror"
if [ ! -e "$root" ]; then
    python3 install.py --check
    python3 install.py "$@"
fi
if ! cmp -s trial.py "$root/trial.py" || ! cmp -s smoke.py "$root/smoke.py"; then
    echo "Existing installation differs. Use a fresh Linux account." >&2
    exit 1
fi
if command -v systemd-run >/dev/null && systemctl --user show-environment >/dev/null 2>&1; then
    systemd-run --user --unit=mr-freemirror-trial --collect --property=KillMode=mixed "$(command -v python3)" -u "$root/trial.py"
    echo "Check $root/trial-report.json. Keep your user session active unless lingering is enabled."
else
    echo 'Keep this terminal open. Ctrl+C cancels the trial.'
    exec python3 "$root/trial.py"
fi
