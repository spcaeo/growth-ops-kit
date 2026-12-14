"""Reading a page draft as an editor does (kit 3.8.0). Library; no network, nothing assumes a country or a product. Dates are read in English: month names ("Dec. 9, 2026", "9 December 2026"), ISO
(2026-12-09) and numeric (12/09/2026, read month first unless growth.json says the market writes the day first; 25/12/2026 is always day first).

Shared by the editor checks (research_editor.py), the rule-source detector (research_rules.py) and the changes sweep
(research_fresh.py): where the page body starts (after the H1; the "Page details" table before it is not the page), the kind of
every line (heading, list item, table row, code, prose), sentences, word tokens and the dates a page says it was checked on.
"""
from __future__ import annotations

import contextlib
import datetime as dt
import re
from dataclasses import dataclass, field

MONTHS = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6, "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12}
MON = r"(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\.?"
YEAR = r"((?:19|20)\d\d)"
DATE_RES = (
    ("md", re.compile(rf"\b{MON}\s+(\d{{1,2}})(?:st|nd|rd|th)?(?!\d)(?:,?\s+{YEAR}\b)?")),
    ("dm", re.compile(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+{MON}(?:,?\s+{YEAR}\b)?")),
    ("my", re.compile(rf"\b{MON}\s+{YEAR}\b")),
    ("iso", re.compile(r"\b((?:19|20)\d\d)-(\d\d)-(\d\d)\b")),
    ("num", re.compile(r"(?<![\d/.])(\d{1,2})[/.](\d{1,2})[/.]((?:19|20)\d\d)\b")),
)
DAY_FIRST = False                  # 12/09/2026 is 12 September when true; set from the project's market by set_day_first


@contextlib.contextmanager
def day_first_for(cfg):
    """Read numeric dates the way this project's market writes them, and put the setting back afterwards (one folder's market never leaks into the next)."""
    global DAY_FIRST
    before = DAY_FIRST
    set_day_first(cfg)
    try:
        yield
    finally:
        DAY_FIRST = before


def set_day_first(cfg) -> None:
    """Numeric dates are read day first when growth.json market.country (or the first market.locales entry, e.g. en-GB) is outside the US and Canada."""
    global DAY_FIRST
    m = cfg.get("market") if isinstance(cfg, dict) else None
    m = m if isinstance(m, dict) else {}
    loc = m.get("country") or ""
    if not loc:
        locs = m.get("locales")
        first = locs[0] if isinstance(locs, list) and locs else {}
        loc = first.get("locale", "") if isinstance(first, dict) else str(first)
    code = str(loc).replace("_", "-").split("-")[-1].upper()
    DAY_FIRST = len(code) == 2 and code not in ("US", "CA", "PH")


LINK_RE = re.compile(r"\[([^\]]*)\]\(([^)\s]*)[^)]*\)")
FENCE_RE = re.compile(r"^\s*(```|~~~)")
LIST_RE = re.compile(r"^\s*(?:[-*+]|\d{1,3}[.)])\s+(.*)$")
SECTION_LINKS = re.compile(r"(?i)^\W*(sources?|references?|keep reading|read more|related\b.*|further reading|see also|more reading|learn more)\W*$")


@dataclass
class L:
    n: int                      # line number in the file (1-based)
    text: str
    kind: str                   # h1 h2 h3 table list prose blank code fence
    sec: int = 0                # 0 = above the first H2 (the intro), n = the n-th H2
    title: str = ""             # the H2 this line is under ('' in the intro)
    head: bool = False          # a table header or separator row
    para: int = 0               # lines of one paragraph, list or table share a number


def body_lines(text: str) -> list[L]:
    """The page's lines after its H1, each with its kind and section. A leading Page details table (before the H1) is not part of the page;
    a draft with no H1 starts after the --- line that ends that table, or at the top."""
    raw = text.splitlines()
    start, fenced = 0, False
    for i, l in enumerate(raw):
        if FENCE_RE.match(l):
            fenced = not fenced
        if not fenced and re.match(r"^#\s+\S", l) and not re.match(r"(?i)^#\s+page details\b", l):
            start = i + 1
            break
    else:
        for i, l in enumerate(raw[:40]):
            if re.match(r"(?i)^#{1,2}\s+page details", l):
                for j in range(i + 1, min(len(raw), i + 60)):
                    if re.fullmatch(r"\s*---+\s*", raw[j]):
                        start = j + 1
                        break
                break
    out: list[L] = []
    sec, title, fenced, para, prev = 0, "", False, 0, "blank"
    for i in range(start, len(raw)):
        l = raw[i]
        if FENCE_RE.match(l):
            fenced = not fenced
            out.append(L(i + 1, l, "fence", sec, title, para=para))
            para += 1
            prev = "blank"
            continue
        if fenced:
            out.append(L(i + 1, l, "code", sec, title, para=para))
            continue
        m = re.match(r"^(#{1,6})\s+(.*\S)\s*$", l)
        if m:
            lvl = len(m.group(1))
            if lvl == 2:
                sec, title = sec + 1, m.group(2)
            out.append(L(i + 1, l, "h2" if lvl == 2 else "h3" if lvl >= 3 else "h1", sec, title if lvl != 2 else m.group(2)))
            para += 1
            prev = "blank"
            continue
        if not l.strip():
            out.append(L(i + 1, l, "blank", sec, title))
            para += 1
            prev = "blank"
            continue
        kind = "table" if l.lstrip().startswith("|") else "list" if LIST_RE.match(l) else "prose"
        if kind != prev and prev != "blank" and not (kind == "prose" and prev == "list" and l.startswith((" ", "\t"))):
            para += 1                                         # a table, a list and a paragraph never share a paragraph number
        head = kind == "table" and bool(re.fullmatch(r"\s*\|?[\s:|-]+\|?\s*", l))
        out.append(L(i + 1, l, kind, sec, title, head=head, para=para))
        prev = kind
    heads = [k for k, x in enumerate(out) if x.kind == "table"]
    for k in heads:                                           # the row above a separator row is the header row
        if out[k].head and k > 0 and out[k - 1].kind == "table":
            out[k - 1].head = True
    return out


def strip_md(s: str) -> str:
    """Plain words: link text kept, link addresses, emphasis marks, code ticks and html tags removed."""
    s = LINK_RE.sub(r"\1", s)
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"[*_`#>]+", "", s).strip()


def cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


ABBR = {"vs", "etc", "e.g", "i.e", "inc", "ltd", "co", "no", "st", "dr", "mr", "ms", "mrs", "fla", "cal", "tex", "okla", "va", "md", "wash", "ill", "mass",
        "stat", "sec", "art", "fig", "approx", "jan", "feb", "mar", "apr", "jun", "jul", "aug", "sep", "sept", "oct", "nov", "dec", "u.s", "d.c", "u.k", "u.s.c", "c.f.r", "s.c", "o.s", "stats", "para", "pp", "vol", "ch"}


def sentences(text: str) -> list[str]:
    """Sentences of one line or paragraph (an abbreviation such as U.S. or Fla. does not end one)."""
    text = re.sub(r"\s+", " ", text.strip())
    out, cur = [], 0
    for m in re.finditer(r"[.!?]+[\"')\]*]*\s+(?=[\"'(\[*A-Z0-9])", text):
        before = text[cur:m.start()].split()
        word = before[-1].lower() if before else ""
        if len(word.strip("*_`([\"'")) == 1 or word.strip("*_`([\"'") in ABBR:
            continue
        out.append(text[cur:m.end()].strip())
        cur = m.end()
    tail = text[cur:].strip()
    if tail:
        out.append(tail)
    return out


SMALL = set("""a an the and or but nor so yet of to in on at by for with from into onto over under about as is are was were be been being am it its this that these those
there their them they you your we our us he she his her i me my do does did done have has had having can could will would shall should may might must not no
if then than when where which who whom whose what why how also just only any all each every both either neither such very more most less much many some other another
same own out up down off again once here per via vs get gets got make makes made""".split())


def stem(w: str) -> str:
    if w.endswith("ies") and len(w) > 4:
        return w[:-3] + "y"
    if w.endswith("s") and not w.endswith(("ss", "us", "is")) and len(w) > 3:
        w = w[:-1]
    for suf in ("ing", "ed"):
        if w.endswith(suf) and len(w) > len(suf) + 3:
            return w[:-len(suf)]
    return w


def words(s: str) -> list[str]:
    return re.findall(r"[^\W_]+(?:['’-][^\W_]+)*", strip_md(s).lower())


def content(s: str) -> frozenset[str]:
    """The content words of a sentence, simply stemmed: what two sentences are compared by."""
    return frozenset(stem(w) for w in words(s) if w not in SMALL and not w.isdigit() and len(w) > 1)


def jaccard(a, b) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def slug(heading: str) -> str:
    s = re.sub(r"[^\w\s-]", "", strip_md(heading).lower())
    return re.sub(r"\s", "-", s.strip())


# ---- dates a page claims ----------------------------------------------------------------------------------------------------
def date_at(s: str, pos: int, today: dt.date) -> tuple[dt.date, int, bool] | None:
    """A date that STARTS at s[pos]: (the day, where it ends, whether the text gave a day). A month and year alone is the 1st of that
    month (never later than a check made in it); a date with no year is the latest such date not after today (plus 30 days)."""
    for kind, rx in DATE_RES:
        m = rx.match(s, pos)
        if not m:
            continue
        try:
            if kind == "iso":
                return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3))), m.end(), True
            if kind == "num":
                a, b, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
                day, mon = (a, b) if (a > 12 or (DAY_FIRST and b <= 12)) else (b, a)
                return dt.date(y, mon, day), m.end(), True
            if kind == "my":
                return dt.date(int(m.group(2)), MONTHS[m.group(1)[:3].lower()], 1), m.end(), False
            mon, day, yr = (m.group(1), m.group(2), m.group(3)) if kind == "md" else (m.group(2), m.group(1), m.group(3))
            mo = MONTHS[mon[:3].lower()]
            if not yr:
                d = dt.date(today.year, mo, int(day))
                return (d if d <= today + dt.timedelta(days=30) else dt.date(today.year - 1, mo, int(day))), m.end(), True
            return dt.date(int(yr), mo, int(day)), m.end(), True
        except ValueError:
            continue
    return None


