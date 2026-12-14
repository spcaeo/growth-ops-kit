#!/usr/bin/env python3
"""The structured research record of one page: research the gate READS, not paperwork (#53).

One JSON file per page, research/<key>-record.json. The brief and the plan are generated from it, the gate checks the
page against it, and the measure step (growth measure) uses its baseline numbers before and after a release.

  growth research init <path> --key K                       start a record (empty sections)
  growth research search <path> --key K [--days 28]         fill the search section from the page tracker (window recorded)
  growth research search <path> --key K --new-page [--demand-from /a,/b]   a page that does not exist yet: the tracker must have no rows; writes the
                                                            window, new_page: true and the demand pages' searches (research_new.py)
  growth research paa <path> --key K "question" --source <URL or saved file> [--declined "reason"] [--answered-in "words"] [--locale fr-CA]
  growth research ai <path> --key K --engine E --market US --query "..." --summary "..." --source <saved answer file or URL> [--seen-on D] [--locale fr-CA]
                                                            --locale (a project with market.locales): the market the search was made
                                                            in, default the primary locale; it is recorded on the row, and --market
                                                            defaults to that locale's country. Run growth pace google first, always:
                                                            all locales share the one Google door.
  growth research fact <path> --key K --vendor V --fact "..." --value '$12' --view Monthly --how raw|browser \\
        --source-url URL --quote "the vendor's own words" [--raw-file research/raw/x.txt] [--read-on D] [--shown-as "$12"]
                                                            --replace N files it in place of vendor_facts[N] (read again from a new copy)
                                                            --how raw needs --raw-file (growth vendor_page saves it): the
                                                            quote must be in it, its sha256 is stored
  growth research sources <folder>                          flag saved sources that are error pages: HTTP 4xx/5xx in the header, or a "soft" one (HTTP 200
                                                            that says "not found", or a script-only shell of under 150 words)
  growth research reader <page folder>                      check research/reader-map.md (and page-draft.md against it), the seed questions of the
                                                            page's shape, and the depth of the research (stage 5 sources, top pages read in full,
                                                            the core search in the title); --template prints the map
  growth research sweep|editor <page folder>                what changed recently in the rules the page states, and an editor's checks (research_fresh.py)
  growth research depth-kept <page folder>                  the draft against the live page and the winning range (nothing earning dropped, no cut without a data reason)
  growth research stamp-version <page folder>               write or update the "Made with" row (BRIEF.md, page-draft.md) and the "Kit:" line
                                                            (reader-map.md, stage files) from the installed kit; nothing else changes
  growth research outline <url|file> [--save research/raw [--page <page folder>]]  read a rival page without flooding the context: one fetch, saved with its
                                                            header, prints only title, H1, H2/H3 with words per section, total words, dates,
                                                            soft-404 warning (a saved file gets the same outline)
  growth research baseline <path> --key K [--refreeze --reason "..."]   freeze once; again only after growth approve baseline

Every row cites a source (a web address or a saved file), and no date may be after today (audit H9).
  growth research none <path> --key K paa|ai|vendor_facts "why there is none"
  growth research show|check|plan <path> --key K            print / check / write the plan generated from the record

Record layout (every date is YYYY-MM-DD):
  search        {scope: "page", source, window: {from, to}, definition, totals: {clicks, impressions, position},
                 queries: [{query, clicks, impressions, position}]}      the page's own numbers, never the site's
  site_search   the same shape with scope "site": site-wide numbers, kept apart so they are never shown as the page's
  ai_answers    [{engine, market, locale?, query, seen_on, summary}]  what an AI answer said when we looked
  paa           [{question, status: chosen|declined, reason, answered_in, locale?}]   People also ask questions
  vendor_facts  [{vendor, fact, value, shown_as, view, how_read: raw|browser|summary, source_url, quote, read_on}]
  *_none        a reason for an empty section ("paa_none": "no People also ask box for this search"; "queries_none":
                "8 impressions, every query anonymised by Search Console")
  other_numbers [{value, why}]  numbers on the page that are not a vendor fact (the business's own, a law's)
  baseline      the page's numbers before the change, taken from the search section when the baseline is frozen
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import atomic  # noqa: E402
import research_new  # noqa: E402

SCHEMA = 1
HOW_OK = ("raw", "browser")                 # a summary tool is never the source of a number (#43)
HOW_ALL = HOW_OK + ("summary",)
SECTIONS = {"paa": "paa", "ai": "ai_answers", "vendor_facts": "vendor_facts"}
FACT_DAYS, SEARCH_DAYS, AI_DAYS = 30, 45, 45
FACT_KEYS = ("vendor", "fact", "value", "view", "how_read", "source_url", "quote", "read_on")


def record_path(project: Path, key: str) -> Path:
    return Path(project) / "research" / f"{key}-record.json"


def blank(page: str, key: str) -> dict:
    return {"schema": SCHEMA, "page": page, "key": key, "search": {}, "site_search": {}, "ai_answers": [], "paa": [],
            "vendor_facts": [], "other_numbers": [], "baseline": {}}


def load(project: Path, key: str) -> dict | None:
    p = record_path(project, key)
    try:
        d = json.loads(p.read_text())
    except (OSError, ValueError):
        return None
    return d if isinstance(d, dict) else None


def save(project: Path, key: str, rec: dict) -> Path:
    p = record_path(project, key)
    atomic.write_json(p, rec, indent=1)
    return p


def settings(cfg: dict | None) -> dict:
    """growth.json "research": {"fact_days": 30, "search_days": 45, "ai_days": 45}"""
    r = (cfg or {}).get("research") or {}
    return {"fact_days": int(r.get("fact_days", FACT_DAYS)), "search_days": int(r.get("search_days", SEARCH_DAYS)),
            "ai_days": int(r.get("ai_days", AI_DAYS))}


def day(s):
    try:
        return dt.date.fromisoformat(str(s)[:10])
    except ValueError:
        return None


def age(s, today) -> int | None:
    d = day(s)
    return (today - d).days if d else None


def _project(project):
    if project:
        return Path(project)
    try:
        from config import find_project
        return find_project()
    except Exception:  # noqa: BLE001
        return None


# A saved source's header says how it was read, in many wordings: "HTTP 404", "HTTP/1.1 500", "HTTP status 404", "HTTP code: 500",
# "Status code: 404", "(status 404)". A redirect chain ("HTTP 301 -> 404") counts by its last code, so "HTTP 404 -> 200 after retry" is fine.
HTTP_CODE = re.compile(r"(?i)\b(?:HTTP(?:/\d(?:\.\d)?)?|status)(?:[ :=]+(?:status|code))?[ :=(]*\s*(\d{3})\b")
HTTP_CHAIN = re.compile(r"(?:->|=>|\u2192)\s*(\d{3})\b")
HEADER_BYTES = 4096
HEADER_LINES = 15


def _header_lines(text) -> list[str]:
    """The header the reader wrote: the leading lines up to the first blank line that follows a non-heading line; '#' headings
    (a page title) are skipped, so an article titled "HTTP 404 errors" is not flagged."""
    out, seen_body = [], False
    for line in str(text).splitlines()[:HEADER_LINES]:
        if not line.strip():
            if seen_body:
                break
            continue
        if line.lstrip().startswith("#"):
            continue
        seen_body = True
        out.append(line)
    return out


def _head(path) -> str:
    """Only the first 4 KB of a saved file (it may be a large raw page or a PDF)."""
    with Path(path).open("rb") as fh:
        return fh.read(HEADER_BYTES).decode(errors="replace")


def error_page_problem(text, name="the saved file") -> str | None:
    """A saved source whose header says it was read with an HTTP 4xx or 5xx answer is an error page, not a source. Only the
    header lines are read, so an article that talks about "HTTP 404" further down is not flagged."""
    for line in _header_lines(text):
        found = HTTP_CHAIN.findall(line) or HTTP_CODE.findall(line)
        if found and found[-1][0] in "45":
            return (f"{name} was read with HTTP {found[-1]} (its header says so): an error page is not a source; "
                    "read the page again or find another source, and do not cite this file")
    return None


def raw_sources_problems(folder) -> list[str]:
    """Every saved source file (.md, .txt, .html) in a folder tree whose header says HTTP 4xx/5xx: 'path: why'."""
    out = []
    for f in sorted(Path(folder).rglob("*")):
        if f.is_file() and f.suffix in (".md", ".txt", ".html"):
            why = error_page_problem(_head(f), f.name)
            if why:
                out.append(f"{f}: {why}")
    return out


def source_problem(src, project=None) -> str | None:
    """A row's source: a web address, or a saved file that exists in the project (by shape alone with no project)."""
    src = str(src or "").strip()
    if not src:
        return "no source (a web address or a saved file)"
    if src.startswith(("http://", "https://")):
        return None
    if project and not (Path(project) / src).is_file() and not Path(src).is_file():
        return f"source file {src} does not exist"
    if project:
        f = Path(project) / src if (Path(project) / src).is_file() else Path(src)
        if f.is_file():
            why = error_page_problem(_head(f), src)
            if why:
                return why
    return None if "." in Path(src).name else f"source '{src[:60]}' is neither a web address nor a file"


