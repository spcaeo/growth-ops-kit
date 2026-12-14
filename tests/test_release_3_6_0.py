"""3.6.0: page shapes (book/page-shapes/), the shape's seed questions in the reader check, soft error pages in `sources`,
`growth research outline`, the depth checks of `growth research reader`, `growth pace google` GO / WAIT, steps parity.
No stock: the fetch is tested with a fake opener and saved fixtures."""
import datetime as dt
import io
import re
import subprocess
import sys
import urllib.error
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "kit" / "tools"))
import playbook_lines  # noqa: E402
import research  # noqa: E402
import research_depth as depth  # noqa: E402
import research_outline as ro  # noqa: E402
import research_saved as saved  # noqa: E402
import update  # noqa: E402

PB = (ROOT / "book" / "playbooks" / "deep-research.md").read_text()
FLAT = " ".join(PB.split())
SHAPES = ROOT / "book" / "page-shapes"
SHAPE_FILES = sorted(f for f in SHAPES.glob("*.md") if f.name != "README.md")
SECTIONS = ("When this shape wins", "The reader", "Questions this reader always asks", "Sections that answer them, in order",
            "Proof that works for this shape", "The next step that fits", "Traps", "By site kind", "Reader-review checklist")


# ---- the release ---------------------------------------------------------------------------------------------------------
def test_release_3_6_0():
    assert tuple(int(x) for x in (ROOT / "kit" / "VERSION").read_text().split()[0].split(".")) >= (3, 6, 0)      # numbers, not text: 3.10.0 > 3.6.0
    text = (ROOT / "CHANGELOG.md").read_text()
    assert "## 3.6.0 - 2026-12-10" in text
    news = update.news_text(text, "3.5.0", upto="3.6.0")
    assert news.splitlines()[0] == "3.6.0 (2026-12-10)"
    assert [l.strip() for l in news.splitlines()[1:]] == [
        "- Fifteen page shapes say what each kind of page must hold",
        "- The reader map now starts from the shape's usual questions",
        "- growth research outline reads a rival page without flooding the agent",
        '- The sources check now also catches pages that say "not found"',
        "- The reader check now catches thin research, not only a map that disagrees with its draft",
        "- growth pace google now says GO or WAIT in plain words",
    ], news


# ---- the shape files -----------------------------------------------------------------------------------------------------
def test_there_are_at_least_fourteen_shapes_and_the_readme_lists_each():
    assert len(SHAPE_FILES) >= 14
    readme = (SHAPES / "README.md").read_text()
    for f in SHAPE_FILES:
        assert f"({f.name})" in readme, f"{f.name} is not in the index table of book/page-shapes/README.md"
    for gate_type in ("post", "money", "hub"):
        assert f"| {gate_type} |" in readme


@pytest.mark.parametrize("f", SHAPE_FILES, ids=lambda f: f.stem)
def test_every_shape_file_has_every_section_and_a_question_block(f):
    text = f.read_text()
    heads = re.findall(r"(?m)^## (.+?)\s*$", text)
    for s in SECTIONS:
        assert any(h.startswith(s) for h in heads), f"{f.name} lacks the section '{s}'"
    assert re.search(r"(?m)^Gate type: (post|money|core|hub)\s*$", text), f"{f.name} names no gate type"
    qs = depth.shape_questions(f.stem)
    assert 6 <= len(qs) <= 12, f"{f.name} has {len(qs)} questions"
    assert all(len(q) > 12 and q.endswith("?") for q in qs), f.name


def test_shape_files_name_no_client_or_person():
    bad = re.compile("(?i)" + "|".join(["text" + "bolt", "rak" + "esh", "/Us" + "ers/", "sca" + "da", "tc" + "pa"]))
    for f in SHAPE_FILES + [SHAPES / "README.md"]:
        assert not bad.search(f.read_text()), f.name


