"""Depth checks and shape seeds for `growth research reader` (kit 3.6.0). Library; no network.

Two things the reader check could not see before 3.6.0:

1. Thin research that agrees with itself: stage 5 with one or two sources, top pages saved as headings only, the core search
   missing from the page's title. `depth_report` finds these (problems and notes) and prints one summary line.
2. The shape's usual questions (book/page-shapes/<shape>.md) that the reader map neither keeps nor drops: `seed_notes`.

Everything is read from files in the page folder; nothing assumes a country, a language or a product.
"""
from __future__ import annotations

import math
import re
from pathlib import Path

import research_saved as saved

MIN_SOURCES, MIN_KINDS, HALF = 5, 2, 0.5
FILE_RE = re.compile(r"[\w./*?-]+\.(?:md|txt|html)\b")
# a digest of a search engine's result page is not a rival page: decided by the header's Source address (a search address), and,
# when the header has no web address, by a name that STARTS with <date>-google-us / bing-ca / serp (not by any word in the name:
# `growth research outline` names a file after the page's own address, so a Sheets or URL-builder page must stay a page)
SERP_HEAD = re.compile(r"(?i)https?://[^\s]*?(?:google|bing|duckduckgo|yahoo|brave|ecosia)[^\s/]*/(?:search|\?q=|html/?\?)")
SERP_NAME = re.compile(r"(?i)^(?:\d{4}-\d\d-\d\d-)?(?:(?:google|bing)-[a-z]{2}\b|serp\b)|(?:^|-)serp(?:-|\.)")
TRIES_NAME = re.compile(r"(?i)(?:^|[-_ .])(?:attempts?|tries|tried|blocked|not-read|unread)(?:[-_. ]|$)")      # a log of tries, not a page
TRIES_HEAD = re.compile(r"(?i)\b(?:log of (?:tries|attempts)|attempts? log|tries log|blocked read)\b")
NOT_READ_HEAD = re.compile(r"(?i)\bnot read\b")                    # a file that says "not read" and holds almost no text; a source that also lists pages not read is fine
NOT_READ_WORDS = 100
REAL_PAGE_WORDS = 300
SHORT_SHAPES = {"local-page": 120, "help-article": 120, "pricing": 150, "homepage": 150, "definition": 200}   # short by nature: the shape sets the limit
SITE_KINDS = ("saas", "e-commerce", "local service", "b2b services", "publisher", "marketplace")

# the kinds of places stage 5 reads: first match wins (the file name is tried first, then the line that links the file)
KINDS = (("paa", r"people[- ]?also[- ]?ask|\bpaa\b|related[- ]?search"),
         ("volume", r"ahrefs|semrush|keyword|volume|search[- ]?console|gsc|trends"),
         ("email", r"support|sales|e-?mail|ticket|call[- ]?notes?|inbox|chat[- ]?log|rfp|helpdesk"),
         ("reviews", r"review|\bg2\b|capterra|trustpilot|app[- ]?store|play[- ]?store|ratings?"),
         ("forum", r"forum|reddit|quora|stack[- ]?(?:exchange|overflow)|q&a|\bqa\b|question|discourse|spiceworks|hacker|answers"),
         ("thread", r"community|thread|discussion|group|slack|discord|facebook|linkedin|comment"))
KIND_RES = [(k, re.compile(p, re.I)) for k, p in KINDS]


def _bases(folder: Path) -> list[Path]:
    folder = Path(folder)
    bases = [folder / "research", folder / "research" / "raw", folder]
    try:
        from config import find_project
        above = [d for d in folder.resolve().parents if (d / "growth.json").is_file()]
        proj = find_project()
        bases += above[:1] + ([proj] if proj else [])
    except Exception:  # noqa: BLE001
        pass
    return bases


