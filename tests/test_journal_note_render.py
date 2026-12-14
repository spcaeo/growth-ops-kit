"""A note due for a re-check is listed once on its page note (#120): it belongs under "Re-checks due", not again under
"Notes", where a reviewer reads it as a second entry that was never written."""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def jrun(proj, *args):
    env = {**os.environ, "GROWTH_PROJECT": str(proj), "PYTHONDONTWRITEBYTECODE": "1"}
    return subprocess.run([sys.executable, str(ROOT / "kit" / "tools" / "journal.py"), *args], capture_output=True,
                          text=True, env=env, cwd=proj, timeout=120)


def test_a_note_due_for_a_re_check_is_listed_once(demo_project):
    added = jrun(demo_project, "add", "--page", "/pricing", "--kind", "note", "--title", "Tiers need a second look",
                 "--text", "Compare the tiers again.", "--recheck", "2026-12-20")
    assert added.returncode == 0, added.stderr
    eid = added.stdout.strip().splitlines()[-1]
    rendered = jrun(demo_project, "render")
    assert rendered.returncode == 0, rendered.stderr

    note = (demo_project / "journal" / "pages" / "pricing.md").read_text()
    assert note.count(eid) == 1, note


def test_a_note_without_a_re_check_is_still_listed_under_notes(demo_project):
    added = jrun(demo_project, "add", "--page", "/pricing", "--kind", "note", "--title", "No re-check here",
                 "--text", "Just a note.")
    assert added.returncode == 0, added.stderr
    eid = added.stdout.strip().splitlines()[-1]

    note = (demo_project / "journal" / "pages" / "pricing.md").read_text()
    assert "## Notes" in note and note.count(eid) == 1, note
