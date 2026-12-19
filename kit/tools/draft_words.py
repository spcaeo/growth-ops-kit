"""growth words: the language check on a page draft (rule 93).

  growth words <page folder>             page-draft.md against US English: eight checks, FAIL or WARN, with line numbers
  growth words --cluster <folders...>    one spelling for each term across the drafts of a cluster (WARN)

The spelling list is rule 93's own (gatelib/spelling.py) and the locale comes from growth.json `spelling` (a locale per path reads the page's address
from the draft's Page details table). `spelling_allow` and `spelling_allow_file` are the same reviewed list the built-page check uses, and they hold
words AND phrases (a brand, a title, a date, "no cover") that every check of the language check then leaves alone, on drafts, in --cluster and on built pages.

  FAIL  words.spelling      a spelling of another locale (catalogue, licence, labour in a US page)
  FAIL  words.date-format   15 December 2026 (en-US writes December 15, 2026) when nothing suggests another reading; else WARN
  FAIL  words.quote-punct   a period or comma right after the closing quote of running prose (three words or more); a WARN for a shorter quote or a name
  WARN  words.british-usage agree the plan, no cover, goes on developers, the offshore saving
  WARN  words.number-start  a sentence that starts with a numeral
  WARN  words.range         24-48 hours (write 24 to 48 hours)
  WARN  words.heading-case  a small word (by, as, with) in capitals in a title-case heading
  WARN  words.heading-verb  a case-study card that starts with a verb when the other cards are noun phrases

date-format, quote-punct, british-usage and heading-case are en-US rules: for an en-CA or en-GB page they are not run, and the output says so.
Skipped: the Page details table, [content notes], comments, text inside quotes, link addresses, code, style and script blocks, and Sources lists (a section called Sources; under a heading such as "Our data sources" only the citations; "Data Sources We Connect" is an ordinary section and is read). A link's words are page text.
With `"spelling": "html_lang"` a draft has no <html lang>: the locale of its path is used when one is set, else en-US, and the output says which.
Exit 1 when there is a FAIL, 0 with only WARNs, 2 for a wrong command. `growth research reader` runs this check too (a FAIL is a problem, a WARN a note).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import draft_words_rules as R
import draft_words_text as X
from draft_words_rules import Hit
from gatelib import spelling

TOKEN = re.compile(r"(?<![A-Za-z0-9_])([A-Za-z]+)(?![A-Za-z0-9_])")


def spelling_hits(text: str, bad: dict[str, str], allow: set[str]) -> list[Hit]:
    out = []
    for m in TOKEN.finditer(text):
        w = m.group(1).lower()
        if w in bad and w not in allow:
            out.append(Hit("spelling", "FAIL", m.group(1), bad[w].capitalize() if m.group(1)[0].isupper() else bad[w], row=R.row_of(text, m.start())))
    return out


def language_hits(text: str, loc: str | None, allow=frozenset()) -> list[Hit]:
    """Every hit of the eight checks on the draft text, with line numbers, in line order (the same word twice on a line is two hits)."""
    if loc is None:
        return []                                             # no word list for the chosen locale: nothing is read, and the output says so
    us = loc == "en-US"
    bad = spelling.correct_for(loc)
    allow = {str(a).lower() for a in allow}
    hits: list[Hit] = []
    heads: list[tuple[X.Block, list[str]]] = []
    for b, prep, masked in X.prepared_blocks(text, allow):
        found: list[Hit] = []
        if us:
            found += R.quote_punct(prep)
        found += spelling_hits(masked, bad, allow)
        if us:
            found += R.date_format(masked) + R.british_usage(masked)
        if b.kind in ("prose", "list"):
            found += R.hyphen_range(masked) + R.number_start(masked, b.kind == "prose")
        elif b.kind == "h":
            heads.append((b, R.heading_words(re.sub(r"\s+", " ", prep))))
        hits += [h.at(b.line_of(h.row)) for h in found]
    hits += heading_hits(heads, us)
    return sorted(hits, key=lambda h: (h.line, h.rule, h.found))


def heading_hits(heads: list[tuple[X.Block, list[str]]], us: bool) -> list[Hit]:
    out: list[Hit] = []
    if us and R.page_in_title_case([w for _, w in heads]):
        for b, w in heads:
            out += [h.at(b.lines[0][0]) for h in R.heading_case(w)]
    groups: dict[int, list[tuple[X.Block, list[str]]]] = {}
    for b, w in heads:
        if b.level >= 3:
            groups.setdefault(b.sec, []).append((b, w))
    for g in groups.values():
        if len(g) >= 3:
            sib = [w for _, w in g]
            for b, w in g:
                out += [h.at(b.lines[0][0]) for h in R.heading_verb(w, sib)]
    return out


# ---- the project's settings --------------------------------------------------------------------------------------------------
def project_of(folder) -> tuple[dict, Path | None]:
    try:
        import config
        proj = config.find_project(Path(folder))
        return (config.load_cfg(proj) if proj else {}), proj
    except SystemExit:
        return {}, None


def page_path(folder) -> str:
    """The page's site path from the draft's Page details address row ('/' when it names none)."""
    import research_growth as growth
    from urllib.parse import urlparse
    addr = growth.page_address(folder)
    return (urlparse(addr).path if re.match(r"(?i)https?://", addr) else addr) or "/"


def settings(folder) -> tuple[str | None, str, set[str]]:
    """(locale or None, why, the allowlist) for the draft in `folder`. A draft has no <html lang>, so html_lang means the path's own locale if one is set, else en-US."""
    cfg, proj = project_of(folder)
    loc, why = spelling.choose(cfg, page_path(folder), None)
    if loc is None and '<html lang=""' in why:
        loc, why = "en-US", "growth.json spelling is html_lang and a draft has no <html lang>: en-US is used (give this path a locale in growth.json spelling to change it)"
    return loc, why, spelling.allowlist(cfg, proj)


