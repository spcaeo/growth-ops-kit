"""An editor's ten-minute read of a page draft (kit 3.8.0; the paraphrase checks of check 4 are kit 3.8.1). Library plus `growth research editor <page folder>`; no network.

A rules guide passed every earlier check, an independent review and the gate. A human editor then found six faults in ten minutes.
Five of them are checked here (the sixth, a missing recent change, is the changes sweep in research_fresh.py):

  1. intro facts     a year, a money figure or a percentage in the intro with no source link in its sentence or paragraph
  2. one date        two different "as of" or "checked" dates in the prose
  3. the same list   a list that repeats another list (a linked list, then the same lines again in a copy box)
  4. the same advice one sentence of advice said again in another section (3.8.1: also said in other words, an idea said in 3+ sections, a section
                     that only repeats, a FAQ answer that repeats a section: see research_repeats.py)
  5. the ending      a wrap-up and a FAQ as the page's shape asks (and no FAQ question that a heading already answers)

Every message names the lines and says to MOVE, MERGE or LINK. None says to delete depth (3.7.0: grow, never shrink).
Read from page-draft.md after its H1; the Page details table above the H1 is not read.
"""
from __future__ import annotations

import datetime as dt
import re
import sys
from pathlib import Path

import research_text as T

MAX_SHOWN = 4
THIN = 0.7                  # a list repeats another when this share of the shorter list's items match
SAME_ITEM = 0.6             # token overlap that makes two list items the same
SHORT_FIRST = 120            # a first H2 of at most this many words says the page again (a quick answer) and is not compared
SAME_SENTENCE = 0.8         # token overlap that makes two sentences the same advice
SOURCE_SECTIONS = re.compile(r"(?i)^\W*(sources?|references?|keep reading|read more|related\b.*|further reading|see also|more reading|learn more)\W*$")
WRAP = re.compile(r"(?i)wrap-?\s?up|conclusion|summary|bottom line|next steps?|key takeaways?|in short|\bfinal\b|where to start|what to do next|get started|start here|how to start|your next|takeaways?|to sum up")
FAQ = re.compile(r"(?i)\bfaqs?\b|frequently asked|questions and answers|common questions|^\W*q\s?(?:&|and)\s?a\W*$")
SUMMARY_SECTIONS = re.compile(r"(?i)^\W*(?:the\s+)?(?:quick answers?|at a glance|(?:a\s+)?summary|tl;?\s?dr|key takeaways?|short answers?|in short|the short version|quick summary)(?:\s*[:–—-]\s*.*|\s+(?:of|for)\b.*)?\W*$")      # a summary near the top says the page again on purpose; the heading may go on after it ("The Quick Answer: Purpose Decides the Rules")
IMPERATIVE = set("""get keep send ask use add stop treat follow say tell name honor honour write check make set give put take read call pick choose sort confirm
include avoid never always do don't dont start end limit store save log record train review test turn wait reply respond use""".split())
CTA_LINK = re.compile(r"(?i)\]\([^)]*(?:sign-?up|trial|register|get-?started|start-free|demo|pricing)[^)]*\)")
MONEY = re.compile(r"(?:[$€£]\s?\d[\d,]*(?:\.\d+)?(?:\s?(?:k|m|bn|million|billion|thousand))?\b|\b\d[\d,]*(?:\.\d+)?\s?[€£]|\b\d[\d,]*(?:\.\d+)?\s?(?:dollars?|euros?|pounds?|USD|CAD|EUR|GBP)\b)", re.I)
PERCENT = re.compile(r"\b\d+(?:\.\d+)?\s?(?:%|percent\b)")
YEAR = re.compile(r"(?<![\d$€£.,-])((?:19|20)\d\d)(?![\d%-])")


# ---- the project's own words (BRAND.md): its numbers are the business's, not a rule's -----------------------------------------
def brand_text(folder, cfg=None) -> str | None:
    """The text of the project's brand file (growth.json brand_file, default BRAND.md), found by walking up from the page folder; None when there is none."""
    name = str((cfg or {}).get("brand_file") or "BRAND.md") if isinstance(cfg, dict) else "BRAND.md"
    d = Path(folder).resolve()
    for p in [d, *d.parents][:10]:
        for cand in (p / name, p / "BRAND.md"):
            if cand.is_file():
                return cand.read_text(errors="replace")
        if (p / "growth.json").is_file():
            break
    return None


