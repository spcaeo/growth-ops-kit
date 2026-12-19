"""Issue #69: a wait loop on `pgrep -f <pattern>` matches its own command line and never ends. The Stop-hook guard
kit/tools/wait_loops.py flags it; a loop that waits on a pid or a done-file is not flagged."""
import json
import os
import signal
import subprocess
import sys
import time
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


def bash(cmd, ts=None, tool="Bash", sidechain=False):
    e = {"type": "assistant", "isSidechain": sidechain, "message": {"content": [{"type": "tool_use", "name": tool, "input": {"command": cmd}}]}}
    if ts:
        e["timestamp"] = ts
    return e


def user(text, ts=None):
    e = {"type": "user", "message": {"content": text}}
    if ts:
        e["timestamp"] = ts
    return e


BAD = 'while pgrep -f "ci-checks.sh all" >/dev/null; do sleep 8; done'
# the way Claude Code runs a Bash command: zsh -c ... eval '<command>', each single quote of it written '"'"'
RUNNING = [("41", "/bin/zsh -c source /x/snapshot.sh 2>/dev/null || true && eval '" + BAD.replace("'", "'\"'\"'") + "' < /dev/null && pwd -P >| /tmp/cwd")]


@pytest.fixture
def still_running(monkeypatch):
    monkeypatch.setattr(wl, "shell_processes", lambda: RUNNING)


def test_a_transcript_with_such_a_loop_is_flagged_and_a_pid_loop_is_not(tmp_path, capsys, still_running):
    t = tmp_path / "t.jsonl"
    t.write_text("\n".join(line(e) for e in [user("go"), bash("ls"), bash(BAD)]))
    assert wl.main(["--transcript", str(t)]) == 1 and "ci-checks.sh all" in capsys.readouterr().out
    t.write_text("\n".join(line(e) for e in [user("go"), bash("ls"), bash("while kill -0 $pid; do sleep 8; done"), bash("wait $pid")]))
    assert wl.main(["--transcript", str(t)]) == 0 and capsys.readouterr().out == ""


def test_only_loops_since_the_last_message_from_the_owner_count(tmp_path):
    t = tmp_path / "t.jsonl"
    t.write_text("\n".join(line(e) for e in [user("go"), bash(BAD), user("next job"), bash("ls")]))
    assert wl.problems(wl.bash_commands(str(t))) == []
    # a message from a teammate or a tool result is not a new turn
    mate = {"type": "user", "message": {"content": "<teammate-message teammate_id=\"x\">done</teammate-message>"}}
    t.write_text("\n".join(line(e) for e in [user("go"), bash(BAD), mate, bash("ls")]))
    assert wl.problems(wl.bash_commands(str(t)))


def real_layout(tmp_path, main_entries, helpers):
    """Claude Code's real layout: <dir>/<session>.jsonl for the lead, <dir>/<session>/subagents/agent-*.jsonl for each helper."""
    (tmp_path / "sess").mkdir()
    t = tmp_path / "sess.jsonl"
    t.write_text("\n".join(line(e) for e in main_entries))
    sub = tmp_path / "sess" / "subagents"
    sub.mkdir()
    for name, entries in helpers.items():
        (sub / f"agent-{name}.jsonl").write_text("\n".join(line(dict(e, isSidechain=True)) for e in entries))
    return t


T0, T1, T2 = "2026-12-14T05:00:00.000Z", "2026-12-14T05:10:00.000Z", "2026-12-14T05:20:00.000Z"


def test_a_helpers_loop_in_its_own_transcript_file_is_flagged(tmp_path, capsys, still_running):
    t = real_layout(tmp_path, [user("go", T0), bash("ls", T1)], {"build-1": [bash(BAD, T1)], "other-2": [bash("ls", T1)]})
    assert wl.problems(wl.bash_commands(str(t)))                                    # the main file holds no loop at all
    assert wl.main(["--transcript", str(t)]) == 1 and "ci-checks.sh all" in capsys.readouterr().out


def test_a_helper_loop_from_before_the_last_owner_message_is_not_flagged(tmp_path):
    t = real_layout(tmp_path, [user("go", T0), user("next job", T2)], {"old-1": [bash(BAD, T1)]})
    assert wl.problems(wl.bash_commands(str(t))) == []
    t = real_layout(tmp_path / "b" if (tmp_path / "b").mkdir() is None else tmp_path, [user("go", T0), user("next job", T1)], {"new-1": [bash(BAD, T2)]})
    assert wl.problems(wl.bash_commands(str(t)))


