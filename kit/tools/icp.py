#!/usr/bin/env python3
"""Customer profiles (ICP, the ideal customer profile): one shared description of each customer type the business should
win, kept in the project's ICP.md (flow stage A, step A2c), and reused by every money page (#115).

  growth icp draft [--force]        draft the profiles from what the project already holds: BRAND.md (sections 1 to 3),
                                    docs/brand-scan.json, the saved Search Console queries (page-tracker/tracker.db), the
                                    inventory and the site's own built pages. Local files only: no paid call, no network.
                                    Writes ICP.md when it has no profile yet; otherwise docs/icp-draft.md (never over the owner's file).
  growth icp show                   each profile, whether the owner confirmed it, and its evidence rows
  growth icp confirm <n|name>       check the profile exists and print the command the OWNER runs in their own terminal:
                                    growth approve icp <n>. An agent cannot confirm a profile: only the owner's signed approval
                                    (docs/approvals.jsonl, hashed over the profile's wording and evidence) counts, and an edit voids it.
  growth icp check                  what growth doctor A2c says (exit 1 while no profile is owner-confirmed)

ICP.md holds one "## Profile <n>: <name>" block per customer type (who they are, what they buy, how they do it today, the
trigger, worries, evidence rows, "Confirmed by", a note that `growth approve icp` fills in), then the "Good fit", "Not a fit (do not target)" and "People who already
know us" lists. A money page's dossier says which profile it serves ("Profile: <name>").
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

FILE = "ICP.md"
DRAFT = "docs/icp-draft.md"
PLACEHOLDER = re.compile(r"<fill in[^>]*>|^<none yet>$", re.I)
OWNER = re.compile(r"(?i)^\s*owner\b[\s,:-]*(\d{4}-\d{2}-\d{2})")
PROFILE_HEAD = re.compile(r"(?m)^##\s+Profile\s+(\d+)\s*[:.-]\s*(.*?)\s*$")
FIELDS = ["Who they are (size, the money they move)", "What they buy or collect", "How they do it today (the mess or the tool they use now)",
          "What makes them switch now (the trigger)", "Worries and objections"]
LISTS = {"good_fit": r"good fit", "not_fit": r"not a fit", "know_us": r"already know us"}


def blank(s: str) -> bool:
    return not PLACEHOLDER.sub("", s or "").strip(" -|")


# ---- read ------------------------------------------------------------------------------------------------------------
def _table(block: str) -> list[list[str]]:
    rows = []
    for line in block.splitlines():
        if line.strip().startswith("|") and not re.match(r"^\|\s*-{3}", line.strip()):
            rows.append([c.strip() for c in line.strip().strip("|").split("|")])
    return rows


def parse(text: str) -> dict:
    """{"profiles": [{"n", "name", "fields": {label: wording}, "evidence": [(fact, source)], "claimed": the "Confirmed by" row
    as written, "confirmed": ""}], "good_fit": [...], "not_fit": [...], "know_us": [...]} from ICP.md. Placeholders count as
    empty. The row is only a claim: `load` fills "confirmed" from the owner's signed approval (growth approve icp)."""
    out = {"profiles": [], "good_fit": [], "not_fit": [], "know_us": []}
    heads = list(PROFILE_HEAD.finditer(text or ""))
    for i, m in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        nxt = re.search(r"(?m)^##\s+(?!Profile\b)", text[m.end():end])
        block = text[m.end(): m.end() + nxt.start() if nxt else end]
        name = PLACEHOLDER.sub("", m.group(2)).strip(" \"'")
        fields, evidence, claimed = {}, [], ""
        for cells in _table(block):
            if len(cells) < 2 or cells[0].lower() in ("field", "evidence"):
                continue
            if cells[0].lower().startswith("confirmed by"):
                mm = OWNER.match(cells[1])
                claimed = f"owner, {mm.group(1)}" if mm else ""
            elif cells[0] in FIELDS or any(cells[0].lower().startswith(f.lower().split(" (")[0]) for f in FIELDS):
                fields[cells[0]] = "" if blank(cells[1]) else cells[1]
            elif not blank(cells[0]) and not blank(cells[1]):
                evidence.append((cells[0], cells[1]))
        out["profiles"].append({"n": int(m.group(1)), "name": name, "fields": fields, "evidence": evidence, "claimed": claimed, "confirmed": ""})
    for key, rx in LISTS.items():
        sec = re.search(rf"(?ims)^##\s+[^\n]*{rx}[^\n]*\n(.*?)(?=^##\s|\Z)", text or "")
        if sec:
            out[key] = [b for b in (re.sub(r"^\s*[-*]\s+", "", ln).strip() for ln in sec.group(1).splitlines() if re.match(r"^\s*[-*]\s+", ln))
                        if not blank(b)]
    return out


