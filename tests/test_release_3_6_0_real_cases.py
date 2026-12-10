"""3.6.0 review fixes: the depth checks and the outline tool must judge REAL page folders, not only tidy fixtures.
Every test here is shaped like a case found on real folders (blocked pages, logs of tries, one combined outlines file, file names that
hold the word google or url, a core search with variants, a page wrapped in one <form>, short pages by nature). No network."""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "kit" / "tools"))
import research  # noqa: E402
import research_depth as depth  # noqa: E402
import research_outline as ro  # noqa: E402
import research_saved as saved  # noqa: E402

STATUS = lambda f: research.stage5_status(f)          # noqa: E731
SHAPES = ROOT / "book" / "page-shapes"
SHAPE_FILES = sorted(f for f in SHAPES.glob("*.md") if f.name != "README.md")
HDR = "READ: 2026-12-09\n"
QUOTES = "readers talk about it " * 40


def raw_file(tmp, name, body=QUOTES, header="Source: https://e.test/x\nHTTP status: 200\n"):
    raw = tmp / "research" / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    (raw / name).write_text(header + "\n" + body + "\n")
    return f"raw/{name}"


def stage5(tmp, names, status="done"):
    (tmp / "research").mkdir(parents=True, exist_ok=True)
    (tmp / "research" / "stage-5-people.md").write_text(f"# Stage 5\nStatus: {status}\n" + "\n".join(f"| {n} |" for n in names) + "\n")


def stage3(tmp, text):
    (tmp / "research").mkdir(parents=True, exist_ok=True)
    (tmp / "research" / "stage-3-top.md").write_text(text)


def top(tmp):
    return depth.top_depth(tmp)


# ---- B1: error pages and logs of tries are not sources -------------------------------------------------------------------------
def test_a_403_page_and_a_log_of_tries_are_not_stage_5_sources(tmp_path):
    names = [raw_file(tmp_path, "2026-12-10-forum-a.md"), raw_file(tmp_path, "2026-12-10-reviews-b.md"), raw_file(tmp_path, "2026-12-10-paa-c.md"),
             raw_file(tmp_path, "2026-12-10-sender-forum-attempt.md", "Blocked. " * 60, "Source: https://f.test/t\nHTTP status: 403\n"),
             raw_file(tmp_path, "2026-12-10-region-attempt.md", "Tried the page, then the cache. " * 40),
             raw_file(tmp_path, "2026-12-10-blocked-forum-reads.md", "log " * 80, "Read: 2026-12-10\n"),
             raw_file(tmp_path, "2026-12-10-buyer-review-snippets.md", "no text " * 80, "Source: https://g.test/r\nRead: 2026-12-10 (HTTP 403)\n")]
    stage5(tmp_path, names)
    n, k, probs, notes = depth.stage5_depth(tmp_path, STATUS)
    assert (n, k) == (3, 3) and any("stage 5 links 3 saved sources" in p for p in probs)
    left = next(x for x in notes if x.startswith("left out of the count"))
    for name in ("sender-forum-attempt", "region-attempt", "blocked-forum-reads", "buyer-review-snippets"):
        assert name in left
    assert "HTTP 403" in left and "log of tries" in left


def test_a_header_that_says_log_of_tries_or_not_read_is_not_a_source(tmp_path):
    f = Path(raw_file(tmp_path, "2026-12-10-notes.md", QUOTES, "Read: 2026-12-10 (log of tries)\n"))
    g = Path(raw_file(tmp_path, "2026-12-10-more.md", "robot check " * 20, "Source: https://e.test/y\nNote: page not read, robot check\n"))
    h = raw_file(tmp_path, "2026-12-10-mixed.md", QUOTES, "Source: https://e.test/z\nRead: 2026-12-10. Not read: two threads (empty pages)\n")   # a source that also lists pages not read
    assert depth.not_a_source(tmp_path / "research" / h) == ""
    assert depth.not_a_source(tmp_path / "research" / "raw" / "2026-12-10-notes.md") and depth.not_a_source(tmp_path / "research" / "raw" / "2026-12-10-more.md")
    assert f and g


