"""3.6.1: every output names the kit version that made it. The Made with row (BRIEF.md, page-draft.md), the Kit line (reader map and
stage files), `growth research stamp-version`, the reader notes for an old or missing line, and the one line on other tools' reports.
No network."""
import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "kit" / "tools"))
import kit_version as kv  # noqa: E402
import research  # noqa: E402
import review  # noqa: E402
import update  # noqa: E402

DAY = dt.date(2026, 12, 10)
BRIEF = """# Brief: fleet tracking

## Page to make

| What | Answer |
|---|---|
| Page type | guide |
| Core search | **fleet tracking guide** |

## Reader and stage
text
"""
DRAFT = """## Page details

| What | Answer |
|---|---|
| Title (H1) | Fleet tracking guide |
| Meta description | A short guide to fleet tracking. |

This table is not part of the page.

---

# Fleet tracking guide

Fleet tracking guide for small fleets.
"""


def make(tmp_path, brief=BRIEF, draft=DRAFT):
    (tmp_path / "research").mkdir()
    (tmp_path / "BRIEF.md").write_text(brief)
    (tmp_path / "page-draft.md").write_text(draft)
    (tmp_path / "research" / "reader-map.md").write_text("# Reader map\n\nShape: guide\n")
    (tmp_path / "research" / "stage-5-people.md").write_text("# Stage 5\n\nStatus: done\n\n| a |\n")
    return tmp_path


def now():
    return kv.kit_version()


# ---- the release ---------------------------------------------------------------------------------------------------------
def test_release_3_6_1():
    assert tuple(int(x) for x in (ROOT / "kit" / "VERSION").read_text().split()[0].split(".")) >= (3, 6, 1)      # numbers, not text
    text = (ROOT / "CHANGELOG.md").read_text()
    assert "## 3.6.1 - 2026-12-10" in text
    news = update.news_text(text, "3.6.0", upto="3.6.1")
    assert news.splitlines()[0] == "3.6.1 (2026-12-10)"
    assert [l.strip() for l in news.splitlines()[1:]] == [
        "- Every brief and page draft now says which kit version made it",
        "- growth research stamp-version <page folder> writes or updates those lines in one step",
        "- growth research reader says when a page was made with an older kit",
        "- Reports, audits and plans the kit writes now start with one Made with Growth Ops Kit line",
    ], news


# ---- the lines -----------------------------------------------------------------------------------------------------------
def test_the_lines_use_the_installed_versions():
    pb = kv.playbook_version()
    assert pb == "0.5.0" or kv.as_tuple(pb) >= (0, 5, 0)
    assert kv.row_value(DAY) == f"Growth Ops Kit {now()}, deep-research playbook {pb}, 10 Dec 2026"
    assert kv.stage_line() == f"Kit: {now()} (deep-research {pb})"
    assert kv.made_with("brand-scan", DAY) == f"Made with Growth Ops Kit {now()} (growth brand-scan), 10 Dec 2026"


def test_versions_compare_as_numbers():
    assert kv.older("3.6.0", "3.6.1") and kv.older("3.6.1", "3.10.0") and not kv.older("3.10.0", "3.6.1") and not kv.older("3.6.1", "3.6.1")


# ---- stamp-version -------------------------------------------------------------------------------------------------------
def test_stamp_writes_the_rows_and_lines(tmp_path):
    f = make(tmp_path)
    research.main(["stamp-version", str(f)])
    row = f"| Made with | {kv.row_value(dt.date.today())} |"
    brief, draft = (f / "BRIEF.md").read_text(), (f / "page-draft.md").read_text()
    assert row in brief and row in draft
    assert brief.index(row) < brief.index("## Reader and stage") and draft.index(row) < draft.index("This table is not part")   # inside the table
    assert brief.splitlines()[brief.splitlines().index(row) - 1].startswith("| Core search")                                    # the last row
    for name in ("reader-map.md", "stage-5-people.md"):
        lines = (f / "research" / name).read_text().splitlines()
        assert lines[0].startswith("# ") and lines[1] == kv.stage_line()
    assert (f / "research" / "stage-5-people.md").read_text().count("Status: done") == 1


