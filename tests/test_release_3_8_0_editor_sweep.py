"""3.8.0: an editor's ten-minute read of a draft (`growth research editor`) and the changes sweep (stage 6b, `growth research sweep`).

The fixture is shaped like a real rules guide that passed every earlier check and was then faulted by a human editor: a Page details
table, an intro with a year and a penalty and no source link, two different "checked" dates, a 14-line linked checklist printed again in
a copy box, one piece of advice in two sections, no wrap-up, no FAQ, a federal citation and a state bill. Everything is invented."""
import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

import research
import research_editor as editor
import research_fresh as fresh
import research_rules as rules
import research_text as T

ROOT = Path(__file__).resolve().parent.parent
TODAY = dt.date(2026, 12, 14)
CHECKS = ["Sort every kind of message you send as an offer or a reminder", "Get consent from each person for their own number", "Get signed written consent for offers",
          "Tell people what they sign up for and send only that", "Honor every stop word the same day", "Confirm each opt-out with one short reply",
          "Send offers only between eight and nine in the recipient's time zone", "Compare your list with the national do-not-call list",
          "Keep your own do-not-text list and check it before each send", "Name your business in every offer", "Keep proof of consent with its date",
          "Write down your do-not-text policy and train every sender", "Send only from a number the carriers approved", "Review the whole list each quarter"]
DETAILS = """## Page details

For whoever builds the page. This table is not part of the page.

| Detail | Value |
|---|---|
| Title (H1) | Message Rules Guide |
| Made with | Growth Ops Kit 3.8.0, deep-research playbook 0.6.0, 14 Dec 2026 |

---

"""


def day(d: dt.date) -> str:
    return f"{d:%B} {d.day}, {d.year}"


def bad_draft(checked_a="December 3, 2026", checked_b="December 9, 2026") -> str:
    linked = "\n".join(f"{i}. **All:** [{c}.](#section-{i % 3 + 1})" for i, c in enumerate(CHECKS, 1))
    box = "\n".join(f"[ ] ALL: {c.replace('every kind of message you send', 'each kind of message')}." for c in CHECKS)
    return DETAILS + f"""# Message Rules Guide

The Mobile Consent Act (MCA) is a federal law from 1991 with rules for calls and texts to phones.

A message sent the wrong way can lead to a claim of $500 or more for each message.

Everything here is as of {checked_a}, and the federal rules were checked again on {checked_b}. This is not legal advice.

## Section 1

Tick each line before you send.

{linked}

### Copy this checklist

```text
Messaging checklist
{box}
```

## Section 2

The rules start from 47 U.S.C. 227, and the FCC applies them to texts. Keep a dated record of every opt-out you receive and every consent you collect.

## Section 3

Consent is the first thing to prove. Keep a dated record of every opt-out you receive and every consent you collect. A complaint is answered with it.

## State laws add rules

| State | What it adds |
|---|---|
| Texas | A text counts as a solicitation ([SB 140](https://example.test/sb140)) under the state law |
| Florida | A text counts as a sales call under the state law ([Fla. Stat. 501.059](https://example.test/fl)) |

## Sources

- [47 U.S.C. 227](https://example.test/usc)
"""


def good_draft(checked="December 9, 2026") -> str:
    linked = "\n".join(f"{i}. **All:** [{c}.](#section-{i % 3 + 1})" for i, c in enumerate(CHECKS, 1))
    return DETAILS + f"""# Message Rules Guide

The Mobile Consent Act (MCA) is a federal law from [1991](https://example.test/usc) with rules for calls and texts to phones.

A message sent the wrong way can lead to a claim of [$500 or more for each message](#state-laws-add-rules).

Checked {checked}. This is not legal advice.

## Section 1

Tick each line before you send, then copy the list with the button under it.

{linked}

## Section 2

The rules start from 47 U.S.C. 227, and the FCC applies them to texts. Keep a dated record of every opt-out you receive and every consent you collect.

## Section 3

Consent is the first thing to prove. A record that shows who agreed, to what and when answers a complaint at once.

## State laws add rules

| State | What it adds |
|---|---|
| Texas | A text counts as a solicitation ([SB 140](https://example.test/sb140)) under the state law |
| Florida | A text counts as a sales call under the state law ([Fla. Stat. 501.059](https://example.test/fl)) |

## Next steps

Pick the kinds of message you send, get consent for each, and set up your do-not-text list this week.

## Frequently asked questions

### Can a customer text me first and count as consent?

Only for a reply to that message, and only about what they asked.

## Sources

- [47 U.S.C. 227](https://example.test/usc)
"""