def _resolve(folder: Path, path: str) -> list[Path]:
    """The saved files a name in a stage file stands for: a file name, or a pattern such as raw/2026-12-10-top-*.md. Looked up
    against research/, research/raw/, the page folder, then the project folders; the first place that has any wins."""
    for b in _bases(folder):
        found = sorted(f for f in b.glob(path) if f.is_file()) if re.search(r"[*?]", path) else ([b / path] if (b / path).is_file() else [])
        if found:
            return found
    return []


def _in_raw(p: Path) -> bool:
    return "raw" in p.parts[:-1]


def _split(p: Path):
    return saved.split_saved(saved.read_text(p))


def is_digest(p: Path) -> bool:
    """A saved Google/Bing result page (or a list of result addresses), not a page read: decided by the header's Source address, else by the name."""
    header = _split(p)[0]
    src = next((l for l in header if re.match(r"(?i)^\W*(?:source|url)\b", l)), "")
    if SERP_HEAD.search(src):
        return True
    if re.search(r"https?://", src):
        return False                                    # the header names a real page address: the name does not matter
    return bool(SERP_NAME.search(p.name))


def not_a_source(p: Path, keep_shells: bool = False) -> str:
    """Why a saved file is not a source ('' when it is): an HTTP 4xx or 5xx header, a soft error page or script shell, or a log of tries."""
    text = saved.read_text(p)
    header, titles, body = saved.split_saved(text)
    code = saved.header_status(header)
    if code and code[0] in "45":
        return f"HTTP {code} in its header"
    top_lines = " ".join(l for l in text.splitlines()[:8] if re.match(r"(?i)^\W*(?:source|url|read|fetched|http status|note)\s*:", l))   # header-like lines only
    real_page = re.search(r"https?://", " ".join(header)) and saved.words(body) >= REAL_PAGE_WORDS      # a long page with an address: the name does not matter
    if (TRIES_NAME.search(p.name) and not real_page) or TRIES_HEAD.search(top_lines) or (NOT_READ_HEAD.search(top_lines) and saved.words(body) < NOT_READ_WORDS) or re.match(r"(?i)^\W*(?:log of|tries|attempts?)\b", body.lstrip()[:40]):
        return "a log of tries, not a page read"
    why = saved.soft_error_problem(text, p.name)
    if why:
        if "script-only" in why:
            return "" if keep_shells else "an error page or a script shell (mark a quote file 'excerpt' in its header)"
        return "a page that says not found"
    return ""


LINK_TARGET = re.compile(r"\]\(([^)\s]+)")


def text_mention_only(p: Path, line: str, name: str) -> bool:
    """True when `name` stands in a prose line (not a table row, not a markdown link target) AND the file is not one saved page
    (a combined notes or outlines file): such a mention is talk about the file, not a link to a page that was read. The caller uses it
    only when the stage file links its top pages some other way; a stage file that names ONLY a combined file in a sentence is
    pointing at where the pages are, so that file is still split into its pages."""
    if line.lstrip().startswith("|") or any(name in t for t in LINK_TARGET.findall(line)):
        return False
    header, _, body = _split(p)
    return bool(page_blocks(body)) or not one_address(header)


def has_linked_raw(folder, stage_files) -> bool:
    """True when a stage file links a saved raw file in a table row or as a markdown link (not only in a sentence)."""
    for sf in stage_files:
        for line in Path(sf).read_text(errors="replace").splitlines():
            if not (line.lstrip().startswith("|") or LINK_TARGET.search(line)):
                continue
            if any(_in_raw(p) and not is_digest(p) for name in FILE_RE.findall(re.sub(r"\S+://\S+", " ", line)) for p in _resolve(Path(folder), name)):
                return True
    return False


