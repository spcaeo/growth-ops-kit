"""Issue #76: the interactive-session lock has a holder (pid, host, start, heartbeat), a scheduled run clears a stale one and logs
it, a clean session end removes it, and growth doctor warns on an old one."""
import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import harness  # noqa: E402
import new_project  # noqa: E402
import session_lock as sl  # noqa: E402
from wizard_helpers import ROOT, growth  # noqa: E402

CFG = {"automation": {"interactive_lock": True}}


@pytest.fixture
def proj(tmp_path):
    p = tmp_path / "proj"
    p.mkdir()
    (p / "growth.json").write_text(json.dumps({"name": "Ex", "site_url": "https://ex.example", **CFG}))
    return p


def dead_pid():
    c = subprocess.Popen([sys.executable, "-c", "pass"])
    c.wait()
    return c.pid


def lock(p):
    return p / "state" / "interactive.lock"


def put(p, pid, minutes_ago, host=None, session="s1"):
    d = lock(p)
    d.mkdir(parents=True, exist_ok=True)
    t = time.time() - 60 * minutes_ago
    (d / "holder.json").write_text(json.dumps({"pid": pid, "host": host or socket.gethostname(), "session": session,
                                               "started": sl.stamp(t), "heartbeat": sl.stamp(t)}))


def check(p):
    return sl.check(p, CFG)


def test_a_lock_with_a_dead_pid_and_an_old_heartbeat_is_cleared_and_logged(proj):
    put(proj, dead_pid(), minutes_ago=3 * 24 * 60)
    code, msg = check(proj)
    assert code == 0 and "stale" in msg and "gone" in msg and not lock(proj).exists()
    assert "cleared a stale interactive lock" in (proj / "state" / "session-lock.log").read_text()


def test_a_lock_with_a_live_pid_and_a_fresh_heartbeat_is_respected(proj):
    put(proj, os.getpid(), minutes_ago=2)
    code, msg = check(proj)
    assert code == 3 and "live session" in msg and lock(proj).exists()
    assert not (proj / "state" / "session-lock.log").exists()


def test_a_dead_pid_is_stale_even_with_a_fresh_heartbeat(proj):
    put(proj, dead_pid(), minutes_ago=1)
    assert check(proj)[0] == 0 and not lock(proj).exists()


def test_a_live_pid_with_a_heartbeat_older_than_the_limit_is_still_live(proj):
    put(proj, os.getpid(), minutes_ago=31)                # one long build sends no heartbeat: the session is still there
    code, msg = check(proj)
    assert code == 3 and "live session" in msg and lock(proj).exists()
    put(proj, os.getpid(), minutes_ago=7 * 60)
    assert check(proj)[0] == 3


def test_a_live_pid_with_no_sign_of_life_past_the_long_cap_is_cleared(proj):
    put(proj, os.getpid(), minutes_ago=8 * 60 + 5)        # open but abandoned
    code, msg = check(proj)
    assert code == 0 and "alive" in msg and "8 hours" in msg and not lock(proj).exists()
    put(proj, os.getpid(), minutes_ago=3 * 60)
    cfg = {"automation": {"interactive_lock": True, "lock_max_hours": 2}}
    assert sl.check(proj, cfg)[0] == 0


def test_a_dead_pid_with_an_old_heartbeat_is_cleared_and_an_unknown_pid_uses_the_heartbeat_limit(proj):
    put(proj, dead_pid(), minutes_ago=31)
    assert check(proj)[0] == 0 and not lock(proj).exists()
    put(proj, None, minutes_ago=31)
    assert check(proj)[0] == 0
    put(proj, None, minutes_ago=29)
    assert check(proj)[0] == 3


def test_the_limit_comes_from_growth_json(proj):
    put(proj, None, minutes_ago=10)
    assert sl.check(proj, {"automation": {"interactive_lock": True, "lock_stale_minutes": 5}})[0] == 0


def test_retire_removes_the_same_stale_record_and_keeps_a_renewed_lock(proj):
    put(proj, dead_pid(), minutes_ago=60)
    seen = sl.read(lock(proj))
    assert sl.retire(lock(proj), seen, CFG) and not lock(proj).exists()
    assert not [x for x in lock(proj).parent.iterdir() if ".gone-" in x.name]          # no tombstone is left behind
    put(proj, dead_pid(), minutes_ago=60)
    seen = sl.read(lock(proj))
    put(proj, os.getpid(), minutes_ago=0)                                           # the session renewed it after we looked
    assert not sl.retire(lock(proj), seen, CFG) and sl.read(lock(proj))["pid"] == os.getpid()
    assert not [x for x in lock(proj).parent.iterdir() if ".gone-" in x.name]


