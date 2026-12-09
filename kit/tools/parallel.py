"""Side-by-side work for the kit's tools: one place for the worker cap, ordered parallel maps, per-host fetch limits and the
browser pool. Standard library only.

  GROWTH_WORKERS=<n>   the most things any tool runs at once (default min(8, cpu count)); GROWTH_WORKERS=1 gives the old
                       one-after-another behaviour everywhere.

Rules every caller keeps (they are the owner's, not a style):
  - Results come back in the INPUT order, whatever order the work finished in, so printed output never depends on timing.
  - Google searches are never run side by side: they go through `growth pace google` (pace.py), which this module does not touch.
  - A host gets at most `host_cap(url)` requests at once: 4 for this computer's own addresses, 2 for anything else.
  - Headless browsers: at most the pool capacity (kits.json resources.browser, growth.json resources.browser, default 3) run at
    once on this computer for one project, counted ACROSS processes with file locks (BrowserPool), so three `growth ready` runs
    side by side still open three browsers in all, not nine.
"""
from __future__ import annotations

import hashlib
import os
import tempfile
import threading
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

try:                                   # POSIX; on Windows there is no fcntl and the pool counts inside one process only
    import fcntl
except ImportError:                    # pragma: no cover
    fcntl = None

LOCAL_HOSTS = ("127.0.0.1", "localhost", "::1", "[::1]", "0.0.0.0")
LOCAL_HOST_CAP = 4
REMOTE_HOST_CAP = 2
DEFAULT_BROWSERS = 3


def workers(default: int | None = None) -> int:
    """How many things may run at once: $GROWTH_WORKERS (an integer of 1 or more), else `default`, else min(8, cpu count)."""
    raw = os.environ.get("GROWTH_WORKERS", "").strip()
    if raw:
        try:
            return max(1, int(raw))
        except ValueError:
            pass
    return max(1, default if default else min(8, os.cpu_count() or 1))


def explicit_cap() -> int | None:
    """$GROWTH_WORKERS when the person set it, else None (a tool then keeps its own default)."""
    raw = os.environ.get("GROWTH_WORKERS", "").strip()
    try:
        return max(1, int(raw)) if raw else None
    except ValueError:
        return None


def capped(n: int) -> int:
    """A tool's own number of side-by-side jobs, lowered to $GROWTH_WORKERS when that is set (never raised)."""
    cap = explicit_cap()
    return max(1, min(int(n), cap) if cap else int(n))


def pmap(fn, items, max_workers: int | None = None):
    """[fn(x) for x in items], run side by side on threads, results in the INPUT order. With one worker (or one item) it is a
    plain loop in this thread: the old behaviour exactly. An exception in a call is raised here, for the first item (in input
    order) that failed, after the others finished."""
    items = list(items)
    n = min(len(items), workers() if max_workers is None else capped(max_workers))
    if n <= 1:
        return [fn(x) for x in items]
    with ThreadPoolExecutor(max_workers=n) as ex:
        futs = [ex.submit(fn, x) for x in items]
        return [f.result() for f in futs]


# ------------------------------------------------------------------ per-host politeness
def host_of(url: str) -> str:
    return (urllib.parse.urlsplit(url or "").hostname or "").lower()


def is_local(url: str) -> bool:
    return host_of(url) in LOCAL_HOSTS or host_of(url).endswith(".localhost")


def host_cap(url: str) -> int:
    """The most requests at once to this address's host: 4 on this computer, 2 anywhere else."""
    return LOCAL_HOST_CAP if is_local(url) else REMOTE_HOST_CAP


class HostLimiter:
    """A semaphore per host: `with limiter.slot(url):` waits while that host already has host_cap(url) requests in flight."""

    def __init__(self, cap_of=host_cap):
        self.cap_of = cap_of
        self._lock = threading.Lock()
        self._sems: dict[str, threading.BoundedSemaphore] = {}
        self.peak: dict[str, int] = {}
        self._now: dict[str, int] = {}

    def slot(self, url: str):
        host = host_of(url)
        with self._lock:
            sem = self._sems.setdefault(host, threading.BoundedSemaphore(self.cap_of(url)))
        return _Slot(self, host, sem)