def linked_raw(folder, stage_files, drop_serp=False, left_out=None, keep_shells=False, plain_text_ok=True) -> list[tuple[Path, str]]:
    """The saved raw files the stage files link that are sources: [(path, the line that links it)], each file once. A file that is
    not a source (an error page, a log of tries) is left out and added to `left_out` as (path, why); with drop_serp a search
    result digest is left out too (silently: it is expected there). With keep_shells a short page saved as a full read stays in
    (the top pages check judges its words itself)."""
    out, seen, mentioned = [], set(), {}
    for sf in stage_files:
        for line in Path(sf).read_text(errors="replace").splitlines():
            for name in FILE_RE.findall(re.sub(r"\S+://\S+", " ", line)):
                for p in _resolve(Path(folder), name):
                    if not _in_raw(p) or p.resolve() in seen:
                        continue
                    if drop_serp and is_digest(p):
                        seen.add(p.resolve())
                        continue
                    if not plain_text_ok and text_mention_only(p, line, name):
                        mentioned[p.resolve()] = p                     # named in a sentence: it may still be linked further down
                        continue
                    seen.add(p.resolve())
                    why = not_a_source(p, keep_shells)
                    if why:
                        if left_out is not None:
                            left_out.append((p, why))
                        continue
                    out.append((p, line))
    if left_out is not None:                                           # only a file that was never linked is left out for being talked about
        left_out += [(p, "named in the text, not linked, and not one saved page: a notes file is not a top page") for r, p in mentioned.items() if r not in seen]
    return out


def left_out_note(left_out) -> list[str]:
    return ["left out of the count (not sources): " + "; ".join(f"{p.name} ({why})" for p, why in left_out)] if left_out else []


def kind_of(path: Path, line: str = "") -> str:
    for text in (path.name, line):
        for k, rx in KIND_RES:
            if rx.search(text):
                return k
    return ""


def stage_files(folder, n: int) -> list[Path]:
    r = Path(folder) / "research"
    return sorted(f for f in r.glob(f"stage-{n}*.md") if not re.match(rf"stage-{n}b", f.name)) if r.is_dir() else []


# ---- stage 5 and the top pages ----------------------------------------------------------------------------------------------
def stage5_depth(folder, status_of) -> tuple[int, int, list[str], list[str]]:
    """(sources, kinds, problems, notes). A source is a saved raw file the stage 5 file links; a kind is a kind of place."""
    files = stage_files(folder, 5)
    out_of = []
    links = linked_raw(folder, files, left_out=out_of)
    kinds = {k for p, line in links if (k := kind_of(p, line))}
    n = len(links)
    status = next((s for s in (status_of(f) for f in files) if s), "")
    problems, notes = [], left_out_note(out_of)
    if files and (n < MIN_SOURCES or len(kinds) < MIN_KINDS):
        msg = (f"stage 5 links {n} saved sources of {len(kinds)} kinds ({', '.join(sorted(kinds)) or 'none'}); it needs at least "
               f"{MIN_SOURCES} sources from {MIN_KINDS} kinds of places (forum or Q&A, reviews, community thread, support or sales "
               "email, People also ask, search volumes), each saved in research/raw/ and linked from the stage 5 file")
        if status == "done":
            problems.append(msg)
        else:
            notes.append(msg + (f" (allowed for now: Status is '{status}')" if status else " (the file has no Status line)"))
    return n, len(kinds), problems, notes


def listed_pages(files) -> int:
    """How many top pages the stage 3 files list: the rows of their first table whose first cell is a number (1, 2, ...)."""
    best = 0
    for f in files:
        n, in_table = 0, False
        for line in Path(f).read_text(errors="replace").splitlines():
            if line.lstrip().startswith("|"):
                in_table = True
                c = [x.strip() for x in line.strip().strip("|").split("|")]
                n += 1 if c and re.fullmatch(r"\d{1,2}", c[0]) else 0
            elif in_table:
                break
        best = max(best, n)
    return best


NUM_HEAD = re.compile(r"^(#{1,4})\s*(\d{1,2})[.):]\s+(.+?)\s*$")
URL_LINE = re.compile(r"^\s*[-*]?\s*(?:URL|Address)\s*:\s*https?://\S+", re.I)
OURS = re.compile(r"(?i)^\W*(?:ours?\b|our (?:page|site)\b)")


