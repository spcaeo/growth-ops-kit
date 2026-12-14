"""Code proxies for the judgment rules: a person must look, check or decide, and the program checks that the
evidence of it exists and is fresh (screenshots newer than the page's last change, journal entries, research files)."""
from __future__ import annotations

import datetime as dt
import json
import re
from zoneinfo import ZoneInfo

from .core import ALL, Missing, check, mtime
import fingerprint  # noqa: E402  kit/tools/fingerprint.py: the page as served
import paths  # noqa: E402  kit/tools/paths.py: one form of a site path
import records  # noqa: E402  kit/tools/records.py: the one access layer for tasks, journal and verdicts

FRESH_DAYS = 30
DOSSIER_WORDS = 20
# One naming rule for research files, the same in book/playbooks/cluster-redesign.md. The page key comes first and the
# pattern is matched on the rest of the name: "-audit-<date>" or "-review-<date>" for the independent review (a date is
# required, so a page key that merely contains "review" does not pass); "-research-check", "-fact-check", "-claims" or
# "-research-<date>" for the fact check.
DATE = r"\d{4}-\d{2}-\d{2}"
REVIEW_NAME = rf"-(audit|review)-(?!fixes-).*{DATE}"   # never the builder's review-fixes file (24 Nov 2026)
RESEARCH_NAME = rf"-(research-check|fact-check|claims)\b|-research-{DATE}"


def at(e, tz):
    """A journal entry's time as an aware datetime (journal.parse_at: one reader for the time and its zone). None when the
    time is missing or has no real zone: such an entry is not counted. `tz` is kept for the callers' signature."""
    import journal
    return journal.parse_at(e.get("at"))


def tz(ctx):
    return ZoneInfo(ctx.cfg.get("timezone", "UTC"))


def shots(ctx):
    rdir = ctx.need_file(ctx.project / "research", "mkdir research")
    key = ctx.need_key()
    dirs = [d for d in rdir.iterdir() if d.is_dir() and key in d.name and d.name.endswith("-shots")]
    if not dirs:
        raise Missing(f"research/*{key}*-shots/", "take the screenshots into research/<page>-shots/<name>-<width>.png")
    return [p for d in dirs for p in d.rglob("*.png")]  # subfolders too (e.g. sketch/), per style round


SHOT_MIN_BYTES, SHOT_MAX_BYTES = 1000, 60_000_000


def png_size(p):
    """(width, height) of a real PNG file, else None."""
    try:
        with open(p, "rb") as f:
            head = f.read(24)
    except OSError:
        return None
    if len(head) < 24 or head[:8] != b"\x89PNG\r\n\x1a\n" or head[12:16] != b"IHDR":
        return None
    return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")


def shot_problem(p, width):
    """None when the file is a real screenshot taken at `width` px (1x, 1.5x, 2x or 3x); else why not (audit H2: a
    zero-byte file named a-1366.png counted)."""
    try:
        size = p.stat().st_size
    except OSError:
        return "unreadable"
    if not SHOT_MIN_BYTES <= size <= SHOT_MAX_BYTES:
        return f"{size} bytes is not a screenshot"
    wh = png_size(p)
    if not wh:
        return "not a PNG image"
    w, h = wh
    if not any(abs(w - width * k) <= max(4, width * k * 0.02) for k in (1, 1.5, 2, 3)) or not 200 <= h <= 60000:
        return f"{w}x{h} px is not a {width} px wide page"
    return None


def fresh_widths(ctx, widths):
    files = shots(ctx)
    have, since = {}, None
    for p in files:
        m = re.search(r"-(\d{3,4})\.png$", p.name)
        if not m or shot_problem(p, int(m.group(1))):
            continue
        # shots stored with the page's fingerprint (growth fingerprint record) stay fresh while the built page is the same
        if not ctx.unchanged_since((fingerprint.shots_sidecar(p.parent).get(paths.key(ctx.need_path())))):
            if since is None:
                since = ctx.last_change_time()
            if mtime(p) < since:
                continue
        have.setdefault(int(m.group(1)), []).append(p.name)
    return [w for w in widths if w not in have], have


