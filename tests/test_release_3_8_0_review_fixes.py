"""3.8.0 review fixes: every false alarm the independent review found stays quiet, and every true fault it listed is still caught.
Everything here is invented."""
import datetime as dt
import json
import subprocess
import sys

import pytest

import research
import research_editor as editor
import research_fresh as fresh
import research_rules as rules
import research_sections
import research_text as T
from test_release_3_8_0_editor_sweep import DETAILS, ROOT, TODAY, bad_draft, day, good_draft, joined, make, report, sweep_file


def find(text, cfg=None):
    return rules.find_rules(T.body_lines("# T\n\n" + text), cfg)


# ---- 1. the rule finder -------------------------------------------------------------------------------------------------------------------
NOT_RULES = ["Install Visual Studio Code to edit the page.", "Open Settings and click Add Forwarding Rule.", "Scan the QR Code on the table.",
             "Click Enter Your Promo Code.", "Set an Away Message Rule.", "We are a Personal Injury Law firm in Austin.", "Baker McKenzie Law Firm helps.",
             "Read our Customer Service Code Of Conduct.", "Use the Two-Pizza Rule.", "Circuit breakers must meet the electrical code.",
             "The SB 200 speaker and the AB 12 mixer.", "Act now, before the offer ends.", "Our office is at 12 Main St, Austin, Texas 78701.",
             "Mix the flour, add two eggs and bake for an hour.", "Plans start at a flat price per seat and include a free trial.", "The Golden Rule is to be kind.",
             "Follow the Code of Conduct."]


@pytest.mark.parametrize("text", NOT_RULES)
def test_ordinary_sentences_are_not_rule_sources(text):
    r = find(text)
    assert not r.found, (text, dict(r.laws), list(r.courts), list(r.citations))


@pytest.mark.parametrize("text", ["The Telemarketing Sales Rule is enforced by the FTC and the FCC.", "A Ninth Circuit ruling held it.", "The Circuit Court agreed.",
                                  "In Texas, SB 140 is a law.", "Bill HB 12 passed the legislature.", "The Mobile Consent Act (MCA) bars it.",
                                  "The Privacy Rule is a federal regulation and you must comply with it, see 45 CFR 164.502.",
                                  "The Consumer Data Code is a statute that carries a fine for each breach of the law."])
def test_real_rules_are_still_found(text):
    assert find(text).found, text


def test_a_weak_name_needs_a_rule_word_or_an_acronym_beside_it():
    assert not find("Open the Message Rule screen.").laws
    assert find("The Consumer Message Rule is a regulation you must follow.").laws
    assert find("The Consumer Message Code (CMC) is on the card.").laws


# ---- 2. dates -----------------------------------------------------------------------------------------------------------------------------
def test_a_month_written_with_a_dot_is_a_date():
    folder_text = good_draft().replace("Checked December 9, 2026.", "Checked Dec. 9, 2026.")
    assert [c["date"] for c in T.date_claims(T.body_lines(folder_text), TODAY)] == [dt.date(2026, 12, 9)]


def test_dec_9_with_a_dot_and_an_earlier_sweep_is_a_problem(tmp_path):
    folder = make(tmp_path, good_draft().replace("Checked December 9, 2026.", "Checked Dec. 9, 2026."))
    sweep_file(folder, swept="2026-12-01")
    assert "sweep ran 2026-12-01" in joined(report(folder)[0])


@pytest.mark.parametrize("sent", ["Checked Sept. 3, 2026.", "Checked Nov. 30, 2026.", "Checked Oct. 1, 2026.", "Checked Aug. 9, 2026."])
def test_every_short_month_reads_as_a_date(sent):
    assert len(T.date_claims(T.body_lines(DETAILS + "# T\n\n" + sent + "\n"), TODAY)) == 1


def test_numeric_dates_read_month_first_unless_the_day_cannot_be_a_month_or_the_market_says_otherwise():
    T.set_day_first(None)
    assert T.date_at("12/09/2026", 0, TODAY)[0] == dt.date(2026, 12, 9)
    assert T.date_at("25/11/2026", 0, TODAY)[0] == dt.date(2026, 11, 25)
    T.set_day_first({"market": {"country": "GB"}})
    try:
        assert T.date_at("12/09/2026", 0, TODAY)[0] == dt.date(2026, 9, 12)
    finally:
        T.set_day_first(None)
    assert T.DAY_FIRST is False


