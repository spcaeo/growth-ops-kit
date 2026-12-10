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
import config  # noqa: E402
import pytest  # noqa: E402

PB = (ROOT / "book" / "playbooks" / "deep-research.md").read_text()


def test_release_3_4_0():
    # VERSION moves on with later releases; 3.4.1 has its own test
    text = (ROOT / "CHANGELOG.md").read_text()
    assert "## 3.4.0 - 2026-12-09" in text and "## Unreleased" not in text
    news = update.news_text(text, "3.3.0", upto="3.4.0")
    assert "A page READY under 3.3.0 is READY under 3.4.0" not in text and "research record\ncheck now fails" in text
    # the exact lines `growth update` shows: each a whole headline, none cut off mid-sentence
    assert news.splitlines()[0] == "3.4.0 (2026-12-09)"
    assert [l.strip() for l in news.splitlines()[1:]] == [
        "- Deep research gives the brief and the page draft together",
        "- growth tasks add --playbook <name> now adds the playbook's steps to the task",
        "- An error page saved as a source is now flagged, not accepted",
        "- Playbook 0.3.0 carries the lessons learned in a second trial run",
    ], news
    assert "page's own place (or with its page id)" in text


def test_the_playbook_no_longer_stops_at_the_brief():
    assert "version: 0." in PB   # the playbook moves on with later releases; 3.5.0 has its own test
    assert "owner says yes before any writing" not in PB and "before a word of the page is written.**" not in PB
    assert "Stage 9. The updated page draft" in PB and "publishing and any live" in PB.replace("\n", " ")
    for f in ("book/01-flow.md", "book/playbooks/README.md", "kit/skills/deep-research/SKILL.md"):
        assert "yes to the brief" not in (ROOT / f).read_text().replace("\n", " "), f


def test_the_playbook_lists_its_steps_in_a_marked_block():
    steps = playbook_lines.lines("deep-research")
    assert len(steps) == 12 and steps[0].startswith("1. Before you start") and "Reader review" in steps[-1] and any("Stage 9" in s for s in steps)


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
    assert shown.count("[todo]") == 12


def _book(tmp_path, monkeypatch, name, text):
    (tmp_path / "playbooks").mkdir(exist_ok=True)
    (tmp_path / "playbooks" / f"{name}.md").write_text(text)
    # other tests reload `config`; patch the copy playbook_lines will import now, not the one this file saw
    monkeypatch.setattr(sys.modules.get("config", config), "BOOK", tmp_path)


def test_playbook_steps_with_no_marker_fall_back_to_the_numbered_lines(tmp_path, monkeypatch):
    _book(tmp_path, monkeypatch, "plain", "# P\n\n## Part 2. Steps\n\n1. **First** thing\n2. Second thing\n- a bullet\n\n---\n3. after\n")
    assert playbook_lines.lines("plain") == ["1. First thing", "2. Second thing"]


def test_playbook_steps_with_a_marker_that_is_not_closed_fall_back(tmp_path, monkeypatch):
    _book(tmp_path, monkeypatch, "open", "# P\n\n## Steps\n\n1. One\n2. Two\n\n<!-- growth-steps -->\n1. Marked only\n")
    assert playbook_lines.lines("open") == ["1. One", "2. Two", "1. Marked only"]


def test_a_missing_playbook_has_no_steps(tmp_path, monkeypatch):
    monkeypatch.setattr(sys.modules.get("config", config), "BOOK", tmp_path)
    assert playbook_lines.lines("nope") == []


ERROR_RAW = "# Vendor help page\nSource: https://example.com/help\nRead: 2026-12-03 (page text, HTTP 404)\n\nPage not found.\n"


def test_an_error_page_is_not_a_source():
    assert "HTTP 404" in research.error_page_problem(ERROR_RAW, "help.md")
    assert research.error_page_problem("Read: 2026-12-03 (HTTP 503)\n", "x.md")
    assert research.error_page_problem("Read: 2026-12-03 (HTTP 200)\nbody\n") is None
    late = "\n".join(["header"] * 20) + "\nThe server answered HTTP 404 for it.\n"
    assert research.error_page_problem(late) is None                    # only the header lines count


@pytest.mark.parametrize("header", [
    "Read: 2026-12-03, HTTP status 404", "Status code: 404", "Read: 2026-12-03 (status 404)", "HTTP code: 500",
    "HTTP 301 -> 404", "HTTP/1.1 503 Service Unavailable", "status: 500", "Status = 404",
])
def test_every_wording_of_an_error_header_is_caught(header):
    assert research.error_page_problem(f"Source: https://example.com/x\n{header}\n\nbody\n"), header


@pytest.mark.parametrize("header", [
    "Read: 2026-12-03 (HTTP 200)", "HTTP 301 -> 200", "HTTP 404 -> 200 after retry", "Source: https://example.com/docs/http/404",
    "Status code: 302", "HTTP 204", "Read: 2026-12-03 (page text)",
])
def test_good_headers_are_not_flagged(header):
    assert research.error_page_problem(f"# Title\nSource: https://example.com/x\n{header}\n\nbody\n") is None, header


def test_an_article_titled_about_errors_is_not_an_error_page():
    below = "Source: https://example.com/x\nRead: 2026-12-03 (HTTP 200)\n\n# HTTP 404 errors: what they mean\nA 404 means not found.\n"
    assert research.error_page_problem(below) is None
    assert research.error_page_problem("# HTTP 404 errors: what they mean\nSource: https://example.com/x\nRead: 2026-12-03 (HTTP 200)\n") is None
    assert research.error_page_problem("# HTTP 404 errors\nRead: 2026-12-03\n\nHTTP 404 again in the body\n") is None


def test_only_the_first_4_kb_of_a_saved_file_is_read(tmp_path):
    f = tmp_path / "big.md"
    f.write_bytes(b"Read: 2026-12-03 (HTTP 200)\n\n" + b"x" * 200_000 + b"\nHTTP 404\n")
    assert len(research._head(f)) == research.HEADER_BYTES
    assert research.raw_sources_problems(tmp_path) == []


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
