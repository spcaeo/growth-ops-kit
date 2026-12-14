"""Design-agnostic gate (#58): the fixture matrix, learned site names, the owner's confirmation, calibration and house components.

Five small built sites in five stack styles (tests/fixtures/design_sites.py). On each one `design learn` reads two known-good
pages, the owner confirms the proposal into design.json, and then:
- the known-good pages give 0 FAIL on the design-dependent detectors with only that design.json (no exceptions, no kit change),
  and on the whole post gate every FAIL left is listed with its reason (NOT_DESIGN), never silently narrowed;
- every seeded fault (missing alt, FAQ mismatch, stale date, raw booking link, missing source line) FAILs on every site,
  and the FAIL names that fault (FAULT_SAYS);
- the kit's house components print WARN with house_components false, FAIL when it is true or not set yet (not decided).
The gate reads design.json's map and names only after the owner's signed approval (growth approve design).
Also: the site's own names for the house features (call dialog, sticky bar, exit offer, the first fold that reveals) are
learned into design.json and read by the gate; calibration is kept in design.json; doctor A7c follows it.
Example markup only (example.com). No network: the one served test binds 127.0.0.1 and is shut down."""
import datetime as dt
import json
import re
import subprocess
import sys
import threading
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
from fixtures import design_sites as S  # noqa: E402

import site_design  # noqa: E402
from gatelib import CHECKS  # noqa: E402
from gatelib.core import Ctx, run_check  # noqa: E402

KIT = Path(site_design.__file__).resolve().parent
MATRIX = ["post.cover", "faq.schema-equal", "geo.updated", "geo.table-sources", "cta.one-path", "layout.shared-frame",
          "words.named-author", "words.disclosure"]
HOUSE = ["faq.box", "post.ask-card"]


def learned_project(tmp_path, stack):
    """A project whose design.json holds only what `design learn` proposed on two known-good pages, confirmed by the owner."""
    proj = tmp_path / stack
    (proj / "docs").mkdir(parents=True)
    pages = {"/blog/best-mowing-height/": S.page(stack), "/blog/mowing-in-spring/": S.page(stack, title="Mowing in spring")}
    res = site_design.learn(pages, S.CFG, proj)
    names = site_design.learn_names(pages, S.CFG, proj)
    doc = site_design.proposal_doc(res, names, pages, "http://127.0.0.1:9", "2026-12-14")
    (proj / site_design.PROPOSAL).write_text(json.dumps(doc))
    site_design.confirm(proj)
    S.approve_design(proj)                      # the owner's yes, in their terminal: without it the gate ignores design.json
    return proj, res


def run(proj, html, cid, cfg=None):
    ctx = Ctx(project=proj, path="/blog/best-mowing-height/", url="http://127.0.0.1:9/blog/best-mowing-height/", ptype="post",
              cfg=cfg or S.CFG, html=html, status=200, docs=proj / "docs", today=dt.date(2026, 12, 14))
    run_check(ctx, CHECKS[cid])
    return ctx.lines[0]


@pytest.mark.parametrize("stack", S.STACKS)
def test_known_good_pages_pass_with_only_the_learned_design_json(tmp_path, stack):
    proj, res = learned_project(tmp_path, stack)
    d = json.loads((proj / "design.json").read_text())
    assert site_design.approval(proj)[0] == "ok" and "design_exceptions" not in S.CFG and "design" not in S.CFG
    for cid in MATRIX:
        line = run(proj, S.page(stack), cid)
        assert line.level == "OK", (stack, cid, line.what, d.get("map"))
    for cid in HOUSE:
        assert run(proj, S.page(stack), cid).level != "FAIL", (stack, cid)


def test_the_stacks_need_different_amounts_of_learning(tmp_path):
    maps = {s: json.loads((learned_project(tmp_path, s)[0] / "design.json").read_text()).get("map", {}) for s in S.STACKS}
    assert maps["astro"] == {} and maps["wordpress"] == {}                    # found by meaning alone
    assert maps["nextjs"]["site_header"] == ".SiteHeader_root__a1B2c" and maps["nextjs"]["site_footer"] == ".SiteFooter_root__z9Y8x"
    assert maps["hugo"]["main"] == ".content" and maps["hugo"]["cover_image"] == ".featured img" and maps["hugo"]["site_footer"] == ".colophon"
    assert maps["builder"]["cover_image"] == ".blog-hero img" and maps["builder"]["main"] == ".main-content"


