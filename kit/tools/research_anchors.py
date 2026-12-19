"""The anchor text of a page draft (kit 3.9.0; issue 140). Library plus `growth research anchors <page folder>` and
`growth research anchors --cluster <folder> <folder> ...`; no network. `growth research reader` runs the single-page form too.

It reads the internal links of page-draft.md after its H1: a path (/services/x) and a full address on the project's own site (growth.json site_url, or the
host of the draft's own address). Outside links, in-page #links, the Sources and Keep-reading sections and the Page details table are not read. For each link it
prints the line, the anchor, the target and the anchor's type (exact, long-tail, partial, contextual: defined in anchor_text.py), then the findings:

  problem   a known generic phrase ("click here", "step by step", "this page", "read more"); "our guide covers ..." wording that holds the link or points at it;
            the same words going to two different pages
  warning   a pattern fragment ("support your app", a clause that stops on a small word) unless the page's title or address says it; no word shared with the target's title or H1; an anchor that promises a kind of page or a name the target is not; (cluster) the same words to
            the same target on several pages
  note      a one-word anchor; a target whose title is not known offline ("target not known, check by reading")

Where the target's title comes from, offline and in this order: the other drafts of the cluster (the Page details table: Address, Title (H1), SEO title, and the
BRIEF's core search), inventory/inventory.json, the link graph database (inventory/link-graph.db), then the words of the address. Never guessed: with only the
address, the target is marked as known by its address only.
Navigation, breadcrumb and call-to-action links (a bold or arrowed line that is only a link, or "Book a call") are not counted as repeats and not read for fragments.
"""
from __future__ import annotations

import json
import re
import sqlite3
import sys
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlsplit

import anchor_text as A
import paths
import research_text as T

REF_DEF = re.compile(r"(?m)^ {0,3}\[([^\]]+)\]:[ \t]*<?(\S+?)>?(?:[ \t]+.*)?$")
REF_LINK = re.compile(r"(?<!!)\[([^\]]+)\]\[([^\]]*)\]")
SHORT_LINK = re.compile(r"(?<![!\]\\])\[([^\]\[]+)\](?![\[(:])")
HTML_LINK = re.compile(r"""<a\b[^>]*?\shref\s*=\s*(?:"([^"]*)"|'([^']*)')[^>]*>(.*?)</a>""", re.I | re.S)
_LANGS = "en|fr|de|es|it|pt|nl|ja|ko|zh|ru|ar|hi|tr|pl|sv|da|no|fi|cs|id|th|vi|he|uk|el|ro|hu"
_LANDS = "us|ca|gb|uk|ie|au|nz|za|in|sg|ph|hk|mt|ng|ke|fr|be|ch|lu|de|at|li|es|mx|ar|co|cl|pe|uy|ve|ec|it|pt|br|nl|jp|kr|cn|tw|mo|ru|by|kz|eg|sa|ae|ma|il|tr|pl|se|fi|no|dk|cz|id|th|vn|ua|gr|cy|ro|md|hu"
# a language folder is a real language code, alone (/de) or with its country (/en-us, /pt-br, /es-419) or script (/zh-hans): "/ai-chat", "/ui-kit" and "/de-ux" are pages
LOCALE = re.compile(r"^/(?:(?:" + _LANGS + r")-(?:" + _LANDS + r"|hans|hant|\d{3})|(?:" + _LANGS + r"))(?=/|$)", re.I)
ASSET = re.compile(r"\.(png|jpe?g|gif|svg|webp|avif|ico|css|js|json|xml|pdf|zip|mp4|webm|mp3|txt|csv)$", re.I)
SEP_ONLY = re.compile(r"^[\s>›»/|→·•*_-]*$")


@dataclass
class Link:
    page: str                   # the page folder's name
    line: int
    anchor: str
    href: str
    path: str                   # the target's normalised path
    sentence: str
    role: str                   # body | cta | nav
    at_start: bool = False


@dataclass
class Item:
    level: str                  # problem | warning | note
    page: str
    line: int
    text: str


@dataclass
class Report:
    links: list = field(default_factory=list)       # [(Link, type, Target)]
    items: list = field(default_factory=list)

    def level(self, lv: str) -> list[Item]:
        return [i for i in self.items if i.level == lv]


