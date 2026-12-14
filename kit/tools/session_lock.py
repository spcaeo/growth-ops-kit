#!/usr/bin/env python3
"""The interactive-session lock: a scheduled (operator) run must not change files while a person works in a session, and it
must never be shut out for good by a session that is long gone (issue #76: a lock stayed for three days and three scheduled
runs shipped nothing).

The lock is a folder (growth.json automation.interactive_lock, default state/interactive.lock). Inside it, holder.json says who
holds it: the pid, the host, when it started and a heartbeat that the session refreshes while it works. A lock is STALE when
its holder's pid is gone (same host), or, when the pid is unknown or the holder is on another host, its heartbeat is older than
the limit (growth.json automation.lock_stale_minutes, default 30). A holder whose pid is alive on this host is live however old
its heartbeat is (one long build in a session sends no heartbeat for an hour); only an open but abandoned session is cleared,
after automation.lock_max_hours (default 8). A folder with no holder.json (written by an older script) is stale when the folder
itself is older than the limit. A stale lock is renamed away first and removed only when it is still the same stale record, so a
session that renewed it at that moment keeps it.

  growth session_lock take [--pid N]    a session starts: take the lock (clears a stale one first; a live holder keeps it)
  growth session_lock beat              a session works: refresh the heartbeat (takes the lock again when it was cleared)
  growth session_lock release           a session ends cleanly: remove the lock, only when this session holds it
  growth session_lock check             a scheduled run: exit 0 = free or stale (cleared and logged), exit 3 = a live session holds it
  growth session_lock status            who holds it, and whether that is stale (exit 0 either way)
  growth session_lock clear             remove the lock by hand (use it only when the holder is really gone)

Run from a Claude Code hook, the hook input on stdin (JSON with session_id) names the session; the holder's pid is the Claude
process (found above this one in the process tree), or --pid / $GROWTH_SESSION_PID. The hooks are installed by `growth wizard
--repair` when growth.json sets automation.interactive_lock. A cleared stale lock is written to state/session-lock.log.
"""
from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import atomic  # noqa: E402

DEFAULT_LOCK = "state/interactive.lock"
DEFAULT_STALE_MIN = 30
DEFAULT_MAX_HOURS = 8      # a live pid holds the lock this long without a heartbeat (an open but abandoned session ends here)
BEAT_EVERY_S = 60          # a heartbeat is rewritten at most this often, so a busy session does not write a file on every tool call
HOLDER = "holder.json"
LOG = "state/session-lock.log"


def settings(cfg: dict | None) -> dict:
    a = (cfg or {}).get("automation") or {}
    raw = a.get("interactive_lock")
    return {"configured": bool(raw), "path": raw if isinstance(raw, str) and raw.strip() else DEFAULT_LOCK,
            "stale_s": 60 * float(a.get("lock_stale_minutes") or DEFAULT_STALE_MIN),
            "max_s": 3600 * float(a.get("lock_max_hours") or DEFAULT_MAX_HOURS)}


def lock_dir(project: Path, cfg: dict | None) -> Path:
    p = Path(settings(cfg)["path"])
    return p if p.is_absolute() else Path(project) / p


def now() -> float:
    return time.time()


