"""growth update: versions, release notes, the safety rules of an automatic update (a local bare repo plays the origin),
the 24 hour throttle, the opt-out, the session-start hook output and its install. No real network, no real home folder."""
import json
import os
import select
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

import atomic
import harness
import new_project
import update

ROOT = Path(__file__).resolve().parent.parent

CHANGELOG = """# Changelog

## Unreleased

Work in progress.
- **Not released yet** never shown.

## 3.2.0 - 2026-12-04

Article readability.
- **Rule 163** with three checks on the served page: `words.paragraph-length`, `links.once` and `faq.no-repeat`.
- **The progress bar closes when the work is done** (owner feedback): it clears two minutes after the last task.
- A small note without a bold headline.

## 3.1.0 - 2026-11-26

A brand kit the project makes for itself.
- **`growth brand-kit learn --base <preview address>`** reads the site in one headless browser and writes the guidelines.

## 3.0.0 - 2026-11-01

No bold bullets here, only a first sentence that says what changed in this release of the kit.
"""


def G(cwd, *args):
    r = subprocess.run(["git", "-c", "user.name=tester", "-c", "user.email=tester@example.com", "-C", str(cwd), *args],
                       capture_output=True, text=True)
    assert r.returncode == 0, f"git {args}: {r.stderr}"
    return r.stdout.strip()


class World:
    """A bare 'origin', a seed clone that makes releases, and the user's kit checkout."""
    def __init__(self, tmp: Path):
        self.origin, self.seed, self.kit = tmp / "origin.git", tmp / "seed", tmp / "kit"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(self.origin)], check=True)
        subprocess.run(["git", "clone", "-q", str(self.origin), str(self.seed)], check=True, capture_output=True)
        (self.seed / "kit").mkdir()
        (self.seed / "kit" / "VERSION").write_text("3.2.0\n")
        (self.seed / "requirements.txt").write_text("pytest==8.0.0\n")
        (self.seed / "CHANGELOG.md").write_text(CHANGELOG)
        (self.seed / "tool.txt").write_text("v1\n")
        G(self.seed, "add", "-A")
        G(self.seed, "commit", "-q", "-m", "first")
        G(self.seed, "branch", "-M", "main")
        G(self.seed, "tag", "v3.2.0")
        G(self.seed, "push", "-q", "origin", "main", "--tags")
        subprocess.run(["git", "clone", "-q", str(self.origin), str(self.kit)], check=True, capture_output=True)

    def release(self, version, headline=None, requirements=None):
        (self.seed / "kit" / "VERSION").write_text(version + "\n")
        text = (self.seed / "CHANGELOG.md").read_text()
        head = f"## {version} - 2026-12-10\n\nNew things.\n- **{headline or 'Auto-update at session start'}** with a longer plain description here.\n\n"
        (self.seed / "CHANGELOG.md").write_text(text.replace("## 3.2.0 -", head + "## 3.2.0 -", 1))
        (self.seed / "tool.txt").write_text(f"v{version}\n")
        if requirements:
            (self.seed / "requirements.txt").write_text(requirements)
        G(self.seed, "add", "-A")
        G(self.seed, "commit", "-q", "-m", f"release {version}")
        G(self.seed, "tag", f"v{version}")
        G(self.seed, "push", "-q", "origin", "main", "--tags")

    def version(self):
        return (self.kit / "kit" / "VERSION").read_text().strip()