def test_the_playbook_names_the_shape_in_stages_3_5b_8_and_9():
    assert re.search(r"(?m)^version: 0\.(?:[5-9]|\d\d)\.\d+$", PB)      # 0.5.0 or later (the playbook moves on with later releases)
    sec = {m.group(1): m.group(0) for m in re.finditer(r"(?ms)^### (Stage \w+)\..*?(?=^### |^## )", PB)}
    for stage in ("Stage 3", "Stage 5b", "Stage 8", "Stage 9"):
        assert "shape" in sec[stage].lower(), stage
    assert "page-shapes" in sec["Stage 3"] and "Shape:" in sec["Stage 5b"] and "checklist" in sec["Stage 9"].lower()
    assert "growth research outline" in FLAT and "site_kind" in FLAT and "WAIT" in FLAT and "GO" in FLAT


# ---- the seed questions ----------------------------------------------------------------------------------------------------
def _map(shape="use-case-page", rows=None, dropped="", extra=""):
    rows = rows if rows is not None else [f"| Q{i} | q{i} text? | early | research/raw/forum-1.md | proven | {i} |" for i in range(1, 9)]
    return ("# Reader map\n\n" + (f"Shape: {shape}\n\n" if shape else "") +
            "\n".join(f"- **{k}:** x" for k in research.FIELDS).replace("**Buying stage:** x", "**Buying stage:** comparing") + "\n\n" +
            "| Q | Question (the reader's words) | When they ask it | Source | Label | Section |\n|---|---|---|---|---|---|\n" +
            "\n".join(rows) + "\n" + dropped + extra)


def _seed_notes(tmp_path, text):
    (tmp_path / "research").mkdir(parents=True, exist_ok=True)
    (tmp_path / "research" / "reader-map.md").write_text(text)
    return depth.seed_notes(tmp_path, research._field, research.reader_rows(text))


def test_a_seed_question_that_is_neither_kept_nor_dropped_gets_a_note(tmp_path):
    seeds = depth.shape_questions("use-case-page")
    assert len(seeds) >= 6
    notes = _seed_notes(tmp_path, _map())
    assert len(notes) == len(seeds) and all(n.startswith("seed question not covered") for n in notes)
    assert "use-case-page" in notes[0] and f'"{seeds[0]}"' in notes[0]


def test_a_seed_is_covered_by_its_words_by_seed_n_or_by_a_dropped_line(tmp_path):
    seeds = depth.shape_questions("use-case-page")
    rows = [f"| Q1 | {seeds[0].replace('[product]', 'it').replace('[job]', 'the job')} | early | research/raw/forum-1.md | proven | 1 |",
            "| Q2 | something the reader worded alone? seed 2 | early | research/raw/forum-1.md | likely | 2 |"]
    dropped = f"\n## Dropped seed questions\n- Q3 dropped: no reader asks it\n- {seeds[3]}: the product has no such feature\n- seed 5: not our job\n"
    notes = _seed_notes(tmp_path, _map(rows=rows, dropped=dropped))
    left = {int(re.search(r"question (\d+) ", n).group(1)) for n in notes}
    assert not left & {1, 2, 3, 4, 5}, notes
    assert 6 in left


def test_no_shape_line_is_a_note_and_an_unknown_shape_too(tmp_path):
    assert "no 'Shape:' line" in _seed_notes(tmp_path, _map(shape=""))[0]
    assert "no file" in _seed_notes(tmp_path / "b", _map(shape="not-a-shape"))[0]


def test_the_shape_can_come_from_the_brief_and_from_a_link(tmp_path):
    (tmp_path / "BRIEF.md").write_text("| | |\n|---|---|\n| Shape | [use-case-page](../../book/page-shapes/use-case-page.md) |\n")
    (tmp_path / "research").mkdir()
    (tmp_path / "research" / "reader-map.md").write_text(_map(shape=""))
    assert depth.shape_name(tmp_path, research._field) == "use-case-page"
    (tmp_path / "research" / "reader-map.md").write_text(_map(shape="`comparison`"))
    assert depth.shape_name(tmp_path, research._field) == "comparison"


def test_the_template_has_a_shape_line_and_a_dropped_list():
    t = research.READER_TEMPLATE
    assert "Shape: [" in t and "## Dropped seed questions" in t
    assert research._field(t, "Shape") == ""                           # still a placeholder


