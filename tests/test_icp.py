"""Customer profiles (ICP) in onboarding, reused by every money page (#115).

Stage A step A2c: the template ICP.md, `growth icp draft` from local data only (no network), the owner's confirmation,
doctor A2c (FAIL while no profile is owner-confirmed, WARN for a profile with no evidence row, WARN instead of a block for a
project that finished onboarding before the step existed), the gate's WARN when a money page's dossier names no profile or
a "not a fit" one, and the book pointing every money page at the profiles. Made-up business, example.com addresses."""
import json
import socket
import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import icp  # noqa: E402
import new_project  # noqa: E402
import setup_task  # noqa: E402
from wizard_helpers import ROOT, growth  # noqa: E402

GOOD = """# Customer profiles (ICP)

## Profile 1: Small lawn crews

| Field | Wording |
| --- | --- |
| Who they are (size, the money they move) | 2 to 10 staff, 50 to 300 customers billed each month |
| What they buy or collect | Monthly lawn care fees |
| How they do it today (the mess or the tool they use now) | Paper invoices and a spreadsheet |
| What makes them switch now (the trigger) | Spring rush: too many invoices to chase |
| Worries and objections | Moving every customer over takes a weekend |
| Confirmed by | owner, 2026-12-10 |

Evidence (product facts, search data, real quotes with links):

| Evidence | Source |
| --- | --- |
| Recurring billing for small service businesses | /features/recurring |

## Profile 2: Property managers

| Field | Wording |
| --- | --- |
| Who they are (size, the money they move) | 20 to 200 units |
| Confirmed by | <fill in> |

Evidence (product facts, search data, real quotes with links):

| Evidence | Source |
| --- | --- |
| <fill in> | <fill in> |

## Good fit

- Service businesses that bill the same customers again and again

## Not a fit (do not target)

- Enterprise utilities: they need custom billing systems

## People who already know us

- <fill in: existing customers>
"""


@pytest.fixture
def proj(tmp_path):
    folder, _ = new_project.make(tmp_path / "p", "https://lawn.example", with_harness=False)
    return folder


def write(proj, text):
    (proj / "ICP.md").write_text(text)


def owner_approves(proj, which):
    """The owner's yes in their own terminal (growth approve icp <n>): a test stands in for it through the library the command uses."""
    import approvals
    p = icp.find_profile(proj, str(which))
    return approvals.record(proj / "docs", "icp", str(p["n"]), approvals.icp_content(p), f"profile {p['n']}")


# ---- the template and the parse ------------------------------------------------------------------------------------------
def test_the_template_is_copied_and_holds_no_profile_yet(proj):
    assert (proj / "ICP.md").is_file()
    doc = icp.load(proj)
    assert icp.real_profiles(doc) == [] and doc["not_fit"] == []
    text = (ROOT / "templates" / "project" / "ICP.md").read_text()
    for block in ("Who they are (size, the money they move)", "What they buy or collect", "How they do it today", "What makes them switch now",
                  "Worries and objections", "Evidence", "## Good fit", "## Not a fit (do not target)", "## People who already know us", "Confirmed by"):
        assert block in text, block


def test_profiles_their_confirmation_evidence_and_lists_are_read():
    doc = icp.parse(GOOD)
    one, two = doc["profiles"]
    assert one["name"] == "Small lawn crews" and one["claimed"] == "owner, 2026-12-10" and one["confirmed"] == "" and one["evidence"] == [("Recurring billing for small service businesses", "/features/recurring")]
    assert one["fields"]["Worries and objections"].startswith("Moving every customer")
    assert two["name"] == "Property managers" and two["claimed"] == "" and two["evidence"] == []
    assert doc["not_fit"] == ["Enterprise utilities: they need custom billing systems"] and doc["know_us"] == []