def load(project) -> dict | None:
    """ICP.md parsed, with each profile's "confirmed" set only when the owner's signed approval for its current wording and
    evidence is in the log ("approval": ok | missing | changed | tampered | delegation_off). The row in the file is not trusted."""
    f = Path(project) / FILE
    try:
        doc = parse(f.read_text(errors="replace"))
    except OSError:
        return None
    import approvals
    for p in doc["profiles"]:
        state, info = approvals.status(Path(project) / "docs", "icp", str(p["n"]), approvals.icp_content(p)) if p["name"] else ("missing", None)
        p["approval"], p["approval_info"] = state, info
        if state == "ok":
            p["confirmed"] = (f"{'owner' if info.get('mode') != 'delegated' else 'owner, in chat'}, {str(info.get('at'))[:10]} ({info.get('id')})"
                              + approvals.said_note(info))
    return doc


def find_profile(project, which: str) -> dict:
    """The profile with this number or name (case does not matter). ValueError when there is none."""
    doc = load(project)
    if doc is None:
        raise ValueError(f"no {FILE} yet: growth icp draft")
    want = which.strip().lower()
    pick = next((p for p in real_profiles(doc) if str(p["n"]) == want or p["name"].lower() == want), None)
    if pick is None:
        raise ValueError(f"no profile '{which}' in {FILE} (profiles: {', '.join(str(p['n']) + ' ' + p['name'] for p in real_profiles(doc)) or 'none'})")
    return pick


def show_profile(p: dict) -> str:
    """The profile as the owner sees it in the approval screen."""
    lines = [f"Profile {p['n']}: {p['name']}", *(f"  {k}: {v or '(empty)'}" for k, v in p["fields"].items()), "  Evidence:"]
    return "\n".join(lines + [f"    - {a} ({b})" for a, b in p["evidence"]] if p["evidence"] else lines + ["    (none yet)"])


def mark_row(project, n: int, text: str) -> None:
    """After the owner's approval: write it into the profile's "Confirmed by" row, so the file shows it. The row is a note for
    people; doctor reads the signed log, and the row is not part of what the owner approved."""
    f = Path(project) / FILE
    body = f.read_text()
    heads = list(PROFILE_HEAD.finditer(body))
    pick = next((m for m in heads if int(m.group(1)) == n), None)
    if pick is None:
        return
    end = next((m.start() for m in heads if m.start() > pick.start()), len(body))
    block = body[pick.end():end]
    row = f"| Confirmed by | {text} |"
    new, k = re.subn(r"(?m)^\|\s*Confirmed by\s*\|.*\|\s*$", row, block, count=1)
    if not k:
        new = block.rstrip("\n") + "\n\n" + row + "\n\n"
    f.write_text(body[:pick.end()] + new + body[end:])


def real_profiles(doc: dict) -> list[dict]:
    """Profiles with a name (a template block that was never filled is not a profile)."""
    return [p for p in (doc or {}).get("profiles", []) if p["name"]]


def names(doc: dict) -> list[str]:
    return [p["name"] for p in real_profiles(doc)]