def raw_problem(f, project=None) -> str | None:
    """A vendor fact read 'raw' must carry the saved raw page (raw_file), its quote must be in it and its hash unchanged."""
    import hashlib
    rf = str(f.get("raw_file") or "")
    if not rf:
        return "read 'raw' but no raw_file (save the page with growth vendor_page and pass --raw-file)"
    if not project:
        return None
    path = Path(project) / rf
    if not path.is_file():
        return f"raw_file {rf} does not exist"
    data = path.read_bytes()
    why = error_page_problem(data[:HEADER_BYTES].decode(errors="replace"), rf)
    if why:
        return why
    if f.get("raw_sha256") and hashlib.sha256(data).hexdigest() != f["raw_sha256"]:
        return f"raw_file {rf} changed after the fact was filed"
    import html as _html
    text = norm(_html.unescape(re.sub(r"(?s)<(script|style)\b.*?</\1>|<[^>]+>", " ", data.decode(errors="replace"))))
    parts = [norm(x) for x in re.split(r"\.{3}|…", str(f.get("quote", "")))]      # a quote may skip words with "..."
    if not any(parts) or any(x and x not in text for x in parts):
        return f"the quote is not in {rf}"
    return None


# ---- reading the record ---------------------------------------------------------------------------------------------
def _primary_locale(cfg):
    import locales
    try:
        return (locales.primary(locales.from_cfg(cfg)) or {}).get("locale", "")
    except locales.LocaleError:
        return ""  # the config check reports malformed locale lists


def _paa_key(row, primary):
    question = " ".join(str(row.get("question", "")).casefold().split()).rstrip("?").rstrip()
    locale = str(row.get("locale") or primary).strip().replace("_", "-").lower()
    return question, locale


