"""Rule 157 on the served page, for every stack (2.5.0): no two sibling pages share a hero picture or a hero animation.
hero.unique used to read a Next.js component tree only, so on any other stack it printed SKIP and 128 pages of one site
shipped with 14 hero designs between them. This version reads the first screen of the page and of its siblings (the
same cluster and depth, from inventory/inventory.json) on the same preview server."""
from __future__ import annotations

import hashlib
import json
import re
import urllib.error
import urllib.request
from urllib.parse import urlsplit

import paths  # noqa: E402  kit/tools/paths.py

from techseo.dom import parse

from . import domx
from .core import Skip, check

ANIM = re.compile(r"(?i)(^|[-_])(anim\w*|draw\w*|reveal\w*|count\w*|assemble\w*|stagger\w*|pulse\w*|typewriter|morph\w*|float\w*|orbit\w*|slide\w*|zoom\w*)($|[-_])")
MAX_SIBLINGS = 60


def hero_print(html):
    """{"pictures": set of drawing ids / inline-svg shapes, "motion": set of animation markers, "kind": data-hero} of the
    page's first screen, or None when it has no first section."""
    root = parse(html)
    h = domx.first_section(root)
    if h is None:
        return None
    pics, motion = set(), set()
    for n in h.iter():
        if not n.tag:
            continue
        in_button = any(a.tag in ("a", "button") and (domx.has_cls(a, r"(.*[-_])?(btn|button|book-cta|cta)([-_].*)?")) for a in n.ancestors())
        if in_button:
            continue                    # a button's own arrow or icon is not the hero's picture or motion (2.7.2)
        if n.tag == "use":
            ref = n.get("href") or n.get("xlink:href") or ""
            if "#" in ref:
                pics.add("use:" + ref.split("#", 1)[1])
        elif n.tag == "svg":
            shapes = "".join((c.get("d") or "") + (c.get("points") or "") for c in n.iter() if c.tag in ("path", "polygon", "polyline"))
            if len(shapes) > 40:
                pics.add("svg:" + hashlib.sha1(shapes.encode()).hexdigest()[:12])
        elif n.tag == "img" and n.get("src"):
            pics.add("img:" + n.get("src").split("?")[0].rsplit("/", 1)[-1])
        for c in domx.classes(n):
            if ANIM.search(c):
                motion.add(c)
        for k, v in n.attrs.items():
            if k in ("data-anim", "data-animation", "data-motion") and v:
                motion.add(f"{k}={v}")
    tool = any(n.tag in ("input", "select", "textarea", "output") or "data-tool" in n.attrs for n in h.iter() if n.tag)
    return {"pictures": pics, "motion": motion, "kind": h.get("data-hero") or "", "design": design(h), "tool": tool}


def design(h):
    """The hero's composition, not its words or its drawing's id: the tag and class tree four levels down (class names
    with digits or the page's own words dropped) plus the shape list of each drawing (how many lines, boxes, curves).
    Two heroes with the same design look the same to a reader even when each drawing shows a different object."""
    def sig(n, d):
        cls = ".".join(sorted(c for c in domx.classes(n) if not re.search(r"\d", c) and len(c) < 24))
        if n.tag == "svg":
            kinds = [c.tag for c in n.iter() if c.tag in ("path", "rect", "circle", "ellipse", "line", "polyline", "polygon", "use", "text")]
            return "svg[" + ",".join(f"{k}{kinds.count(k)}" for k in sorted(set(kinds))) + "]"
        kids = [c for c in n.elements() if c.tag not in ("script", "style", "template")]
        return n.tag + ("." + cls if cls else "") + ("(" + ",".join(sig(c, d - 1) for c in kids[:8]) + ")" if d and kids else "")
    return hashlib.sha1(sig(h, 4).encode()).hexdigest()[:12]


def inventory_spellings(ctx) -> dict:
    """{normalised path: the path as the inventory and growth.json new_pages spell it} (the site's own slash form)."""
    try:
        inv = json.loads((ctx.project / "inventory" / "inventory.json").read_text()).get("pages", [])
    except (OSError, ValueError):
        return {}
    return {paths.normalize(p): p for p in [x.get("path", "") for x in inv] + list(ctx.cfg.get("new_pages", [])) if p}


