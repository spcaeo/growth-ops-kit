#!/usr/bin/env python3
"""Stage 6b: what CHANGED recently (kit 3.8.0). Library plus two commands; no web calls, it only plans and checks.

  growth research sweep <page folder> [--save [--force]]   find the rules the page relies on (laws, rules, courts, regulators, places) and print the
                                                           searches that look for what changed in the last 24 months; --save writes the template
                                                           research/stage-6b-changes-sweep.md (a file that differs from a fresh template is kept unless --force)
  growth research editor <page folder>                     the editor checks on page-draft.md (research_editor.py)

Why: a page can cite the right statute and still be out of date, because a court, a regulator or a state changed what the statute means after the
text was read. Stage 6 collects facts from saved primary texts; it never searched for the change. Pages that state no rules (a tour of a product, a
how-to with no law in it) need no sweep and are never failed by it.

`growth research reader` runs `reader_extra`: the editor checks, and, when the draft relies on rules, the sweep check:
  problem  no stage-6b file; or Swept: empty or not a date; or Status is not done; or fewer distinct searches (a valid day and a written finding)
           than one per law and one per place named with a rule (at least 3), or a law or place no search names; or a change row whose primary text
           is not a saved file under research/raw/, or that names no real draft heading (or section N) and gives no reason why not
  problem  the draft says it was checked on a date later than Swept:
  note     Swept: is more than 30 days old
"""
from __future__ import annotations

import datetime as dt
import re
import sys
from pathlib import Path

import research_rules as R
import research_text as T

SWEEP_FILE = "stage-6b-changes-sweep.md"
STALE_DAYS = 30
MONTHS_BACK = 24
GENERIC = set("a an the of for and to is are what how why do does in on or complete ultimate guide checklist rules rule trends explained best top tips your you "
              "2023 2024 2025 2026 2027".split())
AG_PLACES = set(R.STATES) | {"Ontario", "Quebec", "Alberta", "Manitoba", "Saskatchewan", "British Columbia", "Nova Scotia", "New Brunswick", "Newfoundland", "Prince Edward Island"}
PLACEHOLDER = re.compile(r"^\W*(?:\[[^\]]*\]|-+|n/?a|none|nothing|tbd|\.\.\.|…)?\W*$", re.I)


def _field(text: str, name: str) -> str:
    m = re.search(r"(?im)^[ \t>*-]*\**" + re.escape(name) + r"\**\s*:\**[ \t]*(.*)$", text)
    v = m.group(1).strip().strip("*").strip() if m else ""
    return "" if re.fullmatch(r"\[[^\]]*\]", v) else v


