#!/usr/bin/env python3
"""Stop-hook guard: no wait loop on `pgrep -f` that names its own pattern (book/02-owner-rules.md "Housekeeping").

A helper waited for a build with `while pgrep -f "ci-checks.sh all" >/dev/null; do sleep 8; done`. `pgrep -f` matches the
whole command line, and the loop's own command line holds the pattern, so pgrep always finds the loop itself and the loop
never ends. Thirty-three of them ran for 7 to 18 hours on a real project after their helpers had finished (issue #69).

Reads the hook input (JSON on stdin, with transcript_path), looks at every Bash and Monitor command run since the last
message from the owner, and prints each loop (`while` or `until`) whose test is `pgrep -f` (or `pgrep --full`) or a
`ps ... | grep` on a pattern. Exits 1 when it printed any, 0 otherwise. kit/hooks/stop_hook.sh turns that into a blocked stop.
A pattern written as `[c]i-checks` does not match its own command line, so that form passes; so does `grep -v grep`.

Claude Code keeps each helper's transcript in its own file, <transcript folder>/<session id>/subagents/agent-*.jsonl, and
the Stop hook fires for the lead only, so those files are read too (only their entries from this turn). A command that only
talks about a loop (a git commit message, an echo, this tool's own --command) is not a loop and is left out.

  growth wait_loops < hook_input.json
  growth wait_loops --transcript <path.jsonl>
  growth wait_loops --command 'while pgrep -f x; do sleep 1; done'
"""
from __future__ import annotations

import json
import re
import sys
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


def loops(command: str) -> list[str]:
    """The patterns that loops of this shell command wait on with `pgrep -f` or `ps | grep` (each is a loop that can never end)."""
    command = mask_inert(command)
    found = [m.group("pat").strip("\"'") for m in LOOP.finditer(command) if not SELF_SAFE.match(m.group("pat"))]
    for m in PSLOOP.finditer(command):
        test = m.group("test")
        if re.search(r"grep\s+(?:-[A-Za-z]+\s+)*-[A-Za-z]*v[A-Za-z]*\s+[\"']?grep", test):     # `grep -v grep` drops the lines that hold the pattern
            continue
        found += [g.group("pat").strip("\"'") for g in GREP.finditer(test)
                  if "v" not in g.group("flags").replace("-", "") and not SELF_SAFE.match(g.group("pat"))]
    return found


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


def problems(commands) -> list[str]:
    out, seen = [], set()
    for c in commands:
        for pat in loops(c):
            if pat not in seen:
                seen.add(pat)
                out.append(f"a wait loop on `pgrep -f \"{pat}\"` can never end: pgrep matches the loop's own command line. Fix: {FIX}")
    return out


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if "--command" in argv:
        probs = problems([argv[argv.index("--command") + 1]])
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
        probs = problems(bash_commands(tp))
    for p in probs:
        print(p)
    return 1 if probs else 0


if __name__ == "__main__":
    sys.exit(main())
