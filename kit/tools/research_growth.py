#!/usr/bin/env python3
"""A rebuild must leave the page worth more than before (issue #132): the draft is judged against the live page it replaces and
against the pages that win the search. Library, plus `growth research depth-kept <page folder>`; no network.

Why: a 9,000-word guide that ranks came back as 1,500 to 2,000 words with most headings written as questions. The kit decides from
the page's own data, never from a fixed length:
  - what the live page earns: the searches it shows for (research/<key>-record.json "search.queries", else a Search Console table in
    research/stage-2*.md) and which of its sections answer them;
  - what wins the search: the words of the top pages read in full at stage 3 (the middle half of them is the winning range);
  - what kind of page it is: a shape that is short by nature (definition, help article, local page, pricing, homepage) is judged by
    the winning range, never by the live page's length.

FAIL (problems):
  - a live section that earns searches is not in the draft. Moved, merged, split or rewritten is fine: a draft section holds it when
    its heading has most of the live heading's words or the search's words, when it holds 40% of the live section's own words (the
    words no other part of the live page uses much), or when the brief's "Moved" table (live section | draft section) sends it there.
    The page's topic words (the title's, and those in more than a third of the headings) are left out of heading matching: on a heat
    pump guide "What a heat pump costs" is not "Sizing a heat pump". A Moved row with an address (/its-page/) sends it to another page;
  - a live section that earns searches is kept in name only: its draft section(s) hold less than half of its words. A draft section
    counts only for the part that really is the live section's text, however it was found (its heading, a Moved row or its words):
    filler under the kept heading, or one line of its keywords, or text copied from another section counts for almost nothing, and
    under 15% of the section's own words is name only. A draft section gives each live section at most what it still needs and
    passes the rest on, so an honest merge of two sections under one heading keeps both. A Cuts row with a real data reason allows a shorter version, but never under a quarter of the live words, and never with a
    count the research record contradicts ('0 impressions' for a section whose searches show 1,400). A section in the grey zone
    (its text holds some but not all of the live section's own words, so a rewrite in new words cannot be told from padding) fails
    only when it is shorter than the live section; at the live section's length or more it is a warning, "check by reading";
  - the draft has more than 20% fewer words than the live page AND is under the low end of the winning range;
  - a live section left out with no data reason: the brief's "Cuts" table (section | words | reason | data) names it with a real
    data reason. A real one is a number with its unit (0 impressions in 90 days), "said again in section N" naming a real section of
    the draft, the address of the page that owns it, or a named cause (out of date, wrong, not allowed by the brand rules, the
    product no longer has it); a bare number or "see 2 above" is not. A section that earns searches is never cut.
Notes only: a draft below the live page but inside the winning range; no live copy to compare with; no winning range known; an
earning section shortened on a shape that is short by nature.
Warnings: more than half of the draft's H2s are questions (an FAQ section's own questions do not count; a help article is exempt);
a new page (no live copy) under the low end of the winning range; "check by reading": an earning section rewritten in new words that
the word count cannot match with certainty (a draft section of its own with some of its own words, at the live length or more, and
at least a quarter of the live words counted as its text). It counts as kept; a person reads it to confirm it is not padding.

The live page is read from research/old-version/ (the largest .md, .html or .txt file), else from archive/pages/<page>/*-before/page.html.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import research_depth as depth  # noqa: E402
import research_saved as saved  # noqa: E402

SHRINK = 0.20                     # a draft more than this share under the live page's words is "shorter"
MIN_IMPRESSIONS = 10              # a search counts as earned from this many impressions in the record (or any click)
MIN_CUT_WORDS = 100               # a live section under this many words that is left out is a note, not a problem
OVERLAP = 0.6                     # share of the live heading's words a draft heading has for "the same section"
KEEP_SHARE = 0.5                  # a kept earning section holds at least this share of the live section's words in the draft
CONTENT_SHARE = 0.4               # a draft section holds a live section when it has this share of the live section's own words
PIECE_SHARE = 0.25                # ... or the section was split: pieces with this share each that hold CONTENT_SHARE together
MOVED_SHARE = 0.25                # a Moved row is believed when the draft section it names holds this share of the section's own words
MIN_OWN_WORDS = 8                 # a live section with fewer words of its own is matched by its heading, searches or Moved row only
FLOOR_SHARE = 0.25                # an earning section cut under this share of its live words fails whatever the Cuts row says
FULL_DENSITY = 0.5                # a draft section counts in full for a live section when its own words are this dense or more (vs the live)
FLOOR_OWN = 0.15                  # a draft section with under this share of a live section's own words holds none of its text
QUESTION_SHARE = 0.5
QUESTION_EXEMPT = {"help-article"}        # readers of these really ask that way
SHINGLE, SHINGLE_KEPT = 4, 0.25           # a left-out section is "still there" when this share of its 4-word runs is in the draft
UNIT = r"(?:impressions?|clicks?|visits?|visitors?|sessions?|page\s*views?|views?|search(?:es)?|quer(?:y|ies)|days?|weeks?|months?|years?)"
COUNT = re.compile(rf"(?i)(?:\b\d[\d,.]*\s*k?\s*|\b(?:zero|no|nil)\s+){UNIT}\b")         # a number with its unit: 0 impressions in 90 days
ADDRESS = re.compile(r"(?i)https?://\S+|(?<![\w/.])/[a-z0-9][\w\-./]*")                      # the page that owns it: https://... or /about/
CAUSE = re.compile(r"(?i)\bout\s+of\s+date\b|\boutdated\b|\bexpired\b|\bno\s+longer\b|\bdiscontinued\b|\bwrong\b|\bincorrect\b|"
                   r"\binaccurate\b|\buntrue\b|\bbanned\b|\bnot\s+allowed\b|\bforbidden\b|\bbrand\s+rules?\b")
SAME = re.compile(r"(?i)\bsaid\s+(?:again|twice|already)\b|\brepeat(?:s|ed)?\b|\bduplicate[sd]?\b|\bsame\s+as\b|\balready\s+(?:said|covered|in)\b|\bcovered\b")
REASON_HELP = ("a real data reason is a number with its unit ('0 impressions in 90 days', '2 clicks in 16 months'), 'said again in section N' "
               "naming a real section of the draft, the address of the page that now owns it (/about/), or a named cause (out of date, wrong, "
               "not allowed by the brand rules, the product no longer has it); a bare number or 'see 2 above' is not one")
CLAIM = re.compile(r"(?i)(?:\b(\d[\d,]*(?:\.\d+)?)\s*(k\b)?|\b(zero|no|nil))\s*(impressions?|search(?:es)?|quer(?:y|ies)|clicks?)\b")
PLACEHOLDER = re.compile(r"^\W*(?:\[.*\]|n/?a|none|tbd|-+|\.+|\?+)?\W*$", re.I)
QUESTION_START = re.compile(r"(?i)^(?:how|what|why|when|where|who|whom|which|can|could|do|does|did|is|are|was|were|should|will|would|may)\b")
FAQ_HEAD = re.compile(r"(?i)\bfaqs?\b|frequently asked|common questions|questions? (?:and|&) answers?|people also ask")


# ---- reading a page into sections --------------------------------------------------------------------------------------
class Section:
    def __init__(self, head: str, level: int):
        self.head, self.level, self.lines, self.subs = head, level, [], []

    @property
    def body(self) -> str:
        return "\n".join(self.lines)

    @property
    def words(self) -> int:
        return saved.words(self.body) + saved.words("\n".join(self.subs))

    @property
    def heads(self) -> str:
        return " ".join([self.head] + self.subs)


def html_to_markdown(raw: str) -> str:
    """The page's own text with its headings kept as '#' lines: <main> or <article> only, no nav, header, footer or aside."""
    m = re.search(r"(?is)<main\b.*?</main>", raw) or re.search(r"(?is)<article\b.*?</article>", raw)
    raw = m.group(0) if m else raw
    raw = re.sub(r"(?is)<(nav|header|footer|aside|form)\b.*?</\1>", " ", raw)
    raw = re.sub(r"(?is)<h([1-6])\b[^>]*>(.*?)</h\1>", lambda x: "\n" + "#" * int(x.group(1)) + " " + re.sub(r"<[^>]+>", " ", x.group(2)) + "\n", raw)
    return saved.html_text(raw)


