"""3.8.0 second review: passive rule dates, missed stamps, pricing and comparison pages, a place's own law, UI names, thin raw files, summary sections,
the day-first setting, and the one regulator on the page. Everything here is invented."""
import datetime as dt

import pytest

import research_editor as editor
import research_fresh as fresh
import research_rules as rules
import research_text as T
from test_release_3_8_0_editor_sweep import DETAILS, TODAY, good_draft, joined, make, report, sweep_file


def claims(text):
    return sorted({c["date"].isoformat() for c in T.date_claims(T.body_lines(DETAILS + "# T\n\n" + text + "\n"), TODAY)})


def find(text, cfg=None):
    return rules.find_rules(T.body_lines("# T\n\n" + text), cfg)


# ---- 1. a passive about a rule is not a check date -------------------------------------------------------------------------------------------
@pytest.mark.parametrize("sent", ["The revocation rule was confirmed by the FCC on April 7, 2025.", "Florida's law was updated on July 1, 2025.", "The rule was updated in April 2025.",
                                  "The statute has been updated on March 3, 2025.", "The order was reviewed by the court on May 5, 2025."])
def test_a_passive_about_a_rule_is_not_a_check_date(sent):
    assert claims(sent) == [], sent


def test_a_stamp_beside_rule_dates_is_one_date():
    text = good_draft().replace("This is not legal advice.", "The revocation rule was confirmed by the FCC on April 7, 2025. Florida's law was updated on July 1, 2025. The rule was updated in April 2025.")
    assert editor.one_date_problems(T.body_lines(text), TODAY) == []


@pytest.mark.parametrize("sent", ["This guide was last reviewed on Dec 9, 2026.", "The rules here were updated on Dec 9, 2026.", "This page was checked on December 9, 2026.",
                                  "The US rules were checked on December 9, 2026.", "We last verified everything on Dec 9, 2026."])
def test_a_passive_whose_subject_is_the_page_is_a_check_date(sent):
    assert claims(sent) == ["2026-12-09"], sent


# ---- 2. stamps that were missed --------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("sent", ["Fact-checked December 9, 2026.", "Fact checked Dec 9, 2026.", "Information current as of Dec. 9, 2026.", "Our team reviewed it on Dec 9, 2026.",
                                  "Our editors verified everything on Dec 9, 2026."])
def test_these_stamps_count(sent):
    assert claims(sent) == ["2026-12-09"], sent


def test_a_missed_stamp_with_another_date_is_a_problem():
    text = good_draft().replace("Checked December 9, 2026.", "Fact-checked December 9, 2026. Information current as of Dec. 3, 2026.")
    assert "2 different dates" in joined(editor.one_date_problems(T.body_lines(text), TODAY))


# ---- 3. pricing and comparison pages ---------------------------------------------------------------------------------------------------------
def feature_list(n):
    return "\n".join(f"- {x}" for x in [f"Send up to {n} texts a month with the shared number", "Keep every contact in one shared inbox", "Reply from the web app or the phone app",
                                          "Add teammates with their own logins and roles", "Export every conversation to a spreadsheet", "Get support by email on weekdays"])


def test_plan_feature_lists_that_differ_by_a_number_are_not_a_problem():
    text = f"# T\n\n## Starter\n\n{feature_list(500)}\n\n## Growth\n\n{feature_list(5000)}\n"
    problems, notes = editor.repeated_lists_split(T.body_lines(text))
    assert problems == []


def test_one_feature_table_per_vendor_with_different_values_is_not_a_repeat():
    def table(vals):
        return "| Feature | Included |\n|---|---|\n" + "\n".join(f"| {f} with a plain description of it | {v} |" for f, v in zip("ABCDEF", vals))
    text = f"# T\n\n## Vendor one\n\n{table(['Yes', 'No', 'Yes', 'No', 'Yes', 'No'])}\n\n## Vendor two\n\n{table(['No', 'Yes', 'No', 'Yes', 'No', 'Yes'])}\n"
    problems, notes = editor.repeated_lists_split(T.body_lines(text))
    assert problems == [] and notes == []


def test_the_same_list_in_two_sections_is_a_note():
    text = f"# T\n\n## One\n\n{feature_list(500)}\n\n## Two\n\n{feature_list(500)}\n"
    problems, notes = editor.repeated_lists_split(T.body_lines(text))
    assert problems == [] and notes and "Fine when each section needs its own full list" in notes[0]


def test_a_list_printed_again_in_a_copy_box_or_as_a_table_is_a_problem():
    text = f"# T\n\n## One\n\n{feature_list(500)}\n\n## Two\n\n```text\n" + "\n".join(f"[ ] {x[2:]}" for x in feature_list(500).splitlines()) + "\n```\n"
    assert editor.repeated_lists_split(T.body_lines(text))[0]
    rows = "| Feature | Note |\n|---|---|\n" + "\n".join(f"| {x[2:]} | yes |" for x in feature_list(500).splitlines())
    assert editor.repeated_lists_split(T.body_lines(f"# T\n\n## One\n\n{feature_list(500)}\n\n## Two\n\n{rows}\n"))[0]


