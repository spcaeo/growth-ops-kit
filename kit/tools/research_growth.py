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
  - a live section that earns searches is not in the draft (moved or merged is fine: found by the search words and the heading words);
  - the draft has more than 20% fewer words than the live page AND is under the low end of the winning range;
  - a live section left out with no data reason: the brief's "Cuts" table (section | words | reason | data) names it with a real
    reason (0 impressions in 90 days, said again in section 4, price out of date). A section that earns searches is never excused.
Notes only: a draft below the live page but inside the winning range; no live copy to compare with; no winning range known.
Warnings: more than half of the draft's H2s are questions (an FAQ section's own questions do not count; a help article is exempt);
a new page (no live copy) under the low end of the winning range.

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
OVERLAP = 0.6                     # heading words shared for "the same section"
QUESTION_SHARE = 0.5
QUESTION_EXEMPT = {"help-article"}        # readers of these really ask that way
SHINGLE, SHINGLE_KEPT = 4, 0.25           # a left-out section is "still there" when this share of its 4-word runs is in the draft
DATA_REASON = re.compile(r"(?i)\d|\bno\s+(?:search|searches|impression|impressions|click|clicks|traffic|demand|volume)\b|\bzero\b|"
                         r"\bsaid\s+(?:again|twice)\b|\brepeat|\bduplicate|\bout\s+of\s+date\b|\boutdated\b|\bexpired\b|\bwrong\b|\bincorrect\b|\bbanned\b")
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


def live_copy(folder) -> tuple[str, str] | None:
    """(where it came from, the live page as markdown-like text), or None when no copy of the live page is in the folder."""
    folder = Path(folder)
    for d in (folder / "research" / "old-version", folder / "old-version"):
        files = [f for f in d.rglob("*") if f.is_file() and f.suffix.lower() in (".md", ".markdown", ".html", ".htm", ".txt")] if d.is_dir() else []
        if files:
            f = max(files, key=lambda p: p.stat().st_size)
            raw = f.read_text(errors="replace")
            text = html_to_markdown(raw) if f.suffix.lower() in (".html", ".htm") else raw
            return f"research/old-version/{f.name}" if d.name == "old-version" and d.parent.name == "research" else f"old-version/{f.name}", text
    return _archived(folder)


def _archived(folder: Path) -> tuple[str, str] | None:
    """The page archive's 'before' copy (growth page_archive capture <path> --stage before), found through the record's page path."""
    try:
        import paths
        from config import PROJECT
        for rec in records(folder):
            page = rec.get("page") or ""
            if not page:
                continue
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


def heading_overlap(a: str, b: str) -> float:
    x, y = set(depth._toks(a)), set(depth._toks(b))
    return len(x & y) / max(1, min(len(x), len(y))) if x and y else 0.0


def _grams(text: str, n: int = SHINGLE) -> set:
    t = depth._toks(text)
    return {tuple(t[i:i + n]) for i in range(len(t) - n + 1)}


# ---- the Cuts table ----------------------------------------------------------------------------------------------------
def cuts_table(folder) -> list[dict]:
    """Rows of the table under a 'Cuts' heading in BRIEF.md: section | words | reason | data."""
    f = Path(folder) / "BRIEF.md"
    if not f.is_file():
        return []
    rows, on = [], False
    for line in f.read_text(errors="replace").splitlines():
        if re.match(r"^#{1,6}\s*(?:the\s+)?cuts\b", line, re.I):
            on = True
            continue
        if on and re.match(r"^#{1,6}\s", line):
            break
        if on and line.lstrip().startswith("|"):
            c = [x.strip() for x in line.strip().strip("|").split("|")]
            if len(c) >= 3 and not re.fullmatch(r"[\s:-]+", "".join(c)) and not re.match(r"(?i)^\W*section\b", c[0]):
                rows.append({"section": c[0], "words": c[1] if len(c) > 1 else "", "reason": c[2] if len(c) > 2 else "", "data": c[3] if len(c) > 3 else ""})
    return rows


def real_reason(row: dict) -> bool:
    """A cut needs a data reason: the data cell (or, with no data cell, the reason cell) says something with a number or a known cause."""
    cell = row["data"] if row["data"] else row["reason"]
    return bool(cell.strip()) and not PLACEHOLDER.match(cell) and bool(DATA_REASON.search(cell))