# ---- doctor A2c ----------------------------------------------------------------------------------------------------------
def test_a2c_fails_until_a_profile_is_owner_confirmed(proj):
    assert icp.status(proj)[0] == "fail"
    write(proj, GOOD.replace("owner, 2026-12-10", "<fill in>"))
    st, what = icp.status(proj)
    assert st == "fail" and "none confirmed by the owner" in what
    write(proj, GOOD.replace("owner, 2026-12-10", "the agent, 2026-12-10"))
    assert icp.status(proj)[0] == "fail"                              # only the owner confirms


def test_a_confirmed_by_row_typed_into_icp_md_is_only_a_claim(proj):
    """Any agent can write "owner, <date>" into the file, with any date. Only the owner's signed approval confirms a profile."""
    for row in ("owner, 2026-12-10", "owner, 2099-99-99", "owner, 2099-01-01"):
        write(proj, GOOD.replace("owner, 2026-12-10", row))
        st, what = icp.status(proj)
        assert st == "fail" and "none confirmed" in what and "only a claim" in what, (row, what)
        assert icp.load(proj)["profiles"][0]["confirmed"] == ""


def test_the_owners_signed_approval_confirms_and_an_edit_voids_it(proj):
    write(proj, GOOD)
    assert icp.status(proj)[0] == "fail"
    e = owner_approves(proj, 1)
    p = icp.load(proj)["profiles"][0]
    assert p["confirmed"] == f"owner, {e['at'][:10]} ({e['id']})" and icp.load(proj)["profiles"][1]["confirmed"] == ""
    assert icp.status(proj)[0] == "warn" and "1 of 2 profile(s) confirmed" in icp.status(proj)[1]     # the other profile has no evidence: a warn
    write(proj, GOOD.replace("Paper invoices and a spreadsheet", "A shoebox of receipts"))              # an edit after the yes
    st, what = icp.status(proj)
    assert st == "fail" and "profile 1 changed after the owner approved it" in what
    assert icp.load(proj)["profiles"][0]["approval"] == "changed"
    write(proj, GOOD.replace("Recurring billing for small service businesses", "Recurring billing"))     # the evidence is part of what was approved
    assert icp.load(proj)["profiles"][0]["confirmed"] == ""
    write(proj, GOOD)
    assert icp.load(proj)["profiles"][0]["confirmed"]                                                   # back to what the owner saw: valid again
    write(proj, GOOD.replace("Property managers", "Property managers and landlords").replace("owner, 2026-12-10", "x"))
    assert icp.load(proj)["profiles"][0]["confirmed"]                                                   # the Confirmed by row is not part of the hash


def test_a_forged_approvals_log_confirms_nothing(proj):
    write(proj, GOOD)
    owner_approves(proj, 1)
    log = proj / "docs" / "approvals.jsonl"
    entry = json.loads(log.read_text())
    entry["ref"] = "2"                                                  # an agent edits the signed line to point at profile 2
    log.write_text(json.dumps(entry) + "\n")
    assert all(not p["confirmed"] for p in icp.load(proj)["profiles"])
    assert "cannot be trusted" in icp.status(proj)[1]


def test_a2c_warns_for_a_profile_with_no_evidence_and_an_empty_not_a_fit_list(proj):
    write(proj, GOOD)
    owner_approves(proj, 1)
    st, what = icp.status(proj)
    assert st == "warn" and "profile 2 (Property managers) has no evidence row" in what and "1 of 2 profile(s) confirmed" in what
    only_one = GOOD.split("## Profile 2")[0] + "## Good fit\n\n- x\n\n## Not a fit (do not target)\n\n- Enterprise utilities\n"
    write(proj, only_one)
    assert icp.status(proj)[0] == "ok" and icp.status(proj)[1] == "1 of 1 profile(s) confirmed by the owner"
    write(proj, only_one.replace("- Enterprise utilities\n", "- <fill in>\n"))
    assert icp.status(proj)[0] == "warn" and "Not a fit" in icp.status(proj)[1]


