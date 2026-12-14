"""Rule 162, the text of a locale copy (#131): two copies in the same language (en-US and en-CA, not fr-CA) that are word for word
the same page are folded by Google into one, even when every tag is right. This module holds the reading and the numbers for
`intl.own-text` (gatelib/c_intl.py): the main text of a page as blocks (header, nav, footer and forms left out, the same way
words.own-copy reads it), how much of one copy's 7-word runs the other has, the few lines that differ, and the head tags
(title, meta description, H1) that two copies share.

growth.json market.own_text: {warn: 0.90, fail: 0.97, min_words: 60, shingle: 7,
                              ok: [{path: "/legal/terms/", reason: "..."}]}
`ok` names a page (any copy's path, or its primary-locale path) that truly reads the same everywhere; each entry needs a reason."""
from __future__ import annotations

import re

import paths
from techseo.dom import find, find_all

from . import domx, mainwalk
from .c_owncopy import _drop

DEFAULTS = {"warn": 0.90, "fail": 0.97, "min_words": 60, "shingle": 7}
QUOTE_LINES = 3


def settings(cfg) -> dict:
    raw = ((cfg or {}).get("market") or {}).get("own_text") or {}
    out = dict(DEFAULTS)
    for k in DEFAULTS:
        try:
            if k in raw and not isinstance(raw[k], bool):
                out[k] = type(DEFAULTS[k])(raw[k])
        except (TypeError, ValueError):
            pass
    out["fail"] = max(out["fail"], out["warn"])
    return out


def exceptions(cfg, *page_paths) -> tuple[list, list]:
    """(reasons that excuse this page, problems with the list). An entry names a path; it counts when it is one of `page_paths`
    (the page's own path or its primary-locale path, any slash form). An entry with no reason is a problem, never an excuse."""
    mine = {paths.normalize(p) for p in page_paths if p}
    why, bad = [], []
    for e in ((((cfg or {}).get("market") or {}).get("own_text") or {}).get("ok") or []):
        if isinstance(e, dict) and paths.normalize(str(e.get("path") or "")) in mine and e.get("path"):
            if str(e.get("reason") or "").strip():
                why.append(str(e["reason"]).strip())
            else:
                bad.append(f"market.own_text.ok entry for {e['path']} has no reason")
    return why, bad


def blocks(root) -> list[str]:
    """The text of <main>, one string per block, in reading order. Chrome outside <main>, forms, buttons, dialogs, drawn examples,
    hidden parts and client quotes are not read."""
    if find(root, "main") is None:
        return []
    return [t for _fold, t in mainwalk.units_of(root, _drop)]


def _words(s):
    return re.findall(r"[a-z0-9]+", s.lower())


def _grams(w, k):
    return {" ".join(w[i:i + k]) for i in range(len(w) - k + 1)}


def compare(mine: list[str], theirs: list[str], k: int = 7) -> dict:
    """{"share": the smaller of (my runs the other has) and (the other's runs I have), 0..1, so a copy that only adds its own sections
    to the other's text is not "the same page"; "words": (mine, theirs),
    "mine_only": [blocks of mine the other copy lacks], "theirs_only": [blocks of the other copy mine lacks]}."""
    mw = [_words(b) for b in mine]
    tw = [_words(b) for b in theirs]
    a = set().union(*[_grams(w, k) for w in mw]) if mw else set()
    b = set().union(*[_grams(w, k) for w in tw]) if tw else set()
    both = len(a & b)
    share = min(both / len(a) if a else 0.0, both / len(b) if b else 0.0)

    def only(blocks_, words_, other_grams, other_blocks):
        seen = {" ".join(w) for w in other_blocks}
        out = []
        for text, w in zip(blocks_, words_):
            if not w:
                continue
            g = _grams(w, k)
            differs = (len(g & other_grams) / len(g) < 0.5) if g else (" ".join(w) not in seen)
            if differs:
                out.append(text)
        return out
    return {"share": share, "words": (sum(map(len, mw)), sum(map(len, tw))),
            "mine_only": only(mine, mw, b, tw), "theirs_only": only(theirs, tw, a, mw)}


def head_facts(root) -> dict:
    """{"title", "description", "h1"} as plain lower-case text (empty when absent): what two copies must not share."""
    def n(s):
        return re.sub(r"\s+", " ", s or "").strip().lower()
    title = domx.page_title(root)
    desc = next((m.get("content") for m in find_all(root, "meta") if m.get("name").lower() == "description"), "")
    m = domx.main(root)
    h1 = find(m, "h1") or find(root, "h1")
    return {"title": n(domx.text(title) if title is not None else ""), "description": n(desc), "h1": n(domx.text(h1) if h1 is not None else "")}
