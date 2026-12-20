"""Run the selected unittest cases and report runner events separately from test output."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest


class _Result(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.started = []
        self.successes = 0
        self.assertions = 0
        self.durations = {}

    def startTest(self, test):
        self.started.append(test.id())
        self._start = time.monotonic()
        super().startTest(test)

    def stopTest(self, test):
        self.durations[test.id()] = round(time.monotonic() - self._start, 3)
        super().stopTest(test)

    def addSuccess(self, test):
        self.successes += 1
        super().addSuccess(test)

    def _assertion(self, test, err):
        # A fixture or cleanup failure is not a failed assertion in the selected method.
        method = getattr(test, test._testMethodName, None)
        code = getattr(method, '__code__', None)
        trace = err[2]
        while trace is not None:
            if trace.tb_frame.f_code is code and issubclass(err[0], AssertionError):
                self.assertions += 1
                break
            trace = trace.tb_next

    def addFailure(self, test, err):
        self._assertion(test, err)
        super().addFailure(test, err)

    def addSubTest(self, test, subtest, err):
        if err is not None:
            self._assertion(test, err)
        super().addSubTest(test, subtest, err)


def _main(destination, directory, names):
    # Do not import the original package when testing a mutated copy.
    sys.path[0] = directory
    loader = unittest.defaultTestLoader
    suite = (loader.loadTestsFromNames(names) if names
             else loader.discover(directory, pattern='test_*.py', top_level_dir=directory))
    result = unittest.TextTestRunner(resultclass=_Result).run(suite)
    receipt = dict(started=result.started, ran=result.testsRun, passed=result.successes,
                   skipped=len(result.skipped), expected_failures=len(result.expectedFailures),
                   unexpected_successes=len(result.unexpectedSuccesses), errors=len(result.errors),
                   failures=len(result.failures), assertions=result.assertions, durations=result.durations)
    Path(destination).write_text(json.dumps(receipt), encoding='utf-8')
    return int(not result.wasSuccessful())


def run(root, names, env, *, timeout=None, cwd=None):
    with tempfile.TemporaryDirectory(prefix='wc-results-') as tmp:
        path = Path(tmp) / 'result.json'
        proc = subprocess.run(
            [sys.executable, '-B', str(Path(__file__).resolve()), str(path), str(root / 'tests'), *names],
            cwd=cwd or root, env=env, capture_output=True, text=True, errors='replace',
            timeout=timeout, check=False,
        )
        try:
            receipt = json.loads(path.read_bytes())
        except (OSError, ValueError):
            receipt = None
    return proc, receipt


def outcome(proc, receipt, name):
    if (not receipt or receipt['started'] != [name] or receipt['ran'] != 1 or receipt['skipped']
            or receipt['errors'] or receipt['unexpected_successes'] or receipt['expected_failures']):
        return 'invalid_test'
    if proc.returncode == 0 and receipt['passed'] == 1 and not receipt['failures']:
        return 'passed'
    if (proc.returncode == 1 and not receipt['passed']
            and receipt['failures'] == receipt['assertions'] > 0):
        return 'assertion_failed'
    return 'invalid_test'


if __name__ == '__main__':
    raise SystemExit(_main(sys.argv[1], sys.argv[2], sys.argv[3:]))