def check_folder(folder) -> tuple[list[Hit], str | None, str]:
    folder = Path(folder)
    loc, why, allow = settings(folder)
    return language_hits((folder / "page-draft.md").read_text(errors="replace"), loc, allow), loc, why


NAME_W = len("words.british-usage")
PROSE_FIX = ("number-start",)


def shown(h: Hit, loc: str | None) -> str:
    """The fix as printed: a US-rule fix says en-US, a spelling fix names the locale, the rest is the words to write."""
    if h.rule in PROSE_FIX:
        return h.fix
    return f"{loc if h.rule == 'spelling' else 'en-US'} \"{h.fix}\"" if h.rule in ("spelling", "date-format", "quote-punct") else f"\"{h.fix}\""


def render(name: str, hits: list[Hit], loc: str | None, why: str) -> str:
    out = []
    if loc is None:
        out.append(f"language of {name}: NOT CHECKED ({why}). Pick en-US, en-CA or en-GB in growth.json spelling.")
    elif loc != "en-US":
        out.append(f"language of {name}: {loc} ({why}). Spelling, number-start, range and heading-verb are checked; date-format, quote-punct, british-usage and heading-case are en-US rules and are not run")
    else:
        out.append(f"language of {name}: en-US ({why})")
    done: dict[tuple, int] = {}
    for h in hits:
        done[(h.level, h.rule, h.line, h.found, shown(h, loc))] = done.get((h.level, h.rule, h.line, h.found, shown(h, loc)), 0) + 1
    for (level, rule, line, found, fix), n in done.items():
        out.append(f"{level} {('words.' + rule).ljust(NAME_W)}  L{str(line).ljust(4)} \"{found}\" -> {fix}" + (f"  (x{n})" if n > 1 else ""))
    nf, nw = sum(h.level == "FAIL" for h in hits), sum(h.level == "WARN" for h in hits)
    if loc is None:
        tail = "Nothing was checked."
    else:
        tail = "Fix the FAILs before the reader review." if nf else "Read the WARNs; a person confirms each." if nw else "Nothing to fix."
    if nf:
        out.append("A reviewed exception (a brand name, an official phrase) goes on growth.json spelling_allow.")
    out.append(f"{nf} FAIL, {nw} WARN. {tail}")
    return "\n".join(out)


def reader_report(folder, cfg=None) -> tuple[list[str], list[str]]:
    """(problems, notes) for `growth research reader`: each FAIL is a problem, the WARNs are one note."""
    folder = Path(folder)
    if not (folder / "page-draft.md").is_file():
        return [], []
    hits, loc, why = check_folder(folder)
    fails, warns = [h for h in hits if h.level == "FAIL"], [h for h in hits if h.level == "WARN"]
    problems = [f"words.{h.rule} line {h.line}: \"{h.found}\" -> {shown(h, loc)}" for h in fails[:8]]
    if len(fails) > 8:
        problems.append(f"and {len(fails) - 8} more language FAILs (run: growth words {folder})")
    notes = []
    if warns:
        by: dict[str, int] = {}
        for h in warns:
            by[h.rule] = by.get(h.rule, 0) + 1
        notes.append(f"language: {len(warns)} WARN ({', '.join(f'{r} x{n}' for r, n in sorted(by.items()))}); a person confirms each: growth words {folder}")
    if loc is None:
        notes.append(f"language: not checked ({why})")
    return problems, notes


# ---- command line -----------------------------------------------------------------------------------------------------------
def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else list(argv)
    if any(a in ("-h", "--help") for a in argv):
        print(__doc__)
        return 0
    flags = [a for a in argv if a.startswith("--")]
    if "--cluster" in flags:
        import draft_words_terms as terms
        other = [a for a in flags if a != "--cluster"]
        if other:
            print(f"growth words: unknown option {other[0]} (see growth words --help)", file=sys.stderr)
            return 2
        return terms.main([a for a in argv if a != "--cluster"])
    if flags:
        print(f"growth words: unknown option {flags[0]} (see growth words --help)", file=sys.stderr)
        return 2
    paths = [a for a in argv if not a.startswith("-")]
    if len(paths) != 1:
        print("usage: growth words <page folder> | growth words --cluster <page folders...>", file=sys.stderr)
        return 2
    p = Path(paths[0])
    folder = p.parent if p.is_file() else p
    if not (folder / "page-draft.md").is_file():
        print(f"no page-draft.md in {folder}", file=sys.stderr)
        return 2
    hits, loc, why = check_folder(folder)
    print(render(folder.name, hits, loc, why))
    return 1 if any(h.level == "FAIL" for h in hits) else 0


if __name__ == "__main__":
    sys.exit(main())
