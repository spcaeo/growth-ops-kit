"""3.5.0: reader-first research: the reader map (stage 5b), `growth research reader`, the reader review, the lessons file."""
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "kit" / "tools"))
import research  # noqa: E402
import update  # noqa: E402
import playbook_lines  # noqa: E402

PB = (ROOT / "book" / "playbooks" / "deep-research.md").read_text()
FLAT = " ".join(PB.split())


def test_release_3_5_0():
    # VERSION moves on with later releases; 3.6.0 has its own test
    text = (ROOT / "CHANGELOG.md").read_text()
    assert "## 3.5.0 - 2026-12-10" in text
    news = update.news_text(text, "3.4.2", upto="3.5.0")
    assert news.splitlines()[0] == "3.5.0 (2026-12-10)"
    assert [l.strip() for l in news.splitlines()[1:]] == [
        "- Research now maps the reader's questions in order before the brief",
        "- growth research reader checks the map and the draft against each other",
        "- An independent reader review reads the draft as the reader before the owner does",
        "- Each project keeps a lessons file that the next research run reads first",
    ], news


def test_the_playbook_is_reader_first():
    # the playbook version moves on with later releases (0.5.0 has its own test in test_release_3_6_0.py)
    for s in ("Stage 5b. The reader map", "Outline challenge", "Reader review", "research/lessons.md", "reader-map.md",
              "Stage 5 cannot be skipped", "Third review (10 Dec 2026)", "At least 5 saved sources", "growth research reader",
              "reader questions answered, in order: N of M"):
        assert s.lower() in FLAT.lower() or s in FLAT, s
    for kind in ("problem-aware", "solution-aware", "comparing", "ready to try"):
        assert kind in FLAT
    assert '"Reader and stage"' in FLAT and "Q ids" in FLAT


def test_the_steps_list_has_the_new_steps():
    steps = playbook_lines.lines("deep-research")
    assert len(steps) == 12
    assert any(s.startswith("7. Stage 5b. The reader map") for s in steps)
    assert steps[-1].startswith("12. Reader review") and "Stage 9" in steps[-2]
    assert "5b" in PB.split("## Run stages side by side")[1].split("## Steps")[0]


def test_the_docs_agree():
    for f in ("kit/skills/deep-research/SKILL.md", "book/prompts/research.md"):
        t = " ".join((ROOT / f).read_text().split())
        assert "reader-map.md" in t and "lessons" in t and ("Stage 5" in t or "stage 5" in t), f
    assert "13.6" in (ROOT / "book" / "lessons.md").read_text()
    for f in ("kit/skills/deep-research/SKILL.md", "book/prompts/research.md", "book/01-flow.md", "book/playbooks/README.md"):
        assert "nine stages" not in (ROOT / f).read_text(), f


# ---- the tool -------------------------------------------------------------------------------------------------------------
def _rows(n=8, proven=4, section=lambda i: str(i)):
    out = []
    for i in range(1, n + 1):
        label = "proven" if i <= proven else "likely"
        out.append(f"| Q{i} | question {i}? | early | research/raw/forum.md | {label} | {section(i)} |")
    return "\n".join(out)


def map_text(rows=None, stage="comparing - they already read two rival pages", drop=None):
    fields = {"Reader": "a fleet manager", "Buying stage": stage, "Worry": "missed deliveries", "Job": "tell drivers fast",
              "Objection": "too much setup", "Next step": "try it on one route"}
    lines = ["# Reader map", ""] + [f"- **{k}:** {v}" for k, v in fields.items() if k != drop] + [
        "", "| Q | Question (the reader's words) | When they ask it | Source | Label | Section |", "|---|---|---|---|---|---|",
        rows if rows is not None else _rows()]
    return "\n".join(lines) + "\n"


def draft_text(words=(100, 100, 100, 100), details=True):
    parts = []
    if details:
        parts += ["# Page details", "", "| Row | Value |", "|---|---|", "| Page type | guide |", "", "## NotASection", "---", ""]
    parts += ["# The page title", "intro words here"]
    for i, w in enumerate(words, 1):
        parts += [f"## Heading {i}", " ".join(["word"] * w), ""]
    return "\n".join(parts) + "\n"


STAGE5 = ("# Stage 5\nStatus: done\nWe read 6 sources: raw/forum-1.md, raw/forum-2.md, raw/forum-3.md, raw/reviews-1.md, raw/reviews-2.md.\n")