def test_a_loop_in_a_monitor_command_is_flagged(tmp_path):
    t = real_layout(tmp_path, [user("go", T0)], {"w-1": [bash("until ! pgrep -f 'vite build'; do sleep 2; done", T1, tool="Monitor")]})
    assert any("vite build" in p for p in wl.problems(wl.bash_commands(str(t))))


@pytest.mark.parametrize("cmd", [
    "while pgrep --full ci-checks.sh; do sleep 5; done",
    "while ps aux | grep -q ci-checks.sh; do sleep 5; done",
    "while ps -ef | grep ci-checks | wc -l | grep -qv 0; do sleep 5; done",
    'until ! ps aux | grep "run-tests"; do sleep 5; done',
])
def test_pgrep_full_and_ps_grep_loops_are_flagged_too(cmd):
    assert wl.problems([cmd]), cmd


@pytest.mark.parametrize("cmd", [
    "while ps aux | grep -q '[c]i-checks.sh'; do sleep 5; done",             # the bracket trick
    "while ps aux | grep ci-checks | grep -v grep >/dev/null; do sleep 5; done",
    "while kill -0 $pid; do sleep 5; done; ps aux | grep ci-checks",         # the grep is not the loop's test
])
def test_safe_ps_grep_forms_are_not_flagged(cmd):
    assert wl.problems([cmd]) == [], cmd


@pytest.mark.parametrize("cmd", [
    'git commit -m "fix: while pgrep -f loops never end"',
    "git commit -m 'Guard: until pgrep -f x; do sleep 1; done is flagged'",
    'git commit -m "$(cat <<\'EOF\'\nStop the while pgrep -f ci-checks loop\n\nit\'s a bug: don\'t wait on pgrep -f\nEOF\n)"',
    'echo "while pgrep -f x; do sleep 1; done is bad"',
    "growth wait_loops --command 'while pgrep -f x; do sleep 1; done'",
    "python3 kit/tools/wait_loops.py --command \"while pgrep -f x; do sleep 1; done\"",
    'gh pr create --title "t" --body "no more while pgrep -f x; do sleep 1; done"',
    "grep -rn 'while pgrep -f' kit/",
])
def test_a_command_that_only_mentions_a_loop_is_not_flagged(cmd):
    assert wl.problems([cmd]) == [], cmd


@pytest.mark.parametrize("cmd", [
    'git commit -m "x" && while pgrep -f ci-checks.sh; do sleep 1; done',
    "echo waiting; while pgrep -f \"vite build\" >/dev/null; do sleep 1; done",
    "bash -c 'while pgrep -f ci-checks.sh; do sleep 1; done'",
    "for i in 1; do echo go; done; until ! pgrep -f build.sh; do sleep 1; done",
])
def test_a_real_loop_next_to_or_inside_such_commands_is_still_flagged(cmd):
    assert wl.problems([cmd]), cmd


# ---- #139: a loop counts only while its shell runs
def test_a_loop_the_lead_already_stopped_does_not_block_the_stop(tmp_path, capsys, monkeypatch):
    t = real_layout(tmp_path, [user("go", T0), bash("kill 41", T2)], {"build-1": [bash(BAD, T1)]})
    monkeypatch.setattr(wl, "shell_processes", lambda: RUNNING)
    assert wl.main(["--transcript", str(t)]) == 1 and "runs now as pid 41" in capsys.readouterr().out
    monkeypatch.setattr(wl, "shell_processes", lambda: [("77", "/bin/zsh -c eval 'ls'")])
    assert wl.main(["--transcript", str(t)]) == 0
    out = capsys.readouterr().out
    assert "stopped earlier" in out and "ci-checks.sh all" in out and "can never end" not in out


def test_one_stopped_loop_does_not_hide_another_that_runs(tmp_path, capsys, monkeypatch):
    t = tmp_path / "t.jsonl"
    t.write_text("\n".join(line(e) for e in [user("go"), bash("until ! pgrep -f 'vite build'; do sleep 2; done"), bash(BAD)]))
    monkeypatch.setattr(wl, "shell_processes", lambda: RUNNING)
    assert wl.main(["--transcript", str(t)]) == 1
    out = capsys.readouterr().out
    assert [l for l in out.splitlines() if "ci-checks.sh all" in l and "can never end" in l]
    assert [l for l in out.splitlines() if "vite build" in l and l.startswith("stopped earlier")]