def tagged_after_commit(ctx, tag):
    """The page's journal entries with this tag that still hold: filed with a fingerprint equal to the page's built output now
    (fresh whatever commits came since), else filed after the page's last change (the commit-based rule, for old evidence)."""
    here = paths.key(ctx.need_path())
    tagged = [e for e in ctx.page_entries() if tag in (e.get("tags") or [])]
    out, t0 = [], None
    for e in tagged:
        if ctx.unchanged_since((e.get("fp") or {}).get(here)):
            out.append(e)
            continue
        if t0 is None:        # journal times are kept to the minute; compare at the minute, so an entry filed in the commit's minute counts
            t0 = dt.datetime.fromtimestamp(ctx.last_change_time(), tz(ctx)).replace(second=0, microsecond=0)
        if (at(e, tz(ctx)) or t0) >= t0:
            out.append(e)
    return out


@check("ev.shots-1366-390", "158", ALL, "screenshots at 1366 and 390 px, newer than the page's last change (the designer's look)", needs="project")
def shots_158(ctx):
    miss, have = fresh_widths(ctx, (1366, 390))
    ctx.verdict([f"no {w}px shot newer than the page's last change" for w in miss],
                f"{len(have.get(1366, []))} shots at 1366 and {len(have.get(390, []))} at 390, newer than the page's last change",
                "look at every screen at 1366 and 390 as a demanding designer and save the shots in research/<page>-shots/ (rule 158)")


@check("ev.shots-widths", "106", ALL, "screenshots at 360, 390, 820, 1280 and 1920 px, newer than the page's last change", needs="project")
def shots_106(ctx):
    miss, _ = fresh_widths(ctx, (360, 390, 820, 1280, 1920))
    ctx.verdict([f"no {w}px shot" for w in miss], "shots at all five widths, newer than the page's last change",
                "check the page at 360, 390, 820, 1280 and 1920 and save <name>-<width>.png (rules 106, 68, 39)")


def lead_signs_off(ctx):
    """True when the owner delegated sign-off for this page to the lead (growth.json decision_delegation: listed page,
    not expired, the owner's words) AND the lead has filed its own decision for the page with 'VERDICT: OK'."""
    cd = ctx.cfg.get("decision_delegation") or {}
    try:
        until = dt.date.fromisoformat(str(cd.get("until")))
    except ValueError:
        return False
    if until < dt.date.today() or len(str(cd.get("why") or "")) < 20:
        return False
    if paths.key(ctx.need_path()) not in {paths.key(x) for x in cd.get("pages") or []}:
        return False
    return any(e.get("kind") == "decision" and re.search(r"\bVERDICT:\s*OK\b", f"{e.get('title') or ''} {e.get('text') or ''}")
               for e in ctx.page_entries())


def delegation_until(e):
    """The end date of an owner's delegation decision (title 'Delegation: ...', text '... until YYYY-MM-DD'), else None."""
    if not str(e.get("title") or "").lower().startswith("delegation"):
        return None
    m = re.search(r"until\s+(\d{4}-\d{2}-\d{2})", str(e.get("text") or "") + " " + str(e.get("title") or ""))
    try:
        return dt.date.fromisoformat(m.group(1)) if m else None
    except ValueError:
        return None


