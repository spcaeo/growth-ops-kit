"""Side-by-side work (kit/tools/parallel.py, gatelib/schedule.py): the same answers as one-after-another, in the same order,
inside the owner's limits (worker cap, per-host cap, browser pool, Google paced). No network beyond 127.0.0.1, no keys."""
import inspect
import json
import multiprocessing
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
DEMO = ROOT / "examples" / "demo-site"
GATE = ROOT / "kit" / "tools" / "gate.py"

import parallel  # noqa: E402  (kit/tools is on sys.path: tests/conftest.py)


# ---- the worker cap ---------------------------------------------------------------------------------------------------
def test_workers_default_is_at_most_eight_and_at_least_one(monkeypatch):
    monkeypatch.delenv("GROWTH_WORKERS", raising=False)
    assert 1 <= parallel.workers() <= 8
    assert parallel.explicit_cap() is None


def test_growth_workers_sets_the_cap_and_one_means_serial(monkeypatch):
    monkeypatch.setenv("GROWTH_WORKERS", "1")
    assert parallel.workers() == 1 and parallel.explicit_cap() == 1
    assert parallel.capped(3) == 1
    monkeypatch.setenv("GROWTH_WORKERS", "2")
    assert parallel.workers() == 2 and parallel.capped(3) == 2 and parallel.capped(1) == 1
    monkeypatch.setenv("GROWTH_WORKERS", "nonsense")
    assert 1 <= parallel.workers() <= 8
    monkeypatch.setenv("GROWTH_WORKERS", "0")
    assert parallel.workers() == 1


def test_capped_never_raises_a_tools_own_number(monkeypatch):
    monkeypatch.setenv("GROWTH_WORKERS", "8")
    assert parallel.capped(3) == 3


# ---- ordered parallel map ---------------------------------------------------------------------------------------------
def test_pmap_keeps_input_order_whatever_finishes_first(monkeypatch):
    monkeypatch.setenv("GROWTH_WORKERS", "4")
    delays = [0.20, 0.01, 0.12, 0.0, 0.08, 0.02]

    def slow(i):
        time.sleep(delays[i])
        return i * 10
    assert parallel.pmap(slow, range(6)) == [0, 10, 20, 30, 40, 50]


def test_pmap_with_one_worker_is_a_plain_loop_in_this_thread(monkeypatch):
    monkeypatch.setenv("GROWTH_WORKERS", "1")
    seen = []
    assert parallel.pmap(lambda x: seen.append(threading.get_ident()) or x + 1, [1, 2, 3]) == [2, 3, 4]
    assert set(seen) == {threading.get_ident()}


def test_pmap_gives_the_same_results_serial_and_parallel(monkeypatch):
    f = lambda x: (x * x, str(x))  # noqa: E731
    monkeypatch.setenv("GROWTH_WORKERS", "1")
    one = parallel.pmap(f, range(40))
    monkeypatch.setenv("GROWTH_WORKERS", "6")
    assert parallel.pmap(f, range(40)) == one


def test_pmap_really_runs_side_by_side(monkeypatch):
    monkeypatch.setenv("GROWTH_WORKERS", "4")
    t0 = time.time()
    parallel.pmap(lambda _: time.sleep(0.3), range(4))
    assert time.time() - t0 < 0.9                  # four 0.3 s jobs in well under the 1.2 s of one after another


def test_pmap_raises_the_first_error_in_input_order(monkeypatch):
    monkeypatch.setenv("GROWTH_WORKERS", "4")

    def f(i):
        if i in (2, 5):
            raise ValueError(f"bad {i}")
        return i
    with pytest.raises(ValueError, match="bad 2"):
        parallel.pmap(f, range(8))


# ---- per-host fetch cap -----------------------------------------------------------------------------------------------
def test_host_caps_are_four_on_this_computer_and_two_elsewhere():
    assert parallel.host_cap("http://127.0.0.1:3000/x") == 4
    assert parallel.host_cap("http://localhost:3000/x") == 4
    assert parallel.host_cap("https://www.example.com/x") == 2


@pytest.mark.parametrize("url,cap", [("http://127.0.0.1:9/x", 4), ("https://example.com/x", 2)])
def test_fetch_many_never_exceeds_the_host_cap(monkeypatch, url, cap):
    monkeypatch.setenv("GROWTH_WORKERS", "8")
    limiter = parallel.HostLimiter()
    out = parallel.fetch_many([f"{url}{i}" for i in range(16)], lambda u: (time.sleep(0.03), u)[1], limiter=limiter)
    assert out == [f"{url}{i}" for i in range(16)]                      # input order
    host = parallel.host_of(url)
    assert 1 <= limiter.peak[host] <= cap