def test_stamp_changes_nothing_else_and_is_idempotent(tmp_path, capsys):
    f = make(tmp_path)
    before = {p.name: p.read_text() for p in (f / "BRIEF.md", f / "page-draft.md", f / "research" / "stage-5-people.md")}
    research.main(["stamp-version", str(f)])
    once = {p.name: p.read_text() for p in before_paths(f)}
    research.main(["stamp-version", str(f)])
    assert {p.name: p.read_text() for p in before_paths(f)} == once
    assert "Made with row same" in capsys.readouterr().out
    for name, text in before.items():                                           # removing the new lines gives the original files
        got = once[name].splitlines()
        rest = [l for l in got if not l.startswith(("| Made with |", "Kit: "))]
        assert "\n".join(rest) == text.rstrip("\n")


def before_paths(f):
    return [f / "BRIEF.md", f / "page-draft.md", f / "research" / "stage-5-people.md", f / "research" / "reader-map.md"]


def test_older_pins_are_replaced_with_comments_kept(tmp_path):
    brief = BRIEF.replace("| Core search | **fleet tracking guide** |\n", "| Core search | **fleet tracking guide** |\n| Made with | Growth Ops Kit 3.5.0, deep-research playbook 0.4.0, 1 Nov 2026 |\n")
    f = make(tmp_path, brief=brief)
    (f / "research" / "stage-3-top.md").write_text("# Stage 3\nKit: 3.5.0 (deep-research 0.4.0)\n\nStatus: done\n")
    research.main(["stamp-version", str(f)])
    text = (f / "BRIEF.md").read_text()
    assert text.count("| Made with |") == 1 and "3.5.0" not in text and f"Growth Ops Kit {now()}," in text
    assert "## Reader and stage" in text
    stage = (f / "research" / "stage-3-top.md").read_text()
    assert stage.count("Kit:") == 1 and "3.5.0" not in stage and "Status: done" in stage


def test_stamp_says_when_there_is_no_table(tmp_path, capsys):
    f = make(tmp_path, brief="# Brief\n\nno table here\n")
    research.main(["stamp-version", str(f)])
    assert (f / "BRIEF.md").read_text() == "# Brief\n\nno table here\n"
    assert "no 'Page to make' table" in capsys.readouterr().out


# ---- the reader check ----------------------------------------------------------------------------------------------------
def notes_of(folder):
    code, text = research.reader_check(folder)
    return [l for l in text.splitlines() if "Made with" in l], text


def test_reader_notes_a_missing_made_with_line_and_never_a_problem(tmp_path):
    f = make(tmp_path)
    got, text = notes_of(f)
    assert any(l.startswith("note: no Made with line in BRIEF.md") for l in got) and any("in page-draft.md" in l for l in got)
    assert not any(l.startswith("problem:") and "Made with" in l for l in text.splitlines())


def test_reader_notes_an_older_kit_and_stays_quiet_on_a_current_one(tmp_path):
    brief = BRIEF.replace("| Core search | **fleet tracking guide** |\n", "| Core search | **fleet tracking guide** |\n| Made with | Growth Ops Kit 3.5.0, deep-research playbook 0.4.0, 1 Nov 2026 |\n")
    f = make(tmp_path, brief=brief)
    got, text = notes_of(f)
    old = [l for l in got if "BRIEF.md" in l]
    assert old and f"made with kit 3.5.0, installed kit is {now()}" in old[0] and "run the new checks and update the Made with line" in old[0]
    assert old[0].startswith("note:") and not any(l.startswith("problem:") and "Made with" in l for l in text.splitlines())
    research.main(["stamp-version", str(f)])
    assert notes_of(f)[0] == []