# ---- soft error pages ------------------------------------------------------------------------------------------------------
def test_a_page_that_says_not_found_with_http_200_is_a_soft_error():
    t = "Source: https://example.com/gone\nRead date: 2026-12-10\nHTTP status: 200\n\n# Page not found\n\nSorry, we can't find that page. " + "menu " * 40
    why = saved.soft_error_problem(t, "gone.md")
    assert why and "page not found" in why.lower() and "soft error page" in why
    assert saved.soft_error_problem(t.replace("Page not found", "404"), "x.md")
    for phrase in ("This page doesn't exist.", "Nothing here yet", "Oops. We couldn't find that"):
        assert saved.soft_error_problem(f"Source: https://x.test/a\nHTTP status: 200\n\n# {phrase}\n\n" + "w " * 60, "x.md"), phrase


def test_a_long_real_article_that_mentions_not_found_is_not_flagged():
    t = "Source: https://example.com/a\nHTTP status: 200\n\n# Fixing a 404 not found error\n\n" + "real words about the topic " * 120
    assert saved.soft_error_problem(t, "a.md") is None


def test_a_script_only_shell_saved_as_a_full_page_is_flagged_but_an_excerpt_or_a_search_digest_is_not():
    shell = "Source: https://example.com/app\nRead date: 2026-12-10\nHTTP status: 200\n\nLoading...\nEnable JavaScript to run this app.\n"
    assert "only" in saved.soft_error_problem(shell, "app.md") and "script-only shell" in saved.soft_error_problem(shell, "app.md")
    assert saved.soft_error_problem(shell.replace("Read date", "Read (excerpt only)"), "app.md") is None
    assert saved.soft_error_problem(shell.replace("https://example.com/app", "https://www.google.com/search?q=x"), "serp.md") is None
    assert saved.soft_error_problem("Source: https://example.com/app\nRead date: 2026-12-10\n\nshort note with no status code\n", "n.md") is None


def test_the_sources_command_flags_hard_and_soft_pages(tmp_path):
    raw = tmp_path / "raw"
    raw.mkdir()
    (raw / "hard.md").write_text("Source: https://e.test/h\nHTTP status: 404\n\nGone\n")
    (raw / "soft.md").write_text("Source: https://e.test/s\nHTTP status: 200\n\n# Page not found\n\nnothing\n")
    (raw / "good.md").write_text("Source: https://e.test/g\nHTTP status: 200\n\n# Guide\n\n" + "good words " * 100)
    r = subprocess.run([sys.executable, str(ROOT / "kit" / "tools" / "research.py"), "sources", str(raw)], capture_output=True, text=True)
    assert r.returncode == 1
    assert "hard.md" in r.stdout and "HTTP 404" in r.stdout and "soft.md" in r.stdout and "soft error page" in r.stdout and "good.md" not in r.stdout
    assert sum("hard.md" in l for l in r.stdout.splitlines()) == 1                               # a hard error page is not reported twice
    (raw / "hard.md").unlink()
    (raw / "soft.md").unlink()
    r = subprocess.run([sys.executable, str(ROOT / "kit" / "tools" / "research.py"), "sources", str(raw)], capture_output=True, text=True)
    assert r.returncode == 0 and r.stdout.startswith("sources OK")


# ---- growth research outline ------------------------------------------------------------------------------------------------
HTML = """<html><head><title>Guide to alerts | Example</title>
<meta property="article:published_time" content="2026-03-02T10:00:00Z">
<script>var x = 'not text';</script></head><body>
<nav><a>Home</a><a>Pricing</a></nav>
<h1>Guide to alerts</h1><p>Intro words here, about nine words in all.</p>
<h2>What an alert is</h2><p>%s</p>
<h3>Types</h3><p>%s</p>
<h2>How to cut noise</h2><p>%s</p><p>Updated June 5, 2026</p>
<footer>footer words that must not count</footer></body></html>""" % ("alpha " * 160, "beta " * 20, "gamma " * 30)