class _Slot:
    def __init__(self, limiter, host, sem):
        self.l, self.host, self.sem = limiter, host, sem

    def __enter__(self):
        self.sem.acquire()
        with self.l._lock:
            n = self.l._now[self.host] = self.l._now.get(self.host, 0) + 1
            self.l.peak[self.host] = max(self.l.peak.get(self.host, 0), n)

    def __exit__(self, *exc):
        with self.l._lock:
            self.l._now[self.host] -= 1
        self.sem.release()


def fetch_many(urls, fetch, max_workers: int | None = None, limiter: HostLimiter | None = None):
    """[fetch(u) for u in urls] side by side, results in input order, never more than host_cap(u) at once to one host and
    never more than `max_workers` (default the worker cap) in all."""
    limiter = limiter or HostLimiter()

    def one(u):
        with limiter.slot(u):
            return fetch(u)
    return pmap(one, urls, max_workers)


# ------------------------------------------------------------------ the browser pool
def browser_capacity(cfg: dict | None = None) -> int:
    """How many headless browsers may run at once: growth.json resources.browser, else kits.json resources.browser.capacity, else 3."""
    n = None
    over = (cfg or {}).get("resources") or {}
    if isinstance(over.get("browser"), int) and over["browser"] > 0:
        n = over["browser"]
    if n is None:
        try:
            import kits
            n = int((kits.resources().get("browser") or {}).get("capacity") or 0) or None
        except Exception:  # noqa: BLE001  a missing or odd manifest never stops a check
            n = None
    return max(1, n or DEFAULT_BROWSERS)


class BrowserPool:
    """`with pool.slot():` holds one of `capacity` browser places for this project, on this computer, across every process.
    A place is an advisory file lock (released by the system when the process ends, so a crashed run never keeps one).
    The folder is in the temp area, never inside the project or the kit."""

    def __init__(self, capacity: int, project=None, folder=None):
        self.capacity = max(1, int(capacity))
        tag = hashlib.sha1(str(Path(project).resolve() if project else "kit").encode()).hexdigest()[:12]
        uid = os.getuid() if hasattr(os, "getuid") else 0     # /tmp is shared between users on Linux: one pool folder each
        self.folder = Path(folder) if folder else Path(tempfile.gettempdir()) / f"growth-browser-pool-{uid}-{tag}"
        self._local = threading.BoundedSemaphore(self.capacity)
        self.waited = 0.0

    def slot(self, poll: float = 0.1, timeout: float = 900.0):
        return _PoolSlot(self, poll, timeout)


class _PoolSlot:
    def __init__(self, pool, poll, timeout):
        self.pool, self.poll, self.timeout, self.fh, self.held = pool, poll, timeout, None, False

    def __enter__(self):
        t0 = time.monotonic()
        if not self.pool._local.acquire(timeout=self.timeout):
            return self                              # waited too long: go on without a place rather than hang a gate for ever
        self.held = True
        if fcntl is None:
            return self
        try:
            self.pool.folder.mkdir(parents=True, exist_ok=True)
        except OSError:
            return self
        while True:
            for i in range(self.pool.capacity):
                try:
                    fh = open(self.pool.folder / f"slot-{i}.lock", "a+")
                except OSError:
                    return self
                try:
                    fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    self.fh = fh
                    self.pool.waited += time.monotonic() - t0
                    return self
                except OSError:
                    fh.close()
            if time.monotonic() - t0 > self.timeout:
                return self
            time.sleep(self.poll)

    def __exit__(self, *exc):
        if self.fh is not None:
            try:
                fcntl.flock(self.fh, fcntl.LOCK_UN)
            finally:
                self.fh.close()
                self.fh = None
        if self.held:
            self.held = False
            self.pool._local.release()