@check("ev.decision", "116", ALL, "the owner's check-in or yes for this page is filed as a journal decision", needs="project")
def decision(ctx):
    import approvals
    d = [e for e in ctx.page_entries() if e.get("kind") == "decision" and "of" not in e]
    docs = ctx.docs or (ctx.project / "docs")
    states = [(e, approvals.status(docs, "decision", e.get("id"), approvals.decision_content(e))) for e in d]
    good = [e for e, (st, _) in states if st == "ok"]
    deleg = [e for e in good if delegation_until(e) is not None]
    own = [e for e in good if e not in deleg]
    if own:
        ctx.ok(f"{len(own)} owner-approved decision(s), latest {own[-1]['id']}: {own[-1].get('title', '')[:60]}")
        return
    # The owner may delegate: ONE owner-approved decision titled "Delegation: ..." that lists the pages and says
    # "until YYYY-MM-DD". Then the lead's own decision for the page ("VERDICT: OK" in its text) stands in for the owner's
    # look, for the listed pages, until that date. The delegation's pages, title and text are signed, so its scope
    # cannot be widened after the owner approved it.
    today = dt.date.today()
    live = [e for e in deleg if delegation_until(e) >= today]
    # Or the owner's delegation written in growth.json "decision_delegation" {to, pages, until, why}: for owners who give
    # it in chat instead of running growth approve. growth.json is closed to the operating agent (deny rules), so only
    # the owner or the lead can write it; "why" must quote the owner.
    cd = ctx.cfg.get("decision_delegation") or {}
    try:
        cd_until = dt.date.fromisoformat(str(cd.get("until"))) if cd else None
    except ValueError:
        cd_until = None
    cd_pages = {paths.key(x) for x in cd.get("pages") or []}
    if cd_until and cd_until >= today and len(str(cd.get("why") or "")) >= 20 and paths.key(ctx.need_path()) in cd_pages:
        live = live + [{"id": "growth.json decision_delegation", "title": "Delegation", "text": f"until {cd_until}"}]
    verdict = [e for e in d if e not in good and re.search(r"\bVERDICT:\s*OK\b", str(e.get("text") or "") + str(e.get("title") or ""))]
    if live and verdict:
        ctx.ok(f"lead's VERDICT {verdict[-1]['id']} under the owner's delegation {live[-1]['id']} (until {delegation_until(live[-1])})")
        return
    if deleg and not live:
        ctx.fail(f"the owner's delegation {deleg[-1]['id']} ended on {delegation_until(deleg[-1])}",
                 "the owner approves this page (growth approve decision <id>) or a new delegation (rules 0, 116)")
        return
    if live:
        ctx.fail(f"delegated to the lead (owner's {live[-1]['id']}), but no lead decision with 'VERDICT: OK' is filed for this page",
                 "the lead files it: growth journal add --page <path> --kind decision --title 'Lead VERDICT: OK' --text '...' (rule 116)")
        return
    if good:
        ctx.ok(f"{len(good)} owner-approved decision(s), latest {good[-1]['id']}: {good[-1].get('title', '')[:60]}")
    elif d:
        e, (st, info) = states[-1]          # filed, but the owner never approved it (anyone can file a journal entry)
        ctx.fail(approvals.explain(st, info, f"decision {e['id']}", f"growth approve decision {e['id']}"),
                 "the owner approves the decision in their own terminal: growth approve decision <journal id> (rules 0, 116)")
    else:
        ctx.fail("no owner decision filed for this page", "file the owner's answer: growth journal add --page <path> --kind decision ..., "
                 "then the owner runs growth approve decision <id> in their own terminal (rules 0, 116)")


def research_fresh(ctx, pattern, what, fix, min_lines=1, need_url=False):
    files = ctx.research(pattern)
    cut = (dt.datetime.now() - dt.timedelta(days=FRESH_DAYS)).timestamp()
    def real(f):
        t = f.read_text(errors="replace")
        return len([ln for ln in t.splitlines() if ln.strip()]) >= min_lines and (not need_url or re.search(r"https?://\S+", t))
    fresh = [f for f in files if mtime(f) >= cut and real(f)]
    if fresh:
        ctx.ok(f"{what}: {fresh[-1].name}")
    else:
        ctx.fail(f"no {what} in research/ within {FRESH_DAYS} days", fix)


@check("ev.research-check", "5", ALL, "a fact check of the page's claims against official sources, within 30 days", needs="project")
def research_check(ctx):
    research_fresh(ctx, RESEARCH_NAME, "fact check (5+ lines citing at least one source address)",
                   "check every claim against its official source and save research/<page>-research-check-<date>.md, or the researcher's "
                   "research/<page>-research-<date>.md, with each claim and its source URL (rules 5, 6)", min_lines=5, need_url=True)


@check("ev.dossier", "27", ("money", "hub"), "the page's research dossier (32 questions, competitors) exists", needs="project")
def dossier(ctx):
    files = ctx.research(r"dossier")
    if not files:
        ctx.fail("no dossier in research/", "run the money-page research (32-question dossier) first (rule 27; book/02-owner-rules.md 'Money pages are unique')")
        return
    text = files[-1].read_text(errors="replace")
    heads = list(re.finditer(r"(?m)^#{2,4}\s*(Q|Question\s*)?\d{1,2}\b.*$", text))
    # a question counts only with an answer under it (audit H2: 32 bare headings passed)
    n = sum(1 for i, m in enumerate(heads)
            if len(re.findall(r"\w+", text[m.end():heads[i + 1].start() if i + 1 < len(heads) else len(text)])) >= DOSSIER_WORDS)
    ctx.verdict([f"{files[-1].name} answers {n} of 32 questions ({DOSSIER_WORDS}+ words each)"] if n < 32 else [], f"{files[-1].name}: {n} questions answered",
                f"answer all 32 dossier questions, {DOSSIER_WORDS} words or more under each (money-page playbook)")


