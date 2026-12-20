"""Disposable copies of prepared Git repositories for offline timing trials."""
from contextlib import contextmanager
from pathlib import Path
import shutil
import tempfile


@contextmanager
def trial_copy(source):
    # TemporaryDirectory handles read-only Git objects on Windows and cleans
    # up on exceptions. Keep both copying and cleanup outside the timed run.
    with tempfile.TemporaryDirectory(prefix='run-', dir=source.parent) as tmp:
        yield Path(shutil.copytree(source, Path(tmp) / 'repo'))
