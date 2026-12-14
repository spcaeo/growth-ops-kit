"""Upgrade and chat-mode fixes for the learned design and the customer profiles (#58, #115).

- A design.json from kit 3.2 to 3.6 (a map and nothing else) predates approvals: the gate keeps reading it, doctor A7c
  WARNs that the owner can sign it, and `growth approve design` accepts it. A map written by the 3.7 learn flow still needs
  the owner's signature.
- In chat mode, `growth approve icp|design --delegated` needs the owner's own words (--said), kept in the log line.
Example markup only (example.com). Temp HOME and temp projects; no network."""
import datetime as dt
import json
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
from fixtures import design_sites as S  # noqa: E402

import approvals  # noqa: E402
import new_project  # noqa: E402
import site_design  # noqa: E402
from gatelib import CHECKS  # noqa: E402
from gatelib.core import Ctx, run_check  # noqa: E402
from test_icp import GOOD  # noqa: E402

LEGACY = {"site_header": ".masthead", "site_footer": ".colophon", "main": ".content"}   # the Hugo map the old book advised


@pytest.fixture
def home(tmp_path, monkeypatch):
    h = tmp_path / "home"
    h.mkdir()
    monkeypatch.setenv("HOME", str(h))
    return h


def gate(proj, cid="layout.shared-frame"):
    ctx = Ctx(project=proj, path="/blog/best-mowing-height/", url="http://127.0.0.1:9/blog/best-mowing-height/", ptype="post",
              cfg=S.CFG, html=S.page("hugo"), status=200, docs=proj / "docs", today=dt.date(2026, 12, 14))
    run_check(ctx, CHECKS[cid])
    return ctx.lines[0].level, ctx


def make_project(tmp_path, design):
    proj = tmp_path / "p"
    (proj / "docs").mkdir(parents=True)
    (proj / "growth.json").write_text(json.dumps({"house_components": False}))
    (proj / "design.json").write_text(json.dumps(design))
    return proj


def test_a_legacy_design_json_is_still_read_by_the_gate(tmp_path, home):
    no_map = gate(make_project(tmp_path / "a", {}))[0]
    assert no_map == "FAIL"                                                    # the probe page needs the map
    proj = make_project(tmp_path / "b", {"map": LEGACY})                       # kit 3.2-3.6: only "map", no "learned"
    level, ctx = gate(proj)
    assert level == "OK" and "design_unapproved" not in ctx.cache and ctx.cache["design_legacy"] is True


def test_a_map_from_the_new_learn_flow_is_still_ignored_until_approved(tmp_path, home):
    for extra in ({"learned": {"on": "2026-12-14"}}, {"proposed": {"concepts": ["main"]}}):
        proj = make_project(tmp_path / next(iter(extra)), {"map": LEGACY, **extra})
        level, ctx = gate(proj)
        assert level == "FAIL" and "owner has not approved" in ctx.cache["design_unapproved"]
    proj = make_project(tmp_path / "f", {"map": LEGACY, "features": {"reveal_from": 3}})   # site names only come from the new flow
    assert "design_unapproved" in gate(proj)[1].cache
    proj = make_project(tmp_path / "g", {"map": LEGACY, "learned": {"on": "2026-12-14"}})
    S.approve_design(proj)
    assert gate(proj)[0] == "OK"


def test_a_legacy_file_edited_after_the_owner_signed_it_is_ignored_again(tmp_path, home):
    proj = make_project(tmp_path, {"map": LEGACY})
    S.approve_design(proj)
    assert gate(proj)[0] == "OK"
    (proj / "design.json").write_text(json.dumps({"map": {**LEGACY, "main": ".nope"}}))
    level, ctx = gate(proj)
    assert level == "FAIL" and "changed after the owner approved it" in ctx.cache["design_unapproved"]


def test_doctor_a7c_warns_on_a_legacy_design_json_and_does_not_block(tmp_path, home):
    proj = make_project(tmp_path, {"map": LEGACY})
    st, what = site_design.status(proj)
    assert st == "warn" and "design.json from an older kit" in what and "growth approve design" in what
    assert site_design.status(make_project(tmp_path / "n", {"map": LEGACY, "learned": {"on": "2026-12-14"}}))[0] == "todo"   # new flow: still open


def test_approve_design_accepts_a_legacy_file_and_shows_its_map(tmp_path, home, monkeypatch, capsys):
    from wizard_helpers import growth, owner_approve
    proj = make_project(tmp_path, {"map": LEGACY})
    r = growth(tmp_path, "approve", "design", cwd=proj)
    assert "nothing to approve yet" not in (r.stdout + r.stderr) and "own terminal" in (r.stdout + r.stderr)
    rc, out = owner_approve(tmp_path, "design", cwd=proj)
    assert rc == 0 and "approved: A" in out and "site_header: .masthead" in out and "main: .content" in out, out
    assert site_design.approval(proj)[0] == "ok"
    assert gate(proj)[0] == "OK"
    assert "nothing to approve yet" in _run_approve_msg(tmp_path / "e", home, monkeypatch, {"features": {}})   # an empty file is still nothing