# ---- doctor A2c --------------------------------------------------------------------------------------------------------
def finished_onboarding(project) -> bool:
    """A project that finished stage A before step A2c existed (the setup task is done) or already does page work."""
    try:
        import records
        tasks = records.tasks_doc(project)["tasks"]
    except Exception:  # noqa: BLE001  no task list: not finished
        return False
    return any(t.get("title") == "Project setup" and t.get("status") == "done" for t in tasks) or any(t.get("page") for t in tasks)


def status(project) -> tuple[str, str]:
    """(state, what) for growth doctor A2c: "ok", "warn" (counts as done, with the reason) or "fail".
    A profile counts only with the owner's signed approval of its current wording (growth approve icp <n>); a "Confirmed by"
    row typed into ICP.md is a claim, not a confirmation. A project that finished onboarding before this step existed gets
    "warn" instead of "fail", so an upgrade never blocks it."""
    doc = load(project)
    profs = real_profiles(doc) if doc else []
    conf = [p for p in profs if p["confirmed"]]
    if not conf:
        what = (f"{FILE} has {len(profs)} profile(s), none confirmed by the owner" if profs else
                f"no customer profile yet ({FILE} missing)" if doc is None else f"{FILE} has no filled profile")
        why = _not_approved(profs)
        if why:
            what += f" ({why})"
        if finished_onboarding(project):
            return "warn", what + " (this project finished onboarding before step A2c existed: page work goes on; add the profiles soon)"
        return "fail", what
    notes = [f"profile {p['n']} ({p['name']}) has no evidence row" for p in profs if not p["evidence"]]
    if not doc["not_fit"]:
        notes.append("the 'Not a fit (do not target)' list is empty")
    unconfirmed = [p for p in profs if not p["confirmed"]]
    base = f"{len(conf)} of {len(profs)} profile(s) confirmed by the owner" + (f" ({', '.join(p['name'] for p in unconfirmed)} not yet)" if unconfirmed else "")
    why = _not_approved(unconfirmed)
    if why:
        notes.append(why)
    base += "".join(f"; profile {p['n']} was approved in chat{approvals_said(p['approval_info'])}" for p in conf
                    if (p.get("approval_info") or {}).get("mode") == "delegated")
    return ("warn", base + "; " + "; ".join(notes)) if notes else ("ok", base)


def approvals_said(info) -> str:
    import approvals
    return approvals.said_note(info).replace(" (said in chat: ", ", the owner's words: ").rstrip(")")


def _not_approved(profs: list[dict]) -> str:
    """Why profiles with no valid approval are not confirmed: a claimed row, an edit after approval, a log that cannot be trusted."""
    bits = []
    for p in profs:
        if p.get("approval") == "tampered":
            return "the approvals log cannot be trusted; the owner checks it with growth approve verify"
        if p.get("approval") == "changed":
            bits.append(f"profile {p['n']} changed after the owner approved it")
        elif p.get("approval") == "delegation_off":
            bits.append(f"profile {p['n']} was approved under a delegation that is now off")
        elif p.get("claimed"):
            bits.append(f"profile {p['n']} says '{p['claimed']}' in {FILE}, but that row is only a claim: no signed approval")
    return "; ".join(bits) + ("; the owner approves it in their own terminal: growth approve icp <n>" if bits else "")


FIX = 'growth icp draft, fill ICP.md with the owner, then the OWNER runs growth approve icp <n> in their own terminal for each profile that is right'


# ---- draft (local data only) -------------------------------------------------------------------------------------------
def _brand_sections(project) -> dict:
    try:
        from brandkit import extract
        text = (Path(project) / "BRAND.md").read_text(errors="replace")
    except (OSError, ImportError):
        return {}
    b = extract.bullets(text)
    rows = {}
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")] if line.startswith("|") else []
        if len(cells) >= 2 and not blank(cells[1]) and cells[0] in ("Business name", "Category phrase", "What it does", "One-line hook"):
            rows[cells[0]] = cells[1]
    return {"buyers": [x for x in b.get("3", []) if not blank(x)], "offer": [x for x in b.get("2", []) if not blank(x)], "rows": rows}