def split_sections(text: str, md_start: int = 0) -> tuple[int, list[Section]]:
    """(words before the first H2, the H2 sections; an H3 inside a section is part of it, its heading kept in `subs`). A page with no H2
    but H3s is split at its H3s. Fenced code is not read as headings."""
    lines = text.splitlines()[md_start:]
    level = 2 if any(re.match(r"^##\s+\S", l) for l in lines) else 3
    out, cur, intro, fenced = [], None, [], False
    for l in lines:
        if l.lstrip().startswith("```"):
            fenced = not fenced
        m = None if fenced else re.match(r"^(#{1,6})\s+(.*\S)\s*$", l)
        if m and len(m.group(1)) == level:
            cur = Section(m.group(2).strip(), level)
            out.append(cur)
        elif m and len(m.group(1)) > level and cur is not None:
            cur.subs.append(m.group(2).strip())
        elif m and len(m.group(1)) < level:
            continue                                  # the title (H1) is not a section of the page
        elif cur is not None:
            cur.lines.append(l)
        else:
            intro.append(l)
    return saved.words("\n".join(intro)), out


def page_words(text: str) -> int:
    return saved.words(re.sub(r"(?m)^#{1,6}\s+", "", text))


def draft_start(text: str) -> int:
    """The line where the page itself starts: after the Page details table's closing --- line."""
    return depth.draft_details(text)["start"]


LIVE_EXT = (".md", ".markdown", ".html", ".htm", ".txt")
NOT_A_PAGE = re.compile(r"(?i)(?<![a-z])(?:review|notes?|what-changed|ledger|stamp|readme|changelog|log)(?![a-z])")   # the team's own working files, never the page
LIVE_NAME = re.compile(r"(?i)(?:^|[^a-z])live(?:[^a-z]|$)")


def _norm_addr(u: str) -> str:
    """host + path of an address, lower case, no scheme, no www, no query, no trailing slash ('' for nothing)."""
    u = (u or "").strip().strip("<>\"'` ")
    m = re.match(r"(?i)^(?:https?://)?(?:www\.)?([^/?#\s]*)([^?#\s]*)", u)
    if not m or not (m.group(1) or m.group(2)):
        return ""
    host, path = m.group(1).lower(), m.group(2).rstrip("/").lower()
    return path if (u.startswith("/") or "." not in host) else host + path


def page_address(folder) -> str:
    """The page's own address from the draft's Page details 'Address (URL)' row (a full address or a path), else ''."""
    f = Path(folder) / "page-draft.md"
    if not f.is_file():
        return ""
    cell = depth.table_value("\n".join(f.read_text(errors="replace").splitlines()[:60]), "address", "url")
    m = re.search(r"https?://[^\s)|]+|/[\w./%-]+", re.sub(r"[*`]", "", cell))
    return m.group(0).rstrip(".,;") if m else ""


def looks_like_a_kit_draft(name: str, text: str) -> bool:
    """A draft the team made (a Page details table, a 'Made with | Growth Ops Kit' row or a 'Brief | [BRIEF.md]' row, or a draft file name) is never the live page."""
    head = text[:6000]
    return bool(re.match(r"(?i)^(?:page-draft|draft)", name) or re.search(r"(?i)-draft(?:[-_.]|$)", name) or re.search(r"(?im)^#{1,3}\s+page details\b", head)
                or re.search(r"(?im)^\|\s*\**made with\**\s*\|[^\n]*growth ops kit", head) or re.search(r"(?im)^\|\s*\**brief\**\s*\|[^\n]*BRIEF\.md", head))


def _source_of(text: str) -> tuple[str, bool]:
    """(the address a saved page says it was read from, whether it came from the front matter). A `Source:` / `URL:` header line counts as the page's own
    record; a `url:` inside a `---` front-matter block is only what a draft says about itself (the team writes that too)."""
    lines = text.splitlines()[:30]
    in_front = bool(lines) and lines[0].strip() == "---"
    for i, l in enumerate(lines):
        if i and in_front and l.strip() == "---":
            in_front = False
            continue
        m = re.match(r"(?i)^\W*(?:source|url|source url|canonical)\s*:\s*(\S+)", l)
        if m:
            return m.group(1), in_front
    return "", False


