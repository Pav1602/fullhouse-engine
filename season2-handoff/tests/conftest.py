def pytest_configure(config):
    config.addinivalue_line("markers", "container: needs rootless podman (slow); skip with -m 'not container'")


import os
import shutil
import tempfile

import pytest


@pytest.fixture(scope="session", autouse=True)
def _temp_files_cleaned_up(tmp_path_factory):
    """Every tempfile.mkdtemp()/mkstemp() made during a test session lands in one folder that is
    deleted when the session ends (20 Dec: tests had left 18 GB of dumps in /tmp over two days)."""
    base = tmp_path_factory.mktemp("s2tmp")
    old_dir, old_env = tempfile.tempdir, os.environ.get("TMPDIR")
    tempfile.tempdir = str(base)
    os.environ["TMPDIR"] = str(base)
    yield
    tempfile.tempdir = old_dir
    if old_env is None:
        os.environ.pop("TMPDIR", None)
    else:
        os.environ["TMPDIR"] = old_env
    shutil.rmtree(base, ignore_errors=True)