def make(tmp_path, text: str, shape="guide", name="page", brief_extra=""):
    tmp_path.mkdir(parents=True, exist_ok=True)
    (tmp_path / "growth.json").write_text(json.dumps({"name": "demo", "site_url": "https://example.test"}))
    (tmp_path / "BRAND.md").write_text("# Brand\n\nOur plans start at a flat monthly price.\n")
    folder = tmp_path / "pages" / name
    (folder / "research" / "raw").mkdir(parents=True)
    (folder / "page-draft.md").write_text(text)
    (folder / "BRIEF.md").write_text(f"# Brief\n\n| Detail | Value |\n|---|---|\n| Core search | message rules |\n| Shape | {shape} |\n\n{brief_extra}\n")
    (folder / "research" / "reader-map.md").write_text(f"# Reader map\n\nShape: {shape}\n")
    return folder


NAMED = ["MCA court ruling 2026", "Texas SB 140 attorney general opinion 2026", "Florida Fla. Stat. 501.059 attorney general opinion 2026"]


def sweep_file(folder, swept="2026-12-10", status="done", searches=3, filled=3, changes="", names=None):
    names = list(names or NAMED)
    names += [f"another search about the same rules {i}" for i in range(len(names) + 1, searches + 1)]
    rows = "\n".join(f"| {i} | {names[i - 1]} | {'2026-12-09' if i <= filled else ''} | {'nothing new found' if i <= filled else ''} |" for i in range(1, searches + 1))
    (folder / "research" / "stage-6b-changes-sweep.md").write_text(
        f"# Stage 6b. What changed recently\n\nKit: 3.8.0 (deep-research 0.6.0)\n\nSwept: {swept}\nWindow: 2024-12-14 to 2026-12-14\nStatus: {status}\n\n"
        f"## Searches\n\n| # | search | date run | what it found |\n|---|---|---|---|\n{rows}\n\n"
        f"## Changes found\n\n| change | date | primary text (raw file) | handled in (draft section) | or why not |\n|---|---|---|---|---|\n{changes}\n")


def report(folder, today=TODAY):
    return fresh.reader_extra(folder, today)


def joined(items):
    return "\n".join(items)


# ---- the six faults of a real guide ----------------------------------------------------------------------------------------------
def test_each_fault_of_the_bad_guide_is_found(tmp_path):
    folder = make(tmp_path, bad_draft())
    problems, notes, line = report(folder)
    text = joined(problems)
    assert "'1991'" in text and "'$500'" in text and "no source link" in text                        # 1 intro facts
    assert "2 different dates" in text and "Checked December 9, 2026" in text                         # 2 one date
    assert "copy box" in text and "repeats the list" in text                                          # 4 the same list twice
    assert "same advice" in text and "Keep a dated record of every opt-out" in text                   # 5 advice twice
    assert "no wrap-up" in text and "no FAQ" in text                                                  # 3 ending
    assert "no changes sweep" in text and "growth research sweep" in text and "--save" in text        # 6 never swept
    assert line == "changes sweep: missing"


def test_every_message_says_move_merge_or_link_and_never_delete_depth(tmp_path):
    problems, _, _ = report(make(tmp_path, bad_draft()))
    for p in problems:
        assert not re.search(r"(?i)\b(delete|remove|cut)\b(?! only)", p), p
    assert any("merge" in p for p in problems) and any("Keep one" in p for p in problems) and any("Link the source" in p for p in problems)


