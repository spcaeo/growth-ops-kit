"""The pattern rules of the language check (rule 93): pure functions on a block of text (a paragraph, a list item, a table row or a heading, newlines kept),
shared by `growth words` (a page-draft.md) and the gate check words.language (a built page). Library; no network, standard library only.

Each function returns Hit(rule, level, found, fix, row): `row` is the line of the block the hit is on (0 = its first line). The guiding rule: a FAIL
only when the text cannot be right in US English; when in doubt it is a WARN, so no FAIL rule fires on correct US English.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

import draft_words_data as D


@dataclass(frozen=True)
class Hit:
    rule: str            # spelling, date-format, quote-punct, british-usage, number-start, range, heading-case, heading-verb, one-term
    level: str           # FAIL or WARN
    found: str
    fix: str
    line: int = 0
    row: int = 0         # the line of the block the hit is on (0 = its first); the caller turns it into a line of the file

    def at(self, n: int) -> "Hit":
        return Hit(self.rule, self.level, self.found, self.fix, n, self.row)


US_ONLY = ("date-format", "quote-punct", "british-usage", "heading-case")       # rules that only make sense for en-US


def row_of(s: str, pos: int) -> int:
    return s.count("\n", 0, pos)


# ---- quotes -------------------------------------------------------------------------------------------------------------------
YEAR_END = re.compile(r"(?<!\d)(?:1[5-9]|20)\d\d$")


def _opens(t: str, i: int) -> bool:
    """The straight mark at i can open a quote: a space, a bracket or the block's start before it, and no space after it."""
    prev, nxt = (t[i - 1] if i else " "), (t[i + 1] if i + 1 < len(t) else " ")
    return (not prev.strip() or prev in "([{\u2014\u2013-:;*_>/") and bool(nxt.strip())


def _inch_mark(t: str, i: int) -> bool:
    """The straight mark at i, inside an open quote and right after a digit, is an inch mark (5" or 46") and not the end of the quote. It is one only when the
    quote still has its own end to come: the next mark that is not itself after a digit closes a quote. When that mark opens the next quote, or there is none,
    this one is the end. A year is never a size ("the best of 2026"), and a full stop with a capital letter after it ends the quote."""
    if not t[i - 1].isdigit() or YEAR_END.search(t[:i]) or re.match(r'"\.\s+[A-Z]', t[i:]):
        return False
    for m in re.finditer('"', t[i + 1:]):
        j = i + 1 + m.start()
        if _opens(t, j):
            return False
        if not t[j - 1].isdigit():
            return bool(t[j - 1].strip())
    return False


def quote_spans(s: str) -> list[tuple[int, int, bool]]:
    """(start, end, closed) of every double-quoted stretch of a block, curly and straight. `end` is the index of the closing mark (the block's end when
    it never closes: the quote then runs to the end of its paragraph and the check says nothing about it). A straight mark opens a quote only after a space, a
    bracket or a block start and before a non-space, so an inch mark (5") or a stray mark never does."""
    spans = []
    for m in re.finditer("\u201c[^\u201d]*(\u201d)?", s):
        spans.append((m.start(), m.end() - 1 if m.group(1) else len(s), bool(m.group(1))))
    mask = list(s)
    for a, b, _ in spans:
        for i in range(a, min(b + 1, len(s))):
            mask[i] = " "                                     # a straight quote inside a curly one is not read again
    t = "".join(mask)
    open_at = None
    for i, c in enumerate(t):
        if c != '"':
            continue
        prev = t[i - 1] if i else " "
        nxt = t[i + 1] if i + 1 < len(t) else " "
        if open_at is None:
            if _opens(t, i):
                open_at = i
        elif not prev.strip() and nxt.strip():                # a space before and a word after: this one opens the next quote, the last never closed
            open_at = i
        elif prev.strip():
            if _inch_mark(t, i):
                continue                                      # "It didn't go past 46", and my back knew it.": the quote closes at a later mark
            spans.append((open_at, i, True))
            open_at = None
    if open_at is not None:
        spans.append((open_at, len(s), False))
    return sorted(spans)


# A single-quoted stretch of two words or more. An apostrophe never opens one ('90s, rock 'n' roll), and a mark after s with a word behind it is a plural possessive (the teams' work), not a close.
SINGLE = re.compile(r"(?<![\w'])'(?=[^\W\d])([^'\n]{0,300}?\s[^'\n]{0,300}?)(?<=\S)(?:(?<![sS])'|'(?!\s+\w))(?!\w)"
                    r"|\u2018(?!\d\ds\b|n\u2019)(?=\w)[^\u2018\n]{0,300}?\s[^\u2018\n]{0,300}?(?<=\S)(?:(?<![sS])\u2019|\u2019(?!\s+\w))(?![\w\u2019])")