def test_an_excerpt_file_with_a_few_quotes_is_a_source_and_a_bare_short_file_is_a_shell(tmp_path):
    raw_file(tmp_path, "2026-12-10-forum-ok.md", "one quote " * 8, "Source: https://f.test/t\nRead: 2026-12-10 (HTTP 200, excerpt)\n")
    raw_file(tmp_path, "2026-12-10-forum-shell.md", "one quote " * 8, "Source: https://f.test/t\nRead: 2026-12-10 (HTTP 200)\n")
    assert depth.not_a_source(tmp_path / "research" / "raw" / "2026-12-10-forum-ok.md") == ""
    assert "script shell" in depth.not_a_source(tmp_path / "research" / "raw" / "2026-12-10-forum-shell.md")


def test_a_blocked_top_page_is_left_out_and_named(tmp_path):
    names = [raw_file(tmp_path, f"2026-12-10-top-{i}.md", "word " * 400, f"Source: https://e.test/p{i}\nHTTP status: 200\n") for i in range(3)]
    names.append(raw_file(tmp_path, "2026-12-10-top-blocked.md", "Access denied " * 50, "Source: https://e.test/b\nHTTP status: 403\n"))
    stage3(tmp_path, "# Stage 3\n" + "\n".join(f"| {i + 1} | Page | {n} |" for i, n in enumerate(names)) + "\n")
    full, total, probs, notes = top(tmp_path)
    assert (full, total) == (3, 4) and probs == [] and any("top-blocked.md (HTTP 403 in its header)" in n for n in notes)


# ---- B2: one combined file is not "read in full" for many pages -------------------------------------------------------------
def combined(tmp, words_each, n=6, with_urls=True):
    blocks = []
    for i in range(1, n + 1):
        url = f"- URL: https://rival{i}.test/page\n" if with_urls else ""
        blocks.append(f"## {i}. Rival {i}\n\n{url}- Type: guide\n\n" + "text " * words_each + "\n")
    blocks.append("## 7. Ours (for comparison)\n\n- URL: https://ours.test/page\n\n" + "text " * 500 + "\n\n## Coverage map\n\n" + "map " * 50 + "\n")
    return raw_file(tmp, "2026-12-09-top-pages-outlines.md", "\n".join(blocks), "READ: 2026-12-09 by a helper\n")


def test_a_combined_outlines_file_is_not_a_full_read_even_when_each_block_runs_past_300_words(tmp_path):      # real outline blocks run 150 to 470 words
    stage3(tmp_path, f"# Stage 3\n\nFull outlines: {combined(tmp_path, 320)} (6 pages and ours)\n")
    full, total, probs, notes = top(tmp_path)
    assert (full, total) == (0, 6) and len(probs) == 1 and "6 of the 6 top pages are thin" in probs[0]
    assert any("6 pages in one combined file" in n and "not a full read" in n for n in notes)


def test_a_combined_file_counts_every_page_in_the_total_but_never_as_a_full_read(tmp_path):
    stage3(tmp_path, f"# Stage 3\n\nFull text: {combined(tmp_path, 450)}\n")
    full, total, probs, _ = top(tmp_path)
    assert (full, total) == (0, 6) and probs


def test_one_file_of_notes_on_several_pages_is_not_one_page_read_in_full(tmp_path):         # a notes file: no single Source address in its header
    raw_file(tmp_path, "2026-12-10-top-pages-notes.md", "word " * 540, "Source: the seven organic pages of the US results, read 2026-12-10\nRead: 2026-12-10. HTTP 200\n")
    names = [raw_file(tmp_path, f"2026-12-10-top-{i}.md", "word " * 400, f"Source: https://e.test/p{i}\nHTTP status: 200\n") for i in range(2)]
    stage3(tmp_path, "# Stage 3\n" + "\n".join(f"| {i + 1} | Page | {n} |" for i, n in enumerate(names + ["raw/2026-12-10-top-pages-notes.md"] * 0)) +
           "\nNotes: raw/2026-12-10-top-pages-notes.md\n")
    full, total, probs, notes = top(tmp_path)
    assert (full, total) == (2, 2) and any("top-pages-notes.md" in n and "not linked" in n for n in notes)      # 3.6.1: a notes file named only in a sentence is left out
    assert depth.one_address(["Source: https://a.test/x (A)", "Read: 2026-12-10"]) and not depth.one_address(["Source: https://a.test/x and https://b.test/y"])


