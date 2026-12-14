"""Design-agnostic gate (#58): the fixture matrix, learned site names, the owner's confirmation, calibration and house components.

Five small built sites in five stack styles (tests/fixtures/design_sites.py). On each one `design learn` reads two known-good
pages, the owner confirms the proposal into design.json, and then:
- the known-good pages give 0 FAIL on the design-dependent detectors with only that design.json (no exceptions, no kit change);
- every seeded fault (missing alt, FAQ mismatch, stale date, raw booking link, missing source line) FAILs on every site;
- the kit's house components print WARN, not FAIL, unless growth.json house_components is true.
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
    site_design.confirm(proj, "owner, 2026-12-14")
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
    assert d["confirmed"]["by"] == "owner, 2026-12-14" and "design_exceptions" not in S.CFG and "design" not in S.CFG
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
    assert run(proj, S.page(stack, fault), cid).level == "FAIL", (stack, fault)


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
def test_house_components_warn_with_the_how_to_unless_the_project_opts_in(tmp_path):
    proj, _ = learned_project(tmp_path, "astro")
    line = run(proj, S.page("astro"), "faq.box")
    assert line.level == "WARN" and "kit house component" in line.what and "house_components: true" in line.fix
    assert run(proj, S.page("astro"), "faq.box", {**S.CFG, "house_components": True}).level == "FAIL"
    assert run(proj, S.page("astro"), "faq.schema-equal").level == "OK"        # a check of meaning is never softened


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
def test_confirm_needs_the_owner_and_takes_corrections(tmp_path):
    proj = tmp_path / "p"
    (proj / "docs").mkdir(parents=True)
    with pytest.raises(ValueError, match="no proposal"):
        site_design.confirm(proj, "owner, 2026-12-14")
    pages = {"/a/": S.page("hugo")}
    doc = site_design.proposal_doc(site_design.learn(pages, S.CFG, proj), {}, pages, "http://127.0.0.1:9", "2026-12-14")
    (proj / site_design.PROPOSAL).write_text(json.dumps(doc))
    with pytest.raises(ValueError, match="owner, 2026-12-14"):
        site_design.confirm(proj, "the agent")
    with pytest.raises(ValueError, match="unknown concept"):
        site_design.confirm(proj, "owner, 2026-12-14", drop=["nope"])
    d = site_design.confirm(proj, "owner, 2026-12-14", drop=["reading_aid"], sets={"byline": ".post-meta a"})
    assert d["map"]["byline"] == ".post-meta a" and d["map"]["cover_image"] == ".featured img" and "reading_aid" not in d["confirmed"]["concepts"]
    assert doc["concepts"]["site_header"]["where"] and doc["concepts"]["site_header"]["page"] == "/a/"


def test_status_follows_confirmation_and_calibration(tmp_path):
    proj = tmp_path / "p"
    (proj / "docs").mkdir(parents=True)
    assert site_design.status(proj)[0] == "todo"
    (proj / "design.json").write_text(json.dumps({"confirmed": {"by": "owner, 2026-12-14"}}))
    assert "not calibrated" in site_design.status(proj)[1]
    site_design.record_calibration(proj, ["/a/", "/b/"], "post", [("post.cover", ["/a/"], "FAIL ...")], "2026-12-14")
    st, what = site_design.status(proj)
    assert st == "todo" and "post.cover" in what
    site_design.record_calibration(proj, ["/a/", "/b/", "/c/"], "post", [], "2026-12-14")
    assert site_design.status(proj) == ("ok", "design confirmed (owner, 2026-12-14) and calibrated on 3 known-good page(s) on 2026-12-14: no suspect detector")
    (proj / "docs" / "tasks.json").write_text(json.dumps({"tasks": [{"id": "T1", "title": "Project setup", "status": "done", "steps": []}], "questions": []}))
    (proj / "design.json").unlink()
    assert site_design.status(proj)[0] == "warn"                               # finished onboarding before A7c: never blocked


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
    assert cli(demo_project, "confirm", "--by", "me").returncode != 0
    r = cli(demo_project, "confirm", "--by", "owner, 2026-12-14")
    assert r.returncode == 0 and json.loads((demo_project / "design.json").read_text())["map"]["main"] == ".content"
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
    assert re.search(r"\| A7c .*growth design confirm", (Path(site_design.__file__).parents[1] / "skills" / "onboard" / "SKILL.md").read_text())