# ---- the draft's internal links ---------------------------------------------------------------------------------------------
def own_hosts(cfg: dict | None, folder) -> set[str]:
    """Hosts that are the project's own site: growth.json site_url, and the host in the draft's own Address row."""
    hosts = set()
    urls = [str((cfg or {}).get("site_url") or "")]
    try:
        import research_growth as G
        urls.append(G.page_address(folder))
    except Exception:  # noqa: BLE001
        pass
    for u in urls:
        if "://" in u:
            h = urlsplit(u).netloc.lower().removeprefix("www.")
            if h:
                hosts.add(h)
    return hosts


def internal_path(href: str, hosts: set[str]) -> str | None:
    """The normalised path of a link to this site, or None (outside link, in-page #link, mail, phone, a file)."""
    h = (href or "").strip().strip("<>")
    if not h or h.startswith(("#", "mailto:", "tel:", "sms:", "javascript:")):
        return None
    if "://" in h or h.startswith("//"):
        u = urlsplit(h if "://" in h else "https:" + h)
        if u.netloc.lower().removeprefix("www.") not in hosts:
            return None
        h = u.path or "/"
    if not h.startswith("/"):
        return None
    if ASSET.search(h.split("?", 1)[0].split("#", 1)[0]):
        return None
    return paths.normalize(h)


def page_key(path: str, cfg: dict | None = None) -> str:
    """A path without its language prefix: /en-us/pricing and /en-ca/pricing are one page for "the same words go to two pages". The folders listed in
    growth.json market.locales decide when there are any (locales.py, the one place that knows them); else a real language code does (LOCALE)."""
    if cfg:
        import locales
        try:
            locs = locales.from_cfg(cfg)
        except locales.LocaleError:
            locs = []
        if len(locs) >= 2:
            return paths.normalize(locales.locale_of_path(locs, path)[1])
    return LOCALE.sub("", path, count=1) or "/"


def _finds(line: str, defs: dict[str, str]) -> list[tuple[str, str, str]]:
    """[(raw markup, anchor markup, href)] of every link on a line: [text](href), [text][ref] with its definition, and <a href>."""
    out = [(m.group(0), m.group(1), m.group(2)) for m in T.LINK_RE.finditer(line) if not (m.start() and line[m.start() - 1] == "!")]
    for m in REF_LINK.finditer(line):
        url = defs.get((m.group(2) or m.group(1)).strip().lower())
        if url:
            out.append((m.group(0), m.group(1), url))
    for m in SHORT_LINK.finditer(line):                                        # [text] with a definition "[text]: /url" and nothing after it
        url = defs.get(m.group(1).strip().lower())
        if url:
            out.append((m.group(0), m.group(1), url))
    out += [(m.group(0), re.sub(r"<[^>]+>", "", m.group(3)), m.group(1) or m.group(2)) for m in HTML_LINK.finditer(line)]
    return out


def _is_cta(line_text: str, raw: str, anchor: str) -> bool:
    if A.is_cta(anchor):
        return True
    rest = line_text.replace(raw, "", 1)
    bare = re.sub(r"[*_`>→›»\s]|&rarr;", "", rest)
    return not bare and not T.LIST_RE.match(line_text) and not line_text.lstrip().startswith("|")      # a line that is only a link is a button


