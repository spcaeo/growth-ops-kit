"""The same idea in other words (kit 3.8.1). Library, used by research_editor.py (`growth research editor`, `growth research reader`); no network.

The 3.8.0 "same advice twice" check only matches sentences that are nearly word for word. After it, four reworked drafts passed and a reviewer
still sent each back for the same fault: restored or added text that says the body again IN OTHER WORDS. This module reads sentences by what they
are about (content words, lightly stemmed, with the page's own topic words left out) and finds four things:

  1. a paraphrased repeat   two sentences in different H2 sections that share most of their content words
  2. an idea said 3+ times  one sentence with a match in three or more sections: give it one home, link from the rest
  3. a section that repeats most of its sentences match sentences in other sections (and "as the section above says" phrases)
  4. a FAQ answer           that says again what a section says, in any words (a FAQ holds only what the sections did not answer)

Left alone: the intro; a quick answer or summary section (it says the page again on purpose, except that a FAQ answer may never repeat it);
the closing wrap-up; Sources and Keep reading; table against table; example text (quotes, [placeholders], code boxes); and a line that LINKS to the
section that holds the detail (a link to an in-page anchor is a pointer, not a repeat). Every message says: give it one home, link from the other
(merge the one new detail, never drop depth).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

import research_text as T

MAX_SHOWN = 4
MIN_WORDS = 4                 # a sentence needs this many content words (after the topic words are left out) to be compared
OVERLAP = 0.7                 # |A and B| / min(|A|, |B|) at or above this, with MIN_SHARED words in common, is the same idea
JACCARD = 0.55                # or |A and B| / |A or B| at or above this
MIN_SHARED = 4
FAQ_SHARED = 3                # a FAQ answer may never repeat a section: it is held to a lower bar (3 shared words at FAQ_OVERLAP)
FAQ_OVERLAP = 0.65
STRONG_OVERLAP = 0.8          # a problem (not a note) outside the FAQ: this overlap with STRONG_SHARED words in common
STRONG_SHARED = 6
CLUSTER_SECTIONS = 3          # an idea in this many sections is said too often
ONLY_REPEATS = 0.7            # a section where this share of its sentences match other sections adds nothing new
ONLY_REPEATS_WORDS = 60       # ...and has at least this many words
ONLY_REPEATS_SENTENCES = 3
TOPIC_SHARE = 0.5 # a word in more than this share of the sections is the page's topic, not an idea
TOPIC_MIN_SECTIONS = 5        # the share rule needs this many sections (a small page has no spare words to drop)
BACK_REFERENCE = re.compile(r"(?i)\bas\s+(?:the\s+|this\s+)?(?:[\w'-]+\s+){0,5}?(?:above|below)\s+(?:says|states|explains|notes|shows|describes|covers)\b|\bas\s+(?:mentioned|noted|said|described|explained|covered|discussed)\s+(?:above|earlier|before|already|in\s+the\s+(?:section|part)\s+(?:above|before))\b|\bas\s+noted\s+above\b")
CHANGES_SECTIONS = re.compile(r"(?i)\b(?:what\s+changed|recent\s+changes?|latest\s+changes?|change\s?log|release\s+notes|what'?s\s+new|timeline|updates?)\b")      # a dated list of changes says the page's changes again on purpose
LEAD = re.compile(r"^\s*(?:[-*+]|\d{1,3}[.)])\s+")
POINTER = re.compile(r"\]\(#")


@dataclass
class U:
    n: int                       # line number
    sec: int
    title: str
    text: str                    # plain sentence
    cw: frozenset = field(default_factory=frozenset)       # content words, topic words left out
    nums: frozenset = field(default_factory=frozenset)
    table: bool = False
    faq: bool = False            # an answer in the FAQ section
    quiet: bool = False          # a summary or quick answer section: not compared, except as the thing a FAQ answer must not repeat
    nwords: int = 0
    para: int = 0


def _stem(w: str) -> str:
    w = T.stem(w)
    if w.endswith("ly") and len(w) > 5:
        w = w[:-2]
    if w.endswith("e") and len(w) > 4:
        w = w[:-1]
    return w


def _cw(s: str) -> frozenset:
    return frozenset(_stem(w) for w in T.words(s) if w not in T.SMALL and not w.isdigit() and len(w) > 1)


def _similar(a: U, b: U) -> int:
    """0 = different ideas, 1 = the same idea (moderate), 2 = the same idea, nearly all words shared (strong)."""
    if a.nums and b.nums and not (a.nums <= b.nums or b.nums <= a.nums):
        return 0                                                 # different numbers: a different fact (one side with more figures is the same fact)
    shared = len(a.cw & b.cw)
    faq = a.faq != b.faq                                         # one of the two is a FAQ answer: it may never repeat a section, so the bar is lower
    if shared < (FAQ_SHARED if faq else MIN_SHARED):
        return 0
    over = shared / min(len(a.cw), len(b.cw))
    if over >= STRONG_OVERLAP and shared >= STRONG_SHARED:
        return 2
    if over >= (FAQ_OVERLAP if faq else OVERLAP) or (shared >= MIN_SHARED and shared / len(a.cw | b.cw) >= JACCARD):
        return 1
    return 0


def _sections(lines):
    """(source sections, faq sections, the wrap-up section, short first section, summary sections) as sets of H2 numbers."""
    import research_editor as E
    h2 = [x for x in lines if x.kind == "h2"]
    titles = {x.sec: T.strip_md(x.text.lstrip("# ")) for x in h2}
    source = {s for s, t in titles.items() if E.SOURCE_SECTIONS.match(t)}
    faq = {s for s, t in titles.items() if E.FAQ.search(t)}
    summary = {s for s, t in titles.items() if E.SUMMARY_SECTIONS.match(t) or CHANGES_SECTIONS.search(t)}
    body = [s for s in titles if s not in source and s not in faq]
    wrap = {body[-1]} if body and E.WRAP.search(titles[body[-1]]) else set()
    first_words = sum(len(x.text.split()) for x in lines if x.sec == 1 and x.kind in ("prose", "list", "table"))
    if first_words <= E.SHORT_FIRST:
        summary.add(1)                                           # a short first section is a summary placed on top
    return source, faq, wrap, summary


def build_units(lines, h1: str = "") -> list[U]:
    """Every sentence of the body that can repeat: prose, list items and table cells below the intro, with the topic words left out."""
    import research_editor as E
    source, faq, wrap, summary = _sections(lines)
    raw: list[tuple] = []
    for x in lines:
        if x.kind not in ("prose", "list", "table") or x.head or x.sec == 0 or x.sec in source or x.sec in wrap:
            continue
        if x.kind == "table":
            parts = [(c, bool(POINTER.search(c))) for c in T.cells(x.text)]      # a cell that links to the section holding the detail is a pointer
        else:
            body = LEAD.sub("", x.text)
            if E.CTA_LINK.search(body) or not re.sub(r"[\W_]+", "", T.LINK_RE.sub("", body)):
                continue
            whole = x.kind == "list" and bool(POINTER.search(body))          # a checklist line that links to a section is a pointer
            parts = [(p, whole or bool(POINTER.search(p))) for p in T.sentences(body)]
        for p, pointer in parts:
            if pointer:
                continue
            plain = T.strip_md(p)
            if re.search(r"[\[\]]|^[\"“‘']", plain) or plain.rstrip().endswith("?") or E._term_list(plain) or E._term_list(plain.rsplit(":", 1)[-1]):
                continue
            cw = _cw(plain)
            if len(cw) >= MIN_WORDS:
                raw.append((x, plain, cw, x.kind == "table"))
    secs = {}
    for x, _, cw, _t in raw:
        secs.setdefault(x.sec, set()).update(cw)
    topic = {_stem(w) for w in T.words(h1) if w not in T.SMALL}
    if len(secs) >= TOPIC_MIN_SECTIONS:
        count: dict[str, int] = {}
        for ws in secs.values():
            for w in ws:
                count[w] = count.get(w, 0) + 1
        topic |= {w for w, c in count.items() if c > len(secs) * TOPIC_SHARE}
    out = []
    for x, plain, cw, tab in raw:
        cw = cw - topic
        if len(cw) >= MIN_WORDS and (not tab or len(cw) >= 5):
            out.append(U(x.n, x.sec, x.title, plain, cw, frozenset(re.findall(r"\d[\d,.]*\d|\d", plain)), tab, x.sec in faq, x.sec in summary, len(T.words(plain)), x.para))
    return out


def _short(u: U, n: int = 90) -> str:
    return f"line {u.n} ('{u.title}') says \"{u.text[:n]}{'...' if len(u.text) > n else ''}\""


HOME = "Give the idea one home (the section where the reader needs it), link to it from the other, and keep any new detail in the home (merge, never drop depth)"


def paraphrase_report(lines, h1: str = "", skip_pairs=()) -> tuple[list[str], list[str]]:
    """(problems, notes) for sentences that say the same idea in other words. `skip_pairs` holds line pairs the 3.8.0 check already reports."""
    us = build_units(lines, h1)
    if len(us) < 2:
        return [], back_references(lines)
    skip = {frozenset(p) for p in skip_pairs}
    near: dict[int, list[tuple[int, int]]] = {i: [] for i in range(len(us))}          # unit -> [(other unit, level)]
    same_sec: list[tuple[int, int]] = []
    for i in range(len(us)):
        for j in range(i + 1, len(us)):
            a, b = us[i], us[j]
            if (a.table and b.table) or (a.sec == b.sec and (a.para == b.para or a.quiet or a.faq)):
                continue
            if (a.quiet or b.quiet) and not (a.faq or b.faq):
                continue                                          # a summary says the page again on purpose, but a FAQ answer may never repeat it
            lv = _similar(a, b)
            if lv and a.sec == b.sec:
                same_sec.append((i, j))                            # said again further down the same section: a note, never a problem
            elif lv:
                near[i].append((j, lv))
                near[j].append((i, lv))
    problems: list[str] = []
    notes: list[str] = []
    covered: set[int] = set()
    flagged_secs: set[int] = set()

    # 2. an idea said in three or more sections: biggest star first, each sentence in one cluster
    stars = []
    for i, nb in near.items():
        if (us[i].quiet and not us[i].faq) or us[i].table:
            continue
        secs = {us[i].sec} | {us[j].sec for j, _ in nb if not us[j].table}
        if len(secs) >= CLUSTER_SECTIONS:
            stars.append((len(secs), i))
    for _, i in sorted(stars, key=lambda s: (-s[0], s[1])):
        members = [i] + [j for j, _ in near[i] if j not in covered and not us[j].table]      # a table row is reference, not a place the idea is said
        if i in covered or len({us[m].sec for m in members}) < CLUSTER_SECTIONS:
            continue
        pick: dict[int, int] = {}
        for m in members:
            pick.setdefault(us[m].sec, m)                          # one line per section
        shown = sorted(pick.values(), key=lambda m: us[m].n)
        names = ", ".join(f"'{us[m].title}'" for m in shown)
        problems.append(f"this idea is said in {len(shown)} sections ({names}): " + "; ".join(_short(us[m], 70) for m in shown[:5]) + ". " + HOME)
        covered.update(members)

    # 3. a section that only repeats
    by_sec: dict[int, list[int]] = {}
    for i, u in enumerate(us):
        by_sec.setdefault(u.sec, []).append(i)
    words_in = {}
    for x in lines:
        if x.kind in ("prose", "list") and x.sec:
            words_in[x.sec] = words_in.get(x.sec, 0) + len(x.text.split())
    for sec, ids in by_sec.items():
        if us[ids[0]].quiet or us[ids[0]].faq or words_in.get(sec, 0) < ONLY_REPEATS_WORDS or len(ids) < ONLY_REPEATS_SENTENCES:
            continue
        hits = [i for i in ids if any(not us[j].quiet for j, _ in near[i])]
        if len(hits) / len(ids) < ONLY_REPEATS:
            continue
        homes: dict[int, int] = {}
        for i in hits:
            for j, _ in near[i]:
                if not us[j].quiet:
                    homes[us[j].sec] = homes.get(us[j].sec, 0) + 1
        home = max(homes, key=lambda s: (homes[s], -s))
        ex = hits[0]
        other = next(j for j, _ in near[ex] if us[j].sec == home)
        problems.append(f"the section '{us[ids[0]].title}' adds nothing new: {len(hits)} of its {len(ids)} sentences say what other sections say, most of them '{us[other].title}'. "
                        f"For example {_short(us[ex], 70)} repeats {_short(us[other], 70)}. Fold its one new point (if it has one) into '{us[other].title}', and replace the rest with a link to it")
        flagged_secs.add(sec)
        covered.update(ids)

    # 4. a FAQ answer repeats a section, in any words
    for i, u in enumerate(us):
        if not u.faq or i in covered:
            continue
        hit = [(j, lv) for j, lv in near[i] if not us[j].faq]
        if hit:
            j = max(hit, key=lambda h: (h[1], len(us[h[0]].cw & u.cw)))[0]
            problems.append(f"a FAQ answer says again what a section says, in other words: {_short(u)} and {_short(us[j])}. "
                            "A FAQ holds only what the sections did not answer: answer a new question here, or link to the section; " + HOME.lower())
            covered.add(i)

    # 1. the rest: a pair in two sections
    pairs = []
    for i, nb in near.items():
        for j, lv in nb:
            if j > i and not (i in covered and j in covered) and frozenset((us[i].n, us[j].n)) not in skip and not us[i].faq and not us[j].faq:
                pairs.append((i, j, lv))
    for i, j, lv in sorted(pairs, key=lambda p: (-p[2], us[p[0]].n)):
        msg = f"the same idea is said in other words in two sections: {_short(us[i])} and {_short(us[j])}. " + HOME
        (problems if lv == 2 else notes).append(msg)
    for i, j in same_sec:
        if not (i in covered and j in covered) and frozenset((us[i].n, us[j].n)) not in skip:
            notes.append(f"the same idea is said twice in one section ('{us[i].title}'): line {us[i].n} \"{us[i].text[:70]}\" and line {us[j].n} \"{us[j].text[:70]}\". Say it once there (merge, never drop depth)")
    if len(problems) > MAX_SHOWN:
        problems = problems[:MAX_SHOWN] + [f"and {len(problems) - MAX_SHOWN} more places that say an idea again in other words"]
    if len(notes) > MAX_SHOWN:
        notes = notes[:MAX_SHOWN] + [f"and {len(notes) - MAX_SHOWN} more notes about an idea said again in other words"]
    return problems, notes + back_references(lines)


def back_references(lines) -> list[str]:
    """Notes: "as the section above says" and its kin point back at text that is probably said again."""
    source, _faq, _wrap, _s = _sections(lines)
    out = []
    for x in lines:
        if x.kind in ("prose", "list") and x.sec and x.sec not in source:
            m = BACK_REFERENCE.search(T.strip_md(x.text))
            if m:
                out.append(f"line {x.n} ('{x.title}') says \"{m.group(0)}\": the text near it probably says again what that section says. Link to the section instead and keep only what is new here")
    return out[:MAX_SHOWN]
