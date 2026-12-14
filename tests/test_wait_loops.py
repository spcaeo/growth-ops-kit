"""Issue #69: a wait loop on `pgrep -f <pattern>` matches its own command line and never ends. The Stop-hook guard
kit/tools/wait_loops.py flags it; a loop that waits on a pid or a done-file is not flagged."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

import wait_loops as wl

ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize("cmd", [
    'while pgrep -f "ci-checks.sh all" >/dev/null; do sleep 8; done',
    "until ! pgrep -f 'ci-checks.sh all' >/dev/null; do sleep 8; done",
    "while pgrep -fl ci-checks.sh; do sleep 5; done",
    "while pgrep -af build.sh > /dev/null 2>&1; do sleep 2; done; echo done",
    "cd /x && while [ -n \"$(pgrep -f run-tests)\" ]; do sleep 3; done",
    "while pgrep -x node >/dev/null || pgrep -f vite >/dev/null; do sleep 1; done",
    "echo start\nwhile pgrep -f \"ci-checks.sh all\" >/dev/null\ndo sleep 8\ndone",
])
def test_a_wait_loop_on_pgrep_f_is_flagged(cmd):
    assert wl.problems([cmd]), cmd


@pytest.mark.parametrize("cmd", [
    "wait $pid",
    "while kill -0 $pid 2>/dev/null; do sleep 8; done",
    "until [ -f build.done ]; do sleep 8; done",
    "while pgrep -x node >/dev/null; do sleep 1; done",          # the exact process name: no command line to match itself
    "pgrep -f ci-checks.sh",                                     # one look, no loop
    "if pgrep -f vite; then echo up; fi",
    'while pgrep -f "[c]i-checks.sh" >/dev/null; do sleep 8; done',   # the bracket trick: the pattern does not match its own text
    "while read l; do echo $l; done < f; pgrep -f x",
    "kill -0 $(pgrep -f vite)",
])
def test_waiting_on_a_pid_a_done_file_or_one_look_is_not_flagged(cmd):
    assert wl.problems([cmd]) == [], cmd


def test_the_message_names_the_pattern_and_the_honest_fix():
    (msg,) = wl.problems(['while pgrep -f "ci-checks.sh all"; do sleep 8; done'])
    assert "ci-checks.sh all" in msg and "wait $pid" in msg and "kill -0" in msg and "done-file" in msg


def test_the_same_pattern_is_reported_once():
    c = 'while pgrep -f "a b"; do sleep 1; done'
    assert len(wl.problems([c, c])) == 1


def line(e):
    return json.dumps(e)


def bash(cmd, sidechain=False):
    return {"type": "assistant", "isSidechain": sidechain, "message": {"content": [{"type": "tool_use", "name": "Bash", "input": {"command": cmd}}]}}


def user(text):
    return {"type": "user", "message": {"content": text}}


BAD = 'while pgrep -f "ci-checks.sh all" >/dev/null; do sleep 8; done'


def test_a_transcript_with_such_a_loop_is_flagged_and_a_pid_loop_is_not(tmp_path, capsys):
    t = tmp_path / "t.jsonl"
    t.write_text("\n".join(line(e) for e in [user("go"), bash("ls"), bash(BAD)]))
    assert wl.main(["--transcript", str(t)]) == 1 and "ci-checks.sh all" in capsys.readouterr().out
    t.write_text("\n".join(line(e) for e in [user("go"), bash("ls"), bash("while kill -0 $pid; do sleep 8; done"), bash("wait $pid")]))
    assert wl.main(["--transcript", str(t)]) == 0 and capsys.readouterr().out == ""


def test_only_loops_since_the_last_message_count_and_helpers_count_too(tmp_path):
    t = tmp_path / "t.jsonl"
    t.write_text("\n".join(line(e) for e in [user("go"), bash(BAD), user("next job"), bash("ls")]))
    assert wl.problems(wl.bash_commands(str(t))) == []
    t.write_text("\n".join(line(e) for e in [user("go"), bash(BAD, sidechain=True)]))
    assert wl.problems(wl.bash_commands(str(t)))


def test_hook_input_on_stdin_and_a_missing_transcript(tmp_path):
    t = tmp_path / "t.jsonl"
    t.write_text("\n".join(line(e) for e in [user("go"), bash(BAD)]))
    run = lambda payload: subprocess.run([sys.executable, str(ROOT / "growth"), "wait_loops"], input=payload, capture_output=True, text=True)  # noqa: E731
    r = run(json.dumps({"transcript_path": str(t)}))
    assert r.returncode == 1 and "can never end" in r.stdout
    assert run(json.dumps({"transcript_path": str(tmp_path / "none.jsonl")})).returncode == 0
    assert run("not json").returncode == 0


def test_the_guard_is_wired_into_the_stop_hook_and_the_book():
    hook = (ROOT / "kit" / "hooks" / "stop_hook.sh").read_text()
    assert '"$G" wait_loops' in hook and "pgrep" not in hook.split("wait_loops")[0].split("agent_models")[-1]
    book = (ROOT / "book" / "02-owner-rules.md").read_text()
    house = [l for l in book.splitlines() if l.startswith("- **Housekeeping**")][0]
    assert "pgrep -f" in house and "wait $pid" in house and "done-file" in house