def page_blocks(body: str) -> list[tuple[str, int]]:
    """The pages inside ONE combined file: [(name, words)] of its numbered headings ('## 3. Rival, title') or, when it has none, of
    its 'URL: https://...' lines; [] when the file holds one page (fewer than two blocks, or numbered headings with no address: the
    steps or examples of one article are not pages). The words of a block run from its heading
    to the next heading of the same or a higher level. A block named 'Ours' is the project's own page and is not counted."""
    lines = body.splitlines()
    heads = [(i, len(m.group(1)), m.group(3)) for i, l in enumerate(lines) if (m := NUM_HEAD.match(l))]
    blocks = []
    if len(heads) >= 2:
        for i, lvl, name in heads:
            end = next((j for j in range(i + 1, len(lines)) if re.match(rf"^#{{1,{lvl}}}\s", lines[j])), len(lines))
            chunk = lines[i + 1:end]
            has_url = bool(re.search(r"https?://", name + " " + " ".join(chunk[:8])))
            blocks.append((name, saved.words("\n".join(chunk)), has_url))
        if sum(1 for b in blocks if b[2]) * 2 <= len(blocks):          # numbered sections of ONE page (examples, steps), not pages
            blocks = []
        blocks = [b[:2] for b in blocks]
    else:
        urls = [i for i, l in enumerate(lines) if URL_LINE.match(l)]
        if len(urls) >= 2:
            for k, i in enumerate(urls):
                end = urls[k + 1] if k + 1 < len(urls) else len(lines)
                blocks.append((re.sub(r"(?i)^\W*(?:url|address)\s*:\s*", "", lines[i]).strip()[:60], saved.words("\n".join(lines[i + 1:end]))))
    return [(n, w) for n, w in blocks if not OURS.match(n)] if len(blocks) >= 2 else []


def _shape_line(text: str) -> str:
    m = re.search(r"(?im)^[\s>*-]*\**\s*shape\s*\**\s*:\s*\**\s*(.*)$", text)
    return m.group(1).strip() if m else ""


def thin_limit(folder, field=None) -> tuple[int, str]:
    """(words under which a rival page is thin, the shape): 300, or the shape's own limit for a shape that is short by nature
    (local, help, pricing, homepage, definition). The shape comes from the reader map, the brief, or the stage 3 file."""
    try:
        shape = shape_name(folder, field or (lambda t, n: _shape_line(t)))
    except Exception:  # noqa: BLE001  no kit book next to this tool: no shape, the default limit
        shape = ""
    if not shape:
        for f in stage_files(folder, 3):
            shape = _shape_line(Path(f).read_text(errors="replace")).lower().replace(".md", "").strip(" `*_[]()")
            if shape:
                break
    return SHORT_SHAPES.get(shape, saved.THIN_WORDS), shape


def one_address(header: list[str]) -> bool:
    """The header names exactly one web address as its Source (or URL): a saved page, not notes about several pages."""
    urls = {u.rstrip(".,;)") for l in header if re.match(r"(?i)^\W*(?:source|url)\b", l) for u in re.findall(r"https?://\S+", l)}
    return len(urls) == 1


