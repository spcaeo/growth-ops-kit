"""3.7.0 (#132): a rebuild must leave the page worth more than before. The draft is judged against the live page it replaces (its
earning sections must still be there, every cut needs a data reason) and against the winning range of the top pages."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

import research
import research_growth as growth

ROOT = Path(__file__).resolve().parent.parent
TOPICS = ["crown cost", "root canal recovery", "veneer lifespan", "implant timeline", "whitening options", "bridge versus implant",
          "dentist insurance coverage", "gum disease signs", "braces for adults", "wisdom tooth removal", "night guard fitting", "sensitive teeth causes"]
LOW_VALUE = ["Our clinic history", "Meet the team"]


def para(topic: str, n: int, tag: str) -> str:
    """n words about a topic; the words are made unique by the tag so one section never repeats another's text."""
    words = [f"{topic.split()[0]}{tag}w{i}" for i in range(n)]
    return " ".join(words)


def live_page(words_each=640, with_low=True):
    parts = ["# The complete dental guide", "Intro " + para("intro", 100, "i")]
    for i, t in enumerate(TOPICS):
        parts += [f"## {t.title()}", f"This section is about {t}. " + para(t, words_each, f"L{i}")]
    if with_low:
        for i, t in enumerate(LOW_VALUE):
            parts += [f"## {t}", para("history", 300, f"X{i}")]
    return "\n\n".join(parts)


def draft_page(keep=TOPICS, words_each=100, extra="", tag="L"):
    """A draft whose sections hold the live sections' own words (an honest draft keeps the section's content; a body with none of
    them is filler under a kept heading)."""
    parts = ["# Page details", "", "| Detail | Value |", "|---|---|", "| Title (H1) | The complete dental guide |", "", "---", "",
             "# The complete dental guide", "Short answer. " + para("answer", 50, "a")]
    for i, t in enumerate(keep):
        parts += [f"## {t.title()}", f"What to know about {t}. " + para(t, words_each, f"{tag}{TOPICS.index(t)}" if t in TOPICS else f"D{i}")]
    return "\n\n".join(parts) + extra


def record(folder: Path, queries):
    (folder / "research").mkdir(exist_ok=True)
    (folder / "research" / "page-record.json").write_text(json.dumps({"schema": 1, "page": "/guide/", "key": "page",
        "search": {"queries": [{"query": q, "clicks": c, "impressions": i, "position": 5} for q, c, i in queries]}}))


def stage3(folder: Path, sizes, shape=""):
    raw = folder / "research" / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    rows = []
    for i, w in enumerate(sizes):
        (raw / f"top-{i}.md").write_text(f"Source: https://e.test/top{i}\nRead date: 2026-12-10\nHTTP status: 200\n\n" + "word " * w)
        rows.append(f"| {i + 1} | https://e.test/top{i} | raw/top-{i}.md |")
    (folder / "research" / "stage-3-top.md").write_text("# Stage 3\n\n| # | Page | File |\n|---|---|---|\n" + "\n".join(rows) + (f"\n\nShape: {shape}\n" if shape else "\n"))


def make(tmp_path, draft, live=None, sizes=(6500, 8000, 9500, 11000), queries=None, brief_extra="", shape=""):
    f = tmp_path
    (f / "research").mkdir(exist_ok=True)
    (f / "page-draft.md").write_text(draft)
    (f / "BRIEF.md").write_text("# Brief\n\n## Page to make\n\n| | |\n|---|---|\n| Page type to make | guide |\n"
                                + (f"| Shape | {shape} |\n" if shape else "") + brief_extra)
    if live is not None:
        (f / "research" / "old-version").mkdir(exist_ok=True)
        (f / "research" / "old-version" / "page.md").write_text(live)
    if sizes:
        stage3(f, sizes, shape)
    if queries is None:
        queries = [(t, 5, 900) for t in TOPICS]
    record(f, queries)
    return f


def report(f):
    return growth.depth_kept_report(f)