# ---- 1. the intro states facts with no source nearby ------------------------------------------------------------------------
def _facts(sent: str, today: dt.date) -> list[str]:
    """The figures in a sentence that a reader will want a source for: money, a percentage, a year used as a fact. A written date is not one:
    its words are blanked out, the rest of the sentence is still read ("As of January 2025, the fine is $500 and the law dates from 1991")."""
    chars = list(sent)
    for a, b in T.all_dates(sent, today):
        chars[a:b] = " " * (b - a)
    sent = "".join(chars)
    found = [m.group(0).strip() for m in MONEY.finditer(sent)] + [m.group(0) for m in PERCENT.finditer(sent)]
    for m in YEAR.finditer(sent):
        if int(m.group(1)) < today.year:                        # this year is a freshness label, not a fact
            found.append(m.group(1))
    return found


def _in_brand(fact: str, brand: str | None) -> bool:
    """True when the figure stands in the project's brand file as a whole number ($5 is not found in $500)."""
    return bool(brand) and bool(re.search(r"(?<![\w$€£.,])" + re.escape(fact) + r"(?!\d|[.,]\d)", brand))


def _has_link(text: str, anchors: set[str]) -> bool:
    for m in T.LINK_RE.finditer(text):
        t = m.group(2)
        if not t.startswith("#") or t[1:] in anchors:
            return True
    return bool(re.search(r"https?://", text))


def intro_problems(lines, rules: bool, brand: str | None, today: dt.date) -> tuple[list[str], list[str]]:
    """(problems, notes): a figure in the intro (H1 to the first H2) with no link in its sentence or paragraph. A problem when the page states
    rules (a legal page must source its opening facts, with or without a brand file); a note otherwise."""
    anchors = {T.slug(x.text.lstrip("# ")) for x in lines if x.kind in ("h2", "h3")}
    paras: dict[int, list] = {}
    for x in lines:
        if x.sec == 0 and x.kind in ("prose", "list"):
            paras.setdefault(x.para, []).append(x)
    if not any(x.kind == "h2" for x in lines):                  # no H2 at all: the whole page is "intro"; read the first two paragraphs or 150 words
        keep, words = {}, 0
        for pid, xs in paras.items():
            if len(keep) >= 2 or words >= 150:
                break
            keep[pid] = xs
            words += sum(len(x.text.split()) for x in xs)
        paras = keep
    hits = []
    for pid, xs in paras.items():
        ptxt = " ".join(x.text for x in xs)
        if _has_link(ptxt, anchors):
            continue
        for x in xs:
            for s in T.sentences(re.sub(r"^\s*(?:[-*+]|\d{1,3}[.)])\s+", "", x.text)):
                facts = [f for f in _facts(T.strip_md(s), today) if not _in_brand(f, brand)]
                if facts:
                    hits.append((x.n, s, facts))
    msgs = [f"line {n}: the intro says {', '.join(repr(f) for f in dict.fromkeys(fs))} with no source link in its sentence or paragraph ({T.strip_md(s)[:80]}...). "
            "Link the source next to it, or link to the section that proves it (an in-page link such as [the rule](#section)); keep the fact" for n, s, fs in hits]
    shown = msgs[:MAX_SHOWN] + ([f"and {len(msgs) - MAX_SHOWN} more intro facts with no source link"] if len(msgs) > MAX_SHOWN else [])
    if not shown:
        return [], []
    if rules:
        return shown, []                                        # a legal page sources its opening facts, with or without a brand file
    return [], [m + " (the page states no rules, so this is a note)" for m in shown]


