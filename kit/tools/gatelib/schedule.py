"""Run a page's checks: the ones that open a headless browser run side by side (up to the browser pool), the rest run in order.

Why only the browser checks: on a real page every other check takes under a hundredth of a second, so the gate's time is the
browsers (a page measured in 17 s serially: six checks held 17 of those seconds, the other 177 held the last 0.1). Those six are
independent of each other (each opens its own browser), so they run together; the checks that share one measurement
(layout, overflow) get it taken once, in its own browser job, before they run.

Rules kept (the owner's, see kit/tools/parallel.py):
  - at most browser_capacity() browsers at once for the project on this computer, counted across processes (BrowserPool);
  - GROWTH_WORKERS=1, --no-browser, static mode and a page that did not load keep the old one-after-another run;
  - the printed result does not depend on timing: the gate sorts its lines by (level, rule, check id), and one check's own
    lines stay in the order that check wrote them.
"""
from __future__ import annotations

import copy
import time
from concurrent.futures import ThreadPoolExecutor

import parallel

from .core import PREWARM, run_check


def view(ctx):
    """A copy of the context for one side-by-side job: its own result lines, the SAME cache (so a measurement one job keeps is
    seen by the others). Nothing else is written while a job runs."""
    v = copy.copy(ctx)
    v.lines, v.skipped, v._cur = [], [], None
    return v


def plan(ctx, todo):
    """([browser checks], [(measurement, files)], pool size) for a side-by-side run, or ([], [], 1) when the run stays serial."""
    if ctx.static or not ctx.html or ctx.cache.get("no_browser") or not ctx.url:
        return [], [], 1
    heavy = [c for c in todo if c.browser]
    files = {c.file for c in todo}
    warm = [(fn, f) for fn, f in PREWARM if files & set(f)]
    jobs = len(heavy) + len(warm)
    pool = min(parallel.browser_capacity(ctx.cfg), parallel.workers(), jobs)
    return (heavy, warm, pool) if pool > 1 else ([], [], 1)


def run_all(ctx, todo, seconds, pool=None):
    """Run every check in `todo` on `ctx`, filling ctx.lines and ctx.skipped and `seconds` (check id -> seconds)."""
    def timed(c, cx):
        t0 = time.perf_counter()
        try:
            run_check(cx, c)
        finally:
            seconds[c.cid] = time.perf_counter() - t0

    heavy, warm, size = plan(ctx, todo)
    if size <= 1:
        for c in todo:
            timed(c, ctx)
        return 1
    try:
        ctx.root()                                   # the parsed page is built once here, before anything reads it from two threads
    except Exception:                                # noqa: BLE001  a page that will not parse is reported by the checks, as before
        pass
    pool = pool or parallel.BrowserPool(parallel.browser_capacity(ctx.cfg), ctx.project)
    views = {c.cid: view(ctx) for c in heavy}

    def job_check(c):
        with pool.slot():
            timed(c, views[c.cid])

    def job_warm(fn):
        with pool.slot():
            try:
                fn(view(ctx))                         # fills ctx.cache; a failure is reported by the checks that read it, as before
            except Exception:                         # noqa: BLE001  (Skip, Missing, no browser: the check says so itself)
                pass

    with ThreadPoolExecutor(max_workers=size) as ex:
        futs = [ex.submit(job_check, c) for c in heavy] + [ex.submit(job_warm, fn) for fn, _ in warm]
        for f in futs:
            f.result()
    for c in todo:                                     # the other checks, in order, now that every shared measurement is kept
        if not c.browser:
            timed(c, ctx)
    for c in todo:                                     # then the browser checks' lines, in the same order as the todo list
        if c.cid in views:
            ctx.lines.extend(views[c.cid].lines)
            ctx.skipped.extend(views[c.cid].skipped)
    return size