def top_depth(folder, field=None) -> tuple[int, int, list[str], list[str]]:
    """(read in full, top pages, problems, notes) from the raw files the stage 3 file links. A page counts as read in full when its
    own saved file (header with ONE Source address, then the page text) holds at least the shape's thin limit in words (300 by
    default) or its header says 'Read in full: yes' (a short page read whole, which `growth research outline` writes). A combined file
    counts toward the total as the pages its numbered headings (or URL lines) split it into, but never as a full read: outlines, notes
    and summaries are not page text. A file with no single Source address is one page, not read in full."""
    files = stage_files(folder, 3)
    if not files:
        return 0, 0, ["no stage 3 file (research/stage-3*.md): the top results are read in full at stage 3, and each is saved in research/raw/"], []
    out_of: list = []
    links = linked_raw(folder, files, drop_serp=True, left_out=out_of, keep_shells=True, plain_text_ok=not (listed_pages(files) and has_linked_raw(folder, files)))
    notes = left_out_note(out_of)
    if not links:
        return 0, 0, ["the stage 3 file links no saved raw page of a top result; save each rival page in research/raw/ and link it "
                      "(growth research outline <url> --save research/raw)"], notes
    limit, shape = thin_limit(folder, field)
    pages, split = [], False                                 # (name, words, read in full)
    for p, _ in links:
        text = saved.read_text(p)
        header, _, body = saved.split_saved(text)
        blocks = page_blocks(body)
        if blocks:
            split = True
            pages += [(f"{p.name} > {n}", w, False) for n, w in blocks]
            notes.append(f"{p.name} holds {len(blocks)} pages in one combined file: outlines, notes and summaries are not a full read; "
                         "save each page's full text in its own file in research/raw/ (growth research outline <url> --save research/raw)")
            continue
        n_words = saved.words(body)
        if not one_address(header):
            pages.append((p.name, n_words, False))
            notes.append(f"{p.name} is not one saved page (its header has no single Source address): notes or an outline, not a full read; "
                         "save each page's text in its own file with its Source address, read date and HTTP status")
        else:
            pages.append((p.name, n_words, saved.declared_full(header) or n_words >= limit))
    thin = [(n, w) for n, w, ok in pages if not ok and "> " not in n and w < limit]
    why = f" (under {limit} words is thin for a '{shape}' page)" if limit != saved.THIN_WORDS else ""
    notes += [f"{n} holds only {w} words of body text: read in full?{why} (headings or excerpts are not a full read; a short page read whole "
              "gets the header line 'Read in full: yes (N words)', which growth research outline writes)" for n, w in thin]
    unread = sum(1 for _, _, ok in pages if not ok)
    listed = listed_pages(files)
    problems = []
    if not listed and not split and len(pages) < 3:
        problems.append(f"cannot count the top pages: the stage 3 file has no numbered table (rank | full address | raw file) and links only "
                        f"{len(pages)} saved file{'s' if len(pages) != 1 else ''} with no '## 1. Page' blocks; list every top result in a table "
                        "and save each page in its own file in research/raw/")
        return len(pages) - unread, len(pages), problems, notes
    total = max(len(pages), listed)
    if total > len(pages):
        notes.append(f"the stage 3 file lists {total} pages but links {len(pages)} saved page{'s' if len(pages) != 1 else ''}: "
                     "save each top page in its own file in research/raw/ (one file per page) and link it")
    if unread + (total - len(pages)) > total * HALF:
        problems.append(f"{unread + total - len(pages)} of the {total} top pages are thin or not saved (under {limit} words of "
                        "body text, notes or an outline instead of the page text, or no file of their own): the top results were not read in full; "
                        "read the pages again and save each one's full text")
    return len(pages) - unread, total, problems, notes


# ---- the core search on the page --------------------------------------------------------------------------------------------
SMALL = {"a", "an", "the", "of", "for", "to", "in", "on", "at", "by", "and", "or", "with", "is", "are", "your", "you", "my", "our", "how", "do", "does", "what"}


def _toks(s: str) -> list[str]:
    """Lower-case words without small words; a plural 's' is folded (alerts = alert)."""
    out = []
    for w in re.findall(r"[^\W_]+", str(s).lower()):
        if w in SMALL:
            continue
        out.append(w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w)
    return out


def core_variants(core: str) -> list[str]:
    """The searches a 'Core search' cell holds: 'a / b' (also 'a | b' and 'a ; b') are variants of one search, and any of them may be on
    the page. 'or', 'vs', 'and' and a comma are part of ONE phrase ('porcelain or composite crowns' must match as a whole)."""
    return [v.strip() for v in re.split(r"\s+/\s+|\s*\|\s*|\s*;\s*", core) if v.strip()] or [core]