def test_a_session_that_renews_at_the_moment_of_clearing_keeps_its_lock(proj, monkeypatch):
    put(proj, dead_pid(), minutes_ago=60)
    real, fired = os.rename, []

    def racing_rename(a, b):
        if not fired:
            fired.append(1)
            put(proj, os.getpid(), minutes_ago=0)                                   # the session beats just before the rename
        return real(a, b)

    monkeypatch.setattr(sl.os, "rename", racing_rename)
    code, msg = check(proj)
    assert code == 3 and lock(proj).exists() and sl.read(lock(proj))["pid"] == os.getpid()
    assert not (proj / "state" / "session-lock.log").exists()
    put(proj, dead_pid(), minutes_ago=60)
    fired.clear()
    r, h = sl.take(proj, CFG, 4242, "other")
    assert r == "held" and h["pid"] == os.getpid() and lock(proj).exists()


def test_a_lock_from_another_host_is_judged_by_its_heartbeat_only(proj):
    put(proj, dead_pid(), minutes_ago=2, host="some-other-machine")
    assert check(proj)[0] == 3                          # the pid means nothing on this machine
    put(proj, dead_pid(), minutes_ago=45, host="some-other-machine")
    assert check(proj)[0] == 0


def test_an_old_lock_folder_with_no_holder_file_is_stale_by_its_age_and_a_new_one_is_not(proj):
    d = lock(proj)
    d.mkdir(parents=True)
    assert check(proj)[0] == 3                          # just made: a session is writing its holder file
    old = time.time() - 3 * 86400
    os.utime(d, (old, old))
    assert check(proj)[0] == 0 and not d.exists()       # the case in the issue: three days old, no pid, no heartbeat


def test_no_lock_means_a_scheduled_run_goes_on(proj):
    assert check(proj) == (0, "no interactive lock")


def test_take_writes_the_holder_and_a_live_holder_keeps_the_lock(proj):
    r, h = sl.take(proj, CFG, os.getpid(), "sess-a")
    assert r == "taken" and h["pid"] == os.getpid() and h["host"] == socket.gethostname() and h["session"] == "sess-a"
    assert h["started"] and h["heartbeat"]
    assert sl.take(proj, CFG, 4242, "sess-b")[0] == "held"          # another live session keeps it
    assert sl.take(proj, CFG, os.getpid(), "sess-a")[0] == "renewed"


def test_take_clears_a_stale_lock_first(proj):
    put(proj, dead_pid(), minutes_ago=500, session="old")
    r, h = sl.take(proj, CFG, os.getpid(), "new")
    assert r == "cleared-and-taken" and h["session"] == "new" and "cleared a stale" in (proj / "state" / "session-lock.log").read_text()


def test_the_heartbeat_moves_forward_and_is_not_rewritten_every_second(proj, monkeypatch):
    sl.take(proj, CFG, os.getpid(), "s")
    put(proj, os.getpid(), minutes_ago=10, session="s")
    assert sl.beat(proj, CFG, os.getpid(), "s") in ("renewed",)
    h = sl.read(lock(proj))
    assert time.time() - sl.parse_stamp(h["heartbeat"]) < 5
    assert sl.beat(proj, CFG, os.getpid(), "s") == "fresh"          # a second beat right after writes nothing


def test_a_beat_takes_the_lock_again_after_a_scheduled_run_cleared_it(proj):
    put(proj, dead_pid(), minutes_ago=40, session="s")
    assert check(proj)[0] == 0 and not lock(proj).exists()
    assert sl.beat(proj, CFG, os.getpid(), "s") == "taken" and lock(proj).exists()


def test_a_clean_end_removes_only_its_own_lock(proj):
    sl.take(proj, CFG, os.getpid(), "mine")
    assert sl.release(proj, CFG, os.getpid(), "other") == "not-mine" and lock(proj).exists()
    assert sl.release(proj, CFG, os.getpid(), "mine") == "released" and not lock(proj).exists()
    assert sl.release(proj, CFG, os.getpid(), "mine") == "none"


def hook(p, sub, session, *extra):
    return subprocess.run([sys.executable, str(ROOT / "growth"), "session_lock", sub, "--pid", str(os.getpid()), *extra],
                          input=json.dumps({"session_id": session, "hook_event_name": sub}), capture_output=True, text=True,
                          env={**os.environ, "GROWTH_PROJECT": str(p)})


def test_the_hooks_take_and_release_through_the_growth_command(proj):
    r = hook(proj, "take", "S1")
    assert r.returncode == 0 and sl.read(lock(proj))["session"] == "S1" and sl.read(lock(proj))["pid"] == os.getpid()
    assert hook(proj, "beat", "S1").returncode == 0
    assert hook(proj, "release", "S1").returncode == 0 and not lock(proj).exists()