def problems(rec, today: dt.date, cfg: dict | None = None, project=None) -> list[str]:
    """What is wrong with the record itself: missing sections, facts without proof, stale reads, summary-only numbers, dates
    after today, rows with no source (project: the folder saved sources are read from; default: the current project)."""
    if not isinstance(rec, dict):
        return ["no research record"]
    project = _project(project)
    s, out = settings(cfg), []
    for what, v in (("search window from", ((rec.get("search") or {}).get("window") or {}).get("from")),
                    ("search window to", ((rec.get("search") or {}).get("window") or {}).get("to")),
                    ("baseline window to", ((rec.get("baseline") or {}).get("window") or {}).get("to"))):
        if day(v) and day(v) > today:
            out.append(f"{what} {v} is after today: a date in the future is never fresh research")
    sr = rec.get("search") or {}
    w = sr.get("window") or {}
    # a page with impressions but only anonymised queries (Search Console hides rare searches) has a window and no query
    # rows: a written reason ("queries_none") stands in for them, like paa_none (2.4.7)
    no_q = not sr.get("queries") and len(str(rec.get("queries_none", "")).strip()) < 8
    if not (day(w.get("from")) and day(w.get("to"))) or no_q:
        out.append("search: no window (from, to) and queries; fill it with growth research search"
                   + ("" if sr.get("queries") else ", or give 'queries_none' (growth research none <path> --key K queries \"why\")"))
    elif sr.get("scope") != "page":
        out.append("search: scope must be 'page' (site-wide numbers go in site_search)")
    elif research_new.new_page_problem(rec, project):
        out.append(research_new.new_page_problem(rec, project))
    elif age(w.get("to"), today) is None or age(w["to"], today) > s["search_days"]:
        out.append(f"search: window ends {w.get('to')}, older than {s['search_days']} days")
    if rec.get("site_search") and rec["site_search"].get("scope") != "site":
        out.append("site_search: scope must be 'site'")
    for sec, rows, date_key, days in (("ai_answers", rec.get("ai_answers"), "seen_on", s["ai_days"]),
                                      ("paa", rec.get("paa"), None, 0), ("vendor_facts", rec.get("vendor_facts"), "read_on", s["fact_days"])):
        none = {"ai_answers": "ai_none", "paa": "paa_none", "vendor_facts": "vendor_facts_none"}[sec]
        if not rows and len(str(rec.get(none, "")).strip()) < 8:
            out.append(f"{sec}: no rows and no '{none}' reason (growth research none <path> --key K {sec} \"why\")")
        for i, r in enumerate(rows or []):
            if date_key and day(r.get(date_key)) and day(r[date_key]) > today:
                out.append(f"{sec}[{i}]: {date_key} '{r.get(date_key)}' is after today")
            elif date_key and (age(r.get(date_key), today) is None or age(r[date_key], today) > days):
                out.append(f"{sec}[{i}]: {date_key} '{r.get(date_key)}' missing or older than {days} days")
            if sec != "vendor_facts" and isinstance(r, dict):
                why = source_problem(r.get("source"), project)
                if why:
                    out.append(f"{sec}[{i}]: {why}")
    for i, f in enumerate(rec.get("vendor_facts") or []):
        miss = [k for k in FACT_KEYS if not str(f.get(k, "")).strip()]
        if miss:
            out.append(f"vendor_facts[{i}] ({f.get('vendor', '?')}): missing {', '.join(miss)}")
        elif f["how_read"] not in HOW_OK:
            out.append(f"vendor_facts[{i}] ({f['vendor']} {f['value']}): read by '{f['how_read']}'; a summary is not the source, "
                       "confirm it in the page's raw text or a real browser and record how_read raw|browser")
        elif not str(f["source_url"]).startswith(("http://", "https://")):
            out.append(f"vendor_facts[{i}]: source_url is not a web address")
        elif f["how_read"] == "raw" and raw_problem(f, project):
            out.append(f"vendor_facts[{i}] ({f['vendor']} {f['value']}): {raw_problem(f, project)}")
    seen_questions = {}
    primary = _primary_locale(cfg)
    for i, q in enumerate(rec.get("paa") or []):
        key = _paa_key(q, primary)
        if key in seen_questions:
            out.append(f"paa[{i}]: duplicate question in paa[{seen_questions[key]}]; run growth research paa again to update it")
        else:
            seen_questions[key] = i
        if q.get("status") not in ("chosen", "declined") or not str(q.get("question", "")).strip():
            out.append(f"paa[{i}]: needs a question and a status chosen|declined")
        elif q["status"] == "declined" and len(str(q.get("reason", "")).strip()) < 8:
            out.append(f"paa[{i}] '{q['question'][:50]}': declined with no reason")
    return out


# ---- the page against the record --------------------------------------------------------------------------------------
MONEY = re.compile(r"(?<![\w.])(?:(?:US|CA|AU|C|A)\s?)?([$€£])\s?(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d{1,2}))?"
                   r"|(?<![\w.])(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d{1,2}))?\s?(USD|CAD|EUR|GBP|AUD)\b")


def num_key(s) -> str | None:
    """'$1,200.50' -> '1200.5'; the number a money string or a fact value stands for. None when it holds no number."""
    m = re.search(r"(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d+))?", str(s))
    if not m:
        return None
    frac = (m.group(2) or "").rstrip("0")
    return m.group(1).replace(",", "") + ("." + frac if frac else "")


def money_on_page(text: str) -> list[tuple[str, str]]:
    """[(as written, number key)] for every amount of money in the text."""
    return [(m.group(0).strip(), num_key(m.group(0))) for m in MONEY.finditer(text)]


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9$€£%. ]", " ", str(s).lower())).strip()


def vendor_number_problems(rec, text: str, today: dt.date, cfg: dict | None = None) -> list[str]:
    """Every amount of money on the page is a vendor fact row (or listed in other_numbers), read within fact_days; every
    other fact row whose words appear on the page is fresh too."""
    days = settings(cfg)["fact_days"]
    facts = [f for f in rec.get("vendor_facts") or [] if isinstance(f, dict)]
    known = {num_key(f.get("value")): f for f in facts if num_key(f.get("value"))}
    own = {num_key(o.get("value")) for o in rec.get("other_numbers") or [] if isinstance(o, dict)}
    out, seen = [], set()
    for raw, k in money_on_page(text):
        if not k or k in seen:
            continue
        seen.add(k)
        f = known.get(k)
        if k in own:
            continue
        if not f:
            out.append(f"'{raw}' is on the page but no vendor fact row has that value (add it with growth research fact, or list it in other_numbers with a why)")
        elif age(f.get("read_on"), today) is None or age(f["read_on"], today) > days:
            out.append(f"'{raw}' ({f.get('vendor')}, view {f.get('view')}) was read {f.get('read_on')}, older than {days} days")
    low = norm(text)
    for f in facts:
        shown = norm(f.get("shown_as") or "")
        if shown and shown in low and (age(f.get("read_on"), today) is None or age(f["read_on"], today) > days):
            out.append(f"'{f.get('shown_as')}' ({f.get('vendor')}) was read {f.get('read_on')}, older than {days} days")
    return out


def paa_problems(rec, text: str) -> list[str]:
    """Every chosen People-also-ask question is answered on the page: its words appear, or the words in answered_in do (#113)."""
    import research_paa
    return research_paa.problems(rec, text, norm)


def plan_markdown(rec) -> str:
    """The brief's research section, written from the record, so what the helper is told IS the research."""
    sr, w = rec.get("search") or {}, (rec.get("search") or {}).get("window") or {}
    t = sr.get("totals") or {}
    out = [f"## Research record for {rec.get('page')} (research/{rec.get('key')}-record.json)", "",
           f"Search Console, the page's own numbers, {w.get('from')} to {w.get('to')} ({sr.get('definition', 'definition not recorded')}): "
           f"{t.get('clicks')} clicks, {t.get('impressions')} impressions, position {t.get('position')}. "
           "The before and after of this job use these same numbers (growth measure).", "", "Target searches (top first):"]
    out += [f"- {q['query']}: {q.get('impressions')} impressions, position {q.get('position')}" for q in (sr.get("queries") or [])[:10]]
    out += ["", "People also ask. Answer every CHOSEN one on the page; the gate checks it:"]
    out += [f"- [{q.get('status')}] {q.get('question')}" + (f" (declined: {q.get('reason')})" if q.get("status") == "declined" else "")
            for q in rec.get("paa") or []] or [f"- none: {rec.get('paa_none', '')}"]
    out += ["", "AI answers seen:"]
    out += [f"- {a.get('engine')} ({a.get('market')}), {a.get('seen_on')}: {a.get('query')} -> {str(a.get('summary'))[:160]}"
            for a in rec.get("ai_answers") or []] or [f"- none: {rec.get('ai_none', '')}"]
    out += ["", "Vendor facts. A number about another product goes on the page ONLY as a row here, read in the view shown:"]
    out += [f"- {f.get('vendor')}: {f.get('fact')} = {f.get('value')} (view {f.get('view')}, read {f.get('read_on')} by {f.get('how_read')}, {f.get('source_url')})"
            for f in rec.get("vendor_facts") or []] or [f"- none: {rec.get('vendor_facts_none', '')}"]
    return "\n".join(out) + "\n"


