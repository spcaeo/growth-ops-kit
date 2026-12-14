"""3.7.0 (#132) review fixes, round 3, on the realistic 6,250-word heat pump guide of round 2 (6 sections that earn 1,400 impressions
each). Two ways the check was wrong:
  1. an honest merge with no Moved table failed: "What a heat pump costs" and "Sizing a heat pump for your home" merged into one
     1,900-word section; the cost heading took all 1,900 words and sizing got none. A draft section now gives each live section at most
     what it needs and passes the rest on, by how much of each one's text it holds;
  2. thin content under a kept heading passed: the heading "Cold climate performance" over 1,000 words of generic filler, over 60 real
     words and 940 of filler, or over text copied from another section. A heading match now counts only the part that is really the
     live section's text, the same test words and Moved rows already had. A rewrite in new sentences that uses the topic's words passes."""
import random

import research_growth as growth
from test_release_3_7_0_grow_not_shrink_review2 import draft, folder, honest, keyword_line, live_page, own, prose


def about(problems: list[str], head: str) -> list[str]:
    """The problems about one live section (not those that only name it as where another one went)."""
    return [p for p in problems if p.startswith(f"the live page's section '{head}'")]

FILLER = ("Heat pumps are a popular choice for many homeowners today. Every home is different, so the right answer depends on your "
          "situation and your needs. It is always worth talking to a professional before you decide. ").split()

# A rewrite of "Cold climate performance" in completely new sentences: it still uses the topic's own words (defrost, backup, capacity).
FRESH = [
    "When the air outside drops well below zero, a modern unit keeps working, but its output falls as the night gets colder.",
    "Look at the HSPF figure and the capacity table at minus fifteen, not only the headline rating printed on the brochure.",
    "Ice builds up on the outdoor coil in damp winter weather, so the unit runs a short defrost cycle and you may see steam rising.",
    "That steam is normal; a defrost that never ends, or a thick block of ice that stays all day, means a technician should look.",
    "A backup source covers the coldest hours: electric resistance strips inside the air handler, an existing furnace, or baseboard heaters.",
    "Set the thermostat so the backup only starts when the outdoor temperature falls below the balance point you agreed with the installer.",
    "Snow matters too: raise the outdoor unit on a stand above the usual snow line and keep it clear of drifts after a storm.",
    "Wind chill does not change what the machine sees, since it measures air temperature, but a sheltered spot keeps the fan out of gusts.",
    "The coefficient of performance stays above one even in deep cold, so the unit still delivers more heat than the power it draws.",
    "Subzero nights are when an undersized system shows its limits, and when a well matched one quietly earns its keep.",
    "Ask for the manufacturer's cold weather data sheet, and check the capacity it promises at your region's design temperature.",
    "Plan for icing on the base pan: a heated pan or a drain that cannot freeze stops meltwater from turning into a ridge of ice.",
    "Frost on the panels in the morning is expected; the controls clear it, then return to heating within a few minutes.",
    "If you keep an old furnace as a backup, a dual fuel thermostat decides which source is cheaper for each hour of the day.",
]


def filler(words: int) -> str:
    out = []
    while len(out) < words:
        out += FILLER
    return " ".join(out[:words])


def fresh(words: int, seed: int = 3) -> str:
    rnd, out = random.Random(seed), []
    while sum(len(s.split()) for s in out) < words:
        out.append(rnd.choice(FRESH))
    return " ".join(out)


MERGED_HEAD = "Cost, sizing and what you will pay"


def merged(sizing_words: int | None = None) -> tuple[str, str]:
    """The cost and sizing sections merged under one heading, 1,900 words; all the sizing content, or only `sizing_words` of it."""
    if sizing_words is None:
        return f"## {MERGED_HEAD}", prose(own(0, 0.7) + own(1), 1900, 700)
    return f"## {MERGED_HEAD}", prose(own(0), 1900 - sizing_words, 702) + " " + prose(own(1), sizing_words, 703)


def cold(body: str) -> list:
    return honest(skip=(2,)) + [("## Cold climate performance", body)]


# ---- 1. an honest merge keeps both sections, with or without a Moved table ----------------------------------------------------
def test_an_honest_merge_of_two_earning_sections_with_no_moved_table_keeps_both(tmp_path):
    secs = [merged()] + honest(skip=(0, 1))
    problems, _, _, line = growth.depth_kept_report(folder(tmp_path, "merge", draft(secs)))
    assert problems == [], problems
    assert "6 of 6 earning sections kept" in line, line
    moved = f"| What a heat pump costs | {MERGED_HEAD} |\n| Sizing a heat pump for your home | {MERGED_HEAD} |\n"
    problems, _, _, line = growth.depth_kept_report(folder(tmp_path, "merge-moved", draft(secs), moved=moved))
    assert problems == [] and "6 of 6 earning sections kept" in line, (problems, line)


