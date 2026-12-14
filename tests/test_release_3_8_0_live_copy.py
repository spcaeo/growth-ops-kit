"""3.8.0: the live page is never one of the team's own drafts. A folder's research/old-version/ often holds earlier drafts and notes; reading the
largest of them as "the live page" reported sections of an old draft (such as 'Page details') as cut from the live page. Everything here is invented."""
import json
from pathlib import Path

import pytest

import research
import research_growth as growth

ADDR = "https://example.test/blog/message-rules/"
LIVE = "\n".join(f"## Live section {i}\n\n" + "A sentence about the live page that people read. " * 30 for i in range(1, 4))
DRAFT_WITH_DETAILS = ("## Page details\n\nFor whoever builds the page. This table is not part of the page.\n\n| Detail | Value |\n|---|---|\n| Title (H1) | Message Rules |\n"
                      "| Made with | Growth Ops Kit 3.8.0, deep-research playbook 0.6.0, 14 Dec 2026 |\n\n---\n\n# Message Rules\n\n" + "## Old draft section\n\n" + "Old draft words here. " * 400)
DRAFT = ("## Page details\n\n| Detail | Value |\n|---|---|\n| Address (URL) | " + ADDR + " |\n| Title (H1) | Message Rules |\n"
         "| Made with | Growth Ops Kit 3.8.0, deep-research playbook 0.6.0, 14 Dec 2026 |\n\n---\n\n# Message Rules\n\n" +
         "\n".join(f"## Live section {i}\n\n" + "A sentence about the live page that people read. " * 30 for i in range(1, 4)))


def make(tmp_path, files: dict):
    f = tmp_path / "pages" / "page"
    (f / "research" / "old-version").mkdir(parents=True)
    (f / "page-draft.md").write_text(DRAFT)
    for name, text in files.items():
        (f / "research" / "old-version" / name).write_text(text)
    return f


def test_a_larger_old_draft_is_not_the_live_page(tmp_path):
    f = make(tmp_path, {"page-draft-before-fresh-eye.md": DRAFT_WITH_DETAILS, "live-2026-12-03.md": LIVE})
    where, text = growth.live_copy(f)
    assert where == "research/old-version/live-2026-12-03.md" and "Old draft section" not in text


@pytest.mark.parametrize("name,body", [("page-draft-before-fresh-eye.md", "# Old\n\n" + "words " * 50), ("my-draft.md", "# Old\n\n" + "words " * 50),
                                       ("older.md", DRAFT_WITH_DETAILS), ("older2.md", "| Made with | Growth Ops Kit 3.6.1 | x |\n\n" + "words " * 50),
                                       ("older3.md", "| Brief | [BRIEF.md](BRIEF.md) (the plan) |\n\n" + "words " * 50)])
def test_a_kit_draft_alone_is_no_live_copy(tmp_path, name, body):
    assert growth.live_copy(make(tmp_path, {name: body})) is None


def test_review_notes_and_ledgers_are_not_the_live_page(tmp_path):
    f = make(tmp_path, {"F001_review-notes.md": "# Review notes\n\n" + "words " * 90, "F001_what-changed.md": "# What changed\n\n" + "words " * 90,
                        "F001_numbers-ledger.json": json.dumps([{"text": "x"}] * 100)})
    assert growth.live_copy(f) is None


def test_a_source_header_wins_over_a_bigger_unmarked_file(tmp_path):
    f = make(tmp_path, {"export.md": f"Source: {ADDR}\nRead date: 2026-12-03\n\n" + LIVE, "bigger.md": "# Something else\n\n" + "other words " * 90,
                        "page-draft-before-fresh-eye.md": DRAFT_WITH_DETAILS})
    where, text = growth.live_copy(f)
    assert where == "research/old-version/export.md" and "Live section 1" in text


def test_a_source_header_or_a_live_name_wins_over_a_front_matter_url_only_match(tmp_path):
    old_draft = f"---\ntitle: Message Rules\nslug: message-rules\nurl: {ADDR}\nauthor: A Writer\n---\n\n" + LIVE + "\nMore words in our old draft. " * 80
    f = make(tmp_path / "a", {"F001_old.md": old_draft, "read.md": f"Source: {ADDR}\n\n" + LIVE})
    assert growth.live_copy(f)[0] == "research/old-version/read.md"
    f = make(tmp_path / "b", {"F001_old.md": old_draft, "live-2026-12-03.md": LIVE})
    assert growth.live_copy(f)[0] == "research/old-version/live-2026-12-03.md"


def test_a_front_matter_url_alone_is_a_guess_and_the_growth_line_says_so(tmp_path):
    f = make(tmp_path, {"F001_old.md": f"---\ntitle: Message Rules\nurl: {ADDR}\n---\n\n" + LIVE})
    where, text = growth.live_copy(f)
    assert where == "research/old-version/F001_old.md (guessed from front matter url)" and "Live section 1" in text
    line = growth.depth_kept_report(f)[3]
    assert line.startswith("growth: live copy (guessed from front matter url: research/old-version/F001_old.md; save the real live page with a Source: line to be sure) ")