def live_copy(folder) -> tuple[str, str] | None:
    """(where it came from, the live page as markdown-like text), or None when no copy of the live page is in the folder.
    A file counts as the live page only when it is not one of the team's own drafts or notes AND (its `Source:` header line is the page's own address, or its name
    says live), else the page archive's before copy, else a file matched only by a front-matter `url:` (our own drafts carry one too, so it is reported as a guess), else
    the one unlabelled page file when exactly one is left (older folders)."""
    folder = Path(folder)
    own = _norm_addr(page_address(folder))
    marked, guessed, plain = [], [], []
    for d in (folder / "research" / "old-version", folder / "old-version"):
        for f in sorted(d.rglob("*")) if d.is_dir() else []:
            if not f.is_file() or f.suffix.lower() not in LIVE_EXT:
                continue
            raw = f.read_text(errors="replace")
            if looks_like_a_kit_draft(f.name, raw) or NOT_A_PAGE.search(f.stem):
                continue
            addr, front = _source_of(raw)
            src = _norm_addr(addr)
            rel = f"research/old-version/{f.relative_to(d)}" if d.name == "old-version" and d.parent.name == "research" else f"old-version/{f.relative_to(d)}"
            same = bool(own and src and src == own)
            (guessed if same and front and not LIVE_NAME.search(f.stem) else marked if same or LIVE_NAME.search(f.stem) else plain).append((f, rel, raw))
    pick = lambda xs: max(xs, key=lambda x: x[0].stat().st_size)
    for group in (marked,):
        if group:
            f, rel, raw = pick(group)
            return rel, html_to_markdown(raw) if f.suffix.lower() in (".html", ".htm") else raw
    arch = _archived(folder, page_address(folder))
    if arch:
        return arch
    if guessed:                                                 # only a front-matter url says it is the page: our own draft carries one too, so say it is a guess
        f, rel, raw = pick(guessed)
        return rel + " (guessed from front matter url)", html_to_markdown(raw) if f.suffix.lower() in (".html", ".htm") else raw
    if len(plain) == 1:
        f, rel, raw = plain[0]
        return rel + " (not marked as the live page: add a `Source: <the page address>` first line)", html_to_markdown(raw) if f.suffix.lower() in (".html", ".htm") else raw
    return None


def _live_label(where: str) -> str:
    """The live copy as the growth line names it; a file matched only by its front-matter url says so."""
    path = where.split(" (")[0]
    return (f"(guessed from front matter url: {path}; save the real live page with a Source: line to be sure)" if "(guessed from front matter url)" in where else path)


NO_LIVE_COPY = ("no copy of the live page in research/old-version/ or in the page archive (growth research depth-kept compares the draft with it). For a rebuild, get one: "
                "`growth page_archive capture <page path> --stage before` (saves the live page in archive/pages/), or save the live page in research/old-version/live-page.md with "
                "its address as the first line (`Source: <the page address>`). For a new page this is fine. A file in old-version/ that is a draft of ours, or notes, is never read as the live page")
NO_LIVE_COPY_NO_CRAWL = ("no copy of the live page in research/old-version/ or in the page archive (growth research depth-kept compares the draft with it). This project's growth.json says "
                         "live_site_rule no-crawl, so `growth page_archive capture` refuses the live site. For a rebuild, save ONE copy of the live page (one fetch) to "
                         "research/old-version/live-page.md, starting with `Source: <the page address>`. For a new page this is fine. A file in old-version/ that is a draft of ours, "
                         "or notes, is never read as the live page")


def no_live_copy_note(cfg: dict | None) -> str:
    """How to get a live copy: on a no-crawl project the archive command is refused, so the note names the one saved copy instead."""
    return NO_LIVE_COPY_NO_CRAWL if str((cfg or {}).get("live_site_rule") or "").startswith("no-crawl") else NO_LIVE_COPY


def _archived(folder: Path, address: str = "") -> tuple[str, str] | None:
    """The page archive's 'before' copy (growth page_archive capture <path> --stage before), found through the record's page path or the draft's address."""
    try:
        import paths
        from config import PROJECT
        pages = [rec.get("page") or "" for rec in records(folder)]
        if address:
            pages.append(re.sub(r"(?i)^https?://[^/]+", "", address) or "/")
        for page in dict.fromkeys(x for x in pages if x):
            root = Path(PROJECT) / "archive" / "pages" / paths.snapshot_slug(page)
            shots = sorted(root.glob("*-before/page.html")) if root.is_dir() else []
            if shots:
                return f"archive/pages/{root.name}/{shots[-1].parent.name}/page.html", html_to_markdown(shots[-1].read_text(errors="replace"))
    except (Exception, SystemExit):  # noqa: BLE001  no project, no archive: no live copy
        pass
    return None


# ---- what the live page earns ------------------------------------------------------------------------------------------
def records(folder) -> list[dict]:
    """The research records of this page: research/*-record.json in the page folder, else the project's whose key is the folder's name."""
    out = []
    folder = Path(folder)
    cands = sorted((folder / "research").glob("*-record.json")) + sorted(folder.glob("*-record.json"))
    if not cands:
        try:
            from config import PROJECT
            cands = sorted((Path(PROJECT) / "research").glob(f"{folder.name}-record.json"))
        except (Exception, SystemExit):  # noqa: BLE001
            cands = []
    for f in cands:
        try:
            d = json.loads(f.read_text())
            if isinstance(d, dict):
                out.append(d)
        except (OSError, ValueError):
            continue
    return out


def _num(s) -> int:
    try:
        return int(float(str(s).replace(",", "").strip().rstrip("%")))
    except ValueError:
        return 0


def stage2_queries(folder) -> list[dict]:
    """Search Console rows from a table in research/stage-2*.md: a header with 'query' and 'impressions' (and 'clicks') columns."""
    out = []
    for f in depth.stage_files(folder, 2):
        head = None
        for line in Path(f).read_text(errors="replace").splitlines():
            if not line.lstrip().startswith("|"):
                head = None
                continue
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            low = [re.sub(r"[*_`]", "", c).lower() for c in cells]
            if head is None:
                q = next((i for i, c in enumerate(low) if c in ("query", "queries", "search", "search query", "keyword")), None)
                im = next((i for i, c in enumerate(low) if c.startswith("impr")), None)
                if q is not None and im is not None:
                    head = (q, im, next((i for i, c in enumerate(low) if c.startswith("click")), None))
                continue
            if re.fullmatch(r"[\s:|-]+", line.replace("|", "")) or len(cells) <= max(h for h in head if h is not None):
                continue
            q, im, cl = head
            if cells[q]:
                out.append({"query": cells[q], "impressions": _num(cells[im]), "clicks": _num(cells[cl]) if cl is not None else 0})
    return out


def earned_queries(folder, cfg: dict | None = None) -> list[dict]:
    """[{query, clicks, impressions}] the live page shows for, most impressions first: the record's, else stage 2's table."""
    floor = int(((cfg or {}).get("research") or {}).get("earning_min_impressions", MIN_IMPRESSIONS))
    rows = [q for rec in records(folder) for q in ((rec.get("search") or {}).get("queries") or []) if q.get("query")]
    rows = rows or stage2_queries(folder)
    best = {}
    for q in rows:
        k = str(q["query"]).strip().lower()
        r = {"query": str(q["query"]).strip(), "clicks": _num(q.get("clicks")), "impressions": _num(q.get("impressions"))}
        if k not in best or r["impressions"] > best[k]["impressions"]:
            best[k] = r
    return sorted((r for r in best.values() if r["impressions"] >= floor or r["clicks"] >= 1), key=lambda r: -r["impressions"])[:80]