def test_every_loop_counts_when_the_process_list_cannot_be_read(tmp_path, monkeypatch):
    t = tmp_path / "t.jsonl"
    t.write_text("\n".join(line(e) for e in [user("go"), bash(BAD)]))
    monkeypatch.setattr(wl.subprocess, "run", lambda *a, **k: (_ for _ in ()).throw(OSError("no ps")))
    assert wl.shell_processes() is None and wl.main(["--transcript", str(t)]) == 1


@pytest.mark.parametrize("cmd", [
    BAD,
    "until ! pgrep -f 'ci-checks.sh all' >/dev/null; do sleep 8; done",
    "cd /x && while [ -n \"$(pgrep -f run-tests)\" ]; do sleep 3; done",
    "while ps aux | grep -q ci-checks.sh; do sleep 5; done",
    "echo start\nwhile pgrep -f \"ci-checks.sh all\" >/dev/null\ndo sleep 8\ndone",
])
def test_a_running_loop_is_found_however_the_shell_quotes_it(cmd):
    (_, text), = wl.loop_texts(cmd)
    evald = "/bin/zsh -c eval '" + cmd.replace("'", "'\"'\"'") + "' < /dev/null"
    assert wl.running(text, [("9", evald)]) == ["9"] and wl.running(text, [("9", "bash -c " + cmd)]) == ["9"]
    assert wl.running(text, [("9", "/bin/zsh -c eval 'ls'")]) == []


@pytest.mark.parametrize("head", ["cat > /tmp/w2.sh <<'EOF'", "cat <<EOF > w2.sh", "tee -a w2.sh <<'EOF' >/dev/null"])
def test_a_loop_written_to_a_script_file_is_found_by_the_files_name(head):
    cmd = f"{head}\n{BAD}\nEOF\nnohup bash /tmp/w2.sh all >/dev/null 2>&1 &"
    assert len(wl.problems([cmd], [("9", "bash /tmp/w2.sh all")])) == 1
    assert wl.problems([cmd], [("9", "bash /tmp/w22.sh all"), ("10", "bash new-w2.sh")]) == []
    assert wl.problems([BAD + "; cat > w2.sh <<'EOF'\nls\nEOF"], [("9", "bash w2.sh")]) == []       # the loop is not in that file


def test_a_script_written_again_with_a_good_loop_does_not_block():
    bad = f"cat > /tmp/wa.sh <<'EOF'\n{BAD}\nEOF\nnohup bash /tmp/wa.sh &"
    good = "cat > /tmp/wa.sh <<'EOF'\nwhile kill -0 $1; do sleep 8; done\nEOF\nnohup bash /tmp/wa.sh 77 &"
    procs = [("9", "bash /tmp/wa.sh 77")]
    assert wl.problems([bad], procs) and wl.problems([good, bad], procs)
    assert wl.problems([bad, good], procs) == []
    assert wl.problems([bad, good.replace("cat > ", "cat >> ")], procs)          # added to the end: the bad loop is still in the file
    assert wl.problems([bad], [("9", "bash /other/wa.sh")]) == [] and wl.problems([bad], [("9", "bash wa.sh")])


def test_the_script_on_disk_decides_however_it_was_written_again(tmp_path, monkeypatch):
    f = tmp_path / "wa.sh"
    cmd = f"cat > {f} <<'EOF'\n{BAD}\nEOF\nnohup bash {f} 77 &"
    procs = [("9", f"bash {f} 77")]
    f.write_text(BAD + "\n")
    assert wl.problems([cmd], procs)
    f.write_text("while kill -0 $1; do sleep 8; done\n")                        # by echo, sed or an editor: no heredoc says so
    monkeypatch.setattr(wl, "_started", lambda pid: f.stat().st_mtime + 5)
    assert wl.problems([cmd], procs) == []
    monkeypatch.setattr(wl, "_started", lambda pid: int(f.stat().st_mtime) - 1)  # Linux shows a start time up to two seconds early
    assert wl.problems([cmd], procs) == []
    monkeypatch.setattr(wl, "_started", lambda pid: f.stat().st_mtime - 50)      # the old loop was never stopped: it still runs
    assert wl.problems([cmd], procs)