def target_searches(rec, n=3) -> list[str]:
    return [q["query"] for q in ((rec.get("search") or {}).get("queries") or [])[:n] if q.get("query")]


# ---- the tracker's numbers -----------------------------------------------------------------------------------------------
def tracker_window(db: Path, path_key: str, frm: str, to: str) -> dict | None:
    """Daily Search Console rows summed over [frm, to] for one page path ('*' = the whole site), position weighted by impressions."""
    import sqlite3
    if not Path(db).exists():
        return None
    c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        cl, im, pw, n, fin = c.execute("SELECT sum(clicks), sum(impressions), sum(position * impressions), count(*), sum(final) FROM search "
                                       "WHERE path=? AND day BETWEEN ? AND ?", (path_key, frm, to)).fetchone()
    finally:
        c.close()
    if not n:
        return None
    return {"clicks": cl or 0, "impressions": im or 0, "position": round(pw / im, 1) if im and pw else None,
            "days_with_data": n, "final_days": fin or 0}


def tracker_queries(db: Path, path_key: str, n=25) -> list[dict]:
    import sqlite3
    c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        rows = c.execute("SELECT query, clicks, impressions, position FROM search_queries WHERE path=? AND snapshot="
                         "(SELECT max(snapshot) FROM search_queries WHERE path=?) ORDER BY impressions DESC LIMIT ?",
                         (path_key, path_key, n * 2)).fetchall()
    finally:
        c.close()
    merged = {}
    for q, cl, im, po in rows:
        k = q[5:] if q.startswith("[us] ") else q       # the same search on a second copy of the page counts once
        m = merged.setdefault(k, [0, 0, 0.0])
        m[0] += cl or 0; m[1] += im or 0; m[2] += (po or 0) * (im or 0)
    out = [{"query": k, "clicks": v[0], "impressions": v[1], "position": round(v[2] / v[1], 1) if v[1] else None} for k, v in merged.items()]
    return sorted(out, key=lambda r: -r["impressions"])[:n]


def fill_search(rec, db: Path, path_key: str, days: int, today: dt.date, definition: str = "") -> bool:
    """Fill search (page) and site_search (site) for the last `days` settled days, from the tracker. False when it has none."""
    last = None
    import sqlite3
    c = sqlite3.connect(f"file:{db}?mode=ro", uri=True) if Path(db).exists() else None
    if c:
        last = c.execute("SELECT max(day) FROM search WHERE path=? AND final=1", (path_key,)).fetchone()[0]
        c.close()
    if not last:
        return False
    to = day(last)
    frm = to - dt.timedelta(days=days - 1)
    page = tracker_window(db, path_key, frm.isoformat(), to.isoformat())
    if not page:
        return False
    d = definition or f"page's own Search Console rows, all countries, {days} settled days; the page's old addresses added (growth.json page_aliases)"
    rec["search"] = {"scope": "page", "source": "page tracker (Search Console)", "window": {"from": frm.isoformat(), "to": to.isoformat()},
                     "definition": d, "totals": {k: page[k] for k in ("clicks", "impressions", "position")},
                     "queries": tracker_queries(db, path_key)}
    site = tracker_window(db, "*", frm.isoformat(), to.isoformat())
    if site:
        rec["site_search"] = {"scope": "site", "source": "page tracker (Search Console)", "window": rec["search"]["window"],
                              "definition": "the whole site, every page", "totals": {k: site[k] for k in ("clicks", "impressions", "position")}}
    return True


def future(s, today) -> str | None:
    d = day(s) if s else None
    return f"the date {s} is after today" if d and d > today else None


# ---- the reader map (stage 5b of the deep-research playbook) ---------------------------------------------------------------
STAGES = ("problem-aware", "solution-aware", "comparing", "ready to try")
LABELS = ("proven", "likely", "guess")
MIN_QUESTIONS, MIN_PROVEN, FILLER_SHARE = 8, 3, 0.15
FIELDS = ("Reader", "Buying stage", "Worry", "Job", "Objection", "Next step")
READER_TEMPLATE = """# Reader map

@@KIT@@

Written after stages 1, 3 and 5 of the deep-research playbook. One reader, one buying stage, their questions in the order they ask them.

Shape: [the page shape from stage 3: a file name in book/page-shapes/, for example use-case-page]

- **Reader:** [role: who they are and what they do]
- **Buying stage:** [problem-aware | solution-aware | comparing | ready to try] - [the evidence for it]
- **Worry:** [what they fear]
- **Job:** [the job they are trying to get done]
- **Objection:** [what holds them back]
- **Next step:** [the next step that fits this stage]

| Q | Question (the reader's words) | When they ask it | Source | Label | Section |
|---|---|---|---|---|---|
| Q1 | [the shape's seed question, in the reader's words] (seed 3) | [moment or stage] | research/raw/[file].md | proven | |
| Q2 | [a question the research found] | [moment or stage] | research/stage-5-[name].md | likely | |

Label "proven" means there is evidence that readers ASK this question (their own words in a forum, review or support message, a search with volume, a People Also Ask box). It does not mean the answer is sourced. Start the Label cell with one word (proven, likely or guess); a short note may follow it ("proven (small group)").
Section is the number of the page's H2 section that answers the question; "hero" (or 0) means the part above the first H2, and a cell may list several ("hero, 3" or "2 + 5").

Start from the shape's question block (book/page-shapes/<shape>.md): copy its questions in as seeds. Keep each one only with evidence, and say which seed it is: write "seed N" (N is the number in the shape's question block) in the question cell of its row, like "(seed 3)" in Q1 above; several seeds in one row are written "seeds 9, 12". The check counts a seed as kept only by that mark, or when the row's question uses the seed's own words. Or list the seed under "Dropped seed questions" with a reason ("seed 7 dropped: why", or "Q7 dropped: why"). Add every new question the research found.

## Dropped seed questions
- Q[n] dropped: [why no reader asks it, or why it does not fit this product]

The stage 5 file (research/stage-5-....md) must carry one line in its first 15 lines: Status: done | partial | blocked
"""


