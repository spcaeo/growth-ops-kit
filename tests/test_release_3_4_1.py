"""3.4.1: a page folder keeps only the brief and the page draft on top; the rest goes in research/."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "kit" / "tools"))
import update  # noqa: E402
import playbook_lines  # noqa: E402

PB = (ROOT / "book" / "playbooks" / "deep-research.md").read_text()


def test_release_3_4_1():
    # VERSION moves on with later releases; 3.4.2 has its own test
    text = (ROOT / "CHANGELOG.md").read_text()
    news = update.news_text(text, "3.4.0", upto="3.4.1")
    assert news.splitlines()[0] == "3.4.1 (2026-12-10)"
    assert [l.strip() for l in news.splitlines()[1:]] == [
        "- A page folder now shows only the brief and the page draft on top",
    ], news


def test_the_playbook_keeps_only_brief_and_draft_on_top():
    flat = PB.replace("\n", " ")
    assert "version: 0." in PB   # the playbook moves on with later releases; 3.5.0 has its own test
    assert "`deep-research/` folder" not in PB and "deliverables/<row>/deep-research/" not in PB
    assert "only the two files the    owner reads, `BRIEF.md`" in flat or "`BRIEF.md` (stage 8) and `page-draft.md` (stage 9)" in flat
    assert "`research/old-version/`" in PB and "growth research sources research/raw" in PB
    assert "only BRIEF.md and page-draft.md on top" in playbook_lines.lines("deep-research")[0]


def test_the_skill_and_prompt_agree():
    for f in ("kit/skills/deep-research/SKILL.md", "book/prompts/research.md"):
        t = (ROOT / f).read_text().replace("\n", " ")
        assert "`research/`" in t and "`BRIEF.md`" in t and "`page-draft.md`" in t, f
        assert "`deep-research/` in the page" not in t, f
