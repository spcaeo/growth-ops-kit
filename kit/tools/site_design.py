#!/usr/bin/env python3
"""Learn how a site is built, so the gate finds each part of a page by meaning on any design (#58).

  growth design learn --base <preview URL> [--page /] [--page /blog/a/] [--shots] [--write]
        reads a few built pages of the local preview, finds each page concept (site header and footer, main, cover image,
        byline, updated date, reading aid, FAQ, read-next, calculator, ...) first by meaning (landmarks, schema.org, <time>),
        and for a concept the meaning misses proposes a selector from the page's own class names. It also learns the
        site's own names for the house features (its call dialog, exit offer and sticky bar classes, the fold its reveals
        start at). Writes the proposal to docs/design-proposal.json; --shots adds one screenshot per concept in
        docs/design-shots/ when a headless browser is available. --write saves the proposals to design.json at once
        (not approved: the gate ignores them until the owner approves).
  growth design confirm [--only cover_image,byline] [--drop read_next] [--set byline=a.who]
        puts the proposal (all of it, or --only these concepts and site names; --set corrects one selector by hand; --drop
        leaves one out) into design.json. It does NOT confirm anything: the gate reads design.json's map and site names only
        after the owner approves exactly this content, in their own terminal: growth approve design. An edit afterwards
        voids the approval. Until then only meaning and growth.json apply.
  growth design calibrate --base <preview URL> --page /blog/a/ [--page ...] [--type post]
        runs the gate on pages the owner marks as known-good. A detector that FAILs there missed the design, not the page:
        it is listed as SUSPECT with the pages it failed on (map the concept in design.json, or file a kit issue). The
        result is kept in design.json "calibrated".
  growth design status
        what growth doctor A7c says: learned, approved by the owner, calibrated with no suspect detector, and growth.json
        house_components set to true or false.

Local previews only: a host that is the site's real address (growth.json site_url) is refused.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

PROPOSAL = "docs/design-proposal.json"
SHOTS = "docs/design-shots"
OWNER = re.compile(r"(?i)^\s*owner\b[\s,:-]*(\d{4}-\d{2}-\d{2})")
# concept -> (class-name hint, selector suffix). A hint only ranks the page's own class names; the proposal must then match.
HINTS = {
    "site_header": (r"header|top-?bar|navbar|masthead|site-?nav", ""),
    "site_footer": (r"footer|bottom-?bar|colophon|^bottom$", ""),
    "main": (r"^(content|main|page|post|article|entry)$|main-?content|page-?content", ""),
    "cover_image": (r"hero|cover|featured|banner|lead-?image|thumbnail", " img"),
    "byline": (r"author|byline|written-?by|\bwho\b", ""),
    "updated_date": (r"updated|modified|stamp|date|meta", ""),
    "reading_aid": (r"toc|contents|progress|reading|min-?left", ""),
    "faq_question": (r"faq|\bqa\b|questions|accordion", " details"),
    "read_next": (r"read-?next|related|more-?posts|next-?up", ""),
    "calculator": (r"calc|calculator", ""),
}
# the kit's own names: a site that uses them needs nothing learned
KIT_NAMES = {"call_dialog": {"class": "call-dialog"}, "exit_offer": {"class": "exit-offer"},
             "sticky_cta": {"class": "sticky-cta", "text_class": "sticky-cta-text", "header_class": "site-header", "state_attr": "data-sticky-cta"}}
STATE_WORDS = re.compile(r"^(is|has|js)-|^(open|active|hidden|show|shown|fade|in|visible)$")
REVEAL = re.compile(r".*(reveal|fold-in|fade|motion|animate).*")


def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "GrowthDesign/1.0 (read-only)"}), timeout=30) as r:
        return r.read().decode("utf-8", errors="replace")


def refuse_live(base, cfg):
    host = urllib.parse.urlsplit(base).netloc.lower().removeprefix("www.")
    real = urllib.parse.urlsplit(cfg.get("site_url", "")).netloc.lower().removeprefix("www.")
    if real and host == real:
        sys.exit("Refusing to read the live site: pass the local preview address.")


def _ctxs(pages, cfg, project):
    from gatelib.core import Ctx
    clean = {k: v for k, v in cfg.items() if k != "design"}
    return {path: Ctx(project=project, path=path, cfg=clean, html=html, status=200) for path, html in pages.items()}


def learn(pages, cfg, project):
    """pages: {path: html}. Returns {concept: {"by": "meaning"|"proposed"|"missing", "selector", "found": {path: n}, "sample": text,
    "where": a CSS path to the first match, "page": the page it is on}}."""
    from gatelib import design
    ctxs = _ctxs(pages, cfg, project)
    out = {}
    for concept in design.CONCEPTS:
        found = {p: len(design._semantic(c, c.root(), concept)) for p, c in ctxs.items()}
        entry = {"found": found, "by": "meaning", "selector": "", "sample": "", "where": "", "page": ""}
        if all(found.values()):
            path, first = next(iter(ctxs.items()))
            n = design._semantic(first, first.root(), concept)
            entry.update(sample=_sample(n[0]), where=css_path(n[0]), page=path)
            out[concept] = entry
            continue
        prop = propose(concept, ctxs)
        if prop:
            sel, counts, sample = prop
            path = next(p for p in ctxs if counts[p])
            node = design.select(ctxs[path].root(), sel)[0]
            entry.update(by="proposed", selector=sel, found=counts, sample=sample, where=css_path(node), page=path)
        else:
            entry["by"] = "missing"
        out[concept] = entry
    return out


def _sample(n):
    from gatelib import domx
    return re.sub(r"\s+", " ", domx.text(n) or n.get("alt") or n.get("src") or n.tag)[:70]


def propose(concept, ctxs):
    """The class-name selector that matches on most of the pages, or None. Needs a match on at least half of them."""
    from gatelib import design
    hint = HINTS.get(concept)
    if not hint:
        return None
    rx, suffix = re.compile(hint[0], re.I), hint[1]
    tokens = Counter()
    for c in ctxs.values():
        for n in c.root().iter():
            if n.tag:
                tokens.update({t for t in n.get("class").split() if rx.search(t)})
    best = None
    for tok in sorted(tokens):
        sel = f".{tok}{suffix}"
        counts = {p: len(design.select(c.root(), sel)) for p, c in ctxs.items()}
        hit = sum(1 for v in counts.values() if v)
        if hit * 2 >= len(ctxs) and (best is None or (hit, -len(tok)) > (best[0], -len(best[1]))):
            first = next(c for p, c in ctxs.items() if counts[p])
            best = (hit, tok, sel, counts, _sample(design.select(first.root(), sel)[0]))
    return best and (best[2], best[3], best[4])


def css_path(node) -> str:
    """A CSS path a browser can find the node by (tag:nth-of-type steps up to an id or the body), for its screenshot."""
    parts, n = [], node
    while n is not None and n.tag and n.tag != "html":
        if re.fullmatch(r"[A-Za-z][\w-]*", n.get("id") or ""):
            parts.append(f"#{n.get('id')}")
            break
        sib = [c for c in n.parent.elements() if c.tag == n.tag] if n.parent is not None else [n]
        parts.append(f"{n.tag}:nth-of-type({sib.index(n) + 1})" if len(sib) > 1 else n.tag)
        if n.tag == "body":
            break
        n = n.parent
    return " > ".join(reversed(parts))


# ---- the site's own names for the house features ----------------------------------------------------------------------
def _own_class(n, prefer=None) -> str:
    toks = [t for t in n.get("class").split() if t and not STATE_WORDS.search(t)]
    if prefer:
        hit = next((t for t in toks if re.search(prefer, t, re.I)), None)
        if hit:
            return hit
    return toks[0] if toks else ""


def _agreed(counter: Counter, pages: int) -> str:
    """The name seen on at least half of the pages (the most common one), or ""."""
    best = next(iter(counter.most_common(1)), None)
    return best[0] if best and best[0] and best[1] * 2 >= pages else ""


def learn_names(pages, cfg, project) -> dict:
    """The site's names for the house features, from known-good pages: {"call_dialog": {"class"}, "exit_offer": {"class"},
    "sticky_cta": {"class", "text_class", "header_class", "state_attr"}, "reveal_from": n}. A name equal to the kit's own is
    left out (nothing to learn); a name seen on fewer than half the pages is not proposed."""
    from gatelib import design, domx
    ctxs = _ctxs(pages, cfg, project)
    calls, exits, sticky, text, head, state = Counter(), Counter(), Counter(), Counter(), Counter(), Counter()
    reveal = []
    for c in ctxs.values():
        root = c.root()
        seen = {k: set() for k in ("call", "exit", "sticky", "text", "head", "state")}
        for d in (n for n in root.iter() if n.tag == "dialog" or n.get("role") in ("dialog", "alertdialog")):
            if re.search(r"exit|leave|intent", d.get("class"), re.I):
                seen["exit"].add(_own_class(d, r"exit|leave|intent"))
            elif domx.booking_links(c, d) and not re.search(r"cookie|consent|newsletter|search", d.get("class"), re.I):
                seen["call"].add(_own_class(d, r"call|book|cta|dialog|modal"))
        for n in root.iter():
            st = next((t for t in domx.classes(n) if re.search(r"sticky", t, re.I) and not STATE_WORDS.search(t)), None)
            if n.tag and st and domx.booking_links(c, n) and not n.in_tag("header"):
                seen["sticky"].add(st)
                words = next((k for k in n.iter() if k is not n and k.tag not in ("a", "button") and k.own_text().strip()
                              and not k.in_tag("a", "button") and k.get("class")), None)
                if words is not None:
                    seen["text"].add(_own_class(words, r"text|copy|msg|label|line"))
                hdr = design._semantic(c, root, "site_header") or design._mapped(c, root, "site_header")
                if hdr and _own_class(hdr[0]):
                    seen["head"].add(_own_class(hdr[0], r"header|nav|bar"))
        for s in (n for n in root.iter() if n.tag == "style"):
            seen["state"].update(re.findall(r"\[(data-[\w-]*sticky[\w-]*)\]", s.own_text()))
        for k, ctr in (("call", calls), ("exit", exits), ("sticky", sticky), ("text", text), ("head", head), ("state", state)):
            ctr.update(x for x in seen[k] if x)
        secs, hero = domx.top_sections(root), domx.first_section(root)
        marked = [i for i, s in enumerate(secs, 1) if s is not hero
                  and any(domx.has_cls(n, REVEAL.pattern) or "data-reveal" in n.attrs for n in s.iter())]
        if marked and marked == list(range(marked[0], len(secs) + 1)):
            reveal.append(marked[0])
        elif len(secs) > 1:
            reveal.append(None)
    out, n = {}, len(ctxs)
    for feat, ctr in (("call_dialog", calls), ("exit_offer", exits)):
        name = _agreed(ctr, n)
        if name and name != KIT_NAMES[feat]["class"]:
            out[feat] = {"class": name}
    st = {k: _agreed(ctr, n) for k, ctr in (("class", sticky), ("text_class", text), ("header_class", head), ("state_attr", state))}
    st = {k: v for k, v in st.items() if v and v != KIT_NAMES["sticky_cta"][k]}
    if st:
        out["sticky_cta"] = st
    if reveal and all(r is not None and r == reveal[0] for r in reveal) and reveal[0] >= 3:
        out["reveal_from"] = reveal[0]          # the site keeps its first folds still: a per-site threshold, calibrated here
    return out


# ---- the proposal, its screenshots and the owner's confirmation ---------------------------------------------------------
def proposal_doc(res, names, pages, base, today) -> dict:
    return {"_about": "What growth design learn found on the pages below, for the owner to confirm (growth design confirm). "
                      "'meaning' needs no selector; 'proposed' is a selector from the site's own class names; 'missing' was not found.",
            "made": today, "base": base, "pages": list(pages), "concepts": res, "features": names}


def take_shots(base, doc, out_dir: Path) -> dict:
    """{concept: file} with one screenshot per found concept, in one headless browser that is always closed. {} when no
    browser is available (the proposal's sample text is then what the owner checks)."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return {}
    shots = {}
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            try:
                page = browser.new_page(viewport={"width": 1366, "height": 900})
                for path in doc["pages"]:
                    todo = {c: e for c, e in doc["concepts"].items() if e.get("page") == path and (e.get("where") or e.get("selector"))}
                    if not todo:
                        continue
                    page.goto(base.rstrip("/") + path, wait_until="load", timeout=30000)
                    for c, e in todo.items():
                        f = out_dir / f"{c}.png"
                        try:
                            loc = page.locator(e["selector"] or e["where"]).first
                            loc.screenshot(path=str(f), timeout=4000)
                            shots[c] = f
                        except Exception:  # noqa: BLE001  a part the browser cannot draw (hidden, zero size) has no shot
                            continue
            finally:
                browser.close()
    except Exception:  # noqa: BLE001  no Chromium installed, or it would not start: the shots are optional
        return shots
    return shots


def read_json(f: Path) -> dict:
    try:
        d = json.loads(Path(f).read_text())
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def approval(project) -> tuple[str, dict | str | None]:
    """The owner's signed approval of design.json's current map and site names: ("ok", entry) | ("missing", None) |
    ("changed", entry) | ("tampered", problem) | ("delegation_off", entry). Nothing learned is read by the gate without it."""
    import approvals
    d = read_json(Path(project) / "design.json")
    return approvals.status(Path(project) / "docs", "design", "design", approvals.design_content(d))


def show_design(d: dict) -> str:
    """The learned design as the owner sees it on the approval screen."""
    m, f = d.get("map") or {}, d.get("features") or {}
    lines = [f"Parts the gate finds with the site's own selector ({len(m)}):"] + [f"  {k}: {v}" for k, v in sorted(m.items())]
    lines += [f"The site's own names for the house features ({len(f)}):"] + [f"  {k}: {json.dumps(v)}" for k, v in sorted(f.items())]
    return "\n".join(lines + ([] if m or f else ["(nothing: every part was found by meaning)"]))


def confirm(project, by: str = "", only=(), drop=(), sets=None) -> dict:
    """Move the proposal into design.json (all of it, or only the named concepts and site names). It confirms nothing: the
    gate reads the map and names only once the owner approves this exact content (growth approve design). A `by` that is
    given must still be a real date that is not in the future. Returns the new design.json."""
    if by:
        import icp
        problem = icp.claim_problem(by)
        if problem:
            raise ValueError(problem)
    project = Path(project)
    prop = read_json(project / PROPOSAL)
    if not prop.get("concepts"):
        raise ValueError(f"no proposal to confirm: run growth design learn --base <preview> first (it writes {PROPOSAL})")
    concepts, sets = prop["concepts"], dict(sets or {})
    unknown = [c for c in [*only, *drop, *sets] if c not in concepts and c not in (prop.get("features") or {})]
    if unknown:
        raise ValueError(f"unknown concept(s): {', '.join(unknown)} (known: {', '.join([*concepts, *(prop.get('features') or {})])})")
    chosen = [c for c in (only or [c for c, e in concepts.items() if e["by"] != "missing"]) if c not in drop and c in concepts]
    d = read_json(project / "design.json")
    m = d.setdefault("map", {})
    for c in chosen:
        if concepts[c]["by"] == "proposed":
            m[c] = concepts[c]["selector"]
    for c, sel in sets.items():
        m[c] = sel
        chosen.append(c)
    for c in drop:
        m.pop(c, None)
    feats = {k: v for k, v in (prop.get("features") or {}).items() if k not in drop and (not only or k in only)}
    if feats:
        d.setdefault("features", {}).update(feats)
    d["_about"] = ("Concept -> CSS selector for parts the gate cannot find by meaning, and the site's own names for the house "
                   "features. Written by growth design learn and confirm. The gate reads the map and names only after the owner "
                   "approves exactly this content (growth approve design); an edit voids that.")
    d["learned"] = {"on": prop.get("made", ""), "pages": prop.get("pages", [])}
    d["proposed"] = {"concepts": sorted(set(chosen)), "features": sorted(feats), "pages": prop.get("pages", [])}
    d.pop("confirmed", None)
    d.pop("calibrated", None)                # a changed map must be calibrated again
    (project / "design.json").write_text(json.dumps(d, indent=1, sort_keys=True) + "\n")
    return d


def calibrate_lines(results):
    """results: {path: [FAIL lines of the gate]}. Returns [(check id, [paths], first line)] for every detector that FAILed."""
    by = {}
    for path, lines in results.items():
        for ln in lines:
            m = re.search(r"\[([\w.-]+)\]", ln)
            if m:
                by.setdefault(m.group(1), ([], ln))[0].append(path)
    return sorted(((cid, ps, ln) for cid, (ps, ln) in by.items()), key=lambda x: (-len(x[1]), x[0]))


def record_calibration(project, pages, ptype, bad, today) -> None:
    f = Path(project) / "design.json"
    d = read_json(f)
    d["calibrated"] = {"on": today, "pages": list(pages), "type": ptype, "suspects": [cid for cid, _ps, _ln in bad]}
    f.write_text(json.dumps(d, indent=1, sort_keys=True) + "\n")


# ---- doctor A7c --------------------------------------------------------------------------------------------------------
FIX = ("growth design learn --base <preview> --page / --page <a post> --page <a money page> --shots; show the owner each concept "
       f"({PROPOSAL}, {SHOTS}/); growth design confirm (puts it in design.json); the OWNER runs growth approve design in their own "
       "terminal; then growth design calibrate --base <preview> --page ... on 3 to 5 known-good pages; "
       "growth.json house_components: true or false")
HOUSE_NOTE = ("growth.json house_components is not set: say true (the site uses the kit's components) or false (its own design). "
              "Until then the kit's house components stay required (FAIL)")


def house_components_note(project) -> str:
    """HOUSE_NOTE when growth.json does not say true or false for house_components (not decided yet), else ""."""
    try:
        v = json.loads((Path(project) / "growth.json").read_text()).get("house_components")
    except (OSError, ValueError, AttributeError):
        return ""                     # no readable growth.json: doctor A2 says so
    return "" if isinstance(v, bool) else HOUSE_NOTE


def status(project) -> tuple[str, str]:
    """("ok" | "todo" | "warn", what) for growth doctor A7c. The design counts as confirmed only with the owner's signed approval
    of design.json's current content (growth approve design); the growth.json house_components answer must be given. A project
    that finished onboarding before this step existed gets "warn" instead of "todo", so an upgrade never blocks its page work."""
    d = read_json(Path(project) / "design.json")
    cal = d.get("calibrated")
    state, info = approval(project)
    note = house_components_note(project)
    if state != "ok":
        import approvals
        if approvals.design_is_legacy(d) and state in ("missing", "tampered"):
            return "warn", ("design.json from an older kit: the gate reads its map as before; the owner can sign it with "
                            "growth approve design" + (f"; {note}" if note else ""))
        if not d.get("learned"):
            st, what = "todo", "the site's design is not learned and approved by the owner yet (design.json)"
        else:
            st, what = "todo", approvals.explain(state, info, "design.json (the learned design)", "growth approve design")
    elif not isinstance(cal, dict):
        import approvals
        st, what = "todo", f"design approved by the owner ({info.get('id')}{approvals.said_note(info)}), not calibrated on known-good pages yet"
    elif cal.get("suspects"):
        st, what = "todo", (f"calibration on {cal.get('on')}: {len(cal['suspects'])} detector(s) SUSPECT on known-good pages "
                            f"({', '.join(cal['suspects'][:5])}): map the concept, or file a kit issue, then calibrate again")
    elif not note:
        import approvals
        return "ok", (f"design approved by the owner ({info.get('id')}{approvals.said_note(info)}) and calibrated on {len(cal.get('pages') or [])} known-good page(s) "
                      f"on {cal.get('on')}: no suspect detector")
    else:
        import approvals
        st, what = "todo", f"design approved{approvals.said_note(info)} and calibrated; {note}"
        note = ""
    if note:
        what += f"; {note}"
    try:
        from icp import finished_onboarding
        if finished_onboarding(project):
            return "warn", what + " (this project finished onboarding before step A7c existed: page work goes on; learn and calibrate soon)"
    except Exception:  # noqa: BLE001
        pass
    return st, what


# ---- command -----------------------------------------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["learn", "calibrate", "confirm", "status"])
    ap.add_argument("--base", default="")
    ap.add_argument("--page", action="append", default=[])
    ap.add_argument("--type", default="post", choices=["money", "hub", "post", "core"])
    ap.add_argument("--write", action="store_true", help="learn: save the proposals to design.json at once (unconfirmed)")
    ap.add_argument("--shots", action="store_true", help="learn: one screenshot per concept, when a headless browser is available")
    ap.add_argument("--by", default="", help="confirm: not used (only the owner's signed approval counts); a date given must be real and not in the future")
    ap.add_argument("--only", default="", help="confirm: only these concepts (comma list)")
    ap.add_argument("--drop", default="", help="confirm: leave these concepts out (comma list)")
    ap.add_argument("--set", action="append", default=[], help="confirm: concept=selector, a correction by hand")
    a = ap.parse_args(argv)
    from config import CFG, KIT_DIR, PROJECT
    today = dt.date.today().isoformat()
    if a.cmd == "status":
        st, what = status(PROJECT)
        print(f"{st.upper()}  A7c Site design learned and calibrated: {what}" + ("" if st == "ok" else f"\n      fix: {FIX}"))
        return 0 if st != "todo" else 1
    if a.cmd == "confirm":
        try:
            sets = dict(s.split("=", 1) for s in a.set)
            d = confirm(PROJECT, a.by, [c for c in a.only.split(",") if c], [c for c in a.drop.split(",") if c], sets)
        except ValueError as e:
            sys.exit(f"Not changed: {e}")
        pr = d["proposed"]
        print(f"design.json: {len(pr['concepts'])} concept(s) and {len(pr['features'])} site name(s) written, NOT confirmed yet.\n"
              "Only the owner can confirm them. The owner runs, in their own terminal:  growth approve design\n"
              "The gate ignores what was learned until then. After that: growth design calibrate --base <preview> --page ... on 3 to 5 known-good pages")
        return 0
    if not a.base:
        sys.exit("Give --base <the local preview address>.")
    refuse_live(a.base, CFG)
    base = a.base.rstrip("/")
    pages = a.page or ["/"]
    if a.cmd == "learn":
        got = {p: fetch(base + p) for p in pages}
        res = learn(got, CFG, PROJECT)
        names = learn_names(got, CFG, PROJECT)
        for c, e in res.items():
            where = ", ".join(f"{p}:{n}" for p, n in e["found"].items())
            print(f"{c:<14} {e['by']:<9} {e['selector'] or '':<28} {where}  {e['sample']}")
        for feat, v in names.items():
            print(f"{feat:<14} {'learned':<9} {json.dumps(v)}")
        prop = {c: e["selector"] for c, e in res.items() if e["by"] == "proposed"}
        miss = [c for c, e in res.items() if e["by"] == "missing"]
        print(f"\n{sum(e['by'] == 'meaning' for e in res.values())} found by meaning, {len(prop)} proposed from class names, {len(miss)} not found"
              + (f" ({', '.join(miss)}: a site without that part needs nothing; otherwise map it by hand in design.json)" if miss else "")
              + (f"; {len(names)} site name(s) learned for the house features" if names else "") + ".")
        doc = proposal_doc(res, names, pages, base, today)
        if a.shots:
            out = PROJECT / SHOTS
            out.mkdir(parents=True, exist_ok=True)
            shots = take_shots(base, doc, out)
            for c, f in shots.items():
                doc["concepts"][c]["shot"] = str(f.relative_to(PROJECT))
            print(f"{len(shots)} screenshot(s) in {SHOTS}/" if shots else "No screenshots: no headless browser here. The owner checks the sample text instead.")
        (PROJECT / PROPOSAL).parent.mkdir(parents=True, exist_ok=True)
        (PROJECT / PROPOSAL).write_text(json.dumps(doc, indent=1) + "\n")
        print(f"Wrote {PROPOSAL}. Show the owner each concept (its sample text and screenshot), then: growth design confirm; the owner runs growth approve design")
        if a.write:
            f = PROJECT / "design.json"
            old = read_json(f)
            old.setdefault("map", {}).update(prop)
            if names:
                old.setdefault("features", {}).update(names)
            old["_about"] = "Concept -> CSS selector for parts the gate cannot find by meaning. Written by growth design learn; the gate ignores it until the owner approves it (growth approve design)."
            old["learned"] = {"on": today, "pages": pages}
            f.write_text(json.dumps(old, indent=1) + "\n")
            print(f"wrote {f.name}: {len(prop)} selectors (not approved: the gate ignores them until the owner runs growth approve design)")
        return 0
    if approval(PROJECT)[0] != "ok":
        print("Note: design.json is not approved by the owner (growth approve design), so the gate reads only meaning and growth.json here: "
              "a SUSPECT below may be a part the learned map would find.")
    results = {}
    for p in pages:
        r = subprocess.run([sys.executable, str(KIT_DIR / "tools" / "gate.py"), "page", p, "--url", base + p, "--type", a.type,
                            "--needs", "live", "--no-browser", "--no-link-status"], capture_output=True, text=True, cwd=PROJECT)
        results[p] = [l for l in r.stdout.splitlines() if l.startswith("FAIL")]
    bad = calibrate_lines(results)
    for cid, ps, ln in bad:
        print(f"SUSPECT {cid}: FAILs on known-good page(s) {', '.join(ps)}\n        {ln[:200]}")
    record_calibration(PROJECT, pages, a.type, bad, today)
    print(f"\n{len(pages)} known-good page(s): " + (f"{len(bad)} detector(s) SUSPECT. A FAIL here is a detector miss, not a page fault: "
          "map the concept (growth design learn, then confirm, or design.json by hand), or file a kit issue." if bad else "every detector passes. Calibrated."))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