def test_a_project_that_does_not_use_the_lock_is_left_alone(tmp_path):
    p = tmp_path / "plain"
    p.mkdir()
    (p / "growth.json").write_text(json.dumps({"name": "Ex", "site_url": "https://ex.example"}))
    assert hook(p, "take", "S1").returncode == 0 and not (p / "state").exists()


def test_the_check_command_exit_codes(proj):
    run = lambda: subprocess.run([sys.executable, str(ROOT / "growth"), "session_lock", "check"], capture_output=True, text=True,  # noqa: E731
                                 env={**os.environ, "GROWTH_PROJECT": str(proj)})
    put(proj, os.getpid(), minutes_ago=1)
    assert run().returncode == 3
    put(proj, dead_pid(), minutes_ago=1)
    r = run()
    assert r.returncode == 0 and "cleared a stale interactive lock" in r.stdout


def test_status_and_clear(proj):
    env = {**os.environ, "GROWTH_PROJECT": str(proj)}
    put(proj, dead_pid(), minutes_ago=60)
    out = subprocess.run([sys.executable, str(ROOT / "growth"), "session_lock", "status"], capture_output=True, text=True, env=env).stdout
    assert "STALE" in out
    assert "cleared" in subprocess.run([sys.executable, str(ROOT / "growth"), "session_lock", "clear"], capture_output=True, text=True, env=env).stdout
    assert not lock(proj).exists()


# ---- growth doctor ------------------------------------------------------------------------------------------------
def a16(tmp_path, folder):
    lines = growth(tmp_path, "doctor", cwd=folder).stdout.splitlines()
    i = next(i for i, l in enumerate(lines) if "A16" in l)
    return " ".join(lines[i:i + 2])        # the step line and its fix line


def test_doctor_warns_on_an_old_lock_and_is_quiet_for_a_live_one(tmp_path):
    folder, _ = new_project.make(tmp_path / "p", "https://shop.example")
    assert a16(tmp_path, folder).startswith("OK") and "no interactive lock" in a16(tmp_path, folder)
    put(folder, os.getpid(), minutes_ago=3)
    assert a16(tmp_path, folder).startswith("OK") and "live session" in a16(tmp_path, folder)
    put(folder, dead_pid(), minutes_ago=3 * 24 * 60)
    line = a16(tmp_path, folder)
    assert line.startswith("TODO") and "stale" in line and "session_lock clear" in line


# ---- the hooks that keep the lock ---------------------------------------------------------------------------------
def settings(folder):
    return json.loads((folder / ".claude" / "settings.json").read_text())


def lock_cmds(s):
    return {ev: [h["command"] for e in entries for h in e["hooks"] if "session_lock" in h["command"]] for ev, entries in s["hooks"].items()}


def test_the_lock_hooks_are_installed_only_when_the_project_uses_the_lock(tmp_path):
    plain, _ = new_project.make(tmp_path / "plain", "https://shop.example")
    assert not any(lock_cmds(settings(plain)).values())
    cfg = json.loads((plain / "growth.json").read_text())
    cfg["automation"] = {"interactive_lock": True}
    (plain / "growth.json").write_text(json.dumps(cfg))
    assert [r for r in harness.check(plain, cfg) if r[0] == "Interactive-session lock hooks"][0][1] == "todo"
    harness.install(plain, "x", "https://shop.example", cfg=cfg)
    c = lock_cmds(settings(plain))
    assert c["SessionStart"][0].endswith("session_lock take") and c["SessionEnd"][0].endswith("session_lock release")
    assert c["PostToolUse"][0].endswith("session_lock beat") and c["UserPromptSubmit"][0].endswith("session_lock beat")
    assert [r for r in harness.check(plain, cfg) if r[0] == "Interactive-session lock hooks"][0][1] == "ok"
    harness.install(plain, "x", "https://shop.example", cfg=cfg)                    # again: nothing is added twice
    assert all(len(v) == 1 for v in lock_cmds(settings(plain)).values() if v)
    s = settings(plain)
    assert any("update --on-start" in h["command"] for e in s["hooks"]["SessionStart"] for h in e["hooks"])   # the owner's own hooks stay


def test_the_holder_pid_can_be_set_from_the_environment_and_is_otherwise_a_live_ancestor(monkeypatch):
    monkeypatch.setenv("GROWTH_SESSION_PID", "4321")
    assert sl.session_pid() == 4321
    monkeypatch.delenv("GROWTH_SESSION_PID")
    pid = sl.session_pid()
    assert pid is None or sl.pid_alive(pid)