def answers(query: str, heads: str, body: str) -> bool:
    """A section answers a search when most of the search's words are in its headings, or the search itself is said in its text."""
    want = depth._toks(query)
    if not want:
        return False
    have = set(depth._toks(heads))
    if len(want) == 1:
        return want[0] in have
    return sum(1 for w in want if w in have) / len(want) >= 0.75 or depth.has_phrase(body, query)


def heading_overlap(live: str, other: str, common: set | frozenset = frozenset()) -> float:
    """The share of the first heading's words (small words left out) that the other heading has. Divided by the first heading's words,
    never by the smaller set: a short draft heading that shares one word with a long live heading does not count as the same section.
    `common` (the page's topic words, from topic_words) are left out: on a heat pump guide "What a heat pump costs" and "Sizing a heat
    pump for your home" share nothing. A heading made only of topic words matches only a nearly identical heading."""
    x, y = set(depth._toks(live)), set(depth._toks(other))
    if not (x and y):
        return 0.0
    xs, ys = x - common, y - common
    if common and not xs:
        return len(x & y) / len(x | y)
    return len(xs & ys) / len(xs) if xs else 0.0


def topic_words(ltext: str, dtext: str, lsecs: list[Section]) -> set:
    """The page's topic words: the words of its title (the live page's and the draft's H1) and the words in more than a third of the
    live headings (and at least two). They tell nothing about which section is which."""
    out = {w for t in (ltext, dtext) for h in re.findall(r"(?m)^#\s+(.+?)\s*$", t) for w in depth._toks(h)}
    df: dict[str, int] = {}
    for s in lsecs:
        for w in set(depth._toks(s.head)):
            df[w] = df.get(w, 0) + 1
    return out | {w for w, c in df.items() if c >= 2 and c > len(lsecs) / 3}


def answers_head(query: str, head: str, common: set) -> bool:
    """A draft heading answers a search: as answers(), and it has most of the search's own words, not only the page's topic words."""
    if not answers(query, head, ""):
        return False
    want = [w for w in depth._toks(query) if w not in common]
    have = set(depth._toks(head))
    return not want or sum(1 for w in want if w in have) / len(want) >= 0.75