@pytest.fixture
def world(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("GROWTH_VENV", str(tmp_path / "no-venv"))
    monkeypatch.delenv("GROWTH_AUTO_UPDATE", raising=False)
    (tmp_path / "home").mkdir()
    return World(tmp_path)


@pytest.fixture
def clock(monkeypatch):
    t = {"v": 1_800_000_000.0}
    monkeypatch.setattr(update, "now", lambda: t["v"])
    return t


@pytest.fixture
def no_network(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("the network was used")
    monkeypatch.setattr(update.urllib.request, "urlopen", boom)


# ---- versions and release notes ---------------------------------------------------------------------------------------

def test_semantic_version_compare_is_numeric_not_text():
    assert update.newer("3.10.0", "3.9.9") and update.newer("v4.0.0", "3.99.99") and update.newer("3.2.1", "3.2.0")
    assert not update.newer("3.2.0", "3.2.0") and not update.newer("3.1.9", "3.2.0")
    assert update.parse_version("v3.2.0") == (3, 2, 0)
    for junk in ("3.2", "3.2.0-rc1", "main", "", None, "v3.2.0.1"):
        assert update.parse_version(junk) is None
    assert not update.newer("junk", "3.2.0") and not update.newer("3.3.0", None)


def test_the_latest_tag_is_the_highest_version_not_the_last_listed():
    assert update.pick_latest(["v3.9.0", "v3.10.0", "v3.2.0", "nightly", "v3.11.0-rc1"]) == "3.10.0"
    assert update.pick_latest(["nightly", "v1.2"]) is None and update.pick_latest([]) is None


def test_whats_new_takes_the_bold_headlines_of_newer_sections_only():
    text = update.news_text(CHANGELOG, "3.1.0")
    assert text.splitlines()[0] == "3.2.0 (2026-12-04)"
    assert "  - Rule 163 with three checks on the served page" in text
    assert "  - The progress bar closes when the work is done" in text
    assert "3.1.0" not in text and "Not released yet" not in text and "A small note" not in text
    assert "`" not in text and "**" not in text
    both = update.news_text(CHANGELOG, "3.0.0")
    assert "3.1.0 (2026-11-26)" in both and "growth brand-kit learn" in both
    assert update.news_text(CHANGELOG, "3.2.0") == ""
    assert "No bold bullets here" in update.news_text(CHANGELOG, None, upto="3.0.0")


def test_whats_new_is_trimmed_with_a_pointer_to_the_full_list():
    big = "# C\n\n## 4.0.0 - 2026-12-20\n" + "".join(f"- **Headline {i}** more\n" for i in range(40)) + "\n## 3.0.0 - 2026-01-01\n- **old**\n"
    out = update.news_text(big, "3.0.0").splitlines()
    assert len(out) == update.NEWS_LINES + 1 and out[-1].endswith("growth update --whats-new")
    assert len(update.news_text(big, "3.0.0", limit=None).splitlines()) == 41


# ---- the safety rules of an automatic update --------------------------------------------------------------------------

def test_a_clean_main_fast_forwards_and_says_what_is_new(world, clock, capsys):
    world.release("3.3.0", "Brand new thing")
    assert update.main([], root=world.kit) == 0
    out = capsys.readouterr().out
    assert "Growth Ops Kit updated 3.2.0 -> 3.3.0." in out and "Brand new thing" in out
    assert world.version() == "3.3.0" and (world.kit / "tool.txt").read_text() == "v3.3.0\n"
    assert update.load_state()["last_shown_version"] == "3.3.0" and update.load_state()["latest_seen"] == "3.3.0"
    assert G(world.kit, "status", "--porcelain") == ""


def test_manual_update_jumps_over_several_releases(world, clock, capsys):
    world.release("3.3.0", "Second")
    world.release("3.4.0", "Third")
    update.main([], root=world.kit)
    out = capsys.readouterr().out
    assert "3.2.0 -> 3.4.0" in out and "Second" in out and "Third" in out and world.version() == "3.4.0"


def test_a_dirty_tree_is_never_touched(world, clock, capsys):
    world.release("3.3.0")
    (world.kit / "tool.txt").write_text("my own edit\n")
    assert update.main([], root=world.kit) == 0
    out = capsys.readouterr().out
    assert "3.3.0 is available" in out and "not committed" in out and "To get it:" in out
    assert world.version() == "3.2.0" and (world.kit / "tool.txt").read_text() == "my own edit\n"


def test_another_branch_is_never_touched(world, clock, capsys):
    world.release("3.3.0")
    G(world.kit, "checkout", "-q", "-b", "my-work")
    update.main([], root=world.kit)
    out = capsys.readouterr().out
    assert "branch my-work, not main" in out and "checkout main" in out
    assert world.version() == "3.2.0" and G(world.kit, "branch", "--show-current") == "my-work"


def test_a_diverged_main_is_never_touched(world, clock, capsys):
    world.release("3.3.0")
    (world.kit / "mine.txt").write_text("local work\n")
    G(world.kit, "add", "-A")
    G(world.kit, "commit", "-q", "-m", "local commit")
    head = G(world.kit, "rev-parse", "HEAD")
    update.main([], root=world.kit)
    out = capsys.readouterr().out
    assert "commits of its own" in out and "merge v3.3.0" in out
    assert G(world.kit, "rev-parse", "HEAD") == head and world.version() == "3.2.0"


def test_a_copy_without_git_only_gets_told_and_uses_the_release_list(world, clock, tmp_path, monkeypatch, capsys):
    copy = tmp_path / "download"
    shutil.copytree(world.kit, copy, ignore=shutil.ignore_patterns(".git"))
    asked = []

    class Resp:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return json.dumps({"tag_name": "v3.3.0"}).encode()

    def fake(req, timeout=None):
        asked.append((req.full_url, req.get_header("User-agent"), timeout))
        return Resp()
    monkeypatch.setattr(update.urllib.request, "urlopen", fake)
    update.main([], root=copy)
    out = capsys.readouterr().out
    assert "3.3.0 is available" in out and "not a git checkout" in out and "releases/latest" in out
    assert (copy / "kit" / "VERSION").read_text().strip() == "3.2.0"
    assert asked == [("https://api.github.com/repos/spcaeo/growth-ops-kit/releases/latest", "growth-ops-kit-updater", asked[0][2])]
    assert asked[0][2] <= 8


def test_a_kit_folder_inside_another_repo_is_not_ours_to_move(world, tmp_path):
    outer = tmp_path / "outer"
    shutil.copytree(world.kit, outer / "growth-ops-kit", ignore=shutil.ignore_patterns(".git"))
    subprocess.run(["git", "init", "-q", str(outer)], check=True)
    assert not update.is_checkout(outer / "growth-ops-kit") and update.is_checkout(world.kit)


def test_the_repo_to_check_comes_from_origin_so_forks_check_themselves(tmp_path):
    for url, want in [("https://github.com/someone/their-fork.git", "someone/their-fork"),
                      ("git" + "@github.com:someone/their-fork.git", "someone/their-fork"),
                      ("https://github.com/someone/their-fork", "someone/their-fork"),
                      ("/local/path/repo.git", update.DEFAULT_REPO)]:
        r = tmp_path / "r"
        shutil.rmtree(r, ignore_errors=True)
        subprocess.run(["git", "init", "-q", str(r)], check=True)
        subprocess.run(["git", "-C", str(r), "remote", "add", "origin", url], check=True)
        assert update.repo_slug(r) == want
    assert update.repo_slug(tmp_path / "nothing") == update.DEFAULT_REPO


def test_git_picks_the_highest_tag(world):
    for v in ("3.9.0", "3.10.0"):
        world.release(v)
    assert update.fetch_latest_git(world.kit, update.Budget(5)) == "3.10.0"


def test_changed_requirements_are_reinstalled_and_unchanged_ones_are_not(world, clock, monkeypatch, capsys):
    calls = []
    monkeypatch.setattr(update, "reinstall_deps", lambda root: (calls.append(root) or (True, "")))
    world.release("3.3.0")
    update.main([], root=world.kit)
    assert calls == [] and world.version() == "3.3.0"
    world.release("3.4.0", requirements="pytest==8.1.0\n")
    update.main([], root=world.kit)
    assert calls == [world.kit] and world.version() == "3.4.0"


def test_a_failed_reinstall_is_said_plainly_with_the_command(world, clock, capsys):
    world.release("3.3.0", requirements="pytest==8.1.0\n")
    update.main([], root=world.kit)               # GROWTH_VENV points nowhere
    out = capsys.readouterr().out
    assert "updated 3.2.0 -> 3.3.0" in out and "add-ons changed" in out and "setup.sh" in out


def test_reinstall_uses_the_same_pip_call_as_setup(world, tmp_path, monkeypatch):
    venv = tmp_path / "venv"
    (venv / "bin").mkdir(parents=True)
    (venv / "bin" / "python").write_text("")
    monkeypatch.setenv("GROWTH_VENV", str(venv))
    seen = []
    monkeypatch.setattr(update.subprocess, "run", lambda cmd, **k: seen.append((cmd, k)) or subprocess.CompletedProcess(cmd, 0, "", ""))
    assert update.reinstall_deps(world.kit) == (True, "")
    assert seen[0][0] == [str(venv / "bin" / "python"), "-m", "pip", "install", "--quiet", "--disable-pip-version-check", "-r", "requirements.txt"]
    monkeypatch.setattr(update.subprocess, "run", lambda cmd, **k: subprocess.CompletedProcess(cmd, 1, "", "no"))
    ok, msg = update.reinstall_deps(world.kit)
    assert not ok and "pip install -r" in msg


# ---- session start: throttle, opt-out, lock, output -------------------------------------------------------------------

def counting_fetch(monkeypatch):
    calls = []
    real = update.fetch_latest
    monkeypatch.setattr(update, "fetch_latest", lambda root, budget: calls.append(1) or real(root, budget))
    return calls


def test_the_check_runs_at_most_once_every_24_hours(world, clock, monkeypatch):
    calls = counting_fetch(monkeypatch)
    update.on_start(world.kit)
    update.on_start(world.kit)
    clock["v"] += 23 * 3600
    update.on_start(world.kit)
    assert len(calls) == 1
    clock["v"] += 2 * 3600
    update.on_start(world.kit)
    assert len(calls) == 2


def test_a_check_a_day_later_updates_from_the_remembered_release_without_the_network(world, clock, monkeypatch):
    update.on_start(world.kit)                     # first start: records 3.2.0 as shown and as latest
    world.release("3.3.0")
    update.main(["--check"], root=world.kit)       # a manual check remembers 3.3.0 (and does not update)
    assert world.version() == "3.2.0" and update.load_state()["latest_seen"] == "3.3.0"
    calls = counting_fetch(monkeypatch)
    out = update.on_start(world.kit)                # within a day: no fetch, but the release is already local, so it updates
    assert calls == [] and world.version() == "3.3.0" and "updated 3.2.0 -> 3.3.0" in out


def test_a_failed_check_is_silent_and_is_retried_after_an_hour_not_a_day(world, clock, monkeypatch):
    calls = []

    def fail(root, budget):
        calls.append(1)
        raise update.CheckFailed("offline")
    monkeypatch.setattr(update, "fetch_latest", fail)
    assert update.on_start(world.kit) == ""
    clock["v"] += 1800
    update.on_start(world.kit)
    assert len(calls) == 1
    clock["v"] += 3600
    update.on_start(world.kit)
    assert len(calls) == 2


def test_nothing_at_all_goes_wrong_on_a_broken_checkout(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    assert update.on_start(tmp_path / "does-not-exist") == ""       # no kit/VERSION: nothing to compare, nothing to do
    assert update.main([], root=tmp_path / "does-not-exist") == 1


def test_opt_out_by_environment_and_by_config(world, clock, monkeypatch, no_network, capsys):
    world.release("3.3.0")
    calls = counting_fetch(monkeypatch)
    monkeypatch.setenv("GROWTH_AUTO_UPDATE", "0")
    assert not update.enabled() and update.on_start(world.kit) == ""
    monkeypatch.delenv("GROWTH_AUTO_UPDATE")
    assert update.enabled()
    assert update.main(["--off"]) == 0
    assert json.loads((Path.home() / ".growth-ops-kit" / "config.json").read_text()) == {"auto_update": False}
    assert not update.enabled() and update.on_start(world.kit) == "" and update.cached_notice(world.kit) == ""
    assert calls == [] and world.version() == "3.2.0"
    assert update.main(["--on"]) == 0 and update.enabled()
    for word in ("false", "OFF", "no"):
        assert not update.enabled({"GROWTH_AUTO_UPDATE": word})
    assert update.enabled({"GROWTH_AUTO_UPDATE": "1"})


def test_a_second_session_starting_at_the_same_time_does_nothing(world, clock, monkeypatch):
    world.release("3.3.0")
    calls = counting_fetch(monkeypatch)
    with atomic.locked(update.home() / "update-run"):
        assert update.on_start(world.kit) == ""
    assert calls == [] and world.version() == "3.2.0"


def test_the_start_of_a_session_updates_and_prints_valid_hook_json(world, clock):
    assert update.on_start(world.kit) == ""      # first run, up to date: quiet
    assert update.load_state()["last_shown_version"] == "3.2.0"
    world.release("3.3.0", "Auto-update at session start")
    clock["v"] += 25 * 3600
    out = update.on_start(world.kit)
    data = json.loads(out)
    assert set(data) == {"hookSpecificOutput", "systemMessage"}
    hso = data["hookSpecificOutput"]
    assert hso["hookEventName"] == "SessionStart" and "simple English" in hso["additionalContext"]
    assert "updated 3.2.0 -> 3.3.0" in hso["additionalContext"] and "Auto-update at session start" in hso["additionalContext"]
    assert "\n" not in data["systemMessage"] and len(data["systemMessage"]) <= 90 and "3.3.0" in data["systemMessage"]
    clock["v"] += 25 * 3600
    assert update.on_start(world.kit) == ""      # shown once, then quiet


def test_a_hand_pulled_release_is_announced_once(world, clock):
    update.on_start(world.kit)                    # remembers 3.2.0 as shown
    world.release("3.3.0", "Pulled by hand")
    G(world.kit, "pull", "-q")                    # the user updates without the tool
    clock["v"] += 25 * 3600
    data = json.loads(update.on_start(world.kit))
    assert "Growth Ops Kit is now version 3.3.0" in data["hookSpecificOutput"]["additionalContext"] and "Pulled by hand" in data["hookSpecificOutput"]["additionalContext"]
    clock["v"] += 25 * 3600
    assert update.on_start(world.kit) == ""


def test_an_update_that_cannot_be_applied_is_mentioned_once_a_day_not_every_session(world, clock):
    update.on_start(world.kit)
    world.release("3.3.0")
    (world.kit / "tool.txt").write_text("edited\n")
    clock["v"] += 25 * 3600
    first = json.loads(update.on_start(world.kit))
    assert "3.3.0 is available" in first["hookSpecificOutput"]["additionalContext"] and "To get it:" in first["hookSpecificOutput"]["additionalContext"]
    assert "Run no command" in first["hookSpecificOutput"]["additionalContext"]
    clock["v"] += 3600
    assert update.on_start(world.kit) == ""
    clock["v"] += 25 * 3600
    assert update.on_start(world.kit) != ""
    assert world.version() == "3.2.0" and (world.kit / "tool.txt").read_text() == "edited\n"


def test_the_on_start_command_prints_only_the_hook_json(world, clock, capsys):
    assert update.main(["--on-start"], root=world.kit) == 0
    assert capsys.readouterr().out == ""                       # up to date: no output at all
    world.release("3.3.0")
    clock["v"] += 25 * 3600
    assert update.main(["--on-start"], root=world.kit) == 0
    out = capsys.readouterr().out
    assert len(out.strip().splitlines()) == 1 and json.loads(out)["hookSpecificOutput"]["hookEventName"] == "SessionStart"


def test_the_on_start_command_through_the_dispatcher_is_silent_when_off(tmp_path):
    env = {**os.environ, "HOME": str(tmp_path), "GROWTH_AUTO_UPDATE": "0", "PYTHONDONTWRITEBYTECODE": "1", "GROWTH_VENV": str(tmp_path / "none")}
    r = subprocess.run([str(ROOT / "growth"), "update", "--on-start"], capture_output=True, text=True, env=env, timeout=60)
    assert r.returncode == 0 and r.stdout == "" and r.stderr == ""


# ---- other commands ---------------------------------------------------------------------------------------------------

def test_check_only_reports_and_changes_nothing(world, clock, capsys):
    world.release("3.3.0")
    assert update.main(["--check"], root=world.kit) == 0
    out = capsys.readouterr().out
    assert "Installed: 3.2.0" in out and "Latest:    3.3.0" in out and "can be applied safely" in out and "Automatic update at session start: on" in out
    assert world.version() == "3.2.0"
    G(world.kit, "checkout", "-q", "-b", "side")
    update.main(["--check"], root=world.kit)
    assert "cannot be applied by itself" in capsys.readouterr().out


def test_manual_check_says_plainly_when_the_network_fails(world, clock, monkeypatch, capsys):
    monkeypatch.setattr(update, "fetch_latest", lambda r, b: (_ for _ in ()).throw(update.CheckFailed("Could not reach GitHub to look for a new version.")))
    assert update.main([], root=world.kit) == 1
    assert "Could not reach GitHub" in capsys.readouterr().out and world.version() == "3.2.0"


def test_whats_new_defaults_to_since_the_last_one_shown(world, clock, capsys):
    world.release("3.3.0", "Alpha")
    world.release("3.4.0", "Beta")
    update.main([], root=world.kit)               # updated, shows both, remembers 3.4.0
    capsys.readouterr()
    update.main(["--whats-new"], root=world.kit)
    assert "Nothing newer than 3.4.0" in capsys.readouterr().out
    update.main(["--whats-new", "3.2.0"], root=world.kit)
    out = capsys.readouterr().out
    assert "Alpha" in out and "Beta" in out and "Rule 163" not in out
    update.main(["--whats-new", "banana"], root=world.kit)
    assert "not a version" in capsys.readouterr().out
    update.main(["--whats-new", "3.1.0"], root=world.kit)
    assert "Rule 163" in capsys.readouterr().out and update.load_state()["last_shown_version"] == "3.4.0"


def test_whats_new_with_nothing_ever_shown_prints_the_newest_release(world, clock, capsys):
    update.main(["--whats-new"], root=world.kit)
    out = capsys.readouterr().out
    assert out.startswith("3.2.0 (2026-12-04)") and "3.1.0" not in out and update.load_state()["last_shown_version"] == "3.2.0"


def test_plain_growth_gets_a_one_line_notice_from_the_remembered_state_only(world, clock, no_network):
    assert update.cached_notice(world.kit) == ""
    update.save_state(latest_seen="3.3.0")
    assert update.cached_notice(world.kit) == "A new Growth Ops Kit version 3.3.0 is available: growth update"
    update.save_state(latest_seen="3.2.0")
    assert update.cached_notice(world.kit) == ""


def test_the_dispatcher_prints_the_notice_to_a_terminal_stderr_only(tmp_path):
    import pty
    home = tmp_path / "h"
    (home / ".growth-ops-kit").mkdir(parents=True)
    (home / ".growth-ops-kit" / "update-state.json").write_text(json.dumps({"latest_seen": "99.0.0"}))
    env = {**os.environ, "HOME": str(home), "PYTHONDONTWRITEBYTECODE": "1", "GROWTH_VENV": str(tmp_path / "none")}
    env.pop("GROWTH_QUIET", None)

    def run(extra=None, tty=True):
        e = {**env, **(extra or {})}
        if tty:
            master, slave = pty.openpty()
            r = subprocess.run([str(ROOT / "growth")], stdout=subprocess.PIPE, stderr=slave, env=e, timeout=60)
            ready = select.select([master], [], [], 1)[0]            # read before the slave side closes: some systems drop the buffer then
            err = os.read(master, 4096).decode() if ready else ""
            os.close(slave)
            os.close(master)
            return r.stdout.decode(), err
        r = subprocess.run([str(ROOT / "growth")], capture_output=True, text=True, env=e, timeout=60)
        return r.stdout, r.stderr
    out, err = run()
    assert "A new Growth Ops Kit version 99.0.0 is available: growth update" in err and "99.0.0" not in out
    assert "99.0.0" not in run(tty=False)[1]
    assert "99.0.0" not in run({"GROWTH_QUIET": "1"})[1]
    assert "99.0.0" not in run({"GROWTH_AUTO_UPDATE": "0"})[1]


# ---- the hook in a project's settings ---------------------------------------------------------------------------------

def settings(folder):
    return json.loads((folder / ".claude" / "settings.json").read_text())


def test_install_adds_the_session_start_hook_once(tmp_path):
    folder, _ = new_project.make(tmp_path / "p", "https://shop.example")
    new_project.make(folder, "https://shop.example", force=True)
    start = settings(folder)["hooks"]["SessionStart"]
    assert len(start) == 1 and json.dumps(start).count("update --on-start") == 1
    h = start[0]["hooks"][0]
    assert start[0]["matcher"] == "startup|resume" and h["type"] == "command" and h["command"].endswith("update --on-start")
    assert h["command"].startswith('GROWTH_PROJECT="$CLAUDE_PROJECT_DIR" ') and h["statusMessage"] and h["timeout"] >= 60
    assert all(st != "todo" for _, st, _, _ in harness.check(folder, json.loads((folder / "growth.json").read_text())))


def test_install_keeps_the_owners_other_session_start_hooks_and_other_hooks(tmp_path):
    f = tmp_path / "p"
    (f / ".claude").mkdir(parents=True)
    mine = {"matcher": "startup", "hooks": [{"type": "command", "command": "echo mine"}]}
    (f / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"SessionStart": [mine], "Stop": [{"hooks": [{"type": "command", "command": "echo stop"}]}]}}))
    new_project.make(f, "https://shop.example", force=True)
    start = settings(f)["hooks"]["SessionStart"]
    assert start[0] == mine and len(start) == 2 and "update --on-start" in json.dumps(start[1])
    assert "echo stop" in json.dumps(settings(f)["hooks"]["Stop"])