def test_the_fixed_guide_passes_every_check(tmp_path):
    folder = make(tmp_path, good_draft())
    sweep_file(folder, swept="2026-12-10")
    problems, notes, line = report(folder)
    assert problems == [], problems
    assert line == "changes sweep: done 2026-12-10, 3 searches, 0 changes"


def test_a_stated_intro_figure_is_a_note_when_the_page_states_no_rules(tmp_path):
    draft = DETAILS + """# Alarm Texts

Our tool has run since 1999 and sends a text in 4 seconds, 99% of the time.

## How it works

Plug in the alarm email address and the text goes to your phone.

## Next steps

Try it with one alarm.
"""
    folder = make(tmp_path, draft, shape="use-case-page")
    problems, notes, line = report(folder)
    assert problems == [] and "not needed" in line
    assert any("1999" in n and "no rules" in n for n in notes)


def test_the_page_own_number_in_the_brand_file_is_not_flagged(tmp_path):
    draft = good_draft().replace("The Mobile Consent Act (MCA) is a federal law from [1991](https://example.test/usc)", "The Mobile Consent Act (MCA) is a federal law from 1991")
    folder = make(tmp_path, draft)
    assert any("1991" in p for p in report(folder)[0])
    (tmp_path / "BRAND.md").write_text("The company was started in 1991.\n")
    assert not any("1991" in p for p in report(folder)[0] + report(folder)[1])


def test_on_a_rules_page_an_intro_figure_is_a_problem_with_or_without_a_brand_file(tmp_path):
    folder = make(tmp_path, bad_draft())
    (tmp_path / "BRAND.md").unlink()
    problems, notes, _ = report(folder)
    assert any("'1991'" in p for p in problems) and any("'$500'" in p for p in problems)


def test_a_short_list_of_fixed_terms_repeated_as_a_reference_is_not_advice_said_twice(tmp_path):
    draft = good_draft().replace("## Section 3", "## Section 3\n\nHonor every stop word: stop, quit, end, revoke, opt out, cancel, unsubscribe.\n\n## Section 3b").replace(
        "A record that shows", "Words that count as an opt-out: stop, quit, end, revoke, opt out, cancel, unsubscribe.\n\nA record that shows")
    assert not [p for p in report(make(tmp_path, draft))[0] if "same advice" in p]


def test_an_anchor_link_in_the_same_paragraph_sources_the_intro_fact(tmp_path):
    draft = good_draft().replace("[1991](https://example.test/usc)", "[1991](#state-laws-add-rules)")
    assert not [p for p in report(make(tmp_path, draft))[0] if "1991" in p]
    draft2 = good_draft().replace("[1991](https://example.test/usc)", "[1991](#no-such-section)")
    assert [p for p in report(make(tmp_path / "b", draft2))[0] if "1991" in p]


def test_one_check_date_is_fine_and_a_rule_start_date_is_not_a_check_date(tmp_path):
    draft = good_draft().replace("## Section 3\n\n", "## Section 3\n\nAs of September 1, 2025, a text counts as a call. ")
    assert not [p for p in report(make(tmp_path, draft))[0] if "different dates" in p]


def test_two_check_dates_in_a_table_of_events_are_not_prose(tmp_path):
    draft = good_draft().replace("## Next steps", "## What changed\n\n| Date | What |\n|---|---|\n| Updated December 1, 2026 | one |\n| Checked November 2, 2026 | two |\n\n## Next steps")
    assert not [p for p in report(make(tmp_path, draft))[0] if "different dates" in p]


# ---- the ending and the FAQ -------------------------------------------------------------------------------------------------------
def test_a_faq_question_that_repeats_a_heading_is_a_problem(tmp_path):
    draft = good_draft().replace("## Section 3", "## Why consent is the first thing to prove").replace("### Can a customer text me first and count as consent?", "### Why is consent the first thing to prove?")
    p = joined(report(make(tmp_path, draft))[0])
    assert "repeats the heading" in p and "stage 5" in p