def own_words(secs: list[Section]) -> list[set]:
    """Each live section's own words: its content words that at most a third of the page's sections use (words the whole page uses,
    such as the product's name, tell nothing about where a section went)."""
    sets = [depth._content(s.body + " " + " ".join(s.subs)) for s in secs]
    df: dict[str, int] = {}
    for x in sets:
        for w in x:
            df[w] = df.get(w, 0) + 1
    cap = max(2, len(sets) // 3)
    return [{w for w in x if df[w] <= cap} for x in sets]


def section_words(d: Section) -> set:
    return depth._content(" ".join([d.head, d.body] + d.subs))


def _ctoks(text: str) -> list[str]:
    """The content words of a text in order, read the way depth._content reads them (a word list, not a set)."""
    s = re.sub(r"\[[^\]]*\]", " ", str(text).lower())
    return [w[:-1] if w.endswith("s") and not w.endswith("ss") else w for w in re.findall(r"[^\W_]+", s) if len(w) > 3 and w not in depth.STOP]


def density(own: set, text: str) -> float:
    """The share of a text's content words that are a live section's own words."""
    t = _ctoks(text)
    return sum(1 for w in t if w in own) / len(t) if t else 0.0


def presence(own: set, live: Section, d: Section) -> float | None:
    """How much of a draft section really is the live section's text, 0 to 1: its own words' density against the live section's (a
    rewrite in new sentences counts in full at FULL_DENSITY of it). One line of keywords in 1,100 words of filler is close to 0. None
    when the live section has too few words of its own to tell."""
    if len(own) < MIN_OWN_WORDS:
        return None
    base = density(own, live.body + " " + " ".join(live.subs))
    if not base:
        return None
    return min(1.0, density(own, " ".join([d.head, d.body] + d.subs)) / (FULL_DENSITY * base))


def holds(own: set, live: Section, d: Section) -> float | None:
    """How much of a draft section counts for a live section, 0 to 1, whatever claims it (its heading, a Moved row, its words): the
    smaller of its share of the live section's own words (in full at CONTENT_SHARE; out of as many as a section its size could hold)
    and presence() (their density against the live section's). Under FLOOR_OWN of them is 0: filler under the kept heading, or text
    copied from another live section (whose own words are that section's, not this one's), holds none of it. A rewrite in new
    sentences keeps the topic's own words (defrost, backup, capacity), so it counts. None when the live section has too few words of
    its own to tell."""
    if len(own) < MIN_OWN_WORDS:
        return None
    have = section_words(d)
    share = len(own & have) / max(1, min(len(own), len(have)))
    if share < FLOOR_OWN:
        return 0.0
    p = presence(own, live, d)
    return min(1.0, share / CONTENT_SHARE, 1.0 if p is None else p)


def content_home(own: set, dsets: list[set]) -> list[int]:
    """The draft sections that hold a live section's own words: one with CONTENT_SHARE of them, else the pieces it was split into."""
    if len(own) < MIN_OWN_WORDS:
        return []
    shares = [len(own & d) / len(own) for d in dsets]
    best = [j for j, x in enumerate(shares) if x >= CONTENT_SHARE]
    if best:
        return best
    pieces = [j for j, x in enumerate(shares) if x >= PIECE_SHARE]
    if len(pieces) > 1 and len(own & set().union(*(dsets[j] for j in pieces))) / len(own) >= CONTENT_SHARE:
        return pieces
    return []


def _grams(text: str, n: int = SHINGLE) -> set:
    t = depth._toks(text)
    return {tuple(t[i:i + n]) for i in range(len(t) - n + 1)}


# ---- the Cuts and Moved tables -----------------------------------------------------------------------------------------
def brief_table(folder, title: str, min_cols: int) -> list[list[str]]:
    """The rows (cells) of the table under a heading named `title` in BRIEF.md, without its header and divider rows."""
    f = Path(folder) / "BRIEF.md"
    if not f.is_file():
        return []
    rows, on = [], False
    for line in f.read_text(errors="replace").splitlines():
        if re.match(rf"^#{{1,6}}\s*(?:the\s+)?{title}\b", line, re.I):
            on = True
            continue
        if on and re.match(r"^#{1,6}\s", line):
            break
        if on and line.lstrip().startswith("|"):
            c = [x.strip() for x in line.strip().strip("|").split("|")]
            if len(c) >= min_cols and not re.fullmatch(r"[\s:-]+", "".join(c)) and not re.fullmatch(r"(?i)\W*(?:live\s+)?section\W*|\W*live\W*", c[0]):
                rows.append(c)
    return rows


def cuts_table(folder) -> list[dict]:
    """Rows of the table under a 'Cuts' heading in BRIEF.md: section | words | reason | data."""
    return [{"section": c[0], "words": c[1], "reason": c[2], "data": c[3] if len(c) > 3 else ""} for c in brief_table(folder, "cuts", 3)]


def moved_table(folder) -> list[dict]:
    """Rows of the table under a 'Moved' heading in BRIEF.md: live section | draft section (a section moved, merged or rewritten
    under a new heading; several draft sections are joined with '+')."""
    return [{"section": c[0], "draft": c[1]} for c in brief_table(folder, "moved", 2)]


def _refs_real(cell: str, dheads: list[str]) -> bool:
    """'said again in section 4' or 'same as section Battery storage': the section named is a real section of the draft."""
    if any(1 <= int(x) <= len(dheads) for x in re.findall(r"(?i)\bsection\s+(\d+)\b", cell)):
        return True
    names = re.findall(r"['\"\u2018\u201c]([^'\"\u2019\u201d]{3,})['\"\u2019\u201d]", cell) + re.findall(r"(?i)\bsection\s+([^\W\d][^,.;()|]*)", cell)
    return any(heading_overlap(nm, h) >= OVERLAP for nm in names for h in dheads)


def data_form(cell: str, dheads: list[str]) -> bool:
    return bool(COUNT.search(cell) or ADDRESS.search(cell) or CAUSE.search(cell) or (SAME.search(cell) and _refs_real(cell, dheads)))


def real_reason(row: dict, dheads: list[str] | None = None) -> bool:
    """A cut needs a data reason in its data cell or its reason cell: a number with its unit, 'said again in section N' naming a real
    section of the draft (`dheads`, its H2 headings in order), the address of the page that owns the content, or a named cause."""
    for cell in (row.get("data", ""), row.get("reason", "")):
        cell = cell.strip()
        if cell and not PLACEHOLDER.match(cell) and data_form(cell, dheads or []):
            return True
    return False


def record_conflict(row: dict, mine: list[dict]) -> str:
    """The count in a Cuts row that the research record contradicts ('0 impressions in 90 days' for a section whose searches show 1,400
    impressions), or "". Impressions, searches and queries are held against the record's impressions, clicks against its clicks."""
    imp, clk = sum(q["impressions"] for q in mine), sum(q["clicks"] for q in mine)
    for cell in (row.get("data", ""), row.get("reason", "")):
        for m in CLAIM.finditer(cell or ""):
            num = 0.0 if m.group(3) else float(m.group(1).replace(",", "")) * (1000 if m.group(2) else 1)
            if num < (clk if m.group(4).lower().startswith("click") else imp):
                return m.group(0).strip()
    return ""


def record_says(mine: list[dict]) -> str:
    return f"{n(sum(q['impressions'] for q in mine))} impressions and {n(sum(q['clicks'] for q in mine))} clicks"


def _row_score(row: dict, head: str) -> float:
    """How well a table row's section name names a heading: 1.0 when the name is in the heading word for word, else the share of words
    the two have in common out of all their words (one shared word, 'Meet the installers' for 'Choosing an installer', is not enough)."""
    name = re.sub(r"(?i)^section\s*", "", row["section"]).strip(" `*_'\"")
    if not name:
        return 0.0
    if name.lower() in head.lower():
        return 1.0
    x, y = set(depth._toks(head)), set(depth._toks(name))
    return len(x & y) / len(x | y) if x and y else 0.0


def cut_for(sec: Section, rows: list[dict]) -> dict | None:
    """The row of a Cuts or Moved table that names this live section best (half its words or more), or None."""
    best = max(rows, key=lambda r: _row_score(r, sec.head), default=None)
    return best if best is not None and _row_score(best, sec.head) >= 0.5 else None


def moved_away(row: dict, own_page: str) -> str:
    """The address in a Moved row that sends a live section to another page (https://... or /path/), or "". The page's own address is
    not another page."""
    cell = row["draft"].strip(" `*_'\"<>")
    if not ADDRESS.fullmatch(cell):
        return ""
    path = re.sub(r"(?i)^https?://[^/]+", "", cell).split("#")[0].split("?")[0].strip("/")
    return "" if own_page and path == own_page.strip("/") else cell


def moved_target(row: dict, own: set, dsecs: list[Section], dsets: list[set], common: set | frozenset = frozenset()) -> tuple[list[int], str]:
    """(the draft sections a Moved row sends a live section to, why the row is not believed when that list is empty)."""
    targets = [t.strip(" `*_'\"") for t in re.split(r"\s*[+;]\s*", row["draft"]) if t.strip(" `*_'\"")]
    js = sorted({j for t in targets for j, d in enumerate(dsecs) if t.lower() == d.head.lower() or heading_overlap(t, d.head, common) >= OVERLAP})
    if not js:
        return [], f"the draft has no section called '{row['draft']}'"
    if len(own) >= MIN_OWN_WORDS:
        got = len(own & set().union(*(dsets[j] for j in js))) / len(own)
        if got < MOVED_SHARE:
            return [], f"'{row['draft']}' holds only {got:.0%} of the live section's own words: a moved section keeps its content"
    return js, ""


# ---- the winning range -------------------------------------------------------------------------------------------------
def winning_range(folder) -> tuple[int, int, int] | None:
    """(low, high, pages): the middle half (25th to 75th percentile) of the words of the top pages read in full at stage 3; with fewer
    than 4 such pages the smallest and the largest. None when fewer than 3 pages were read in full."""
    files = depth.stage_files(folder, 3)
    if not files:
        return None
    limit, _ = depth.thin_limit(folder)
    words = []
    try:
        links = depth.linked_raw(folder, files, drop_serp=True, keep_shells=True)
    except (Exception, SystemExit):  # noqa: BLE001
        return None
    for p, _line in links:
        header, _, body = saved.split_saved(saved.read_text(p))
        if depth.page_blocks(body) or not depth.one_address(header):
            continue                                   # a combined file or notes: not a full read
        n = saved.words(body)
        if saved.declared_full(header) or n >= limit:
            words.append(n)
    if len(words) < 3:
        return None
    words.sort()
    if len(words) < 4:
        return words[0], words[-1], len(words)
    pick = lambda q: words[min(len(words) - 1, max(0, round(q * (len(words) - 1))))]    # noqa: E731
    return pick(0.25), pick(0.75), len(words)


# ---- the draft's questions ---------------------------------------------------------------------------------------------
def is_question(h: str) -> bool:
    h = h.strip()
    return h.endswith("?") or (bool(QUESTION_START.match(h)) and len(h.split()) >= 4)


def question_counts(text: str, start: int) -> tuple[int, int, int, int]:
    """(H2 questions, H2s, all question headings, all headings) outside an FAQ section (an FAQ's own questions do not count)."""
    h2 = h2q = allq = alln = 0
    in_faq = False
    fenced = False
    for l in text.splitlines()[start:]:
        if l.lstrip().startswith("```"):
            fenced = not fenced
        m = None if fenced else re.match(r"^(#{2,4})\s+(.*\S)\s*$", l)
        if not m:
            continue
        lvl, head = len(m.group(1)), m.group(2)
        if lvl == 2:
            in_faq = bool(FAQ_HEAD.search(head))
        if in_faq:
            continue
        alln += 1
        allq += is_question(head)
        if lvl == 2:
            h2 += 1
            h2q += is_question(head)
    return h2q, h2, allq, alln


# ---- the check ---------------------------------------------------------------------------------------------------------
def n(x: int) -> str:
    return f"{x:,}"


def earning_draft_sections(folder, heads: list[str], bodies: list[str] | None = None, cfg: dict | None = None) -> set[int]:
    """Positions (0-based) of the draft's sections whose headings answer a search the live page earns: such a section is never filler."""
    qs = earned_queries(folder, cfg)
    if not qs:
        return set()
    return {i for i, h in enumerate(heads) if any(answers(q["query"], h, (bodies[i] if bodies else "")) for q in qs)}


def earning_notes(heads: list[str], idx) -> list[str]:
    return [f"section {i + 1} '{heads[i]}' earns searches but no reader question names it: add its question to the reader map" for i in sorted(idx)]


def share_out(lsecs: list[Section], dsecs: list[Section], homes: list[tuple], hold=None) -> dict[int, float]:
    """The draft words each live section that earns searches holds. A draft section serves its claimants strongest first (a heading
    match or Moved row before a match by an FAQ question or by words). Each gets the part of the section that really is its text
    (`hold(i, j)`, 0 to 1; filler, keyword lines and another section's text count for almost nothing), and never more than it still
    needs (KEEP_SHARE of its live words): the rest passes on to the next claimants, in proportion to how much of their text the
    section holds. So "Cost, sizing and what you will pay" keeps both sections it merged, and a section copied from elsewhere keeps
    neither. A claimant whose share cannot be told (too few own words, hold() is None) gets what it still needs from what is left."""
    need = {i: KEEP_SHARE * lsecs[i].words for i, h in enumerate(homes) if h[0]}
    claims: dict[int, list[tuple[int, int]]] = {}
    for i in need:
        for j in homes[i][1]:
            claims.setdefault(j, []).append((i, 2))
        for j in homes[i][2]:
            claims.setdefault(j, []).append((i, 1))
    credit = {i: 0.0 for i in need}
    for j, cl in sorted(claims.items()):
        size = float(dsecs[j].words)
        left = size
        for tier in (2, 1):
            who = [i for i, t in cl if t == tier]
            fs = {i: hold(i, j) if hold else None for i in who}
            for group in ([i for i in who if fs[i] is not None], [i for i in who if fs[i] is None]):
                want = {i: min(max(0.0, need[i] - credit[i]), size * (fs[i] if fs[i] is not None else 1.0)) for i in group}
                total = sum(want.values())
                give = min(left, total)
                for i in group:
                    credit[i] += give * want[i] / total if total else 0.0
                left -= give
    return credit


def rewritten_home(lsecs: list[Section], dsecs: list[Section], homes: list[tuple], own: list[set], skip: dict) -> None:
    """An earning live section with no home (no heading, Moved row or 40% of its own words) may be rewritten in new words under a new
    heading. The draft section no other live section claims that holds the most of its text becomes its home, when that section is at
    least as long as the live one and at least a quarter of the live words count as its text: the check then asks a person to read it
    (check_by_reading) instead of calling it gone. Not for a section sent elsewhere (`skip`: another page, or a Moved row naming a
    section the draft does not have, whose own message says so). Changes `homes` in place."""
    taken = {j for h in homes for j in h[1] | h[2]}
    for i, s in enumerate(lsecs):
        mine, strong, weak, by_row, via_row = homes[i]
        if i in skip or not mine or strong or weak:
            continue
        best = None
        for j, d in enumerate(dsecs):
            f = None if j in taken else holds(own[i], s, d)
            if f and d.words >= s.words and d.words * f >= FLOOR_SHARE * s.words and (best is None or f > best[0]):
                best = (f, j)
        if best:
            taken.add(best[1])
            homes[i] = (mine, strong, {best[1]}, by_row | {best[1]}, via_row)


def check_by_reading(s: Section, own: set, ds: list[Section], dsets: list[set]) -> str:
    """The warning for an earning section in the grey zone: the words cannot tell a rewrite in new words from padding."""
    dw = sum(d.words for d in ds)
    got = len(own & set().union(*dsets)) / len(own) if own and dsets else 0.0
    where_to = ", ".join(f"'{d.head}'" for d in ds[:3])
    return (f"check by reading: the live page's section '{s.head}' ({n(s.words)} words, earns searches) is in the draft as {where_to} "
            f"({n(dw)} words, {got:.0%} of the live section's own words): it looks rewritten in new words, and counting words cannot tell "
            "that from padding. A person reads it and confirms it still covers what the live section covered (its facts, steps and "
            "examples); if it is padding, write it again from the live section's facts")


def depth_kept_report(folder, cfg: dict | None = None) -> tuple[list[str], list[str], list[str], str]:
    """(problems, notes, warnings, the one plain line) of page-draft.md against the live page and the winning range."""
    folder = Path(folder)
    df = folder / "page-draft.md"
    if not df.is_file():
        return [], [], [], ""
    dtext = df.read_text(errors="replace")
    dstart = draft_start(dtext)
    _, dsecs = split_sections(dtext, dstart)
    dwords = page_words("\n".join(dtext.splitlines()[dstart:]))
    limit, shape = depth.thin_limit(folder)
    short_by_nature = shape in depth.SHORT_SHAPES
    rng = winning_range(folder)
    problems, notes, warns = [], [], []
    rng_txt = f"winning range {n(rng[0])}-{n(rng[1])}" if rng else "no winning range: fewer than 3 top pages read in full"
    h2q, h2, allq, alln = question_counts(dtext, dstart)
    qline = f"{allq} of {alln} headings are questions"
    if h2 and h2q / h2 > QUESTION_SHARE and shape not in QUESTION_EXEMPT:
        warns.append(f"{h2q} of the draft's {h2} H2 headings are written as questions: a page that is mostly questions reads like an FAQ; state "
                     "what each section tells the reader and keep a question only where people really ask it that way")
    live = live_copy(folder)
    if live is None:
        line = f"growth: new page or no live copy (none found in research/old-version/ or the page archive); draft {n(dwords)} words ({rng_txt}); {qline}"
        if rng and dwords < rng[0]:
            warns.append(f"the draft has {n(dwords)} words, under the low end of the winning range ({n(rng[0])}-{n(rng[1])}, the top pages read in full): "
                         "go deeper on what the winners cover and this page can answer better, not shorter")
        elif not rng:
            notes.append("depth against the winning range is not judged: fewer than 3 top pages were read in full at stage 3")
        notes.append(no_live_copy_note(cfg))
        return problems, notes, warns, line
    where, ltext = live
    lwords = page_words(ltext)
    _, lsecs = split_sections(ltext)
    qs = earned_queries(folder, cfg)
    draft_text = "\n".join(dtext.splitlines()[dstart:])
    dgrams = _grams(draft_text)
    dheads = [d.head for d in dsecs]
    own, dsets = own_words(lsecs), [section_words(d) for d in dsecs]
    common = topic_words(ltext, draft_text, lsecs)
    own_page = next((str(r.get("page") or "") for r in records(folder) if r.get("page")), "")
    cuts, moved = cuts_table(folder), moved_table(folder)
    homes, bad_moves, away, no_target = [], {}, {}, set()          # no_target: a Moved row names a section the draft does not have
    for i, s in enumerate(lsecs):
        mine = [q for q in qs if answers(q["query"], s.heads, s.body)]
        strong = {j for j, d in enumerate(dsecs) if heading_overlap(s.head, d.head, common) >= OVERLAP or any(answers_head(q["query"], d.head, common) for q in mine)}
        named = {j for j, d in enumerate(dsecs) if any(answers_head(q["query"], d.heads, common) for q in mine)}
        weak = named | set(content_home(own[i], dsets))
        row, by_row, via_row = cut_for(s, moved), weak - named - strong, set()      # by_row: claims by a Moved row or by words only
        if row and moved_away(row, own_page):
            away[i] = moved_away(row, own_page)
        elif row:
            js, why = moved_target(row, own[i], dsecs, dsets, common)
            via_row = set(js) - strong
            by_row |= via_row
            strong |= set(js)
            if why:
                bad_moves[i] = f"the brief's Moved table sends it to '{row['draft']}', but {why}"
                if why.startswith("the draft has no section called"):
                    no_target.add(i)
        homes.append((mine, strong, weak - strong, by_row, via_row))
    rewritten_home(lsecs, dsecs, homes, own, away | dict.fromkeys(no_target))
    credit = share_out(lsecs, dsecs, homes, lambda i, j: holds(own[i], lsecs[i], dsecs[j]))
    claimants: dict[int, set] = {}
    for i, h in enumerate(homes):
        if h[0] and i not in away:
            for j in h[1] | h[2]:
                claimants.setdefault(j, set()).add(i)
    earning = kept = name_only = good_cuts = gone_away = to_read = 0
    unaccounted, told = [], []                    # told: Cuts rows a problem already names
    for i, s in enumerate(lsecs):
        mine, strong, weak, by_row, via_row = homes[i]
        if i in away:
            if mine:
                earning += 1
                gone_away += 1
                notes.append(f"the live page's section '{s.head}' earns searches ({', '.join(repr(q['query']) for q in mine[:3])}); the brief's Moved table "
                             f"says {away[i]} now holds it: make sure that page answers those searches as fully as this one did")
            continue
        if mine:
            earning += 1
            top = ", ".join(f"'{q['query']}' ({n(q['impressions'])} impressions)" for q in mine[:3])
            row = cut_for(s, cuts)
            clash = record_conflict(row, mine) if row else ""
            clash_txt = (f"its Cuts row says '{clash}', but the research record shows {record_says(mine)} for its searches: "
                         "a reason the record contradicts does not count") if clash else ""
            if clash:
                told.append(row)
            if not (strong or weak):
                problems.append(f"the live page's section '{s.head}' ({n(s.words)} words) earns searches ({top}) and is not in the draft"
                                + (f" ({bad_moves[i]})" if i in bad_moves else "") + (f" ({clash_txt})" if clash else "")
                                + ": no draft section has its heading, its searches or "
                                f"{CONTENT_SHARE:.0%} of its own words. If you moved, merged or rewrote it, name where it went in the brief's Moved table "
                                "(live section | draft section); if another page now holds it, give that page's address there instead; if it is gone, "
                                "put it back, deeper; it cannot be cut (a Cuts row does not excuse it): only the owner can decide to drop it")
                continue
            got = credit.get(i, 0.0)
            solo = [j for j in sorted(strong | weak) if claimants.get(j) == {i}]      # a merge's text is shared by design: not judged here
            fs = [f for f in (holds(own[i], s, dsecs[j]) for j in solo) if f is not None]
            grey = bool(fs) and 0 < max(fs) < 1          # some of its own words, not all: a rewrite in new words or padding, words cannot tell
            dw = sum(dsecs[j].words for j in strong | weak)
            where_to = ", ".join(f"'{dsecs[j].head}'" for j in sorted(strong | weak)[:3])
            if got >= KEEP_SHARE * s.words or (grey and not clash and dw >= s.words and got >= FLOOR_SHARE * s.words):
                kept += 1
                if grey:
                    to_read += 1
                    warns.append(check_by_reading(s, own[i], [dsecs[j] for j in sorted(strong | weak)], [dsets[j] for j in sorted(strong | weak)]))
                continue
            short = f"kept in name only: live {n(s.words)} words -> draft {n(round(got))} (in {where_to})"
            if via_row:
                short += (f"; the brief's Moved table sends it to {', '.join(repr(dsecs[j].head) for j in sorted(via_row))}, but only about "
                          f"{n(round(got))} words there are its text, as its own words are rare there")
            elif sum(dsecs[j].words for j in strong | weak) >= KEEP_SHARE * s.words:
                short += (f"; the draft has {n(sum(dsecs[j].words for j in strong | weak))} words there, but only about {n(round(got))} of them "
                          "are its own text (generic lines, and text that belongs to another section, do not count)")
            if short_by_nature:
                kept += 1
                notes.append(f"the live page's section '{s.head}' earns searches ({top}) and is {short}: a '{shape}' page is short by nature, "
                             "so this is a note; check it still answers those searches fully")
            elif row and not clash and real_reason(row, dheads) and got >= FLOOR_SHARE * s.words:
                kept += 1
                good_cuts += 1
            elif row and not clash and real_reason(row, dheads):
                name_only += 1
                told.append(row)
                said = (row.get("data") or row.get("reason") or "").strip()
                problems.append(f"the live page's section '{s.head}' earns searches ({top}) and is cut to {n(round(got))} words of its live {n(s.words)} "
                                f"(in {where_to}): its Cuts row's reason ('{said}') allows a shorter section, but never under a quarter of the live "
                                f"words ({n(round(FLOOR_SHARE * s.words))}) for a section that earns searches. Keep at least that, with its steps, examples "
                                "and facts. To take it off this page, give the address of the page that now holds it in the brief's Moved table "
                                "(live section | /its-page/), or ask the owner to decide")
            elif grey and dw < s.words:
                name_only += 1
                told.append(row)
                why = f" ({clash_txt})" if clash else f" (its Cuts row has no data reason: {REASON_HELP})" if row else ""
                problems.append(f"the live page's section '{s.head}' earns searches ({top}) but is {short}{why}: it is shorter than the live section "
                                f"({n(dw)} words against {n(s.words)}) and only part of it can be matched to the live section's text. Give it the depth "
                                "of the live section (its facts, steps and examples, in your words), or record a real cut in the brief's Cuts table "
                                "with a data reason")
            else:
                name_only += 1
                told.append(row)
                why = f" ({clash_txt})" if clash else f" (its Cuts row has no data reason: {REASON_HELP})" if row else ""
                problems.append(f"the live page's section '{s.head}' earns searches ({top}) but is {short}{why}: a section that earns searches keeps "
                                f"its depth; give the draft at least half of what the live section held (its steps, examples and facts) or more. "
                                "A heading or an FAQ question alone does not keep it. If you merged or moved it, name where in the brief's Moved "
                                "table (live section | draft section) and make sure its content is there; if a shorter version is really right, "
                                "say why in the brief's Cuts table with a data reason")
            continue
        gone = not (strong or weak) and (not _grams(s.body) or len(_grams(s.body) & dgrams) / len(_grams(s.body)) < SHINGLE_KEPT)
        if gone and s.words >= 1:
            unaccounted.append(s)
        elif i in bad_moves and s.words >= MIN_CUT_WORDS:
            notes.append(f"the live page's section '{s.head}': {bad_moves[i]}")
    for s in unaccounted:
        i = lsecs.index(s)
        row = cut_for(s, cuts)
        if row and real_reason(row, dheads):
            good_cuts += 1
        elif s.words >= MIN_CUT_WORDS or i in bad_moves:
            told.append(row)
            why = (f"{bad_moves[i]}" if i in bad_moves else
                   f"its Cuts row has no data reason ({REASON_HELP})" if row else "the brief has no Cuts row for it")
            problems.append(f"the live page's section '{s.head}' ({n(s.words)} words) is not in the draft and {why}. If you moved, merged or rewrote it "
                            "under a new heading, name where it went in the brief's Moved table (live section | draft section); use the Cuts table "
                            "(section | words | reason | data) only for a real cut, with a data reason such as '0 impressions in 90 days', "
                            "'said again in section 4' or 'price out of date'")
        else:
            notes.append(f"the live page's short section '{s.head}' ({n(s.words)} words) is not in the draft and not in the Cuts table")
    for r in cuts:
        if not real_reason(r, dheads) and not any(r is t for t in told):
            notes.append(f"Cuts table row '{r['section']}' has no data reason: {REASON_HELP}")
    shorter = lwords > 0 and (lwords - dwords) / lwords > SHRINK
    if short_by_nature:
        if rng and dwords < rng[0]:
            notes.append(f"the draft has {n(dwords)} words, under the low end of the winning range for a '{shape}' page ({n(rng[0])}-{n(rng[1])}): "
                         "this shape is short by nature, so only the winners' size counts; check that it answers what they answer")
    elif shorter and rng and dwords < rng[0]:
        problems.append(f"the draft has {n(dwords)} words, {(lwords - dwords) / lwords:.0%} fewer than the live page ({n(lwords)}) and under the low end of "
                        f"the winning range ({n(rng[0])}-{n(rng[1])}, {rng[2]} top pages read in full): a rebuild must leave the page worth more than before; "
                        "move, merge or deepen the content (and add reading aids for a long page: contents, jump links, summaries); cut only with a data reason in the Cuts table")
    elif shorter and rng:
        notes.append(f"the draft has {n(dwords)} words, {(lwords - dwords) / lwords:.0%} fewer than the live page ({n(lwords)}), but inside the winning range "
                     f"({n(rng[0])}-{n(rng[1])}): that is allowed; make sure nothing the live page earns is lost")
    elif shorter:
        notes.append(f"the draft has {n(dwords)} words, {(lwords - dwords) / lwords:.0%} fewer than the live page ({n(lwords)}), and no winning range is known "
                     "(fewer than 3 top pages read in full at stage 3): not judged")
    if not qs:
        notes.append("no searches for the live page in the research record or in stage 2: which live sections earn searches cannot be told, so none is protected "
                     "(growth research search <path> --key K fills the record from the page tracker)")
    line = (f"growth: live copy {_live_label(where)} {n(lwords)} words -> draft {n(dwords)} ({rng_txt}); {kept} of {earning} earning sections kept"
            + (f", {gone_away} moved to another page" if gone_away else "")
            + (f" ({', '.join(x for x in (f'{to_read} to check by reading' if to_read else '', f'{name_only} in name only' if name_only else '') if x)})"
               if to_read or name_only else "") + "; "
            f"{good_cuts} cut{'s' if good_cuts != 1 else ''} with reasons; {qline}")
    return problems, notes, warns, line


def project_cfg(folder) -> dict | None:
    """The growth.json of the project the page folder is in (research.earning_min_impressions lives there), or None. `depth-kept` and
    `reader` both read it, so they agree on which searches a page earns."""
    try:
        import config
        proj = config.find_project(Path(folder))
        return config.load_cfg(proj) if proj else None
    except SystemExit:
        return None


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not argv or not Path(argv[-1]).is_dir():
        print("usage: growth research depth-kept <page folder>", file=sys.stderr)
        return 2
    folder = argv[-1]
    p, nn, w, line = depth_kept_report(folder, project_cfg(folder))
    if not line:
        print(f"no page-draft.md in {folder}")
        return 2
    for x in p:
        print(f"problem: {x}")
    for x in w:
        print(f"warning: {x}")
    for x in nn:
        print(f"note: {x}")
    print(line)
    return 1 if p else 0


if __name__ == "__main__":
    sys.exit(main())
