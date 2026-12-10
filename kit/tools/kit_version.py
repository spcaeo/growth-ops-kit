#!/usr/bin/env python3
"""Which kit made this output (kit 3.6.1). Library plus one command; no network, no project needed.

Every file a person reads says on top which Growth Ops Kit made it, so nobody has to guess whether a brief or a report
was made before a new check existed.

  Research pages (BRIEF.md, page-draft.md, research/*.md):
    BRIEF.md "Page to make" table and page-draft.md "Page details" table:  | Made with | Growth Ops Kit 3.6.1, deep-research playbook 0.5.0, 10 Dec 2026 |
    research/reader-map.md and research/stage-*.md:                         Kit: 3.6.1 (deep-research 0.5.0)
  growth research stamp-version <page folder>   writes or updates those lines from the installed kit, nothing else
  Other tools (reports, audits, plans):                                       Made with Growth Ops Kit 3.6.1 (growth <tool>), 10 Dec 2026
  A JSON output keeps its shape and gets a "kit_version" key instead.

An old file never fails for its age: the reader check only says "made with kit X, installed kit is Y" (a note).
"""
from __future__ import annotations

import datetime as dt
import re
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
KIT_ROOT = TOOLS.parent.parent
PLAYBOOK = "deep-research"
ROW_LABEL = "Made with"
MADE_ROW = re.compile(r"^\s*\|\s*[*_`]*made with[*_`]*\s*\|(.*)\|\s*$", re.I)
KIT_IN_ROW = re.compile(r"Growth Ops Kit\s+v?(\d+(?:\.\d+){1,3})", re.I)
KIT_LINE = re.compile(r"^Kit:\s*v?(\d+(?:\.\d+){1,3})\b.*$", re.I)


def kit_version() -> str:
    """The installed kit's version (kit/VERSION); '' when the file is not there."""
    try:
        return (KIT_ROOT / "kit" / "VERSION").read_text(encoding="utf-8").split()[0]
    except (OSError, IndexError):
        return ""


def playbook_version(name: str = PLAYBOOK) -> str:
    """The `version:` line in the front matter of book/playbooks/<name>.md; '' when the book is not there."""
    try:
        head = (KIT_ROOT / "book" / "playbooks" / f"{name}.md").read_text(encoding="utf-8")[:600]
    except OSError:
        return ""
    m = re.search(r"(?m)^version:\s*(\S+)", head)
    return m.group(1) if m else ""


def nice_date(day: dt.date | None = None) -> str:
    d = day or dt.date.today()
    return f"{d.day} {d:%b %Y}"


def as_tuple(v: str) -> tuple[int, ...]:
    return tuple(int(x) for x in re.findall(r"\d+", v or ""))


def older(a: str, b: str) -> bool:
    """True when version a is older than version b (numbers, not text: 3.10.0 is newer than 3.6.0)."""
    return bool(as_tuple(a)) and bool(as_tuple(b)) and as_tuple(a) < as_tuple(b)


# ---- the three line shapes -----------------------------------------------------------------------------------------------
def row_value(day: dt.date | None = None) -> str:
    """The text of the Made with table row: 'Growth Ops Kit 3.6.1, deep-research playbook 0.5.0, 10 Dec 2026'."""
    pb = playbook_version()
    return ", ".join(["Growth Ops Kit " + (kit_version() or "(version unknown)")] + ([f"{PLAYBOOK} playbook {pb}"] if pb else []) + [nice_date(day)])


def stage_line() -> str:
    """The header line of a research stage file: 'Kit: 3.6.1 (deep-research 0.5.0)'."""
    pb = playbook_version()
    return f"Kit: {kit_version() or '(version unknown)'}" + (f" ({PLAYBOOK} {pb})" if pb else "")


def made_with(tool: str, day: dt.date | None = None) -> str:
    """The first line of a report or plan another tool writes: 'Made with Growth Ops Kit 3.6.1 (growth brand-scan), 10 Dec 2026'."""
    return f"Made with Growth Ops Kit {kit_version() or '(version unknown)'} (growth {tool}), {nice_date(day)}"


def stamp_md(text: str, tool: str, day: dt.date | None = None) -> str:
    """Put the Made with line under the first '# ' heading (or first in the file when there is none); an old line is replaced."""
    lines = text.split("\n")
    mine = [n for n, l in enumerate(lines[:30]) if l.startswith("Made with Growth Ops Kit")]
    for n in reversed(mine):                       # an older line goes, with the blank line after it
        del lines[n:n + (2 if n + 1 < len(lines) and not lines[n + 1].strip() else 1)]
    at = next((n for n, l in enumerate(lines[:30]) if l.startswith("# ")), None)
    new = made_with(tool, day)
    if at is None:
        return new + "\n\n" + "\n".join(lines)
    return "\n".join(lines[:at + 1] + ["", new] + lines[at + 1:])


