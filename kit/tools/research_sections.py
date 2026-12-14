"""The sections of page-draft.md and the reader map's Section cells (split out of research.py in kit 3.8.0 to keep that file under 1000 lines). Library; no network.

research.py re-exports every name here, so `research.draft_sections` and `research.section_positions` still work."""
from __future__ import annotations

import re


def draft_sections(text: str) -> list[tuple[str, int]]:
    """The H2 sections of page-draft.md: (heading, words). A leading Page details table, up to its --- line, is skipped."""
    lines = text.splitlines()
    start = 0
    for n, l in enumerate(lines[:40]):
        if re.match(r"(?i)^#{1,2}\s+page details", l):
            start = n + 1                                           # at worst the heading itself is dropped, never counted as a section
            for i in range(n + 1, min(len(lines), n + 60)):
                if re.fullmatch(r"\s*---+\s*", lines[i]):
                    start = i + 1
                    break
            break
    out, head, words, fenced = [], None, 0, False
    for l in lines[start:]:
        if l.lstrip().startswith("```"):
            fenced = not fenced
        m = None if fenced else re.match(r"^##\s+(.*\S)\s*$", l)
        if m and not l.startswith("###"):
            if head is not None:
                out.append((head, words))
            head, words = m.group(1), 0
        elif head is not None:
            words += len(l.split())
    if head is not None:
        out.append((head, words))
    return out


HERO = ("hero", "intro", "top", "0")
MAX_ORDER_NOTES = 5


def _one_section(part: str, heads: list[str]) -> int | None:
    """One section reference as a position: 0 = above the first H2 (hero), n = the n-th H2 (1-based). None if there is none."""
    s = part.strip().strip("`").strip()
    if not s:
        return None
    if s.lower() in HERO:
        return 0
    m = re.fullmatch(r"(?:section\s*)?#?(\d+)", s, re.I)
    if m:
        n = int(m.group(1))
        return n if 1 <= n <= len(heads) else None
    low = s.lower()
    for i, h in enumerate(heads):
        if low in h.lower() or (len(h) > 3 and h.lower() in low):
            return i + 1
    return None


def section_positions(cell: str, heads: list[str]) -> list[int]:
    """Every section a Section cell lists ('hero, 3', '2 + 5'); a heading that holds a comma is tried whole first."""
    whole = _one_section(cell, heads)
    if whole is not None and not re.fullmatch(r"[\d\s,;+&]+", cell.strip()):
        return [whole]
    found = [_one_section(p, heads) for p in re.split(r"[,;+&]|\band\b", cell, flags=re.I)]
    return [n for n in found if n is not None]