def test_an_amount_with_the_symbol_after_is_a_figure():
    assert editor._facts("The fine is 500 € for each text.", TODAY) == ["500 €"]


# ---- 3. the sweep cannot be passed with almost no work -----------------------------------------------------------------------------------
RAW = "Source: https://example.test/x\n\nThe text of the ruling. " + "It explains the reading of the rule at some length. " * 12


def with_change(tmp_path, cell_raw="research/raw/ruling.txt", handled="State laws add rules", why="", raw_file=True):
    folder = make(tmp_path, good_draft())
    if raw_file:
        (folder / "research" / "raw" / "ruling.txt").write_text(RAW)
    sweep_file(folder, changes=f"| A ruling | 2026-11-03 | {cell_raw} | {handled} | {why} |")
    return folder


def test_the_draft_or_the_brief_is_not_a_primary_text(tmp_path):
    for cell in ("page-draft.md", "BRIEF.md"):
        folder = with_change(tmp_path / cell.replace(".", "_"), cell_raw=cell)
        assert "no saved raw file under research/raw/" in joined(report(folder)[0]), cell


def test_a_file_outside_the_raw_folder_is_not_a_primary_text(tmp_path):
    folder = with_change(tmp_path, cell_raw="notes.md")
    (folder / "research" / "notes.md").write_text(RAW)
    assert "no saved raw file under research/raw/" in joined(report(folder)[0])


def test_a_raw_file_passes(tmp_path):
    assert not [p for p in report(with_change(tmp_path))[0] if "ruling" in p.lower()]


@pytest.mark.parametrize("handled", ["1", "e", "9", "section 9", "#", "x"])
def test_a_handled_in_cell_that_names_nothing_fails(tmp_path, handled):
    folder = with_change(tmp_path, handled=handled)
    assert "is not handled" in joined(report(folder)[0]), handled


@pytest.mark.parametrize("handled", ["State laws add rules", "state-laws-add-rules", "TO DO: State laws add rules", "State laws", "section 4", "Section 2"])
def test_a_handled_in_cell_that_names_a_real_heading_passes(tmp_path, handled):
    folder = with_change(tmp_path, handled=handled)
    assert "is not handled" not in joined(report(folder)[0]), handled


def test_a_why_not_must_be_a_sentence(tmp_path):
    assert "is not handled" in joined(report(with_change(tmp_path, handled="", why="no"))[0])
    assert "is not handled" not in joined(report(with_change(tmp_path / "b", handled="", why="it only covers calls"))[0])


def test_the_same_search_twice_counts_once_and_an_empty_finding_does_not_count(tmp_path):
    folder = make(tmp_path, good_draft())
    sweep_file(folder, searches=3, names=["MCA court ruling 2026", "MCA court ruling 2026", "Texas SB 140 attorney general opinion 2026"])
    p = joined(report(folder)[0])
    assert "2 distinct searches" in p and "needs 3" in p
    f = folder / "research" / "stage-6b-changes-sweep.md"
    sweep_file(folder)
    f.write_text(f.read_text().replace("| 2026-12-09 | nothing new found |", "| 2026-12-09 | |", 1))
    assert "2 distinct searches" in joined(report(folder)[0])


def test_a_search_with_a_date_that_is_not_one_does_not_count(tmp_path):
    folder = make(tmp_path, good_draft())
    sweep_file(folder)
    f = folder / "research" / "stage-6b-changes-sweep.md"
    f.write_text(f.read_text().replace("| 2026-12-09 | nothing new found |", "| yes | nothing new found |", 1))
    assert "2 distinct searches" in joined(report(folder)[0])


def test_every_law_and_place_needs_a_search_that_names_it(tmp_path):
    folder = make(tmp_path, good_draft())
    sweep_file(folder, names=["MCA court ruling 2026", "MCA court ruling 2025", "MCA news 2026"])
    p = joined(report(folder)[0])
    assert "no dated search names 'Texas', 'Florida'" in p
    sweep_file(folder, names=["MCA court ruling 2026", "Texas message rules 2026", "Florida message rules 2026"])
    assert "no dated search names" not in joined(report(folder)[0])


def test_a_place_is_covered_by_a_search_that_names_its_cited_law(tmp_path):
    folder = make(tmp_path, good_draft())
    sweep_file(folder, names=["MCA court ruling 2026", "SB 140 amendment 2026", "Fla. Stat. 501.059 amendment 2026"])
    assert "no dated search names" not in joined(report(folder)[0])