def _run_approve_msg(tmp_path, home, monkeypatch, design):
    proj = make_project(tmp_path, design)
    monkeypatch.setenv("GROWTH_PROJECT", str(proj))
    monkeypatch.chdir(proj)
    monkeypatch.setattr(sys, "stdin", open(os.devnull))
    with pytest.raises(SystemExit) as e:
        approvals.main(["design"])
    return str(e.value)


# ---- chat mode needs the owner's words ---------------------------------------------------------------------------------
CHAT = {"mode": "chat", "delegated_to": "lead agent", "owner_words": "I answer in chat", "since": "2026-12-01"}


def chat_project(tmp_path):
    folder, _ = new_project.make(tmp_path / "c", "https://lawn.example", with_harness=False)
    cfg = json.loads((folder / "growth.json").read_text())
    cfg["approvals"] = CHAT
    (folder / "growth.json").write_text(json.dumps(cfg))
    (folder / "ICP.md").write_text(GOOD.replace("owner, 2026-12-10", "<fill in>"))
    (folder / "design.json").write_text(json.dumps({"map": LEGACY, "learned": {"on": "2026-12-14"}}))
    return folder


def approve(proj, monkeypatch, *args):
    monkeypatch.setenv("GROWTH_PROJECT", str(proj))
    monkeypatch.chdir(proj)
    monkeypatch.setattr(sys, "stdin", open(os.devnull))
    return approvals.main(list(args))


@pytest.mark.parametrize("what,ref", [("icp", "1"), ("design", None)])
def test_a_delegated_icp_or_design_approval_needs_the_owners_words(tmp_path, home, monkeypatch, what, ref):
    proj = chat_project(tmp_path)
    args = ["icp", "1"] if ref else ["design"]
    for bad in ([], ["--said", ""], ["--said", "yes"]):                         # none, empty, under 8 characters
        with pytest.raises(SystemExit, match='--said "<what the owner wrote>"'):
            approve(proj, monkeypatch, *args, "--delegated", *bad)
    assert not (proj / "docs" / "approvals.jsonl").exists()                     # nothing was recorded
    import icp
    assert icp.status(proj)[0] == "fail"                                        # A2c stays open
    assert approve(proj, monkeypatch, *args, "--delegated", "--said", "Yes, profile one is right") == 0
    e = json.loads((proj / "docs" / "approvals.jsonl").read_text().splitlines()[-1])
    assert e["kind"] == what and e["mode"] == "delegated" and e["said"] == "Yes, profile one is right"
    assert approvals.verify(proj / "docs")[1] == []                             # the words are inside the signed line
    e["said"] = "something else"
    lines = (proj / "docs" / "approvals.jsonl").read_text().splitlines()
    (proj / "docs" / "approvals.jsonl").write_text("\n".join([*lines[:-1], json.dumps(e)]) + "\n")
    assert approvals.verify(proj / "docs")[1]                                   # changing the words breaks the signature


def test_doctor_shows_the_words_for_a_chat_approval(tmp_path, home, monkeypatch):
    import icp
    proj = chat_project(tmp_path)
    approve(proj, monkeypatch, "icp", "1", "--delegated", "--said", "Yes, profile one is right")
    st, what = icp.status(proj)
    assert 'approved in chat, the owner\'s words: "Yes, profile one is right"' in what
    assert '(said in chat: "Yes, profile one is right")' in icp.load(proj)["profiles"][0]["confirmed"]
    approve(proj, monkeypatch, "design", "--delegated", "--said", "Yes, the map is right")
    site_design.record_calibration(proj, ["/a/"], "post", [], "2026-12-14")
    assert 'said in chat: "Yes, the map is right"' in site_design.status(proj)[1]


def test_terminal_approval_is_unchanged_and_has_no_said(tmp_path, home):
    from wizard_helpers import owner_approve
    proj = chat_project(tmp_path)
    rc, out = owner_approve(tmp_path, "icp", "1", cwd=proj)
    assert rc == 0
    e = json.loads((proj / "docs" / "approvals.jsonl").read_text().splitlines()[-1])
    assert "said" not in e and e.get("mode") != "delegated"


def test_other_delegated_kinds_do_not_need_said(tmp_path, home, monkeypatch):
    proj = tmp_path / "d"
    (proj / "docs").mkdir(parents=True)
    (proj / "growth.json").write_text(json.dumps({"name": "T", "approvals": {**CHAT, "mode": "", "delegate_local": True}}))
    (proj / "docs" / "tasks.json").write_text(json.dumps({"tasks": [], "questions": [
        {"id": "Q1", "question": "ok?", "task": None, "asked": "2026-11-18", "answer": None}]}))
    assert approve(proj, monkeypatch, "answer", "Q1", "yes", "--delegated") == 0