def make(tmp_path, mp=None, draft=None, stage5=STAGE5):
    """A page folder that passes the 3.6.0 depth checks (5 stage 5 sources of 2 kinds, three full rival pages); the tests change one thing."""
    raw = tmp_path / "research" / "raw"
    raw.mkdir(parents=True)
    (raw / "forum.md").write_text("Source: https://example.com\nRead: 2026-12-10 (HTTP 200)\nbody\n")
    for n in ("forum-1", "forum-2", "forum-3", "reviews-1", "reviews-2"):
        (raw / f"{n}.md").write_text("Source: https://example.com/x\nRead: 2026-12-10 (HTTP 200)\n\n" + "readers talk about it " * 40 + "\n")
    for i in range(3):
        (raw / f"top-rival-{i}.md").write_text(f"Source: https://example.com/rival{i}\nRead date: 2026-12-10\nHTTP status: 200\n\n" + "word " * 400)
    (tmp_path / "research" / "stage-3-top.md").write_text("# Stage 3\n\n| # | Page | File |\n|---|---|---|\n" + "".join(f"| {i + 1} | Rival {i} | raw/top-rival-{i}.md |\n" for i in range(3)))
    if stage5 is not None:
        (tmp_path / "research" / "stage-5-people.md").write_text(stage5)
    if mp is not None:
        (tmp_path / "research" / "reader-map.md").write_text(mp)
    if draft is not None:
        (tmp_path / "page-draft.md").write_text(draft)
    return tmp_path


def run(folder):
    return subprocess.run([sys.executable, str(ROOT / "kit" / "tools" / "research.py"), "reader", str(folder)],
                          capture_output=True, text=True)


def test_the_template_is_printed_and_is_not_a_passing_map():
    r = subprocess.run([sys.executable, str(ROOT / "kit" / "tools" / "research.py"), "reader", "--template"], capture_output=True, text=True)
    assert r.returncode == 0
    for s in ("Reader", "Buying stage", "Worry", "Job", "Objection", "Next step", "| Q | Question", "Label", "Section"):
        assert s in r.stdout
    assert "problem-aware" in r.stdout


def test_a_good_map_passes(tmp_path):
    r = run(make(tmp_path, map_text()))
    assert r.returncode == 0, r.stdout
    assert r.stdout.strip().splitlines()[-1] == "reader map OK: 8 questions, 0 answered in the draft"


def test_no_map_is_a_problem(tmp_path):
    r = run(make(tmp_path))
    assert r.returncode == 1 and "no reader map" in r.stdout


@pytest.mark.parametrize("field", research.FIELDS)
def test_a_missing_field_is_a_problem(tmp_path, field):
    r = run(make(tmp_path, map_text(drop=field)))
    assert r.returncode == 1 and f"no {field} line" in r.stdout


def test_a_bad_buying_stage_is_a_problem(tmp_path):
    r = run(make(tmp_path, map_text(stage="curious")))
    assert r.returncode == 1 and "buying stage must be one of" in r.stdout


def test_too_few_questions(tmp_path):
    r = run(make(tmp_path, map_text(rows=_rows(7))))
    assert r.returncode == 1 and "7 questions" in r.stdout and "at least 8" in r.stdout


def test_a_bad_label_and_a_missing_source_and_a_missing_label(tmp_path):
    rows = _rows().splitlines()
    rows[4] = "| Q5 | q? | late | research/raw/forum.md | sure | 5 |"
    rows[5] = "| Q6 | q? | late |  | likely | 6 |"
    rows[6] = "| Q7 | q? | late | research/raw/forum.md |  | 7 |"
    r = run(make(tmp_path, map_text(rows="\n".join(rows))))
    assert r.returncode == 1
    assert "Q5 has the Label 'sure'" in r.stdout and "Q6 has no Source" in r.stdout and "Q7 has no Label" in r.stdout


def test_a_source_file_that_does_not_exist(tmp_path):
    rows = _rows().replace("research/raw/forum.md", "research/raw/gone.md", 1)
    r = run(make(tmp_path, map_text(rows=rows)))
    assert r.returncode == 1 and "research/raw/gone.md, which does not exist" in r.stdout


def test_fewer_than_three_proven(tmp_path):
    r = run(make(tmp_path, map_text(rows=_rows(proven=2))))
    assert r.returncode == 1 and "only 2 questions are labelled proven" in r.stdout


def test_no_stage_5_file_or_a_blocked_one(tmp_path):
    r = run(make(tmp_path, map_text(), stage5=None))
    assert r.returncode == 1 and "no stage 5 file" in r.stdout


def test_a_blocked_stage_5_file(tmp_path):
    r = run(make(tmp_path, map_text(), stage5="# Stage 5\nStatus: blocked, the forums are closed.\n"))
    assert r.returncode == 1 and "Status: blocked" in r.stdout