def _field(text: str, name: str) -> str:
    m = re.search(r"(?im)^[ \t>*-]*\**" + re.escape(name) + r"\**\s*:\**\s*(.*)$", text)
    v = m.group(1).strip().strip("*").strip() if m else ""
    return "" if re.fullmatch(r"\[[^\]]*\]", v) else v


def _cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def reader_rows(text: str) -> list[dict]:
    """The question table rows: {q, question, when, source, label, section}."""
    rows = []
    for line in text.splitlines():
        if not line.lstrip().startswith("|"):
            continue
        c = _cells(line)
        if len(c) < 5 or not re.fullmatch(r"Q\d+", c[0]):
            continue
        c += [""] * (6 - len(c))
        word = re.match(r"[\W_]*([A-Za-z]+)", c[4])               # the first word is the label; the rest of the cell is a note
        rows.append({"q": c[0], "question": c[1], "when": c[2], "source": c[3], "label": word.group(1).lower() if word else "", "section": c[5]})
    return rows


FILE_RE = re.compile(r"[\w./-]+\.(?:md|txt|html|json|csv|pdf)\b")


def _source_files(source: str) -> list[str]:
    """The saved files a Source cell names. Several may be listed, separated by commas, semicolons or '+'."""
    out = []
    source = re.sub(r"\S+://\S+", " ", source)                # a web address is a link, not a saved file
    for part in re.split(r"[,;+]", source):
        out += FILE_RE.findall(part)
    return out


def project_roots(folder: Path) -> list[Path]:
    """Where a source written 'research/x.md' may be relative to: the folders above the page folder that hold growth.json,
    else the nearest that hold a research/ folder; then the project the tool finds from the environment."""
    above = [d for d in Path(folder).resolve().parents]
    roots = [d for d in above if (d / "growth.json").is_file()] or [d for d in above if (d / "research").is_dir()][:1]
    try:
        from config import find_project
        env = find_project()
        if env and env not in roots:
            roots.append(env)
    except Exception:  # noqa: BLE001
        pass
    return roots


def resolve_source(folder: Path, path: str) -> Path | None:
    """A saved file: first against <page folder>/research/, then <page folder>/, then the project root."""
    folder = Path(folder)
    for base in (folder / "research", folder, *project_roots(folder)):
        if (base / path).exists():
            return base / path
    return None


def _kind(path: str) -> str:
    name = path.rsplit("/", 1)[-1]
    if re.search(r"(^|/)raw/", path):
        return "raw"
    m = re.match(r"stage-(\d)", name)
    return f"stage{m.group(1)}" if m else ""


def stage5_files(folder: Path) -> list[Path]:
    files = sorted((folder / "research").glob("stage-5*.md")) if (folder / "research").is_dir() else []
    return [f for f in files if not re.match(r"stage-5b", f.name)]


def stage5_status(f: Path) -> str:
    """The explicit line `Status: done | partial | blocked` in the first 15 lines of a stage 5 file, plus the 2 lines a `Kit:` line adds ('' when there is none)."""
    for line in f.read_text(errors="replace").splitlines()[:17]:
        m = re.match(r"^\W*status\W*:\s*\**\s*([A-Za-z]+)", line, re.I)
        if m:
            return m.group(1).lower()
    return ""


def stage5_problem(folder: Path) -> str | None:
    files = stage5_files(folder)
    if not files:
        return "no stage 5 file (research/stage-5*.md): stage 5, real people, cannot be skipped"
    for f in files:
        if stage5_status(f) in ("blocked", "skipped"):
            return f"{f.name} says Status: {stage5_status(f)}: stages 8 and 9 wait until real people are read (or the tries are logged and the status is partial)"
    return None


def reader_map_problems(folder) -> list[str]:
    folder = Path(folder)
    mp = folder / "research" / "reader-map.md"
    if not mp.is_file():
        return ["no reader map: write research/reader-map.md (growth research reader --template prints it)"]
    text = mp.read_text(errors="replace")
    out = []
    for name in FIELDS:
        if not _field(text, name):
            out.append(f"the reader map has no {name} line (or it is still the template's [placeholder])")
    stage = re.sub(r"[-\s]+", " ", _field(text, "Buying stage").lower())
    if "[" in stage or " | " in stage:
        out.append("the buying stage is still the template's [placeholder]; choose one of: " + ", ".join(STAGES))
    elif stage and not any(s.replace("-", " ") in stage for s in STAGES):
        out.append(f"the buying stage must be one of: {', '.join(STAGES)} (found: {_field(text, 'Buying stage')})")
    rows = reader_rows(text)
    if len(rows) < MIN_QUESTIONS:
        out.append(f"the reader map has {len(rows)} questions; it needs at least {MIN_QUESTIONS}")
    for r in rows:
        if not r["source"]:
            out.append(f"{r['q']} has no Source")
        else:
            for f in _source_files(r["source"]):
                if resolve_source(folder, f) is None:
                    out.append(f"{r['q']} names {f}, which does not exist")
        if not r["label"]:
            out.append(f"{r['q']} has no Label (proven, likely or guess)")
        elif r["label"] not in LABELS:
            out.append(f"{r['q']} has the Label '{r['label']}'; the first word must be proven, likely or guess")
    proven = sum(1 for r in rows if r["label"] == "proven")
    if rows and proven < MIN_PROVEN:
        out.append(f"only {proven} questions are labelled proven; at least {MIN_PROVEN} must come from real people or our own data")
    why = stage5_problem(folder)
    if why:
        out.append(why)
    return out


def reader_map_notes(folder) -> list[str]:
    """Notes (not problems) about the reader map itself."""
    folder = Path(folder)
    mp = folder / "research" / "reader-map.md"
    if not mp.is_file():
        return []
    out = []
    for r in reader_rows(mp.read_text(errors="replace")):
        kinds = {_kind(f) for f in _source_files(r["source"])}
        if r["label"] == "proven" and "stage6" in kinds and not kinds & {"raw", "stage1", "stage4", "stage5"}:
            out.append(f"{r['q']} is labelled proven but its Source is a facts file only: proven needs evidence the reader asks this; a sourced answer is not enough")
    for f in stage5_files(folder):
        s = stage5_status(f)
        if s == "partial":
            out.append(f"{f.name} says Status: partial: allowed when every forum and review site blocked automated reads, "
                       "if the tries are logged in a raw file and the questions are labelled likely")
        elif not s:
            out.append(f"{f.name} has no 'Status: done | partial | blocked' line in its first 15 lines: add one")
        elif s not in ("done", "blocked", "skipped"):
            out.append(f"{f.name} says Status '{s}', which is not one of done, partial, blocked")
    return out