def test_the_words_passed_on_count_only_for_the_text_that_is_really_there(tmp_path):
    # the merge holds only 60 words of the sizing section: the rest of the 1,900 words is cost text, so sizing is kept in name only
    problems, _, _, line = growth.depth_kept_report(folder(tmp_path, "merge-thin", draft([merged(60)] + honest(skip=(0, 1)))))
    p = about(problems, "Sizing a heat pump for your home")
    assert len(p) == 1 and "kept in name only" in p[0] and "6 of 6" not in line, (problems, line)
    assert about(problems, "What a heat pump costs") == [], problems
    # a real cost section with one line of the sizing section's keywords keeps cost, not sizing, with or without a Moved row
    secs = [("## What a heat pump costs", prose(own(0), 1900, 701) + "\n\n" + keyword_line(1))] + honest(skip=(0, 1))
    for name, mv in (("keywords", ""), ("keywords-moved", "| Sizing a heat pump for your home | What a heat pump costs |\n")):
        problems, _, _, line = growth.depth_kept_report(folder(tmp_path, name, draft(secs), moved=mv))
        assert len(about(problems, "Sizing a heat pump for your home")) == 1 and about(problems, "What a heat pump costs") == [], (name, problems)


def test_the_kept_in_name_only_message_points_at_the_moved_table_before_the_cuts_table(tmp_path):
    problems, *_ = growth.depth_kept_report(folder(tmp_path, "merge-thin", draft([merged(60)] + honest(skip=(0, 1)))))
    p = about(problems, "Sizing a heat pump for your home")[0]
    assert "If you merged or moved it, name where in the brief's Moved table" in p, p
    assert p.index("Moved table") < p.index("Cuts table"), p


# ---- 2. thin content under a kept heading ------------------------------------------------------------------------------------
def test_a_kept_heading_over_generic_filler_fails(tmp_path):
    problems, _, _, line = growth.depth_kept_report(folder(tmp_path, "filler", draft(cold(filler(1000)))))
    p = about(problems, "Cold climate performance")
    assert len(p) == 1 and "kept in name only: live 925 words -> draft 0" in p[0], problems
    assert "the draft has 1,000 words there, but only about 0 of them are its own text" in p[0], p[0]
    assert "5 of 6 earning sections kept (1 in name only)" in line, line


def test_a_kept_heading_over_60_real_words_and_940_of_filler_fails(tmp_path):
    problems, _, _, line = growth.depth_kept_report(folder(tmp_path, "sixty", draft(cold(prose(own(2), 60, 71) + " " + filler(940)))))
    p = about(problems, "Cold climate performance")
    assert len(p) == 1 and "kept in name only" in p[0] and "(1 in name only)" in line, (problems, line)


def test_a_kept_heading_over_text_copied_from_another_section_fails(tmp_path):
    # the cost section's text (contractor, quote, financing) under the cold climate heading: its own words are the cost section's
    copied = prose(own(0), 1000, 72)
    problems, _, _, line = growth.depth_kept_report(folder(tmp_path, "copied", draft(cold(copied))))
    p = about(problems, "Cold climate performance")
    assert len(p) == 1 and "kept in name only: live 925 words -> draft 0" in p[0], problems
    assert about(problems, "What a heat pump costs") == [], problems


def test_a_rewrite_in_fresh_wording_with_the_topics_own_words_passes(tmp_path):
    body = fresh(950)
    live_cold = growth.split_sections(live_page())[1][2]
    assert not growth._grams(body) & growth._grams(live_cold.body)        # not one 4-word run of the live section's text
    problems, _, _, line = growth.depth_kept_report(folder(tmp_path, "fresh", draft(cold(body))))
    assert problems == [], problems
    assert "6 of 6 earning sections kept" in line, line
    # the same fresh rewrite under a new heading, found by its words only
    secs = honest(skip=(2,)) + [("## When winter really bites", body)]
    problems, _, _, line = growth.depth_kept_report(folder(tmp_path, "fresh-new-head", draft(secs)))
    assert problems == [] and "6 of 6 earning sections kept" in line, (problems, line)


def test_holds_scores_the_text_under_a_heading_not_the_heading():
    lsecs = growth.split_sections(live_page())[1]
    owns = growth.own_words(lsecs)

    def score(body: str) -> float:
        d = growth.Section("Cold climate performance", 2)
        d.lines = [body]
        return growth.holds(owns[2], lsecs[2], d)
    assert score(filler(1000)) == 0.0
    assert score(prose(own(0), 1000, 72)) == 0.0                      # another section's text
    assert score(prose(own(2), 60, 71) + " " + filler(940)) < 0.3
    assert score(fresh(950)) > 0.5
    assert score(prose(own(2, 0.7), 950, 502)) == 1.0                  # an honest rewrite from most of its own words