@check("ev.icp-profile", "27", ("money",), "the page's dossier names the customer profile it serves, from ICP.md (WARN)", needs="project")
def icp_profile(ctx):
    """#115: a money page starts from the shared customer profiles and says which one it serves; a profile listed as not a
    fit is never the target. A WARN, never a FAIL: projects older than ICP.md keep passing."""
    import icp
    doc = icp.load(ctx.project)
    if doc is None or not icp.real_profiles(doc):
        ctx.warn("no customer profiles yet (ICP.md)", "growth icp draft, then confirm each profile with the owner (book/01-flow.md A2c)")
        return
    try:
        files = ctx.research(r"dossier")
    except Missing:
        files = []
    if not files:
        ctx.skip("no dossier yet (ev.dossier asks for it)")
        return
    name, problem = icp.served(files[-1].read_text(errors="replace"), doc)
    if problem:
        ctx.warn(f"{files[-1].name} {problem}",
                 f"start the buyer part of the dossier from ICP.md and name the profile the page serves: 'Profile: <name>' ({', '.join(icp.names(doc))})")
    else:
        ctx.ok(f"{files[-1].name} serves the customer profile '{name}'")


def checklist_ids(ctx):
    """The ids (R1, R2 ...) of kit/checklists/review.md: the fixed list every independent review answers."""
    f = ctx.kit_dir / "checklists" / "review.md"
    return re.findall(r"(?m)^- \*\*(R\d+)\b", f.read_text()) if f.is_file() else []


VERDICT = r"(?mi)^[\s>*_`|-]*(?:\[.\]\s*)?(R\d+)\b[\s:.)*_`|-]*(pass(?:ed)?|fixed|n/a)\b"


def review_problems(text, ids):
    """What an independent review file still lacks: a verdict (pass, fixed, n/a) for every checklist id, and a reviewer
    who is not the builder."""
    got = {m.group(1).upper() for m in re.finditer(VERDICT, text)}
    out = [f"{i} has no verdict (pass, fixed or n/a)" for i in ids if i not in got]
    rev = re.search(r"(?mi)^[\s*_-]*reviewer\b[\s*_]*:\s*(.+)$", text)
    bld = re.search(r"(?mi)^[\s*_-]*builder\b[\s*_]*:\s*(.+)$", text)
    if not rev or not rev.group(1).strip().strip("*_ "):
        out.append("no 'Reviewer: <model>' line")
    elif not bld or not bld.group(1).strip().strip("*_ "):
        out.append("no 'Builder: <model>' line (the reviewer must be shown to differ from the builder)")
    elif bld and bld.group(1).strip().lower() == rev.group(1).strip().lower():
        out.append("the reviewer is the builder (a different model must review)")
    return out


@check("ev.review", "109", ALL, "an independent review of the built page, within 30 days, that answers every item of the review checklist", needs="project")
def review(ctx):
    files = ctx.research(REVIEW_NAME)
    cut = (dt.datetime.now() - dt.timedelta(days=FRESH_DAYS)).timestamp()
    fresh = [f for f in files if mtime(f) >= cut]
    fix = ("have a reviewer (a different model from the builder) review the page against kit/checklists/review.md: growth review new "
           f"{ctx.key or '<page>'} writes research/<page>-review-<date>.md; answer every item (rule 109)")
    if not fresh:
        ctx.fail(f"no independent review in research/ within {FRESH_DAYS} days", fix)
        return
    ids = checklist_ids(ctx)
    if not ids:
        raise Missing("kit/checklists/review.md", "restore the kit's review checklist")
    probs = review_problems(fresh[-1].read_text(errors="replace"), ids)
    if not probs:                       # a review file anyone can type counts only once the owner signed it off (audit H2)
        import approvals
        st, info = approvals.status(ctx.docs or (ctx.project / "docs"), "review", fresh[-1].name, fresh[-1].read_bytes())
        if st != "ok" and not lead_signs_off(ctx):
            probs.append(approvals.explain(st, info, "the review", f"growth approve review research/{fresh[-1].name}"))
    ctx.verdict([f"{fresh[-1].name}: " + "; ".join(probs[:6]) + (f"; +{len(probs) - 6} more" if len(probs) > 6 else "")] if probs else [],
                f"independent review: {fresh[-1].name} answers all {len(ids)} checklist items", fix)


