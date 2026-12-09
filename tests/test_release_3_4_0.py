"""3.4.0: deep research ends in a page draft with the brief; --playbook adds steps; error pages are not sources."""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "kit" / "tools"))
sys.path.insert(0, str(Path(__file__).parent))
import research  # noqa: E402
import update  # noqa: E402
import playbook_lines  # noqa: E402

PB = (ROOT / "book" / "playbooks" / "deep-research.md").read_text()


def test_release_3_4_0():
    assert (ROOT / "kit" / "VERSION").read_text().strip() == "3.4.0"
    text = (ROOT / "CHANGELOG.md").read_text()
    assert "## 3.4.0 - 2026-12-09" in text and "## Unreleased" not in text
    news = update.news_text(text, "3.3.0", upto="3.4.0")
    assert "Brief and draft together" in news and "adds the playbook's steps" in news and "error page" in news


def test_the_playbook_no_longer_stops_at_the_brief():
    assert "version: 0.3.0" in PB
    assert "owner says yes before any writing" not in PB and "before a word of the page is written.**" not in PB
    assert "Stage 9. The updated page draft" in PB and "publishing and any live" in PB.replace("\n", " ")
    for f in ("book/01-flow.md", "book/playbooks/README.md", "kit/skills/deep-research/SKILL.md"):
        assert "yes to the brief" not in (ROOT / f).read_text().replace("\n", " "), f


def test_the_playbook_lists_its_steps_in_a_marked_block():
    steps = playbook_lines.lines("deep-research")
    assert len(steps) == 10 and steps[0].startswith("1. Before you start") and "Stage 9" in steps[-1]


def test_tasks_add_with_a_playbook_copies_its_steps(tmp_path):
    from test_research_gate import confirm_both, project
    from wizard_helpers import growth
    folder, _ = project(tmp_path)
    confirm_both(tmp_path, folder)
    r = growth(tmp_path, "tasks", "add", "Research a page", "redo it", "--playbook", "deep-research", cwd=folder)
    assert r.returncode == 0, r.stderr + r.stdout
    tid = r.stdout.strip().splitlines()[-1]
    shown = growth(tmp_path, "tasks", "show", tid, cwd=folder).stdout
    assert "Before you start" in shown and "Stage 1." in shown and "Stage 9." in shown
    assert shown.count("[todo]") == 10


ERROR_RAW = "# Vendor help page\nSource: https://example.com/help\nRead: 2026-12-03 (page text, HTTP 404)\n\nPage not found.\n"


def test_an_error_page_is_not_a_source():
    assert "HTTP 404" in research.error_page_problem(ERROR_RAW, "help.md")
    assert research.error_page_problem("Read: 2026-12-03 (HTTP 503)\n", "x.md")
    assert research.error_page_problem("Read: 2026-12-03 (HTTP 200)\nbody\n") is None
    late = "\n".join(["header"] * 20) + "\nThe server answered HTTP 404 for it.\n"
    assert research.error_page_problem(late) is None                    # only the header lines count


def test_a_raw_file_that_was_an_error_page_fails_the_fact_and_the_folder_scan(tmp_path):
    raw = tmp_path / "research" / "raw"
    raw.mkdir(parents=True)
    (raw / "help.md").write_text(ERROR_RAW)
    (raw / "good.md").write_text("Source: https://example.com\nRead: 2026-12-03 (HTTP 200)\nPlans from $12.\n")
    fact = {"how_read": "raw", "raw_file": "research/raw/help.md", "quote": "Page not found."}
    assert "HTTP 404" in research.raw_problem(fact, tmp_path)
    assert "HTTP 404" in research.source_problem("research/raw/help.md", tmp_path)
    assert research.source_problem("research/raw/good.md", tmp_path) is None
    bad = research.raw_sources_problems(raw)
    assert len(bad) == 1 and "help.md" in bad[0]
    r = subprocess.run([sys.executable, str(ROOT / "kit" / "tools" / "research.py"), "sources", str(raw)], capture_output=True, text=True)
    assert r.returncode == 1 and "HTTP 404" in r.stdout