def test_faq_none_in_the_brief_excuses_a_missing_faq(tmp_path):
    draft = good_draft().replace("## Frequently asked questions\n\n### Can a customer text me first and count as consent?\n\nOnly for a reply to that message, and only about what they asked.\n\n", "")
    assert "no FAQ" in joined(report(make(tmp_path, draft))[0])
    folder = make(tmp_path / "b", draft, brief_extra="FAQ: none - every question is answered in sections 1 to 3")
    assert "no FAQ" not in joined(report(folder)[0])


def test_a_shape_that_wants_neither_asks_for_neither(tmp_path):
    draft = good_draft().replace("## Next steps\n\nPick the kinds of message you send, get consent for each, and set up your do-not-text list this week.\n\n", "")
    draft = re.sub(r"## Frequently asked questions.*?## Sources", "## Sources", draft, flags=re.S)
    p = joined(report(make(tmp_path, draft, shape="hub-page"))[0])
    assert "no wrap-up" not in p and "no FAQ" not in p
    assert "no wrap-up" in joined(report(make(tmp_path / "b", draft, shape="guide"))[0])


def test_an_unknown_shape_skips_the_ending_checks_with_a_note(tmp_path):
    problems, notes, _ = report(make(tmp_path, bad_draft(), shape="a-shape-nobody-wrote"))
    assert "no wrap-up" not in joined(problems) and any("ending checks" in n for n in notes)


def test_every_shape_file_carries_the_shape_ending_block():
    want = {"guide": ("yes", "yes"), "definition": ("yes", "yes"), "comparison": ("yes", "yes"), "alternatives": ("yes", "yes"), "best-of-list": ("yes", "optional"),
            "pricing": ("yes", "yes"), "product-page": ("no", "yes"), "use-case-page": ("no", "optional"), "industry-page": ("no", "optional"),
            "integration-page": ("no", "optional"), "help-article": ("no", "no"), "local-page": ("no", "yes"), "homepage": ("no", "optional"),
            "case-study": ("yes", "no"), "hub-page": ("no", "no")}
    for shape, expect in want.items():
        assert editor.shape_ending(shape) == expect, shape
        text = (ROOT / "book" / "page-shapes" / f"{shape}.md").read_text()
        assert "## The ending" in text and "only questions the page did not answer" in text or expect[1] == "no", shape


# ---- the changes sweep ----------------------------------------------------------------------------------------------------------------
def test_a_page_with_no_rules_needs_no_sweep_and_is_never_failed_by_one(tmp_path):
    folder = make(tmp_path, DETAILS + "# Alarm Texts\n\nPlug in the alarm email address and the text goes to your phone.\n\n## How it works\n\nSend one test alarm.\n\n## Next steps\n\nTry it.\n", shape="use-case-page")
    problems, notes, line = report(folder)
    assert line == "changes sweep: not needed (the draft states no rules)" and not [p for p in problems if "sweep" in p]
    out = subprocess.run([sys.executable, str(ROOT / "growth"), "research", "sweep", str(folder)], capture_output=True, text=True)
    assert out.returncode == 0 and "no rule sources found: no sweep needed" in out.stdout


def test_a_sweep_with_a_change_whose_raw_file_is_missing_fails(tmp_path):
    folder = make(tmp_path, good_draft())
    sweep_file(folder, changes="| A circuit court ruling | 2026-02-10 | research/raw/ruling.txt | Section 2 | |")
    p = joined(report(folder)[0])
    assert "'A circuit court ruling'" in p and "no saved raw file under research/raw/" in p
    (folder / "research" / "raw" / "ruling.txt").write_text("Source: https://example.test/ruling\n\nThe court held that prior express consent is enough. " + "The opinion explains why in some detail. " * 12)
    assert not [x for x in report(folder)[0] if "ruling" in x]