def cut_for(sec: Section, rows: list[dict]) -> dict | None:
    for r in rows:
        name = re.sub(r"(?i)^section\s*", "", r["section"]).strip(" `*_")
        if name and (heading_overlap(sec.head, name) >= 0.5 or name.lower() in sec.head.lower()):
            return r
    return None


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
        line = f"growth: new page or no live copy in research/old-version/; draft {n(dwords)} words ({rng_txt}); {qline}"
        if rng and dwords < rng[0]:
            warns.append(f"the draft has {n(dwords)} words, under the low end of the winning range ({n(rng[0])}-{n(rng[1])}, the top pages read in full): "
                         "go deeper on what the winners cover and this page can answer better, not shorter")
        elif not rng:
            notes.append("depth against the winning range is not judged: fewer than 3 top pages were read in full at stage 3")
        notes.append("no copy of the live page in research/old-version/ (growth research depth-kept compares the draft with it): "
                     "for a rebuild, keep the live page there; for a new page this is fine")
        return problems, notes, warns, line
    where, ltext = live
    lwords = page_words(ltext)
    _, lsecs = split_sections(ltext)
    qs = earned_queries(folder, cfg)
    draft_text = "\n".join(dtext.splitlines()[dstart:])
    dgrams = _grams(draft_text)
    earning = kept = 0
    cuts = cuts_table(folder)
    unaccounted = []
    for s in lsecs:
        mine = [q for q in qs if answers(q["query"], s.heads, s.body)]
        found = bool(mine) and (any(heading_overlap(s.head, d.head) >= OVERLAP for d in dsecs)
                                or any(answers(q["query"], d.heads, d.body) for q in mine for d in dsecs))
        if mine:
            earning += 1
            if found:
                kept += 1
            else:
                top = ", ".join(f"'{q['query']}' ({n(q['impressions'])} impressions)" for q in mine[:3])
                problems.append(f"the live page's section '{s.head}' ({n(s.words)} words) earns searches ({top}) and is not in the draft: "
                                "move it, merge it into a section of the same topic, or make it deeper; it cannot be cut (a Cuts row does not excuse it)")
            continue
        gone = not any(heading_overlap(s.head, d.head) >= 0.5 for d in dsecs) and (
            not _grams(s.body) or len(_grams(s.body) & dgrams) / len(_grams(s.body)) < SHINGLE_KEPT)
        if gone and s.words >= 1:
            unaccounted.append(s)
    good_cuts = 0
    for s in unaccounted:
        row = cut_for(s, cuts)
        if row and real_reason(row):
            good_cuts += 1
        elif s.words >= MIN_CUT_WORDS:
            why = "its Cuts row has no data reason" if row else "the brief has no Cuts row for it"
            problems.append(f"the live page's section '{s.head}' ({n(s.words)} words) is not in the draft and {why}: move, merge or deepen it, "
                            "or list it in the brief's Cuts table (section | words | reason | data) with a data reason such as '0 impressions in 90 days', "
                            "'said again in section 4' or 'price out of date'")
        else:
            notes.append(f"the live page's short section '{s.head}' ({n(s.words)} words) is not in the draft and not in the Cuts table")
    for r in cuts:
        if not real_reason(r) and not any(cut_for(s, [r]) for s in lsecs if s not in unaccounted):
            notes.append(f"Cuts table row '{r['section']}' has no data reason (a number or a cause: '0 impressions in 90 days', 'said again', 'out of date')")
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
    line = (f"growth: live {n(lwords)} words -> draft {n(dwords)} ({rng_txt}); {kept} of {earning} earning sections kept; "
            f"{good_cuts} cut{'s' if good_cuts != 1 else ''} with reasons; {qline}")
    return problems, notes, warns, line


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not argv or not Path(argv[-1]).is_dir():
        print("usage: growth research depth-kept <page folder>", file=sys.stderr)
        return 2
    folder = argv[-1]
    cfg = None
    try:
        import config
        proj = config.find_project(Path(folder))
        cfg = config.load_cfg(proj) if proj else None
    except SystemExit:
        cfg = None
    p, nn, w, line = depth_kept_report(folder, cfg)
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
