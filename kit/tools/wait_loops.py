#!/usr/bin/env python3
"""Stop-hook guard: no wait loop on `pgrep -f` that names its own pattern (book/02-owner-rules.md "Housekeeping").

A helper waited for a build with `while pgrep -f "ci-checks.sh all" >/dev/null; do sleep 8; done`. `pgrep -f` matches the
whole command line, and the loop's own command line holds the pattern, so pgrep always finds the loop itself and the loop
never ends. Thirty-three of them ran for 7 to 18 hours on a real project after their helpers had finished (issue #69).

Reads the hook input (JSON on stdin, with transcript_path), looks at every Bash command run since the last message to the
session (the lead's and its helpers'), and prints each loop (`while` or `until`) whose test is `pgrep -f`. Exits 1 when it
printed any, 0 otherwise. kit/hooks/stop_hook.sh turns that into a blocked stop. A pattern written as `[c]i-checks` does not
match its own command line, so that form passes.

  growth wait_loops < hook_input.json
  growth wait_loops --transcript <path.jsonl>
  growth wait_loops --command 'while pgrep -f x; do sleep 1; done'
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import transcript as transcripts  # noqa: E402

# a loop (while / until) whose test, on the same line and before any `;`, is pgrep with the -f flag (-f, -fl, -af, -fa ...)
LOOP = re.compile(r"\b(?:while|until)\b[^;\n]*?\bpgrep\s+(?:-[A-Za-z]+\s+)*?-[A-Za-z]*f[A-Za-z]*\s+(?P<pat>\"[^\"]*\"|'[^']*'|\S+)")
SELF_SAFE = re.compile(r"^[\"']?\[[^\]\s]\]")        # [c]i-checks: the bracket trick, the pattern does not match its own text

FIX = ("wait on the process id or on a done-file, never on a pgrep -f pattern the waiting command itself holds: "
       "`wait $pid`, `while kill -0 $pid 2>/dev/null; do sleep 8; done`, or `until [ -f build.done ]; do sleep 8; done` "
       "(book/02-owner-rules.md 'Housekeeping'). Stop the loop that is running (kill its shell by pid) and start it again that way.")


def loops(command: str) -> list[str]:
    """The pgrep -f patterns that loops of this shell command wait on (each is a loop that can never end)."""
    return [m.group("pat").strip("\"'") for m in LOOP.finditer(command or "") if not SELF_SAFE.match(m.group("pat"))]


def _is_tool_result(e) -> bool:
    c = (e.get("message") or {}).get("content")
    return isinstance(c, list) and any(isinstance(b, dict) and b.get("type") == "tool_result" for b in c)


def bash_commands(transcript) -> list[str]:
    """Bash commands run since the last message that was not a tool result (a new turn), main thread and helpers alike."""
    cmds: list[str] = []
    for e in transcripts.entries(transcript):
        if e.get("type") == "user" and not e.get("isSidechain") and not _is_tool_result(e):
            cmds = []
        for b in transcripts.assistant_blocks(e):
            if b.get("type") == "tool_use" and b.get("name") == "Bash":
                c = (b.get("input") or {}).get("command")
                if isinstance(c, str):
                    cmds.append(c)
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