def test_a_project_that_finished_onboarding_before_a2c_gets_a_warn_not_a_block(proj):
    db = json.loads((proj / "docs" / "tasks.json").read_text())
    db["tasks"][0]["status"] = "done"
    (proj / "docs" / "tasks.json").write_text(json.dumps(db))
    st, what = icp.status(proj)
    assert st == "warn" and "finished onboarding before step A2c" in what
    db["tasks"][0]["status"] = "doing"
    db["tasks"].append({"id": "T2", "title": "Page: /pricing", "status": "doing", "steps": [], "page": {"path": "/pricing"}})
    (proj / "docs" / "tasks.json").write_text(json.dumps(db))
    assert icp.status(proj)[0] == "warn"                               # page work already under way


def test_doctor_prints_a2c_and_a_warn_counts_as_done(proj, tmp_path):
    out = growth(tmp_path, "doctor", "--verbose", cwd=proj).stdout
    line = next(l for l in out.splitlines() if "A2c Customer profiles" in l)
    assert line.startswith("FAIL") and "growth icp draft" in out
    write(proj, GOOD)
    out = growth(tmp_path, "doctor", "--verbose", cwd=proj).stdout
    assert next(l for l in out.splitlines() if "A2c Customer profiles" in l).startswith("FAIL")      # the row in the file is only a claim
    owner_approves(proj, 1)
    out = growth(tmp_path, "doctor", "--verbose", cwd=proj).stdout
    assert next(l for l in out.splitlines() if "A2c Customer profiles" in l).startswith("WARN")
    step = next(s for s in json.loads((proj / "docs" / "tasks.json").read_text())["tasks"][0]["steps"] if s["what"].startswith("A2c"))
    assert step["status"] == "done" and step["output"].startswith("doctor WARN:")
    summary = growth(tmp_path, "doctor", "--summary", cwd=proj).stdout
    assert "* A2c Customer profiles: done, with a note" in summary and "- Your customer profiles" not in summary
    assert "A2c" in [i for i, _ in setup_task.doctor_steps()]


# ---- growth icp draft: local data only -----------------------------------------------------------------------------------
BRAND = """## 1. Who we are

| Field | Wording |
| --- | --- |
| Business name | Lawnbill |
| What it does | Recurring invoices and a customer portal for lawn care businesses. |

## 2. What we sell

- Recurring billing with a customer portal, priced by the number of customers

## 3. Who we sell to

- Small lawn crews: 2 to 10 staff, billing the same customers every month
- Property managers: 20 to 200 units, one invoice per unit

## 4. How people buy
"""


def seed(proj):
    (proj / "BRAND.md").write_text(BRAND)
    (proj / "docs" / "brand-scan.json").write_text(json.dumps({"findings": {"company": {"home": {"description": "Billing for lawn care crews."}}}}))
    (proj / "page-tracker").mkdir(exist_ok=True)
    c = sqlite3.connect(proj / "page-tracker" / "tracker.db")
    c.execute("create table search_queries(path TEXT, snapshot TEXT, query TEXT, clicks INTEGER, impressions INTEGER, ctr REAL, position REAL)")
    c.executemany("insert into search_queries values (?, '2026-12-01', ?, 1, ?, 0, 9)", [("/", "lawn care invoicing", 400), ("/", "recurring billing app", 250)])
    c.commit()
    c.close()
    site = proj / "site"
    (site / "pricing").mkdir(parents=True)
    (site / "pricing" / "index.html").write_text('<html><head><title>Pricing</title><meta name="description" content="Simple pricing for small crews who bill monthly."></head>'
                                                 "<body><h1>Billing for lawn care businesses that charge every month</h1></body></html>")
    cfg = json.loads((proj / "growth.json").read_text())
    cfg["site_dir"] = "site"
    (proj / "growth.json").write_text(json.dumps(cfg))