def siblings(ctx):
    """Sibling paths from the inventory (plus growth.json new_pages): the same depth and either the same first path
    segment (one cluster) or the same last segment (one kind of page across clusters, such as every hire page)."""
    try:
        inv = json.loads((ctx.project / "inventory" / "inventory.json").read_text()).get("pages", [])
    except (OSError, ValueError):
        raise Skip("no inventory to find sibling pages (growth inventory)", blocked=True)
    me = paths.normalize(ctx.need_path())
    segs = [s for s in me.split("/") if s]
    if not segs:
        return []
    out = []
    for p in [x.get("path", "") for x in inv] + list(ctx.cfg.get("new_pages", [])):
        q = paths.normalize(p)
        s = [x for x in q.split("/") if x]
        # same cluster and depth, or the same kind of page in another cluster (every ".../experts", ".../portfolio")
        if q != me and len(s) == len(segs) and (len(segs) == 1 or s[0] == segs[0] or s[-1] == segs[-1]):
            out.append(q)
    return sorted(set(out))[:MAX_SIBLINGS]


def slash_order(ctx, path) -> list[bool]:
    """Which slash forms to try for a sibling, best guess first. growth.json trailing_slash decides when it is set; else the form
    the inventory spells for that page, else the form the checked page's own address has, else what an earlier sibling taught
    (ctx.cache). The other form is always tried after a 404 (#102): a trailing-slash site answers 404 for /x."""
    cfg = ctx.cfg.get("trailing_slash")
    if cfg is not None:
        first = bool(cfg)
    elif path in (spell := inventory_spellings(ctx)):
        first = spell[path].split("?", 1)[0].split("#", 1)[0].endswith("/")
    elif "hero_slash" in ctx.cache:
        first = ctx.cache["hero_slash"]
    else:
        first = urlsplit(ctx.url).path.endswith("/")
    return [first, not first]


def fetch(ctx, path):
    """(html, note). html is None when no slash form of the page could be read; note then says why ("/x answered 404")."""
    u = urlsplit(ctx.url)
    note = ""
    for slash in slash_order(ctx, path):
        tail = "/" if slash and path != "/" else ""
        try:
            with urllib.request.urlopen(f"{u.scheme}://{u.netloc}{path}{tail}", timeout=15) as r:
                ctx.cache["hero_slash"] = slash
                return r.read().decode("utf-8", "replace"), ""
        except urllib.error.HTTPError as e:
            note = note or f"{path}{tail} answered {e.code}"
        except Exception as e:  # noqa: BLE001  (a sibling that is not built yet is not compared, but never counted as compared)
            note = note or f"{path}{tail} could not be read ({type(e).__name__})"
    return None, note


@check("hero.unique", "157", types=("money", "hub", "post"), what="no sibling page shares this page's hero design, picture or animation", needs="live")
def hero_unique(ctx):
    if not ctx.url:
        raise Skip("no preview URL to read the sibling pages from", blocked=True)
    mine = hero_print(ctx.need_html())
    if mine is None:
        ctx.fail("no first section to read the hero from", "build the first screen as the page's first <section> (rule 147)")
        return
    probs, compared, unread = [], 0, []
    sibs = siblings(ctx)
    for sib in sibs:
        html, note = fetch(ctx, sib)
        theirs = hero_print(html) if html else None
        if theirs is None:
            unread.append(note or f"{sib} has no first section to read")
            continue
        compared += 1
        if mine["design"] == theirs["design"]:
            probs.append(f"the same hero design as {sib}")
        elif mine["pictures"] and mine["pictures"] == theirs["pictures"]:
            probs.append(f"the same hero picture as {sib}")
        elif mine["motion"] and mine["motion"] == theirs["motion"] and mine["kind"] and mine["kind"] == theirs["kind"]:
            probs.append(f"the same hero animation as {sib} ({', '.join(sorted(mine['motion']))[:60]})")
    if not (mine["pictures"] or mine["motion"] or mine["tool"]):
        probs.append("the hero has no picture, tool or motion of its own")
    if sibs and not compared and not probs:
        # never an empty pass (#102): the page has siblings but not one could be read, so nothing was compared
        raise Skip(f"0 of {len(sibs)} sibling page(s) could be read to compare heroes (first: {unread[0]}); check that the preview serves "
                   "them and that growth.json trailing_slash matches the site", blocked=True)
    ctx.verdict(probs[:8] + ([f"+{len(probs) - 8} more"] if len(probs) > 8 else []),
                (f"hero picture and animation are its own among {compared} sibling page(s)" if sibs
                 else "hero picture and animation are its own (no sibling pages in the inventory to compare with)"),
                "give the page its own hero picture (drawn from its subject) and its own entrance animation; the frame may be shared (rule 157)")