# ---- 4. the same list twice ---------------------------------------------------------------------------------------------------------------
def lists(text):
    return editor.repeated_lists(T.body_lines(text))


def test_two_tables_with_the_same_labels_and_different_numbers_are_not_a_repeat():
    t1 = "| Plan | Price |\n|---|---|\n" + "\n".join(f"| Plan {c} | ${10 + i} a month for the first seat |" for i, c in enumerate("ABCDEF"))
    t2 = "| Plan | Price |\n|---|---|\n" + "\n".join(f"| Plan {c} | ${90 + i} a month for the first seat |" for i, c in enumerate("ABCDEF"))
    assert lists(f"# T\n\n## One\n\n{t1}\n\n## Two\n\n{t2}\n") == []


def test_a_table_repeated_whole_is_a_note_not_a_problem():
    t = "| Plan | Price |\n|---|---|\n" + "\n".join(f"| Plan {c} | ${10 + i} a month for the first seat |" for i, c in enumerate("ABCDEF"))
    problems, notes = editor.repeated_lists_split(T.body_lines(f"# T\n\n## One\n\n{t}\n\n## Two\n\n{t}\n"))
    assert problems == [] and len(notes) == 1


def test_lists_of_short_labels_are_not_copied_text():
    a = "\n".join(f"- {w}" for w in "Price Rating Size Weight Color Brand".split())
    b = "\n".join(f"- {w}" for w in "Price Rating Size Weight Color Brand".split())
    assert lists(f"# T\n\n## One\n\n{a}\n\n## Two\n\n{b}\n") == []


def test_a_list_next_to_a_copy_box_is_still_a_repeat():
    assert any("copy box" in x for x in editor.repeated_lists(T.body_lines(bad_draft())))


# ---- 5. the same advice twice -------------------------------------------------------------------------------------------------------------
FILL = "## Background\n\n" + "A plain sentence about the background of this topic. " * 20 + "\n\n"          # a first section of its own, longer than a quick answer


def advice(text):
    return editor.repeated_advice(T.body_lines(text.replace("# T\n\n", "# T\n\n" + FILL, 1)))


def test_prose_that_repeats_a_limits_table_cell_is_not_advice_said_twice():
    text = ("# T\n\n## Limits\n\nThe tool sends one hundred messages in a minute and then slows the rest down.\n\n## Table\n\n| Limit | Value |\n|---|---|\n"
            "| Speed | The tool sends one hundred messages in a minute and then slows the rest down. |\n")
    assert advice(text) == []


def test_two_table_cells_are_never_compared():
    row = "Keep a dated record of every opt-out you receive and every consent you collect."
    text = f"# T\n\n## A\n\n| Step | Do |\n|---|---|\n| 1 | {row} |\n\n## B\n\n| Step | Do |\n|---|---|\n| 2 | {row} |\n"
    assert advice(text) == []


def test_an_instruction_in_prose_and_the_same_instruction_in_a_cell_is_still_advice_twice():
    text = ("# T\n\n## A\n\nThe safe default needs no answer: get consent for every text.\n\n## B\n\n| Step | Do |\n|---|---|\n| 1 | Get consent for every text. |\n")
    assert advice(text)


@pytest.mark.parametrize("name", ["Quick answer", "At a glance", "Summary", "TL;DR", "Key takeaways", "Short answer"])
def test_a_summary_section_says_the_page_again_on_purpose(name):
    text = f"# T\n\n## {name}\n\nKeep a dated record of every opt-out you receive and every consent you collect.\n\n## Records\n\nKeep a dated record of every opt-out you receive and every consent you collect.\n"
    assert advice(text) == []


def test_the_same_advice_in_two_body_sections_is_still_found():
    text = ("# T\n\n## A\n\nKeep a dated record of every opt-out you receive and every consent you collect.\n\n## B\n\nKeep a dated record of every opt-out you receive and every consent you collect.\n")
    assert advice(text)


# ---- 6. one date --------------------------------------------------------------------------------------------------------------------------
def claims(text):
    return sorted({c["date"].isoformat() for c in T.date_claims(T.body_lines(DETAILS + "# T\n\n" + text + "\n"), TODAY)})


@pytest.mark.parametrize("sent", ["The FCC confirmed on January 24, 2025 that the rule stands.", "As of January 27, 2025, the rule says a text needs consent.",
                                  "A court updated the order on March 3, 2025.", "The agency reviewed the rule on June 1, 2025 and kept it.",
                                  "Prices are correct as of March 2025 for the plan."])