def test_a_9000_word_live_page_rebuilt_as_1800_words_fails_and_names_what_was_lost(tmp_path):
    f = make(tmp_path, draft_page(keep=TOPICS[:6], words_each=250), live=live_page(words_each=700))
    problems, notes, warns, line = report(f)
    text = "\n".join(problems)
    assert any("fewer than the live page" in p and "winning range" in p for p in problems), text
    lost = [p for p in problems if "earns searches" in p and "is not in the draft" in p]
    assert len(lost) == 6, text                                                               # the six sections that were dropped
    assert any("'Gum Disease Signs'" in p and "'gum disease signs' (900 impressions)" in p for p in lost), text
    thin = [p for p in problems if "kept in name only: live 70" in p and "-> draft 25" in p]
    assert len(thin) == 6, text                                                               # the six that kept their heading, not their depth
    assert "growth: live " in line and "-> draft 1," in line and "0 of 12 earning sections kept (6 in name only)" in line, line


def test_a_cuts_table_for_low_value_sections_does_not_excuse_a_missing_earning_section(tmp_path):
    cuts = ("\n\n## Cuts\n\n| Section | Words | Reason | Data |\n|---|---|---|---|\n"
            "| Our clinic history | 300 | no search wants it | 0 impressions in 90 days |\n| Meet the team | 300 | said again in section 4 | said again in the contact fold |\n"
            "| Veneer lifespan | 640 | thin | none |\n")
    f = make(tmp_path, draft_page(keep=[t for t in TOPICS if t != "veneer lifespan"], words_each=640), live=live_page(), brief_extra=cuts)
    problems, notes, warns, line = report(f)
    assert len(problems) == 1 and "'Veneer Lifespan'" in problems[0] and "does not excuse it" in problems[0], problems
    assert "11 of 12 earning sections kept" in line and "2 cuts with reasons" in line


def test_a_draft_that_keeps_the_earning_sections_and_stays_in_the_winning_range_passes(tmp_path):
    cuts = ("\n\n## Cuts\n\n| Section | Words | Reason | Data |\n|---|---|---|---|\n"
            "| Our clinic history | 300 | not what a reader came for | 0 impressions in 90 days |\n| Meet the team | 300 | on the About page | said again on /about/ |\n")
    f = make(tmp_path, draft_page(words_each=680), live=live_page(), brief_extra=cuts)
    problems, notes, warns, line = report(f)
    assert problems == [], problems
    assert line.startswith("growth: live ") and "12 of 12 earning sections kept; 2 cuts with reasons; 0 of 12 headings are questions" in line, line
    assert "winning range 8,000-9,500" in line


def test_a_section_moved_under_another_heading_still_counts_as_kept(tmp_path):
    draft = draft_page(keep=[t for t in TOPICS if t != "crown cost"], words_each=640)
    draft = draft.replace("## Veneer Lifespan", "## Veneer Lifespan and Crown Cost in One Place\n\n" + para("crown cost", 640, "L0"))   # both sections' words
    f = make(tmp_path, draft, live=live_page(with_low=False))
    assert [p for p in report(f)[0] if "earns searches" in p] == []


def test_a_cut_without_a_data_reason_fails_and_with_one_passes(tmp_path):
    base = draft_page(words_each=640)
    f = make(tmp_path, base, live=live_page())
    problems, *_ = report(f)
    assert len(problems) == 2 and all("no Cuts row" in p or "not in the draft" in p for p in problems)           # both low-value sections, no table
    weak = "\n\n## Cuts\n\n| Section | Words | Reason | Data |\n|---|---|---|---|\n| Our clinic history | 300 | feels off | |\n| Meet the team | 300 | boring | trust me |\n"
    w = tmp_path / "w"
    w.mkdir()
    problems, *_ = report(make(w, base, live=live_page(), brief_extra=weak))
    assert len(problems) == 2 and all("has no data reason" in p for p in problems), problems


def test_a_draft_shorter_than_the_live_page_but_inside_the_winning_range_is_only_a_note(tmp_path):
    f = make(tmp_path, draft_page(words_each=560), live=live_page(words_each=700, with_low=False), sizes=(5000, 6500, 8000, 9000))
    problems, notes, warns, line = report(f)
    assert problems == [], problems
    assert any("fewer than the live page" in n and "inside the winning range" in n for n in notes), notes


