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
    assert (ROOT / "kit" / "VERSION").read_text().strip() == "3.5.0"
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
    assert "version: 0.4.0" in PB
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
        assert "reader-map.md" in t and "lessons" in t and "Stage 5" in t or "stage 5" in t, f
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


def make(tmp_path, mp=None, draft=None, stage5="# Stage 5\nWe read 6 threads.\n"):
    (tmp_path / "research" / "raw").mkdir(parents=True)
    (tmp_path / "research" / "raw" / "forum.md").write_text("Source: https://example.com\nRead: 2026-12-10 (HTTP 200)\nbody\n")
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
    assert r.returncode == 1 and "skipped or blocked" in r.stdout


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
    assert "note: stage-5-people.md says stage 5 was partial" in r.stdout
    r = run(make(tmp_path / "b", map_text(), stage5="# Stage 5\nStatus: blocked.\n"))
    assert r.returncode == 1 and "skipped or blocked" in r.stdout


def test_the_template_and_playbook_say_what_proven_means():
    assert "ASK this question" in research.READER_TEMPLATE and "does not mean the answer is sourced" in research.READER_TEMPLATE
    assert '"Proven" means the reader asks it' in FLAT and "partial" in FLAT
    assert "not that the answer is sourced" in (ROOT / "book" / "lessons.md").read_text()