def draft_sections(text: str) -> list[tuple[str, int]]:
    """The H2 sections of page-draft.md: (heading, words). A leading Page details table, up to its --- line, is skipped."""
    lines = text.splitlines()
    start = 0
    for n, l in enumerate(lines[:40]):
        if re.match(r"(?i)^#{1,2}\s+page details", l):
            start = n + 1                                           # at worst the heading itself is dropped, never counted as a section
            for i in range(n + 1, min(len(lines), n + 60)):
                if re.fullmatch(r"\s*---+\s*", lines[i]):
                    start = i + 1
                    break
            break
    out, head, words, fenced = [], None, 0, False
    for l in lines[start:]:
        if l.lstrip().startswith("```"):
            fenced = not fenced
        m = None if fenced else re.match(r"^##\s+(.*\S)\s*$", l)
        if m and not l.startswith("###"):
            if head is not None:
                out.append((head, words))
            head, words = m.group(1), 0
        elif head is not None:
            words += len(l.split())
    if head is not None:
        out.append((head, words))
    return out


HERO = ("hero", "intro", "top", "0")
MAX_ORDER_NOTES = 5


def _one_section(part: str, heads: list[str]) -> int | None:
    """One section reference as a position: 0 = above the first H2 (hero), n = the n-th H2 (1-based). None if there is none."""
    s = part.strip().strip("`").strip()
    if not s:
        return None
    if s.lower() in HERO:
        return 0
    m = re.fullmatch(r"(?:section\s*)?#?(\d+)", s, re.I)
    if m:
        n = int(m.group(1))
        return n if 1 <= n <= len(heads) else None
    low = s.lower()
    for i, h in enumerate(heads):
        if low in h.lower() or (len(h) > 3 and h.lower() in low):
            return i + 1
    return None


def section_positions(cell: str, heads: list[str]) -> list[int]:
    """Every section a Section cell lists ('hero, 3', '2 + 5'); a heading that holds a comma is tried whole first."""
    whole = _one_section(cell, heads)
    if whole is not None and not re.fullmatch(r"[\d\s,;+&]+", cell.strip()):
        return [whole]
    found = [_one_section(p, heads) for p in re.split(r"[,;+&]|\band\b", cell, flags=re.I)]
    return [n for n in found if n is not None]


def reader_draft_report(folder) -> tuple[list[str], list[str], int, int]:
    """(problems, notes, questions, questions answered in the draft) of page-draft.md against the reader map."""
    folder = Path(folder)
    draft = folder / "page-draft.md"
    rows = reader_rows((folder / "research" / "reader-map.md").read_text(errors="replace"))
    secs = draft_sections(draft.read_text(errors="replace"))
    heads = [h for h, _ in secs]
    problems, notes, order, answered, hit, prev = [], [], [], 0, set(), None
    for r in rows:
        pos = section_positions(r["section"], heads)
        if not pos:
            problems.append(f"{r['q']} is answered in no section of the draft (Section: '{r['section']}')")
            continue
        answered += 1
        hit.update(n - 1 for n in pos if n)
        if prev is not None and pos[0] < prev:                   # only a question that comes before the one answered just above it
            order.append(f"{r['q']} is answered in {'the hero' if pos[0] == 0 else 'section ' + str(pos[0])}, earlier than the question before it (order)")
        prev = pos[0]
    notes += order[:MAX_ORDER_NOTES]
    if len(order) > MAX_ORDER_NOTES:
        notes.append(f"and {len(order) - MAX_ORDER_NOTES} more questions answered out of order")
    total = sum(w for _, w in secs) or 1
    import research_growth as growth
    earns = growth.earning_draft_sections(folder, heads, cfg=growth.project_cfg(folder))     # a section that earns searches is never filler (#132)
    idle = [(n, h, w) for n, (h, w) in enumerate(secs) if n not in hit and n not in earns]
    notes += [f"section {n + 1} '{h}' serves no reader question: {w} words (move, merge or deepen it; cut only with a data reason in the Cuts table)" for n, h, w in idle]
    notes += growth.earning_notes(heads, earns - hit)
    share = sum(w for _, _, w in idle) / total
    if share > FILLER_SHARE:
        problems.append(f"sections that serve no reader question hold {share:.0%} of the page's words (limit {FILLER_SHARE:.0%}): move, merge or deepen them, "
                        "or add the question a section that earns searches answers to the reader map; cut only with a data reason in the brief's Cuts table")
    return problems, notes, len(rows), answered


def reader_check(folder) -> tuple[int, str]:
    import research_depth as depth
    folder = Path(folder)
    problems = reader_map_problems(folder)
    notes: list[str] = reader_map_notes(folder)
    mp = folder / "research" / "reader-map.md"
    rows = reader_rows(mp.read_text(errors="replace")) if mp.is_file() else []
    n_q, answered = len(rows), 0
    if mp.is_file():
        notes += depth.seed_notes(folder, _field, rows)
    if (folder / "page-draft.md").is_file() and mp.is_file():
        p2, n2, n_q, answered = reader_draft_report(folder)
        problems += p2
        notes += n2
    p3, n3, depth_line = depth.depth_report(folder, stage5_status, _field)
    growth = __import__("research_growth")                  # the draft against the live page and the winning range, same growth.json as depth-kept (#132)
    p4, n4, w4, grow_line = growth.depth_kept_report(folder, growth.project_cfg(folder))
    p5, n5, sweep_line = __import__("research_fresh").reader_extra(folder, cfg=growth.project_cfg(folder))      # the editor checks and the changes sweep (3.8.0)
    problems, notes = problems + p3 + p4 + p5, notes + n3 + n4 + n5
    import kit_version
    notes += kit_version.version_notes(folder)          # an old or missing Made with line is a note, never a problem
    lines = [f"problem: {p}" for p in problems] + [f"warning: {w}" for w in w4] + [f"note: {n}" for n in notes] + ([grow_line] if grow_line else []) + [depth_line + (f"; {sweep_line}" if sweep_line else "")]
    if problems:
        lines.append(f"reader map: {len(problems)} problem{'s' if len(problems) != 1 else ''}")
        return 1, "\n".join(lines)
    lines.append(f"reader map OK: {n_q} questions, {answered} answered in the draft")
    return 0, "\n".join(lines)


