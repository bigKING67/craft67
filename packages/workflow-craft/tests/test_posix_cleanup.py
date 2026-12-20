"""Actual POSIX cancellation/timeout, including cleanup after the leader exits."""
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from types import SimpleNamespace
from unittest.mock import patch

RUNTIME = Path(__file__).resolve().parents[1] / 'skills/workflow-craft/scripts'

DRIVER = """
import json,signal,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from twc_lib import evidence
evidence._TERMINATE_GRACE_SECONDS=float(sys.argv[4])
previous=signal.getsignal(signal.SIGINT)
# Inject an actual SIGINT with the process group already running, but before
# either the Popen handle or the started reader returns to execute().
def await_trigger():
    import time
    while not Path('interrupt-now').exists():
        time.sleep(.01)
def interrupt():
    await_trigger()
    signal.raise_signal(signal.SIGINT)
if sys.argv[5]=='spawn':
    spawn=evidence._spawn_check_process
    def held_spawn(*args):
        owned=spawn(*args)
        interrupt()
        return owned
    evidence._spawn_check_process=held_spawn
elif sys.argv[5]=='reader-error':
    def no_thread(reader):
        await_trigger()
        raise RuntimeError('cannot start thread')
    evidence.threading.Thread.start=no_thread
elif sys.argv[5]=='reader':
    start=evidence.threading.Thread.start
    def held_start(reader):
        start(reader)
        interrupt()
    evidence.threading.Thread.start=held_start
result=evidence.execute(Path.cwd(),'probe',
    dict(argv=[sys.executable,sys.argv[2]],timeout_seconds=float(sys.argv[3])),None)
assert signal.getsignal(signal.SIGINT)==previous
print(json.dumps(result),flush=True)
"""

LEADER = """
import os,subprocess,sys,time
subprocess.Popen([sys.executable,'worker.py'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
time.sleep(60)
"""

WORKER = """
import json,os,signal,subprocess,sys,time
from pathlib import Path
def stop(signum,frame):
    raise SystemExit(143)
signal.signal(signal.SIGTERM,stop)
external=None
try:
    Path('resource').write_text('owned fixture')
    external=subprocess.Popen([sys.executable,'external.py'],start_new_session=True,
        stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    while not Path('locked').exists():
        time.sleep(.01)
    Path('ready.json').write_text(json.dumps(dict(leader=os.getppid(),worker=os.getpid(),external=external.pid)))
    time.sleep(60)
finally:
    # The leader has the default SIGTERM action and exits before this cleanup.
    Path('cleaning').write_text('yes')
    time.sleep(.25)
    if external is not None:
        external.terminate()
        external.wait(timeout=3)
    Path('resource').unlink()
    Path('cleaned').write_text('yes')
"""

EXTERNAL = """
import fcntl,time
from pathlib import Path
lock=Path('resource.lock').open('w')
fcntl.flock(lock,fcntl.LOCK_EX)
Path('locked').write_text('yes')
time.sleep(60)
"""

STUBBORN = """
import json,os,signal,time
from pathlib import Path
signal.signal(signal.SIGTERM,signal.SIG_IGN)
Path('ready.json').write_text(json.dumps(dict(leader=os.getpid())))
time.sleep(60)
"""


