"""3.3.0: deep research before writing, the kit keeps itself up to date, work runs side by side."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "kit" / "tools"))
import update  # noqa: E402


def test_release_3_3_0():
    assert (ROOT / "kit" / "VERSION").read_text().strip() == "3.3.0"
    text = (ROOT / "CHANGELOG.md").read_text()
    assert "## 3.3.0 - 2026-12-09" in text and "## Unreleased" not in text


def test_the_3_3_0_whats_new_names_the_update_and_how_to_turn_it_off():
    text = (ROOT / "CHANGELOG.md").read_text()
    news = update.news_text(text, "3.2.0", upto="3.3.0")
    assert "updates itself" in news and "deep-research" in news
    section = text.split("## 3.3.0 - 2026-12-09", 1)[1].split("\n## ", 1)[0]
    assert "growth update --off" in section and "GROWTH_AUTO_UPDATE=0" in section and "growth wizard --repair" in section