def stamp(t: float) -> str:
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_stamp(s) -> float | None:
    try:
        return datetime.strptime(str(s), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()
    except ValueError:
        return None


def pid_alive(pid) -> bool:
    try:
        pid = int(pid)
        if pid <= 0:
            return False
        os.kill(pid, 0)
    except (ProcessLookupError, ValueError, OverflowError, TypeError):
        return False
    except PermissionError:          # it exists and belongs to someone else
        return True
    return True


def read(d: Path) -> dict | None:
    """The holder record, {} for a lock folder with no readable record, None when there is no lock."""
    d = Path(d)
    if not d.is_dir():
        return None
    try:
        h = json.loads((d / HOLDER).read_text())
        return h if isinstance(h, dict) else {}
    except (OSError, ValueError):
        return {}


def age_s(holder: dict, d: Path, t: float | None = None) -> float:
    """Seconds since the holder's last sign of life: its heartbeat, else its start, else the folder's own age."""
    t = now() if t is None else t
    for k in ("heartbeat", "started"):
        w = parse_stamp(holder.get(k))
        if w is not None:
            return max(0.0, t - w)
    try:
        return max(0.0, t - Path(d).stat().st_mtime)
    except OSError:
        return 0.0


def stale_reason(holder: dict | None, d: Path, limit_s: float, host: str | None = None, t: float | None = None,
                 max_s: float = 3600 * DEFAULT_MAX_HOURS) -> str:
    """Why this lock is stale, or '' when a live session holds it (or there is no lock).
    Same host and a pid: gone = stale, alive = live until max_s (heartbeats only come with a tool call, so a long build or a
    reading owner sends none). No pid, or another host: the heartbeat limit decides."""
    if holder is None:
        return ""
    host = host or socket.gethostname()
    a = age_s(holder, d, t)
    if holder.get("pid") and holder.get("host") in (None, "", host):
        if not pid_alive(holder["pid"]):
            return f"its holder (pid {holder['pid']}) is gone"
        if a > max_s:
            return f"its holder (pid {holder['pid']}) is alive but gave no sign of life for {int(a // 3600)} hours (limit {int(max_s // 3600)})"
        return ""
    if a > limit_s:
        return f"no sign of life for {int(a // 60)} minutes (limit {int(limit_s // 60)})"
    return ""


def why_stale(h: dict | None, d: Path, cfg: dict | None) -> str:
    s = settings(cfg)
    return stale_reason(h, d, s["stale_s"], max_s=s["max_s"])


def log(project: Path, line: str) -> None:
    try:
        f = Path(project) / LOG
        f.parent.mkdir(parents=True, exist_ok=True)
        with open(f, "a") as fh:
            fh.write(f"{stamp(now())} {line}\n")
    except OSError:
        pass


def clear(d: Path) -> None:
    shutil.rmtree(d, ignore_errors=True)


def retire(d: Path, seen: dict, cfg: dict | None = None) -> bool:
    """Remove a lock that was judged stale from the record `seen`, without deleting a lock that was renewed or taken since.
    The folder is renamed to a tombstone (one atomic step), its holder is read again, and it is deleted only when that is
    still the same stale record; otherwise it is put back. True = removed."""
    d = Path(d)
    tomb = d.with_name(f"{d.name}.gone-{os.getpid()}-{time.time_ns()}")
    try:
        os.rename(d, tomb)
    except OSError:                       # it is gone already, or cannot be moved
        return False
    cur = read(tomb)
    if cur == seen and why_stale(cur, tomb, cfg):
        shutil.rmtree(tomb, ignore_errors=True)
        return True
    try:
        os.rename(tomb, d)                # renewed in between: it is live again
    except OSError:                       # someone made a new lock meanwhile; the new one wins
        shutil.rmtree(tomb, ignore_errors=True)
    return False


def clear_stale(project: Path, cfg: dict | None, d: Path, h: dict, why: str) -> bool:
    if not retire(d, h, cfg):
        return False
    log(project, f"cleared a stale interactive lock ({describe(h, d)}; {why})")
    return True


def describe(h: dict, d: Path) -> str:
    if not h:
        return f"a lock folder with no holder record, {int(age_s(h, d) // 60)} minutes old"
    return (f"held by pid {h.get('pid') or '?'} on {h.get('host') or '?'} since {h.get('started') or '?'}, "
            f"last sign of life {int(age_s(h, d) // 60)} minutes ago")


def write_holder(d: Path, h: dict) -> None:
    atomic.write_json(Path(d) / HOLDER, h)


def new_holder(pid, session: str, t: float | None = None) -> dict:
    t = now() if t is None else t
    return {"pid": pid, "host": socket.gethostname(), "session": session or "", "started": stamp(t), "heartbeat": stamp(t)}


def mine(h: dict, pid, session: str) -> bool:
    return bool(h) and ((session and h.get("session") == session) or (not session and pid and h.get("pid") == pid))


def take(project: Path, cfg: dict, pid, session: str = "") -> tuple[str, dict | None]:
    """('taken' | 'renewed' | 'cleared-and-taken' | 'held', holder). A lock held by a live session is left alone."""
    d, cleared = lock_dir(project, cfg), False
    for _ in range(4):
        h = read(d)
        if h is not None:
            if mine(h, pid, session):
                h["heartbeat"] = stamp(now())
                h["pid"] = pid or h.get("pid")
                try:
                    write_holder(d, h)
                except OSError:           # the folder was moved away at this moment: look again
                    continue
                return "renewed", h
            why = why_stale(h, d, cfg)
            if not why:
                return "held", h
            cleared = clear_stale(project, cfg, d, h, why) or cleared
            if read(d) is not None:       # it was renewed or taken in between: look again
                continue
        d.parent.mkdir(parents=True, exist_ok=True)
        try:
            d.mkdir()
        except FileExistsError:           # another process took it a moment ago: look again
            continue
        h = new_holder(pid, session)
        write_holder(d, h)
        return ("cleared-and-taken" if cleared else "taken"), h
    return "held", read(d)


def beat(project: Path, cfg: dict, pid, session: str = "") -> str:
    d = lock_dir(project, cfg)
    h = read(d)
    if h and mine(h, pid, session):
        w = parse_stamp(h.get("heartbeat"))
        if w is not None and now() - w < BEAT_EVERY_S:
            return "fresh"
    return take(project, cfg, pid, session)[0]


def release(project: Path, cfg: dict, pid, session: str = "") -> str:
    d = lock_dir(project, cfg)
    h = read(d)
    if h is None:
        return "none"
    if mine(h, pid, session):
        clear(d)
        return "released"
    return "not-mine"


def check(project: Path, cfg: dict) -> tuple[int, str]:
    """For a scheduled run: (0, why) when it may go on, (3, who) when a live session holds the lock. A stale lock is cleared and logged."""
    d = lock_dir(project, cfg)
    h = read(d)
    if h is None:
        return 0, "no interactive lock"
    why = why_stale(h, d, cfg)
    if why and clear_stale(project, cfg, d, h, why):
        return 0, f"cleared a stale interactive lock ({why}); logged in {LOG}"
    if why and read(d) is None:           # gone while we looked
        return 0, "no interactive lock"
    h = read(d) or h
    return 3, f"a live session holds the interactive lock ({describe(h, d)}): stay read-only"


def problems(project: Path, cfg: dict) -> list[str]:
    """For growth doctor: one line when a lock is stale, none otherwise."""
    d = lock_dir(project, cfg)
    h = read(d)
    why = why_stale(h, d, cfg)
    try:
        shown = d.relative_to(project)
    except ValueError:
        shown = d
    return [f"the interactive lock {shown} is stale: {describe(h, d)}; {why}"] if why else []


# -- who is the holder -----------------------------------------------------------------------------------------------------
SHELLS = {"sh", "bash", "zsh", "dash", "fish", "env", "python", "python3", "growth", "node", "sudo", "nohup", "timeout"}


def _ps(pid: int) -> tuple[int, str]:
    try:
        out = subprocess.run(["ps", "-o", "ppid=", "-o", "command=", "-p", str(pid)], capture_output=True, text=True, timeout=5).stdout.strip()
        ppid, _, cmd = out.partition(" ")
        return int(ppid), cmd.strip()
    except (OSError, ValueError, subprocess.SubprocessError):
        return 0, ""


def session_pid() -> int | None:
    """The Claude process above this one: $GROWTH_SESSION_PID, else the nearest ancestor whose command names claude, else the
    nearest ancestor that is not a shell or a script runner. None when nothing fits (the heartbeat alone then decides)."""
    env = os.environ.get("GROWTH_SESSION_PID", "")
    if env.isdigit():
        return int(env)
    chain, p = [], os.getppid()
    for _ in range(12):
        if p <= 1:
            break
        ppid, cmd = _ps(p)
        if not cmd:
            break
        chain.append((p, cmd))
        p = ppid
    for pid, cmd in chain:
        first = os.path.basename(cmd.split(" ")[0]) if cmd else ""
        if first == "claude" or "claude-code" in cmd or "/claude " in cmd + " ":
            return pid
    for pid, cmd in chain:
        if os.path.basename(cmd.split(" ")[0]) not in SHELLS and "/growth" not in cmd:
            return pid
    return None


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    sub, rest = argv[0], argv[1:]
    pid = int(rest[rest.index("--pid") + 1]) if "--pid" in rest else None
    session = ""
    if sub in ("take", "beat", "release") and not sys.stdin.isatty():
        import select
        try:
            if select.select([sys.stdin], [], [], 1.0)[0]:          # a hook gives its input at once; a script with an open, silent stdin never hangs us
                session = str(json.loads(sys.stdin.read() or "{}").get("session_id") or "")
        except (ValueError, OSError, AttributeError):
            pass
    import config
    project = config.find_project()
    if not project:
        if sub in ("take", "beat", "release"):
            return 0                      # a hook in a folder that is not a project never breaks a session
        print("growth session_lock: not inside a growth project (set GROWTH_PROJECT)", file=sys.stderr)
        return 2
    cfg = config.load_cfg(project)
    d = lock_dir(project, cfg)
    if sub in ("take", "beat", "release") and not (settings(cfg)["configured"] or d.is_dir()):
        return 0                          # not used by this project (growth.json automation.interactive_lock is not set)
    if sub in ("take", "beat"):
        pid = pid or session_pid()
        if sub == "take":
            r, h = take(project, cfg, pid, session)
            print(f"interactive lock {r}" + (f": {describe(h, d)}" if r == "held" else ""))
        else:
            beat(project, cfg, pid, session)
        return 0
    if sub == "release":
        pid = pid or session_pid()
        print(f"interactive lock {release(project, cfg, pid, session)}")
        return 0
    if sub == "check":
        code, msg = check(project, cfg)
        print(msg, file=sys.stderr if code else sys.stdout)
        return code
    if sub == "status":
        h = read(d)
        if h is None:
            print(f"no interactive lock ({d})")
        else:
            why = why_stale(h, d, cfg)
            print(f"{d}: {describe(h, d)}" + (f"; STALE: {why}" if why else "; live"))
        return 0
    if sub == "clear":
        if read(d) is None:
            print("no interactive lock")
        else:
            clear(d)
            log(project, "interactive lock cleared by hand")
            print("interactive lock cleared")
        return 0
    print(f"growth session_lock: unknown command '{sub}' (take, beat, release, check, status, clear)", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