@pytest.mark.parametrize("stack", S.STACKS)
@pytest.mark.parametrize("fault", list(S.FAULTS))
def test_every_seeded_fault_fails_on_every_site(tmp_path, stack, fault):
    proj, _ = learned_project(tmp_path, stack)
    cid = S.FAULTS[fault][0]
    assert run(proj, S.page(stack), cid).level == "OK", (stack, cid)
    line = run(proj, S.page(stack, fault), cid)
    assert line.level == "FAIL" and re.search(S.FAULT_SAYS[fault], line.what), (stack, fault, line.what)    # it FAILs for THIS fault


# Checks that may still FAIL on a known-good fixture page, each with its reason. The fixture is one tiny page with no project folder,
# so a check that wants the kit's own vocabulary (class names, markers) or the project's files is not a test of the design map.
NOT_DESIGN = {
    "page.surfaces": "reads the kit's own fold markup (data-fold, data-surface), a layout vocabulary and not a part of the page's design",
    "post.reading-aids": "wants the kit's progress line, contents list and copy-link buttons by class name (its 'min left' part reads the design and is asserted below)",
    "post.toc-h2": "wants the kit's own contents-list class (toc)",
    "post.shapes": "wants the kit's steps-timeline and mid-article read-next card classes",
    "seo.all": "fetches the page over the network; the fixture has no server (the technical SEO checks print 'input missing')",
    "house.features": "adds up the project-folder and repo checks, which a page-only run does not make; rule 161's own line is tested below",
}
# The detectors that find a part of the page through the design concepts (design.find) or class tokens of the site's own markup.
DESIGN_DETECTORS = MATRIX + ["post.read-next", "layout.frame-type", "claims.box-numbers", "crumbs.visible", "schema.org-id", "schema.house-types"]


def whole_post_gate(proj, html):
    ctx = Ctx(project=proj, path="/blog/best-mowing-height/", url="http://127.0.0.1:9/blog/best-mowing-height/", ptype="post",
              cfg=S.CFG, html=html, status=200, docs=proj / "docs", today=dt.date(2026, 12, 14))
    ctx.cache.update(no_browser=True, no_link_status=True)
    for c in (c for c in CHECKS.values() if "post" in c.types and c.needs == "live"):
        run_check(ctx, c)
    return ctx


@pytest.mark.parametrize("stack", S.STACKS)
def test_the_whole_post_gate_on_a_known_good_page_fails_only_where_listed(tmp_path, stack):
    """Every check of the post gate that reads the served page runs on each known-good page. A FAIL is allowed only from NOT_DESIGN
    (with its reason) or a line saying the check could not run; every design detector must be OK."""
    from gatelib import design
    proj, _ = learned_project(tmp_path, stack)
    ctx = whole_post_gate(proj, S.page(stack))
    assert len({ln.cid for ln in ctx.lines}) > 80                                  # the whole gate ran, not a hand-picked few
    fails = {ln.cid: ln.what for ln in ctx.lines if ln.level == "FAIL" and not ln.what.startswith("input missing")}
    assert set(fails) <= set(NOT_DESIGN), {c: w for c, w in fails.items() if c not in NOT_DESIGN}
    for cid in DESIGN_DETECTORS:
        levels = {ln.level for ln in ctx.lines if ln.cid == cid}
        assert levels and levels <= {"OK"}, (stack, cid, [(ln.level, ln.what) for ln in ctx.lines if ln.cid == cid])
    assert len(design.find(ctx, "reading_aid")) == 1 and len(design.find(ctx, "read_next")) == 1    # the parts post.reading-aids / post.read-next read
    assert not any(ln.level == "FAIL" and ln.cid == "house.features" and not ln.what.startswith("rule 161:") for ln in ctx.lines)