def test_a_change_must_say_where_the_draft_handles_it_or_why_not(tmp_path):
    folder = make(tmp_path, good_draft())
    (folder / "research" / "raw" / "opinion.txt").write_text("Source: https://example.test/ag\n\nThe opinion text. " + "The attorney general explains the reading in detail. " * 12)
    sweep_file(folder, changes="| A state opinion | 2026-11-03 | research/raw/opinion.txt | | |")
    assert "is not handled" in joined(report(folder)[0])
    sweep_file(folder, changes="| A state opinion | 2026-11-03 | research/raw/opinion.txt | State laws add rules | |")
    assert not [x for x in report(folder)[0] if "handled" in x]
    sweep_file(folder, changes="| A state opinion | 2026-11-03 | research/raw/opinion.txt | | does not touch consent |")
    assert not [x for x in report(folder)[0] if "handled" in x]


def test_a_check_date_later_than_the_sweep_fails(tmp_path):
    folder = make(tmp_path, good_draft(checked="December 9, 2026"))
    sweep_file(folder, swept="2026-12-01")
    p = joined(report(folder)[0])
    assert "checked December 9, 2026" in p and "sweep ran 2026-12-01" in p and "sweep again or change the date" in p
    sweep_file(folder, swept="2026-12-09")
    assert not [x for x in report(folder)[0] if "sweep ran" in x]


def test_an_open_or_thin_or_undated_sweep_fails_and_an_old_one_is_a_note(tmp_path):
    folder = make(tmp_path, good_draft())
    sweep_file(folder, swept="", status="open", searches=5, filled=1)
    p = joined(report(folder)[0])
    assert "no valid `Swept:` day" in p and "Status 'open'" in p and "1 distinct searches have a valid date run" in p and "the draft needs 3" in p
    sweep_file(folder, swept="2026-10-01", status="done")
    problems, notes, line = report(folder, dt.date(2026, 12, 14))
    assert not [p for p in problems if "sweep" in p.lower() and "ran" not in p] and any("sweep again before publishing" in n and "74 days" in n for n in notes)


def test_the_needed_searches_count_one_per_law_and_one_per_place_at_least_three():
    r = rules.find_rules(T.body_lines(bad_draft()))
    assert r.found and r.subjects() == ["MCA"] and list(r.places) == ["Texas", "Florida"]
    assert rules.required_searches(r) == 3
    big = bad_draft().replace("## Sources", "| Ohio | The state law bars it |\n| Utah | The state law bars it |\n\n## Sources")
    assert rules.required_searches(rules.find_rules(T.body_lines(big))) == 5


def test_the_sweep_command_plans_and_saves_and_never_overwrites_a_filled_file(tmp_path):
    folder = make(tmp_path, bad_draft())
    run = lambda *a: subprocess.run([sys.executable, str(ROOT / "growth"), "research", "sweep", str(folder), *a], capture_output=True, text=True)
    out = run()
    assert out.returncode == 0 and "SEARCH PLAN" in out.stdout and "MCA court ruling" in out.stdout and "Texas attorney general opinion" in out.stdout
    assert not (folder / "research" / "stage-6b-changes-sweep.md").exists()
    assert run("--save").returncode == 0
    f = folder / "research" / "stage-6b-changes-sweep.md"
    t = f.read_text()
    assert t.startswith("# Stage 6b") and re.search(r"(?m)^Kit: \d", t) and re.search(r"(?m)^Swept:\s*$", t) and "Status: open" in t and re.search(r"(?m)^Window: \d{4}-\d\d-\d\d to \d{4}-\d\d-\d\d$", t)
    assert "| # | search | date run | what it found |" in t and "| change | date | primary text (raw file) | handled in (draft section) | or why not |" in t
    a = dt.date.today().year
    assert f"| 1 | MCA court ruling {a} | | |" in t and f"| 2 | MCA court ruling {a - 1} | | |" in t
    assert run("--save").returncode == 0                      # still empty: written again
    f.write_text(t.replace("| 1 | MCA court ruling %d | | |" % a, "| 1 | MCA court ruling %d | 2026-12-09 | nothing new found |" % a))
    again = run("--save")
    assert again.returncode == 2 and "refused" in again.stderr and "2026-12-09" in f.read_text()
    f.write_text(t.replace("Status: open", "Status: open\n\nA note I added."))                   # any change at all is kept
    assert run("--save").returncode == 2
    assert run("--save", "--force").returncode == 0 and "2026-12-09" not in f.read_text()