MD = ("Source: https://example.com/rival\nRead date: 2026-12-10\nHTTP status: 200\n\n# Rival guide\n\nIntro line of five words.\n\n"
      "## First part\n" + "one " * 50 + "\n\n### Detail\n" + "two " * 25 + "\n\n#### Minor\n" + "three " * 5 + "\n\n## Second part\n" + "four " * 70 + "\n\nPublished 2026-11-30.\n")


def test_outline_of_a_saved_markdown_file(tmp_path):
    f = tmp_path / "rival.md"
    f.write_text(MD)
    out = ro.outline_file(f)
    assert "source: https://example.com/rival  (HTTP 200)" in out and "title: Rival guide" in out and "h1: Rival guide" in out
    assert "H2 [50 words] First part" in out and "H3 [31 words] Detail" in out and "H2 [" in out and "Second part" in out
    assert "total words:" in out and "dates found: 2026-12-10, 2026-11-30" in out and "WARNING" not in out
    assert "four four" not in out                                         # only the outline is printed, never the text


def test_outline_of_saved_html_reads_visible_text_only(tmp_path):
    f = tmp_path / "page.html"
    f.write_text(HTML)
    out = ro.outline_file(f)
    assert "title: Guide to alerts | Example" in out and "h1: Guide to alerts" in out
    assert "H2 [160 words] What an alert is" in out and "H3 [20 words] Types" in out
    assert "2026-03-02T10:00:00Z" in out and "June 5, 2026" in out
    m = re.search(r"total words: (\d+)", out)
    assert 215 <= int(m.group(1)) <= 230                                  # nav, footer and script words are not counted


def test_outline_warns_on_a_soft_404_and_on_a_shell(tmp_path):
    f = tmp_path / "gone.md"
    f.write_text("Source: https://example.com/x\nRead date: 2026-12-10\nHTTP status: 200\n\n# Page not found\n\nSorry.\n")
    assert "WARNING soft 404" in ro.outline_file(f)


class Resp(io.BytesIO):
    def __init__(self, body, status=200, url="https://example.com/rival", ctype="text/html; charset=utf-8"):
        super().__init__(body.encode())
        self.status, self._url, self.headers = status, url, {"Content-Type": ctype}

    def geturl(self):
        return self._url

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def opener_for(resp=None, error=None, seen=None):
    def op(req, timeout=None):
        if seen is not None:
            seen.append(req)
        if error is not None:
            raise error
        return resp
    return op


def test_a_url_is_fetched_once_saved_with_a_header_and_only_the_outline_is_printed(tmp_path):
    seen = []
    out = ro.outline_url("https://example.com/rival", save=str(tmp_path / "raw"), opener=opener_for(Resp(HTML), seen=seen), today=dt.date(2026, 12, 10))
    assert len(seen) == 1 and "Mozilla/5.0" in seen[0].headers["User-agent"] and "/" in seen[0].headers["User-agent"] and "@" not in seen[0].headers["User-agent"]
    files = list((tmp_path / "raw").glob("*.md"))
    assert [f.name for f in files] == ["2026-12-10-example-com-rival.md"]
    text = files[0].read_text()
    assert text.startswith("Source: https://example.com/rival\nRead date: 2026-12-10\nHTTP status: 200\nTitle: Guide to alerts | Example\nRead in full: yes (")
    assert "## What an alert is" in text and "alpha alpha" in text and "footer words" not in text
    assert "H2 [160 words] What an alert is" in out and "saved: " in out and "alpha alpha" not in out
    assert research.error_page_problem(text[:4096], "x.md") is None and saved.soft_error_problem(text, "x.md") is None   # the saved file passes `sources`


def test_a_redirect_is_recorded_and_no_save_says_so():
    out = ro.outline_url("https://example.com/old", opener=opener_for(Resp(HTML, url="https://example.com/new")))
    assert "not saved" in out