def test_without_the_learned_map_the_class_built_sites_fail():
    """The control: the same known-good pages, no design.json. The detectors miss the class-built designs."""
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        assert run(p, S.page("hugo"), "layout.shared-frame").level == "FAIL"
        assert run(p, S.page("nextjs"), "layout.shared-frame").level == "FAIL"
        assert run(p, S.page("astro"), "layout.shared-frame").level == "OK"


def test_no_site_specific_name_is_in_kit_code():
    names = ["SiteHeader_root__a1B2c", "SiteFooter_root__z9Y8x", "blog-hero", "astro-hdr", "Faq_list__f2", "post-single"]
    hits = [(f.name, n) for f in KIT.rglob("*.py") for n in names if n in f.read_text(errors="replace")]
    assert hits == []


# ---- house components: recommendations unless the project opts in ---------------------------------------------------------
def test_house_components_warn_only_when_the_project_says_false(tmp_path):
    proj, _ = learned_project(tmp_path, "astro")
    line = run(proj, S.page("astro"), "faq.box")                            # S.CFG says false: the site has its own design
    assert line.level == "WARN" and "kit house component" in line.what and "house_components: true" in line.fix
    assert run(proj, S.page("astro"), "faq.box", {**S.CFG, "house_components": True}).level == "FAIL"
    undecided = {k: v for k, v in S.CFG.items() if k != "house_components"}
    line = run(proj, S.page("astro"), "faq.box", undecided)                 # not set = not decided yet: stays required, as before #58
    assert line.level == "FAIL" and "house_components: say true" in line.fix
    assert run(proj, S.page("astro"), "faq.schema-equal").level == "OK"        # a check of meaning is never softened


def house_features(cfg, features_off=("sticky_cta",)):
    c = Ctx(project=Path("/nonexistent"), path="/s/", key="x", ptype="money", cfg=cfg, html="<html><body><p>x</p></body></html>",
            url="http://127.0.0.1:9/s/", status=200)
    from gatelib import c_house
    saved = c_house.HOUSE["money"]
    c_house.HOUSE["money"] = ["sticky.present", "faq.box"]
    try:
        for cid in ("sticky.present", "faq.box"):
            run_check(c, CHECKS[cid])
        run_check(c, CHECKS["house.features"])
    finally:
        c_house.HOUSE["money"] = saved
    return [ln for ln in c.lines if ln.cid == "house.features"]


def test_a_feature_dropped_without_a_reason_fails_whatever_house_components_says():
    """Rule 161 is not a matter of design: only the missing kit components soften to WARN; the silent drop never does."""
    base = {"stack": "static", "features": {"sticky_cta": False}}
    for hc in (False, True, None):
        cfg = {**base, **({} if hc is None else {"house_components": hc})}
        lines = house_features(cfg)
        silent = [ln for ln in lines if "features.sticky_cta is off with no reason" in ln.what]
        assert silent and silent[0].level == "FAIL" and silent[0].what.startswith("rule 161:"), (hc, [(ln.level, ln.what) for ln in lines])
    with_reason = house_features({**base, "house_components": False, "features_dropped": {"sticky_cta": "no booking path on this site"}})
    assert not [ln for ln in with_reason if ln.level == "FAIL"]                 # a reason is the honest way out
    # the missing kit component (the FAQ box here) softens only with false: the same page, three answers
    levels = {hc: {ln.level for ln in house_features({**base, "features_dropped": {"sticky_cta": "no booking path"}, **({} if hc is None else {"house_components": hc})})}
              for hc in (False, True, None)}
    assert "FAIL" not in levels[False] and "FAIL" in levels[True] and "FAIL" in levels[None]


