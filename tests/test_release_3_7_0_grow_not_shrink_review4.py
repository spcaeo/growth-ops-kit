"""3.7.0 (#132) review fixes, round 4: an honest rewrite in fresh wording failed. A 1,000-word "Cold climate performance" with the same
facts in new words ("runs backwards for a minute to clear ice off the outside coil") replacing the 925-word live section failed as
"kept in name only" under its own heading, "not in the draft" under a new heading, and failed again with a Moved row; the message
asked for more words although the section was already longer than the live one, which pushes the writer to copy the old wording back.

Counting shared words cannot tell such a rewrite from padding (200 real words and 800 of filler score about the same). That grey zone
is now a warning, "check by reading", counted as kept: a person reads the section. It still fails under the floor (filler, text copied
from another section, 60 real words in 940 of filler) and when the section is shorter than the live one (gutted or thin)."""
import random

import research_growth as growth
from test_release_3_7_0_grow_not_shrink_review2 import draft, folder, honest, live_page, own, prose
from test_release_3_7_0_grow_not_shrink_review3 import about, cold, filler, fresh, merged

# "Cold climate performance" told again in new words: the same facts, a few of the topic's words (defrost, backup, snow, capacity)
REWORD = [
    "On the coldest winter nights the machine keeps going, though its output falls as the thermometer drops.",
    "Check the extended capacity chart for minus fifteen, not just the number printed in large type on the sales sheet.",
    "In damp, chilly weather ice forms on the outside coil, so the unit runs backwards for a minute to clear ice off the outside coil: a defrost.",
    "You may notice a cloud of vapour while it does this, which is normal and stops on its own after a short while.",
    "If ice stays on the coil all day long, or the clearing cycle never seems to finish, call a technician to have a look.",
    "A backup source of warmth covers the hardest hours: electric elements in the indoor cabinet, an old gas furnace, or wall heaters.",
    "Have the thermostat bring in that second source only when the outside air falls under the point you set with your installer.",
    "Drifts can bury the unit, so raise the outside cabinet on brackets well above where snow usually piles up in your yard.",
    "Clear the space around it after a storm so air can move freely through the fins and the fan can turn.",
    "A gusty corner makes no real difference to the reading the machine takes, but shelter keeps blowing powder out of the fan.",
    "Even in a deep freeze the machine still moves more warmth into the house than the electricity it takes from the wall.",
    "Bitter nights are when a unit that is too small shows its limits, and when one that fits the house quietly pays for itself.",
    "Ask the maker for the low temperature sheet and compare its numbers with the lowest temperature your town plans for, frost and all.",
    "Meltwater under the unit can refreeze, so a warmed tray or a drain line that stays open stops a ridge from building up.",
]
COLD = "Cold climate performance"
NEW_HEAD = "## Through the dark months"           # no word of the live heading or its own words


def reword(words: int, seed: int = 1) -> str:
    rnd, out = random.Random(seed), []
    while sum(len(s.split()) for s in out) < words:
        out.append(rnd.choice(REWORD))
    return " ".join(out)


def run(tmp_path, name: str, secs: list, moved: str = "", capsys=None):
    """(problems, warnings, the plain line, the exit code of `growth research depth-kept`)."""
    f = folder(tmp_path, name, draft(secs), moved=moved)
    problems, _, warns, line = growth.depth_kept_report(f)
    code = growth.main([str(f)])
    if capsys:
        capsys.readouterr()
    return problems, warns, line, code


def reads(warns: list[str]) -> list[str]:
    return [w for w in warns if w.startswith(f"check by reading: the live page's section '{COLD}'")]


# ---- the reviewer's rewrite, in its three forms: a warning, exit 0 -------------------------------------------------------------
def test_the_rewrite_is_in_new_words_and_longer_than_the_live_section():
    live_cold = growth.split_sections(live_page())[1][2]
    body = reword(1000)
    assert growth.page_words(body) > live_cold.words == 925
    assert not growth._grams(body) & growth._grams(live_cold.body)      # not one 4-word run of the live text


def test_a_rewrite_in_new_words_under_the_same_heading_is_checked_by_reading(tmp_path, capsys):
    problems, warns, line, code = run(tmp_path, "same-head", cold(reword(1000)), capsys=capsys)
    assert problems == [] and code == 0, problems
    assert "6 of 6 earning sections kept (1 to check by reading)" in line, line
    w = reads(warns)
    assert len(w) == 1 and f"is in the draft as '{COLD}' (1,0" in w[0], warns
    assert "A person reads it and confirms it still covers what the live section covered" in w[0], w[0]