@unittest.skipUnless(os.name == 'posix', 'actual POSIX signals and advisory lock')
class PosixCleanupTests(unittest.TestCase):
    def exercise(self, *, timeout=False, stubborn=False, repeated=False, interrupt_at=''):
        with tempfile.TemporaryDirectory(prefix='workflow cancel 空格 ') as folder:
            root = Path(folder)
            for name, source in [('leader.py', STUBBORN if stubborn else LEADER),
                                 ('worker.py', WORKER), ('external.py', EXTERNAL)]:
                (root / name).write_text(source, encoding='utf-8')
            process = subprocess.Popen([sys.executable, '-B', '-c', DRIVER, str(RUNTIME),
                'leader.py', '1' if timeout else '30', '.25' if stubborn else '3', interrupt_at],
                cwd=root, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, text=True, start_new_session=True)
            owned = {}
            try:
                deadline = time.monotonic() + 8
                while time.monotonic() < deadline:
                    try:
                        owned = json.loads((root / 'ready.json').read_text())
                        break
                    except (FileNotFoundError, json.JSONDecodeError):
                        if process.poll() is not None:
                            self.fail('driver exited before the check was ready: ' + repr(process.communicate()))
                        time.sleep(.02)
                self.assertTrue(owned, 'real check must reach the resource-owning phase')
                start = time.monotonic()
                if interrupt_at:
                    (root / 'interrupt-now').touch()
                elif not timeout:
                    process.send_signal(signal.SIGINT)
                if repeated:
                    deadline = time.monotonic() + 3
                    while not (root / 'cleaning').exists() and time.monotonic() < deadline:
                        time.sleep(.01)
                    self.assertTrue((root / 'cleaning').exists())
                    process.send_signal(signal.SIGINT)
                stdout, stderr = process.communicate(timeout=8)
                elapsed = time.monotonic() - start
                self.assertEqual(process.returncode, 0, stderr)
                result = json.loads(stdout)
                if interrupt_at == 'reader-error':
                    self.assertEqual((result['status'], result['reason']), ('incomplete', 'execution_error'))
                    with self.assertRaises(ProcessLookupError):
                        os.killpg(owned['leader'], 0)
                    return result
                self.assertEqual((result['status'], result['reason']),
                                 ('incomplete', 'timeout' if timeout else 'cancelled'), stderr)
                if stubborn:
                    self.assertEqual(result['exit_code'], -signal.SIGKILL)
                    self.assertGreaterEqual(elapsed, .2)
                    self.assertLess(elapsed, 5)
                else:
                    self.assertTrue((root / 'cleaned').is_file(),
                                    'descendant finally must finish after the leader exits')
                    self.assertFalse((root / 'resource').exists())
                    import fcntl
                    with (root / 'resource.lock').open() as lock:
                        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    with self.assertRaises(ProcessLookupError):
                        os.kill(owned['external'], 0)
                return result
            finally:
                # Only sessions created and recorded by this test are eligible.
                for group in (owned.get('leader'), owned.get('external'), process.pid):
                    if group is not None:
                        try:
                            os.killpg(group, signal.SIGKILL)
                        except ProcessLookupError:
                            pass
                process.wait(timeout=5)
                process.stdout.close()
                process.stderr.close()

    def test_actual_sigint_waits_for_descendant_resource_and_detached_lock_cleanup(self):
        self.exercise()

    def test_actual_timeout_waits_for_descendant_cleanup(self):
        self.exercise(timeout=True)

    def test_repeated_sigint_does_not_interrupt_resource_cleanup(self):
        self.exercise(repeated=True)

    def test_uncooperative_group_is_killed_after_bounded_grace(self):
        self.exercise(stubborn=True)

    def test_interrupt_during_startup_still_reaps_the_group(self):
        for window in ('spawn', 'reader'):
            with self.subTest(window=window):
                self.exercise(stubborn=True, interrupt_at=window)

    def test_reader_start_failure_reaps_the_group(self):
        self.exercise(stubborn=True, interrupt_at='reader-error')

    def test_pending_interrupt_survives_startup_error(self):
        sys.path.insert(0, str(RUNTIME))
        from twc_lib import evidence
        previous = signal.signal(signal.SIGINT, signal.default_int_handler)
        try:
            with self.assertRaises(KeyboardInterrupt), evidence._defer_startup_interrupt():
                signal.raise_signal(signal.SIGINT)
                raise FileNotFoundError
            self.assertIs(signal.getsignal(signal.SIGINT), signal.default_int_handler)
        finally:
            signal.signal(signal.SIGINT, previous)

    def test_startup_respects_host_handler_and_restores_after_error(self):
        sys.path.insert(0, str(RUNTIME))
        from twc_lib import evidence
        previous = signal.getsignal(signal.SIGINT)
        try:
            signal.signal(signal.SIGINT, signal.SIG_IGN)
            with evidence._defer_startup_interrupt():
                self.assertEqual(signal.getsignal(signal.SIGINT), signal.SIG_IGN)
            signal.signal(signal.SIGINT, signal.default_int_handler)
            with self.assertRaises(FileNotFoundError), evidence._defer_startup_interrupt():
                raise FileNotFoundError
            self.assertIs(signal.getsignal(signal.SIGINT), signal.default_int_handler)
        finally:
            signal.signal(signal.SIGINT, previous)

    def test_denied_existence_probe_is_not_reported_as_absence(self):
        sys.path.insert(0, str(RUNTIME))
        from twc_lib import evidence
        with patch.object(evidence.os, 'killpg', side_effect=PermissionError):
            self.assertTrue(evidence._group_alive(SimpleNamespace(pid=123)))
        with patch.object(evidence.os, 'killpg', side_effect=ProcessLookupError):
            self.assertFalse(evidence._group_alive(SimpleNamespace(pid=123)))

    def test_actual_termination_permission_error_is_not_swallowed(self):
        sys.path.insert(0, str(RUNTIME))
        from twc_lib import evidence
        previous = signal.getsignal(signal.SIGINT)
        with patch.object(evidence.os, 'killpg', side_effect=PermissionError):
            with self.assertRaises(PermissionError):
                evidence._stop(SimpleNamespace(pid=123))
        self.assertEqual(signal.getsignal(signal.SIGINT), previous)


if __name__ == '__main__':
    unittest.main()