# ---- 2. one date ------------------------------------------------------------------------------------------------------------
def one_date_problems(lines, today: dt.date) -> list[str]:
    claims = T.date_claims(lines, today)
    days = sorted({c["date"] for c in claims})
    if len(days) < 2:
        return []
    shown = "; ".join(f"line {c['line']}: {c['date']:%b} {c['date'].day}, {c['date'].year}" for c in sorted(claims, key=lambda c: c["line"])[:6])
    latest = days[-1]
    return [f"the page says it was checked on {len(days)} different dates ({shown}). Say one date: 'Checked {latest:%B} {latest.day}, {latest.year}' (the latest), once, in the intro"]


# ---- 3. the same list twice -------------------------------------------------------------------------------------------------
CHECK_ITEM = re.compile(r"^\s*(?:[-*+]\s*)?\[[ xX]?\]\s*(.+)$")


def _norm_item(s: str) -> frozenset:
    s = T.strip_md(s)
    s = re.sub(r"^\s*(?:[A-Za-z]{1,16}(?:\s[A-Za-z]{1,10}){0,2})\s*:\s+(?=\S)", "", s, count=1)       # a label such as "ALL:", "MKT:" or "Marketing only:"
    return T.content(s) | frozenset("#" + d for d in re.findall(r"\d[\d,.]*\d|\d", s))                  # numbers count: "Price | $12" is not "Price | $20"


def collect_lists(lines) -> list[dict]:
    """Lists of the page: list blocks (kept together across a bold label line and blank lines inside one section), checklist lines inside a
    fenced box, and the rows of every table. Each: {line, items: [(line, frozenset, words)], kind}. Lists of short labels (most items three words or fewer)
    are left out."""
    out, cur = [], None
    def close():
        nonlocal cur
        if cur and cur["items"]:
            out.append(cur)
        cur = None
    for x in lines:
        if x.kind == "list":
            m = T.LIST_RE.match(x.text)
            item = m.group(1) if m else x.text
            if cur is None or cur["kind"] != "list" or cur["sec"] != x.sec:
                close()
                cur = {"line": x.n, "items": [], "kind": "list", "sec": x.sec}
            cur["items"].append((x.n, _norm_item(item), len(T.words(item))))
        elif x.kind == "blank" or (x.kind == "prose" and len(x.text.split()) <= 8 and cur is not None and cur["kind"] == "list"):
            continue
        elif x.kind == "code":
            m = CHECK_ITEM.match(x.text) or T.LIST_RE.match(x.text)
            if not m:
                continue
            if cur is None or cur["kind"] != "box":
                close()
                cur = {"line": x.n, "items": [], "kind": "box", "sec": x.sec}
            cur["items"].append((x.n, _norm_item(m.group(1)), len(T.words(m.group(1)))))
        elif x.kind == "table":
            if x.head:
                continue
            if cur is None or cur["kind"] != "table" or cur.get("para") != x.para:
                close()
                cur = {"line": x.n, "items": [], "kind": "table", "sec": x.sec, "para": x.para}
            cs = [c for c in T.cells(x.text) if c]
            row = " ".join(cs)                                                   # the whole row: a column of labels (Price, Rating) is not a list
            cur["items"].append((x.n, _norm_item(row), len(T.words(row)), tuple((_norm_item(c), re.sub(r"\W+", " ", T.strip_md(c).lower()).strip()) for c in cs)))
        elif x.kind == "fence":
            if cur is not None and cur["kind"] != "box":
                close()
        else:
            close()
    close()
    return [l for l in out if len(l["items"]) >= 5 and sum(1 for i in l["items"] if i[2] <= 3) * 2 <= len(l["items"])]       # a list of short labels is not copied text


def _same_cells(a: tuple, b: tuple) -> bool:
    """Two table rows are the same only when every cell is: a feature table per vendor (same feature names, a different Yes or No) is not a repeat."""
    return len(a) == len(b) and all(x[1] == y[1] or (len(x[0]) > 3 and len(y[0]) > 3 and _same_item(x[0], y[0])) for x, y in zip(a, b))


def _same_item(a: frozenset, b: frozenset) -> bool:
    if not a or not b or {x for x in a if x[0] == "#"} != {x for x in b if x[0] == "#"}:
        return False                                            # different numbers: a different row
    if T.jaccard(a, b) >= SAME_ITEM:
        return True
    small = a if len(a) <= len(b) else b
    return len(small) >= 3 and len(a & b) / len(small) >= 0.85          # one is the other shortened (a copy box of the same lines)


