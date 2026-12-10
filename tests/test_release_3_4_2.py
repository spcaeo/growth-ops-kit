"""3.4.2: the brief and the draft say on top which page type to make, and why; no YAML block on the draft."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "kit" / "tools"))
import update  # noqa: E402

PB = (ROOT / "book" / "playbooks" / "deep-research.md").read_text()


def test_release_3_4_2():
    # VERSION moves on with later releases; 3.5.0 has its own test
    news = update.news_text((ROOT / "CHANGELOG.md").read_text(), "3.4.1", upto="3.4.2")
    assert news.splitlines()[0] == "3.4.2 (2026-12-10)"
    assert [l.strip() for l in news.splitlines()[1:]] == [
        "- The brief and the draft now say on top which page type to make, and why",
    ], news


def test_the_playbook_asks_for_readable_tops():
    flat = " ".join(PB.split())
    assert "version: 0." in PB   # the playbook moves on with later releases
    assert 'Open the brief with a "Page to make" table' in flat and "the page type to make" in flat
    assert 'Open the draft with a "Page details" table, not a YAML block' in flat
    for f in ("kit/skills/deep-research/SKILL.md", "book/prompts/research.md"):
        t = " ".join((ROOT / f).read_text().split())
        assert '"Page to make" table' in t, f