# ---- command line ------------------------------------------------------------------------------------------------------
def main(argv=None):
    if (sys.argv[1:] if argv is None else list(argv))[:1] in (["sweep"], ["editor"]):      # growth research sweep|editor <page folder> (3.8.0, research_fresh.py)
        return __import__("research_fresh").main(sys.argv[1:] if argv is None else list(argv))
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["init", "search", "paa", "ai", "fact", "none", "show", "check", "plan", "baseline", "sources", "reader", "outline", "stamp-version", "depth-kept"])
    ap.add_argument("path", nargs="?", default="")
    ap.add_argument("rest", nargs="*")
    ap.add_argument("--key", default="")
    ap.add_argument("--days", type=int, default=28)
    ap.add_argument("--declined", default="")
    ap.add_argument("--answered-in", default="")
    ap.add_argument("--refreeze", action="store_true")
    ap.add_argument("--template", action="store_true")
    ap.add_argument("--new-page", action="store_true", help="search: the page does not exist yet; confirm the tracker has no rows and write the window")
    ap.add_argument("--demand-from", default="", help="search --new-page: existing pages (comma separated) whose searches the new page is meant to catch")
    ap.add_argument("--replace", type=int, default=-1, help="fact: file it in place of vendor_facts[N] (a fact read again from a new copy)")
    ap.add_argument("--save", default="", help="outline: the raw folder to save the fetched page text in (with its header)")
    ap.add_argument("--page", default="", help="outline: the page's work folder; a relative --save is then taken from it (else from where you run the command)")
    for f in ("source", "raw-file", "reason", "engine", "market", "query", "summary", "seen-on", "vendor", "fact", "value", "view", "how", "source-url", "quote", "read-on", "shown-as", "locale"):
        ap.add_argument("--" + f, default="")
    a = ap.parse_args(argv)
    if a.cmd == "reader":                   # growth research reader <page folder> | --template
        if a.template:
            import kit_version
            print(READER_TEMPLATE.replace("@@KIT@@", kit_version.stage_line()), end="")
            return 0
        if not a.path or not Path(a.path).is_dir():
            sys.exit(f"{a.path or '(no folder)'} is not a folder: give the page's work folder, or --template")
        code, text = reader_check(a.path)
        print(text)
        return code
    if not a.path:
        ap.error("path is required")
    if a.cmd == "depth-kept":               # growth research depth-kept <page folder>
        return __import__("research_growth").main([a.path])
    if a.cmd == "stamp-version":            # growth research stamp-version <page folder>
        if not Path(a.path).is_dir():
            sys.exit(f"{a.path} is not a folder: give the page's work folder")
        import kit_version
        print("\n".join(kit_version.stamp_folder(a.path)))
        return 0
    if a.cmd == "outline":                  # growth research outline <url|file> [--save research/raw --page <page folder>]
        if a.page and not a.save:
            sys.exit("refused: --page only says where a relative --save starts; give --save too (for example --save research/raw)")
        return _outline(a)
    if a.cmd == "sources":                  # growth research sources <folder>: error pages saved as sources
        folder = Path(a.path)
        if not folder.is_dir():
            sys.exit(f"{a.path} is not a folder")
        import research_saved
        bad = raw_sources_problems(folder)
        bad += research_saved.soft_problems(folder, skip={b.split(": ", 1)[0] for b in bad})
        print("\n".join(bad) or f"sources OK: no saved file in {a.path} is an error page (HTTP error, 'not found' text or a script-only shell)")
        return 1 if bad else 0
    if not a.key:
        ap.error("--key is required")
    from config import PROJECT
    with atomic.locked(record_path(PROJECT, a.key)):      # load, change and save of one record under one lock
        return _command(a)


def _outline(a) -> int:
    """growth research outline: one fetch (or one saved file), only the outline printed. Exit 2 = refused or blocked, 1 = failed."""
    import research_outline as ro
    try:
        if a.path.startswith(("http://", "https://")) or ro.SHORTENED.search(a.path) or not Path(a.path).is_file():
            host, rule = "", ""
            try:
                import config
                host, rule = config.SITE_URL.split("://", 1)[-1].split("/")[0], str(config.CFG.get("live_site_rule", ""))
            except BaseException:  # noqa: BLE001  no project (or no site_url): nothing to protect
                pass
            to = ro.save_folder(a.save, a.page)
            if a.page and to and not Path(to).is_relative_to((Path(a.page) / "research").resolve()):
                print(f"note: the save folder {to} is outside {Path(a.page).resolve() / 'research'}: --save is taken from --page, so "
                      "write it relative to the page folder (for example research/raw)", file=sys.stderr)
            print(ro.outline_url(a.path, to, host, rule))
        else:
            print(ro.outline_file(a.path))
    except ro.OutlineError as e:
        print(str(e), file=sys.stderr)
        return e.code
    return 0


def _locale(a, cfg):
    """The locale a search was made in (--locale, default the primary) when the project has several or one was named; else None
    (a one-locale project files its rows exactly as before). Prints the Google parameters to use. Exits with a plain reason."""
    import locales
    try:
        locs = locales.from_cfg(cfg)
        if not a.locale and len(locs) < 2:
            return None
        loc = locales.find(locs, a.locale or None)
    except locales.LocaleError as e:
        sys.exit(f"refused: {e}")
    print(f"locale {loc['locale']}: Google parameters {loc['google_params']} (take your turn with growth pace google first)")
    return loc