def mask_quotes(s: str) -> str:
    """The block with everything inside double quotes (and single quotes round two words or more) replaced by one placeholder, newlines kept: what a client
    or a source said is never our edit."""
    out, pos = [], 0
    for a, b, closed in quote_spans(s):
        if a < pos:
            continue
        end = min(b + 1, len(s)) if closed else len(s)
        out.append(s[pos:a])
        out.append(" \u00a7 " + "\n" * s.count("\n", a, end))
        pos = end
    out.append(s[pos:])
    t = "".join(out)
    return SINGLE.sub(lambda m: " \u00a7 " + "\n" * m.group(0).count("\n"), t)


LITERAL_CHARS = re.compile(r"[/\\_=<>@\u00a7#{}]|\w\.\w|^\W*\d[\d.,%$ -]*\W*$|^[A-Z0-9 ]+$")
MINOR_Q = {"a", "an", "the", "and", "or", "of", "to", "in", "on", "for", "at", "by", "with", "from", "we", "our", "your", "is", "it"}
AFTER_MARK = re.compile(r"[*_]{0,3}([.,])(?=$|\s|[)\]]|\[\^|(?<=,)[A-Za-z])")


def _looks_like_a_name(words: list[str]) -> bool:
    """Two or more words each starting with a capital ("Add to Cart", "How We Price Plans"): a button, a field or a title, not running prose."""
    major = [w for w in words if w.lower().strip(".,:;!?") not in MINOR_Q]
    return len(major) >= 2 and all(w[:1].isupper() or not w[:1].isalpha() for w in major)


def quote_punct(s: str) -> list[Hit]:
    """A period or comma right after the closing quote mark: US English puts both inside ("the list." not "the list".).
    FAIL only for running prose: a quote of three words or more. Less than that, a name (Add to Cart), and a quote that follows choose, rename, set, write, named,
    called, labelled and the like are a WARN at most. Left alone: a short quote (three words or fewer) that holds a literal (a path, a file name, an ALL-CAPS keyword, a code span; a longer sentence that holds one is a WARN), a quote that
    follows type, enter, search for, click and the like, a quote that ends in ? ! . or , already, and a mark with something other than a period or comma after it
    (a quote ending in ? or !, a footnote or link bracket after it). A closed footnote or bracket after the period, and bold marks round the quote, are read."""
    out = []
    for a, b, closed in quote_spans(s):
        if not closed:
            continue
        m = AFTER_MARK.match(s, b + 1)
        if not m:
            continue
        content = s[a + 1:b]
        words = content.split()
        if not content.strip() or content.rstrip()[-1] in ".,?!;:" or D.LITERAL_BEFORE.search(s[max(0, a - 45):a]):
            continue
        holds_literal = bool(LITERAL_CHARS.search(content))
        if (holds_literal and len(words) <= 3) or not re.search(r"[^\W\d_]", content):
            continue                                          # a path, a file name, a keyword: a literal, left alone
        before = s[max(0, a - 45):a]
        sure = len(words) >= 3 and not holds_literal and not _looks_like_a_name(words) and not (len(words) <= 5 and D.LITERAL_WARN.search(before))
        tail = " ".join(words[-4:])
        mark, p = s[b], m.group(1)
        out.append(Hit("quote-punct", "FAIL" if sure else "WARN", f"{tail}{mark}{p}", f"{tail}{p}{mark}", row=row_of(s, b)))
    return out


# ---- dates --------------------------------------------------------------------------------------------------------------------
DMY = re.compile(rf"(?<![\w$#./-])(?:(\d{{1,2}})\s?[-\u2013]\s?)?(\d{{1,2}})(?:st|nd|rd|th)?(?:\s+of)?\s+({D.MONTHS})\b\.?(?:,?\s+((?:19|20)\d\d)\b)?")
NUMERIC = re.compile(r"(?<![\w/.-])(\d{1,2})([/.])(\d{1,2})\2((?:19|20)\d\d)(?![\w/])")
URL_PARTS = (r"https?://\S+", r"www\.\S+", r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+",
             r"(?<![\w@.])[a-z0-9][a-z0-9-]*(?:\.[a-z0-9-]+)*\.(?:com|org|net|io|dev|co|app|ai|uk|ca|us|gov|edu|info|me|ly)\b(?:/[^\s)\]]*)?",
             r"(?<![\w@.])[\w-]+\.(?:pdf|html?|md|json|png|jpe?g|webp|svg|gif|css|js|py|txt|csv|xml|zip|docx?|xlsx?)\b",
             r"(?<![\w&])[#@][A-Za-z_]\w*")