def _scan(project) -> dict:
    try:
        return json.loads((Path(project) / "docs" / "brand-scan.json").read_text())
    except (OSError, ValueError):
        return {}


def _queries(project, limit=8) -> list[tuple[str, int]]:
    """The searches with the most impressions in the saved Search Console data (read-only; nothing is fetched)."""
    db = Path(project) / "page-tracker" / "tracker.db"
    if not db.is_file():
        return []
    try:
        c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        rows = c.execute("select query, sum(impressions) from search_queries where query <> '' group by query order by 2 desc limit ?", (limit,)).fetchall()
        c.close()
        return [(q, int(n or 0)) for q, n in rows]
    except sqlite3.Error:
        return []


AUDIENCE = re.compile(r"(?i)\bfor\s+((?:small|local|growing|busy|independent|new|online|b2b|solo|family|mid-sized|large)?\s*[a-z][a-z-]+(?:\s+[a-z][a-z-]+){0,3}?)"
                      r"\s+(?:who|that|to|with|in)\b")


def _site_lines(project, cfg) -> list[tuple[str, str]]:
    """(phrase, page) pairs from the site's own built pages: the title, description and H1 that say who the product is for."""
    from html.parser import HTMLParser
    root = None
    b = cfg.get("build_dir") or ""
    if b:
        q = Path(b).expanduser()
        root = q if q.is_absolute() else ((Path(project) / cfg.get("site_repo", "") / q) if cfg.get("site_repo") else Path(project) / q)
    elif cfg.get("site_dir"):
        root = Path(project) / cfg["site_dir"]
    if not root or not root.is_dir():
        return []

    class Grab(HTMLParser):
        def __init__(self):
            super().__init__()
            self.bits, self._in = [], None

        def handle_starttag(self, tag, attrs):
            a = dict(attrs)
            if tag in ("title", "h1", "h2"):
                self._in = tag
            if tag == "meta" and (a.get("name") or "").lower() == "description":
                self.bits.append(a.get("content") or "")

        def handle_endtag(self, tag):
            if tag == self._in:
                self._in = None

        def handle_data(self, d):
            if self._in:
                self.bits.append(d)
    out = []
    for f in sorted(root.rglob("*.html"))[:60]:
        g = Grab()
        try:
            g.feed(f.read_text(errors="replace")[:400_000])
        except Exception:  # noqa: BLE001  one unreadable page is skipped
            continue
        page = "/" + str(f.relative_to(root)).removesuffix("index.html").removesuffix(".html")
        for bit in g.bits:
            for m in AUDIENCE.finditer(" ".join(bit.split())):
                out.append((m.group(1).strip(), page))
    seen, uniq = set(), []
    for phrase, page in out:
        if phrase.lower() not in seen:
            seen.add(phrase.lower())
            uniq.append((phrase, page))
    return uniq[:6]