def draft_links(folder, hosts: set[str], label: str = "") -> list[Link]:
    """The internal links in the body of <folder>/page-draft.md, with their line, sentence and role."""
    folder = Path(folder)
    text = (folder / "page-draft.md").read_text(errors="replace")
    lines = T.body_lines(text)
    defs = {m.group(1).strip().lower(): m.group(2) for m in REF_DEF.finditer(text)}
    para_text: dict[tuple, str] = {}                                # a paragraph, a table, or ONE list item with the lines that wrap under it
    unit: dict[int, tuple] = {}
    item = (None, 0)
    for x in lines:
        if x.kind in ("prose", "list", "table"):
            if x.kind == "list":
                item = (x.para, x.n)
            unit[x.n] = key = (x.para, item[1] if item[0] == x.para else 0)
            para_text[key] = (para_text.get(key, "") + " " + x.text.strip()).strip()
    out = []
    for x in lines:
        if x.kind not in ("prose", "list", "table", "h2", "h3") or T.SECTION_LINKS.match(x.title or ""):
            continue
        if x.head and x.kind == "table":
            continue
        found = _finds(x.text, defs)
        if not found:
            continue
        stripped = x.text
        for raw, _, _ in found:
            stripped = stripped.replace(raw, "", 1)
        navline = len(found) >= 2 and bool(SEP_ONLY.match(stripped))
        for raw, inner, href in found:
            path = internal_path(href, hosts)
            if path is None:
                continue
            anchor = T.strip_md(inner).strip()
            role = "nav" if navline else "cta" if _is_cta(x.text, raw, anchor) else "body"
            ptxt = para_text.get(unit.get(x.n), x.text)
            sent = next((s for s in T.sentences(ptxt) if raw in s), x.text)
            lead = re.sub(r"^[\s>#*_`\-+\d.)|]+", "", sent)
            out.append(Link(label or folder.name, x.n, anchor, href, path, sent, role, lead.startswith(raw)))
    # an <a href> tag broken over two lines of one paragraph: no single line holds it, the joined paragraph does
    first_line: dict[tuple, int] = {}
    for x in lines:
        if x.kind in ("prose", "list") and not T.SECTION_LINKS.match(x.title or ""):
            first_line.setdefault(unit[x.n], x.n)
    for para, ptxt in para_text.items():
        if para not in first_line or "<a" not in ptxt:
            continue
        for m in HTML_LINK.finditer(ptxt):
            if any(m.group(0) in x.text for x in lines if unit.get(x.n) == para):
                continue
            href = m.group(1) or m.group(2)
            path = internal_path(href, hosts)
            if path is None:
                continue
            anchor = re.sub(r"\s+", " ", T.strip_md(re.sub(r"<[^>]+>", "", m.group(3)))).strip()
            sent = next((s for s in T.sentences(ptxt) if m.group(0) in s), ptxt)
            out.append(Link(label or folder.name, first_line[para], anchor, href, path, sent, "cta" if A.is_cta(anchor) else "body", False))
    return out


# ---- what the targets are called, offline -----------------------------------------------------------------------------------
def folder_target(folder) -> A.Target | None:
    """A draft folder as a link target: its Page details address, title (H1), SEO title and the BRIEF's core search; None when it has no address."""
    folder = Path(folder)
    draft = folder / "page-draft.md"
    if not draft.is_file():
        return None
    import research_depth as D
    import research_growth as G
    text = draft.read_text(errors="replace")
    addr = G.page_address(folder)
    if not addr:
        return None
    d = D.draft_details(text)
    h1 = re.search(r"(?m)^#\s+(?!page details\b)(\S.*)$", text, re.I)
    core = ""
    if (folder / "BRIEF.md").is_file():
        core = D.core_search((folder / "BRIEF.md").read_text(errors="replace"))
    clean = lambda s: T.strip_md(s or "").strip()      # noqa: E731
    return A.Target(path=paths.normalize(addr), title=clean(d.get("seo") or d.get("title")), h1=clean(h1.group(1) if h1 else d.get("title")), core=clean(core),
                    source="cluster draft", extra=[clean(d.get("title"))] if d.get("title") else [])


class Targets:
    """Finds a link target's title and H1 without the network: sibling drafts, inventory.json, the link graph database, the address."""

    def __init__(self, folders, project: Path | None):
        self.drafts: dict[str, A.Target] = {}
        seen = set()
        for f in folders:
            f = Path(f).resolve()
            for g in [f] + [p for p in sorted(f.parent.iterdir())[:80] if p.is_dir()]:
                if g in seen or not (g / "page-draft.md").is_file():
                    continue
                seen.add(g)
                t = folder_target(g)
                if t and t.path not in self.drafts:
                    self.drafts[t.path] = t
        self.inventory: dict[str, tuple[str, str]] = {}
        self.graph: dict[str, tuple[str, str]] = {}
        if project:
            try:
                for r in json.loads((project / "inventory" / "inventory.json").read_text()).get("pages") or []:
                    if isinstance(r, dict) and r.get("path") and (r.get("title") or r.get("h1")):
                        self.inventory[paths.normalize(r["path"])] = (str(r.get("title") or ""), str(r.get("h1") or ""))
            except (OSError, ValueError, AttributeError):
                pass
            db = project / "inventory" / "link-graph.db"
            if db.is_file():
                try:
                    c = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=5)
                    for url, title, h1 in c.execute("select url, title, h1 from pages where title is not null or h1 is not null"):
                        self.graph[paths.normalize(url)] = (title or "", h1 or "")
                    c.close()
                except sqlite3.Error:
                    self.graph = {}

    def get(self, path: str) -> A.Target:
        if path in self.drafts:
            return self.drafts[path]
        for src, store in (("inventory", self.inventory), ("link graph", self.graph)):
            if path in store:
                t, h = store[path]
                return A.Target(path=path, title=t, h1=h, source=src)
        return A.Target(path=path, source="address")

    @staticmethod
    def titled(t: A.Target) -> bool:
        return t.known