def has_core(text: str, core: str) -> bool:
    return any(has_phrase(text, v) for v in core_variants(core))


def has_phrase(text: str, phrase: str) -> bool:
    """The phrase's words appear in the text, in the same order, side by side (small words ignored, case ignored)."""
    p, t = _toks(phrase), _toks(text)
    return bool(p) and any(t[i:i + len(p)] == p for i in range(len(t) - len(p) + 1))


def _cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def table_value(text: str, *labels: str) -> str:
    """The value cell of the first table row whose label (first cell, markup removed) starts with one of the labels."""
    for line in text.splitlines():
        if not line.lstrip().startswith("|"):
            continue
        c = _cells(line)
        if len(c) >= 2 and re.sub(r"[*_`]", "", c[0]).strip().lower().startswith(tuple(l.lower() for l in labels)):
            return c[1]
    return ""


def core_search(brief_text: str) -> str:
    """The core search from BRIEF.md's 'Core search' row: the first bold phrase, else the words before the first bracket or ';'."""
    cell = table_value(brief_text, "core search")
    if not cell:
        return ""
    m = re.search(r"\*\*(.+?)\*\*", cell)
    if m:
        return m.group(1).strip()
    return re.split(r"\s[(—-]\s?|;|\(", re.sub(r"[`\"“”]", "", cell))[0].strip()


def draft_details(draft: str) -> dict:
    """{'title': H1 row, 'seo': SEO title row, 'meta': meta description row, 'start': index of the first line of the page itself}."""
    lines = draft.splitlines()
    start = 0
    for n, l in enumerate(lines[:40]):
        if re.match(r"(?i)^#{1,2}\s+page details", l):
            for i in range(n + 1, min(len(lines), n + 60)):
                if re.fullmatch(r"\s*---+\s*", lines[i]):
                    start = i + 1
                    break
            break
    head = "\n".join(lines[:start])
    return {"title": table_value(head, "title", "h1", "page title"), "seo": table_value(head, "seo title"),
            "meta": table_value(head, "meta description", "meta"), "start": start}


def first_words(draft: str, start: int, n: int = 100) -> str:
    """The first n words of the page's own text (headings and table rows left out)."""
    body = [l for l in draft.splitlines()[start:] if l.strip() and not l.lstrip().startswith(("#", "|", ">", "---"))]
    return " ".join(" ".join(body).split()[:n])


def core_problems(folder) -> tuple[str, list[str], list[str]]:
    """(yes|no|n/a, problems, notes): the core search is in the title or SEO title AND in the meta description or the first 100 words."""
    folder = Path(folder)
    draft_f, brief_f = folder / "page-draft.md", folder / "BRIEF.md"
    if not draft_f.is_file():
        return "n/a", [], []
    if not brief_f.is_file():
        return "n/a", [], ["no BRIEF.md: the core search cannot be read, so it is not checked on the page"]
    core = core_search(brief_f.read_text(errors="replace"))
    if not core:
        return "n/a", [], ["BRIEF.md has no 'Core search' row in its 'Page to make' table: the core search is not checked on the page"]
    draft = draft_f.read_text(errors="replace")
    d = draft_details(draft)
    problems = []
    in_title = has_core(d["title"], core) or has_core(d["seo"], core)
    if not d["title"] and not d["seo"]:
        problems.append(f"the draft's Page details table has no title (H1) or SEO title row: the core search '{core}' cannot be checked")
        return "no", problems, []
    if not in_title:
        problems.append(f"the core search '{core}' is not in the draft's title (H1) or SEO title ('{d['title'][:70]}' / '{d['seo'][:70]}')")
    if not (has_core(d["meta"], core) or has_core(first_words(draft, d["start"]), core)):
        problems.append(f"the core search '{core}' is in neither the meta description nor the first 100 words of the page")
    return ("yes" if in_title else "no"), problems, []