URLISH = re.compile("|".join(URL_PARTS))
FUNCTION_AFTER = set("""and or but to until till through thru for at in on by with as is was are were the a an we i you they he she it this that if after before then so when while will
would can could should must from of than our your their his her its there""".split())
# An official title: the title word, then only a number, "No." or (EU), who made it ("of the European Parliament and of the Council") and "of": Directive 2003/88/EC of,
# Regulation (EU) 2016/679 of the European Parliament and of the Council of, Act of, Law No. 5 of. Never "as of" or "end of".
_EU = r"(?:\s+\((?:EU|EC|EEC|EU, Euratom)\))?"
_MAKER = r"(?:European\s+)?(?:Parliament|Council|Commission|Central\s+Bank)"
OFFICIAL = re.compile(r"\b(?:Directive|Regulation|Act|Decision|Order|Law|Treaty|Convention|Decree|Statute|Bill|Resolution|Code|Ordinance)"
                      + _EU + r"(?:\s+\(?(?:No\.?\s*)?[\w./-]*\d[\w./-]*\)?)?" + _EU + rf"(?:\s+of\s+the\s+{_MAKER}(?:\s+and\s+(?:of\s+the\s+)?{_MAKER})*)?(?:\s+\([A-Z][\w ]{{1,30}}\))?\s+of\s*$")
# Right before the day, these words make it a date whatever follows ("On 15 December 2026 prices rose", "as of 3 March 2026"). Any other word ("to 12 May 2026 orders",
# "reviewed 12 May 2026 invoices") leaves it open when a noun follows the date.
DATE_WORD_BEFORE = re.compile(r"""(?i)(?:\b(?:on|since|by|until|till|dated|as\s+of|mon|tues?|wed|thur?s?|fri|sat|sun|(?:mon|tues|wednes|thurs|fri|satur|sun)day)\b)[.,:]?["')\]*_]*$""")
# "Posted by Dana Roe 15 December 2026", "By Dana Roe, 15 December 2026": a byline verb and a name of one to four words, or "By" at the start and a name of two to four
_NAME = r"[A-Z][^\W\d]*(?:[.'\u2019-][^\W\d]*)*"
BYLINE = re.compile(rf"(?:\b(?:[Pp]osted|[Pp]ublished|[Ww]ritten|[Rr]eviewed|[Uu]pdated|[Ee]dited)\s+by(?:\s+{_NAME}){{1,4}}|(?:^|\n)\W*By(?:\s+{_NAME}){{2,4}})\s*[,|\u00b7-]?$")
STAMP = {"updated", "posted", "published", "reviewed", "written", "modified", "effective", "checked", "verified", "released", "revised", "created", "added"}     # Last Updated 15 December 2026
NUMBERED = {"top", "chapter", "section", "version", "page", "step", "part", "level", "grade", "tier", "plan", "figure", "table", "number", "no", "rule", "item", "phase",
            "release", "v", "build", "model", "series", "volume", "vol", "article", "line", "row", "question", "q", "lesson", "unit", "round", "stage", "week", "day"}


def _month(name: str) -> str:
    return D.MONTH_NAMES[name[:3].lower()]


def _context(s: str, m: re.Match) -> str:
    """'title' for an official title ("Directive 2003/88/EC of 4 November 2003": never flagged), 'plain' (a sure FAIL) when a date word stands right before the day (on, since, by,
    until, as of, a weekday, a byline), 'maybe' when the day may be a number of something (the word before it is a name or "top", "chapter", "version" ..., a title ends in
    "of", or a noun follows the date), else 'plain'."""
    before = s[:m.start()]
    if OFFICIAL.search(before):
        return "title"
    before = before.rstrip()
    prev = re.search(r"([\w.]+)[\"')\]*_]*$", before)
    word = prev.group(1) if prev else ""
    if DATE_WORD_BEFORE.search(before) or (BYLINE.search(before) and word.lower() not in NUMBERED):
        return "plain"                                        # on 15 December 2026, Monday 15 December 2026, Posted by Dana Roe 15 December 2026
    pre = before[:prev.start(1)].rstrip() if prev else ""
    sentence_start = not pre or pre[-1] in ".!?:"
    if word.lower().strip(".") in NUMBERED or re.search(r"\d$", word) or (word[:1].isupper() and not sentence_start and word.lower() not in STAMP):
        return "maybe"
    nxt = re.match(r"[ \t]*([A-Za-z][\w'-]*)", s[m.end():m.end() + 30])
    if nxt and (nxt.group(1)[:1].isupper() or nxt.group(1).lower() not in FUNCTION_AFTER):
        return "maybe"
    return "plain"