# ---- the checks ------------------------------------------------------------------------------------------------------------
def analyse(folders, cfg: dict | None = None, project: Path | None = None, cluster: bool = False) -> Report:
    """Every link of every folder's draft, with its type and findings; `cluster` adds the checks that need several pages."""
    folders = list(dict.fromkeys(Path(f).resolve() for f in folders if (Path(f) / "page-draft.md").is_file()))
    rep = Report()
    if not folders:
        return rep
    targets = Targets(folders, project)
    labels = _labels(folders)
    ignore = [w for k in ("product", "name") for w in A.words(str((cfg or {}).get(k) or ""))]
    per_page = {}
    for f in folders:
        hosts = own_hosts(cfg, f)
        own = targets.drafts.get(paths.normalize(_addr(f)), None) if _addr(f) else None
        per_page[labels[f]] = [l for l in draft_links(f, hosts, labels[f]) if not own or l.path != own.path]
    unknown: dict[str, list] = {}
    said: dict[tuple, Item] = {}
    for name, links in per_page.items():
        for l in links:
            t = targets.get(l.path)
            typ = A.anchor_type(l.anchor, t) if l.role == "body" else l.role     # "unknown" when only the address is known
            rep.links.append((l, typ, t))
            if l.role != "body":
                continue
            if not targets.titled(t):
                unknown.setdefault(name, []).append(l)
            for f in A.check_anchor(l.anchor, t, l.sentence, l.at_start, ignore):
                if f.code == "one-word":
                    continue                                    # gathered below, one note per page
                item = Item(f.level, name, l.line, (f"the sentence of the link '{l.anchor}': " if f.code == "narration" else _where(l)) + f.message)
                if f.code == "narration":                       # the wording is the sentence's: said once, at its worst level, however many links it holds
                    first = said.setdefault((name, l.sentence), item)
                    if first is not item:
                        if f.level == "problem" and first.level != "problem":
                            first.level, first.line, first.text = item.level, item.line, item.text
                        continue
                rep.items.append(item)
    for name, links in per_page.items():
        ones = [l for l in links if l.role == "body" and len(A.words(l.anchor)) == 1 and not A.fragment_reason(l.anchor, targets.get(l.path))]
        if ones:
            rep.items.append(Item("note", name, ones[0].line, "one-word anchors: " + "; ".join(f"line {l.line} '{l.anchor}'" for l in ones[:6])
                                  + ". Fine when the word is the page's own name or topic; if it shares nothing with the page, a warning says so."))
        if name in unknown:
            ls = unknown[name]
            rep.items.append(Item("note", name, ls[0].line, "target not known, check by reading: " + "; ".join(f"line {l.line} '{l.anchor}' -> {l.path}" for l in ls[:6])
                                  + f"{' ...' if len(ls) > 6 else ''}. Their titles are in no sibling draft, inventory.json or link graph here, so only fragments and wording were checked."))
    rep.items += _same_anchor_checks(per_page, cluster, cfg)
    rep.items.sort(key=lambda i: ({"problem": 0, "warning": 1, "note": 2}[i.level], i.page, i.line))
    return rep


def _labels(folders) -> dict:
    """A short name for each folder: its own name, or with as many parent names in front as it takes to tell two apart."""
    out = {}
    for depth in range(1, 8):
        out = {f: "/".join(f.parts[-depth:]) for f in folders}
        if len(set(out.values())) == len(folders):
            return out
    return {f: str(f) for f in folders}


def _addr(folder) -> str:
    import research_growth as G
    return G.page_address(folder)


def _where(l: Link) -> str:
    return f"anchor '{l.anchor}' -> {l.path}: "


