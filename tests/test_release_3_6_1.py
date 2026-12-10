"""3.6.1: every output names the kit version that made it. The Made with row (BRIEF.md, page-draft.md), the Kit line (reader map and
stage files), `growth research stamp-version`, the reader notes for an old or missing line, and the one line on other tools' reports.
No network."""
import datetime as dt
import json
import re
import sys
from pathlib import Path

import pytest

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


from test_release_3_5_0 import make as depth_folder  # noqa: E402  (a page folder that passes the depth checks)
from test_release_3_6_0 import HTML, Resp, _map, _seed_notes, opener_for  # noqa: E402
import research_depth as depth  # noqa: E402
import research_outline as ro  # noqa: E402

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
        "- growth research outline --save now prints the full path it wrote",
        '- The reader map says plainly how to mark a kept seed question, and "seeds 9, 12" counts as two',
        "- A notes file named in the stage 3 text is no longer counted as unread top pages",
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
        assert lines[0].startswith("# ") and lines[1] == "" and lines[2] == kv.stage_line() and lines[3] == ""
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
        squash = lambda t: re.sub(r"\n{2,}", "\n\n", t).strip("\n")        # the Kit line brings one blank line of its own
        assert squash("\n".join(rest)) == squash(text)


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
    assert out.splitlines()[0] == "# Reader map" and out.splitlines()[1] == "" and out.splitlines()[2] == kv.stage_line() and "@@KIT@@" not in out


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


# ---- 3.6.1 reader-check and outline fixes (real runs) ---------------------------------------------------------------------
def test_outline_save_prints_the_full_path_and_a_relative_save_is_taken_from_the_page_folder(tmp_path, monkeypatch):
    page, elsewhere = tmp_path / "page", tmp_path / "root"
    page.mkdir()
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)
    to = ro.save_folder("research/raw", str(page))
    assert to == str((page / "research" / "raw").resolve())
    out = ro.outline_url("https://example.com/rival", save=to, opener=opener_for(Resp(HTML)), today=dt.date(2026, 12, 10))
    line = next(l for l in out.splitlines() if l.startswith("saved: "))
    assert Path(line[len("saved: "):]).is_absolute() and Path(line[len("saved: "):]).parent == (page / "research" / "raw").resolve()
    assert list(elsewhere.iterdir()) == []                                      # nothing landed where the command ran
    assert ro.save_folder("") is None and ro.save_folder("x/y", "") == str((elsewhere / "x" / "y").resolve())
    assert ro.save_folder("/abs/raw", str(page)) == str(Path("/abs/raw").resolve())


def test_outline_cli_with_page_saves_in_the_page_folder(tmp_path, monkeypatch, capsys):
    page, elsewhere = tmp_path / "page", tmp_path / "root"
    page.mkdir()
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)
    monkeypatch.setattr(ro, "fetch", lambda url, op=None: (200, url, "text/html", HTML))
    assert research.main(["outline", "https://example.com/rival", "--save", "research/raw", "--page", str(page)]) == 0
    assert len(list((page / "research" / "raw").glob("*.md"))) == 1 and list(elsewhere.iterdir()) == []
    assert str(page.resolve()) in capsys.readouterr().out
    assert research.main(["outline", "https://example.com/rival", "--save", "raw", "--page", str(tmp_path / "typo")]) == 2
    assert not (tmp_path / "typo").exists()


def test_the_template_says_how_to_mark_a_kept_seed(capsys):
    research.main(["reader", "--template"])
    out = capsys.readouterr().out
    assert "(seed 3)" in out and 'write "seed N"' in out and "seeds 9, 12" in out


def test_the_seed_note_says_where_to_write_the_mark(tmp_path):
    note = _seed_notes(tmp_path, _map())[0]
    assert "question cell" in note and "(seed 1)" in note