def test_the_draft_is_mapped_to_the_map(tmp_path):
    mp = map_text(rows=_rows(8, section=lambda i: str((i + 1) // 2)))       # Q1,Q2 -> 1; Q3,Q4 -> 2; ... Q7,Q8 -> 4
    r = run(make(tmp_path, mp, draft_text()))
    assert r.returncode == 0, r.stdout
    assert r.stdout.strip().splitlines()[-1] == "reader map OK: 8 questions, 8 answered in the draft"
    assert "NotASection" not in r.stdout                                    # the Page details table is skipped


def test_a_section_can_be_named_by_its_heading(tmp_path):
    rows = _rows(8, section=lambda i: "heading 1" if i < 5 else "Heading 2")
    r = run(make(tmp_path, map_text(rows=rows), draft_text(words=(100, 100))))
    assert r.returncode == 0 and "8 answered" in r.stdout, r.stdout


def test_an_unanswered_question_is_a_problem(tmp_path):
    rows = _rows(8, section=lambda i: "" if i == 3 else "1")
    r = run(make(tmp_path, map_text(rows=rows), draft_text(words=(100,))))
    assert r.returncode == 1 and "Q3 is answered in no section" in r.stdout
    rows = _rows(8, section=lambda i: "9" if i == 3 else "1")               # points to no H2
    r = run(make(tmp_path / "x", map_text(rows=rows), draft_text(words=(100,))))
    assert r.returncode == 1 and "Q3 is answered in no section" in r.stdout


def test_filler_over_15_percent_is_a_problem_and_under_is_a_note(tmp_path):
    rows = _rows(8, section=lambda i: "1")
    r = run(make(tmp_path, map_text(rows=rows), draft_text(words=(432, 568))))
    assert r.returncode == 1 and "serves no reader question: 568 words" in r.stdout and "hold 57%" in r.stdout
    r = run(make(tmp_path / "x", map_text(rows=rows), draft_text(words=(900, 100))))
    assert r.returncode == 0 and "note: section 2 'Heading 2' serves no reader question: 100 words" in r.stdout


def test_an_answer_out_of_order_is_only_a_note(tmp_path):
    rows = _rows(8, section=lambda i: "2" if i == 1 else "1")
    r = run(make(tmp_path, map_text(rows=rows), draft_text(words=(100, 100))))
    assert r.returncode == 0, r.stdout
    assert "note: Q2 is answered in section 1, earlier" in r.stdout


def test_a_draft_without_the_details_table_is_read_from_its_first_h2(tmp_path):
    rows = _rows(8, section=lambda i: "1")
    r = run(make(tmp_path, map_text(rows=rows), draft_text(words=(100,), details=False)))
    assert r.returncode == 0 and "8 answered" in r.stdout


def test_a_folder_that_is_not_there():
    r = subprocess.run([sys.executable, str(ROOT / "kit" / "tools" / "research.py"), "reader", "/nope/nothing"], capture_output=True, text=True)
    assert r.returncode != 0


def test_proven_with_only_a_facts_file_is_a_note(tmp_path):
    rows = _rows().splitlines()
    rows[1] = "| Q2 | q? | early | research/stage-6-facts.md | proven | |"
    folder = make(tmp_path, map_text(rows="\n".join(rows)))
    (folder / "research" / "stage-6-facts.md").write_text("facts\n")
    r = run(folder)
    assert r.returncode == 0, r.stdout
    assert "note: Q2 is labelled proven" in r.stdout and "a sourced answer is not enough" in r.stdout
    assert "Q1 is labelled proven" not in r.stdout                           # a raw file is evidence the reader asks
    t = (folder / "research" / "reader-map.md").read_text().replace("research/stage-6-facts.md", "research/stage-6-facts.md, research/raw/forum.md")
    (folder / "research" / "reader-map.md").write_text(t)
    assert "Q2 is labelled proven" not in run(folder).stdout


def test_a_partial_stage_5_is_allowed_with_a_note(tmp_path):
    r = run(make(tmp_path, map_text(), stage5="# Stage 5\nStatus: partial. Every forum blocked automated reads; tries in research/raw/tries.md.\n"))
    assert r.returncode == 0, r.stdout
    assert "note: stage-5-people.md says Status: partial" in r.stdout
    r = run(make(tmp_path / "b", map_text(), stage5="# Stage 5\nStatus: blocked.\n"))
    assert r.returncode == 1 and "Status: blocked" in r.stdout


def test_the_template_and_playbook_say_what_proven_means():
    assert "ASK this question" in research.READER_TEMPLATE and "does not mean the answer is sourced" in research.READER_TEMPLATE
    assert '"Proven" means the reader asks it' in FLAT and "partial" in FLAT
    assert "not that the answer is sourced" in (ROOT / "book" / "lessons.md").read_text()


# ---- fixes from a live trial ------------------------------------------------------------------------------------------------
def test_the_label_is_the_first_word_and_the_rest_is_a_note(tmp_path):
    rows = _rows().splitlines()
    rows[0] = "| Q1 | q? | early | research/raw/forum.md | Proven (small group) | 1 |"
    rows[1] = "| Q2 | q? | early | research/raw/forum.md | proven that it is asked; the answer is in stage 6 | 1 |"
    rows[2] = "| Q3 | q? | early | research/raw/forum.md | **likely**, from two threads | 1 |"
    r = run(make(tmp_path, map_text(rows="\n".join(rows))))
    assert r.returncode == 0, r.stdout
    rows[3] = "| Q4 | q? | early | research/raw/forum.md | sure thing | 1 |"
    r = run(make(tmp_path / "b", map_text(rows="\n".join(rows))))
    assert r.returncode == 1 and "Q4 has the Label 'sure'" in r.stdout


def test_a_source_resolves_against_research_the_page_folder_then_the_project(tmp_path):
    proj = tmp_path / "proj"
    folder = proj / "deliverables" / "page-a"
    make(folder, map_text())
    (proj / "growth.json").write_text("{}")
    (proj / "research" / "raw").mkdir(parents=True)
    (proj / "research" / "raw" / "pj.md").write_text("x\n")
    (folder / "extra.md").write_text("x\n")
    (folder / "research" / "stage-1-who.md").write_text("x\n")
    rows = _rows().splitlines()
    rows[0] = "| Q1 | q? | e | raw/forum.md | proven | 1 |"                                # relative to research/
    rows[1] = "| Q2 | q? | e | extra.md | proven | 1 |"                                     # relative to the page folder
    rows[2] = "| Q3 | q? | e | research/raw/pj.md | proven | 1 |"                           # relative to the project
    rows[3] = "| Q4 | q? | e | research/raw/forum.md | proven | 1 |"                        # relative to the page folder
    rows[4] = "| Q5 | q? | e | research/raw/forum.md, stage-1-who.md; research/raw/pj.md + extra.md | likely | 1 |"
    r = run(folder)
    assert r.returncode == 0, r.stdout
    (folder / "research" / "reader-map.md").write_text(map_text(rows="\n".join(rows)))
    r = run(folder)
    assert r.returncode == 0, r.stdout


def test_every_source_in_a_cell_is_checked(tmp_path):
    rows = _rows().splitlines()
    rows[0] = "| Q1 | q? | e | research/raw/forum.md, research/raw/gone-1.md; research/raw/gone-2.md + research/raw/forum.md | proven | 1 |"
    r = run(make(tmp_path, map_text(rows="\n".join(rows))))
    assert r.returncode == 1
    assert "research/raw/gone-1.md, which does not exist" in r.stdout and "research/raw/gone-2.md, which does not exist" in r.stdout
    assert r.stdout.count("which does not exist") == 2


def test_stage_5_status_is_read_from_its_line_not_from_free_text(tmp_path):
    text = STAGE5 + "Two forums were blocked by a robot check; one thread was skipped as off topic.\n"
    r = run(make(tmp_path, map_text(), stage5=text))
    notes = [l for l in r.stdout.splitlines() if l.startswith("note:") and "Shape" not in l]       # the missing Shape line has its own note (3.6.0)
    assert r.returncode == 0 and not notes, r.stdout
    r = run(make(tmp_path / "b", map_text(), stage5="# Stage 5\nWe read 6 threads. Nothing was blocked.\n"))
    assert r.returncode == 0 and "no 'Status: done | partial | blocked' line" in r.stdout
    r = run(make(tmp_path / "c", map_text(), stage5="# Stage 5\n" + "line\n" * 16 + "Status: blocked\n"))      # line 18: too late to count
    assert r.returncode == 0 and "no 'Status:" in r.stdout
    r = run(make(tmp_path / "d", map_text(), stage5="**Status:** BLOCKED\n"))
    assert r.returncode == 1 and "Status: blocked" in r.stdout


def test_hero_and_several_sections_in_one_cell(tmp_path):
    rows = _rows(8, section=lambda i: {1: "hero", 2: "0", 3: "intro, 2", 4: "top", 5: "1 + 2", 6: "2, 1", 7: "hero and 1", 8: "9, 2"}[i])
    r = run(make(tmp_path, map_text(rows=rows), draft_text(words=(100, 100))))
    assert r.returncode == 0, r.stdout
    assert "8 answered" in r.stdout
    r = run(make(tmp_path / "b", map_text(rows=_rows(8, section=lambda i: "9, 10" if i == 8 else "hero")), draft_text(words=(100,))))
    assert r.returncode == 1 and "Q8 is answered in no section" in r.stdout          # no listed section exists


def test_order_notes_use_the_first_section_and_only_adjacent_inversions(tmp_path):
    # Q1->hero, Q2->3, Q3->1, Q4->2, Q5->2: only Q3 (1 < 3) is lower than the question before it; Q4 is not (2 > 1)
    sections = {1: "hero", 2: "3", 3: "1", 4: "2", 5: "2, 1", 6: "2", 7: "3", 8: "3"}
    r = run(make(tmp_path, map_text(rows=_rows(8, section=lambda i: sections[i])), draft_text(words=(100, 100, 100))))
    assert r.returncode == 0, r.stdout
    order = [l for l in r.stdout.splitlines() if "(order)" in l]
    assert len(order) == 1 and order[0].startswith("note: Q3 ") and "section 1" in order[0]


def test_order_notes_are_capped_at_five(tmp_path):
    # sections 6,5,6,5,...: Q2, Q4, Q6, Q8 are inversions (4, under the cap)
    seq = {1: 6, 2: 5, 3: 6, 4: 5, 5: 6, 6: 5, 7: 6, 8: 5}
    r = run(make(tmp_path, map_text(rows=_rows(8, section=lambda i: str(seq[i]))), draft_text(words=(100,) * 6)))
    assert len([l for l in r.stdout.splitlines() if "(order)" in l]) == 4 and "more questions answered out of order" not in r.stdout
    rows = [f"| Q{i} | q? | e | research/raw/forum.md | proven | {s} |" for i, s in
            enumerate([6, 5, 4, 3, 2, 1, 6, 5, 4, 3, 2, 1], 1)]               # 12 questions, 10 inversions
    r = run(make(tmp_path / "b", map_text(rows="\n".join(rows)), draft_text(words=(100,) * 6)))
    assert len([l for l in r.stdout.splitlines() if "(order)" in l]) == 5
    assert "note: and 5 more questions answered out of order" in r.stdout


# ---- fixes from the review -----------------------------------------------------------------------------------------------
def test_a_web_address_in_a_source_is_not_a_missing_file(tmp_path):
    rows = _rows().splitlines()
    rows[0] = "| Q1 | q? | e | https://forum.example.com/thread/123.html | proven | 1 |"
    rows[1] = "| Q2 | q? | e | research/raw/forum.md, https://forum.example.com/a/b.md?x=1 | proven | 1 |"
    r = run(make(tmp_path, map_text(rows="\n".join(rows))))
    assert r.returncode == 0 and "does not exist" not in r.stdout, r.stdout


def test_stage_5_skipped_and_unknown_status(tmp_path):
    r = run(make(tmp_path, map_text(), stage5="Status: skipped\n"))
    assert r.returncode == 1 and "Status: skipped" in r.stdout
    r = run(make(tmp_path / "b", map_text(), stage5="Status: complete\n"))
    assert r.returncode == 0 and "Status 'complete', which is not one of done, partial, blocked" in r.stdout


def test_buying_stage_spelling_and_the_template_placeholder(tmp_path):
    assert run(make(tmp_path, map_text(stage="Problem aware - they search the symptom"))).returncode == 0
    assert run(make(tmp_path / "b", map_text(stage="ready-to-try"))).returncode == 0
    r = run(make(tmp_path / "c", map_text(stage="[problem-aware | solution-aware | comparing | ready to try] - [evidence]")))
    assert r.returncode == 1 and "still the template's [placeholder]" in r.stdout


def test_page_details_without_a_rule_and_fenced_headings_are_not_sections(tmp_path):
    draft = "# Page details\n\n| Row | Value |\n|---|---|\n| Type | guide |\n\n# Title\n## First\nwords\n```\n## not a heading\n```\n## Second\nwords\n"
    assert [h for h, _ in research.draft_sections(draft)] == ["First", "Second"]
    assert [h for h, _ in research.draft_sections("---\ntitle: x\n---\n# Page details\n| a |\n\n## First\nw\n")] == ["First"]


def test_a_hero_order_note_says_the_hero(tmp_path):
    rows = _rows(8, section=lambda i: "2" if i == 1 else "hero" if i == 2 else "1")
    r = run(make(tmp_path, map_text(rows=rows), draft_text(words=(100, 100))))
    assert "note: Q2 is answered in the hero, earlier" in r.stdout
