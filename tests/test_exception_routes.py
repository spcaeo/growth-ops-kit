"""#110: a signed design exception may name exact pages ("routes"). It excuses the check on those pages only; a trailing-slash
alias counts as the same page; editing the scope after signing voids the approval; an old site-wide approval keeps working."""
import datetime as dt
import json
import sys
import tempfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import approvals  # noqa: E402
from gatelib import CHECKS  # noqa: E402
from gatelib.core import Ctx, run_check  # noqa: E402
from wizard_helpers import owner_approve  # noqa: E402

TODAY = dt.date(2026, 11, 19)
HTML = ('<html><head><title>Best mowing height</title></head><body><main><article><h1>Best mowing height</h1>'
        '<figure><img src="/img/cover.jpg" alt=""></figure></article></main></body></html>')
CFG = {"site_url": "https://www.example.com", "name": "Example", "product": "Example"}
UNTIL = "2026-12-10"


@pytest.fixture
def docs(tmp_path, monkeypatch):
    (tmp_path / "home").mkdir()
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    d = tmp_path / "docs"
    d.mkdir()
    return d


def run(path, docs, exc, cid="post.cover"):
    with tempfile.TemporaryDirectory() as tmp:
        ctx = Ctx(project=Path(tmp), path=path, url="http://127.0.0.1:9" + path, ptype="post", cfg={**CFG, "design_exceptions": exc},
                  html=HTML, status=200, docs=docs, today=TODAY)
        run_check(ctx, CHECKS[cid])
        return ctx.lines[0]


def scoped(routes=("/privacy/", "/terms/")):
    return {"check": "post.cover", "why": "quiet legal pages have no cover picture", "until": UNTIL, "routes": list(routes)}


def sign(docs, e):
    approvals.record(docs, "exception", e["check"], e, "test approval", by="owner")


def test_a_scoped_exception_applies_only_on_its_pages(docs):
    e = scoped()
    sign(docs, e)
    on = run("/privacy/", docs, [e])
    assert on.level == "WARN" and "scope /privacy, /terms" in on.what and "owner approval A0001" in on.what
    assert run("/terms/", docs, [e]).level == "WARN"
    off = run("/pricing/", docs, [e])
    assert off.level == "FAIL" and "covers only /privacy, /terms, not /pricing" in off.what


def test_the_slash_form_of_a_page_does_not_matter(docs):
    e = scoped(["/privacy", "/terms/"])                      # written without the slash
    sign(docs, e)
    assert run("/privacy/", docs, [e]).level == "WARN"
    assert run("/privacy", docs, [e]).level == "WARN"
    assert run("/Terms/", docs, [e]).level == "FAIL"         # a different page, not an alias


def test_editing_the_scope_after_signing_voids_the_approval(docs):
    e = scoped(["/privacy/"])
    sign(docs, e)
    wider = scoped(["/privacy/", "/pricing/"])
    line = run("/pricing/", docs, [wider])
    assert line.level == "FAIL" and "changed after the owner approved it" in line.what
    dropped = {k: v for k, v in e.items() if k != "routes"}   # scope removed = site-wide: also a new thing to approve
    assert run("/pricing/", docs, [dropped]).level == "FAIL"


def test_expiry_still_applies_to_a_scoped_exception(docs):
    e = {**scoped(["/privacy/"]), "until": "2026-11-10"}
    sign(docs, e)
    line = run("/privacy/", docs, [e])
    assert line.level == "FAIL" and "ended on 2026-11-10" in line.what


def test_an_old_site_wide_approval_still_works_everywhere(docs):
    e = {"check": "post.cover", "why": "covers are decorative on this site", "until": UNTIL}
    sign(docs, e)
    for path in ("/privacy/", "/pricing/"):
        line = run(path, docs, [e])
        assert line.level == "WARN" and "scope" not in line.what


def test_two_entries_for_one_check_each_cover_their_own_pages(docs):
    a, b = scoped(["/privacy/"]), {**scoped(["/pricing/"]), "why": "the pricing page shows its cover as a background"}
    sign(docs, a)
    sign(docs, b)
    assert run("/privacy/", docs, [a, b]).level == "WARN"
    assert run("/pricing/", docs, [a, b]).level == "WARN"
    assert run("/about/", docs, [a, b]).level == "FAIL"