def test_several_seeds_in_one_mention_count_each(tmp_path):
    seeds = depth.shape_questions("use-case-page")
    for text in ("seeds 1, 2", "seed 1, seed 2", "seeds 1 and 2", "seeds 1/2"):
        assert depth.seed_numbers(text) == {1, 2}, text
    assert depth.seed_numbers("seed 3 has 12 words") == {3}
    rows = ["| Q1 | worded alone? (seeds 1, 2) | early | research/raw/forum-1.md | proven | 1 |",
            "| Q2 | other worded alone? (seed 3 and 4) | early | research/raw/forum-1.md | likely | 2 |"]
    dropped = "\n## Dropped seed questions\n- seeds 5 and 6: no reader asks them\n- Q7, Q8 dropped: not our product\n"
    notes = _seed_notes(tmp_path, _map(rows=rows, dropped=dropped))
    left = [n for n in notes if any(f"question {i} " in n for i in range(1, 9))]
    assert left == [], left
    assert len(notes) == max(0, len(seeds) - 8)


def test_a_notes_file_named_in_stage_3_text_is_not_counted_as_unread_pages(tmp_path):
    f = depth_folder(tmp_path, _map())
    raw = f / "research" / "raw"
    (raw / "all-top-pages-notes.md").write_text("Notes on the top pages\n\n## 1. First rival\nshort\n## 2. Second rival\nshort\n## 3. Third\nshort\n")
    stage3 = f / "research" / "stage-3-top.md"
    base = stage3.read_text()
    code, clean = research.reader_check(f)
    stage3.write_text(base + "\nMy own notes on all of them are in raw/all-top-pages-notes.md (outlines only).\n")
    code2, text = research.reader_check(f)
    pick = lambda t: [l for l in t.splitlines() if l.startswith("depth:")]
    assert pick(text) == pick(clean) and "problem:" not in "".join(l for l in text.splitlines() if "top pages" in l)
    assert any("all-top-pages-notes.md" in l and "not linked" in l for l in text.splitlines() if l.startswith("note:"))
    stage3.write_text(base + "\n| 4 | Notes | raw/all-top-pages-notes.md |\n")           # in a table row it IS linked, as before
    assert pick(research.reader_check(f)[1]) != pick(clean)


def test_a_single_page_named_only_in_text_still_counts(tmp_path):
    f = depth_folder(tmp_path, _map())
    (f / "research" / "raw" / "top-extra.md").write_text("Source: https://example.com/extra\nRead date: 2026-12-10\nHTTP status: 200\n\n" + "word " * 400)
    stage3 = f / "research" / "stage-3-top.md"
    before = [l for l in research.reader_check(f)[1].splitlines() if l.startswith("depth:")]
    stage3.write_text(stage3.read_text() + "\nAlso read: raw/top-extra.md\n")
    after = [l for l in research.reader_check(f)[1].splitlines() if l.startswith("depth:")]
    assert before != after


# ---- 3.6.1 review fixes --------------------------------------------------------------------------------------------------
import research_saved  # noqa: E402,F401
from test_release_3_6_0_real_cases import HDR, QUOTES, raw_file, stage3, top  # noqa: E402

PAGE_HDR = "Source: https://e.test/p{i}\nHTTP status: 200\n"


def pages(tmp, n=2, words=400):
    return [raw_file(tmp, f"2026-12-10-top-{i}.md", "word " * words, PAGE_HDR.format(i=i)) for i in range(n)]


def combined_notes(tmp, name="2026-12-10-all-notes.md", n=3):
    body = "".join(f"## {i}. Rival {i}\n" + "outline text " * 20 + "\n" for i in range(1, n + 1))
    return raw_file(tmp, name, body, "Source: the top results read on 2026-12-10\n")


def test_a_notes_file_named_in_a_sentence_then_linked_in_the_table_still_counts(tmp_path):      # case A: same result as 3.6.0
    names = pages(tmp_path, 1)
    notes = combined_notes(tmp_path)
    stage3(tmp_path, f"# Stage 3\n\nAll the outlines are in {notes}.\n\n| # | Page | File |\n|---|---|---|\n| 1 | A | {names[0]} |\n| 2 | B | {notes} |\n")
    full, total, probs, _ = top(tmp_path)
    assert (full, total) == (1, 2) and not probs                                # the very result 3.6.0 gave for this folder
    linked = depth.linked_raw(tmp_path, depth.stage_files(tmp_path, 3), drop_serp=True, keep_shells=True, plain_text_ok=False)
    assert "2026-12-10-all-notes.md" in [p.name for p, _ in linked]               # linked in the table later: it is not dropped for the sentence