def test_doctor_reports_a_missing_session_start_hook_and_repair_installs_it(tmp_path):
    folder, _ = new_project.make(tmp_path / "p", "https://shop.example")
    cfg = json.loads((folder / "growth.json").read_text())
    s = settings(folder)
    del s["hooks"]["SessionStart"]
    (folder / ".claude" / "settings.json").write_text(json.dumps(s))
    rows = {p: st for p, st, _, _ in harness.check(folder, cfg)}
    assert rows["Update check at session start (SessionStart hook)"] == "todo"
    harness.install(folder, "P", "https://shop.example", cfg=cfg)
    assert {p: st for p, st, _, _ in harness.check(folder, cfg)}["Update check at session start (SessionStart hook)"] == "ok"


def test_the_workspace_settings_get_the_hook_pinned_to_the_project(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    folder, _ = new_project.make(tmp_path / "growth", "https://shop.example")      # made inside the open folder: that folder is the workspace
    cfg = json.loads((folder / "growth.json").read_text())
    assert harness.install_workspace(folder, cfg)
    start = json.dumps(settings(tmp_path)["hooks"]["SessionStart"])
    assert start.count("update --on-start") == 1 and f'GROWTH_PROJECT=\\"{folder.resolve()}\\"' in start
    assert harness.install_workspace(folder, cfg) == []
    assert harness.workspace_ok(folder, cfg) is True


# ---- review fixes before 3.3.0 ------------------------------------------------------------------------------------------

def test_a_kit_folder_inside_another_repo_never_reads_that_repos_releases(tmp_path):
    outer = tmp_path / "outer"
    (outer / "tools" / "growth-ops-kit").mkdir(parents=True)
    subprocess.run(["git", "init", "-q", str(outer)], check=True)
    subprocess.run(["git", "-C", str(outer), "remote", "add", "origin", "https://github.com/someco/private-site.git"], check=True)
    assert update.repo_slug(outer / "tools" / "growth-ops-kit") == update.DEFAULT_REPO


def test_a_clashing_local_tag_does_not_stop_updates(world, clock, capsys):
    """A local tag with the release's name (or a tag moved upstream) made `git fetch --tags` fail on every check."""
    G(world.kit, "tag", "v3.3.0")              # the user's own tag, on the old commit
    world.release("3.3.0", "Brand new thing")
    assert update.fetch_latest_git(world.kit, update.Budget(5)) == "3.3.0"
    assert update.main([], root=world.kit) == 0
    assert world.version() == "3.3.0" and "Brand new thing" in capsys.readouterr().out


def test_a_changed_browser_library_says_to_fetch_the_browser(world, clock, monkeypatch, capsys):
    monkeypatch.setattr(update, "reinstall_deps", lambda root: (True, ""))
    world.release("3.3.0", requirements="pytest==8.0.0\nplaywright==1.99.0\n")
    assert update.main([], root=world.kit) == 0
    assert "setup.sh --browsers" in capsys.readouterr().out


def test_the_whole_update_fits_inside_the_hook_time_limit():
    import harness
    assert update.PIP_TIMEOUT + 30 + 8 < harness.START_TIMEOUT


def test_the_background_refresh_remembers_a_new_version_without_changing_files(world, clock, capsys):
    world.release("3.3.0")
    assert update.main(["--refresh"], root=world.kit) == 0
    assert capsys.readouterr().out == ""
    assert update.load_state()["latest_seen"] == "3.3.0" and world.version() == "3.2.0"
    assert "3.3.0 is available" in update.cached_notice(world.kit)


def test_the_background_refresh_starts_only_when_a_check_is_due(world, clock, monkeypatch):
    monkeypatch.delenv("GROWTH_UPDATE_BACKGROUND", raising=False)
    started = []
    monkeypatch.setattr(update.subprocess, "Popen", lambda *a, **k: started.append(a))
    assert update.refresh_in_background(world.kit) is True and len(started) == 1
    update.save_state(last_check=update.now())
    assert update.refresh_in_background(world.kit) is False and len(started) == 1
    monkeypatch.setenv("GROWTH_AUTO_UPDATE", "0")
    update.save_state(last_check=0)
    assert update.refresh_in_background(world.kit) is False