def test_the_archive_copy_comes_before_a_front_matter_guess(tmp_path, monkeypatch):
    f = make(tmp_path, {"F001_old.md": f"---\nurl: {ADDR}\n---\n\n" + LIVE})
    monkeypatch.setattr(growth, "_archived", lambda folder, address="": ("archive/pages/x/2026-12-01-before/page.html", "## Archived\n\ntext"))
    assert growth.live_copy(f)[0] == "archive/pages/x/2026-12-01-before/page.html"


def test_a_source_line_after_the_front_matter_is_a_header_not_a_guess(tmp_path):
    f = make(tmp_path, {"read.md": f"---\ntitle: x\n---\nSource: {ADDR}\n\n" + LIVE})
    assert growth.live_copy(f)[0] == "research/old-version/read.md"


def test_a_source_header_matches_with_or_without_www_scheme_and_trailing_slash(tmp_path):
    f = make(tmp_path, {"read.md": "Source: http://www.example.test/blog/message-rules\nRead date: 2026-12-03\n\n" + LIVE, "bigger.md": "# Other\n\n" + "other words " * 900})
    assert growth.live_copy(f)[0] == "research/old-version/read.md"


def test_a_source_header_of_another_address_is_not_the_live_page(tmp_path):
    f = make(tmp_path, {"rival.md": "Source: https://rival.test/blog/message-rules/\n\n" + LIVE, "also.md": "# A\n\n" + "words " * 100})
    assert growth.live_copy(f) is None                            # two unmarked files and neither is the page: no live copy


def test_one_unmarked_page_file_is_still_used_with_a_hint_but_two_are_not(tmp_path):
    f = make(tmp_path, {"page.md": LIVE})
    where, text = growth.live_copy(f)
    assert where.startswith("research/old-version/page.md") and "not marked as the live page" in where and "Live section 1" in text
    assert growth.live_copy(make(tmp_path / "b", {"page.md": LIVE, "other.md": LIVE + " more"})) is None


def test_the_page_archive_before_copy_comes_before_an_unmarked_file(tmp_path, monkeypatch):
    f = make(tmp_path, {"page.md": "# Unmarked\n\n" + "words " * 100})
    monkeypatch.setattr(growth, "_archived", lambda folder, address="": ("archive/pages/x/2026-12-01-before/page.html", "## Archived\n\ntext"))
    assert growth.live_copy(f)[0] == "archive/pages/x/2026-12-01-before/page.html"


def test_the_archive_is_looked_up_by_the_drafts_own_address(tmp_path, monkeypatch):
    import config
    import paths
    monkeypatch.setattr(config, "PROJECT", tmp_path)
    root = tmp_path / "archive" / "pages" / paths.snapshot_slug("/blog/message-rules/") / "2026-12-01-before"
    root.mkdir(parents=True)
    (root / "page.html").write_text("<html><body><h1>Message Rules</h1><h2>Archived section</h2><p>Words.</p></body></html>")
    f = make(tmp_path / "x", {})
    where, text = growth.live_copy(f)
    assert where.startswith("archive/pages/") and "Archived section" in text


def test_no_live_copy_note_says_how_to_get_one(tmp_path):
    f = make(tmp_path, {"page-draft-before-fresh-eye.md": DRAFT_WITH_DETAILS})
    problems, notes, warns, line = growth.depth_kept_report(f)
    text = "\n".join(notes)
    assert "growth page_archive capture <page path> --stage before" in text and "research/old-version/live-page.md" in text and "Source: <the page address>" in text
    assert "Page details" not in "\n".join(problems) and "no live copy" in line


def test_the_growth_line_names_the_live_copy_it_used(tmp_path):
    f = make(tmp_path, {"live-2026-12-03.md": LIVE})
    line = growth.depth_kept_report(f)[3]
    assert line.startswith("growth: live copy research/old-version/live-2026-12-03.md ")


def test_an_old_draft_no_longer_reports_its_page_details_as_cut(tmp_path):
    f = make(tmp_path, {"page-draft-before-fresh-eye.md": DRAFT_WITH_DETAILS})
    problems, _, _, _ = growth.depth_kept_report(f)
    assert not [p for p in problems if "Page details" in p or "Old draft section" in p]


def test_a_no_crawl_project_is_not_told_to_use_the_archive_command(tmp_path):
    f = make(tmp_path, {"page-draft-before-fresh-eye.md": DRAFT_WITH_DETAILS})
    note = "\n".join(growth.depth_kept_report(f, {"live_site_rule": "no-crawl"})[1])
    assert "page_archive capture" in note and "refuses the live site" in note and "ONE copy of the live page (one fetch)" in note
    assert "research/old-version/live-page.md" in note and "Source: <the page address>" in note
    assert "(saves the live page in archive/pages/)" not in note
    open_note = "\n".join(growth.depth_kept_report(f, {})[1])
    assert "(saves the live page in archive/pages/)" in open_note and "refuses" not in open_note


def test_live_page_md_with_a_source_header_is_picked_over_the_old_drafts(tmp_path):
    f = make(tmp_path, {"live-page.md": f"Source: {ADDR}\nRead date: 2026-12-14\n\n" + LIVE, "F001_old.md": f"---\nurl: {ADDR}\n---\n\n" + LIVE + "\nold " * 300,
                        "page-draft-before-fresh-eye.md": DRAFT_WITH_DETAILS})
    assert growth.live_copy(f)[0] == "research/old-version/live-page.md"
    assert growth.depth_kept_report(f)[3].startswith("growth: live copy research/old-version/live-page.md ")