def test_403_and_429_stop_without_a_retry(tmp_path):
    for code in (403, 429):
        seen = []
        err = urllib.error.HTTPError("https://example.com/x", code, "no", {}, None)
        with pytest.raises(ro.OutlineError) as e:
            ro.outline_url("https://example.com/x", save=str(tmp_path / "raw"), opener=opener_for(error=err, seen=seen))
        assert e.value.code == 2 and f"HTTP {code}" in str(e.value) and "nothing was retried" in str(e.value).lower()
        assert len(seen) == 1 and not (tmp_path / "raw").exists()


def test_a_404_a_stock_error_and_a_pdf_are_clean_failures(tmp_path):
    with pytest.raises(ro.OutlineError) as e:
        ro.outline_url("https://example.com/x", opener=opener_for(error=urllib.error.HTTPError("u", 404, "nf", {}, None)))
    assert e.value.code == 1 and "404" in str(e.value) and "not a source" in str(e.value)
    with pytest.raises(ro.OutlineError) as e:
        ro.outline_url("https://example.com/x", opener=opener_for(error=urllib.error.URLError("timed out")))
    assert e.value.code == 1
    with pytest.raises(ro.OutlineError) as e:
        ro.outline_url("https://example.com/x.pdf", save=str(tmp_path / "raw"), opener=opener_for(Resp("%PDF-1.4", ctype="application/pdf")))
    assert "not a web page" in str(e.value) and not (tmp_path / "raw").exists()


def test_a_soft_404_from_a_server_is_warned_and_not_saved(tmp_path):
    body = "<html><head><title>Page not found</title></head><body><h1>Page not found</h1><p>Nothing here.</p></body></html>"
    out = ro.outline_url("https://example.com/gone", save=str(tmp_path / "raw"), opener=opener_for(Resp(body)), today=dt.date(2026, 12, 10))
    assert "WARNING soft 404" in out and "not saved" in out and not list((tmp_path / "raw").glob("*"))      # its own output must not fail `sources`


@pytest.mark.parametrize("url", ["https://www.example.com/blog/how-to-...", "https://example.com/a › b › c", "https://example.com/p…"])
def test_a_shortened_address_is_refused(url):
    with pytest.raises(ro.OutlineError) as e:
        ro.check_url(url)
    assert e.value.code == 2 and "shortened" in str(e.value)
    r = subprocess.run([sys.executable, str(ROOT / "kit" / "tools" / "research.py"), "outline", url], capture_output=True, text=True)
    assert r.returncode == 2 and "shortened" in r.stderr and r.stdout == ""


def test_not_a_web_address_and_the_projects_own_live_site_are_refused():
    with pytest.raises(ro.OutlineError):
        ro.check_url("ftp://example.com/x")
    with pytest.raises(ro.OutlineError) as e:
        ro.check_url("https://www.mysite.example/pricing", "mysite.example", "no-crawl")
    assert "no-crawl" in str(e.value)
    assert ro.check_url("https://rival.example/pricing", "mysite.example", "no-crawl")
    assert ro.check_url("https://www.mysite.example/pricing", "mysite.example", "crawl-ok")


def test_outline_through_the_growth_dispatcher(tmp_path):
    f = tmp_path / "rival.md"
    f.write_text(MD)
    r = subprocess.run([sys.executable, str(ROOT / "growth"), "research", "outline", str(f)], capture_output=True, text=True, cwd=tmp_path)
    assert r.returncode == 0 and "H2 [50 words] First part" in r.stdout, r.stderr
    assert "outline" in subprocess.run([sys.executable, str(ROOT / "growth"), "help", "--all"], capture_output=True, text=True, cwd=tmp_path).stdout


# ---- the depth checks --------------------------------------------------------------------------------------------------------
STATUS = lambda f: research.stage5_status(f)          # noqa: E731