def test_doctor_a7c_asks_for_the_house_components_answer(tmp_path):
    proj = tmp_path / "p"
    (proj / "docs").mkdir(parents=True)
    (proj / "growth.json").write_text(json.dumps({"name": "x"}))
    S.CFG  # noqa: B018  (the fixture config is not the project's growth.json)
    (proj / "design.json").write_text(json.dumps({"map": {}, "features": {}, "learned": {"on": "2026-12-14"},
                                                  "calibrated": {"on": "2026-12-14", "pages": ["/a/"], "suspects": []}}))
    S.approve_design(proj)
    st, what = site_design.status(proj)
    assert st == "todo" and "house_components is not set: say true" in what and "stay required" in what
    (proj / "growth.json").write_text(json.dumps({"name": "x", "house_components": False}))
    assert site_design.status(proj)[0] == "ok"
    (proj / "growth.json").write_text(json.dumps({"name": "x", "house_components": "yes"}))
    assert site_design.status(proj)[0] == "todo"                                 # only true or false answers it
    (proj / "growth.json").write_text(json.dumps({"name": "x"}))
    (proj / "docs" / "tasks.json").write_text(json.dumps({"tasks": [{"id": "T1", "title": "Project setup", "status": "done", "steps": []}], "questions": []}))
    assert site_design.status(proj)[0] == "warn"                                  # an upgraded project is told, never blocked


def test_the_new_project_template_leaves_house_components_to_be_asked():
    t = json.loads((Path(site_design.__file__).resolve().parents[2] / "templates" / "project" / "growth.json").read_text())
    assert "house_components" not in t and "A7c" in t["_house_components"]        # not silently false: asked at A7c


# ---- the site's own names for the house features -----------------------------------------------------------------------
NAMED = """<html><head><style>[data-bar-sticky] .topnav{{display:none}}</style></head><body>
<header class="topnav"><a href="/">Example</a></header>
<main><section><h1>Lawn care</h1><p>x</p></section>
<section><p>two</p></section>
<section class="reveal-up"><p>three</p></section>
<section data-reveal><p>four <a class="btn btn-primary" href="/contact/">Get a quote</a> in a day</p></section></main>
<div class="stickybar"><p class="stickybar__text">Lawn quote in a day</p><a class="btn btn-primary" href="/contact/">Get a quote</a></div>
<dialog class="quote-modal"><a class="btn btn-primary" href="/contact/">Get a quote</a></dialog>
<dialog class="leave-offer"><button aria-label="Close">x</button></dialog>
<footer><a href="/about/">About</a></footer></body></html>"""


def test_the_site_names_are_learned_and_the_gate_reads_them(tmp_path):
    pages = {"/a/": NAMED.format(), "/b/": NAMED.format()}
    names = site_design.learn_names(pages, S.CFG, tmp_path)
    assert names == {"call_dialog": {"class": "quote-modal"}, "exit_offer": {"class": "leave-offer"},
                     "sticky_cta": {"class": "stickybar", "text_class": "stickybar__text", "header_class": "topnav", "state_attr": "data-bar-sticky"},
                     "reveal_from": 3}
    kit_named = NAMED.format().replace("quote-modal", "call-dialog").replace("leave-offer", "exit-offer")
    assert "call_dialog" not in site_design.learn_names({"/a/": kit_named}, S.CFG, tmp_path)    # the kit's own names: nothing to learn
    from gatelib import design
    from gatelib.c_cta import dialog_class
    (tmp_path / "design.json").write_text(json.dumps({"features": names}))
    (tmp_path / "docs").mkdir()
    S.approve_design(tmp_path)                                                     # the gate reads learned names only once the owner approved them
    cfg = {**S.CFG, "features": {"sticky_cta": True, "call_dialog": {"points": 3}}}
    ctx = Ctx(project=tmp_path, path="/a/", ptype="money", cfg=cfg, html=pages["/a/"], status=200)
    assert dialog_class(ctx) == "quote-modal" and ctx.feature("sticky_cta")["text_class"] == "stickybar__text"
    assert design.feature_names(ctx, "call_dialog") == {"class": "quote-modal", "points": 3}
    own = Ctx(project=tmp_path, path="/a/", cfg={**cfg, "features": {"call_dialog": {"class": "mine"}}}, html="", status=200)
    assert dialog_class(own) == "mine"                                           # growth.json wins over what was learned
    money = lambda p, c: (lambda x: (run_check(x, CHECKS["motion.reveal"]), x.lines[0])[1])(  # noqa: E731
        Ctx(project=p, path="/a/", ptype="money", cfg=c, html=pages["/a/"], status=200))
    assert money(tmp_path, S.CFG).level == "OK"                                  # folds 1 and 2 stay still on this site: learned
    import tempfile
    with tempfile.TemporaryDirectory() as empty:
        assert money(Path(empty), S.CFG).level == "FAIL"                         # without the learned threshold fold 2 fails