def run_answer(ctx, e):
    """The saved raw answer of a journal run (journal/runs/...json), or None when there is none, it is empty, or its
    recorded sha256 no longer matches (audit H2: made-up runs with empty answers counted)."""
    import hashlib
    src = str(e.get("source") or "")
    f = (ctx.project / src) if src else None
    if not f or not f.is_file():
        return None
    raw = f.read_bytes()
    want = e.get("sha256") or e.get("raw_sha256")
    if want and hashlib.sha256(raw).hexdigest() != want:
        return None
    try:
        d = json.loads(raw)
        resp, query = str(d.get("response") or ""), str(d.get("query") or "")
    except (ValueError, AttributeError):
        resp, query = raw.decode(errors="replace"), ""
    return (query or str(e.get("title") or "").split(":", 1)[-1], resp) if len(resp.strip()) >= 40 else None


@check("ev.ai-baseline", "152", ("money",), "AI-answer baseline: 10+ journal runs for the page in the US market within 30 days", needs="project")
def ai_baseline(ctx):
    cut = dt.datetime.now(tz(ctx)) - dt.timedelta(days=FRESH_DAYS)
    market = (ctx.cfg.get("market") or {}).get("primary_country", "US")
    # engines the owner does not trust as a source (growth.json "research": {"excluded_engines": ["chatgpt"]}) never count
    banned = {str(x).lower() for x in ((ctx.cfg.get("research") or {}).get("excluded_engines") or [])}
    eng = lambda e: next((t.lower() for t in (e.get("tags") or []) if t.lower() in banned), "")  # noqa: E731
    cand = [e for e in ctx.page_entries() if e.get("kind") == "run" and e.get("market") == market and (at(e, tz(ctx)) or cut) >= cut
            and not eng(e)]
    runs, seen_q, seen_a = [], set(), set()
    for e in cand:              # distinct questions, each with its own saved, non-empty answer
        got = run_answer(ctx, e)
        if got is None:
            continue
        q, ans = re.sub(r"\W+", " ", got[0].lower()).strip(), got[1]
        if q in seen_q or ans.strip() in seen_a:
            continue
        seen_q.add(q)
        seen_a.add(ans.strip())
        runs.append(e)
    ctx.verdict([f"{len(runs)} {market} runs with distinct questions and a saved answer (10 needed; {len(cand) - len(runs)} not counted)"]
                if len(runs) < 10 else [], f"{len(runs)} {market} AI-answer runs",
                f"run the buyer's 10-15 AI questions with a {market} place and file them: growth journal run --market {market} (money-page.md 35)")


@check("ev.snapshot", "OR-snapshot", ALL, "a before snapshot of the page exists (inventory/pages/<slug>/<date>.md)", needs="project")
def snapshot(ctx):
    if paths.key(ctx.need_path()) in {paths.key(p) for p in ctx.cfg.get("new_pages", [])}:
        ctx.ok("new page: no live snapshot yet (growth.json new_pages)")
        return
    d = ctx.project / "inventory" / "pages" / paths.snapshot_slug(ctx.need_path())
    snaps = sorted(d.glob("*.md")) if d.exists() else []
    if snaps:
        ctx.ok(f"snapshot {snaps[-1].name}")
    else:
        ctx.fail("no page snapshot", f"growth page_snapshot {ctx.path} (book/02-owner-rules.md 'Snapshot every page we touch')")


STEP_LABEL = re.compile(r"\s*(?:Playbook |Pipeline |Part )?step\s*(\d+)([a-z]?)", re.I)


def order_steps(steps):
    """The steps in the order they are meant to be done. ONE rule (#105): a step labelled 'Step 16a. ...' sits where its label
    says ('Step 16a' after 'Step 16', whatever its place in the list); a step with any other label ('Plan.', 'Checks.')
    sits straight after the labelled step that comes before it in the list, so its list position is never compared with a
    step number. An unlabelled step before every labelled one comes first."""
    keyed, last = [], (-1, "")
    for s in sorted(steps, key=lambda x: x.get("n", 0)):
        m = STEP_LABEL.match(s.get("what", ""))
        if m:
            last = (int(m.group(1)), m.group(2).lower())
        keyed.append(((*last, s.get("n", 0)), s))
    return [s for _, s in sorted(keyed, key=lambda k: k[0])]