def test_only_the_search_digest_linked_is_not_a_link_to_the_pages(tmp_path):                  # case B
    digest = raw_file(tmp_path, "2026-12-10-google-us-serp.md", "result " * 80, "Source: https://www.google.com/search?q=x\nHTTP status: 200\n")
    notes = combined_notes(tmp_path)
    stage3(tmp_path, f"# Stage 3\n\n| # | Page | File |\n|---|---|---|\n| 1 | Results | {digest} |\n\nThe pages are in {notes}.\n")
    full, total, probs, _ = top(tmp_path)
    assert (full, total) == (0, 1) and probs and "thin" in probs[0] and not any("links no saved raw page" in p for p in probs)     # as 3.6.0


def test_markdown_links_without_a_table_keep_the_combined_file_named_in_a_sentence(tmp_path):    # case C
    names = pages(tmp_path, 2)
    notes = combined_notes(tmp_path, n=2)
    stage3(tmp_path, f"# Stage 3\n\n- [A]({names[0]})\n- [B]({names[1]})\n\nThe other two are in {notes}.\n")
    full, total, probs, _ = top(tmp_path)
    assert (full, total) == (2, 3) and not probs                                # as 3.6.0: the combined file's pages still count


def test_a_notes_file_only_in_a_sentence_is_ignored_when_the_table_links_the_pages(tmp_path):
    names = pages(tmp_path, 3)
    notes = combined_notes(tmp_path)
    rows = "".join(f"| {i + 1} | P | {n} |\n" for i, n in enumerate(names))
    stage3(tmp_path, f"# Stage 3\n\n| # | Page | File |\n|---|---|---|\n{rows}\nMy notes: {notes}\n")
    out: list = []
    import research_depth
    research_depth.linked_raw(tmp_path, research_depth.stage_files(tmp_path, 3), left_out=out, plain_text_ok=False)
    assert top(tmp_path)[:2] == (3, 3) and [p.name for p, _ in out] == ["2026-12-10-all-notes.md"]


@pytest.mark.parametrize("text,seeds", [("seed 3, 10DLC", {3}), ("seed 5, 40 messages", {5}), ("seed 3 - 1 week in", {3}), ("(seeds 9, 12)", {9, 12}),
                                         ("seeds 9, 12: why", {9, 12}), ("seeds 9 to 12", {9, 10, 11, 12}), ("seed 2, seed 4 and 6", {2, 4, 6}), ("seed 3.5", set())])
def test_a_plain_number_after_a_seed_is_not_another_seed(text, seeds):
    assert depth.seed_numbers(text) == seeds


def test_page_without_save_is_refused_and_a_save_outside_the_page_is_noted(tmp_path, monkeypatch, capsys):
    page = tmp_path / "page"
    (page / "research").mkdir(parents=True)
    with pytest.raises(SystemExit) as e:
        research.main(["outline", "https://example.com/rival", "--page", str(page)])
    assert "give --save too" in str(e.value)
    monkeypatch.setattr(ro, "fetch", lambda url, op=None: (200, url, "text/html", HTML))
    research.main(["outline", "https://example.com/rival", "--save", "research/raw", "--page", str(page)])
    assert "note:" not in capsys.readouterr().err
    research.main(["outline", "https://example.com/rival", "--save", str(page).lstrip("/") + "/research/raw", "--page", str(page)])
    assert "outside" in capsys.readouterr().err


def test_a_status_line_pushed_down_by_the_kit_line_is_still_read(tmp_path):
    f = tmp_path / "stage-5-people.md"
    f.write_text("# Stage 5\n" + "intro line\n" * 13 + "Status: done\n")
    assert research.stage5_status(f) == "done"
    f.write_text(kv._stamp_header(f.read_text())[0])
    assert research.stage5_status(f) == "done"