def draft_text(project, cfg: dict) -> tuple[str, int]:
    """The draft ICP.md and how many profiles it proposes. Every profile is unconfirmed; every evidence row names its file."""
    bs, scan, queries, site = _brand_sections(project), _scan(project), _queries(project), _site_lines(project, cfg)
    names_ = list(bs.get("buyers") or [])
    if not names_:
        names_ = [p for p, _ in site][:3]
    findings = (scan.get("findings") or {}) if scan else {}
    desc = ((findings.get("company") or {}).get("home") or {}).get("description") or ""
    offer = "; ".join(bs.get("offer") or []) or (bs.get("rows") or {}).get("What it does", "")
    today = dt.date.today().isoformat()
    L = [f"---\ntitle: Customer profiles (ICP)\nupdated: {today}\n---\n", "# Customer profiles (ICP)\n",
         f"**Draft from `growth icp draft` on {today}, from local files only.** Check every line with the owner, add real quotes with links, "
         "then the owner approves each profile that is right, in their own terminal: `growth approve icp <n>`. A money page starts its buyer research "
         "here (money-page playbook Part 1 B) and says which profile it serves (`Profile: <name>` in its dossier).\n"]
    for i, name in enumerate(names_ or ["<fill in: a short name for this customer type>"], start=1):
        short = re.split(r"[:;(]| - | — ", name)[0].strip().rstrip(".,") if names_ else name
        L += [f"## Profile {i}: {short[:80]}\n", "| Field | Wording |", "| --- | --- |",
              f"| {FIELDS[0]} | {name if names_ else '<fill in>'} |", f"| {FIELDS[1]} | {offer or '<fill in>'} |",
              f"| {FIELDS[2]} | <fill in> |", f"| {FIELDS[3]} | <fill in> |", f"| {FIELDS[4]} | <fill in> |",
              "| Confirmed by | <fill in: \"owner, <date>\" once the owner says this profile is right> |", "",
              "Evidence (product facts, search data, real quotes with links):\n", "| Evidence | Source |", "| --- | --- |"]
        ev = []
        if names_ and bs.get("buyers"):
            ev.append((f"BRAND.md names this buyer type: {name}", "BRAND.md section 3"))
        if offer:
            ev.append((f"What the business sells: {offer[:160]}", "BRAND.md section 2" if bs.get("offer") else "BRAND.md section 1"))
        if desc and i == 1:
            ev.append((f"The site describes itself: {desc[:160]}", "docs/brand-scan.json"))
        for phrase, page in site:
            if i == 1 or phrase.lower() in name.lower():
                ev.append((f"The site says it is for {phrase}", f"the built page {page}"))
        if i == 1:
            for q, n in queries[:5]:
                ev.append((f"Search: \"{q}\" ({n} impressions)", "page-tracker/tracker.db (saved Search Console data)"))
        L += [f"| {a.replace('|', '/')} | {b} |" for a, b in ev] or ["| <fill in> | <fill in> |"]
        L.append("")
    L += ["## Good fit\n", "- <fill in: the kinds of customer the business serves best, one per line>\n",
          "## Not a fit (do not target)\n", "- <fill in: who no page should aim at, and why, one per line>\n",
          "## People who already know us\n", "- <fill in: existing customers, partners or a community that already knows the name>\n"]
    return "\n".join(L), len(names_)


def draft(project, cfg: dict, force: bool = False) -> tuple[Path, int]:
    project = Path(project)
    text, n = draft_text(project, cfg)
    doc = load(project)
    target = project / FILE if (doc is None or not real_profiles(doc) or force) else project / DRAFT
    if target == project / FILE and (project / FILE).is_file():
        (project / (FILE + ".bak")).write_text((project / FILE).read_text())
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text)
    return target, n


def confirm(project, which: str, by: str = "") -> dict:
    """The helper behind `growth icp confirm`: check the profile exists and say what the owner runs. It records nothing: a
    confirmation is the owner's signed approval (growth approve icp), which an agent cannot make. A `by` that is given must
    still be a real date that is not in the future. Returns the profile."""
    if by:
        problem = claim_problem(by)
        if problem:
            raise ValueError(problem)
    return find_profile(project, which)


def claim_problem(by: str) -> str:
    """Why a "owner, <date>" claim is no good (not in that form, not a real date, in the future), or ""."""
    m = OWNER.match(by or "")
    if not m:
        return 'say who and when in the form "owner, 2026-12-14"'
    try:
        day = dt.date.fromisoformat(m.group(1))
    except ValueError:
        return f"{m.group(1)} is not a real date"
    return f"{day} is in the future" if day > dt.date.today() else ""


# ---- the money-page check ----------------------------------------------------------------------------------------------
SERVES = re.compile(r"(?im)^[\s>*_-]*(?:customer\s+)?profile(?:\s+served)?\s*[*_]*\s*[:=-]\s*(.+)$")