def repeated_lists_split(lines) -> tuple[list[str], list[str]]:
    """(problems, notes). A problem: a list printed again as a copy box or code block, or as a table (the same help twice). A note: one list that mostly
    repeats another list or another table in another section (a pricing page lists each plan's features in full; that is often right)."""
    ls = collect_lists(lines)
    problems, notes = [], []
    what = {"box": "the copy box", "table": "the table", "list": "the list"}
    for i in range(len(ls)):
        for j in range(i + 1, len(ls)):
            a, b = ls[i], ls[j]
            short, other = (a, b) if len(a["items"]) <= len(b["items"]) else (b, a)
            tab = a["kind"] == b["kind"] == "table"
            same = (lambda x, y: _same_cells(x[3], y[3])) if tab else (lambda x, y: _same_item(x[1], y[1]))
            hit = sum(1 for x in short["items"] if any(same(x, y) for y in other["items"]))
            if hit / len(short["items"]) < THIN:
                continue
            msg = f"{what[b['kind']]} at line {b['line']} repeats {what[a['kind']]} at line {a['line']} ({hit} of {len(short['items'])} items say the same)"
            if a["kind"] == b["kind"] and a["kind"] in ("list", "table"):
                notes.append(msg + ". Fine when each section needs its own full list (plans, vendors); if it is the same help twice, keep one and link to it")
            else:
                problems.append(msg + ". Keep one: put the copy-and-paste help on that one list (a short note or a copy button under it) instead of printing it twice")
    return problems[:MAX_SHOWN], notes[:MAX_SHOWN]


def repeated_lists(lines) -> list[str]:
    return repeated_lists_split(lines)[0]


# ---- 4. the same advice twice -----------------------------------------------------------------------------------------------
def _units(lines):
    """(line, section number, section title, text, content words, all words, numbers) for each sentence of advice: prose, list items and table
    cells below the first H2 (the intro and a quick-answer or summary section say the page again on purpose, so they are not compared); each clause after a colon or semicolon is a unit too ("The safe
    default needs no answer: get consent for every text."). An example text with a [placeholder] or in quotes is an example, not advice."""
    out = []
    first_words = sum(len(x.text.split()) for x in lines if x.sec == 1 and x.kind in ("prose", "list", "table"))      # a short first section is a summary placed on top
    for x in lines:
        if x.kind not in ("prose", "list", "table") or x.head or x.sec == 0 or SOURCE_SECTIONS.match(x.title or "x") or SUMMARY_SECTIONS.match(x.title) or (x.sec == 1 and first_words <= SHORT_FIRST):
            continue
        if x.kind == "table":
            parts = T.cells(x.text)
        else:
            body = re.sub(r"^\s*(?:[-*+]|\d{1,3}[.)])\s+", "", x.text)
            if CTA_LINK.search(body) or not re.sub(r"[\W_]+", "", T.LINK_RE.sub("", body)):
                continue
            parts = T.sentences(body)
        for p in parts:
            plain = T.strip_md(p)
            clauses = re.split(r"[:;]\s+", plain)
            for u in [plain] + (clauses if len(clauses) > 1 else []):
                if re.search(r"[\[\]]|^[\"“‘']", u):
                    continue
                if _term_list(u):
                    continue
                w = [T.stem(t) for t in T.words(u)]
                if len(w) >= 5 and len(set(w)) >= 4:                       # a run of one repeated word is filler, not advice
                    out.append((x.n, x.sec, x.title, u, T.content(u), tuple(w), frozenset(re.findall(r"\d[\d,.]*\d|\d", u)), x.kind == "table"))
    return out


def _term_list(u: str) -> bool:
    """A short list of fixed terms ('stop, quit, end, revoke, opt out, cancel'): a reference, not advice. Four or more comma parts of at most
    two words each."""
    parts = [p for p in re.split(r",|\bor\b|\band\b", u) if p.strip()]
    return u.count(",") >= 3 and len(parts) >= 4 and all(len(p.split()) <= 2 for p in parts)