def _same_anchor_checks(per_page: dict[str, list[Link]], cluster: bool, cfg: dict | None = None) -> list[Item]:
    """The same words to two pages (rule 90, a problem), and, across a cluster, the same words to the same page on more than one page (rule 89, a warning)."""
    out = []
    by_key: dict[str, list[Link]] = {}
    for links in per_page.values():
        for l in links:
            if l.role == "body" and A.words(l.anchor):
                by_key.setdefault(A.repeat_key(l.anchor), []).append(l)
    multi = len(per_page) > 1
    for key, ls in by_key.items():
        targets = sorted({page_key(l.path, cfg) for l in ls})
        if len(targets) > 1:
            first = ls[0]
            where = ", ".join(f"{('%s ' % l.page) if multi else ''}line {l.line} -> {l.path}" for l in ls[:8])
            out.append(Item("problem", first.page, first.line, f"the same words '{first.anchor}' go to {len(targets)} different pages ({where}). Rule 90: one set of words, one page. "
                            "Fix: keep the words on the page they name best and link the others by their own words."))
            continue
        pages = sorted({l.page for l in ls})
        if cluster and len(pages) > 1:
            first = ls[0]
            where = "; ".join(f"{l.page} line {l.line}" for l in ls)
            out.append(Item("warning", first.page, first.line, f"the anchor '{first.anchor}' goes to {targets[0]} on {len(pages)} pages, {len(ls)} times ({where}). Rule 89: vary the words for one page. "
                            "Fix: keep the exact words on the page where it fits best and give each other page a different part of the target's own words: a partial, a long-tail or a contextual phrase."))
    return out


# ---- the report --------------------------------------------------------------------------------------------------------------
TYPES = ("exact", "partial", "contextual", "long-tail")


def summary_line(rep: Report) -> str:
    body = [typ for l, typ, _ in rep.links if l.role == "body"]
    if not rep.links:
        return "anchors: no internal links in the draft"
    parts = [f"{t} {body.count(t)}" for t in TYPES if body.count(t)] + ([f"target not known {body.count('unknown')}"] if body.count("unknown") else [])
    other = len(rep.links) - len(body)
    if other:
        parts.append(f"{other} button or menu link{'s' if other != 1 else ''} not counted")
    p, w, n = (len(rep.level(x)) for x in ("problem", "warning", "note"))
    return (f"anchors: {len(body)} internal link{'s' if len(body) != 1 else ''}" + (f" ({', '.join(parts)})" if parts else "")
            + f"; {p} problem{'s' if p != 1 else ''}, {w} warning{'s' if w != 1 else ''}, {n} note{'s' if n != 1 else ''}")


def format_item(i: Item, multi: bool) -> str:
    return f"{i.level}: {(i.page + ': ') if multi else ''}line {i.line}: {i.text}"


def reader_extra(folder, cfg=None) -> tuple[list[str], list[str], list[str], str]:
    """(problems, warnings, notes, summary line) for `growth research reader`: the one draft's anchors; ([], [], [], "") when there is no draft."""
    folder = Path(folder)
    if not (folder / "page-draft.md").is_file():
        return [], [], [], ""
    rep = analyse([folder], cfg, _project(folder))
    fmt = lambda lv: [format_item(i, False).split(": ", 1)[1] for i in rep.level(lv)]      # noqa: E731
    line = summary_line(rep)
    return fmt("problem"), fmt("warning"), fmt("note"), line


def _project(folder) -> Path | None:
    try:
        import config
        return config.find_project(Path(folder))
    except SystemExit:
        return None


def _cfg(folder) -> dict | None:
    try:
        import research_growth as G
        return G.project_cfg(folder)
    except Exception:  # noqa: BLE001
        return None


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else list(argv)
    cluster = "--cluster" in argv
    dirs = [a for a in argv if not a.startswith("--")]
    if not dirs or not all(Path(d).is_dir() for d in dirs) or (not cluster and len(dirs) != 1):
        print("usage: growth research anchors <page folder>\n       growth research anchors --cluster <page folder> <page folder> ...", file=sys.stderr)
        return 2
    missing = [d for d in dirs if not (Path(d) / "page-draft.md").is_file()]
    if missing:
        print("no page-draft.md in " + ", ".join(missing))
        return 2
    rep = analyse(dirs, _cfg(dirs[0]), _project(dirs[0]), cluster)
    multi = len(dirs) > 1
    for l, typ, t in rep.links:
        who = f"{l.page} " if multi else ""
        known = f"{t.label()} ({t.source})" if t.known else "title not known"
        print(f"{who}line {l.line:<4} {typ:<10} \"{l.anchor}\" -> {l.path}   [{known}]")
    for i in rep.items:
        print(format_item(i, multi))
    print(summary_line(rep))
    return 1 if rep.level("problem") else 0


if __name__ == "__main__":
    sys.exit(main())
