"""Article readability (rule 163, from a real project: the owner's feedback on a finished article).

"each para should not more than 50-60 words", internal links "duplicated on same page multiple times", "sections that
were covered above are duplicated in faq". Heading order is rule 84 (seo.headings). These read the served page.
"""
from __future__ import annotations
import re

from techseo.dom import find_all
from . import domx
from .core import check, short
from .c_page import faq_items, prose_links

TEXT_TYPES = ("money", "hub", "post", "core")
STOP = set("a an the and or of to for in on at by with from is are was be it its this that your you we our do does can "
           "how what why when which who vs".split())


def content_words(t):
    return {w for w in re.findall(r"[a-z0-9]+", t.lower()) if w not in STOP and len(w) > 1}


def _own(n, root):
    return not domx.in_chrome(n, root)


@check("words.paragraph-length", "163", types=TEXT_TYPES, what="no paragraph or list item of the page's own text runs past 60 words", needs="live")
def paragraph_length(ctx):
    root = ctx.root()
    m = domx.main(root)
    probs = []
    for n in find_all(m, "p") + find_all(m, "li"):
        if not _own(n, root) or any(a.tag in ("blockquote", "td", "th", "figcaption") for a in n.ancestors()):
            continue                                   # quotes and table cells are not running paragraphs
        if n.tag == "li" and find_all(n, "p"):
            continue                                   # its own <p> elements are counted instead
        w = len(domx.text(n).split())
        if w > 60:
            probs.append(f"{w} words: '{short(domx.text(n), 50)}'")
    ctx.verdict(probs, "every paragraph and list item is 60 words or fewer",
                "keep the content: split the paragraph where the idea turns into two or more short ones; keep every fact and source link, and cut nothing a reader needs (rule 163)")


@check("links.once", "163", types=("post",), what="an article links each internal page at most once from its running text", needs="live")
def links_once(ctx):
    root = ctx.root()
    seen = {}
    here = (ctx.path or "").rstrip("/") or "/"
    for a in prose_links(ctx, domx.main(root)):
        p = (ctx.internal_path(a.get("href")) or "").split("#")[0].split("?")[0].rstrip("/") or "/"
        if p == here:
            continue                                   # a jump to a section of this same page is not a repeat link
        seen[p] = seen.get(p, 0) + 1
    dup = [f"{p} linked {n} times" for p, n in sorted(seen.items()) if n > 1]
    ctx.verdict(dup, f"{len(seen)} pages linked from the text, each once",
                "keep the most useful link to each page and turn the others into plain words; keep the sentences themselves (rule 163)")


@check("faq.no-repeat", "163", types=TEXT_TYPES, what="no FAQ question repeats a section heading of the same page", needs="live")
def faq_no_repeat(ctx):
    root = ctx.root()
    box, items = faq_items(ctx, root)
    if not items:
        ctx.ok("no FAQ on this page")
        return
    in_box = {id(x) for x in box.iter()} if box is not None else set()
    m = domx.main(root)
    heads = [domx.text(h) for h in find_all(m, "h2") + find_all(m, "h3")
             if id(h) not in in_box and _own(h, root) and not any(x.tag == "summary" for x in h.ancestors())]
    if box is None:                                    # no box found: each question's own heading is in the list once
        for q, _ in items:
            if q in heads:
                heads.remove(q)
    probs = []
    for i, (q, _) in enumerate(items, 1):
        cq = content_words(q)
        for h in heads:
            ch = content_words(h)
            if cq and ch and len(cq & ch) / len(cq | ch) >= 0.5:
                probs.append(f"Q{i} '{short(q, 40)}' repeats the section '{short(h, 40)}'")
                break
    ctx.verdict(probs, f"all {len(items)} FAQ questions ask something the sections do not",
                "delete a FAQ item that a section already answers (move any new fact into that section); never just reword it (rule 163)")
