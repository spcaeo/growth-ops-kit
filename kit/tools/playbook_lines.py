"""The steps of a playbook, as one-line task steps (library; used by growth page and growth tasks add --playbook).

A playbook file may mark the exact list it wants copied into a task:

    <!-- growth-steps -->
    1. First step
    2. Second step
    <!-- /growth-steps -->

Without the marker the older rule applies: the numbered lines (or bullets) of "## Part 2." or of the first "##" section.
"""
from __future__ import annotations

import re

MARK = re.compile(r"(?s)<!--\s*growth-steps\s*-->(.*?)<!--\s*/growth-steps\s*-->")


def _clean(line: str) -> str:
    return re.sub(r"\s+", " ", line.replace("**", "")).strip()


def lines(name: str) -> list[str]:
    from config import BOOK
    pb = BOOK / "playbooks" / f"{name.removesuffix('.md')}.md"
    if not pb.is_file():
        return []
    text = pb.read_text()
    marked = MARK.search(text)
    if marked:
        return [_clean(l) for l in marked.group(1).splitlines() if re.match(r"^\s*(\d+[a-z]?\.|-) ", l)]
    m = re.search(r"(?ms)^## Part 2\..*?(?=^---|\Z)", text) or re.search(r"(?ms)^## .*?(?=^---|\Z)", text)
    body = [l.replace("**", "") for l in (m.group(0) if m else text).splitlines()]
    numbered = [_clean(l) for l in body if re.match(r"^\s*\d+[a-z]?\. ", l)]
    return (numbered or [_clean(l) for l in body if re.match(r"^\s*- ", l)])[:40]