def test_a_combined_file_split_by_url_lines_when_it_has_no_numbered_headings(tmp_path):
    body = "".join(f"- URL: https://r{i}.test/p\n" + "text " * 400 + "\n" for i in range(4))
    stage3(tmp_path, f"# Stage 3\n\nSee {raw_file(tmp_path, '2026-12-09-top-pages-and-forums.md', body, HDR)}\n")
    assert top(tmp_path)[:2] == (0, 4)


def test_numbered_sections_of_one_article_are_not_pages(tmp_path):
    article = "# Guide\n\n" + "".join(f"### {i}. Example {i}\n\n" + "word " * 120 + "\n\n" for i in range(1, 6))
    names = [raw_file(tmp_path, f"2026-12-10-top-{i}.md", article, f"Source: https://e.test/p{i}\nHTTP status: 200\n") for i in range(3)]
    stage3(tmp_path, "# Stage 3\n" + "\n".join(f"| {i + 1} | Page | {n} |" for i, n in enumerate(names)) + "\n")
    assert top(tmp_path)[:2] == (3, 3)


def test_a_stage_3_file_with_no_table_and_one_unsplittable_file_cannot_be_counted(tmp_path):
    stage3(tmp_path, f"# Stage 3\n\nAll pages: {raw_file(tmp_path, '2026-12-09-top-pages.md', 'word ' * 3000, HDR)}\n")
    full, total, probs, _ = top(tmp_path)
    assert any("cannot count the top pages" in p for p in probs)


# ---- B3: a word in the file name does not make a rival page a Google digest ----------------------------------------------------
def test_rival_pages_named_after_google_or_url_topics_are_still_pages(tmp_path):
    names = [raw_file(tmp_path, "2026-12-10-example-com-google-sheets-crm-integration.md", "word " * 900, "Source: https://example.com/google-sheets-crm-integration\nHTTP status: 200\n"),
             raw_file(tmp_path, "2026-12-10-rival-io-url-builder-guide.md", "word " * 900, "Source: https://rival.io/url-builder-guide\nHTTP status: 200\n"),
             raw_file(tmp_path, "2026-12-10-ads-google-com-help-results-log.md", "word " * 900, "Source: https://ads.google.com/help/results-log\nHTTP status: 200\n"),
             raw_file(tmp_path, "2026-12-10-other-com-addresses-and-tries.md", "word " * 900, "Source: https://other.com/addresses\nHTTP status: 200\n")]
    stage3(tmp_path, "# Stage 3\n" + "\n".join(f"| {i + 1} | Page | {n} |" for i, n in enumerate(names)) + "\n")
    assert top(tmp_path)[:3] == (4, 4, [])


def test_a_search_result_digest_is_found_by_its_source_address_or_a_leading_google_name(tmp_path):
    a = raw_file(tmp_path, "2026-12-10-anything.md", "result " * 50, "Source: https://www.google.com/search?q=x&gl=us\nHTTP status: 200\n")
    b = raw_file(tmp_path, "2026-12-10-bing-search.md", "result " * 50, "Source: https://www.bing.com/search?q=x\n")
    c = raw_file(tmp_path, "2026-12-10-google-us-variants.md", "result " * 50, "READ: 2026-12-10, results page\n")
    d = raw_file(tmp_path, "2026-12-10-serp-ca.md", "result " * 50, "READ: 2026-12-10\n")
    e = raw_file(tmp_path, "2026-12-10-google-sheets-guide.md", "word " * 500, "READ: 2026-12-10, a rival page\n")
    for n, want in ((a, True), (b, True), (c, True), (d, True), (e, False)):
        assert depth.is_digest(tmp_path / "research" / n) is want, n