def test_a_shape_that_is_short_by_nature_is_judged_by_the_winning_range_only(tmp_path):
    live = "# What is a dental crown\n\n## What a crown is\n\n" + para("crown", 150, "L") + "\n\n## What it is made of\n\n" + para("material", 100, "M")
    draft = draft_page(keep=["what a crown is", "what it is made of"], words_each=60)
    f = make(tmp_path, draft, live=live, sizes=(120, 160, 220, 300), shape="definition", queries=[("what a crown is", 3, 400), ("what it is made of", 0, 40)])
    problems, notes, warns, line = report(f)
    assert problems == [], problems
    assert not any("fewer than the live page" in x for x in problems + notes)


def test_more_than_half_of_the_headings_as_questions_is_a_warning_and_an_faq_does_not_count(tmp_path):
    qs = ["How much does a crown cost?", "What is a root canal?", "Why do veneers chip?", "Is whitening safe?", "Can adults get braces?"]
    parts = ["# Page details", "", "| D | V |", "|---|---|", "| Title (H1) | T |", "", "---", "", "# Title"]
    for i, q in enumerate(qs):
        parts += [f"## {q}", para("x", 80, f"Q{i}")]
    f = make(tmp_path, "\n\n".join(parts), live=None)
    warns = report(f)[2]
    warns = [w for w in warns if "H2 headings" in w]
    assert len(warns) == 1 and "5 of the draft's 5 H2 headings" in warns[0] and "FAQ" in warns[0]
    faq = ["# Page details", "", "| D | V |", "|---|---|", "| Title (H1) | T |", "", "---", "", "# Title", "## Crown cost", para("c", 80, "a"),
           "## Frequently asked questions", "### How long does it last?", "x " * 20, "### Is it painful?", "y " * 20]
    f2 = tmp_path / "f2"
    f2.mkdir()
    make(f2, "\n\n".join(faq), live=None)
    assert [w for w in report(f2)[2] if "H2 headings" in w] == []
    assert growth.question_counts("\n".join(faq), 0)[2:] == (0, 1)               # the FAQ's own questions are left out of the line too


def test_a_help_article_is_exempt_from_the_question_warning(tmp_path):
    parts = ["# Page details", "", "| D | V |", "|---|---|", "| Title (H1) | T |", "", "---", "", "# Title"]
    for i, q in enumerate(["How do I reset my password?", "What if I have no email?", "Why is my code late?"]):
        parts += [f"## {q}", para("x", 80, f"Q{i}")]
    f = make(tmp_path, "\n\n".join(parts), live=None, shape="help-article", sizes=(100, 150, 200, 250))
    assert [w for w in report(f)[2] if "H2 headings" in w] == []


def test_a_new_page_is_judged_by_the_winning_range_as_a_warning_and_needs_no_live_copy(tmp_path):
    f = make(tmp_path, draft_page(keep=TOPICS[:3], words_each=100), live=None)
    problems, notes, warns, line = report(f)
    assert problems == [] and any("under the low end of the winning range" in w for w in warns), warns
    assert line.startswith("growth: new page") and "winning range 8,000-9,500" in line


def test_without_a_winning_range_the_shrink_is_a_note_not_a_verdict(tmp_path):
    f = make(tmp_path, draft_page(keep=TOPICS, words_each=100), live=live_page(with_low=False), sizes=None)
    problems, notes, warns, line = report(f)
    assert not [p for p in problems if "fewer than the live page" in p]
    assert any("no winning range is known" in n for n in notes) and "no winning range" in line


def test_the_searches_can_come_from_a_stage_2_table_when_there_is_no_record(tmp_path):
    f = make(tmp_path, draft_page(keep=TOPICS[1:], words_each=640), live=live_page(with_low=False))
    (f / "research" / "page-record.json").unlink()
    (f / "research" / "stage-2-search.md").write_text("# Stage 2\n\n| Query | Clicks | Impressions | Position |\n|---|---|---|---|\n| crown cost | 12 | 800 | 4.2 |\n| unrelated | 0 | 2 | 40 |\n")
    problems, *_ = report(f)
    assert len(problems) == 1 and "Crown Cost" in problems[0] and "800 impressions" in problems[0]


