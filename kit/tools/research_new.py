#!/usr/bin/env python3
"""growth research: the parts for a page that does not exist yet, and filing a fact again (#104, #112).

  growth research search <path> --key K --new-page [--demand-from /a,/b] [--days 28]
        A planned new page has no Search Console rows, so the usual `search` has nothing to copy. This asks the tracker whether
        the path has ANY row: if it has, it refuses (use plain `search`). If it has none, it writes the window (the last
        settled days), search.new_page = true, zero totals, and the top searches of the existing pages named in --demand-from
        (the demand the new page is meant to catch). With no demand pages it writes a queries_none reason itself.
  growth research fact ... --replace <index>   file the fact again in place of vendor_facts[index] (a fact read from a new copy)

`growth research check` keeps asking the tracker: a record marked new_page whose path has rows in the tracker fails.
"""
from __future__ import annotations

import datetime as dt
import sqlite3
from pathlib import Path

SETTLE_DAYS = 3          # Search Console numbers settle after about three days


def _db(project) -> Path:
    return Path(project) / "page-tracker" / "tracker.db"


def tracker_rows(db: Path, path_key: str) -> int | None:
    """How many daily rows the tracker holds for a path, ever. None when there is no tracker to ask."""
    if not Path(db).exists():
        return None
    c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        return c.execute("SELECT count(*) FROM search WHERE path=?", (path_key,)).fetchone()[0]
    except sqlite3.Error:
        return None
    finally:
        c.close()


def fill_new_page(rec: dict, db: Path, path_key: str, days: int, today: dt.date, demand_from: list[str] | None = None) -> str | None:
    """Write the search section of a planned new page. Returns the reason it was refused, or None when it was written."""
    import paths
    import research
    n = tracker_rows(db, path_key)
    if n is None:
        return "there is no page tracker to ask (growth page_tracker sync): a new page is only confirmed against it"
    if n:
        return (f"the tracker has {n} day(s) of rows for {path_key}: it is not a new page; run growth research search without "
                "--new-page")
    last = None
    c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        last = c.execute("SELECT max(day) FROM search WHERE final=1").fetchone()[0]
    finally:
        c.close()
    to = research.day(last) or (today - dt.timedelta(days=SETTLE_DAYS))
    frm = to - dt.timedelta(days=days - 1)
    queries, used, empty = [], [], []
    for p in demand_from or []:
        pk = paths.key(p)
        rows = research.tracker_queries(db, pk, 10) if tracker_rows(db, pk) else []
        (used if rows else empty).append(pk)
        queries += [{**q, "from_page": pk} for q in rows]
    if empty:
        return f"no tracker rows for the demand page(s) {', '.join(empty)}: name existing pages that have Search Console data"
    window = {"from": frm.isoformat(), "to": to.isoformat()}
    rec["search"] = {"scope": "page", "source": f"page tracker (Search Console): no rows for {path_key}, a new page", "new_page": True,
                     "window": window, "definition": f"a planned new page: the tracker holds no rows for {path_key}; the demand is read from "
                     + (", ".join(used) if used else "no existing page"),
                     "totals": {"clicks": 0, "impressions": 0, "position": None}, "queries": queries}
    if not queries and len(str(rec.get("queries_none", "")).strip()) < 8:
        rec["queries_none"] = f"new page: the tracker has no Search Console rows for {path_key} yet"
    return None


def new_page_problem(rec: dict, project) -> str | None:
    """A record marked new_page whose path the tracker already has rows for (the page is live: use the real numbers)."""
    sr = rec.get("search") or {}
    if not sr.get("new_page") or not project:
        return None
    n = tracker_rows(_db(project), str(rec.get("page", "")))
    if n:
        return (f"search: marked new_page, but the tracker has {n} day(s) of rows for {rec.get('page')}; run growth research search "
                "(without --new-page) to take the page's real numbers")
    return None


def replace_fact(rec: dict, row: dict, index: int) -> str | None:
    """Put row in place of vendor_facts[index]. Returns the reason it cannot, else None."""
    facts = rec.get("vendor_facts") or []
    if not 0 <= index < len(facts):
        return f"--replace {index}: the record has {len(facts)} vendor fact(s), numbered from 0"
    facts[index] = row
    return None