def test_a_bad_scope_cannot_be_approved():
    for bad in ([], "/privacy/", ["privacy"], ["/blog/*"], [3]):
        assert approvals.exception_problem({**scoped(), "routes": bad}, TODAY), bad
    assert approvals.exception_problem(scoped(), TODAY) is None


def test_ready_never_lets_a_scoped_exception_excuse_a_project_wide_skip(tmp_path, docs):
    e = {**scoped(), "check": "phone.readable"}
    sign(docs, e)
    ok, why = approvals.excuses_blocked_skip(tmp_path, {"design_exceptions": [e]}, "phone.readable", TODAY)
    assert not ok and "covers only /privacy, /terms" in why


def test_the_owner_sees_the_scope_when_approving(tmp_path):
    p = tmp_path / "proj"
    (p / "docs").mkdir(parents=True)
    e = {**scoped(["/privacy/", "/terms/"]), "until": (dt.date.today() + dt.timedelta(days=20)).isoformat()}
    (p / "growth.json").write_text(json.dumps({"name": "T", "site_url": "https://t.example", "design_exceptions": [e]}))
    rc, out = owner_approve(tmp_path, "exception", "post.cover", cwd=p)
    assert rc == 0 and "Scope: only /privacy, /terms" in out
    line = json.loads((p / "docs" / "approvals.jsonl").read_text().splitlines()[0])
    assert "only /privacy, /terms" in line["summary"]
    rc, out = owner_approve(tmp_path, "exception", "post.cover", cwd=p)
    assert "already approved" in out


def test_a_project_wide_check_cannot_take_routes_at_approval_or_in_the_gate(tmp_path, docs):
    """#110: css.scroll-padding reads the site's code, not one page: an exception limited to /privacy/ would excuse a fault on every page."""
    e = {**scoped(), "check": "css.scroll-padding"}
    why = approvals.exception_problem(e, TODAY)
    assert why and "project-wide check" in why and "routes" in why
    assert approvals.exception_problem({k: v for k, v in e.items() if k != "routes"}, TODAY) is None     # whole project: still allowed
    sign(docs, e)                                            # even a signed entry does not count in the gate
    repo = tmp_path / "site"
    repo.mkdir()
    ctx = Ctx(project=tmp_path, path="/privacy/", repo=repo, ptype="post", cfg={**CFG, "design_exceptions": [e]}, docs=docs, today=TODAY)
    run_check(ctx, CHECKS["css.scroll-padding"])
    ln = ctx.lines[0]
    assert ln.level == "FAIL" and "design exception not used" in ln.what and "project-wide check" in ln.what, ln.what


def _glow(tmp_path, docs, e, path):
    repo = tmp_path / "site"
    (repo / "src").mkdir(parents=True, exist_ok=True)
    (repo / "src" / "site.css").write_text("body { margin: 0 }")
    cfg = {**CFG, "stack": "static", "cta": {"color": "#0a7a4b"}, "design_exceptions": [e]}
    ctx = Ctx(project=tmp_path, path=path, repo=repo, ptype="money", cfg=cfg, html=HTML, docs=docs, today=TODAY)
    run_check(ctx, CHECKS["cta.glow"])
    return ctx.lines[0]


def test_a_page_level_check_that_needs_the_repo_can_be_scoped_to_pages(tmp_path, docs):
    """#110 acceptance: cta.glow (needs repo, runs for some page types) judges the page it is run on: scoped to /privacy/ and /terms/, it
    excuses only there; the same failure on /pricing/ stays a failure."""
    e = {**scoped(), "check": "cta.glow"}
    assert approvals.exception_problem(e, TODAY) is None
    sign(docs, e)
    on = _glow(tmp_path, docs, e, "/privacy/")
    assert on.level == "WARN" and "design exception" in on.what and "scope /privacy, /terms" in on.what, on.what
    assert _glow(tmp_path, docs, e, "/terms/").level == "WARN"
    off = _glow(tmp_path, docs, e, "/pricing/")
    assert off.level == "FAIL" and "covers only /privacy, /terms, not /pricing" in off.what, off.what


def test_a_whole_project_check_with_routes_is_refused(docs):
    e = {**scoped(), "check": "repo.file-size"}
    why = approvals.exception_problem(e, TODAY)
    assert why and "project-wide check" in why