# ---- the proposal, the owner's confirmation, calibration, doctor A7c ----------------------------------------------------
def test_confirm_writes_the_proposal_but_confirms_nothing_and_takes_corrections(tmp_path):
    proj = tmp_path / "p"
    (proj / "docs").mkdir(parents=True)
    with pytest.raises(ValueError, match="no proposal"):
        site_design.confirm(proj)
    pages = {"/a/": S.page("hugo")}
    doc = site_design.proposal_doc(site_design.learn(pages, S.CFG, proj), {}, pages, "http://127.0.0.1:9", "2026-12-14")
    (proj / site_design.PROPOSAL).write_text(json.dumps(doc))
    for bad in ("the agent", "owner, 2099-12-31", "owner, 2026-99-99"):          # a claim is checked even though it is not stored
        with pytest.raises(ValueError):
            site_design.confirm(proj, bad)
    with pytest.raises(ValueError, match="unknown concept"):
        site_design.confirm(proj, drop=["nope"])
    d = site_design.confirm(proj, drop=["reading_aid"], sets={"byline": ".post-meta a"})
    assert d["map"]["byline"] == ".post-meta a" and d["map"]["cover_image"] == ".featured img" and "reading_aid" not in d["proposed"]["concepts"]
    assert "confirmed" not in d and site_design.approval(proj)[0] == "missing"          # nothing is confirmed by writing it
    assert doc["concepts"]["site_header"]["where"] and doc["concepts"]["site_header"]["page"] == "/a/"


def test_only_filters_the_site_names_as_well_as_the_parts(tmp_path):
    proj = tmp_path / "p"
    (proj / "docs").mkdir(parents=True)
    pages = {"/a/": S.page("hugo")}
    names = {"call_dialog": {"class": "quote-modal"}, "reveal_from": 3}
    doc = site_design.proposal_doc(site_design.learn(pages, S.CFG, proj), names, pages, "http://127.0.0.1:9", "2026-12-14")
    (proj / site_design.PROPOSAL).write_text(json.dumps(doc))
    d = site_design.confirm(proj, only=["cover_image"])
    assert d["map"] == {"cover_image": ".featured img"} and d.get("features", {}) == {}        # a name not asked for stays out
    d = site_design.confirm(proj, only=["cover_image", "call_dialog"])
    assert d["features"] == {"call_dialog": {"class": "quote-modal"}}


def design_json(**extra):
    return {"map": {"cover_image": ".x img"}, "features": {"reveal_from": 3}, "learned": {"on": "2026-12-14"}, **extra}


def test_status_follows_approval_and_calibration(tmp_path):
    proj = tmp_path / "p"
    (proj / "docs").mkdir(parents=True)
    (proj / "growth.json").write_text(json.dumps({"house_components": False}))
    assert site_design.status(proj)[0] == "todo"
    (proj / "design.json").write_text(json.dumps(design_json()))
    st, what = site_design.status(proj)
    assert st == "todo" and "no owner approval" in what and "growth approve design" in what
    e = S.approve_design(proj)
    assert "not calibrated" in site_design.status(proj)[1]
    site_design.record_calibration(proj, ["/a/", "/b/"], "post", [("post.cover", ["/a/"], "FAIL ...")], "2026-12-14")
    st, what = site_design.status(proj)
    assert st == "todo" and "post.cover" in what
    site_design.record_calibration(proj, ["/a/", "/b/", "/c/"], "post", [], "2026-12-14")
    assert site_design.status(proj) == ("ok", f"design approved by the owner ({e['id']}) and calibrated on 3 known-good page(s) on 2026-12-14: no suspect detector")
    d = json.loads((proj / "design.json").read_text())
    d["map"]["cover_image"] = ".other img"                                       # an edit after the owner's yes voids it
    (proj / "design.json").write_text(json.dumps(d))
    st, what = site_design.status(proj)
    assert st == "todo" and "changed after the owner approved it" in what
    (proj / "docs" / "tasks.json").write_text(json.dumps({"tasks": [{"id": "T1", "title": "Project setup", "status": "done", "steps": []}], "questions": []}))
    (proj / "design.json").unlink()
    assert site_design.status(proj)[0] == "warn"                               # finished onboarding before A7c: never blocked