def date_format(s: str) -> list[Hit]:
    """A day before the month (15 December 2026, 24 February, 5-10 May 2026): US English writes the month first (December 15, 2026). A FAIL only when nothing
    suggests another reading; a WARN when the day may be a number of something (Windows 11 October 2026 update, top 10 May 2026 picks, 12 May 2026 invoices). An official
    title ("Directive 2003/88/EC of 4 November 2003") is not flagged. "May 2026", ISO dates and dates in addresses are never read. A day and month with no
    year is read only after a date word (on, by, until, from ...) and before a punctuation mark or a small word (on 3 March we met)."""
    s = URLISH.sub(" \u00a7 ", s)
    out = []
    for m in DMY.finditer(s):
        d1, d2, mon, yr = m.group(1), m.group(2), m.group(3), m.group(4)
        if int(d2) > 31 or (d1 and int(d1) > 31):
            continue
        ctx = _context(s, m)
        if ctx == "title":
            continue
        if not yr:
            before = s[:m.start()].rstrip()
            if not re.search(r"(?i)\b" + D.DATE_PREPOSITIONS + r"$", before):
                continue
            tail = s[m.end():m.end() + 24]
            nxt = re.match(r"[ \t]*([A-Za-z][\w'-]*)", tail)
            if nxt and nxt.group(1).lower() not in FUNCTION_AFTER:
                continue                                          # "on 3 March graduates", "by 12 March Madness": not a date
        day = f"{d1}-{d2}" if d1 else d2
        fix = f"{_month(mon)} {day}" + (f", {yr}" if yr else "")
        out.append(Hit("date-format", "FAIL" if ctx == "plain" or not yr else "WARN", m.group(0).strip().rstrip(",."), fix, row=row_of(s, m.start())))
    for m in NUMERIC.finditer(s):
        a, b, y = int(m.group(1)), int(m.group(3)), m.group(4)
        if a > 12 and b <= 12:
            out.append(Hit("date-format", "FAIL", m.group(0), f"{_month_num(b)} {a}, {y}", row=row_of(s, m.start())))
    return out


def _month_num(n: int) -> str:
    return list(D.MONTH_NAMES.values())[n - 1]


# ---- British wording ----------------------------------------------------------------------------------------------------------
def british_usage(s: str) -> list[Hit]:
    out = []
    for pat, fix, guard in D.BRITISH:
        for m in re.finditer(pat, s, re.I):
            if guard is not None and not guard(m, s):
                continue
            found = re.sub(r"\s+", " ", m.group(0))
            out.append(Hit("british-usage", "WARN", found.strip(), fix(found).strip(), row=row_of(s, m.start())))
    return out


# ---- numbers ------------------------------------------------------------------------------------------------------------------
def number_start(s: str, first_is_start: bool) -> list[Hit]:
    """A sentence that begins with a numeral (not a year, a version, 5G or a leftover number). `first_is_start` is False where the text's first sentence is exempt
    (a list item) or may continue a paragraph."""
    import research_text as T
    plain = re.sub(r"[*_`]+", "", s).strip()
    out, cursor = [], 0
    for i, sent in enumerate(T.sentences(plain)):
        at = plain.find(sent[:30], cursor)
        cursor = max(cursor, at)
        if i == 0 and not first_is_start:
            continue
        m = re.match(r"\d[\d,.]*\+?(?:\s?[%\u00b0])?", sent)
        first = sent.split()[0] if sent.split() else ""
        if not re.search(r"[A-Za-z]{2}", sent):
            continue                                          # a number left over from "ext. 5." or "No. 5."
        if not m or re.match(r"(?:19|20)\d\d\b(?![,.]\d)", sent) or re.match(r"\d+[.)]\s", sent):
            continue
        if re.search(r"\d\.\d+\.\d", first) or re.match(r"\d+[A-Za-z]", first):
            continue                                          # a version number (0.6.0) or a name (5G, 3D, 2FA, 401k)
        out.append(Hit("number-start", "WARN", " ".join(sent.split()[:6]), "start the sentence with a word (or write the number out)", row=row_of(plain, max(at, 0))))
    return out