def served(text: str, doc: dict) -> tuple[str, str]:
    """(profile name, problem) for a dossier or brief: the profile its "Profile: <name>" line names, or why not."""
    m = SERVES.search(text or "")
    if not m:
        return "", "names no customer profile (add a line 'Profile: <name>' from ICP.md)"
    said = re.sub(r"[*_`]", "", m.group(1)).strip(" .").lower()
    profs = real_profiles(doc)
    # 1. a profile by its exact name or number: "Small businesses" is the profile even when a not-fit line starts with the same words
    for p in profs:
        if said in (p["name"].lower(), str(p["n"]), f"profile {p['n']}"):
            return p["name"], ""
    # 2. a not-fit entry, compared whole (or its name before the first colon or dash), never as a part of a longer phrase
    for nf in (doc or {}).get("not_fit", []):
        whole = nf.strip(" .").lower()
        if said and said in (whole, re.split(r"\s*(?::|\s-\s|\s\u2014\s)", whole, maxsplit=1)[0].strip()):
            return "", f"serves '{m.group(1).strip()}', which ICP.md lists as not a fit (do not target)"
    # 3. a looser match on a profile (its name inside the line, or "Profile 2 ...")
    for p in profs:
        if p["name"].lower() in said or re.match(rf"{p['n']}\b", said) or f"profile {p['n']}" in said:
            return p["name"], ""
    return "", f"names '{m.group(1).strip()}', which is not a profile in ICP.md ({', '.join(names(doc)) or 'none yet'})"


# ---- command -----------------------------------------------------------------------------------------------------------
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="growth icp", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("draft", help="draft the profiles from local data only")
    p.add_argument("--force", action="store_true", help="replace ICP.md even when it holds profiles (the old file is kept as ICP.md.bak)")
    sub.add_parser("show", help="each profile, confirmed or not, with its evidence")
    p = sub.add_parser("confirm", help="print the command the owner runs to confirm one profile (an agent cannot confirm it)")
    p.add_argument("profile", help="the profile's number or name")
    p.add_argument("--by", default="", help="not used: only the owner's signed approval counts")
    sub.add_parser("check", help="what growth doctor A2c says")
    a = ap.parse_args(argv)
    from config import CFG, PROJECT
    if a.cmd == "draft":
        f, n = draft(PROJECT, CFG, a.force)
        rel = f.relative_to(PROJECT)
        print(f"Wrote {rel}: {n} profile(s) drafted from local files (BRAND.md, docs/brand-scan.json, saved search data, the built pages)."
              + ("" if n else " Nothing named a customer type: fill the profiles with the owner.")
              + (f" {FILE} already holds profiles, so the draft went to {rel}: copy what is right." if rel.as_posix() == DRAFT else ""))
        print("Next: go through each profile with the owner; the owner then runs growth approve icp <n> in their own terminal for each one that is right.")
        return 0
    if a.cmd == "confirm":
        try:
            p = confirm(PROJECT, a.profile, a.by)
        except (ValueError, OSError) as e:
            sys.exit(f"Not changed: {e}")
        print(f"Profile {p['n']} '{p['name']}' is {'already confirmed by the owner' if p['confirmed'] else 'NOT confirmed yet'}.")
        if not p["confirmed"]:
            print(f"Only the owner can confirm it. The owner runs, in their own terminal:  growth approve icp {p['n']}")
        return 0
    doc = load(PROJECT)
    if a.cmd == "show":
        if doc is None:
            print(f"No {FILE} yet. Start with: growth icp draft")
            return 0
        for p in real_profiles(doc):
            print(f"{p['n']}. {p['name']}: {'confirmed (' + p['confirmed'] + ')' if p['confirmed'] else 'NOT confirmed'}, {len(p['evidence'])} evidence row(s)")
        print(f"Not a fit: {', '.join(doc['not_fit']) or 'none recorded'}")
        return 0
    st, what = status(PROJECT)
    print(f"{st.upper()}  A2c Customer profiles: {what}" + ("" if st == "ok" else f"\n      fix: {FIX}"))
    return 1 if st == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
