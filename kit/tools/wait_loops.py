#!/usr/bin/env python3
"""Stop-hook guard: no wait loop on `pgrep -f` that names its own pattern (book/02-owner-rules.md "Housekeeping").

A helper waited for a build with `while pgrep -f "ci-checks.sh all" >/dev/null; do sleep 8; done`. `pgrep -f` matches the
whole command line, and the loop's own command line holds the pattern, so pgrep always finds the loop itself and the loop
never ends. Thirty-three of them ran for 7 to 18 hours on a real project after their helpers had finished (issue #69).

Reads the hook input (JSON on stdin, with transcript_path), looks at every Bash and Monitor command run since the last
message from the owner, and prints each loop (`while` or `until`) whose test is `pgrep -f` (or `pgrep --full`) or a
`ps ... | grep` on a pattern, as long as that loop is still running (its text is in the command line of a shell in
`ps -axo pid,command`, or a shell runs the script file that the command wrote it to; the message names the pid). A loop that has ended or was stopped gets one "stopped earlier" line and
does not count, so the stop is not blocked again for a loop the lead already killed (issue #139). When `ps` cannot be read
every loop counts. Exits 1 when a running loop was found, 0 otherwise. kit/hooks/stop_hook.sh turns that into a blocked stop.
A pattern written as `[c]i-checks` does not match its own command line, so that form passes; so does `grep -v grep`.

Claude Code keeps each helper's transcript in its own file, <transcript folder>/<session id>/subagents/agent-*.jsonl, and
the Stop hook fires for the lead only, so those files are read too (only their entries from this turn). A command that only
talks about a loop (a git commit message, an echo, this tool's own --command) is not a loop and is left out.

  growth wait_loops < hook_input.json
  growth wait_loops --transcript <path.jsonl>
  growth wait_loops --command 'while pgrep -f x; do sleep 1; done'      (judges the text only, whether it runs or not)
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import transcript as transcripts  # noqa: E402

# a loop (while / until) whose test, on the same line and before any `;`, is pgrep with the -f flag (-f, -fl, -af, -fa ...)
LOOP = re.compile(r"\b(?:while|until)\b[^;\n]*?\bpgrep\s+(?:(?:-[A-Za-z]+|--(?!full\b)[a-z-]+)\s+)*?(?:-[A-Za-z]*f[A-Za-z]*|--full)\s+(?P<pat>\"[^\"]*\"|'[^']*'|\S+)")
# a loop whose test is `ps ... | grep <pattern>`: the grep, and the loop's own shell, both hold the pattern in their command line
PSLOOP = re.compile(r"\b(?:while|until)\b(?P<test>[^;\n]*?\bps\b[^;\n]*)")
GREP = re.compile(r"\bgrep\s+(?P<flags>(?:-[A-Za-z]+\s+)*)(?P<pat>\"[^\"]*\"|'[^']*'|[^\s|;)<>&]+)")
SELF_SAFE = re.compile(r"^[\"']?\[[^\]\s]\]")        # [c]i-checks: the bracket trick, the pattern does not match its own text

FIX = ("wait on the process id or on a done-file, never on a pgrep -f pattern the waiting command itself holds: "
       "`wait $pid`, `while kill -0 $pid 2>/dev/null; do sleep 8; done`, or `until [ -f build.done ]; do sleep 8; done` "
       "(book/02-owner-rules.md 'Housekeeping'). Stop the loop that is running (kill its shell by pid) and start it again that way.")


# commands that only carry text: what is quoted in their arguments is not run
INERT = re.compile(r"^(?:git\s+(?:-\S+\s+)*(?:commit|tag|notes|log|grep)|echo|printf|gh\s+\w+\s+\w+|e?grep|rg|(?:\S*/)?growth\s+wait_loops|python3?\s+\S*wait_loops\S*)\b")
GREPPER = re.compile(r"^(?:e?grep|rg)\b")
LEAD = re.compile(r"^\s*(?:(?:do|then|else|!|\{|\()\s+)*(?:\w+=\S*\s+)*")
HEREDOC = re.compile(r"<<-?\s*(['\"]?)(\w+)\1")


def _skip_quote(s: str, i: int) -> int:
    """s[i] opens a quote: the index just after its closing quote (a double quote may hold $( ... ) with quotes of its own)."""
    q, i = s[i], i + 1
    while i < len(s):
        c = s[i]
        if q == '"' and c == "\\":
            i += 2
        elif c == q:
            return i + 1
        elif q == '"' and s.startswith("$(", i):
            i = _skip_paren(s, i + 2)
        else:
            i += 1
    return len(s)


def _skip_heredoc(s: str, m) -> int:
    nl = s.find("\n", m.end())
    if nl < 0:
        return len(s)
    end = re.compile(r"^[ \t]*" + re.escape(m.group(2)) + r"[ \t]*$", re.M).search(s, nl + 1)
    return end.end() if end else len(s)


def _skip_paren(s: str, i: int) -> int:
    depth = 1
    while i < len(s):
        c = s[i]
        m = HEREDOC.match(s, i) if c == "<" else None
        if m:
            i = _skip_heredoc(s, m)
        elif c in "'\"":
            i = _skip_quote(s, i)
        elif c == "\\":
            i += 2
        else:
            depth += (c == "(") - (c == ")")
            i += 1
            if depth == 0:
                return i
    return len(s)


def mask_inert(command: str) -> str:
    """The command with the quoted text of echo / git commit / gh / grep / this tool's own --command blanked out, because
    that text is talk about a loop and not a loop. A real loop at command level, or inside bash -c '...', is kept."""
    s = command or ""
    n, out, stmt, quotes, i, sep = len(s), list(s), 0, [], 0, ""

    def flush() -> None:
        head = LEAD.sub("", s[stmt:quotes[0][0]]).strip() if quotes else ""
        if head and INERT.match(head) and not (sep == "|" and GREPPER.match(head)):      # `ps | grep 'x'` is a loop's test, not talk
            for a, b in quotes:
                for k in range(a + 1, max(a + 1, b - 1)):
                    if out[k] != "\n":
                        out[k] = " "

    while i < n:
        c = s[i]
        if c in "'\"":
            j = _skip_quote(s, i)
            quotes.append((i, j))
            i = j
        elif c == "\\":
            i += 2
        elif c in ";&|\n":
            flush()
            stmt, quotes, i, sep = i + 1, [], i + 1, c
        else:
            i += 1
    flush()
    return "".join(out)


def loop_texts(command: str) -> list[tuple[str, str]]:
    """(pattern, the loop's own text up to the end of its test) for each loop of this shell command that waits on `pgrep -f` or
    `ps | grep` (each is a loop that can never end)."""
    command = mask_inert(command)
    found = [(m.group("pat").strip("\"'"), m.group(0)) for m in LOOP.finditer(command) if not SELF_SAFE.match(m.group("pat"))]
    for m in PSLOOP.finditer(command):
        test = m.group("test")
        if re.search(r"grep\s+(?:-[A-Za-z]+\s+)*-[A-Za-z]*v[A-Za-z]*\s+[\"']?grep", test):     # `grep -v grep` drops the lines that hold the pattern
            continue
        found += [(g.group("pat").strip("\"'"), m.group(0)) for g in GREP.finditer(test)
                  if "v" not in g.group("flags").replace("-", "") and not SELF_SAFE.match(g.group("pat"))]
    return found


def loops(command: str) -> list[str]:
    """The patterns of loop_texts()."""
    return [pat for pat, _ in loop_texts(command)]


SHELLS = {"sh", "bash", "zsh", "dash", "ksh", "fish", "ssh"}


def shell_processes() -> list[tuple[str, str]] | None:
    """(pid, command line) of every shell running now; None when `ps` cannot be read."""
    try:
        r = subprocess.run(["ps", "-axww", "-o", "pid=,command="], capture_output=True, text=True, errors="replace", timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0 or not r.stdout.strip():
        return None
    rows = [l.strip().split(None, 1) for l in r.stdout.splitlines()]
    return [(x[0], x[1]) for x in rows if len(x) == 2 and x[1].split()[0].rsplit("/", 1)[-1].lstrip("-") in SHELLS]


def _bare(s: str) -> str:
    """Text without quotes, backslashes and spaces: a shell that runs a command through eval writes its quotes another way."""
    return re.sub(r"[\s'\"\\]", "", s.replace("\\011", " ").replace("\\012", " "))         # macOS ps prints a tab as \011


# cat > wait.sh <<'EOF'   or   cat <<'EOF' > wait.sh   or   tee wait.sh <<'EOF': the file that a heredoc is written to
TO_FILE = re.compile(r"(>>?|\btee(?:\s+-a)?)\s*[\"']?([^\s\"'<>|;&]+)")


def written(command: str) -> list[tuple[str, str, bool]]:
    """(file, text, added to the end of the file) of each heredoc this command writes to a file, in order. `ps` shows `bash wait.sh`, never the loop's text."""
    out = []
    for m in HEREDOC.finditer(command):
        start = command.rfind("\n", 0, m.start()) + 1
        end = command.find("\n", m.end())
        out += [(f, command[m.end():_skip_heredoc(command, m)], op == ">>" or op.endswith("-a")) for op, f in TO_FILE.findall(command[start:end]) if not f.startswith("/dev/")]
    return out


def scripts(commands, text: str) -> dict[str, bool]:
    """{file: the loop is still in it} for each file a heredoc of these commands wrote the loop to; False once a later heredoc wrote the file again without it."""
    holds: dict[str, tuple[str, bool]] = {}
    for c in commands:
        for f, body, added in written(c):
            name = f.rsplit("/", 1)[-1]
            if text in body:
                holds[name] = (f, True)
            elif not added and name in holds and (f == holds[name][0] or "/" not in f or "/" not in holds[name][0]):
                holds[name] = (holds[name][0], False)
    return dict(holds.values())


def _script_run(line: str, file: str) -> str | None:
    """The path by which this shell command line runs the script file (`bash x/wait.sh 77`), else None. Inside `zsh -c '...'` it must follow a shell's name, `source`
    or a dot, or be called as ./wait.sh. The file's name as an argument of another script (`bash run.sh wait.sh`) is not a run."""
    name = re.escape(file.rsplit("/", 1)[-1])
    args = line.split()[1:]
    first = next((a for a in args if not a.startswith("-")), "")
    if first and any(re.fullmatch(r"-[a-z]*c", a) for a in args[:args.index(first)]):
        m = re.search(r"(?:\b(?:ba|z|da|k)?sh|\bsource|(?:^|[\s;&|])\.)\s+[\"']?((?:[^\s'\"]*/)?" + name + r")(?=$|[\s;&|'\")])|(?:\s-c|\beval|\bnohup|\bexec|\bdo|\bthen|[;&|(\n]|\\012)\s*[\"']?(\.{0,2}/(?:[^\s'\"]*/)?" + name + r")(?=$|[\s;&|'\")])", line)
        path = (m.group(1) or m.group(2)) if m else None
    else:
        path = first if re.fullmatch(r"(?:.*/)?" + name, first) else None
    if path and path.startswith("/") and file.startswith("/") and path != file:
        return None                                           # the same name in another folder
    return path


def _started(pid: str) -> float | None:
    """When a process started (seconds), None when `ps` does not say."""
    try:
        r = subprocess.run(["ps", "-o", "lstart=", "-p", pid], capture_output=True, text=True, timeout=10, env={**os.environ, "LC_ALL": "C"})
        return time.mktime(time.strptime(" ".join(r.stdout.split()), "%a %b %d %H:%M:%S %Y"))
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def _runs_loop(pid: str, line: str, file: str, in_file: bool, want: str) -> bool:
    """This shell runs the script file AND the script it runs holds the loop. The file on disk decides when its whole path is known, however it was written (echo,
    sed, an editor): no loop in it any more means the shell runs a good script, unless it started before the file was changed. Else the heredocs decide (in_file)."""
    path = _script_run(line, file)
    if not path:
        return False
    full = next((Path(x) for x in (path, file) if x.startswith("/")), None)
    try:
        if full is None or not full.is_file():
            return in_file
        if want in _bare(full.read_text(errors="replace")):
            return True
        began = _started(pid)
        return began is not None and began < int(full.stat().st_mtime)
    except OSError:
        return in_file


def running(text: str, procs, files=None) -> list[str]:
    """The pids of the shells whose command line holds this loop's text, or that run one of the script files that hold it (files: scripts())."""
    want = _bare(text)
    return [pid for pid, line in procs if want in _bare(line) or any(_runs_loop(pid, line, f, held, want) for f, held in (files or {}).items())]


def _when(e):
    try:
        return datetime.fromisoformat(str(e.get("timestamp")).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def _commands(entries, since=None) -> list[str]:
    """Bash and Monitor commands of these transcript entries (only those at or after `since`, a time, when given)."""
    cmds: list[str] = []
    for e in entries:
        if since is not None and (_when(e) is None or _when(e) < since):
            continue
        for b in transcripts.assistant_blocks(e):
            if b.get("type") == "tool_use" and b.get("name") in ("Bash", "Monitor"):
                c = (b.get("input") or {}).get("command")
                if isinstance(c, str):
                    cmds.append(c)
    return cmds


def bash_commands(transcript) -> list[str]:
    """Bash and Monitor commands run since the last message from the owner: the lead's own (the transcript), and each helper's
    (<transcript folder>/<session id>/subagents/*.jsonl, one file per helper, entries from this turn on)."""
    main, since = [], None
    for e in transcripts.entries(transcript):
        if transcripts.owner_text(e) is not None:
            main, since = [], _when(e)
        main.append(e)
    cmds = _commands(main)
    t = Path(transcript)
    for f in sorted((t.parent / t.stem / "subagents").glob("*.jsonl")):
        try:
            cmds += _commands(transcripts.entries(f), since)
        except OSError:
            continue
    return cmds


def problems(commands, procs=None) -> list[str]:
    """One message per pattern. procs: the shells running now (shell_processes()); given, only a loop that still runs counts."""
    return judge(commands, procs)[0]


def judge(commands, procs=None) -> tuple[list[str], list[str]]:
    """(problems, the patterns of loops that no longer run)."""
    commands = list(commands)
    found: dict[str, list[tuple[str, dict[str, bool]]]] = {}
    for c in commands:
        for pat, text in loop_texts(c):
            found.setdefault(pat, []).append((text, scripts(commands, text)))
    out, stopped = [], []
    for pat, texts in found.items():
        pids = [] if procs is None else list(dict.fromkeys(p for t, files in texts for p in running(t, procs, files)))
        if procs is not None and not pids:
            stopped.append(pat)
            continue
        now = f" It runs now as pid {', '.join(pids)}." if pids else ""
        out.append(f"a wait loop on `pgrep -f \"{pat}\"` can never end: pgrep matches the loop's own command line.{now} Fix: {FIX}")
    return out, stopped


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if "--command" in argv:
        probs, stopped = judge([argv[argv.index("--command") + 1]])
    else:
        if "--transcript" in argv:
            tp = argv[argv.index("--transcript") + 1]
        else:
            try:
                tp = json.load(sys.stdin).get("transcript_path", "")
            except ValueError:
                return 0
        if not tp or not Path(tp).exists():
            return 0
        cmds = bash_commands(tp)
        probs, stopped = judge(cmds, shell_processes()) if any(loop_texts(c) for c in cmds) else ([], [])
    for p in probs:
        print(p)
    for pat in stopped:
        print(f"stopped earlier: the wait loop on `pgrep -f \"{pat}\"` is not seen running any more")
    return 1 if probs else 0


if __name__ == "__main__":
    sys.exit(main())
