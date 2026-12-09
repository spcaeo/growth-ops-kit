#!/usr/bin/env python3
"""growth update: keep the kit up to date, and say what is new.

  growth update                  check now; update when that is safe; print what is new
  growth update --check          only report: installed version, latest version, and whether an update is possible
  growth update --on-start       the quiet form a Claude Code SessionStart hook runs (prints hook JSON only when there is news)
  growth update --whats-new [V]  print the CHANGELOG sections newer than V (default: the last version you were shown)
  growth update --off | --on     turn the automatic update at session start off or on (default on)

Automatic updates are on by default. `GROWTH_AUTO_UPDATE=0` (or `growth update --off`, kept in
~/.growth-ops-kit/config.json) turns them off. The check runs at most once every 24 hours; `growth update` by hand always checks.

What changes files: only a git checkout that is on branch `main`, has no local changes, and can move forward by a plain
fast-forward to the newest release tag. Anything else (another branch, local edits, a copy that has its own commits, a
download without git) is never touched: you are told that a new version exists and the one command to get it.
Nothing about you or your projects is sent anywhere: the check is `git fetch --tags` on your own origin, or one anonymous
GET of the public release list (no account, no identifier).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import atomic  # noqa: E402

KIT_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_REPO = "spcaeo/growth-ops-kit"
DAY = 24 * 3600
FAILED_RETRY = 3600          # after a failed check (offline, no access) the next session retries after an hour, not a day
START_BUDGET = 8.0           # seconds for the whole network part of a session start
MANUAL_BUDGET = 30.0
PIP_TIMEOUT = 90             # only when requirements.txt changed; the session-start hook is given a longer timeout for it
NEWS_LINES = 15
OFF_WORDS = {"0", "false", "off", "no"}


class CheckFailed(Exception):
    """The latest version could not be found; the message is plain English."""


def now() -> float:
    return time.time()


# ---- versions --------------------------------------------------------------------------------------------------------

def parse_version(s) -> tuple | None:
    """'v3.2.0' or '3.2.0' -> (3, 2, 0). Anything else (a pre-release tag, a branch name, junk) -> None."""
    m = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", str(s or "").strip())
    return tuple(int(x) for x in m.groups()) if m else None


def newer(a, b) -> bool:
    """True when version a is newer than version b (either may be None: then False)."""
    pa, pb = parse_version(a), parse_version(b)
    return bool(pa and pb and pa > pb)


def pick_latest(tags) -> str | None:
    """The highest vX.Y.Z of a list of tag names (as plain 'X.Y.Z'); None when there is none."""
    found = [parse_version(t) for t in tags]
    found = [f for f in found if f]
    return ".".join(map(str, max(found))) if found else None


def current_version(root: Path = KIT_ROOT) -> str:
    try:
        return (Path(root) / "kit" / "VERSION").read_text().strip()
    except OSError:
        return ""


# ---- where the user's setting and the memory of the last check live ---------------------------------------------------

def home() -> Path:
    return Path.home() / ".growth-ops-kit"


def state_path() -> Path:
    return home() / "update-state.json"


def config_path() -> Path:
    return home() / "config.json"


def _read(path: Path) -> dict:
    try:
        d = atomic.read_json(path, {})
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def load_state() -> dict:
    return _read(state_path())


def save_state(**changes) -> None:
    def change(d):
        d = d if isinstance(d, dict) else {}
        d.update(changes)
        return d
    try:
        atomic.update_json(state_path(), change, default={})
    except (OSError, ValueError, atomic.LockTimeout):
        pass


def enabled(env=None) -> bool:
    """Automatic update is on unless GROWTH_AUTO_UPDATE is 0/false/off/no, or config.json says auto_update false."""
    env = os.environ if env is None else env
    if str(env.get("GROWTH_AUTO_UPDATE", "")).strip().lower() in OFF_WORDS:
        return False
    return _read(config_path()).get("auto_update", True) is not False


def set_enabled(on: bool) -> None:
    atomic.update_json(config_path(), lambda d: {**(d if isinstance(d, dict) else {}), "auto_update": on}, default={})


# ---- git and the network ---------------------------------------------------------------------------------------------

class Budget:
    """A time allowance for a run: every network step asks how long it may still take."""
    def __init__(self, seconds: float):
        self.end = time.monotonic() + seconds

    def left(self, cap: float) -> float:
        return max(0.5, min(cap, self.end - time.monotonic()))


def git(root: Path, *args, timeout: float = 20) -> tuple[int | None, str]:
    """(exit code, output). Exit code None when git is missing or timed out. Never prompts, never raises."""
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    env.setdefault("GIT_SSH_COMMAND", "ssh -o BatchMode=yes")
    try:
        r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, timeout=timeout, env=env)
    except (OSError, subprocess.TimeoutExpired):
        return None, ""
    return r.returncode, (r.stdout + r.stderr).strip()


def is_checkout(root: Path) -> bool:
    """True when `root` is itself the top of a git working tree (a kit folder inside someone else's repo is not ours to move)."""
    rc, out = git(root, "rev-parse", "--show-toplevel")
    return rc == 0 and Path(out).resolve() == Path(root).resolve()


_SLUG = re.compile(r"github\.com[:/]+([\w.-]+)/([\w.-]+?)(?:\.git)?/?$")


def repo_slug(root: Path) -> str:
    """owner/repo of this checkout's origin (a fork checks its own origin); the public kit when it cannot be told."""
    if not is_checkout(root):
        return DEFAULT_REPO      # a kit folder inside someone else's repository must never read that repository's releases
    rc, out = git(root, "remote", "get-url", "origin")
    m = _SLUG.search(out) if rc == 0 else None
    return f"{m.group(1)}/{m.group(2)}" if m else DEFAULT_REPO


def fetch_latest_git(root: Path, budget: Budget) -> str:
    # Read the release tags from origin without fetching them all: a tag moved upstream, or a local tag of the same name,
    # makes `git fetch --tags` fail ("would clobber existing tag") and would stop every later check.
    rc, out = git(root, "ls-remote", "--tags", "--refs", "origin", "refs/tags/v*", timeout=budget.left(6))
    if rc != 0:
        raise CheckFailed("Could not reach the kit's origin repository to look for a new version" + (f" ({out.splitlines()[-1]})." if out else "."))
    latest = pick_latest([l.split("refs/tags/", 1)[-1] for l in out.splitlines() if "refs/tags/" in l])
    if not latest:
        raise CheckFailed("The origin repository has no release tags (vX.Y.Z), so there is nothing to compare with.")
    if newer(latest, current_version(root)):
        # Fetch only that release's tag (forced: the release on origin is the one to trust).
        ref = f"+refs/tags/v{latest}:refs/tags/v{latest}"
        if git(root, "fetch", "--quiet", "--no-tags", "origin", ref, timeout=max(1.0, budget.left(6)))[0] != 0:
            raise CheckFailed(f"Found release v{latest} on origin but could not download it.")
    return latest


def fetch_latest_api(slug: str, budget: Budget) -> str:
    req = urllib.request.Request(f"https://api.github.com/repos/{slug}/releases/latest",
                                 headers={"User-Agent": "growth-ops-kit-updater", "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(req, timeout=budget.left(5)) as r:
            data = json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        raise CheckFailed("GitHub has no published release for this kit." if e.code == 404 else f"GitHub answered with error {e.code}.")
    except (OSError, ValueError):
        raise CheckFailed("Could not reach GitHub to look for a new version.")
    latest = pick_latest([data.get("tag_name") if isinstance(data, dict) else None])
    if not latest:
        raise CheckFailed("GitHub's latest release has no version number the kit understands.")
    return latest


def fetch_latest(root: Path, budget: Budget) -> str:
    """The newest release version. A git checkout with an origin fetches its tags; anything else reads the public release list."""
    if is_checkout(root) and git(root, "remote", "get-url", "origin")[0] == 0:
        return fetch_latest_git(root, budget)
    return fetch_latest_api(repo_slug(root), budget)


# ---- may we change files? --------------------------------------------------------------------------------------------

def tag_ref(version: str) -> str:
    return f"refs/tags/v{version}"


def can_update(root: Path, latest: str) -> tuple[bool, str, str]:
    """(ok, why not, the one command to run by hand). Moves nothing."""
    if not is_checkout(root):
        return False, "This copy of the kit is not a git checkout, so it cannot update itself.", \
            f"download the newest release from https://github.com/{repo_slug(root)}/releases/latest"
    rc, branch = git(root, "symbolic-ref", "--short", "-q", "HEAD")
    if rc != 0 or branch != "main":
        return False, f"The kit is on {'branch ' + branch if rc == 0 and branch else 'no branch'}, not main, so nothing was changed.", \
            f"git -C {root} checkout main && growth update"
    rc, dirty = git(root, "status", "--porcelain", "--untracked-files=no")
    if rc != 0 or dirty:
        return False, "The kit folder has changes you have not committed, so nothing was changed.", \
            f"git -C {root} stash && growth update   (then: git -C {root} stash pop)"
    if git(root, "rev-parse", "-q", "--verify", tag_ref(latest) + "^{commit}")[0] != 0:
        return False, f"Release v{latest} is not in this checkout yet.", "growth update"
    if git(root, "merge-base", "--is-ancestor", "HEAD", tag_ref(latest))[0] != 0:
        return False, "The kit's main has commits of its own that are not in the release, so it cannot move forward by itself.", \
            f"git -C {root} merge v{latest}   (or rebase your commits onto it)"
    return True, "", ""


def venv_python() -> Path:
    return Path(os.environ.get("GROWTH_VENV") or home() / "venv") / "bin" / "python"


def reinstall_deps(root: Path) -> tuple[bool, str]:
    """The same quiet pip call as setup.sh. (ok, plain message when not ok)."""
    py = venv_python()
    if not py.is_file():
        return False, f"The kit's add-ons changed, but its environment was not found at {py.parent.parent}. Run: bash {root}/setup.sh"
    cmd = [str(py), "-m", "pip", "install", "--quiet", "--disable-pip-version-check", "-r", "requirements.txt"]
    try:
        r = subprocess.run(cmd, cwd=root, capture_output=True, text=True, timeout=PIP_TIMEOUT)
    except (OSError, subprocess.TimeoutExpired):
        return False, f"The kit's add-ons changed, but installing them did not finish. Run: {py} -m pip install -r {root}/requirements.txt"
    if r.returncode != 0:
        return False, f"The kit's add-ons changed, but installing them failed. Run: {py} -m pip install -r {root}/requirements.txt"
    return True, ""


def do_update(root: Path, latest: str) -> dict:
    """Fast-forward to the release and refresh the add-ons when requirements.txt changed. {"ok", "deps_note", "error"}."""
    rc, old = git(root, "rev-parse", "HEAD")
    if rc != 0:
        return {"ok": False, "error": "Could not read the kit's current commit."}
    rc, out = git(root, "merge", "--ff-only", "--quiet", tag_ref(latest), timeout=30)
    if rc != 0:
        return {"ok": False, "error": "git could not move the kit forward" + (f" ({out.splitlines()[-1]})." if out else ".")}
    deps_note = ""
    if git(root, "diff", "--quiet", old, "HEAD", "--", "requirements.txt")[0] == 1:
        ok, note = reinstall_deps(root)
        deps_note = "" if ok else note
        if ok and "playwright" in git(root, "diff", old, "HEAD", "--", "requirements.txt")[1].lower():
            # A new browser library needs its matching browser; setup.sh downloads it only when asked (--browsers).
            deps_note = f"The headless browser library changed. If you use the browser checks, run: bash {root}/setup.sh --browsers"
    return {"ok": True, "deps_note": deps_note, "error": ""}


# ---- what is new -----------------------------------------------------------------------------------------------------

_SECTION = re.compile(r"^##\s+(\d+\.\d+\.\d+)(?:\s*[-–—]\s*(\S.*))?\s*$")


def sections(text: str) -> list[dict]:
    """The released sections of a CHANGELOG, in file order: [{"version", "date", "body": [lines]}]. 'Unreleased' is skipped."""
    out, cur = [], None
    for line in text.splitlines():
        if line.startswith("## "):
            m = _SECTION.match(line)
            cur = {"version": m.group(1), "date": (m.group(2) or "").strip(), "body": []} if m else None
            if cur:
                out.append(cur)
        elif cur is not None:
            cur["body"].append(line)
    return out


def _plain(s: str) -> str:
    s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s)
    return re.sub(r"[`*]", "", s).strip()


def headlines(section: dict) -> list[str]:
    """The bold headline of each bullet (a short one is followed by the rest of its first clause); the section's first
    sentence when it has no bold bullet."""
    out = []
    for line in section["body"]:
        m = re.match(r"^- \*\*(.+?)\*\*(.*)$", line)
        if not m:
            continue
        bold, rest = m.group(1), m.group(2)
        clause = re.split(r":\s|\.\s", rest.strip(), maxsplit=1)[0].strip()
        text = _plain(bold if len(bold) >= 40 else f"{bold} {clause}").rstrip(".:")
        out.append(text if len(text) <= 100 else text[:97].rstrip() + "...")
    if not out:
        for line in section["body"]:
            if line.strip() and not line.lstrip().startswith(("-", "#")):
                t = _plain(line)
                out.append(t if len(t) <= 140 else t[:137].rstrip() + "...")
                break
    return out


def news_text(changelog: str, since: str | None, upto: str | None = None, limit: int | None = NEWS_LINES,
              newest_only: bool = False) -> str:
    """The headlines of every released section newer than `since` (and not newer than `upto`), in file order (newest first).
    Trimmed to `limit` lines with a pointer to the full list. "" when there is nothing newer."""
    lines = []
    for s in sections(changelog):
        if since and not newer(s["version"], since):
            continue
        if upto and newer(s["version"], upto):
            continue
        lines.append(s["version"] + (f" ({s['date']})" if s["date"] else ""))
        lines += [f"  - {h}" for h in headlines(s)]
        if newest_only:
            break
    if limit and len(lines) > limit:
        lines = lines[:limit] + ["  ... and more. Full list: growth update --whats-new"]
    return "\n".join(lines)


def local_changelog(root: Path) -> str:
    try:
        return (Path(root) / "CHANGELOG.md").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def remote_changelog(root: Path, latest: str) -> str:
    """The CHANGELOG of a release tag that is fetched but not checked out ("" when it is not there)."""
    rc, out = git(root, "show", f"{tag_ref(latest)}:CHANGELOG.md")
    return out if rc == 0 else ""


# ---- the run ---------------------------------------------------------------------------------------------------------

def evaluate(root: Path, latest: str | None) -> dict:
    """Compare, and update when that is safe. {"status": current|updated|available, "current", "latest", "reason", "command", ...}."""
    cur = current_version(root)
    res = {"status": "current", "current": cur, "latest": latest or cur, "reason": "", "command": "", "deps_note": "", "news": ""}
    if not newer(latest, cur):
        return res
    ok, why, cmd = can_update(root, latest)
    if not ok:
        res.update(status="available", reason=why, command=cmd, news=news_text(remote_changelog(root, latest), cur))
        return res
    done = do_update(root, latest)
    if not done["ok"]:
        res.update(status="available", reason=done["error"], command=f"git -C {root} merge --ff-only v{latest}")
        return res
    res.update(status="updated", current=latest, previous=cur, deps_note=done["deps_note"])
    return res


def unseen_news(root: Path, state: dict) -> tuple[str, str]:
    """(text, the version now shown up to): the sections newer than the last one shown. First ever run: nothing, remember the current."""
    cur, shown = current_version(root), state.get("last_shown_version")
    if not shown:
        return "", cur
    if not newer(cur, shown):
        return "", shown
    return news_text(local_changelog(root), shown, upto=cur), cur


def due(state: dict) -> bool:
    return now() - float(state.get("last_check") or 0) >= DAY


def run_check(root: Path, budget: Budget, force: bool, state: dict) -> tuple[str | None, str]:
    """(latest version, failure message). Uses the remembered answer when the last check was less than a day ago, unless forced."""
    if not force and not due(state):
        return state.get("latest_seen"), ""
    try:
        latest = fetch_latest(root, budget)
    except CheckFailed as e:
        save_state(last_check=now() - (DAY - FAILED_RETRY))
        return state.get("latest_seen"), str(e)
    save_state(last_check=now(), latest_seen=latest)
    return latest, ""


def compose(root: Path, res: dict, state: dict, quiet: bool) -> tuple[list[str], dict]:
    """(the lines to show, the state to remember). `quiet` is a session start: an unapplied update is mentioned once a day."""
    lines, remember = [], {}
    if res["status"] == "updated":
        shown = state.get("last_shown_version")
        text = news_text(local_changelog(root), shown if shown and newer(res["current"], shown) else res["previous"], upto=res["current"])
        lines.append(f"Growth Ops Kit updated {res['previous']} -> {res['current']}." + (" What's new:" if text else ""))
        if text:
            lines.append(text)
        if res["deps_note"]:
            lines.append(res["deps_note"])
        remember["last_shown_version"] = res["current"]
        return lines, remember
    if res["status"] == "available":
        n = state.get("notified") or {}
        if not quiet or n.get("version") != res["latest"] or now() - float(n.get("at") or 0) >= DAY:
            lines += [f"Growth Ops Kit {res['latest']} is available (you have {res['current']}).",
                      res["reason"], f"To get it: {res['command']}"]
            if res["news"]:
                lines += ["What's new:", res["news"]]
            remember["notified"] = {"version": res["latest"], "at": now()}
    text, upto = unseen_news(root, state)
    if text:
        lines += [f"Growth Ops Kit is now version {current_version(root)}. What's new:", text]
    if text or not state.get("last_shown_version"):
        remember["last_shown_version"] = upto
    return lines, remember


def hook_json(lines: list[str]) -> str:
    """Claude Code SessionStart hook output: context for the agent and one short line for the screen."""
    short = lines[0] if len(lines[0]) <= 90 else lines[0][:87] + "..."
    ctx = ("Growth Ops Kit news for the user, from the kit's own update check. At the start of your first reply, tell the user "
           "this in simple English and briefly, then go on with their request. Run no command for it unless they ask.\n\n"
           + "\n".join(lines))
    return json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": ctx}, "systemMessage": short})


def on_start(root: Path = KIT_ROOT) -> str:
    """The text a session start prints ("" for nothing). Never raises: any failure is silence."""
    try:
        if not enabled() or not parse_version(current_version(root)):
            return ""
        with atomic.locked(home() / "update-run", timeout=0):          # a second session starting now just stays quiet
            state = load_state()
            latest, _ = run_check(root, Budget(START_BUDGET), False, state)
            lines, remember = compose(root, evaluate(root, latest), state, quiet=True)
            if remember:
                save_state(**remember)
            return hook_json(lines) if lines else ""
    except Exception:  # noqa: BLE001  a session must never break because of the update check
        return ""


def cached_notice(root: Path = KIT_ROOT) -> str:
    """One line for the plain `growth` command when the remembered state knows a newer version. No network, never raises."""
    try:
        if not enabled():
            return ""
        latest = load_state().get("latest_seen")
        if newer(latest, current_version(root)):
            return f"A new Growth Ops Kit version {latest} is available: growth update"
    except Exception:  # noqa: BLE001
        pass
    return ""


def refresh(root: Path = KIT_ROOT) -> int:
    """Look for a new version and remember it; change no file and print nothing. Run in the background by the plain `growth`
    command at most once a day, so a user without the session-start hook still hears about new versions."""
    try:
        if not enabled() or not parse_version(current_version(root)):
            return 0
        with atomic.locked(home() / "update-run", timeout=0):
            run_check(root, Budget(START_BUDGET), False, load_state())
    except Exception:  # noqa: BLE001  a background check is silent, whatever happens
        pass
    return 0


def refresh_in_background(root: Path = KIT_ROOT) -> bool:
    """Start `refresh` as a detached process when a check is due. True when one was started. Never raises, never waits."""
    try:
        if not enabled() or os.environ.get("GROWTH_UPDATE_BACKGROUND") == "0" or not due(load_state()):
            return False
        subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "--refresh"], cwd=str(root),
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        return True
    except Exception:  # noqa: BLE001
        return False


def manual(root: Path, check_only: bool) -> int:
    try:
        with atomic.locked(home() / "update-run", timeout=MANUAL_BUDGET):
            if not parse_version(current_version(root)):
                print(f"This folder ({root}) has no readable kit/VERSION, so there is nothing to update.")
                return 1
            state = load_state()
            latest, failed = run_check(root, Budget(MANUAL_BUDGET), True, state)
            if failed:
                print(failed + " Nothing was changed. Check your connection and try again.")
                return 1
            cur = current_version(root)
            if check_only:
                ok, why, cmd = can_update(root, latest) if newer(latest, cur) else (False, "", "")
                print(f"Installed: {cur}\nLatest:    {latest}")
                if not newer(latest, cur):
                    print("You are up to date.")
                elif ok:
                    print("An update is available and can be applied safely: growth update")
                else:
                    print(f"An update is available but cannot be applied by itself. {why}\nTo get it: {cmd}")
                print(f"Automatic update at session start: {'on' if enabled() else 'off (growth update --on)'}")
                return 0
            res = evaluate(root, latest)
            if res["status"] == "current":
                print(f"Growth Ops Kit {cur} is the newest version.")
            lines, remember = compose(root, res, state, quiet=False)
            if lines:
                print("\n".join(lines))
            if remember:
                save_state(**remember)
            return 0
    except atomic.LockTimeout:
        print("Another update is running right now. Try again in a minute.")
        return 1


def whats_new(root: Path, since: str | None) -> int:
    explicit = bool(since)
    if explicit and not parse_version(since):
        print(f"'{since}' is not a version like 3.2.0.")
        return 2
    base = since if explicit else load_state().get("last_shown_version")
    cur = current_version(root)
    text = news_text(local_changelog(root), base, upto=cur, limit=None)
    if not base:                                   # nothing was ever shown: just the newest release
        text = news_text(local_changelog(root), None, upto=cur, limit=None, newest_only=True)
    print(text or (f"Nothing newer than {base}." if base else "No release notes found."))
    if not explicit:
        save_state(last_shown_version=cur)
    return 0


def main(argv=None, root: Path = KIT_ROOT) -> int:
    ap = argparse.ArgumentParser(prog="growth update", description="Keep the Growth Ops Kit up to date and say what is new.")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--check", action="store_true", help="only report: installed, latest, and whether an update is possible")
    g.add_argument("--on-start", action="store_true", help="the quiet session-start form (used by the Claude Code hook)")
    g.add_argument("--whats-new", nargs="?", const="", metavar="VERSION", help="print the release notes newer than VERSION (default: since the last one shown)")
    g.add_argument("--off", action="store_true", help="turn the automatic update at session start off")
    g.add_argument("--on", action="store_true", help="turn the automatic update at session start on (the default)")
    g.add_argument("--refresh", action="store_true", help=argparse.SUPPRESS)   # the plain `growth` command's quiet background check
    a = ap.parse_args(argv)
    if a.refresh:
        return refresh(root)
    if a.on_start:
        out = on_start(root)
        if out:
            print(out)
        return 0
    if a.off or a.on:
        set_enabled(a.on)
        print("Automatic updates are " + ("on: the kit checks for a new version when a session starts (at most once a day)." if a.on
              else "off. Run `growth update` when you want a new version, or `growth update --on` to turn them back on."))
        return 0
    if a.whats_new is not None:
        return whats_new(root, a.whats_new)
    return manual(root, a.check)


if __name__ == "__main__":
    sys.exit(main())