def test_the_editor_report_carries_the_list_note(tmp_path):
    folder = make(tmp_path, DETAILS + f"# T\n\nIntro text here.\n\n## One\n\n{feature_list(500)}\n\n## Two\n\n{feature_list(500)}\n\n## Next steps\n\nPick a plan.\n")
    problems, notes = editor.editor_report(folder, TODAY)
    assert not [p for p in problems if "repeats the list" in p] and [n for n in notes if "repeats the list" in n]


# ---- 4. a place's own law --------------------------------------------------------------------------------------------------------------------
def test_two_places_in_one_sentence_each_keep_their_own_law():
    r = find("Florida (Fla. Stat. 501.616(6)) and Oklahoma (15 O.S. 775C.4) both bar it under state law.")
    assert r.place_cites["Florida"] == ["Fla. Stat. 501.616(6)"] and r.place_cites["Oklahoma"] == ["15 O.S. 775C.4"]
    plan = fresh.plan(r, "message rules", TODAY)
    assert "Oklahoma 15 O.S. 775C.4 attorney general opinion 2026" in plan and "Florida Fla. Stat. 501.616(6) attorney general opinion 2026" in plan
    assert not any("Oklahoma Fla." in x for x in plan)


def test_a_bill_number_goes_to_the_nearest_place_name():
    r = find("Both Florida and Oklahoma law bars it, see SB 140 in Oklahoma and Fla. Stat. 501.616(6) in Florida.")
    assert r.place_cites["Oklahoma"] == ["SB 140"] and r.place_cites["Florida"] == ["Fla. Stat. 501.616(6)"]


def test_a_citation_that_names_its_place_adds_the_place():
    r = find("Under state law a text needs consent, see RCW 19.86.020 and 15 O.S. 775C.4.")
    assert r.place_cites == {"Washington": ["RCW 19.86.020"], "Oklahoma": ["15 O.S. 775C.4"]} and list(r.places) == ["Washington", "Oklahoma"]


# ---- 9. names that are a company's own setting, long-form law names -----------------------------------------------------------------------------
@pytest.mark.parametrize("text", ["The Away Message Rule must comply with your team policy.", "Enable the Smart Routing Rule to meet compliance needs.",
                                  "Our Data Retention Rule covers our legal needs.", "Please enable the Data Retention Rule today.", "Our office is on Circuit Court Road.",
                                  "Park on Circuit Court Street by the entrance."])
def test_company_settings_and_streets_are_not_laws_or_courts(text):
    r = find(text)
    assert not r.found, (text, dict(r.laws), list(r.courts))


@pytest.mark.parametrize("text", ["The Telemarketing Sales Rule limits calls.", "The Consumer Financial Protection Act applies.", "The Fair Credit Reporting Act applies here.",
                                  "The FTC enforces the Consumer Message Rule as a federal regulation.", "The Circuit Court agreed with the plaintiff."])
def test_long_form_law_names_and_governed_names_are_found(text):
    assert find(text).found, text


# ---- 10/11. raw files and findings -----------------------------------------------------------------------------------------------------------
def test_an_empty_or_tiny_raw_file_is_not_a_primary_text(tmp_path):
    folder = make(tmp_path, good_draft())
    raw = folder / "research" / "raw" / "ruling.txt"
    for body in ("", "Source: https://example.test/x\n", "Source: https://example.test/x\n\nA short note about it.\n"):
        raw.write_text(body)
        sweep_file(folder, changes="| A ruling | 2026-11-03 | research/raw/ruling.txt | State laws add rules | |")
        assert "no saved raw file under research/raw/" in joined(report(folder)[0]), body
    raw.write_text("Source: https://example.test/x\n\n" + "The ruling explains the reading in some detail. " * 10)
    assert "no saved raw file" not in joined(report(folder)[0])


@pytest.mark.parametrize("found", ["ok", "none", "n/a", "nothing", "yes"])
def test_a_one_or_two_word_finding_does_not_count(tmp_path, found):
    folder = make(tmp_path, good_draft())
    sweep_file(folder)
    f = folder / "research" / "stage-6b-changes-sweep.md"
    f.write_text(f.read_text().replace("| 2026-12-09 | nothing new found |", f"| 2026-12-09 | {found} |", 1))
    assert "2 distinct searches" in joined(report(folder)[0])


def test_a_finding_of_three_words_counts(tmp_path):
    folder = make(tmp_path, good_draft())
    sweep_file(folder)
    assert "distinct searches" not in joined(report(folder)[0])


# ---- 12. summary sections -------------------------------------------------------------------------------------------------------------------
LINE = "Keep a dated record of every opt-out you receive and every consent you collect."
BODY = "A plain sentence about the background of this topic. " * 25


def advice(text):
    return editor.repeated_advice(T.body_lines(text))