def _command(a):
    from config import CFG, PROJECT
    import paths
    pk = paths.key(a.path)
    rec = load(PROJECT, a.key)
    today = dt.date.today()
    if a.cmd == "init":
        if rec:
            sys.exit(f"research/{a.key}-record.json exists; edit it with the other commands")
        print(f"wrote {save(PROJECT, a.key, blank(pk, a.key)).relative_to(PROJECT)}")
        return 0
    if rec is None:
        sys.exit(f"no record for {a.key}: growth research init {a.path} --key {a.key}")
    if a.cmd == "search" and a.new_page:
        why = research_new.fill_new_page(rec, PROJECT / "page-tracker" / "tracker.db", pk, a.days, today, [x.strip() for x in a.demand_from.split(",") if x.strip()])
        if why:
            sys.exit("refused: " + why)
    elif a.cmd == "search":
        if not fill_search(rec, PROJECT / "page-tracker" / "tracker.db", pk, a.days, today):
            sys.exit("the page tracker has no settled Search Console days for this page (growth page_tracker sync)")
    elif a.cmd == "baseline":
        if not rec.get("search"):
            sys.exit("fill the search section first: growth research search")
        old = rec.get("baseline") or {}
        approval = None
        if old.get("frozen_on"):            # frozen once: again only with the owner's approval, used once (audit H9)
            if not (a.refreeze and len(a.reason.strip()) >= 10):
                sys.exit(f"the baseline was frozen on {old['frozen_on']}; re-freezing it needs --refreeze --reason \"why\" and the "
                         f"owner's approval first: growth approve baseline {a.key} --reason \"<the same reason>\"")
            import approvals
            st, e = approvals.status(PROJECT / "docs", "baseline", a.key, approvals.baseline_content(a.key, a.reason.strip()))
            used = {x.get("approval") for x in [old] + list(old.get("history") or [])}
            if st != "ok" or e.get("id") in used or str(e.get("at", "")) < str(old.get("frozen_at", "")):
                sys.exit("no fresh owner approval for this re-freeze: " + (approvals.explain(st, e, "the re-freeze", f"growth approve baseline {a.key} --reason \"...\"")
                         if st != "ok" else f"{e.get('id')} was already used or is older than the current baseline"))
            approval = e["id"]
        history = list(old.get("history") or []) + ([{k: v for k, v in old.items() if k != "history"}] if old else [])
        rec["baseline"] = {"frozen_on": today.isoformat(), "frozen_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
                           **{k: rec["search"][k] for k in ("window", "definition", "totals", "queries")},
                           "site_totals": (rec.get("site_search") or {}).get("totals"),
                           **({"approval": approval, "reason": a.reason.strip(), "history": history} if approval else {})}
        print("baseline frozen: growth measure compares against these numbers")
    elif a.cmd == "paa":
        q = " ".join(a.rest).strip()
        if not q:
            sys.exit("give the question")
        why = source_problem(a.source, PROJECT)
        if why:
            sys.exit(f"--source: {why} (where you saw the question: the results page address or a saved capture)")
        row = {"question": q, "status": "declined" if a.declined else "chosen", "reason": a.declined, "answered_in": a.answered_in,
               "source": a.source}
        loc = _locale(a, CFG)
        if loc:
            row["locale"] = loc["locale"]
        primary = _primary_locale(CFG)
        key = _paa_key(row, primary)
        rows = rec["paa"]
        matches = [i for i, old in enumerate(rows) if _paa_key(old, primary) == key]
        if matches:
            rows[matches[0]] = row
            for i in reversed(matches[1:]):
                del rows[i]
        else:
            rows.append(row)
        saved = save(PROJECT, a.key, rec).relative_to(PROJECT)
        print(f"{'updated' if matches else 'added'} PAA question; saved {saved}")
        return 0
    elif a.cmd == "ai":
        why = source_problem(a.source, PROJECT) or future(a.seen_on, today)
        if why:
            sys.exit(f"refused: {why} (save the AI's full answer to a file, e.g. with growth journal run, and pass it as --source)")
        loc = _locale(a, CFG)
        row = {"engine": a.engine, "market": a.market or (loc["country"] if loc else ""), "query": a.query, "summary": a.summary,
               "seen_on": a.seen_on or today.isoformat(), "source": a.source}
        if loc:
            row["locale"] = loc["locale"]
        if (PROJECT / a.source).is_file():
            import hashlib
            row["source_sha256"] = hashlib.sha256((PROJECT / a.source).read_bytes()).hexdigest()
        rec["ai_answers"].append(row)
    elif a.cmd == "fact":
        row = {"vendor": a.vendor, "fact": a.fact, "value": a.value, "shown_as": a.shown_as or a.value, "view": a.view, "how_read": a.how,
               "source_url": a.source_url, "quote": a.quote, "read_on": a.read_on or today.isoformat()}
        bad = [k for k in FACT_KEYS if not str(row.get(k, "")).strip()]
        if bad or row["how_read"] not in HOW_ALL:
            sys.exit(f"a fact needs {', '.join(bad) or 'how_read raw|browser|summary'} (the vendor's own words in --quote, the view in --view)")
        if future(row["read_on"], today):
            sys.exit("refused: " + future(row["read_on"], today))
        import fact_sources
        if fact_sources.banned_problem(a.source_url, CFG):
            sys.exit("refused: " + fact_sources.banned_problem(a.source_url, CFG))
        if row["how_read"] == "raw":
            import hashlib
            row["raw_file"] = a.raw_file
            if a.raw_file and (PROJECT / a.raw_file).is_file():
                row["raw_sha256"] = hashlib.sha256((PROJECT / a.raw_file).read_bytes()).hexdigest()
            if (why := raw_problem(row, PROJECT)):
                sys.exit("refused: " + why)
        if a.replace >= 0:
            if (why := research_new.replace_fact(rec, row, a.replace)):
                sys.exit("refused: " + why)
        else:
            rec["vendor_facts"].append(row)
    elif a.cmd == "none":
        sec, why = (a.rest + [""])[0], " ".join(a.rest[1:])
        if sec not in SECTIONS and sec != "queries":
            sys.exit("name the section: paa, ai, vendor_facts or queries")
        rec[{"paa": "paa_none", "ai": "ai_none", "vendor_facts": "vendor_facts_none", "queries": "queries_none"}[sec]] = why
    elif a.cmd == "show":
        print(json.dumps(rec, indent=1, ensure_ascii=False))
        return 0
    elif a.cmd == "check":
        probs = problems(rec, today, CFG)
        print("\n".join(probs) or f"record OK: {len(rec.get('vendor_facts') or [])} vendor facts, {len(rec.get('paa') or [])} PAA questions")
        return 1 if probs else 0
    elif a.cmd == "plan":
        out = PROJECT / "research" / "plans" / f"{a.key}-from-research.md"
        out.parent.mkdir(parents=True, exist_ok=True)
        import kit_version
        out.write_text(kit_version.made_with("research plan") + "\n\n" + plan_markdown(rec))
        pj = PROJECT / "research" / "plans" / f"{a.key}.json"
        def fill(plan):
            plan["target_searches"] = target_searches(rec)
            plan["research_paa"] = [q["question"] for q in rec.get("paa") or [] if q.get("status") == "chosen"]
        atomic.update_json(pj, fill, default={"page": pk, "goal": "", "folds": []}, indent=1)
        print(f"wrote {out.relative_to(PROJECT)} and target_searches in {pj.relative_to(PROJECT)}")
        return 0
    print(f"saved {save(PROJECT, a.key, rec).relative_to(PROJECT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