def all_dates(s: str, today: dt.date) -> list[tuple[int, int]]:
    """The spans (start, end) of every date written in s: used to keep a day's year from being read as a lone year."""
    spans = []
    for kind, rx in DATE_RES:
        for m in rx.finditer(s):
            if date_at(s, m.start(), today):
                spans.append((m.start(), m.end()))
    return spans


KEY = re.compile(r"(?i)\b(?:(?:last\s+)?(?:re-?)?(?:fact[\s-]?checked|checked|reviewed|updated|verified|confirmed)|(?:current\s+)?as\s+of)\b")
AFTER = re.compile(r"[\s:,—–-]*(?:again\b[\s:,—–-]*)?(?:(?:(?:\w+\s+){0,3}?(?:on|in|at)|the|date)\b[\s:,—–-]*)?")
PAGE = r"(?:this\s+(?:page|guide|article|post|checklist|list)|everything(?:\s+(?:here|on\s+this\s+page))?|all\s+(?:the\s+)?(?:rules|facts|information|laws|figures)(?:\s+(?:here|on\s+this\s+page))?|(?:the\s+)?(?:rules|facts|information|content|figures|numbers|laws|links|sources)\s+(?:here|on\s+this\s+page))"
SELF = re.compile(r"(?i)\b(?:" + PAGE + r"|(?:information|content|facts|rules)\s+(?:here\s+)?(?:is\s+|are\s+)?(?:current|accurate|correct)\s+as\s+of|up[\s-]to[\s-]date)\b")
BE = r"(?:was|were|is|are|has\s+been|have\s+been|been|be|being)\s+(?:\w+\s+)?"
PASSIVE = re.compile(r"(?i)\b" + PAGE + r"\s+" + BE + r"$")                       # "this guide was ...", "the rules here were ..."
GENERIC_PASSIVE = re.compile(r"(?i)\b(?:[A-Za-z]+\s+)?(?:rules|facts|laws|figures|numbers|links|sources)\s+" + BE + r"$")   # "the US rules were checked ..." (an editor's verb only)
FIRST_PERSON = re.compile(r"(?i)\b(?:we|i|our\s+(?:team|editors?|staff|writers?|reviewers?)|the\s+editors?)\s+(?:(?:last|also|have|just|again)\s+)*$")
EDITOR_VERB = re.compile(r"(?i)^(?:last\s+)?(?:re-?)?(?:fact[\s-]?checked|checked|reviewed|verified)$")
CLAUSE = re.compile(r"[;]|,\s+(?:and|but|while|so)\s+|\s+(?:and|but)\s+(?=the\b|we\b|all\b)")