def test_the_reader_command_prints_the_sweep_line_and_the_editor_problems(tmp_path):
    folder = make(tmp_path, bad_draft())
    code, text = research.reader_check(folder)
    assert code == 1 and "changes sweep: missing" in text and "'$500'" in text
    folder2 = make(tmp_path / "b", good_draft(checked=day(dt.date.today())))
    sweep_file(folder2, swept=dt.date.today().isoformat())
    (folder2 / "research" / "stage-6b-changes-sweep.md").write_text(
        (folder2 / "research" / "stage-6b-changes-sweep.md").read_text().replace("2026-12-09", dt.date.today().isoformat()))
    code2, text2 = research.reader_check(folder2)
    assert f"changes sweep: done {dt.date.today()}, 3 searches, 0 changes" in text2 and not [l for l in text2.splitlines() if l.startswith("problem:") and ("sweep" in l or "editor" in l)]


def test_the_editor_command_has_its_own_exit_code(tmp_path):
    run = lambda f: subprocess.run([sys.executable, str(ROOT / "growth"), "research", "editor", str(f)], capture_output=True, text=True)
    bad = run(make(tmp_path, bad_draft()))
    assert bad.returncode == 1 and "problem:" in bad.stdout and "editor: " in bad.stdout
    good = run(make(tmp_path / "b", good_draft()))
    assert good.returncode == 0 and "editor OK" in good.stdout
    assert run(tmp_path / "nowhere").returncode == 2


# ---- the detector ---------------------------------------------------------------------------------------------------------------------
def find(text, cfg=None):
    return rules.find_rules(T.body_lines("# T\n\n" + text), cfg)


def test_the_detector_reads_citations_named_laws_regulators_and_places():
    r = find("The Health Privacy Act (HPA) bars it, see 45 CFR 164.502 and Bill C-27. The FTC fined it. An Ontario law adds a fine.")
    assert r.found and "Health Privacy Act" in r.laws and r.laws["Health Privacy Act"]["acronym"] == "HPA"
    assert any(c.startswith("45 CFR 164.502") for c in r.citations) and "Bill C-27" in r.citations and "FTC" in r.regulators and "Ontario" in r.places
    assert find("The Consumer Credit Law (see S.C. 2010, c. 23) applies.").found
    assert find("Under Regulation (EU) 2016/679 you must ask.").found and find("A bill, HB 12, passed.").found


def test_a_page_with_no_rules_is_not_found():
    assert not find("Send a test alarm. Our OCR step reads the label and the SMS API Code is on the card. Washington is a name here.").found
    assert not find("# A page\n\nThe Privacy Act is a heading word. Which Rules Apply to You is a heading.").found


def test_a_regulator_alone_is_not_a_rule_but_two_in_rule_sentences_are():
    assert not find("The SEC building is near the river.").found
    assert find("The FCC rule bars it. The FTC enforces the law too.").found


def test_the_project_can_add_its_own_rule_markers():
    assert not find("The Board of Appeals said so.").found
    assert find("The Board of Appeals said so.", {"research": {"rule_markers": ["Board of Appeals"]}}).found


def test_a_sweep_for_a_page_with_one_citation_only_still_plans_searches():
    r = find("The text is in 47 CFR 64.1200 and nothing else.")
    assert r.found and r.subjects() == ["47 CFR"]
    plan = fresh.plan(r, "consent", dt.date(2026, 12, 14))
    assert "47 CFR court ruling 2026" in plan and "47 CFR court ruling 2025" in plan and "47 CFR news 2026" in plan