def folder(tmp_path, stage5_files=5, kinds=("forum", "reviews"), status="done", rivals=(400, 400, 400), core_ok=True):
    raw = tmp_path / "research" / "raw"
    raw.mkdir(parents=True)
    links = []
    for i in range(stage5_files):
        name = f"{kinds[i % len(kinds)]}-{i}.md"
        (raw / name).write_text("Source: https://e.test/x\nHTTP status: 200\n\n" + "readers talk about it " * 40 + "\n")
        links.append(f"raw/{name}")
    (tmp_path / "research" / "stage-5-people.md").write_text(f"# Stage 5\nStatus: {status}\n" + "\n".join(f"| {l} |" for l in links) + "\n")
    s3 = []
    for i, w in enumerate(rivals):
        (raw / f"top-{i}.md").write_text(f"Source: https://e.test/top{i}\nRead date: 2026-12-10\nHTTP status: 200\n\n" + "word " * w)
        s3.append(f"| {i + 1} | Rival {i} | raw/top-{i}.md |")
    (tmp_path / "research" / "stage-3-top.md").write_text("# Stage 3\n\n| # | Page | File |\n|---|---|---|\n" + "\n".join(s3) + "\n\nShape: x\n")
    (tmp_path / "BRIEF.md").write_text("# Brief\n\n## Page to make\n\n| | |\n|---|---|\n| Page type to make | guide |\n| Core search | **stock alerts** (150 a month) |\n")
    title = "Turn Your Stock Alerts Into Texts" if core_ok else "Turn Your Monitor Emails Into Texts"
    (tmp_path / "page-draft.md").write_text(
        "# Page details\n\n| Detail | Value |\n|---|---|\n" f"| Title (H1) | {title} |\n| SEO title | Alerts by text |\n"
        f"| Meta description | {'Get stock alerts by text when a link goes down.' if core_ok else 'Get a text when a link goes down.'} |\n\n---\n\n"
        f"# {title}\n\n" + ("Stock alerts reach a phone as a text. " if core_ok else "A text reaches a phone. ") + "more words " * 30 + "\n")
    return tmp_path


def test_a_deep_folder_has_no_depth_problem_and_prints_the_summary(tmp_path):
    probs, notes, line = depth.depth_report(folder(tmp_path), STATUS)
    assert probs == [] and notes == []
    assert line == "depth: stage 5 5 sources / 2 kinds; top pages read in full 3 of 3; core search in title: yes"


def test_stage_5_with_too_few_sources_or_kinds_is_a_problem_when_done_and_a_note_when_partial(tmp_path):
    probs, _, line = depth.depth_report(folder(tmp_path / "a", stage5_files=4), STATUS)
    assert any("stage 5 links 4 saved sources of 2 kinds" in p for p in probs) and "stage 5 4 sources / 2 kinds" in line
    probs, _, _ = depth.depth_report(folder(tmp_path / "b", stage5_files=6, kinds=("forum",)), STATUS)
    assert any("6 saved sources of 1 kinds" in p for p in probs)
    probs, notes, _ = depth.depth_report(folder(tmp_path / "c", stage5_files=2, status="partial"), STATUS)
    assert not any("stage 5" in p for p in probs) and any("stage 5 links 2" in n and "allowed for now" in n for n in notes)


def test_the_kind_of_a_source_comes_from_its_name_or_the_line_that_links_it(tmp_path):
    kind = lambda n, line="": depth.kind_of(Path(n), line)             # noqa: E731
    assert kind("2026-12-10-forum-spiceworks.md") == "forum" and kind("g2-reviews.md") == "reviews"
    assert kind("2026-12-10-ahrefs-volume.md") == "volume" and kind("paa-us.md") == "paa" and kind("support-emails.md") == "email"
    assert kind("x.md", "| Reddit thread about alerts |") == "forum" and kind("misc.md") == ""


def test_thin_top_pages_get_a_note_and_more_than_half_a_problem(tmp_path):
    probs, notes, line = depth.depth_report(folder(tmp_path / "a", rivals=(400, 120, 400)), STATUS)
    assert probs == [] and any("top-1.md holds only 120 words" in n and "read in full?" in n for n in notes) and "2 of 3" in line
    probs, _, line = depth.depth_report(folder(tmp_path / "b", rivals=(400, 120, 80)), STATUS)
    assert any("2 of the 3 top pages" in p and "not read in full" in p for p in probs) and "1 of 3" in line


