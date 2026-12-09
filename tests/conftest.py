"""Shared test setup: the kit's tools on sys.path, and no test ever sees a real project or real keys."""
import os
import sys
from pathlib import Path

import pytest

sys.dont_write_bytecode = True                    # nothing is written inside the kit while the tests run
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"       # ... and neither do the tools the tests start
os.environ["GROWTH_NO_REFRESH"] = "1"               # the status line never starts a background doctor during tests
os.environ["GROWTH_UPDATE_BACKGROUND"] = "0"         # the plain growth command never starts a background update check during tests

ROOT = Path(__file__).resolve().parent.parent
KIT = ROOT / "kit"
sys.path.insert(0, str(KIT / "tools"))
sys.path.insert(0, str(KIT))
import importlib.util
_spec = importlib.util.spec_from_file_location("hooks_text", KIT / "hooks" / "install_hooks.py")
sys.modules["hooks_text"] = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sys.modules["hooks_text"])
DEMO = ROOT / "examples" / "demo-site"
os.environ.pop("GROWTH_PROJECT", None)
os.environ.pop("GROWTH_WORKERS", None)          # a worker cap set in the shell must not change what a test expects (tests that need one set it themselves)
# `journal` binds its project when it is first imported, and gate checks import it lazily. Which test did that first used to depend
# on the order the tests ran in (a worker of `pytest -n` that began with a gate test failed with "No project found"). Import it
# once here, against a scratch copy of the demo project (never the repo's own folder), so every process starts the same way.
import atexit  # noqa: E402
import shutil  # noqa: E402
import tempfile  # noqa: E402
_scratch = Path(tempfile.mkdtemp(prefix="growth-tests-"))
atexit.register(shutil.rmtree, _scratch, ignore_errors=True)
shutil.copytree(DEMO / "project", _scratch / "project")
os.environ["GROWTH_PROJECT"] = str(_scratch / "project")
try:
    import journal  # noqa: E402,F401
finally:
    os.environ.pop("GROWTH_PROJECT", None)
for _v in [k for k in os.environ if k.startswith("GIT_")]:    # a test run from a git hook must not touch the hook's repository or author
    os.environ.pop(_v, None)


@pytest.fixture
def root():
    return ROOT


@pytest.fixture
def demo_project(tmp_path):
    """A scratch copy of the demo project folder (so a test can never write into the repo)."""
    import shutil
    dest = tmp_path / "project"
    shutil.copytree(DEMO / "project", dest)
    return dest


@pytest.fixture
def clean_env(monkeypatch):
    monkeypatch.delenv("GROWTH_PROJECT", raising=False)
    return monkeypatch



@pytest.fixture(autouse=True)
def _approvals_key_in_tmp(tmp_path, monkeypatch):
    """No test reads or makes the real signing key (~/.config/growth-ops-kit/approvals.key): a new log makes the key at
    its first line, and child `growth` processes inherit the same test key through GROWTH_APPROVALS_KEY."""
    monkeypatch.setenv("GROWTH_APPROVALS_KEY", str(tmp_path / "approvals-key" / "approvals.key"))