def test_a_self_certified_confirmed_block_counts_for_nothing(tmp_path):
    """The old design.json held "confirmed": {"by": "owner, <date>"}: any agent could write it, with any date."""
    proj = tmp_path / "p"
    (proj / "docs").mkdir(parents=True)
    (proj / "growth.json").write_text(json.dumps({"house_components": False}))
    (proj / "design.json").write_text(json.dumps(design_json(confirmed={"by": "owner, 2099-99-99"}, calibrated={"on": "2026-12-14", "pages": ["/a/"], "suspects": []})))
    st, what = site_design.status(proj)
    assert st == "todo" and "no owner approval" in what


def test_the_gate_reads_a_learned_design_only_after_the_owner_approved_it(tmp_path):
    """Learned names change what the detectors accept (a reveal_from of 3 relaxes motion.reveal): never without the owner."""
    from gatelib import design
    pages = {"/a/": NAMED.format()}
    names = site_design.learn_names({"/a/": NAMED.format(), "/b/": NAMED.format()}, S.CFG, tmp_path)
    assert names["reveal_from"] == 3
    (tmp_path / "docs").mkdir()
    (tmp_path / "design.json").write_text(json.dumps({"map": {"main": ".nope"}, "features": names}))

    def ctx():
        return Ctx(project=tmp_path, path="/a/", ptype="money", cfg=S.CFG, html=pages["/a/"], status=200, docs=tmp_path / "docs")

    def reveal():
        c = ctx()
        run_check(c, CHECKS["motion.reveal"])
        return c.lines[0].level, c
    level, c = reveal()
    assert level == "FAIL" and design.learned_features(c) == {} and design.design_map(c) == {}       # ignored: only meaning and growth.json
    assert "owner has not approved" in c.cache["design_unapproved"] and "growth approve design" in c.cache["design_unapproved"]
    S.approve_design(tmp_path)
    level, c = reveal()
    assert level == "OK" and design.learned_features(c)["reveal_from"] == 3 and design.design_map(c) == {"main": ".nope"}
    assert "design_unapproved" not in c.cache
    d = json.loads((tmp_path / "design.json").read_text())
    d["features"]["reveal_from"] = 9                                              # edited after the yes: voided again
    (tmp_path / "design.json").write_text(json.dumps(d))
    level, c = reveal()
    assert level == "FAIL" and "changed after the owner approved it" in c.cache["design_unapproved"]
    own = Ctx(project=tmp_path, path="/a/", cfg={**S.CFG, "design": {"main": "#m"}}, html="", status=200, docs=tmp_path / "docs")
    assert design.design_map(own) == {"main": "#m"}                                 # a map written by hand in growth.json needs no approval


def test_the_gate_prints_a_note_when_it_ignores_the_learned_design(demo_project, served):
    (demo_project / "design.json").write_text(json.dumps({"map": {"cover_image": ".featured img"}, "learned": {"on": "2026-12-14"}}))
    import os
    env = {**os.environ, "GROWTH_PROJECT": str(demo_project)}

    def gate():
        return subprocess.run([sys.executable, str(KIT / "gate.py"), "page", "/blog/a/", "--url", served + "/blog/a/", "--type", "post", "--needs", "live",
                               "--only", "post.cover"], capture_output=True, text=True, env=env, cwd=demo_project, timeout=120).stdout
    out = gate()
    assert "Note: design.json holds a learned design the owner has not approved" in out and "no cover image" in out    # ignored: the map was not read
    S.approve_design(demo_project)
    out = gate()
    assert "Note:" not in out and "cover present with alt text" in out