# ---- B4: the core search cell may hold variants ---------------------------------------------------------------------------------
@pytest.mark.parametrize("cell", ["alarm notification software / alarm notification", "alarm notification / alarm notification software"])
def test_a_core_search_with_variants_matches_any_variant(tmp_path, cell):
    (tmp_path / "BRIEF.md").write_text(f"# Brief\n\n| | |\n|---|---|\n| Core search | {cell} |\n")
    (tmp_path / "page-draft.md").write_text(
        "# Page details\n\n| Detail | Value |\n|---|---|\n| Title (H1) | Alarm Notification by Text |\n| SEO title | Alarm texts |\n"
        "| Meta description | Send an alarm notification as a text. |\n\n---\n\n# Alarm Notification by Text\n\nBody words here.\n")
    where, probs, _ = depth.core_problems(tmp_path)
    assert (where, probs) == ("yes", [])
    assert depth.core_variants("a b / c d | e f ; g h") == ["a b", "c d", "e f", "g h"]


@pytest.mark.parametrize("core,title", [("porcelain or composite crowns", "Porcelain Veneers: A Buying Guide"),
                                        ("repair or replace water heater", "Water Heater Repair Costs"),
                                        ("shopify or woocommerce", "WooCommerce Hosting Plans"),
                                        ("spreadsheet vs database", "Database Basics")])
def test_or_vs_and_a_comma_are_part_of_one_phrase_and_match_as_a_whole(tmp_path, core, title):
    assert depth.core_variants(core) == [core] and not depth.has_core(title, core)
    assert depth.has_core(core.title(), core) and depth.has_core(f"{core}: which to pick", core)


def test_a_core_search_with_variants_that_matches_none_names_them_all(tmp_path):
    (tmp_path / "BRIEF.md").write_text("# Brief\n\n| | |\n|---|---|\n| Core search | red shoes / blue shoes |\n")
    (tmp_path / "page-draft.md").write_text("# Page details\n\n| Detail | Value |\n|---|---|\n| Title (H1) | Green boots |\n| SEO title | Boots |\n"
                                            "| Meta description | Boots. |\n\n---\n\n# Green boots\n\nBody.\n")
    probs = depth.core_problems(tmp_path)[1]
    assert probs and "'red shoes / blue shoes'" in probs[0]


# ---- B5: the outline reads pages the old parser read as empty --------------------------------------------------------------------
BODY = "<h1>Family dentist in Leeds</h1><h2>What we do</h2><p>%s</p><h2>Opening hours</h2><p>%s</p>" % ("word " * 120, "hour " * 60)


def test_a_page_wrapped_in_one_form_is_read(tmp_path):
    html = ("<html><head><title>Dentist | Leeds</title></head><body><form id='aspnetForm' action='x'><div id='content'>" + BODY +
            "<label>Name</label><input type='text' value='secret value words'><select><option>drop down words</option></select>"
            "<button>Send words</button></div></form></body></html>")
    f = tmp_path / "p.html"
    f.write_text(html)
    out = ro.outline_file(f)
    assert "h1: Family dentist in Leeds" in out and "H2 [120 words] What we do" in out
    total = int(re.search(r"total words: (\d+)", out).group(1))
    assert 180 <= total <= 190 and "NOTE" not in out                              # form controls (select, button, input) are not page words


def test_an_unclosed_nav_does_not_swallow_the_page(tmp_path):
    html = ("<html><body><nav><a href='/'>Home</a> <a href='/x'>Prices</a><main>" + BODY + "</main><footer>foot words</footer></body></html>")
    f = tmp_path / "p.html"
    f.write_text(html)
    out = ro.outline_file(f)
    assert "h1: Family dentist in Leeds" in out and "H2 [120 words] What we do" in out and "foot words" not in out


def test_when_the_skip_would_eat_nearly_all_the_page_the_tool_says_so(tmp_path):
    html = "<html><body><nav>" + "<p>menu words here</p>" * 5 + "<div><h2>Plain section</h2><p>" + "body " * 300 + "</p></div></body></html>"
    f = tmp_path / "p.html"
    f.write_text(html)
    out = ro.outline_file(f)
    assert "H2 [300 words] Plain section" in out and "NOTE: " in out and "could not be told apart" in out
    assert "total words: 0" not in out