def test_a_date_about_a_rule_is_not_a_check_date(sent):
    assert claims(sent) == [], sent


@pytest.mark.parametrize("sent,expect", [("Checked December 9, 2026.", ["2026-12-09"]), ("Last updated: Dec. 3, 2026.", ["2026-12-03"]),
                                         ("The US rules were checked on December 9, 2026.", ["2026-12-09"]), ("We last reviewed this page on December 2, 2026.", ["2026-12-02"]),
                                         ("As of December 3, 2026.", ["2026-12-03"]), ("This guide is up to date as of December 3, 2026.", ["2026-12-03"]),
                                         ("Everything here is as of December 3, 2026, and the US rules were checked again on December 9, 2026.", ["2026-12-03", "2026-12-09"])])
def test_a_date_about_the_page_is_a_check_date(sent, expect):
    assert claims(sent) == expect


def test_the_two_dates_of_the_bad_guide_are_still_a_problem():
    assert "2 different dates" in joined(editor.one_date_problems(T.body_lines(bad_draft()), TODAY))


def test_a_rule_date_beside_a_check_date_is_one_date(tmp_path):
    text = good_draft().replace("This is not legal advice.", "The FCC confirmed on January 24, 2025 that it stands. As of January 27, 2025, the rule says so.")
    assert editor.one_date_problems(T.body_lines(text), TODAY) == []


# ---- 7. the intro figures when the sentence also has a date ------------------------------------------------------------------------------
def test_a_figure_in_a_sentence_with_a_check_date_is_still_a_figure():
    text = DETAILS + "# T\n\nAs of January 2025, the TCPA fines $500 per text and the law dates from 1991.\n\n## Rules\n\nSome text here.\n"
    problems, _ = editor.intro_problems(T.body_lines(text), True, None, TODAY)
    assert "'$500'" in joined(problems) and "'1991'" in joined(problems) and "2025" not in joined(problems).replace("January 2025", "")


def test_a_written_date_is_not_a_figure():
    assert editor._facts("Checked December 9, 2026 and again on 2026-12-01.", TODAY) == []


# ---- 8. endings ---------------------------------------------------------------------------------------------------------------------------
def ending(tmp_path, body, shape="guide"):
    folder = make(tmp_path, DETAILS + "# T\n\nIntro line here.\n\n" + body, shape=shape)
    return editor.ending_problems(folder, T.body_lines((folder / "page-draft.md").read_text()))[0]


def test_get_started_in_the_middle_is_not_a_wrap_up(tmp_path):
    p = ending(tmp_path, "## Get started with the API\n\nCall it.\n\n## Limits\n\nThey exist.\n\n## Sources\n\n- [x](https://example.test)\n")
    assert any("no wrap-up" in x for x in p)


def test_a_wrap_up_before_the_faq_and_sources_passes(tmp_path):
    p = ending(tmp_path, "## Limits\n\nThey exist.\n\n## Next steps\n\nDo it.\n\n## FAQ\n\n### Why?\n\nBecause.\n\n## Sources\n\n- [x](https://example.test)\n")
    assert p == []


def test_a_wrap_up_before_other_body_sections_is_not_the_ending(tmp_path):
    p = ending(tmp_path, "## Next steps\n\nDo it.\n\n## Limits\n\nThey exist.\n\n## FAQ\n\n### Why?\n\nBecause.\n")
    assert any("no wrap-up" in x for x in p)


def test_questions_to_ask_a_vendor_is_not_a_faq(tmp_path):
    p = ending(tmp_path, "## Questions to ask a vendor\n\nAsk them.\n\n## Next steps\n\nDo it.\n")
    assert any("no FAQ" in x for x in p)


@pytest.mark.parametrize("h", ["FAQ", "FAQs", "Frequently asked questions", "Common questions", "Questions and answers"])
def test_these_headings_are_a_faq(tmp_path, h):
    p = ending(tmp_path, f"## Limits\n\nThey exist.\n\n## Next steps\n\nDo it.\n\n## {h}\n\n### Why?\n\nBecause.\n")
    assert not any("no FAQ" in x for x in p), h