def test_an_agent_cannot_approve_the_design_but_the_owner_in_a_terminal_can(demo_project, tmp_path):
    from wizard_helpers import growth, owner_approve
    (demo_project / "design.json").write_text(json.dumps(design_json()))
    r = growth(tmp_path, "approve", "design", cwd=demo_project)
    assert r.returncode != 0 and "own terminal" in (r.stdout + r.stderr)             # no terminal: refused
    assert site_design.approval(demo_project)[0] == "missing"
    rc, out = owner_approve(tmp_path, "design", cwd=demo_project)
    assert rc == 0 and "approved: A" in out and "cover_image: .x img" in out, out
    assert site_design.approval(demo_project)[0] == "ok"
    assert site_design.status(demo_project)[1].startswith("design approved by the owner") or "not calibrated" in site_design.status(demo_project)[1]
    (demo_project / "design.json").write_text(json.dumps(design_json(map={"cover_image": ".y img"})))
    assert site_design.approval(demo_project)[0] == "changed"


@pytest.fixture
def served(tmp_path):
    from serve_build import make_server
    site = tmp_path / "site"
    for stack in ("hugo",):
        for slug in ("a", "b"):
            (site / "blog" / slug).mkdir(parents=True)
            (site / "blog" / slug / "index.html").write_text(S.page(stack, title=f"Post {slug}"))
    srv = make_server(site, 0)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()
    srv.server_close()
    t.join(5)


def cli(project, *args):
    import os
    env = {**os.environ, "GROWTH_PROJECT": str(project)}
    return subprocess.run([sys.executable, str(KIT / "site_design.py"), *args], capture_output=True, text=True, env=env, cwd=project, timeout=180)


def test_learn_confirm_calibrate_from_the_command_line(demo_project, served):
    r = cli(demo_project, "learn", "--base", served, "--page", "/blog/a/", "--page", "/blog/b/")
    assert r.returncode == 0 and "docs/design-proposal.json" in r.stdout, r.stderr
    prop = json.loads((demo_project / "docs" / "design-proposal.json").read_text())
    assert prop["concepts"]["cover_image"]["selector"] == ".featured img" and not (demo_project / "design.json").exists()
    assert cli(demo_project, "confirm", "--by", "owner, 2099-01-01").returncode != 0                 # not a date that has come
    r = cli(demo_project, "confirm")
    assert r.returncode == 0 and "NOT confirmed" in r.stdout and "growth approve design" in r.stdout
    assert json.loads((demo_project / "design.json").read_text())["map"]["main"] == ".content"
    st = cli(demo_project, "status")
    assert st.returncode == 1 and "no owner approval" in st.stdout                                    # an agent's confirm is not the owner's
    S.approve_design(demo_project)
    st = cli(demo_project, "status")
    assert st.returncode == 1 and "not calibrated" in st.stdout
    cli(demo_project, "calibrate", "--base", served, "--page", "/blog/a/")
    cal = json.loads((demo_project / "design.json").read_text())["calibrated"]
    assert cal["pages"] == ["/blog/a/"] and isinstance(cal["suspects"], list)


def test_screenshots_per_concept_when_a_browser_is_available(tmp_path, served):
    pytest.importorskip("playwright.sync_api")
    pages = {p: site_design.fetch(served + p) for p in ("/blog/a/",)}
    doc = site_design.proposal_doc(site_design.learn(pages, S.CFG, tmp_path), {}, list(pages), served, "2026-12-14")
    out = tmp_path / "shots"
    out.mkdir()
    shots = site_design.take_shots(served, doc, out)
    if not shots:
        pytest.skip("no headless Chromium here")
    assert {"site_header", "main", "cover_image"} <= set(shots) and all(f.stat().st_size > 100 for f in shots.values())


def test_doctor_lists_a7c(tmp_path):
    from wizard_helpers import growth
    import new_project
    folder, _ = new_project.make(tmp_path / "p", "https://lawn.example", with_harness=False)
    out = growth(tmp_path, "doctor", "--verbose", cwd=folder).stdout
    line = next(l for l in out.splitlines() if "A7c Site design learned and calibrated" in l)
    assert line.startswith("TODO") and "growth design learn" in out
    assert re.search(r"\| A7c .*growth approve design", (Path(site_design.__file__).parents[1] / "skills" / "onboard" / "SKILL.md").read_text())