def test_a_search_with_no_impressions_protects_nothing(tmp_path):
    f = make(tmp_path, draft_page(keep=TOPICS[1:], words_each=640), live=live_page(with_low=False), queries=[("crown cost", 0, 2)])
    assert [p for p in report(f)[0] if "earns searches" in p] == []


def test_the_live_page_can_be_saved_html(tmp_path):
    html = "<html><body><nav>Menu words here</nav><main><h1>Guide</h1>" + "".join(
        f"<h2>{t.title()}</h2><p>{para(t, 640, f'H{i}')}</p>" for i, t in enumerate(TOPICS)) + "</main><footer>Footer</footer></body></html>"
    f = make(tmp_path, draft_page(keep=TOPICS[:-1], words_each=640, tag="H"), live=None)
    (f / "research" / "old-version").mkdir()
    (f / "research" / "old-version" / "page.html").write_text(html)
    lost = [p for p in report(f)[0] if "earns searches" in p]
    assert len(lost) == 1 and "Sensitive Teeth Causes" in lost[0]


# ---- through the commands ------------------------------------------------------------------------------------------------
def run(args):
    return subprocess.run([sys.executable, str(ROOT / "kit" / "tools" / "research.py"), *args], capture_output=True, text=True)


def test_growth_research_depth_kept_prints_one_line_and_the_exit_code(tmp_path):
    f = make(tmp_path, draft_page(keep=TOPICS[:6], words_each=250), live=live_page())
    r = run(["depth-kept", str(f)])
    assert r.returncode == 1 and r.stdout.strip().splitlines()[-1].startswith("growth: live ") and "problem: " in r.stdout
    ok = tmp_path / "ok"
    ok.mkdir()
    make(ok, draft_page(words_each=640), live=live_page(with_low=False))
    r = run(["depth-kept", str(ok)])
    assert r.returncode == 0 and "12 of 12 earning sections kept" in r.stdout
    assert run(["depth-kept", str(tmp_path / "nope")]).returncode != 0


def test_the_reader_check_runs_it_and_prints_the_line_before_the_depth_line(tmp_path):
    f = make(tmp_path, draft_page(keep=TOPICS[:6], words_each=250), live=live_page())
    rows = [f"| Q{i} | q{i} text? | early | research/raw/top-0.md | proven | {i} |" for i in range(1, 9)]
    (f / "research" / "reader-map.md").write_text("# Map\n\nReader: r\nBuying stage: s\nWorry: w\nJob: j\nObjection: o\n\n"
                                                  "| Q | Question (the reader's words) | When they ask it | Source | Label | Section |\n|---|---|---|---|---|---|\n" + "\n".join(rows) + "\n")
    out = run(["reader", str(f)])
    lines = out.stdout.strip().splitlines()
    assert out.returncode == 1 and any(l.startswith("problem: the live page's section") for l in lines), out.stdout
    assert lines[-3].startswith("growth: live ") and lines[-2].startswith("depth: "), out.stdout


def test_a_section_that_earns_searches_is_never_filler(tmp_path):
    f = make(tmp_path, draft_page(words_each=300), live=None)
    (f / "research" / "page-record.json").unlink()
    record(f, [("crown cost", 5, 900)])
    rows = [f"| Q{i} | q{i} text? | early | x | proven | 2 |" for i in range(1, 9)]
    (f / "research" / "reader-map.md").write_text("# Map\n\n| Q | Question | When | Source | Label | Section |\n|---|---|---|---|---|---|\n" + "\n".join(rows) + "\n")
    problems, notes, n_q, answered = research.reader_draft_report(f)
    share = [p for p in problems if "serve no reader question" in p]
    assert share, problems                                    # the 11 other sections are still filler
    assert any("'Crown Cost' earns searches but no reader question names it" in n for n in notes), notes
    assert not any("section 1 'Crown Cost' serves no reader question" in n for n in notes)
    assert "move, merge or deepen" in share[0] and "Cuts table" in share[0]


def test_the_command_is_listed():
    assert "depth-kept" in (ROOT / "kit" / "tools" / "research.py").read_text()