def depth_report(folder, status_of, field=None) -> tuple[list[str], list[str], str]:
    """(problems, notes, the one-line summary) of the depth checks of a page folder."""
    p5, k5, prob5, note5 = stage5_depth(folder, status_of)
    full, total, prob3, note3 = top_depth(folder, field)
    core, probc, notec = core_problems(folder)
    line = (f"depth: stage 5 {p5} sources / {k5} kinds; top pages read in full {full} of {total}; core search in title: {core}")
    return prob5 + prob3 + probc, note5 + note3 + notec, line


# ---- the shape's seed questions ---------------------------------------------------------------------------------------------
def shapes_dir() -> Path:
    from config import BOOK
    return Path(BOOK) / "page-shapes"


def shape_questions(shape: str) -> list[str]:
    """The numbered questions of the shape file's 'shape-questions' block ([] when there is no such file or block)."""
    f = shapes_dir() / f"{shape}.md"
    if not f.is_file():
        return []
    m = re.search(r"(?s)<!--\s*shape-questions\s*-->(.*?)<!--\s*/shape-questions\s*-->", f.read_text(errors="replace"))
    return [re.sub(r"^\s*\d+[.)]\s*", "", l).strip() for l in (m.group(1) if m else "").splitlines() if re.match(r"^\s*\d+[.)]\s", l)]


def _match_known(text: str, known: set[str]) -> str:
    """A shape file name inside free text: 'use-case-page', 'Use-case landing page (7 of 9)' or 'guide' all name a shape. The words are
    joined with hyphens; a whole name wins, then a name without its last word ('use-case' for use-case-page)."""
    tokens = re.findall(r"[a-z0-9]+", re.sub(r"\([^)]*\)|\.md\b", " ", str(text).lower()))
    def seq(name: str) -> bool:
        parts = name.split("-")
        return any(tokens[i:i + len(parts)] == parts for i in range(len(tokens) - len(parts) + 1))
    for name in sorted(known, key=len, reverse=True):
        if seq(name):
            return name
    for name in sorted(known, key=len, reverse=True):
        short = name.rsplit("-", 1)[0] if name.count("-") >= 1 and name.rsplit("-", 1)[1] in ("page", "article") else ""
        if short and seq(short):
            return name
    return ""