def test_a_rewrite_in_new_words_under_a_new_heading_with_no_moved_row_is_checked_by_reading(tmp_path, capsys):
    problems, warns, line, code = run(tmp_path, "new-head", honest(skip=(2,)) + [(NEW_HEAD, reword(1000))], capsys=capsys)
    assert problems == [] and code == 0, problems
    assert "6 of 6 earning sections kept (1 to check by reading)" in line, line
    assert len(reads(warns)) == 1 and "'Through the dark months'" in reads(warns)[0], warns


def test_a_rewrite_in_new_words_under_a_new_heading_with_a_moved_row_is_checked_by_reading(tmp_path, capsys):
    moved = f"| {COLD} | Through the dark months |\n"
    problems, warns, line, code = run(tmp_path, "new-head-moved", honest(skip=(2,)) + [(NEW_HEAD, reword(1000))], moved=moved, capsys=capsys)
    assert problems == [] and code == 0, problems
    assert "6 of 6 earning sections kept (1 to check by reading)" in line and len(reads(warns)) == 1, (line, warns)


def test_200_real_words_and_800_of_filler_is_checked_by_reading_not_passed_in_silence(tmp_path):
    problems, warns, line, _ = run(tmp_path, "two-hundred", cold(prose(own(2), 200, 71) + " " + filler(800)))
    assert problems == [], problems
    assert len(reads(warns)) == 1 and "(1 to check by reading)" in line, (warns, line)


# ---- still a FAIL: under the floor, and shorter than the live section ----------------------------------------------------------
def test_filler_copied_text_and_60_real_words_in_940_of_filler_still_fail(tmp_path):
    for name, body in (("filler", filler(1000)), ("copied", prose(own(0), 1000, 72)), ("sixty", prose(own(2), 60, 71) + " " + filler(940))):
        problems, warns, line, code = run(tmp_path, name, cold(body))
        p = about(problems, COLD)
        assert len(p) == 1 and "kept in name only" in p[0] and code == 1, (name, problems)
        assert reads(warns) == [] and "to check by reading" not in line, (name, warns, line)


def test_a_short_rewrite_in_new_words_fails_and_asks_for_depth_in_the_writers_words(tmp_path):
    problems, warns, line, code = run(tmp_path, "short", cold(reword(400)))
    p = about(problems, COLD)
    assert len(p) == 1 and code == 1 and reads(warns) == [], (problems, warns)
    assert "it is shorter than the live section (" in p[0] and "words against 925) and only part of it can be matched" in p[0], p[0]
    assert "Give it the depth of the live section (its facts, steps and examples, in your words), or record a real cut" in p[0], p[0]
    assert "at least half of what the live section held" not in p[0], p[0]           # never "add the old words back"
    assert "(1 in name only)" in line, line


def test_a_short_rewrite_under_a_new_heading_is_still_not_in_the_draft(tmp_path):
    problems, *_ = run(tmp_path, "short-new-head", honest(skip=(2,)) + [(NEW_HEAD, reword(400))])
    p = about(problems, COLD)
    assert len(p) == 1 and "is not in the draft" in p[0], problems


def test_a_moved_row_to_a_section_the_draft_does_not_have_still_fails_with_its_own_message(tmp_path):
    problems, warns, *_ = run(tmp_path, "moved-missing", honest(skip=(2,)) + [(NEW_HEAD, reword(1000))], moved=f"| {COLD} | Gardening tips |\n")
    p = about(problems, COLD)
    assert len(p) == 1 and "the draft has no section called 'Gardening tips'" in p[0] and reads(warns) == [], (problems, warns)


# ---- honest work stays quiet -------------------------------------------------------------------------------------------------
def test_an_honest_rewrite_and_an_honest_merge_need_no_reading(tmp_path):
    for name, secs in (("honest", honest()), ("merge", [merged()] + honest(skip=(0, 1)))):
        problems, warns, line, _ = run(tmp_path, name, secs)
        assert problems == [] and "6 of 6 earning sections kept;" in line, (name, problems, line)
        assert not [w for w in warns if w.startswith("check by reading")], (name, warns)


def test_a_fresh_rewrite_that_was_passing_still_passes(tmp_path):
    problems, _, line, code = run(tmp_path, "fresh", cold(fresh(950)))
    assert problems == [] and code == 0 and "6 of 6 earning sections kept" in line, (problems, line)