def advice_pairs(lines) -> list[tuple]:
    """The pairs of sentence units (see _units) that say the same advice almost word for word in two sections."""
    us = _units(lines)
    seen, out = set(), []
    for i in range(len(us)):
        for j in range(i + 1, len(us)):
            a, b = us[i], us[j]
            if a[1] == b[1] or (a[0], b[0]) in seen or a[6] != b[6] or (a[7] and b[7]):
                continue
            if a[7] or b[7]:                                   # a table cell repeats prose only when it is the same instruction word for word ("Get consent for every text.")
                cell = a if a[7] else b
                if a[5] != b[5] or cell[5][0] not in {T.stem(w) for w in IMPERATIVE}:
                    continue
            same = a[5] == b[5] or (len(a[4]) >= 5 and len(b[4]) >= 5 and T.jaccard(a[4], b[4]) >= SAME_SENTENCE)
            if not same:
                continue
            seen.add((a[0], b[0]))
            out.append((a, b))
    return out


def repeated_advice(lines) -> list[str]:
    out = [f"the same advice is given in two sections: line {a[0]} ('{a[2]}') says \"{a[3][:80]}\" and line {b[0]} ('{b[2]}') says \"{b[3][:80]}\". "
           "Say it once where the reader needs it and link to it from the other section (merge, never drop the depth)" for a, b in advice_pairs(lines)]
    return out[:MAX_SHOWN] + ([f"and {len(out) - MAX_SHOWN} more sentences said twice"] if len(out) > MAX_SHOWN else [])


# ---- 5. the ending and the FAQ ----------------------------------------------------------------------------------------------
def _field(text: str, name: str) -> str:
    m = re.search(r"(?im)^[ \t>*-]*\**" + re.escape(name) + r"\**\s*:\**\s*(.*)$", text)
    return m.group(1).strip().strip("*").strip() if m else ""


def shape_ending(shape: str) -> tuple[str, str] | None:
    """(wrap-up, faq) from the shape file's <!-- shape-ending: wrap-up=yes faq=optional --> block; None when the file or block is missing."""
    import research_depth as depth
    f = depth.shapes_dir() / f"{shape}.md"
    if not shape or not f.is_file():
        return None
    m = re.search(r"<!--\s*shape-ending:\s*wrap-up\s*=\s*(yes|no)\s+faq\s*=\s*(yes|optional|no)\s*-->", f.read_text(errors="replace"))
    return (m.group(1), m.group(2)) if m else None


def faq_none_reason(folder) -> str:
    b = Path(folder) / "BRIEF.md"
    if not b.is_file():
        return ""
    m = re.search(r"(?im)^[\s>*|-]*\**FAQ\**\s*[:|]\s*\**none\**\s*(?:[-—–:,|]\s*)?(\S.*)$", b.read_text(errors="replace"))
    return m.group(1).strip(" |*") if m else ""