def test_a_stage_3_file_that_lists_more_pages_than_it_links_is_thin(tmp_path):
    f = folder(tmp_path, rivals=(400,))
    rows = "".join(f"| {n} | Rival {n} | no file |\n" for n in range(2, 6))
    p = f / "research" / "stage-3-top.md"
    p.write_text(p.read_text().replace("\n\nShape: x\n", "\n" + rows + "\nShape: x\n"))
    probs, notes, line = depth.depth_report(f, STATUS)
    assert any("4 of the 5 top pages" in x for x in probs) and any("lists 5 pages but links 1" in n for n in notes) and "1 of 5" in line


def test_no_stage_3_file_or_no_linked_page_is_a_problem(tmp_path):
    f = folder(tmp_path)
    (f / "research" / "stage-3-top.md").unlink()
    assert any("no stage 3 file" in p for p in depth.depth_report(f, STATUS)[0])
    (f / "research" / "stage-3-top.md").write_text("# Stage 3\nread them all, honest\n")
    assert any("links no saved raw page" in p for p in depth.depth_report(f, STATUS)[0])


def test_google_result_digests_are_not_counted_as_top_pages(tmp_path):
    f = folder(tmp_path, rivals=(400,))
    (f / "research" / "raw" / "google-us-core.md").write_text("Source: https://www.google.com/search?q=x\nHTTP status: 200\n\nshort\n")
    p = f / "research" / "stage-3-top.md"
    p.write_text(p.read_text() + "SERP: raw/google-us-core.md\n")
    assert depth.depth_report(f, STATUS)[2].split("; ")[1] == "top pages read in full 1 of 1"


def test_a_glob_in_the_stage_3_file_links_every_matching_page(tmp_path):
    f = folder(tmp_path, rivals=(400, 400, 400))
    (f / "research" / "stage-3-top.md").write_text("# Stage 3\nSaved pages: raw/top-*.md\n")
    assert depth.depth_report(f, STATUS)[2].split("; ")[1] == "top pages read in full 3 of 3"


def test_the_core_search_must_be_in_the_title_and_in_the_meta_or_the_opening(tmp_path):
    probs, _, line = depth.depth_report(folder(tmp_path / "a", core_ok=False), STATUS)
    assert any("'stock alerts' is not in the draft's title" in p for p in probs) and any("neither the meta description nor the first 100 words" in p for p in probs)
    assert line.endswith("core search in title: no")
    f = folder(tmp_path / "b")                                            # in the SEO title only, and in the meta
    d = (f / "page-draft.md").read_text().replace("| Title (H1) | Turn Your Stock Alerts Into Texts |", "| Title (H1) | Turn Emails Into Texts |")
    (f / "page-draft.md").write_text(d.replace("| SEO title | Alerts by text |", "| SEO title | Stock Alerts by Text |"))
    assert depth.depth_report(f, STATUS)[0] == []
    f = folder(tmp_path / "c")                                            # in the title but not the meta, and not the opening words
    d = (f / "page-draft.md").read_text().replace("Get stock alerts by text", "Get texts").replace("Stock alerts reach", "Texts reach")
    (f / "page-draft.md").write_text(d)
    probs = depth.depth_report(f, STATUS)[0]
    assert len(probs) == 1 and "neither the meta description nor the first 100 words" in probs[0]


def test_core_search_matching_ignores_case_small_words_and_a_plural_but_keeps_word_order():
    assert depth.has_phrase("Alert for the Stock", "stock alert") is False          # order kept
    assert depth.has_phrase("STOCK ALERTS: turn them into texts", "stock alerts")
    assert depth.has_phrase("A guide to the stock alert", "stock alerts")
    assert depth.has_phrase("Stock down alerts", "stock alerts") is False           # words side by side
    assert depth.has_phrase("How to send an SMS to the team", "send SMS team") is True  # small words ignored
    assert depth.core_search("| Core search | **stock alerts** (150 a month; page's top search) |") == "stock alerts"
    assert depth.core_search("| Core search | `how to cut noise` ; variants: x |") == "how to cut noise"
    assert depth.core_search("| Something | else |") == ""