def test_the_plan_names_the_regulator_the_page_names_beside_a_law():
    r = find("The FCC enforces the Mobile Consent Act (MCA) in Texas.")
    plan = fresh.plan(r, "message rules", dt.date(2026, 12, 14))
    assert "FCC MCA order 2026" in plan and "Texas attorney general opinion message rules 2026" in plan and "Texas message rules law 2026 new" in plan


# ---- the release itself -----------------------------------------------------------------------------------------------------------------
def test_the_release_files_and_sizes():
    assert tuple(map(int, (ROOT / "kit" / "VERSION").read_text().split()[0].split("."))) >= (3, 8, 0)
    for f in ("research.py", "research_text.py", "research_rules.py", "research_editor.py", "research_fresh.py"):
        assert len((ROOT / "kit" / "tools" / f).read_text().splitlines()) < 1000, f
    pb = (ROOT / "book" / "playbooks" / "deep-research.md").read_text()
    assert "version: 0.6.0" in pb and "### Stage 6b. What changed recently (rules pages)" in pb and "growth research sweep" in pb and "kit/checklists/draft-review.md" in pb
    assert "Stage 6b" in (ROOT / "kit" / "skills" / "deep-research" / "SKILL.md").read_text()
    checklist = (ROOT / "kit" / "checklists" / "draft-review.md").read_text()
    assert "would a human editor flag this in ten minutes" in checklist.lower() and len(checklist.splitlines()) < 40
    les = (ROOT / "book" / "lessons.md").read_text()
    assert "### 13.9 Checked is not current: sweep for changes" in les and "### 13.10 An editor's ten-minute read" in les
    assert "## 3.8.0 - 2026-12-14" in (ROOT / "CHANGELOG.md").read_text()


def test_the_new_files_name_no_client_product_or_site():
    bad = re.compile("(?i)" + "|".join(["text" + "bolt", "rak" + "esh", "/Us" + "ers/", "sca" + "da", "tc" + "pa-"]))
    files = [ROOT / "kit" / "tools" / f for f in ("research_text.py", "research_rules.py", "research_editor.py", "research_fresh.py")]
    files += [ROOT / "kit" / "checklists" / "draft-review.md", ROOT / "tests" / "test_release_3_8_0_editor_sweep.py"]
    for f in files:
        assert not bad.search(f.read_text()), f
    for f in ("book/lessons.md", "book/playbooks/deep-research.md", "CHANGELOG.md"):
        assert not re.search("(?i)text" + "bolt|rak" + "esh", (ROOT / f).read_text()), f


def test_a_run_of_one_repeated_word_is_filler_not_advice(tmp_path):
    filler = " ".join(["word"] * 20)
    draft = DETAILS + f"# T\n\nIntro.\n\n## One\n\n{filler}.\n\n## Two\n\n{filler}.\n"
    assert not [p for p in report(make(tmp_path, draft, shape="hub-page"))[0] if "same advice" in p]


def test_the_sweep_line_sits_on_the_depth_line_before_the_verdict(tmp_path):
    folder = make(tmp_path, good_draft(checked=day(dt.date.today())))
    sweep_file(folder, swept=dt.date.today().isoformat())
    (folder / "research" / "stage-6b-changes-sweep.md").write_text(
        (folder / "research" / "stage-6b-changes-sweep.md").read_text().replace("2026-12-09", dt.date.today().isoformat()))
    lines = research.reader_check(folder)[1].splitlines()
    assert lines[-2].startswith("depth: ") and lines[-2].endswith(f"changes sweep: done {dt.date.today()}, 3 searches, 0 changes")
    plain = make(tmp_path / "b", DETAILS + "# T\n\nPlug in the alarm.\n\n## How\n\nSend a test.\n", shape="use-case-page")
    assert research.reader_check(plain)[1].splitlines()[-2].endswith("changes sweep: not needed (the draft states no rules)")


def test_the_editor_and_sweep_modules_are_in_a_micro_kit():
    kits = json.loads((ROOT / "kit" / "kits.json").read_text())
    text = json.dumps(kits)
    for name in ("research_fresh", "research_editor", "research_rules", "research_text"):
        assert f'"{name}"' in text, name
