"""One continuous local trial with disposable profiles and an atomic progress report."""
import argparse
import fcntl
import json
import os
import platform
import signal
import tempfile
import time
from pathlib import Path

import smoke

ROOT = Path(__file__).resolve().parent
REPORT = ROOT / 'trial-report.json'


def model():
    path = Path('/proc/device-tree/model')
    return path.read_text().strip('\x00\n') if path.is_file() else 'unknown'


def run(hours):
    data = dict(state='running', machine=platform.machine(), model=model(),
                python=platform.python_version(), target_hours=hours,
                started_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                scope='local peer only; WordPress and gateway simulated',
                elapsed_seconds=0, checks=0)

    def save():
        data['updated_utc'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
        with tempfile.NamedTemporaryFile(dir=ROOT, mode='w', delete=False) as out:
            json.dump(data, out, indent=2)
            out.write('\n')
        os.replace(out.name, REPORT)

    def record(seconds, count, peak):
        data.update(elapsed_seconds=int(seconds), checks=count, peak_sampled_peer_kib=peak)
        save()

    def cancel(*_):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, cancel)
    save()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            smoke.exercise(Path(tmp), hours * 3600, record)
        if not data['checks'] or data['elapsed_seconds'] < int(hours * 3600):
            raise RuntimeError('Trial ended early')
        data['state'] = 'passed'
    except BaseException as exc:
        data.update(state='interrupted' if isinstance(exc, KeyboardInterrupt) else 'failed',
                    error=type(exc).__name__)
        raise
    finally:
        save()
        print(REPORT, data['state'], flush=True)


if __name__ == '__main__':
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument('--hours', type=float, default=72)
    args = parser.parse_args()
    if not 0 < args.hours <= 720:
        parser.error('Choose a duration greater than 0 and at most 720 hours')
    with (ROOT / 'trial.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            parser.error('Trial already running')
        run(args.hours)