def test_a_newer_kit_than_installed_gives_no_note(tmp_path):
    f = make(tmp_path)
    for n in ("BRIEF.md", "page-draft.md"):
        t = (f / n).read_text()
        (f / n).write_text(t.replace("Core search | **fleet tracking guide** |", "Core search | **fleet tracking guide** |\n| Made with | Growth Ops Kit 99.0.0, x, 1 Jan 2030 |") if n == "BRIEF.md"
                           else t.replace("| Meta description | A short guide to fleet tracking. |", "| Meta description | A short guide to fleet tracking. |\n| Made with | Growth Ops Kit 99.0.0, x, 1 Jan 2030 |"))
    assert notes_of(f)[0] == []


def test_the_made_with_row_does_not_disturb_the_core_search_checks(tmp_path):
    f = make(tmp_path)
    research.main(["stamp-version", str(f)])
    import research_depth as depth
    assert depth.core_search((f / "BRIEF.md").read_text()) == "fleet tracking guide"
    d = depth.draft_details((f / "page-draft.md").read_text())
    assert d["title"] == "Fleet tracking guide" and d["meta"].startswith("A short guide")


def test_the_reader_template_shows_the_kit_line(capsys):
    research.main(["reader", "--template"])
    out = capsys.readouterr().out
    assert out.splitlines()[0] == "# Reader map" and out.splitlines()[1] == kv.stage_line() and "@@KIT@@" not in out


# ---- other tools ---------------------------------------------------------------------------------------------------------
def test_stamp_md_puts_one_line_under_the_heading_and_replaces_an_old_one():
    text = "# Report\n\nbody\n"
    once = kv.stamp_md(text, "inventory", DAY)
    assert once.splitlines()[:4] == ["# Report", "", kv.made_with("inventory", DAY), ""] and once.endswith("body\n")
    older = once.replace(f"Growth Ops Kit {now()}", "Growth Ops Kit 3.0.0")
    twice = kv.stamp_md(older, "inventory", DAY)
    assert twice == once and twice.count("Made with Growth Ops Kit") == 1
    assert kv.stamp_md("no heading\n", "x", DAY).startswith("Made with Growth Ops Kit")


def test_stamp_json_keeps_the_shape():
    out = kv.stamp_json({"a": 1, "kit_version": "old"}, "x")
    assert list(out) == ["kit_version", "a"] and out["kit_version"] == now() and json.loads(json.dumps(out)) == out
    assert kv.stamp_json([1, 2], "x") == [1, 2]


def test_the_review_file_and_the_plan_start_with_the_line():
    out = kv.stamp_md(review.template("k", "r", "b", "2026-12-10"), "review", DAY)
    assert out.splitlines()[0].startswith("# Independent review") and out.splitlines()[2].startswith("Made with Growth Ops Kit")


def test_brand_scan_markdown_gets_the_line():
    src = (ROOT / "kit" / "tools" / "brand_scan.py").read_text()
    assert 'kit_version.stamp_md(render_md(result), "brand-scan")' in src and 'kit_version.stamp_json(result, "brand-scan")' in src


def test_every_tool_that_writes_a_report_stamps_it():
    """A tool that writes a file a person reads must name the kit: this lists the tools and fails when a stamp is removed."""
    must = {"brand_scan": 'stamp_md(render_md(result)', "inventory": "stamp_md(", "journal": "stamp_md(", "link_graph": "stamp_md(build_report",
            "page_snapshot": 'stamp_md(', "tech_seo_check": 'made_with("tech-seo-check")', "gate": 'made_with("gate")', "brief": "stamp_md(",
            "review": "stamp_md(", "research": 'made_with("research plan")', "preflight": "made_with('preflight')", "owner_journal": "made_with(\"owner-journal\")"}
    for tool, needle in must.items():
        assert needle in (ROOT / "kit" / "tools" / f"{tool}.py").read_text(), f"{tool} no longer stamps its output with the kit version"
    assert "_kit_version()" in (ROOT / "kit" / "page-tracker" / "ai_summary.py").read_text()