NUM = r"\d+(?:,\d{3})*(?:\.\d+)?"
RANGE = re.compile(rf"(?<![\w.$/#+-])(\$?)({NUM})(%?)-(\$?)({NUM})(?![\d-]|\.\d)")
UNIT_AFTER = re.compile(rf"\s*(?:{D.RANGE_UNITS})\b|%", re.I)


def hyphen_range(s: str) -> list[Hit]:
    """24-48 hours -> 24 to 48 hours. Read only when the second number is larger and a unit follows (or a $ or % sits on the numbers), so a phone number,
    an ISO date, 24-7, a score (3-2), a year pair (2026-27), a ZIP+4, COVID-19 and a version number are never read as a range."""
    s = URLISH.sub(" \u00a7 ", s)
    out = []
    for m in RANGE.finditer(s):
        cur1, a, pct, cur2, b = m.groups()
        lo, hi = float(a.replace(",", "")), float(b.replace(",", ""))
        unit = UNIT_AFTER.match(s, m.end())
        if hi <= lo or not (unit or cur1 or cur2 or pct):
            continue
        if len(a) >= 4 and not cur1 and "," not in a:
            continue                                              # a year or an id, not an amount
        if len(a) == 3 and len(b) == 4 and not (cur1 or cur2 or pct):
            continue                                              # 555-9000: a phone number
        tail = unit.group(0) if unit else ""
        out.append(Hit("range", "WARN", (m.group(0) + tail).strip(), f"{cur1}{a}{pct} to {cur2}{b}{tail}".strip(), row=row_of(s, m.start())))
    return out


# ---- headings -----------------------------------------------------------------------------------------------------------------
def heading_words(text: str) -> list[str]:
    """The words of a heading, markdown marks removed ('### 5. 64 Foxes' gives ['5.', '64', 'Foxes'])."""
    t = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    t = re.sub(r"[*_`#]+", "", t)
    return t.split()


def _plain(w: str) -> str:
    return re.sub(r"^\W+|\W+$", "", w)


def is_title_case(words: list[str]) -> bool:
    """Every long word capitalized: the heading (at least three words) is written in title case. A word with a digit, an inner capital (iOS) or all capitals is not judged."""
    judged = [_plain(w) for w in words[1:] if _plain(w) and _plain(w).isalpha() and _plain(w).lower() not in D.MINOR and not _plain(w).isupper()
              and not re.search(r"[a-z][A-Z]", _plain(w))]
    return len(words) >= 3 and bool(judged) and all(w[0].isupper() for w in judged)


def page_in_title_case(headings: list[list[str]]) -> bool:
    long = [h for h in headings if len(h) >= 3]
    return len(long) >= 3 and sum(is_title_case(h) for h in long) >= 0.75 * len(long)


def heading_case(words: list[str]) -> list[Hit]:
    """A small word (by, as, with, of ...) written with a capital in a title-case heading. Never the first or last word, never after a colon or dash, and a
    particle of a phrasal verb (What to Look For, Sign Up, Bring In, Living Off) is left alone."""
    out = []
    for i, w in enumerate(words):
        p = _plain(w)
        if i == 0 or i == len(words) - 1 or not p or p.lower() not in D.MINOR or p != p.capitalize() or p.isupper():
            continue
        prev = words[i - 1]
        if re.search(r"[:\u2014\u2013?!]$", prev) or prev in ("-", "\u2014", "\u2013"):
            continue
        if p.lower() in D.PARTICLES and _plain(prev).lower() in D.PHRASAL:
            continue
        out.append(Hit("heading-case", "WARN", f"{_plain(prev)} {p}".strip(), f"{_plain(prev)} {p.lower()}".strip()))
    return out


def heading_verb(words: list[str], siblings: list[list[str]]) -> list[Hit]:
    """A card heading that opens with a past-tense verb and a determiner ("Built a Fast App") when the cards beside it are noun phrases."""
    if len(words) < 3:
        return []
    first, second = _plain(words[0]).lower(), _plain(words[1]).lower()
    if first not in D.PAST_VERBS or second not in D.HEADING_VERB_NEXT:
        return []
    others = [h for h in siblings if h is not words and len(h) >= 2]
    nouns = [h for h in others if not (_plain(h[0]).lower() in D.PAST_VERBS and _plain(h[1]).lower() in D.HEADING_VERB_NEXT)]
    if len(others) < 2 or len(nouns) < max(2, len(others) * 0.6):
        return []
    rest = words[1:6]
    return [Hit("heading-verb", "WARN", " ".join(words[:6]), " ".join([rest[0].capitalize(), *rest[1:]]))]