@check("ev.task-steps", "0", ALL, "the page's task in docs/tasks.json lists the playbook steps; none skipped", needs="project")
def task_steps(ctx):
    t = ctx.need_tasks("growth tasks add ...")
    # the path as a whole token: "/pricing" must not match "page/pricing" in another
    # page's task title (a real mistake: one page read another page's task, found by its path inside a longer path)
    tok = re.compile(r"(?<![\w/-])" + re.escape(paths.key(ctx.need_path())) + r"/?(?![\w/-])")   # with or without its slash
    # a title may name the page by its full address: drop the site's own origin first (https://www.example.com/x/ -> /x/)
    site = re.sub(r"^https?://(www\.)?", "", (ctx.cfg.get("site_url") or "").rstrip("/"))
    own = re.compile(r"https?://(?:www\.)?" + re.escape(site.removeprefix("www.")), re.I) if site else None
    mine = [x for x in t["tasks"] if tok.search(own.sub("", x.get("title", "")) if own else x.get("title", ""))]
    if not mine:
        ctx.fail("no task names this page", "growth tasks add '<job>: <path>' \"<owner's words>\" --playbook <name> (it copies the steps; rule 0)")
        return
    open_ = [x for x in mine if x.get("status") != "done"]
    if not open_:                                 # issue #24: page work needs an OPEN task, not one closed on an earlier job
        ctx.fail(f"no OPEN task names this page (only done: {', '.join(x.get('id', '?') for x in mine)})",
                 "open a task for this job: growth tasks add '<job>: <path>' \"<owner's words>\" --playbook <name> (it copies the steps; rule 0)")
        return
    task = open_[-1]
    steps = task.get("steps", [])
    probs = []
    if len(steps) < 5:
        probs.append(f"{task['id']} has {len(steps)} steps")
    probs += [f"{task['id']} step {s.get('n')} skipped" for s in steps if s.get("status") == "skipped"]
    # A step still "todo" while a later step is done was either skipped or done and never ticked (from a real project,
    # 30 such steps once sat on five finished pages). Steps that only happen after the release may wait.
    # The golden-rule step and owner check-in 2 come AFTER READY by definition (the owner may only see a READY page), so they
    # may wait too; demanding them before READY made a circle that taught agents to tick steps out of order (2.8.0).
    after = re.compile(r"(?i)release|index|re-read|measure|day 7|golden rule|check-in 2|check in 2")
    # judge order by the step's own label ("Step 16a" comes after "Step 16"), not by where it sits in the list:
    # steps can only be appended, so a step added later would otherwise make every earlier step look skipped
    steps = order_steps(steps)
    last_done = max((i for i, s in enumerate(steps) if s.get("status") == "done"), default=-1)
    stale = [s for s in steps[:max(last_done, 0)] if s.get("status") == "todo" and not after.search(s.get("what", ""))]   # none done yet: nothing is stale
    probs += [f"{task['id']} step {s.get('n')} still todo while later steps are done: {s.get('what', '')[:60]}" for s in stale]
    # growth.json proof_required_since ("YYYY-MM-DD" or "YYYY-MM-DD HH:MM"): steps ticked done before it may lack proof (a
    # project that adopted proofs later); with no setting every done step needs its proof
    since = str(ctx.cfg.get("proof_required_since") or "")
    probs += [f"{task['id']} step {s.get('n')} done with no proof" for s in steps
              if s.get("status") == "done" and not s.get("output") and (not since or s.get("at", "")[:len(since)] >= since)]
    # a proof must name something checkable that exists (audit H1): "x", "abc" or a made-up commit is not proof;
    # proof_required_since grandfathers older steps here too
    import checkpoints
    repos = [ctx.repo] if ctx.repo else []
    for s in steps:
        if s.get("status") == "done" and s.get("output") and (not since or s.get("at", "")[:len(since)] >= since):
            why = checkpoints.proof_problem(s["output"], ctx.project, repos)
            if why:
                probs.append(f"{task['id']} step {s.get('n')} proof is not checkable: {why[:110]}")
    import approvals                    # an owner question of this task counts as answered only with the owner's approval
    for q in t.get("questions") or []:
        if q.get("task") == task["id"] and q.get("answer"):
            st, info = approvals.status(ctx.docs or (ctx.project / "docs"), "answer", q.get("id"), approvals.answer_content(q))
            if st != "ok":
                probs.append(f"{q.get('id')}: " + approvals.explain(st, info, "the answer", f"growth approve answer {q.get('id')} \"...\""))
    probs += [f"{task['id']} was closed with open steps {f.get('open_steps')} (forced: {f.get('reason', '')[:60]})"
              for f in task.get("forced") or [] if task.get("status") == "done"]
    ctx.verdict(probs, f"{task['id']}: {len(steps)} steps, none skipped or left open",
                "do the step, or tick it with its proof: growth tasks tick <task> <n> --output <proof>; raise a step with the owner before skipping it (rule 0)")