# ---- 9. place searches use the place's own law --------------------------------------------------------------------------------------------
def test_a_place_search_names_the_law_cited_with_the_place():
    r = find("| Texas | A text counts as a solicitation (SB 140) under the state law |\n")
    assert r.place_cites == {"Texas": ["SB 140"]} or r.place_cites.get("Texas") == ["SB 140"]
    plan = fresh.plan(find("In Texas, the state law SB 140 bars it. In Florida, the state law Fla. Stat. 501.059 bars it."), "message rules", TODAY)
    assert "Texas SB 140 attorney general opinion 2026" in plan and "SB 140 amendment 2026" in plan
    assert "Texas message rules law 2026 new" in plan and "Texas attorney general opinion message rules 2026" in plan
    assert "Florida Fla. Stat. 501.059 attorney general opinion 2026" in plan


def test_a_place_with_no_cited_law_still_gets_two_searches():
    plan = fresh.plan(find("The Irish law bars it and carries a fine, and Ireland enforces it."), "message rules", TODAY)
    assert [x for x in plan if x.startswith("Ireland")] == ["Ireland regulator guidance message rules 2026", "Ireland message rules law 2026 new"]


# ---- 11. the brand file, 13. the save guard, 14. a draft with no H2 -----------------------------------------------------------------------
def test_a_brand_number_matches_whole_numbers_only():
    assert editor._in_brand("$500", "Our fine is $500 a day.")
    assert not editor._in_brand("$5", "Our fine is $500 a day.")
    assert not editor._in_brand("50%", "We grew 150% last year.")
    assert editor._in_brand("1991", "Founded in 1991.") and not editor._in_brand("1991", "Founded in 19910.")


def test_save_refuses_when_the_file_differs_in_any_way(tmp_path):
    folder = make(tmp_path, bad_draft())
    run = lambda *a: subprocess.run([sys.executable, str(ROOT / "growth"), "research", "sweep", str(folder), *a], capture_output=True, text=True)
    assert run("--save").returncode == 0
    f = folder / "research" / "stage-6b-changes-sweep.md"
    t = f.read_text()
    f.write_text(t.replace("Window: ", "Window: 1999-01-01 to 1999-02-02 "))                       # the Window line is not compared
    assert run("--save").returncode == 0
    f.write_text(t.replace("Status: open", "Status: done"))
    assert run("--save").returncode == 2 and "Status: done" in f.read_text()
    f.write_text(t + "\nMy own note.\n")
    assert run("--save").returncode == 2
    assert run("--save", "--force").returncode == 0 and "My own note" not in f.read_text()


def test_a_draft_with_no_h2_reads_only_its_first_two_paragraphs_for_intro_facts():
    body = "\n\n".join(["Paragraph one is plain.", "Paragraph two is plain too."] + [f"Later paragraph {i} says a fine of ${i}00 applies." for i in range(1, 6)])
    problems, notes = editor.intro_problems(T.body_lines(DETAILS + "# T\n\n" + body + "\n"), True, None, TODAY)
    assert problems == [] and notes == []


# ---- 15. research.py is small enough ------------------------------------------------------------------------------------------------------
def test_research_py_is_under_the_size_limit_and_still_exposes_the_moved_names():
    assert len((ROOT / "kit" / "tools" / "research.py").read_text().splitlines()) <= 950
    assert research.section_positions is research_sections.section_positions and research.draft_sections is research_sections.draft_sections
    assert research.section_positions("hero, 2", ["A", "B"]) == [0, 2]


# ---- 16. the regulator that stands with a law ---------------------------------------------------------------------------------------------
def test_a_regulator_in_the_same_paragraph_or_the_only_one_in_the_section_goes_with_the_law():
    r = find("The Mobile Consent Act (MCA) is the law that matters here.\nThe FCC writes the orders that apply it.")
    assert r.law_regulator.get("MCA") == "FCC"
    r2 = find("The FCC enforces the rules on calls.\n\nThe Mobile Consent Act (MCA) is a federal law about consent.")
    assert r2.law_regulator.get("MCA") == "FCC"
    plan = fresh.plan(r, "message rules", TODAY)
    assert "FCC MCA order 2026" in plan


def test_with_two_regulators_in_a_section_and_none_beside_the_law_the_plan_says_regulator():
    r = find("The FCC writes rules. The FTC enforces rules.\n\nThe Mobile Consent Act (MCA) is a federal law about consent.")
    assert "MCA" not in r.law_regulator
    assert "MCA regulator order 2026" in fresh.plan(r, "message rules", TODAY)