def test_draft_builds_profiles_from_local_files_and_calls_no_network(proj, tmp_path, monkeypatch):
    seed(proj)

    def no_net(*a, **k):
        raise AssertionError("growth icp draft must not open a network connection")
    monkeypatch.setattr(socket, "socket", no_net)
    monkeypatch.setattr(socket, "create_connection", no_net)
    f, n = icp.draft(proj, json.loads((proj / "growth.json").read_text()))
    assert f == proj / "ICP.md" and n == 2
    doc = icp.load(proj)
    assert icp.names(doc) == ["Small lawn crews", "Property managers"] and not any(p["confirmed"] for p in doc["profiles"])
    ev = dict(doc["profiles"][0]["evidence"])
    assert ev["BRAND.md names this buyer type: Small lawn crews: 2 to 10 staff, billing the same customers every month"] == "BRAND.md section 3"
    assert any("lawn care invoicing" in k and v.startswith("page-tracker/tracker.db") for k, v in ev.items())
    assert any("small crews" in k and v == "the built page /pricing/" for k, v in ev.items())
    assert ev["The site describes itself: Billing for lawn care crews."] == "docs/brand-scan.json"
    assert icp.status(proj)[0] == "fail"                               # a draft is never confirmed


def test_draft_never_overwrites_the_owners_profiles(proj, tmp_path):
    seed(proj)
    write(proj, GOOD)
    r = growth(tmp_path, "icp", "draft", cwd=proj)
    assert r.returncode == 0 and "docs/icp-draft.md" in r.stdout
    assert (proj / "ICP.md").read_text() == GOOD and (proj / "docs" / "icp-draft.md").is_file()
    growth(tmp_path, "icp", "draft", "--force", cwd=proj)
    assert (proj / "ICP.md.bak").read_text() == GOOD and "Small lawn crews" in (proj / "ICP.md").read_text()


def test_icp_confirm_only_prints_the_command_the_owner_runs(proj, tmp_path):
    write(proj, GOOD.replace("owner, 2026-12-10", "<fill in>"))
    assert growth(tmp_path, "icp", "confirm", "2", "--by", "the agent", cwd=proj).returncode != 0
    assert growth(tmp_path, "icp", "confirm", "2", "--by", "owner, 2099-01-01", cwd=proj).returncode != 0         # not a date that has come
    assert growth(tmp_path, "icp", "confirm", "2", "--by", "owner, 2026-13-45", cwd=proj).returncode != 0         # not a real date
    assert growth(tmp_path, "icp", "confirm", "9", cwd=proj).returncode != 0
    r = growth(tmp_path, "icp", "confirm", "Property managers", "--by", "owner, 2026-12-14", cwd=proj)
    assert r.returncode == 0 and "NOT confirmed yet" in r.stdout and "growth approve icp 2" in r.stdout
    assert icp.load(proj)["profiles"][1]["confirmed"] == "" and "owner, 2026-12-14" not in (proj / "ICP.md").read_text()
    assert icp.status(proj)[0] == "fail"                                                                         # an agent finishes nothing


def test_the_owner_approves_a_profile_in_a_terminal_and_an_agent_cannot(proj, tmp_path):
    from wizard_helpers import owner_approve
    write(proj, GOOD.replace("owner, 2026-12-10", "<fill in>"))
    r = growth(tmp_path, "approve", "icp", "1", cwd=proj)
    assert r.returncode != 0 and "own terminal" in (r.stdout + r.stderr) and icp.status(proj)[0] == "fail"
    rc, out = owner_approve(tmp_path, "icp", "Small lawn crews", cwd=proj)
    assert rc == 0 and "approved: A" in out and "Paper invoices and a spreadsheet" in out, out
    p = icp.load(proj)["profiles"][0]
    assert p["confirmed"].startswith("owner, ") and f"approval {p['approval_info']['id']}" in (proj / "ICP.md").read_text()   # the file shows it
    assert icp.status(proj)[0] == "warn" and "1 of 2" in icp.status(proj)[1]
    show = growth(tmp_path, "icp", "show", cwd=proj).stdout
    assert "1. Small lawn crews: confirmed (owner, " in show and "2. Property managers: NOT confirmed" in show
    rc, out = owner_approve(tmp_path, "icp", "9", cwd=proj)
    assert rc != 0 and "no profile '9'" in out