def test_the_start_time_of_a_real_process_is_read():
    assert abs(wl._started(str(os.getpid())) - time.time()) < 24 * 3600 and wl._started("999999999") is None


@pytest.mark.parametrize("line,hit", [
    ("bash /tmp/wa.sh 77", True), ("/bin/bash ./wa.sh", True), ("sh -x /tmp/wa.sh", True), ("bash -euo pipefail /tmp/wa.sh 7", True), ("bash -o pipefail wa.sh", True),
    ("bash --norc -- /tmp/wa.sh", True), ("/bin/zsh -c eval '. /tmp/wa.sh'", True), ("bash -euo pipefail -c source wa.sh", True),
    ("/bin/zsh -c eval 'nohup bash /tmp/wa.sh 7' < /dev/null", False),                          # that bash has its own line in the list
    ("/bin/zsh -c eval 'bash /tmp/run.sh /tmp/wa.sh'", False), ("bash -o pipefail run.sh wa.sh", False),
    ("/bin/zsh -c eval 'source wa.sh'", True), ("bash -c ./wa.sh", True),
    ("/bin/zsh -c eval 'chmod +x /tmp/wa.sh && /tmp/wa.sh 7'", True), ("/bin/zsh -c eval 'chmod +x /tmp/wa.sh\\012/tmp/wa.sh 7'", True),
    ("/bin/zsh -c eval 'cat \"/tmp/wa.sh\"'", False), ("/bin/zsh -c eval 'grep -c x /tmp/wa.sh'", False),
    ("bash run.sh wa.sh", False), ("bash run.sh /tmp/wa.sh", False), ("/bin/zsh -c eval 'cat /tmp/wa.sh'", False), ("bash", False), ("-zsh", False), ("bash -l", False),
])
def test_only_a_shell_that_runs_the_script_counts(line, hit):
    cmd = f"cat > /tmp/wa.sh <<'EOF'\n{BAD}\nEOF"
    assert bool(wl.problems([cmd], [("9", line)])) == hit, line


def claude_runs(command):
    """Starts a command the way Claude Code does, as its own process group."""
    quoted = "'" + command.replace("'", "'\"'\"'") + "'"
    return subprocess.Popen(["/bin/bash", "-c", f"shopt -u expand_aliases 2>/dev/null; eval {quoted} < /dev/null && pwd"], start_new_session=True,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


GOOD = "while kill -0 $1 2>/dev/null; do sleep 1; done"
NEVER = 'while pgrep -f "{d}" >/dev/null; do sleep 1; done'


@pytest.mark.parametrize("name,before,command,hit", [
    ("written again in the command that runs it", "{bad}", "sleep 1.2\ncat > {d}/wa.sh <<'EOF'\n{good}\nEOF\nchmod +x {d}/wa.sh && bash {d}/wa.sh {pid}", False),
    ("written again by echo in the command that runs it", "{bad}", "sleep 1.2; echo '{good}' > {d}/wa.sh; bash {d}/wa.sh {pid}", False),
    ("a heredoc that fills in a variable", "", "N={d}\ncat > {d}/wa.sh <<EOF\nwhile pgrep -f \"$N\" >/dev/null; do sleep 1; done\nEOF\nnohup bash {d}/wa.sh &", True),
    ("the same name in another folder, by a relative path", "{bad}", "mkdir -p {d}/o2; cd {d}/o2 && cat > wa.sh <<'EOF'\n{good}\nEOF\nnohup bash wa.sh {pid} &", False),
    ("shell options with a value", "{bad}", "nohup bash -euo pipefail {d}/wa.sh &", True),
    ("options in the first line of the script", "#!/bin/bash -eu\n{bad}", "chmod +x {d}/wa.sh; nohup {d}/wa.sh &", True),
    ("sourced with a dot", "{bad}", ". {d}/wa.sh", True),
    ("only an argument of another script", "{bad}", "printf '%s\\n' '{good}' > {d}/run.sh; bash {d}/run.sh {pid} {d}/wa.sh", False),
    ("read as the shell's input", "{bad}", "bash < {d}/wa.sh", True),
    ("no first line, started by nohup", "{bad}", "chmod +x {d}/wa.sh; cd {d}; nohup ./wa.sh &", True),
    ("the same loop in two folders, the first one runs", "{bad}", "mkdir -p {d}/o2; cat > {d}/o2/wa.sh <<'EOF'\n{bad}\nEOF\nnohup bash {d}/wa.sh &", True),
    ("a relative path", "{bad}", "cd {d} && bash wa.sh", True),
    ("a folder with a space", "", "mkdir -p '{d}/a b'; cat > '{d}/a b/wa.sh' <<'EOF'\n{bad}\nEOF\nbash '{d}/a b/wa.sh'", True),
])
def test_with_real_processes(tmp_path, name, before, command, hit):
    d = os.path.realpath(tmp_path)
    fill = lambda s: s.replace("{bad}", NEVER).replace("{good}", GOOD).replace("{d}", d).replace("{pid}", str(os.getpid()))      # noqa: E731
    first = f"cat > {d}/wa.sh <<'EOF'\n{fill(before)}\nEOF"
    if before:
        (tmp_path / "wa.sh").write_text(fill(before) + "\n")
        os.utime(tmp_path / "wa.sh", (time.time() - 60,) * 2)
    # macOS pgrep leaves out its own parents, so a second process holds the pattern and keeps the loop going, as the 33 loops of issue 69 did for each other
    other = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)", d], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    p = claude_runs(fill(command))
    try:
        cmds = ([first] if before else []) + [fill(command)]
        time.sleep(2.2)
        mine = subprocess.run(["ps", "-axo", "pid=,pgid="], capture_output=True, text=True).stdout.split("\n")
        group = {x.split()[0] for x in mine if len(x.split()) == 2 and x.split()[1] == str(p.pid)}
        procs = [q for q in wl.shell_processes() if q[0] in group]
        assert procs, "nothing is running: the test proves nothing"
        assert bool(wl.problems(cmds, procs)) == hit, (name, procs)
    finally:
        other.kill()
        other.wait()
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):                         # it ended by itself
            pass
        p.wait()