def ending_problems(folder, lines) -> tuple[list[str], list[str]]:
    import research_depth as depth
    shape = depth.shape_name(folder, _field)
    rule = shape_ending(shape)
    if rule is None:
        return [], ["the ending checks (wrap-up, FAQ) were skipped: " + (f"the shape '{shape}' has no shape-ending block" if shape else "no page shape is named in reader-map.md or BRIEF.md")]
    wrap, faq = rule
    h2 = [x for x in lines if x.kind == "h2"]
    heads = [T.strip_md(x.text.lstrip("# ")) for x in h2]
    body = [h for h in heads if not SOURCE_SECTIONS.match(h) and not FAQ.search(h)]
    problems = []
    if wrap == "yes" and not (body and WRAP.search(body[-1])):          # the wrap-up closes the page: it is the last section before the FAQ, Sources and Keep reading
        problems.append(f"the page has no wrap-up and the {shape} shape asks for one" + (f" (the last section, '{body[-1]}', is not one)" if body else "") +
                        ": add a short closing section (3 to 6 lines saying what to do next, not a summary of every section) after the last body section and before the FAQ, Sources and "
                        "Keep reading; a heading such as 'Next steps' or 'Bottom line' will do")
    faq_h = [x for x in h2 if FAQ.search(T.strip_md(x.text.lstrip("# ")))]
    if faq == "yes" and not faq_h and not faq_none_reason(folder):
        problems.append(f"the page has no FAQ and the {shape} shape asks for one: add a FAQ of questions the page did not answer (take them from stage 5 and People also ask), "
                        "or write 'FAQ: none - <why>' in BRIEF.md (for example every question is answered in sections 2 to 5)")
    if faq_h:
        qs = _faq_questions(lines, faq_h[0].sec)
        heads_all = [(x.n, T.content(x.text)) for x in lines if x.kind in ("h2", "h3") and x.sec != faq_h[0].sec]
        for n, q in qs:
            cq = T.content(q)
            hit = next((hn for hn, hc in heads_all if cq and T.jaccard(cq, hc) >= 0.6), None)
            if hit:
                problems.append(f"the FAQ question at line {n} ('{T.strip_md(q)[:70]}') repeats the heading at line {hit}. A FAQ holds only questions the page did not answer: "
                                "answer a new question from stage 5 or People also ask here, and keep the answer where the heading is")
    return problems, []


def _faq_questions(lines, sec: int) -> list[tuple[int, str]]:
    out = []
    for x in lines:
        if x.sec != sec:
            continue
        if x.kind == "h3":
            out.append((x.n, x.text.lstrip("# ")))
        elif x.kind in ("prose", "list") and re.match(r"^\s*(?:[-*+]\s*|\d+[.)]\s*)?\*\*[^*]+\?\*\*", x.text):
            out.append((x.n, re.search(r"\*\*([^*]+\?)\*\*", x.text).group(1)))
    return out


# ---- the report -------------------------------------------------------------------------------------------------------------
def editor_report(folder, today: dt.date | None = None, cfg=None, rules: bool | None = None) -> tuple[list[str], list[str]]:
    """(problems, notes) of the editor checks on <folder>/page-draft.md; ([], []) when there is no draft. `rules` says whether the page states
    rules (find_rules); None means find out."""
    folder = Path(folder)
    draft = folder / "page-draft.md"
    if not draft.is_file():
        return [], []
    today = today or dt.date.today()
    with T.day_first_for(cfg):
        return _editor_report(folder, draft, today, cfg, rules)


def _editor_report(folder, draft, today, cfg, rules):
    text = draft.read_text(errors="replace")
    lines = T.body_lines(text)
    if rules is None:
        import research_rules as R
        rules = R.find_rules(lines, cfg).found
    problems, notes = [], []
    p, n = intro_problems(lines, rules, brand_text(folder, cfg), today)
    problems += p
    notes += n
    problems += one_date_problems(lines, today)
    p, n = repeated_lists_split(lines)
    problems += p
    notes += n
    problems += repeated_advice(lines)
    import research_repeats as R
    m = re.search(r"(?m)^#\s+(?!page details\b)(\S.*)$", text, re.I)
    p, n = R.paraphrase_report(lines, m.group(1) if m else "", [(a[0], b[0]) for a, b in advice_pairs(lines)])
    problems += p
    notes += n
    p, n = ending_problems(folder, lines)
    return problems + p, notes + n


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else list(argv)
    if not argv or not Path(argv[-1]).is_dir():
        print("usage: growth research editor <page folder>", file=sys.stderr)
        return 2
    folder = argv[-1]
    if not (Path(folder) / "page-draft.md").is_file():
        print(f"no page-draft.md in {folder}")
        return 2
    import research_growth as growth
    problems, notes = editor_report(folder, cfg=growth.project_cfg(folder))
    for x in problems:
        print(f"problem: {x}")
    for x in notes:
        print(f"note: {x}")
    print(f"editor: {len(problems)} problem{'s' if len(problems) != 1 else ''}" if problems else "editor OK: the intro facts are sourced, one date, no list or advice said twice (in the same words or other words), the ending fits the shape")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