# ---- the money page names its profile ------------------------------------------------------------------------------------
def test_a_dossier_names_a_profile_never_a_not_a_fit_one():
    doc = icp.parse(GOOD)
    assert icp.served("## Q7\nProfile: Small lawn crews\n", doc) == ("Small lawn crews", "")
    assert icp.served("**Profile:** profile 2\n", doc) == ("Property managers", "")
    assert "names no customer profile" in icp.served("no line here", doc)[1]
    assert "not a fit" in icp.served("Profile: enterprise utilities", doc)[1]
    assert "not a profile in ICP.md" in icp.served("Profile: Dentists", doc)[1]


def test_a_profile_is_matched_before_a_not_a_fit_line_and_the_not_a_fit_line_whole():
    """A profile named "Small businesses" is not "listed as not a fit" because a not-a-fit line starts with the same words (#115)."""
    text = GOOD.replace("Small lawn crews", "Small businesses").replace("- Enterprise utilities: they need custom billing systems",
                                                                          "- Small businesses that bill once a year: too few invoices")
    doc = icp.parse(text)
    assert icp.served("Profile: Small businesses", doc) == ("Small businesses", "")
    assert icp.served("Profile: 1", doc) == ("Small businesses", "")
    assert icp.served("Profile: small businesses.", doc) == ("Small businesses", "")
    assert icp.served("Profile: Small businesses that bill once a year", doc)[1].endswith("lists as not a fit (do not target)")
    assert "not a fit" in icp.served("Profile: Small businesses that bill once a year: too few invoices", doc)[1]
    assert icp.served("Profile: Small businesses that bill monthly", doc)[0] == "Small businesses"       # a profile with more words still reaches it
    assert "not a profile in ICP.md" in icp.served("Profile: Small", doc)[1]          # a part of a not-fit line is not a match


def gate_line(project, html="<html><body><main><h1>x</h1></main></body></html>"):
    import datetime as dt
    from gatelib import CHECKS
    from gatelib.core import Ctx, run_check
    ctx = Ctx(project=project, path="/pricing/", key="pricing", ptype="money", cfg={}, html=html, status=200, docs=project / "docs", today=dt.date(2026, 12, 14))
    run_check(ctx, CHECKS["ev.icp-profile"])
    return ctx.lines[-1]


def test_the_gate_warns_when_the_dossier_names_no_profile_and_never_fails(proj):
    assert gate_line(proj).level == "WARN" and "no customer profiles yet" in gate_line(proj).what
    write(proj, GOOD)
    (proj / "research").mkdir(exist_ok=True)
    assert gate_line(proj).level == "SKIP"                              # no dossier: ev.dossier asks for it
    dossier = proj / "research" / "pricing-dossier-2026-12-14.md"
    dossier.write_text("# Dossier\n\n## Q7\nThe buyers.\n")
    assert gate_line(proj).level == "WARN" and "names no customer profile" in gate_line(proj).what
    dossier.write_text("# Dossier\n\nProfile: Enterprise utilities\n")
    assert gate_line(proj).level == "WARN" and "not a fit" in gate_line(proj).what
    dossier.write_text("# Dossier\n\nProfile: Small lawn crews\n")
    assert gate_line(proj).level == "OK"


def test_the_book_starts_every_money_page_from_the_profiles():
    for rel in ("book/playbooks/money-page.md", "book/prompts/brief-money-page-dossier.md", "book/playbooks/cluster-redesign.md", "book/01-flow.md"):
        text = (ROOT / rel).read_text()
        assert "ICP.md" in text and "Profile: <name>" in text or rel == "book/01-flow.md" and "| A2c | Customer profiles |" in text, rel
    assert "ICP.md" in (ROOT / "templates" / "project" / "BRAND.md").read_text()