def shape_name(folder, field) -> str:
    """The shape the reader map ('Shape:' line) or the brief ('Shape' row) names: a shape file name, link markup removed. '' if none."""
    folder = Path(folder)
    texts = []
    mp = folder / "research" / "reader-map.md"
    if mp.is_file():
        texts.append(field(mp.read_text(errors="replace"), "Shape"))
    bf = folder / "BRIEF.md"
    if bf.is_file():
        texts.append(table_value(bf.read_text(errors="replace"), "shape", "the shape", "page shape"))
    known = {f.stem for f in shapes_dir().glob("*.md") if f.stem != "README"} if shapes_dir().is_dir() else set()
    for t in texts:
        hit = _match_known(t, known)
        if hit:
            return hit
        if t.strip() and not re.fullmatch(r"\[[^\]]*\]", t.strip()):
            names = re.findall(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", re.sub(r"\.md\b", "", str(t).lower()))
            return names[0] if names else ""
    return ""


STOP = {"that", "this", "with", "what", "does", "have", "from", "your", "they", "them", "will", "would", "could", "should", "about", "into",
        "when", "where", "which", "there", "their", "been", "need", "much", "many", "first", "before", "after", "also", "make", "work"}


def _content(s: str) -> set[str]:
    s = re.sub(r"\[[^\]]*\]", " ", str(s).lower())
    return {w[:-1] if w.endswith("s") and not w.endswith("ss") else w
            for w in re.findall(r"[^\W_]+", s) if len(w) > 3 and w not in STOP}


def dropped_text(map_text: str) -> str:
    """The lines under a 'Dropped seed questions' heading (or label), up to the next heading."""
    m = re.search(r"(?im)^.*dropped\s+seed\s+questions?.*$", map_text)
    if not m:
        return ""
    rest = map_text[m.end():]
    nxt = re.search(r"(?m)^#{1,6}\s", rest)
    return rest[:nxt.start()] if nxt else rest


SEP = r"(?:\s*(?:,|;|/|&|\band\b|\bor\b|\bto\b|-|–)\s*)"
BARE_END = r"(?=\s*(?:[,;:/&)\].]|\band\b|\bor\b|\bto\b|-|–|dropped\b|kept\b|covered\b|$))"


def seed_numbers(text: str, words: str = "seeds?") -> set[int]:
    """The seed numbers a text names: 'seed 3', 'seed #3', 'seeds 9, 12', 'seed 9, seed 12', 'seeds 9 and 12', 'seeds 9/12', 'seeds 9-12' (a range).
    A bare number after a separator counts only when it ends the list ('seeds 9, 12)', 'seeds 9, 12: why'), so 'seed 3, 10DLC' or
    'seed 5, 40 messages' name one seed."""
    out: set[int] = set()
    first = rf"\b(?:{words})\s*#?\s*(\d+)(?![\w.]|\.\d)"
    nxt = rf"{SEP}(?:(?:{words})\s*#?\s*(\d+)(?![\w.]|\.\d)|(\d+)(?![\w]){BARE_END})"
    for m in re.finditer(first, text, re.I):
        nums, pos, prev = [int(m.group(1))], m.end(), m.group(0)
        while True:
            n = re.compile(nxt, re.I).match(text, pos)
            if not n:
                break
            sep = text[pos:n.start(1) if n.group(1) else n.start(2)]
            v = int(n.group(1) or n.group(2))
            if re.search(r"(?i)(?:-|–|\bto\b)\s*(?:" + words + r")?\s*#?\s*$", sep) and 0 < v - nums[-1] < 30:
                nums += list(range(nums[-1] + 1, v + 1))
            else:
                nums.append(v)
            pos = n.end()
        out.update(nums)
    return out


def seed_notes(folder, field, rows) -> list[str]:
    """One note per seed question of the named shape that the map neither keeps (a row whose question says the same, or names
    'seed N') nor lists as dropped ('Q3 dropped: reason', 'seed 3' or the question's words)."""
    folder = Path(folder)
    shape = shape_name(folder, field)
    mp = folder / "research" / "reader-map.md"
    if not mp.is_file():
        return []
    if not shape:
        return ["the reader map has no 'Shape:' line (and the brief names none): name the page's shape from stage 3 "
                "(a file name in book/page-shapes/) so the shape's usual questions can seed the map"]
    seeds = shape_questions(shape)
    if not seeds:
        return [f"the shape '{shape}' has no file or no question block in book/page-shapes/: name an existing shape (or say what is missing)"]
    text = mp.read_text(errors="replace")
    dropped = dropped_text(text)
    marked = seed_numbers(" ".join(str(v) for r in rows for v in r.values())) | {int(x) for r in rows for x in re.findall(r"\bS(\d+)\b", " ".join(str(v) for v in r.values()))}
    dropped_nums = seed_numbers(dropped, "seeds?|q")
    row_words = [_content(r["question"]) for r in rows]
    drop_words = [_content(l) for l in dropped.splitlines() if l.strip()]
    out = []
    for n, q in enumerate(seeds, 1):
        want = _content(q)
        need = max(1, math.ceil(len(want) * 0.5))
        if n in marked or n in dropped_nums or not want:
            continue
        if any(len(want & w) >= need for w in row_words + drop_words):
            continue
        out.append(f"seed question not covered: shape '{shape}' question {n} \"{q}\" is neither in the map nor listed as dropped "
                   "(keep it with evidence: write 'seed " + str(n) + "' in the question cell of its row, for example '... (seed " + str(n) + ")', "
                   "or list it under 'Dropped seed questions' with a reason; a row whose question uses the seed's own words also counts)")
    return out