def _clause(sent: str, pos: int) -> str:
    """The part of a sentence between its clause breaks (; or ', and ') that holds position pos."""
    start = 0
    for m in CLAUSE.finditer(sent):
        if m.end() <= pos:
            start = m.end()
        elif m.start() >= pos:
            return sent[start:m.start()]
    return sent[start:]


def date_claims(lines: list[L], today: dt.date) -> list[dict]:
    """Every place the page's prose says when THE PAGE was checked. It counts only when it is about the page: a stand-alone stamp ("Checked
    December 9, 2026.", "Fact-checked Dec 3", "Information current as of Dec. 9, 2026."), "we / our team checked <date>", a passive whose subject is the
    page ("this guide was reviewed on ...", "the rules here were checked ..."), a checked/reviewed/verified passive on plain rules ("the US rules were
    checked on ..."), or a clause about this page or everything here ("Everything here is as of December 3"). "The FCC confirmed on January 24, 2025", "The rule
    was updated in April 2025" and "As of January 27, 2025, the rule says" date a rule, not the page. A table (a dated "what changed" list), code and the Page
    details block are not read; a date after today is a rule's start, not a check."""
    out = []
    for x in lines:
        if x.kind not in ("prose", "list", "h2", "h3"):
            continue
        plain = re.sub(r"[*_`]+", "", LINK_RE.sub(r"\1", x.text))
        for sent in sentences(plain):
            for m in KEY.finditer(sent):
                a = AFTER.match(sent, m.end())
                dpos = a.end() if a else m.end()
                got = date_at(sent, dpos, today)
                if not got and not re.search(r"[A-Za-z]", sent[:m.start()]):         # a stamp that names who did it: "Updated by Sam, December 9, 2026."
                    by = re.match(r"\s*by\s+[^,.:;]{1,40}?(?:,\s*|\s+(?:on|in)\s+)", sent[m.end():])
                    if by:
                        dpos = m.end() + by.end()
                        got = date_at(sent, dpos, today)
                if not got or got[0] > today:
                    continue
                before = sent[:m.start()]
                between = sent[m.end():dpos]
                standalone = not re.search(r"[A-Za-z]", before)
                clause = _clause(sent, m.start())
                if re.search(r"(?i)as\s+of", m.group(0)):
                    tail = sent[_end_of_date(sent, dpos, today):]
                    ok = bool(SELF.search(clause)) or (standalone and len(re.findall(r"\w+", tail)) <= 1)
                elif not standalone and (re.search(r"(?i)\bby\s+(?!us\b|our\b|the\s+editors?\b)", between)
                                         or re.match(r"(?i)\W*by\s+(?!us\b|our\b|the\s+editors?\b)", sent[_end_of_date(sent, dpos, today):])):
                    ok = False                                          # "confirmed by the FCC on ..." / "reviewed on March 3, 2025 by the legislature": somebody else did it; a stamp ("Reviewed by counsel on ...") is still ours
                else:
                    ok = (standalone or bool(PASSIVE.search(before + " ")) or bool(FIRST_PERSON.search(before + " ")) or bool(SELF.search(clause))
                          or (bool(EDITOR_VERB.match(m.group(0))) and bool(GENERIC_PASSIVE.search(before + " "))))
                if ok:
                    out.append({"line": x.n, "date": got[0], "text": sent[:110], "day": got[2]})
    return out


def _end_of_date(sent: str, pos: int, today: dt.date) -> int:
    got = date_at(sent, pos, today)
    return got[1] if got else pos