@check("ev.click-test", "160", ALL, "every control was clicked in a real browser after the page's last change (journal tag click-test)", needs="project")
def click_test(ctx):
    e = tagged_after_commit(ctx, "click-test")
    if e:
        ctx.ok(f"click-through filed: {e[-1]['id']}")
    else:
        ctx.fail("no click-through after the page's last change",
                 "click every button, tab, slider and toggle; file it: growth journal add --page <path> --kind note --tag click-test (rule 160)")


@check("ev.speed", "154", ALL, "after publishing: the page's Lighthouse run on the production site is filed (speed is tested on the production server)", stage="release", needs="project")
def speed(ctx):
    setup = ctx.need_file(ctx.project / "SETUP.md", "restore SETUP.md").read_text()
    probs = []
    if not re.search(r"(?i)lighthouse[^\n]*\n(\|[^\n]*\d{2}[^\n]*\n){3,}", setup):
        probs.append("SETUP.md has no Lighthouse baseline table (home, a money page, blog, post, contact)")
    if not tagged_after_commit(ctx, "speed"):
        probs.append("no Lighthouse run for this page after the page's last change (journal tag speed)")
    ctx.verdict(probs, "speed baseline and this page's run filed", "run Lighthouse; record the baseline in SETUP.md and file the page run: growth journal run --page <path> --engine lighthouse --tag speed, with analytics hosts blocked (rules 101, 154)")


@check("ev.share-preview", "108", ALL, "the share preview and search snippet were looked at after the page's last change (journal tag share-preview)", needs="project")
def share_preview(ctx):
    e = tagged_after_commit(ctx, "share-preview")
    ctx.verdict([] if e else ["no share-preview look after the page's last change"], "share preview looked at",
                "open the share preview and the snippet; file it: growth journal add --page <path> --kind note --tag share-preview (rule 108)")


@check("ev.journal-page", "OR-journal", ALL, "the page has journal entries within 30 days", needs="project")
def journal_page(ctx):
    cut = dt.datetime.now(tz(ctx)) - dt.timedelta(days=FRESH_DAYS)
    ents = [e for e in ctx.page_entries() if (at(e, tz(ctx)) or cut) >= cut]
    ctx.verdict([] if ents else ["no journal entry for this page in 30 days"], f"{len(ents)} journal entries in 30 days",
                "file findings, questions and decisions with growth journal (book/02-owner-rules.md 'Keep a page journal')")


@check("ev.open-findings", "130", ALL, "no open finding or question for the page older than 7 days", needs="project")
def open_findings(ctx):
    cut = dt.datetime.now(tz(ctx)) - dt.timedelta(days=7)
    old = [e["id"] for e in ctx.page_entries() if e.get("status") == "open" and e.get("kind") in ("finding", "question")
           and (at(e, tz(ctx)) or cut) < cut]
    ctx.verdict(old, "no stale open findings", "fix the real page now, then growth journal close <id> --output \"what was done and its proof\" (rule 130)")


@check("ev.inventory", "OR-inventory", ALL, "the inventory is fresh (7 days) and holds the page", needs="project")
def inventory(ctx):
    inv = json.loads(ctx.need_file(ctx.project / "inventory" / "inventory.json", "growth inventory").read_text())
    probs = []
    if inv["meta"]["generated"][:10] < (ctx.today - dt.timedelta(days=7)).isoformat():
        probs.append(f"inventory built {inv['meta']['generated'][:10]}")
    page = next((p for p in inv["pages"] if paths.key(p["path"]) == paths.key(ctx.need_path())), None)
    if page is None and paths.key(ctx.path) in {paths.key(p) for p in ctx.cfg.get("new_pages", [])}:
        pass
    elif page is None:
        probs.append("page not in the inventory")
    elif ctx.ptype == "money" and not page.get("money_page"):
        probs.append("the inventory does not mark it a money page")
    ctx.verdict(probs, "inventory fresh and holds the page", "growth inventory (book/02-owner-rules.md 'Inventory first')")


