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
SERP_NAME = re.compile(r"(?i)serp|google|result|urls?\b|addresses|tries|\blog\b")     # a Google result digest is not a rival page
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


def linked_raw(folder, stage_files, drop_serp=False) -> list[tuple[Path, str]]:
    """The saved raw files the stage files link: [(path, the line that links it)], each file once."""
    out, seen = [], set()
    for sf in stage_files:
        for line in Path(sf).read_text(errors="replace").splitlines():
            for name in FILE_RE.findall(re.sub(r"\S+://\S+", " ", line)):
                for p in _resolve(Path(folder), name):
                    if not _in_raw(p) or p.resolve() in seen:
                        continue
                    if drop_serp and SERP_NAME.search(p.name):
                        continue
                    seen.add(p.resolve())
                    out.append((p, line))
    return out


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
    links = linked_raw(folder, files)
    kinds = {k for p, line in links if (k := kind_of(p, line))}
    n = len(links)
    status = next((s for s in (status_of(f) for f in files) if s), "")
    problems, notes = [], []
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


def top_depth(folder) -> tuple[int, int, list[str], list[str]]:
    """(read in full, top pages, problems, notes) from the raw files the stage 3 file links."""
    files = stage_files(folder, 3)
    if not files:
        return 0, 0, ["no stage 3 file (research/stage-3*.md): the top results are read in full at stage 3, and each is saved in research/raw/"], []
    links = linked_raw(folder, files, drop_serp=True)
    if not links:
        return 0, 0, ["the stage 3 file links no saved raw page of a top result; save each rival page in research/raw/ and link it "
                      "(growth research outline <url> --save research/raw)"], []
    thin = [(p, saved.body_words(p)) for p, _ in links]
    thin = [(p, w) for p, w in thin if w < saved.THIN_WORDS]
    notes = [f"{p.name} holds only {w} words of body text: read in full? (headings or excerpts are not a full read)" for p, w in thin]
    problems = []
    total = max(len(links), listed_pages(files))
    if total > len(links):
        notes.append(f"the stage 3 file lists {total} pages but links {len(links)} saved file{'s' if len(links) != 1 else ''}: "
                     "save each top page in its own file in research/raw/ (one file per page) and link it")
    if len(thin) + (total - len(links)) > total * HALF:
        problems.append(f"{len(thin) + total - len(links)} of the {total} top pages are thin or not saved (under {saved.THIN_WORDS} words of "
                        "body text, or no file of their own): the top results were not read in full; read the pages again and save each one's full text")
    return len(links) - len(thin), total, problems, notes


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
    in_title = has_phrase(d["title"], core) or has_phrase(d["seo"], core)
    if not d["title"] and not d["seo"]:
        problems.append(f"the draft's Page details table has no title (H1) or SEO title row: the core search '{core}' cannot be checked")
        return "no", problems, []
    if not in_title:
        problems.append(f"the core search '{core}' is not in the draft's title (H1) or SEO title ('{d['title'][:70]}' / '{d['seo'][:70]}')")
    if not (has_phrase(d["meta"], core) or has_phrase(first_words(draft, d["start"]), core)):
        problems.append(f"the core search '{core}' is in neither the meta description nor the first 100 words of the page")
    return ("yes" if in_title else "no"), problems, []


def depth_report(folder, status_of) -> tuple[list[str], list[str], str]:
    """(problems, notes, the one-line summary) of the depth checks of a page folder."""
    p5, k5, prob5, note5 = stage5_depth(folder, status_of)
    full, total, prob3, note3 = top_depth(folder)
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
        names = re.findall(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", re.sub(r"\.md\b", "", str(t).lower()))
        hit = next((n for n in names if n in known), "")
        if hit:
            return hit
        if t.strip() and not re.fullmatch(r"\[[^\]]*\]", t.strip()):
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
    marked = {int(x) for r in rows for tup in re.findall(r"(?i)\bseed\s*#?(\d+)\b|\bS(\d+)\b", " ".join(str(v) for v in r.values())) for x in tup if x}
    dropped_nums = {int(x) for line in dropped.splitlines() for x in re.findall(r"(?i)\b(?:seed|shape|q|s)\s*\[?#?(\d+)\]?", line)}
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
                   "(keep it with evidence, writing 'seed " + str(n) + "' in its row, or list it under 'Dropped seed questions' with a reason)")
    return out
