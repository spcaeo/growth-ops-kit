"""Rule 54, the topic of a post's "Read next" targets (#83). Read next is often picked by category, and a broad category sends a
narrow guide's readers to posts that have nothing to do with it. This module finds the targets in the page and judges each one:

  1. growth.json "topic_map": {"data-migration": ["/guides/migration-timing/", "/blog/export-crm-data/", "/data-migration/*"], ...}
     lists, per topic group, the pages it holds (an exact path in any slash form, or a glob with *). A target is on topic when it
     shares a group with the page.
  2. A page that no group holds (or a project with no topic_map) is judged by keywords instead: the words of the page's H1, title,
     address and (when there is one) the core search of its BRIEF.md against the words of the target's address, link text and its
     inventory title, H1 and description. One shared word is on topic. This is loose on purpose: it only catches the clear misses.

growth.json "read_next": {"cross_slots": 1} is how many targets of another topic a post may show (rule 54 gives a story of another
group one slot, so topics stay linked); more than that is a WARN."""
from __future__ import annotations

import fnmatch
import json
import re

import paths
from techseo.dom import find_all

from . import domx

SMALL = set("""a an and are as at be by can do does for from how i if in into is it its of on or our so than that the their then these this
to up us vs was we what when where which who why will with without you your yours""".split())
GENERIC = set("""guide guides blog post posts article articles best top new tips tip tool tools free complete ultimate simple easy faq faqs
review reviews compare comparison versus about help learn read next more related list checklist examples example template templates
2024 2025 2026 2027""".split())
MAX_TARGETS = 12


def settings(cfg) -> dict:
    r = (cfg or {}).get("read_next") or {}
    try:
        slots = max(0, int(r.get("cross_slots", 1)))
    except (TypeError, ValueError):
        slots = 1
    return {"cross_slots": slots}


def stems(text: str) -> set[str]:
    """The meaningful words of a text, each cut to its first 5 letters so migrate, migration and migrating are one."""
    out = set()
    for w in re.findall(r"[^\W_]+", str(text).lower()):
        if w in SMALL or w in GENERIC or w.isdigit() or len(w) < 3:
            continue
        if len(w) > 4 and w.endswith("s") and not w.endswith("ss"):
            w = w[:-1]
        out.add(w[:5])
    return out


def _glob_match(pattern: str, path: str) -> bool:
    pat = paths.normalize(pattern.replace("*", "\0")).replace("\0", "*")
    return fnmatch.fnmatchcase(paths.normalize(path), pat)


def groups_of(cfg, path: str) -> list[str]:
    """The topic groups of growth.json topic_map that hold this page."""
    tm = (cfg or {}).get("topic_map")
    if not isinstance(tm, dict):
        return []
    return sorted(g for g, members in tm.items() if isinstance(members, list) and not str(g).startswith("_")
                  and any(isinstance(m, str) and _glob_match(m, path) for m in members))


def brief_words(ctx) -> set[str]:
    """The core search of the page's BRIEF.md as stems, from the usual folders; empty when there is no brief."""
    key = getattr(ctx, "key", "") or ""
    if not key:
        return set()
    try:
        import research_depth as rd
    except ImportError:
        return set()
    for rel in (f"research/{key}/BRIEF.md", f"{key}/BRIEF.md", f"research/pages/{key}/BRIEF.md"):
        f = ctx.project / rel
        try:
            core = rd.core_search(f.read_text(errors="replace"))
        except OSError:
            continue
        if core:
            return stems(" ".join(rd.core_variants(core)))
    return set()


def page_words(ctx) -> set[str]:
    root = ctx.root()
    h1 = next(iter(find_all(domx.main(root), "h1")), None)
    title = domx.page_title(root)
    slug = (ctx.need_path() or "").strip("/").split("/")[-1].replace("-", " ")
    return (stems(domx.text(h1) if h1 is not None else "") | stems(domx.text(title) if title is not None else "")
            | stems(slug) | brief_words(ctx))


def _after_heading(h):
    """The elements after a heading, up to the next heading of the same or a higher level, with the heading's own parent kept."""
    level = int(h.tag[1]) if len(h.tag) == 2 and h.tag[0] == "h" and h.tag[1].isdigit() else 6
    out, seen = [], False
    for c in h.parent.children if h.parent is not None else []:
        if c is h:
            seen = True
            continue
        if not seen or isinstance(c, str):
            continue
        if len(c.tag) == 2 and c.tag[0] == "h" and c.tag[1].isdigit() and int(c.tag[1]) <= level:
            break
        out.append(c)
    return out


def targets(ctx, boxes=None) -> list[tuple[str, str]]:
    """[(site path, link text)] of the internal links inside the page's Read next section(s), without the page itself, in order."""
    root = ctx.root()
    me = paths.normalize(ctx.need_path())
    nodes = list(boxes or [])
    if not nodes:
        for h in find_all(domx.main(root), "h2") + find_all(domx.main(root), "h3"):
            if re.search(r"(?i)^(read next|related)", domx.text(h)):
                nodes += _after_heading(h)
    seen, out = set(), []
    for n in nodes:
        for a in ([n] if n.tag == "a" else []) + find_all(n, "a"):
            p = ctx.internal_path(a.get("href"))
            if not p:
                continue
            k = paths.normalize(p)
            if k == me or k in seen:
                continue
            seen.add(k)
            out.append((k, domx.text(a).strip()))
    return out[:MAX_TARGETS]


def inventory_text(ctx) -> dict:
    """{normalised path: 'title h1 description'} from inventory/inventory.json, {} when there is none."""
    try:
        rows = json.loads((ctx.project / "inventory" / "inventory.json").read_text()).get("pages", [])
    except (OSError, ValueError, AttributeError):
        return {}
    return {paths.normalize(r.get("path", "")): " ".join(str(r.get(k) or "") for k in ("title", "h1", "meta_description")) for r in rows if r.get("path")}


def judge(ctx, found: list[tuple[str, str]]) -> tuple[list[str], str]:
    """(the off-topic targets, each as a plain phrase, how topics were read: "topic_map" or "keywords")."""
    me = paths.normalize(ctx.need_path())
    mine = groups_of(ctx.cfg, me)
    off = []
    if mine:
        for p, text in found:
            theirs = groups_of(ctx.cfg, p)
            if not set(theirs) & set(mine):
                off.append(f"{p} (" + (f"topic {', '.join(theirs)}" if theirs else "in no topic group") + f", not {', '.join(mine)})")
        return off, "topic_map"
    want = page_words(ctx)
    inv = inventory_text(ctx)
    if not want:
        return [], "keywords"
    for p, text in found:
        have = stems(p.strip("/").replace("-", " ").replace("/", " ")) | stems(text) | stems(inv.get(p, ""))
        if have and not want & have:
            off.append(f"{p} (about {', '.join(sorted(have)[:4])}; none of the page's keywords {', '.join(sorted(want)[:4])})")
    return off, "keywords"