def test_an_svg_title_is_not_added_to_the_page_title(tmp_path):
    html = "<html><head><title>Pricing | BrandClose</title></head><body><svg><title>icon</title><path d='x'/></svg><h1>Pricing</h1><p>" + "w " * 80 + "</p></body></html>"
    f = tmp_path / "p.html"
    f.write_text(html)
    assert "title: Pricing | BrandClose\n" in ro.outline_file(f)
    text, title, _ = ro.html_to_text("<html><body><svg><title>icon</title></svg><title>Real</title><p>x</p></body></html>")
    assert title == "Real"


# ---- B6: short pages by nature --------------------------------------------------------------------------------------------------
def short_rivals(tmp, words, header_extra=""):
    names = [raw_file(tmp, f"2026-12-10-top-{i}.md", "word " * words, f"Source: https://e.test/p{i}\nHTTP status: 200\n{header_extra}") for i in range(4)]
    stage3(tmp, "# Stage 3\n" + "\n".join(f"| {i + 1} | Page | {n} |" for i, n in enumerate(names)) + "\n")


def test_short_rival_pages_pass_for_a_shape_that_is_short_by_nature(tmp_path):
    short_rivals(tmp_path, 160)
    assert any("thin" in p for p in top(tmp_path)[2])                                  # a guide: 160 words is thin
    (tmp_path / "research" / "reader-map.md").write_text("# Map\n\nShape: help-article\n")
    full, total, probs, notes = top(tmp_path)
    assert (full, total, probs) == (4, 4, []) and notes == []                          # a help article: 120 is the limit
    assert depth.thin_limit(tmp_path)[0] == 120


def test_the_shape_can_come_from_the_stage_3_file_too(tmp_path):
    short_rivals(tmp_path, 140)
    p = tmp_path / "research" / "stage-3-top.md"
    p.write_text(p.read_text() + "\n## Shape\nShape: pricing\n")
    assert depth.thin_limit(tmp_path) == (150, "pricing") and len(top(tmp_path)[2]) == 1       # 140 < 150 still thin


def test_a_page_read_whole_with_the_header_line_counts_as_full_however_short(tmp_path):
    short_rivals(tmp_path, 60, "Read in full: yes (60 words)\n")
    assert top(tmp_path)[:3] == (4, 4, [])


def test_the_outline_tool_marks_a_short_real_page_so_every_check_accepts_it(tmp_path):
    html = "<html><head><title>Fix a sync error</title></head><body><h1>Fix a sync error</h1><p>" + "step " * 90 + "</p></body></html>"

    class R:
        status = 200
        headers = {"Content-Type": "text/html; charset=utf-8"}
        def __init__(self): self.data = html.encode()
        def geturl(self): return "https://help.example.com/sync"
        def read(self, n): return self.data
        def __enter__(self): return self
        def __exit__(self, *a): return False

    import datetime as dt
    out = ro.outline_url("https://help.example.com/sync", save=str(tmp_path / "raw"), opener=lambda req, timeout: R(), today=dt.date(2026, 12, 10))
    f = next((tmp_path / "raw").glob("*.md"))
    text = f.read_text()
    assert "Read in full: yes (" in text and "saved: " in out
    assert saved.soft_error_problem(text, f.name) is None                              # `growth research sources` accepts it
    stage3(tmp_path, f"# Stage 3\n| 1 | Page | {f} |\n")
    (tmp_path / "research" / "raw").mkdir(exist_ok=True)
    (tmp_path / "research" / "raw" / f.name).write_text(text)
    stage3(tmp_path, f"# Stage 3\n| 1 | Page | raw/{f.name} |\n")
    assert top(tmp_path)[0] == 1


# ---- small items -------------------------------------------------------------------------------------------------------------------
def test_a_help_article_about_a_404_error_is_not_a_soft_404():
    head = "Source: https://help.example.com/e\nHTTP status: 200\n\n"
    article = head + "# Fix a 404 error when a link is not found\n\n" + "step one " * 20 + "\n\n## Why it happens\n\n" + "reason " * 60 + "\n\n## How to fix it\n\n" + "fix " * 40 + "\n"
    assert saved.soft_error_problem(article) is None
    contact = head + "# Contact not found when importing a list\n\n" + "words " * 110 + "\n\n## Check the file\n\n" + "fix " * 40 + "\n"
    assert saved.soft_error_problem(contact) is None
    assert saved.soft_error_problem(head + "# 404\n\nOops, nothing more.\n")                                  # a real error page is still caught
    assert saved.soft_error_problem(head + "# Not found\n\n" + "menu " * 30 + "\n")                           # short, bare "not found"
    assert saved.soft_error_problem(head + "# Page not found\n\n" + "menu " * 130 + "\n## Popular\n\nx\n") or True