def test_a_heading_that_only_contains_the_word_summary_is_not_exempt():
    text = f"# T\n\n## Background\n\n{BODY}\n\n## Consent summary for marketers\n\n{LINE}\n\n## Records\n\n{LINE}\n"
    assert advice(text)


@pytest.mark.parametrize("h", ["Quick answer", "At a glance", "Summary", "TL;DR", "Key takeaways", "Short answer", "In short", "A summary"])
def test_a_whole_summary_heading_is_exempt(h):
    text = f"# T\n\n## Background\n\n{BODY}\n\n## {h}\n\n{LINE}\n\n## Records\n\n{LINE}\n"
    assert advice(text) == []


def test_a_short_first_section_is_exempt_and_a_long_one_is_not():
    short = f"# T\n\n## Before you start\n\n{LINE}\n\n## Records\n\n{LINE}\n"
    assert advice(short) == []
    long = f"# T\n\n## Before you start\n\n{LINE} {BODY}\n\n## Records\n\n{LINE}\n"
    assert advice(long)


# ---- 13. the day-first setting never leaks ------------------------------------------------------------------------------------------------
def test_one_projects_market_does_not_carry_over_to_the_next_folder(tmp_path):
    draft = good_draft().replace("Checked December 9, 2026.", "Checked 12/09/2026.")
    a = make(tmp_path / "a", draft)
    (tmp_path / "a" / "growth.json").write_text('{"market": {"country": "GB"}}')
    b = make(tmp_path / "b", draft)
    import research_growth as growth
    ca, cb = growth.project_cfg(a), growth.project_cfg(b)
    editor.editor_report(a, TODAY, ca)
    assert T.DAY_FIRST is False
    claims_b = []
    with T.day_first_for(cb):
        claims_b = T.date_claims(T.body_lines(draft), TODAY)
    assert claims_b[0]["date"] == dt.date(2026, 12, 9)
    with T.day_first_for({"market": {"country": "GB"}}):
        assert T.date_claims(T.body_lines(draft), TODAY)[0]["date"] == dt.date(2026, 9, 12)
    assert T.DAY_FIRST is False
    fresh.sweep_report(a, TODAY, ca)
    assert T.DAY_FIRST is False


# ---- 14. the one regulator on the page -----------------------------------------------------------------------------------------------------------
def test_when_one_regulator_is_on_the_page_it_goes_with_a_law_that_has_none_beside_it():
    text = ("The Telephone Consumer Protection Act (TCPA) is the federal law behind text rules.\n\n## Other\n\nThe FCC writes the rules for calls and texts.\n\n"
            "## Later\n\nA ruling of the Eleventh Circuit changed the law.\n")
    r = find(text)
    assert r.law_regulator.get("TCPA") == "FCC"
    assert "FCC TCPA order 2026" in fresh.plan(r, "message rules", TODAY)


def test_with_two_regulators_and_none_beside_the_law_the_plan_still_says_regulator():
    r = find("The Mobile Consent Act (MCA) is a federal law about consent.\n\n## Other\n\nThe FCC writes rules. The FTC enforces the law.\n")
    assert "MCA" not in r.law_regulator and "MCA regulator order 2026" in fresh.plan(r, "message rules", TODAY)


# ---- final review: stamps with a name, agents after the date, file names, two laws in a row ---------------------------------------------------------------
@pytest.mark.parametrize("sent", ["Reviewed by legal counsel on December 9, 2026.", "Fact-checked by Jane Doe on Dec 9, 2026.", "Updated by Sam, December 9, 2026.",
                                  "Checked December 9, 2026 by our team."])
def test_a_stamp_that_names_who_did_it_is_still_a_check_date(sent):
    assert claims(sent) == ["2026-12-09"], sent


@pytest.mark.parametrize("sent", ["The state rules were reviewed on March 3, 2025 by the legislature.", "The rule was updated on March 3, 2025 by the agency.",
                                  "The order was confirmed by the FCC on April 7, 2025."])
def test_somebody_else_doing_it_before_or_after_the_date_is_not_a_check_date(sent):
    assert claims(sent) == [], sent


@pytest.mark.parametrize("name,skipped", [("blog-tcpa-checklist.md", False), ("catalog.md", False), ("dialog.md", False), ("customer-reviews.md", False),
                                         ("review-notes.md", True), ("F001_review-notes.md", True), ("F001_what-changed.md", True), ("F001_numbers-ledger.md", True),
                                         ("notes.md", True), ("README.md", True), ("server-log.txt", True)])
def test_only_whole_words_make_a_file_a_team_note(name, skipped):
    import research_growth as growth
    assert bool(growth.NOT_A_PAGE.search(name.rsplit(".", 1)[0])) is skipped, name


def test_a_law_named_after_another_is_found():
    r = find("Moore's Law and the Data Protection Act both apply here as law.")
    assert any(k.endswith("Data Protection Act") for k in r.laws), dict(r.laws)
    assert not find("Moore's Law says chips double.").found