def window(today: dt.date) -> tuple[dt.date, dt.date]:
    try:
        return today.replace(year=today.year - MONTHS_BACK // 12), today
    except ValueError:                                         # 29 February
        return today.replace(year=today.year - MONTHS_BACK // 12, day=28), today


def load(folder, cfg=None):
    """(body lines of the draft, the rules it relies on, the draft's H1). Raises FileNotFoundError when there is no draft."""
    text = (Path(folder) / "page-draft.md").read_text(errors="replace")
    lines = T.body_lines(text)
    h1 = next((re.sub(r"^#\s+", "", l).strip() for l in text.splitlines() if re.match(r"^#\s+\S", l) and not re.match(r"(?i)^#\s+page details", l)), "")
    return lines, R.find_rules(lines, cfg), h1


def topic(folder, h1: str) -> str:
    """What the searches are about: the core search of the brief without its generic words, else the H1 without them, else 'rules'."""
    core = ""
    b = Path(folder) / "BRIEF.md"
    if b.is_file():
        import research_depth as depth
        core = depth.core_search(b.read_text(errors="replace")) or ""
    for src in (core, h1):
        words = [w for w in re.findall(r"[^\W_]+", src.lower()) if w not in GENERIC]
        if words:
            return " ".join(words[:5])
    return "rules"


def plan(r: R.Rules, topic_: str, today: dt.date) -> list[str]:
    """The searches: for each law five about court rulings and orders and one news search; for each place four (its own cited law with the attorney general or regulator, that law's amendments, the topic, and new laws on the topic)."""
    y = today.year
    out = []
    for s in r.subjects():
        reg = r.law_regulator.get(s)                            # the regulator the page names beside this law; else the search says "regulator"
        out += [f"{s} court ruling {y}", f"{s} court ruling {y - 1}", f"{s} appeals court {y}", f"{reg} {s} order {y}" if reg else f"{s} regulator order {y}",
                f"{s} new rule {y}", f"{s} news {y}"]
    for p in r.places:
        who = "attorney general opinion" if p in AG_PLACES else "regulator guidance"
        cites = r.place_cites.get(p) or []
        if cites:                                               # the place's own law, as the page cites it ("Fla. Stat. 501.059")
            out += [f"{p} {cites[0]} {who} {y}", f"{cites[0]} amendment {y}"]
        out += [f"{p} {who} {topic_} {y}", f"{p} {topic_} law {y} new"]
    return out


def sources_text(r: R.Rules) -> list[str]:
    out = []
    if r.laws:
        out.append("Laws: " + "; ".join(f"{k} ({v['acronym']})" if v["acronym"] and v["acronym"] != k else k for k, v in r.laws.items()))
    if r.citations:
        out.append("Cited rule texts: " + "; ".join(list(r.citations)[:12]) + (f"; and {len(r.citations) - 12} more" if len(r.citations) > 12 else ""))
    if r.regulators or r.courts:
        out.append("Regulators and courts: " + ", ".join([*r.regulators, *r.courts]))
    if r.places:
        out.append("Places named with a rule: " + ", ".join(r.places))
    return out


def template(r: R.Rules, searches: list[str], need: int, h1: str, today: dt.date) -> str:
    import kit_version
    a, b = window(today)
    rows = "\n".join(f"| {i} | {s} | | |" for i, s in enumerate(searches, 1))
    return f"""# Stage 6b. What changed recently (changes sweep)

{kit_version.stage_line()}

Swept:
Window: {a} to {b}
Status: open

Page: {h1}

Why: a page can cite the right law and still be out of date, because a court, a regulator or a state changed what it means after the text was read.
Run each search below (Google, then the news tab), write the day you ran it and what it found. For every change in the window, save its primary text
(the ruling, the order, the opinion, the new law) in research/raw/ and add a row to the second table; then decide where the draft handles it (a section
heading) or why it does not. Set `Swept:` to the day you finished (YYYY-MM-DD) and `Status: done`. The page's own "checked" date is never later than `Swept:`.

## Rule sources on the page

{chr(10).join('- ' + x for x in sources_text(r)) or '- none found'}

## Searches

Run at least {need} of these (one per law and one per place named with a rule); add your own rows below the table. A row counts when its day and what it found are both filled (each distinct search counts once); every law and every place needs a search that names it.

| # | search | date run | what it found |
|---|---|---|---|
{rows}

## Changes found

| change | date | primary text (raw file) | handled in (draft section) | or why not |
|---|---|---|---|---|
"""


# ---- reading a sweep file back ----------------------------------------------------------------------------------------------
def _table(text: str, heading: str) -> list[list[str]]:
    """The body rows of the first table under a '## <heading>' line (header and separator rows left out)."""
    m = re.search(rf"(?im)^##\s+{heading}.*$", text)
    if not m:
        return []
    rows = []
    for line in text[m.end():].splitlines():
        if re.match(r"^##\s", line):
            break
        if line.lstrip().startswith("|"):
            c = T.cells(line)
            if not re.fullmatch(r"[\s:|-]*", line) and not (c and c[0].lower() in ("#", "change")):
                rows.append(c)
    return rows


def cell_date(cell: str, today: dt.date) -> dt.date | None:
    for _, rx in T.DATE_RES:
        for m in rx.finditer(cell):
            got = T.date_at(cell, m.start(), today)
            if got and got[0] <= today:
                return got[0]
    return None


def parse(path: Path, today: dt.date) -> dict:
    """The sweep file as data. `searches`: each distinct search (by its words) with a valid day and something written in 'what it found' counts once
    (`valid`); `ran` is their number."""
    text = path.read_text(errors="replace")
    swept = cell_date(_field(text, "Swept"), today)
    rows = [c for c in _table(text, "Searches") if len(c) >= 3 and re.fullmatch(r"\d+", c[0])]
    changes = [c + [""] * (5 - len(c)) for c in _table(text, "Changes found") if c and not PLACEHOLDER.match(c[0])]
    valid, seen = [], set()
    for c in rows:
        key = " ".join(sorted(set(re.findall(r"\w+", c[1].lower()))))
        found = c[3] if len(c) > 3 else ""
        if key and key not in seen and cell_date(c[2], today) and not PLACEHOLDER.match(found) and len(re.findall(r"\w+", found)) >= 3:
            seen.add(key)
            valid.append(c[1])
    return {"swept": swept, "swept_text": _field(text, "Swept"), "status": _field(text, "Status").lower(), "searches": rows, "valid": valid, "changes": changes,
            "ran": len(valid)}


def _names(search: str, subject: str) -> bool:
    """A search is about a subject (a law, a place, a citation) when it holds the text, or most of its words."""
    s, w = search.lower(), subject.lower()
    if w in s:
        return True
    ws = [x for x in re.findall(r"\w+", w) if x not in T.SMALL]
    return len(ws) >= 3 and sum(1 for x in ws if x in s) / len(ws) >= 0.6


MIN_RAW_WORDS = 50


def _words_in(p: Path) -> int:
    """Words in a saved file, without its header lines: an empty or one-line file is not a primary text."""
    try:
        return len(re.findall(r"\w+", re.sub(r"(?im)^(?:source|read date|http status|url|title|read in full|saved)\b.*$", "", p.read_text(errors="replace"))))
    except OSError:
        return 0


def uncovered(r: R.Rules, valid: list[str]) -> list[str]:
    """The laws and places no dated search names (a place counts when a search names it or one of the rule texts cited with it)."""
    out = []
    for sub in r.subjects():
        if not any(_names(x, sub) or any(_names(x, k) for k, v in r.laws.items() if (v["acronym"] or k) == sub) for x in valid):
            out.append(sub)
    for p in r.places:
        names = [p] + r.place_cites.get(p, [])
        if not any(_names(x, n) for x in valid for n in names):
            out.append(p)
    return out


def _words(s: str) -> frozenset:
    return frozenset(w for w in re.findall(r"\w+", s.lower()) if w not in T.SMALL and w not in ("todo", "to", "do") and len(w) > 1)


def _heading_hit(cell: str, heads: list[str], sections: int) -> bool:
    """The 'handled in' cell names a real heading of the draft: the same slug, a section number that exists, or at least 60% of the words of a heading
    (a 'TO DO:' prefix or a shortened heading is fine; a bare '1' beyond the last section, or 'e', is not)."""
    c = re.sub(r"(?i)^\W*to\s?do\s*:?\s*", "", T.strip_md(cell.strip().strip("`")))
    if not c or PLACEHOLDER.match(c):
        return False
    m = re.fullmatch(r"(?:section|sec\.?|§)\s*#?(\d+)", c.lower())
    if m:
        return 1 <= int(m.group(1)) <= sections
    if re.fullmatch(r"[#\d\s.]+|\w", c):
        return False                                            # a bare number or a letter names nothing
    cw = _words(c)
    if T.slug(c) in {T.slug(h) for h in heads}:
        return True
    return any(hw and len(cw & hw) / len(hw) >= 0.6 and len(cw & hw) >= min(2, len(hw)) for hw in (_words(h) for h in heads)) or \
        any(hw and len(cw & hw) / len(cw) >= 0.8 and len(cw & hw) >= 2 for hw in (_words(h) for h in heads) if cw)


def sweep_report(folder, today: dt.date | None = None, cfg=None, rules: R.Rules | None = None, lines=None) -> tuple[list[str], list[str], str]:
    """(problems, notes, the depth line) of the changes sweep of a page folder. A page with no rule sources: no problem and 'not needed'."""
    with T.day_first_for(cfg):
        return _sweep_report(folder, today, cfg, rules, lines)


def _sweep_report(folder, today, cfg, rules, lines):
    folder = Path(folder)
    today = today or dt.date.today()
    if lines is None:
        if not (folder / "page-draft.md").is_file():
            return [], [], ""
        lines, rules, _ = load(folder, cfg)
    r = rules or R.find_rules(lines, cfg)
    if not r.found:
        return [], [], "changes sweep: not needed (the draft states no rules)"
    import research_depth as depth
    heads = [T.strip_md(x.text.lstrip("# ")) for x in lines if x.kind == "h2"]
    heads_all = [T.strip_md(x.text.lstrip("# ")) for x in lines if x.kind in ("h2", "h3")]
    files = sorted((folder / "research").glob("stage-6b*.md")) if (folder / "research").is_dir() else []
    fix = f"growth research sweep {folder} --save"
    if not files:
        return [f"the draft relies on rules ({r.summary()}) and there is no changes sweep: run `{fix}`, run the searches it lists (court rulings, regulator orders, "
                f"attorney general opinions and new laws of the last 24 months), save every primary text in research/raw/, then set Swept: and Status: done in research/{SWEEP_FILE}"], [], "changes sweep: missing"
    sw = parse(files[0], today)
    rel = files[0].name
    problems, notes = [], []
    if not sw["swept"]:
        problems.append(f"{rel} has no valid `Swept:` day (it says '{sw['swept_text']}'): write the day the sweep was finished as YYYY-MM-DD")
    if sw["status"] != "done":
        problems.append(f"{rel} has Status '{sw['status'] or '(none)'}': finish the sweep and set `Status: done`")
    need = R.required_searches(r)
    if sw["ran"] < need:
        problems.append(f"{rel}: {sw['ran']} distinct searches have a valid date run and something written in 'what it found', the draft needs {need} (one per law or cited rule text and "
                        f"one per place named with a rule, at least 3): run the rest and fill both columns ({fix} lists them; it never overwrites a changed file without --force)")
    gaps = uncovered(r, sw["valid"])
    if gaps and sw["ran"] >= need:
        problems.append(f"{rel}: no dated search names {', '.join(repr(g) for g in gaps[:5])}{' and more' if len(gaps) > 5 else ''}: every law and every place named with a rule needs at least one "
                        "search of its own (put its name in the search text)")
    for ch in sw["changes"]:
        name = ch[0][:60]
        raws = [p for f in re.findall(r"[\w./*?-]+\.(?:md|txt|html|json|csv|pdf)\b", re.sub(r"\S+://\S+", " ", ch[2])) for p in depth._resolve(folder, f) if depth._in_raw(p) and _words_in(p) >= MIN_RAW_WORDS]
        if not raws:
            problems.append(f"{rel}: the change '{name}' has no saved raw file under research/raw/ (column 'primary text (raw file)' says '{ch[2][:50]}'): save the ruling, order or law "
                            f"as a file of at least {MIN_RAW_WORDS} words in research/raw/ and name that file (the draft and the brief do not count)")
        if not _heading_hit(ch[3], heads_all, len(heads)) and len(re.findall(r"\w+", ch[4])) < 2:
            problems.append(f"{rel}: the change '{name}' is not handled: name a real heading of the draft (or 'section N' of it) in 'handled in', or say in a sentence why it does not apply in 'or why not'")
    claims = T.date_claims(lines, today)
    if claims and sw["swept"]:
        late = max(claims, key=lambda c: c["date"])
        if late["date"] > sw["swept"]:
            problems.append(f"the page says checked {late['date']:%B} {late['date'].day}, {late['date'].year} (line {late['line']}) but the sweep ran {sw['swept']}: "
                            "sweep again or change the date on the page")
    if sw["swept"] and (today - sw["swept"]).days > STALE_DAYS:
        notes.append(f"the changes sweep ran {(today - sw['swept']).days} days ago ({sw['swept']}): sweep again before publishing")
    line = (f"changes sweep: done {sw['swept']}, {sw['ran']} searches, {len(sw['changes'])} changes" if not problems and sw["swept"]
            else f"changes sweep: not done ({len(problems)} problem{'s' if len(problems) != 1 else ''})")
    return problems, notes, line


def reader_extra(folder, today: dt.date | None = None, cfg=None) -> tuple[list[str], list[str], str]:
    """What `growth research reader` adds (kit 3.8.0): the editor checks, then the changes sweep when the draft relies on rules, then the language check (growth words)."""
    folder = Path(folder)
    if not (folder / "page-draft.md").is_file():
        return [], [], ""
    import research_editor as editor
    today = today or dt.date.today()
    lines, r, _ = load(folder, cfg)
    ep, en = editor.editor_report(folder, today, cfg, rules=r.found)
    sp, sn, line = sweep_report(folder, today, cfg, r, lines)
    import draft_words                                        # the language check (rule 93): a FAIL is a problem, the WARNs one note
    wp, wn = draft_words.reader_report(folder, cfg)
    return sp + ep + wp, sn + en + wn, line


# ---- command line -----------------------------------------------------------------------------------------------------------
def _edited(path: Path, fresh: str) -> bool:
    """True when the saved file differs in any way from a fresh template (the Kit:, Window: and Page: lines are not compared): someone has written in it."""
    def core(t):
        return [l.rstrip() for l in t.splitlines() if not re.match(r"(?i)^\s*(?:window|page)\s*:|^\s*\**kit\b|^kit\s*:|^<!--", l)
                and not re.match(r"(?i)^\s*kit", l)]
    return core(path.read_text(errors="replace")) != core(fresh)


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else list(argv)
    cmd = argv[0] if argv and argv[0] in ("sweep", "editor") else "sweep"
    args = [a for a in argv if a not in ("sweep", "editor")]
    save, force = "--save" in args, "--force" in args
    paths = [a for a in args if not a.startswith("--")]
    if cmd == "editor":
        import research_editor as editor
        return editor.main(paths)
    if not paths or not Path(paths[0]).is_dir():
        print("usage: growth research sweep <page folder> [--save [--force]]", file=sys.stderr)
        return 2
    folder = Path(paths[0])
    if not (folder / "page-draft.md").is_file():
        print(f"no page-draft.md in {folder}")
        return 2
    import research_growth as growth
    today = dt.date.today()
    lines, r, h1 = load(folder, growth.project_cfg(folder))
    if not r.found:
        print("no rule sources found: no sweep needed")
        return 0
    searches, need = plan(r, topic(folder, h1), today), R.required_searches(r)
    a, b = window(today)
    print(f"rule sources on the page: {r.summary()}")
    for x in sources_text(r):
        print(f"  {x}")
    print(f"\nSEARCH PLAN (window {a} to {b}): {len(searches)} searches, at least {need} must run")
    for i, s in enumerate(searches, 1):
        print(f"  {i}. {s}")
    if save:
        out = folder / "research" / SWEEP_FILE
        fresh = template(r, searches, need, h1, today)
        if out.is_file() and _edited(out, fresh) and not force:
            print(f"\nrefused: {out} differs from a fresh template (someone wrote in it, or the draft's rules changed); it was not changed (--force writes the empty template over it)", file=sys.stderr)
            return 2
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(fresh)
        print(f"\nwrote {out}")
    else:
        print(f"\n(add --save to write research/{SWEEP_FILE})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