def test_fetch_many_gives_each_host_its_own_cap(monkeypatch):
    monkeypatch.setenv("GROWTH_WORKERS", "8")
    limiter = parallel.HostLimiter()
    urls = [f"https://a.example/{i}" for i in range(6)] + [f"https://b.example/{i}" for i in range(6)]
    parallel.fetch_many(urls, lambda u: time.sleep(0.03), limiter=limiter)
    assert limiter.peak["a.example"] <= 2 and limiter.peak["b.example"] <= 2


# ---- the browser pool -------------------------------------------------------------------------------------------------
def test_browser_capacity_is_three_by_default_and_growth_json_changes_it():
    assert parallel.browser_capacity({}) == 3
    assert parallel.browser_capacity({"resources": {"browser": 2}}) == 2
    assert parallel.browser_capacity({"resources": {"browser": 0}}) == 3


def test_browser_pool_never_holds_more_than_its_capacity_in_one_process(tmp_path):
    pool = parallel.BrowserPool(2, folder=tmp_path / "slots")
    now = peak = 0
    lock = threading.Lock()

    def job(_):
        nonlocal now, peak
        with pool.slot(poll=0.01):
            with lock:
                now += 1
                peak = max(peak, now)
            time.sleep(0.05)
            with lock:
                now -= 1
    threads = [threading.Thread(target=job, args=(i,)) for i in range(8)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert peak == 2


def _hold(folder, cap, log):
    pool = parallel.BrowserPool(cap, folder=folder)
    with pool.slot(poll=0.01):
        with open(log, "a") as f:
            f.write(f"in {time.time()}\n")
        time.sleep(0.25)
        with open(log, "a") as f:
            f.write(f"out {time.time()}\n")


@pytest.mark.skipif(parallel.fcntl is None, reason="file locks need POSIX")
def test_browser_pool_counts_across_processes(tmp_path):
    """Three `growth ready` runs side by side must still hold at most the pool's browsers in all (2 here), not 3 x 2."""
    log = tmp_path / "log.txt"
    ctx = multiprocessing.get_context("spawn")
    procs = [ctx.Process(target=_hold, args=(tmp_path / "slots", 2, str(log))) for _ in range(5)]
    [p.start() for p in procs]
    [p.join(60) for p in procs]
    events = sorted((float(l.split()[1]), 1 if l.startswith("in") else -1) for l in log.read_text().splitlines())
    assert len(events) == 10
    now = peak = 0
    for _, d in events:
        now += d
        peak = max(peak, now)
    assert peak <= 2


def test_a_crashed_holder_never_keeps_a_place(tmp_path):
    """A lock belongs to the process: when it ends the place is free (nothing to clean up)."""
    code = ("import sys; sys.path.insert(0, %r); import parallel, os; p = parallel.BrowserPool(1, folder=%r); s = p.slot(); s.__enter__(); os._exit(1)"
            % (str(ROOT / "kit" / "tools"), str(tmp_path / "slots")))
    subprocess.run([sys.executable, "-c", code])
    pool = parallel.BrowserPool(1, folder=tmp_path / "slots")
    t0 = time.time()
    with pool.slot(poll=0.01, timeout=5):
        pass
    assert time.time() - t0 < 2


# ---- the gate: which checks open a browser, and how they are scheduled ------------------------------------------------
@pytest.fixture(scope="module")
def checks():
    from gatelib import CHECKS
    return CHECKS


def test_every_check_that_opens_a_browser_is_flagged_or_prewarmed(checks):
    """A new browser check that is not marked would run in the serial phase: still right, just not side by side. This
    keeps the marks honest."""
    from gatelib.core import PREWARM
    warm_files = {f for _, files in PREWARM for f in files}
    direct = ("sync_playwright", "watched_requests", "check_widths", "need_browser")
    shared = ("measure(ctx)", "probe(ctx)")
    for c in checks.values():
        src = inspect.getsource(c.fn)
        if any(k in src for k in direct):
            assert c.browser, f"{c.cid} opens a browser: mark it @check(..., browser=True)"
        if any(k in src for k in shared):
            assert c.file in warm_files, f"{c.cid} reads a shared browser measurement: its file needs a @prewarm"
    assert {c.cid for c in checks.values() if c.browser} >= {"ui.contrast-states", "ui.phone", "tags.not-local", "page.surfaces-paint"}


def _ctx(**kw):
    from gatelib.core import Ctx
    base = dict(project=ROOT, url="http://127.0.0.1:9/x", path="/x", html="<html><body><h1>x</h1></body></html>", status=200)
    base.update(kw)
    return Ctx(**base)


def _fake_checks(n, log, hold=0.12):
    from gatelib.core import Check
    out = []
    for i in range(n):
        def fn(ctx, i=i):
            log.append(("in", i, time.time()))
            time.sleep(hold)
            ctx.ok(f"result {i}")
            if i % 2:
                ctx.warn(f"second line {i}", "fix")
            log.append(("out", i, time.time()))
        out.append(Check(f"t.b{i}", str(i), ("money",), "w", fn, "x.py", browser=True))
    out.append(Check("t.plain", "99", ("money",), "w", lambda ctx: ctx.ok("plain"), "x.py"))
    return out


def _run(todo, **kw):
    from gatelib import schedule
    ctx = _ctx(**kw)
    seconds = {}
    size = schedule.run_all(ctx, todo, seconds)
    return ctx, seconds, size


def _sorted_text(ctx):
    order = {"FAIL": 0, "WARN": 1, "OK": 2, "SKIP": 3}
    return [l.text() for l in sorted(ctx.lines, key=lambda l: (order[l.level], l.rule, l.cid))]


def test_gate_runs_browser_checks_side_by_side_and_prints_the_same_as_serial(monkeypatch, checks):
    monkeypatch.setenv("GROWTH_WORKERS", "1")
    log1 = []
    c1, s1, size1 = _run(_fake_checks(5, log1))
    monkeypatch.setenv("GROWTH_WORKERS", "8")
    log2 = []
    c2, s2, size2 = _run(_fake_checks(5, log2))
    assert size1 == 1 and size2 == 3                                    # the browser pool (3) is the limit
    assert _sorted_text(c1) == _sorted_text(c2)                         # the same lines, in the same printed order
    assert set(s1) == set(s2) == {"t.b0", "t.b1", "t.b2", "t.b3", "t.b4", "t.plain"}


def test_gate_growth_workers_1_runs_one_check_at_a_time(monkeypatch, checks):
    monkeypatch.setenv("GROWTH_WORKERS", "1")
    log = []
    _run(_fake_checks(4, log))
    now = peak = 0
    for kind, _, _ in sorted(log, key=lambda e: e[2]):
        now += 1 if kind == "in" else -1
        peak = max(peak, now)
    assert peak == 1


def test_gate_never_runs_more_browser_checks_than_the_pool(monkeypatch, checks):
    monkeypatch.setenv("GROWTH_WORKERS", "8")
    for cap in (2, 3):
        log = []
        _, _, size = _run(_fake_checks(7, log), cfg={"resources": {"browser": cap}})
        now = peak = 0
        for kind, _, _ in sorted(log, key=lambda e: e[2]):
            now += 1 if kind == "in" else -1
            peak = max(peak, now)
        assert size == cap and 2 <= peak <= cap


def test_gate_stays_serial_without_a_browser_page_or_url(monkeypatch, checks):
    monkeypatch.setenv("GROWTH_WORKERS", "8")
    for kw in ({"static": True}, {"html": None}, {"url": ""}):
        log = []
        _, _, size = _run(_fake_checks(4, log), **kw)
        assert size == 1, kw
    ctx_log = []
    from gatelib import schedule
    ctx = _ctx()
    ctx.cache["no_browser"] = True
    assert schedule.run_all(ctx, _fake_checks(4, ctx_log), {}) == 1


def test_gate_lines_of_one_check_keep_their_own_order(monkeypatch, checks):
    monkeypatch.setenv("GROWTH_WORKERS", "8")
    ctx, _, _ = _run(_fake_checks(6, []))
    mine = [l.what for l in ctx.lines if l.cid == "t.b3"]
    assert mine == ["result 3", "second line 3"]


# ---- the gate on the demo site: same output serial and side by side ----------------------------------------------------
def _free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def demo_base():
    port = _free_port()
    proc = subprocess.Popen([sys.executable, str(DEMO / "serve.py"), str(port)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/robots.txt", timeout=1).read()
                break
            except OSError:
                time.sleep(0.1)
        else:
            raise RuntimeError("the demo server did not start")
        yield f"http://127.0.0.1:{port}"
    finally:
        proc.terminate()
        proc.wait(timeout=10)


def _chromium_ready():
    if os.environ.get("GROWTH_SKIP_BROWSER") == "1":
        return False
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            p.chromium.launch(headless=True).close()
        return True
    except Exception:  # noqa: BLE001
        return False


def test_demo_gate_prints_the_same_serial_and_side_by_side(demo_base, tmp_path):
    if not _chromium_ready():
        pytest.skip("no headless chromium (python3 -m playwright install chromium)")
    only = "tags.not-local,ui.phone,page.surfaces-paint,layout.text-overflow,layout.under-header,layout.fold-gap,layout.hero-height"
    out = {}
    for w in ("1", "4"):
        proj = tmp_path / f"p{w}"
        shutil.copytree(DEMO / "project", proj)
        env = {**os.environ, "GROWTH_PROJECT": str(proj), "GROWTH_WORKERS": w}
        t0 = time.time()
        r = subprocess.run([sys.executable, str(GATE), "page", "/lawn-mowing", "--url", demo_base + "/lawn-mowing", "--type", "money",
                            "--only", only, "--no-link-status"], capture_output=True, text=True, env=env, cwd=proj, timeout=300)
        out[w] = (r.stdout, time.time() - t0)
        assert "Gate:" in r.stdout, r.stderr
    strip = lambda s: re.sub(r"url http://127.0.0.1:\d+", "url X", s)  # noqa: E731  (each run's own port is in the title)
    assert strip(out["1"][0]) == strip(out["4"][0])
    assert sum(1 for l in out["4"][0].splitlines() if l.startswith(("OK", "FAIL", "WARN"))) >= 6    # the browser checks really ran


# ---- inventory: the pages are read side by side but land in the sitemap's order ---------------------------------------
def test_inventory_is_identical_serial_and_side_by_side(demo_base, tmp_path):
    res = {}
    for w in ("1", "4"):
        proj = tmp_path / f"i{w}"
        shutil.copytree(DEMO / "project", proj)
        env = {**os.environ, "GROWTH_PROJECT": str(proj), "GROWTH_WORKERS": w}
        r = subprocess.run([sys.executable, str(ROOT / "kit" / "tools" / "inventory.py"), "--base", demo_base], capture_output=True, text=True,
                           env=env, cwd=proj, timeout=120)
        assert r.returncode == 0, r.stdout + r.stderr
        d = json.loads((proj / "inventory" / "inventory.json").read_text())
        d["meta"].pop("generated", None)
        d["meta"].pop("base", None)
        d["meta"].pop("sitemap_source", None)
        res[w] = d
    assert res["1"] == res["4"]
    assert [p["path"] for p in res["4"]["pages"]] == [p["path"] for p in res["1"]["pages"]] and len(res["4"]["pages"]) >= 5


# ---- Google stays paced; other tools keep their own limits -------------------------------------------------------------
def test_google_is_a_pacer_and_the_pace_tool_knows_nothing_of_parallel():
    import kits
    assert kits.resources()["google"]["kind"] == "pacer"
    pace_src = (ROOT / "kit" / "tools" / "pace.py").read_text()
    assert "import parallel" not in pace_src and "ThreadPool" not in pace_src
    for kind, j in kits.jobs().items():
        if j["resource"] == "google":
            assert j["way"] == "paced", f"{kind}: a job that reads Google must stay paced"


def test_no_parallel_code_calls_the_google_pacer_side_by_side():
    """parallel.py itself never mentions a search engine; tools that fetch side by side are not the paced ones."""
    src = (ROOT / "kit" / "tools" / "parallel.py").read_text().lower()
    assert "pace_google" not in src and "growth pace" in src          # it only names the rule it keeps


def test_ready_batch_and_runner_follow_the_worker_cap(monkeypatch, demo_project):
    import runner
    monkeypatch.setenv("GROWTH_WORKERS", "1")
    assert runner.Runner(project=demo_project, jobs=3).jobs == 1
    monkeypatch.delenv("GROWTH_WORKERS")
    assert runner.Runner(project=demo_project, jobs=3).jobs == 3


# ---- the work board: jobs whose way is ahead or parallel are handed out together; single is not -------------------------
def test_the_board_hands_out_ahead_and_parallel_jobs_at_the_same_time(tmp_path):
    import board
    import store
    from board_helpers import make_project
    st = store.Store(make_project(tmp_path))
    board.add_job("inventory", st=st)
    board.add_job("link-graph", st=st)
    for _ in range(3):
        board.add_job("shots", st=st)
    got = [board.claim(f"m{n}", st=st) for n in range(5)]
    assert all(got), "ahead and parallel jobs (resource: none or a free browser place) are all claimed side by side"
    assert {j["kind"] for j in got} == {"inventory", "link-graph", "shots"}
    assert len({j["holder"] for j in got}) == 5


def test_the_board_holds_a_single_way_job_while_one_of_its_kind_runs(tmp_path):
    import kits
    import board
    import store
    from board_helpers import make_project
    singles = [k for k, j in kits.jobs().items() if j["way"] == "single" and j["runner"] == "machine"]
    if not singles:
        pytest.skip("no machine job of the way 'single' in this manifest")
    st = store.Store(make_project(tmp_path))
    board.add_job(singles[0], st=st)
    board.add_job(singles[0], st=st)
    first = board.claim("a", st=st)
    assert first and board.claim("b", st=st) is None