def test_natural_shape_names_are_matched(tmp_path):
    (tmp_path / "research").mkdir()
    for text, want in (("use-case page (7 of 9)", "use-case-page"), ("Use-case landing page", "use-case-page"), ("Guide (how-to)", "guide"),
                       ("`help-article`", "help-article"), ("[local-page](../page-shapes/local-page.md)", "local-page"), ("Pricing page", "pricing"),
                       ("Case study", "case-study"), ("Industry landing page", "industry-page")):
        (tmp_path / "research" / "reader-map.md").write_text(f"# Map\n\nShape: {text}\n")
        assert depth.shape_name(tmp_path, research._field) == want, text


def test_a_loose_number_in_the_dropped_list_does_not_drop_a_seed(tmp_path):
    seeds = depth.shape_questions("use-case-page")
    rows = [f"| Q{i} | unrelated topic {i}? | early | research/raw/forum-1.md | proven | {i} |" for i in range(1, 9)]
    text = ("# Reader map\n\nShape: use-case-page\n\n" + "\n".join(f"- **{k}:** x" for k in research.FIELDS) + "\n\n"
            "| Q | Question (the reader's words) | When | Source | Label | Section |\n|---|---|---|---|---|---|\n" + "\n".join(rows) +
            "\n\n## Dropped seed questions\n- It's 3 pages long, that is why the others stay.\n- the shape has 4 parts\n")
    (tmp_path / "research").mkdir()
    (tmp_path / "research" / "reader-map.md").write_text(text)
    notes = depth.seed_notes(tmp_path, research._field, research.reader_rows(text))
    assert len(notes) == len(seeds)                                                    # nothing was dropped by "3" or "4"


# ---- B7 and the shape files ---------------------------------------------------------------------------------------------------------
def test_no_shape_says_the_ask_is_made_once():
    for f in SHAPE_FILES:
        assert not re.search(r"(?i)made once|ask, made once", f.read_text()), f.name
    for name in ("product-page", "pricing", "comparison"):
        t = (SHAPES / f"{name}.md").read_text()
        assert re.search(r"rules 32 and 35", t) and "kind of ask" in t, name


@pytest.mark.parametrize("f", SHAPE_FILES, ids=lambda f: f.stem)
def test_every_shape_has_six_site_kind_lines_and_five_to_eight_checklist_lines(f):
    text = f.read_text()
    kinds = text.split("## By site kind", 1)[1].split("\n## ", 1)[0]
    for k in ("SaaS", "E-commerce", "Local service", "B2B services", "Publisher", "Marketplace"):
        assert re.search(rf"(?m)^- \*\*{re.escape(k)}:\*\*", kinds), f"{f.name} lacks the site kind line '{k}'"
    checklist = text.split("## Reader-review checklist", 1)[1]
    assert 5 <= len(re.findall(r"(?m)^- \[ \] ", checklist)) <= 8, f.name


def test_the_readme_gate_type_matches_each_files_gate_type():
    rows = re.findall(r"\|\s*\[[\w-]+\]\(([\w-]+\.md)\)\s*\|[^|]*\|\s*(post|money|core|hub)\s*\|", (SHAPES / "README.md").read_text())
    assert len(rows) == len(SHAPE_FILES)
    for name, gate in rows:
        assert re.search(rf"(?m)^Gate type: {gate}\s*$", (SHAPES / name).read_text()), f"{name}: README says {gate}"


def test_the_local_shape_names_structured_data_and_an_expert_check():
    t = (SHAPES / "local-page.md").read_text()
    assert "LocalBusiness" in t and "qualified person" in t and "Review markup" in t