def test_a_tab_that_ps_prints_as_an_escape_still_matches():
    (_, text), = wl.loop_texts("while\tpgrep -f ci-checks.sh; do sleep 1; done")
    assert wl.running(text, [("9", "bash -c while\\011pgrep -f ci-checks.sh; do sleep 1; done")]) == ["9"]


def test_only_shells_are_read_not_a_program_whose_arguments_mention_the_loop(monkeypatch):
    out = f"  1 /usr/bin/claude -p {BAD}\n 41 -zsh -c {BAD}\n 42 /bin/bash -c {BAD}\n 43 (sleep)\n"
    monkeypatch.setattr(wl.subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, 0, out, ""))
    assert [p for p, _ in wl.shell_processes()] == ["41", "42"]


def test_hook_input_on_stdin_with_a_real_loop_running_then_stopped(tmp_path):
    cmd = f'while pgrep -f "zz-{os.getpid()} build" >/dev/null || true; do sleep 1; done'
    t = tmp_path / "t.jsonl"
    t.write_text("\n".join(line(e) for e in [user("go"), bash(cmd)]))
    run = lambda payload: subprocess.run([sys.executable, str(ROOT / "growth"), "wait_loops"], input=payload, capture_output=True, text=True)  # noqa: E731
    hook = json.dumps({"transcript_path": str(t)})
    loop = subprocess.Popen(["bash", "-c", cmd], start_new_session=True)
    try:
        time.sleep(0.3)
        r = run(hook)
        assert r.returncode == 1 and "can never end" in r.stdout and f"pid {loop.pid}" in r.stdout, r.stdout + r.stderr
    finally:
        os.killpg(loop.pid, signal.SIGKILL)
        loop.wait()
    r = run(hook)
    assert r.returncode == 0 and "stopped earlier" in r.stdout
    assert run(json.dumps({"transcript_path": str(tmp_path / "none.jsonl")})).returncode == 0
    assert run("not json").returncode == 0


def test_the_guard_is_wired_into_the_stop_hook_and_the_book():
    hook = (ROOT / "kit" / "hooks" / "stop_hook.sh").read_text()
    assert '"$G" wait_loops' in hook and "pgrep" not in hook.split("wait_loops")[0].split("agent_models")[-1]
    book = (ROOT / "book" / "02-owner-rules.md").read_text()
    house = [l for l in book.splitlines() if l.startswith("- **Housekeeping**")][0]
    assert "pgrep -f" in house and "wait $pid" in house and "done-file" in house
