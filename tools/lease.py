"""One POSIX workspace, one active operator. No timer, network or worker spawning."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import re
import secrets
import sys
import tempfile
import time


def now():
    return datetime.now(timezone.utc).isoformat()


def emit(**fields):
    print(json.dumps(fields), flush=True)


class Lease:
    def __init__(self, root):
        root = root.resolve()
        self.lock = root.parent/(root.name+'.run.lock')
        self.guard = root.parent/(root.name+'.run.guard')
        self.marker = root.parent/(root.name+'.run.json')

    @contextmanager
    def change(self):
        with self.guard.open('a') as g:
            fcntl.flock(g, fcntl.LOCK_EX)
            try:
                yield json.loads(self.marker.read_text()) if self.marker.exists() else {}
            finally:
                fcntl.flock(g, fcntl.LOCK_UN)

    def save(self, record):
        # A second reader sees a complete old or new JSON object.
        with tempfile.NamedTemporaryFile(mode='w', dir=self.marker.parent, delete=False) as tmp:
            json.dump(record, tmp, indent=2)
            tmp.write('\n')
            tmp.flush()
            os.fsync(tmp.fileno())
        os.replace(tmp.name, self.marker)

    @staticmethod
    def acquire(file):
        try:
            fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return False
        return True

    @staticmethod
    def skip(why):
        emit(phase='skipped', reason=why)
        return 3

    def hold(self, owner):
        with self.lock.open('a') as main:
            if not self.acquire(main):
                return self.skip('busy')
            token = secrets.token_hex(16)
            with self.change() as old:
                if old.get('phase') == 'running':
                    return self.skip('unresolved-owner')
                recent = old.get('recent_slots', [])
                if owner in recent or owner == old.get('owner'):
                    return self.skip('duplicate')
                record = dict(owner=owner, run_id=token, phase='running',
                              started_at=now(), heartbeat_at=now(), recent_slots=(recent+[owner])[-96:])
                self.save(record)
                emit(phase='running', owner=owner, run_id=token)
            next_beat = time.monotonic() + 5
            while True:
                time.sleep(.3)
                with self.change() as state:
                    if (state.get('owner'), state.get('run_id')) != (owner, token):
                        return self.skip('superseded')
                    if state['phase'] != 'running':
                        emit(phase=state['phase'], owner=owner)
                        return 0
                    if time.monotonic() >= next_beat:
                        state['heartbeat_at'] = now()
                        self.save(state)
                        next_beat = time.monotonic() + 5

    def finish(self, owner, token, failed=False, recover=False):
        with self.lock.open('a') as main, self.change() as state:
            if (state.get('owner'), state.get('run_id'), state.get('phase')) != (owner, token, 'running'):
                return self.skip('not-current')
            free = self.acquire(main)
            if recover and not free:
                return self.skip('holder-alive')
            if free and not recover:
                return self.skip('holder-missing')
            state.update(phase='failed' if failed or recover else 'complete', finished_at=now())
            self.save(state)
            emit(phase=state['phase'], owner=owner)
            return 0


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cmd = cli.add_subparsers(dest='mode', required=True)
    for mode in ('hold', 'finish', 'recover'):
        sub = cmd.add_parser(mode)
        sub.add_argument('slot')
        if mode != 'hold':
            sub.add_argument('token')
        if mode == 'finish':
            sub.add_argument('--failed', action='store_true')
    args = cli.parse_args()
    if not re.fullmatch(r'[A-Za-z0-9_.:-]{1,96}', args.slot):
        cli.error('expected 1-96 alphanumeric or _ . : - characters in slot')
    lease = Lease(Path(__file__).resolve().parents[1])
    if args.mode == 'hold':
        return lease.hold(args.slot)
    return lease.finish(args.slot, args.token, getattr(args, 'failed', False), args.mode == 'recover')


if __name__ == '__main__':
    sys.exit(main())