@check("ev.release-check", "127", ALL, "after the merge: the live page was checked once and the host's 5xx log read (journal tag release)", stage="release", needs="project")
def release_check(ctx):
    e = tagged_after_commit(ctx, "release")
    ctx.verdict([] if e else ["no release check filed after the merge"], "live check filed",
                "check the live page with one request, read the host's 5xx log; file --tag release (rules 127, 155, 77)")


@check("ev.rechecks", "OR-measure", ALL, "day 7, 14, 28 and 56 re-checks are scheduled for the released page", stage="release", needs="project")
def rechecks(ctx):
    r = [e for e in ctx.page_entries() if e.get("recheck_on")]
    ctx.verdict([] if len(r) >= 4 else [f"{len(r)} re-check(s) scheduled (4 needed)"], f"{len(r)} re-checks scheduled",
                "file the day 7/14/28/56 re-checks with --recheck (book/02-owner-rules.md 'Measure every release')")


@check("ev.brief", "0", ALL, "the helper's brief was generated by growth brief and is newer than the last owner instruction", needs="project")
def brief(ctx):
    """From a real project: "are your agents following the guide, SOP, background data, all of it 100%, not a single
    item missed?". A hand-written brief forgets things; growth brief copies every rule, step and instruction in."""
    b = ctx.project / "research" / "briefs" / f"{ctx.need_key()}.md"
    if not b.exists():
        ctx.fail("no generated brief", f"growth brief {ctx.need_path()} --type {ctx.ptype} --task <id> --out research/briefs/{ctx.key}.md")
        return
    log = ctx.need_docs() / "steps-log.md"
    # Only a row that sets or changes a rule makes a brief stale. A row whose "What was done" says "(no new rule)" (a
    # question, a status request) does not: one owner question once dropped every READY page (2.4.6).
    rows = [r for r in log.read_text().splitlines() if re.match(r"\|\s*I-\d+\s*\|", r)] if log.exists() else []
    # 2.8.0: a rule about how the team works, not about what a page says or shows, is marked "(no page rule)" and does not
    # make page briefs stale either (from a real project: "pause and fix the kit first" dropped 12 READY pages at once).
    def done(r):   # ID | Date | What the owner said | What was done | Where: the owner's quoted words never count
        cells = r.split("|")
        return (cells[-3] if len(cells) >= 6 else r).lower()
    rule_rows = [r for r in rows if "no new rule" not in done(r) and "no page rule" not in done(r)]
    if rows:
        newest = re.match(r"\|\s*(I-\d+)", rule_rows[-1]).group(1) if rule_rows else None
        ids = {int(x) for x in re.findall(r"\bI-(\d+)\b", b.read_text())}
        stale = newest is not None and (not ids or max(ids) < int(newest[2:]))
        ctx.verdict(["brief is older than the newest owner instruction that sets a rule (" + newest + ")"] if stale else [],
                    f"brief {b.name} is current" + (f" (holds the rules up to {newest})" if newest else ""),
                    "regenerate it with growth brief and send the new rows to the helper (rule 0); a rule about how the "
                    "team works rather than what pages say or show is marked '(no page rule)' in docs/steps-log.md")
        return
    ctx.verdict([] if mtime(b) >= mtime(log) - 1 else ["brief is older than the newest owner instruction"],
                f"brief {b.name} is current", f"regenerate it with growth brief and send the new rows to the helper (rule 0)")


@check("ev.preflight", "0a", ALL, "pre-flight passed before the build: planning complete, site health clean, checkpoint plan written", needs="project")
def preflight(ctx):
    """From a real project: "when you start a new page the planning and preparation should be done in depth and all
    checkpoints clear set as part of the playbook and workflow." growth preflight records the pass."""
    e = records.verdicts(ctx.project, "preflight").get(ctx.need_path().rstrip("/") or "/")
    probs = ["no pre-flight run"] if not e else ([] if e.get("ok") else
            [f"pre-flight FAIL ({e.get('site_problems')} site problems, {e.get('plan_missing')} planning items missing)"])
    ctx.verdict(probs, f"pre-flight passed {e.get('at') if e else ''}",
                f"growth preflight {ctx.path} --type {ctx.ptype} --key {ctx.key} (rule 0a)")