def test_no_brief_or_no_core_row_is_a_note_not_a_problem(tmp_path):
    f = folder(tmp_path)
    (f / "BRIEF.md").write_text("# Brief\n\nnothing in a table\n")
    probs, notes, line = depth.depth_report(f, STATUS)
    assert probs == [] and any("no 'Core search' row" in n for n in notes) and line.endswith("core search in title: n/a")


def test_the_reader_check_prints_the_depth_line_before_the_verdict(tmp_path):
    f = folder(tmp_path)
    rows = [f"| Q{i} | q{i} text? | early | research/raw/forum-0.md | proven | {i} |" for i in range(1, 9)]
    (f / "research" / "reader-map.md").write_text(_map(rows=rows))
    r = subprocess.run([sys.executable, str(ROOT / "kit" / "tools" / "research.py"), "reader", str(f)], capture_output=True, text=True)
    lines = r.stdout.strip().splitlines()
    assert lines[-2].startswith("depth: stage 5 5 sources / 2 kinds; top pages read in full 3 of 3; core search in title: yes"), r.stdout
    assert r.returncode == 1 or lines[-1].startswith("reader map")


def test_a_thin_folder_fails_the_reader_check(tmp_path):
    f = folder(tmp_path, stage5_files=2, rivals=(100, 100, 100))
    rows = [f"| Q{i} | q{i} text? | early | research/raw/forum-0.md | proven | {i} |" for i in range(1, 9)]
    (f / "research" / "reader-map.md").write_text(_map(rows=rows))
    r = subprocess.run([sys.executable, str(ROOT / "kit" / "tools" / "research.py"), "reader", str(f)], capture_output=True, text=True)
    assert r.returncode == 1 and "problem: stage 5 links 2 saved sources" in r.stdout and "top pages are thin" in r.stdout.replace("thin or not saved", "thin")


# ---- pace, steps parity, site kind --------------------------------------------------------------------------------------------
def test_pace_prints_go_and_wait(tmp_path):
    from board_helpers import growth, make_project
    project = make_project(tmp_path, pacers={"google": {"min_s": 0.2, "max_s": 0.3, "robot_pause_s": 600}})
    r = growth(project, "pace", "google")
    assert r.returncode == 0 and r.stdout.startswith("GO:")
    r = growth(project, "pace", "google", "--max-wait", "0")
    assert r.returncode == 3 and re.match(r"WAIT \d+ s:", r.stdout)
    assert "WAIT" in PB and "--max-wait 0" in PB


def test_the_steps_are_the_playbooks_marked_block_everywhere(tmp_path):
    marked = re.search(r"(?s)<!--\s*growth-steps\s*-->(.*?)<!--\s*/growth-steps\s*-->", PB).group(1)
    in_file = [l for l in marked.splitlines() if re.match(r"^\d+\. ", l)]
    assert len(in_file) == 12 and all(len(l.replace("**", "")) <= 200 for l in in_file)     # none is cut at 200 characters
    assert len(playbook_lines.lines("deep-research")) == len(in_file)
    import front_door
    assert front_door.playbook_lines("deep-research") == playbook_lines.lines("deep-research")
    from test_research_gate import confirm_both, project
    from wizard_helpers import growth
    folder_, _ = project(tmp_path)
    confirm_both(tmp_path, folder_)
    r = growth(tmp_path, "tasks", "add", "Research a page", "redo it", "--playbook", "deep-research", cwd=folder_)
    assert r.returncode == 0, r.stderr + r.stdout
    shown = growth(tmp_path, "tasks", "show", r.stdout.strip().splitlines()[-1], cwd=folder_).stdout
    assert shown.count("[todo]") == len(in_file)


def test_site_kind_is_an_optional_key_of_the_project_template():
    import json
    t = json.loads((ROOT / "templates" / "project" / "growth.json").read_text())
    assert t["site_kind"] == "" and "Nothing fails when it is empty" in t["_site_kind"]
    assert "site_kind" in FLAT and "growth.json" in FLAT