def stamp_json(data, tool: str):
    """A JSON output keeps its shape: a dict gets a "kit_version" key (first); a list or other value is returned unchanged."""
    if isinstance(data, dict):
        return {"kit_version": kit_version(), **{k: v for k, v in data.items() if k != "kit_version"}}
    return data


# ---- reading the stamp back ----------------------------------------------------------------------------------------------
def made_with_kit(text: str) -> str | None:
    """The kit version in a brief or draft's Made with row ('' when the row has no version, None when there is no row)."""
    for line in text.splitlines()[:120]:
        m = MADE_ROW.match(line)
        if m:
            v = KIT_IN_ROW.search(m.group(1))
            return v.group(1) if v else ""
    return None


def version_notes(folder) -> list[str]:
    """Notes (never problems) for `growth research reader`: a missing Made with row, or one older than the installed kit."""
    folder, notes, now = Path(folder), [], kit_version()
    for name in ("BRIEF.md", "page-draft.md"):
        f = folder / name
        if not f.is_file():
            continue
        v = made_with_kit(f.read_text(encoding="utf-8", errors="replace"))
        if v is None or v == "":
            notes.append(f"no Made with line in {name}: run growth research stamp-version {folder} to add it (it does not change anything else)")
        elif older(v, now):
            notes.append(f"{name} was made with kit {v}, installed kit is {now}: run the new checks and update the Made with line "
                         f"(growth research stamp-version {folder})")
    return notes


# ---- writing the stamp ---------------------------------------------------------------------------------------------------
def _cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _stamp_table(text: str, heading: re.Pattern, day: dt.date | None) -> tuple[str, str]:
    """Add or update the Made with row in the first table under the heading. Returns (new text, what happened: added|updated|same|no table)."""
    lines = text.split("\n")
    h = next((n for n, l in enumerate(lines[:80]) if heading.search(l)), None)
    if h is None:
        return text, "no table"
    first = next((n for n in range(h + 1, min(len(lines), h + 40)) if lines[n].lstrip().startswith("|")), None)
    if first is None:
        return text, "no table"
    end = first
    while end < len(lines) and lines[end].lstrip().startswith("|"):
        end += 1
    value = row_value(day)
    for n in range(first, end):
        if MADE_ROW.match(lines[n]):
            have = KIT_IN_ROW.search(lines[n])
            same = have and have.group(1) == kit_version() and (f"{PLAYBOOK} playbook {playbook_version()}" in lines[n] or not playbook_version())
            if same:
                return text, "same"
            lines[n] = f"| {ROW_LABEL} | {value} |"
            return "\n".join(lines), "updated"
    lines.insert(end, f"| {ROW_LABEL} | {value} |")
    return "\n".join(lines), "added"


def _stamp_header(text: str) -> tuple[str, str]:
    """Add or update the `Kit: ...` line under the first heading of a research file (with a blank line after it; a Status line moves down by two)."""
    new = stage_line()
    lines = text.split("\n")
    for n, l in enumerate(lines[:15]):
        if KIT_LINE.match(l):
            if l.strip() == new:
                return text, "same"
            lines[n] = new
            return "\n".join(lines), "updated"
    at = next((n for n, l in enumerate(lines[:15]) if l.startswith("# ")), None)
    if at is None:
        return new + "\n\n" + text, "added"
    lines[at + 1:at + 1] = ["", new] if at + 1 < len(lines) and not lines[at + 1].strip() else [new, ""]
    return "\n".join(lines), "added"


def stamp_folder(folder, day: dt.date | None = None) -> list[str]:
    """Write or update the Made with rows and Kit lines of one page folder from the installed kit. Nothing else changes.
    Returns one plain line per file looked at."""
    folder, out = Path(folder), []
    for name, head in (("BRIEF.md", re.compile(r"(?i)^#+\s*.*page to make")), ("page-draft.md", re.compile(r"(?i)^#+\s*.*page details"))):
        f = folder / name
        if not f.is_file():
            continue
        text = f.read_text(encoding="utf-8")
        new, what = _stamp_table(text, head, day)
        if what == "no table":
            out.append(f"{name}: no '{'Page to make' if name == 'BRIEF.md' else 'Page details'}' table, so no Made with row was written (add the table, then run this again)")
            continue
        if new != text:
            f.write_text(new, encoding="utf-8")
        out.append(f"{name}: Made with row {what}")
    r = folder / "research"
    files = ([r / "reader-map.md"] if (r / "reader-map.md").is_file() else []) + (sorted(r.glob("stage-*.md")) if r.is_dir() else [])
    for f in files:
        text = f.read_text(encoding="utf-8", errors="replace")
        new, what = _stamp_header(text)
        if new != text:
            f.write_text(new, encoding="utf-8")
        out.append(f"research/{f.name}: Kit line {what}")
    return out or [f"{folder}: no BRIEF.md, page-draft.md or research files to stamp"]


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if len(argv) != 1 or not Path(argv[0]).is_dir():
        print("usage: growth research stamp-version <page folder>", file=sys.stderr)
        return 2
    print("\n".join(stamp_folder(argv[0])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
