"""A done step needs its proof in every project; only a project's own growth.json date may grandfather older steps (audit M4)."""
import json
from pathlib import Path

from gatelib.core import CHECKS, Ctx, run_check


def run(tmp_path, at, **cfg):
    (tmp_path / "docs").mkdir()
    steps = [{"n": i, "what": f"Step {i}.", "status": "done", "at": at, "output": "proof" if i > 1 else None} for i in range(1, 7)]
    task = {"id": "T1", "title": "Update post: /blog/a", "status": "doing", "steps": steps}
    (tmp_path / "docs" / "tasks.json").write_text(json.dumps({"tasks": [task]}))
    ctx = Ctx(project=Path(tmp_path), path="/blog/a", ptype="post", docs=tmp_path / "docs", cfg=cfg)
    run_check(ctx, CHECKS["ev.task-steps"])
    return ctx.lines[0]


def test_an_old_done_step_with_no_proof_fails_when_the_project_sets_no_date(tmp_path):
    line = run(tmp_path, "2026-01-05 09:00 EST")
    assert line.level == "FAIL" and "step 1 done with no proof" in line.what


def test_the_project_may_grandfather_steps_before_its_own_date(tmp_path):
    assert run(tmp_path, "2026-01-05 09:00 EST", proof_required_since="2026-03-01").level == "OK"


def test_steps_on_or_after_the_project_date_still_need_proof(tmp_path):
    assert run(tmp_path, "2026-03-01 09:00 EST", proof_required_since="2026-03-01").level == "FAIL"


def test_steps_with_other_labels_are_ordered_by_one_rule_not_by_list_position(tmp_path):
    # #105: "Plan." sat at list position 7 and sorted as 7, while "Step 2." sorted as 2, so a done "Plan." looked later than two todo steps
    (tmp_path / "docs").mkdir()
    labels = ["Before 1. Re-read sources", "Step 0a. Research record", "Step 0b. growth preflight", "Step 1. Worktree",
              "Step 1a. Brief", "Checks.", "Plan.", "Step 2. Edit", "Step 3. No removed section"]
    state = ["done"] * 7 + ["todo", "todo"]
    steps = [{"n": i, "what": w, "status": s, "at": "2026-01-05 09:00 EST", "output": "proof"} for i, (w, s) in enumerate(zip(labels, state), 1)]
    task = {"id": "T1", "title": "Update post: /blog/a", "status": "doing", "steps": steps}
    (tmp_path / "docs" / "tasks.json").write_text(json.dumps({"tasks": [task]}))
    ctx = Ctx(project=Path(tmp_path), path="/blog/a", ptype="post", docs=tmp_path / "docs", cfg={"proof_required_since": "2026-03-01"})
    run_check(ctx, CHECKS["ev.task-steps"])
    assert ctx.lines[0].level == "OK", ctx.lines[0].what                      # Plan. follows Step 1a; nothing before it is open
    steps[3]["status"] = "todo"                                                # a real skip: Step 1 still todo while later steps are done
    (tmp_path / "docs" / "tasks.json").write_text(json.dumps({"tasks": [task]}))
    ctx = Ctx(project=Path(tmp_path), path="/blog/a", ptype="post", docs=tmp_path / "docs", cfg={"proof_required_since": "2026-03-01"})
    run_check(ctx, CHECKS["ev.task-steps"])
    assert ctx.lines[0].level == "FAIL" and "step 4 still todo" in ctx.lines[0].what


def test_order_steps_orders_by_label_and_keeps_an_unlabelled_step_after_the_labelled_one_before_it():
    from gatelib.c_evidence import order_steps
    steps = [{"n": 1, "what": "Step 1. a"}, {"n": 2, "what": "Plan."}, {"n": 3, "what": "Step 2. b"}, {"n": 4, "what": "Step 1a. late"}]
    assert [s["n"] for s in order_steps(steps)] == [1, 2, 4, 3]
