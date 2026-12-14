"""3.8.1: the editor catches the same idea said again in other words (research_repeats.py).

After 3.8.0 four reworked drafts passed `growth research editor` and an independent reviewer still sent each back for the same fault: restored or
added text that repeats the body in other words (an idea said five times, a FAQ answer that re-says two paragraphs, a whole restored section that
re-says the others, a legal ruling summarised in four places). Every page here is invented and generic."""
import json
import subprocess
import sys
from pathlib import Path

import research_editor as editor
import research_repeats as R
import research_text as T

ROOT = Path(__file__).resolve().parent.parent


def read(text: str):
    lines = T.body_lines(text)
    h1 = next((x.text.lstrip("# ").strip() for x in lines if x.kind == "h1"), "")
    import re
    m = re.search(r"(?m)^#\s+(\S.*)$", text)
    return R.paraphrase_report(lines, m.group(1) if m else h1)


def all_text(text: str) -> str:
    p, n = read(text)
    return "\n".join(p + n)


LEAD = ("## Why a late warning costs so much\n\nA warning that arrives late is a warning that did not matter. Water keeps rising while a pump sits idle, and every extra minute of delay turns "
        "a small cleanup into a large repair bill. Crews who learn about a fault from the evening news have already lost the best part of their day. People who run a site "
        "talk about the same thing again and again: the first hour decides how the rest of the week goes. A phone in a pocket reaches a person faster than a screen in an empty "
        "office, which is why so many teams ask how to move a warning from the wall to the hand without buying new equipment, hiring a vendor or learning a new system.")


def page(*sections: str, h1="Pump Alarm Texts for Plant Operators", intro="Operators carry a phone all shift.", lead=True) -> str:
    return f"# {h1}\n\n{intro}\n\n" + ((LEAD + "\n\n") if lead else "") + "\n\n".join(sections) + "\n"


FILLER = [
    "## Which pumps raise an alarm\n\nA pump station raises a low-level alarm when the wet well drains too far. A high-level alarm warns that water is rising toward the overflow line.",
    "## Parts you need before you start\n\nYou need a spare mailbox, one phone number for each operator and about ten minutes at the control panel.",
    "## Shift handoffs\n\nOn a night shift the foreman signs the pump log at six in the morning, and the day crew reads the log before they walk the site.",
]

# ---- the real-example patterns, each caught ---------------------------------------------------------------------------------------------------
IDEA_FIVE = page(
    "## How the text gets sent\n\nYour control system keeps the alarm rules, the priorities and the call order it already uses, and the delivery tool only turns each alarm email into a text.",
    FILLER[0],
    "## Set it up\n\n1. Add the address of the delivery tool as one more recipient on the alarm rule.\n2. Trigger a test alarm and read the text.\n\nThe control system still decides the call order, because it keeps the alarm rules and the priorities; the delivery tool only turns each alarm email into a text for the operator.",
    FILLER[1],
    "## What it does not do\n\nThe delivery tool is not an alarm manager: your control system keeps its alarm rules, priorities and call order, and the tool only turns each alarm email into a text.",
    FILLER[2],
    "## Questions\n\n### Who decides which alarm is urgent?\n\nThe control system decides, since it keeps the alarm rules, the priorities and the call order. The delivery tool only turns the alarm email into a text.",
)


def test_an_idea_said_in_four_sections_is_one_problem_with_every_place_named():
    p, n = read(IDEA_FIVE)
    msg = "\n".join(p)
    assert any("this idea is said in" in x for x in p), msg
    for title in ("How the text gets sent", "Set it up", "What it does not do"):
        assert title in msg
    assert "one home" in msg and "never drop depth" in msg and "line " in msg


FAQ_REPEAT = page(
    FILLER[0],
    "## Send delay alerts from your software\n\nSome dispatch software emails a status update at pickup or delivery to any address you enter. Enter a text address there and the update arrives as a text.\n\nUse the customer's text address as the recipient and add the sending address to your account. Send a test before relying on it.",
    FILLER[1],
    FILLER[2],
    "## Frequently asked questions\n\n### Can you send delay alerts from your software?\n\nYes, if your software can send email. Put the customer's text address as the recipient, add the sending address to your account, and send a test first.",
)


def test_a_faq_answer_that_re_says_the_body_in_other_words_is_a_problem():
    p, n = read(FAQ_REPEAT)
    assert any("FAQ answer" in x and "one home" in x for x in p), p + n


def test_a_faq_answer_to_a_new_question_is_clean():
    text = FAQ_REPEAT.replace(
        "### Can you send delay alerts from your software?\n\nYes, if your software can send email. Put the customer's text address as the recipient, add the sending address to your account, and send a test first.",
        "### Can a customer reply with a photo?\n\nNo. Only plain text comes back, so ask for a short written note and keep any photo in your ticket tool.")
    p, n = read(text)
    assert not [x for x in p + n if "FAQ" in x]


RESTORED = page(
    "## How the monitor reaches a phone\n\nThe monitor sends an alert email when a link drops. The service turns that email into a text on the operator's phone, so the first warning arrives even when nobody is at a desk.",
    FILLER[0],
    "## Set up the alert rule\n\nPick the alert that matters, then add the text address of the person on call as one more recipient of the alert email. Send a test link failure.",
    FILLER[1],
    FILLER[2],
    "## Where the service sits next to your monitor\n\nThe monitor sends an alert email when a link drops. The service turns that email into a text on the operator's phone, so the first warning arrives even when nobody is sitting at a desk.\n\nTo set it up, pick the alert that matters and add the text address of the person on call as one more recipient of the alert email, then send a test link failure.\n\nAs the section above says, the service turns that email into a text on the operator's phone, so the first warning arrives even when nobody is at a desk.",
)


def test_a_restored_section_that_re_says_the_others_is_one_problem_and_the_back_reference_a_note():
    p, n = read(RESTORED)
    assert any("adds nothing new" in x and "Where the service sits next to your monitor" in x for x in p), p
    assert any("as the section above says" in x.lower() for x in n), n


def test_back_references_are_notes():
    for phrase in ("as the section above says", "as mentioned above", "as noted above", "as this section below explains"):
        text = page(FILLER[0], f"## Another part\n\nPumps are tested monthly, {phrase}, and the log is signed.", FILLER[1])
        assert any("probably says again" in x for x in read(text)[1]), phrase


def test_a_paragraph_that_repeats_a_numbered_step_in_other_words_is_found():
    text = page(
        "## Set up the alert rule\n\n1. Open the alert rule for the link and add the operator's text address as another recipient.\n2. Save the rule and send a test failure.",
        FILLER[0],
        FILLER[1],
        "## Check that it works\n\nOpen the link alert rule and add the text address of the operator as another recipient, then save the rule and send a test failure to see the text arrive.",
    )
    p, n = read(text)
    assert p or n, "a step said again in a later section must be found"


RULING = page(
    "## Who needs consent\n\nThe Ninth Appeals Court held in 2026 that an automatic reminder text needs the person's prior consent, so written consent first is the safe default.",
    FILLER[0],
    "## Reminders\n\nIn 2026 the Ninth Appeals Court said an automatic reminder text needs the person's prior consent, so the safe default is written consent first.",
    FILLER[1],
    "## Penalties\n\nBecause the Ninth Appeals Court held in 2026 that an automatic reminder text needs prior consent, written consent first stays the safe default.",
    FILLER[2],
    "## Staff training\n\nAfter the 2026 Ninth Appeals Court ruling an automatic reminder text needs the person's prior consent, so the safe default is written consent first.",
    h1="Texting Rules for Clinics")


def test_a_ruling_summarised_in_four_places_is_one_problem():
    p, n = read(RULING)
    assert any("this idea is said in" in x and "Staff training" in x for x in p), p + n


def test_a_setup_step_that_repeats_the_previous_step_and_the_roles_list_is_found():
    text = page(
        "## Roles\n\n- **Foremen** pick which alarms earn a text and write the alarm rules.\n- **Operators** carry the phone and answer each text.\n- **Managers** read the weekly summary of every alarm that fired.",
        FILLER[0],
        "## Set it up\n\n1. Add the delivery address to the alarm rule.\n2. Pick which alarms earn a text, and have the foremen write the alarm rules.\n3. Give each operator a phone number to carry and answer from.",
        FILLER[1],
    )
    p, n = read(text)
    assert p or n


# ---- normal pages are clean ----------------------------------------------------------------------------------------------------------------
RECIPE = """# Tomato Soup

A warm soup from pantry staples.

## Ingredients

- 2 tablespoons olive oil
- 1 chopped onion
- 4 garlic cloves, minced
- 1 can (800 g) whole tomatoes
- 500 ml vegetable stock
- Salt and pepper to taste

## Method

1. Warm the oil in a large pot and cook the onion until it turns soft.
2. Stir in the garlic for one minute, then add the tomatoes and the stock.
3. Simmer for twenty minutes, blend until smooth and season to taste.

## Serving ideas

Serve it with grilled cheese, crusty bread or a spoon of yoghurt. A few basil leaves on top add colour.

## Storing leftovers

Cool the soup within two hours. Keep it in the fridge for four days or freeze it for three months, and reheat it until it steams.

## Questions

### Can I use fresh tomatoes?

Yes. Peel about one kilogram of ripe tomatoes first and cook them a little longer so the extra water boils off.
"""

PRICING = """# Plans and Pricing

Pick a plan by how many people send.

## Starter

For one person who sends a few messages. The plan includes one seat and a monthly allowance of 500 messages.

## Team

For a team that shares one inbox. The plan includes five seats, a shared inbox and 5,000 messages a month.

## Compare the plans

| Plan | Seats | Messages | Price |
|---|---|---|---|
| Starter | 1 | 500 | $12 |
| Team | 5 | 5,000 | $49 |

## Billing

You pay monthly by card and can cancel at the end of any month. Unused messages do not carry over.

## Questions

### Can I change plans later?

Yes, from the account page. The change applies on your next bill.
"""

HELP = """# Reset your password

Use these steps when you cannot sign in.

## Before you start

Check that you are using the email address on the account. A typo is the most common cause.

## Steps

1. Open the sign-in page and choose the link under the password box.
2. Enter your email address and wait for the message to arrive.
3. Follow the link in the message and choose a new password.

## If the message does not arrive

Look in the spam folder first. If it is not there, wait ten minutes and ask for another message.

## Still stuck

Write to support with the email address on the account and the time you asked for the message.
"""

GUIDE = """# Lock Down a Small Office Network

A short guide for an office of ten people.

## Quick checklist

- [Change the default router password](#router)
- [Turn on automatic updates](#updates)
- [Back up your files each week](#backups)

## Router

Log in to the router and replace the default password with a long phrase. Write it in the office safe, not on a sticky note.

## Updates

Turn on automatic updates for every laptop and for the router. Updates close holes that attackers use within days of a public report.

## Backups

Copy the shared folder to an external disk each Friday and keep the disk off the premises. Test a restore once a quarter.

## Guests

Give visitors a separate guest network so they never reach the printers or the file server.
"""


def test_normal_pages_are_clean():
    for name, text in {"recipe": RECIPE, "pricing": PRICING, "help": HELP, "guide": GUIDE}.items():
        p, n = read(text)
        assert not p and not n, (name, p, n)


def test_a_checklist_that_links_to_its_sections_is_clean_but_the_same_lines_unlinked_are_not():
    linked = GUIDE
    p, n = read(linked)
    assert not (p + n)
    unlinked = GUIDE.replace("(#router)", "").replace("(#updates)", "").replace("(#backups)", "")
    unlinked = unlinked.replace("- [Change the default router password]", "- Log in to the router and replace the default password with a long phrase").replace(
        "- [Turn on automatic updates]", "- Turn on automatic updates for every laptop and for the router, which closes holes").replace(
        "- [Back up your files each week]", "- Copy the shared folder to an external disk each Friday and keep the disk off the premises")
    head, rest = unlinked.split("## Router")
    checklist = head.split("## Quick checklist")[1]
    p2, n2 = read(head.split("## Quick checklist")[0] + "## Router" + rest + "\n## What to do" + checklist)
    assert p2 or n2


def test_a_quick_answer_section_and_a_wrap_up_may_say_the_page_again():
    text = page(
        "## Quick answer\n\nYour control system keeps the alarm rules and priorities. The delivery tool only turns each alarm email into a text.",
        "## How the text gets sent\n\nYour control system keeps the alarm rules, the priorities and the call order it already uses. The delivery tool only turns each alarm email into a text for the operator.",
        FILLER[0], FILLER[1], FILLER[2],
        "## Next steps\n\nYour control system keeps the alarm rules and the priorities; the delivery tool only turns each alarm email into a text for the operator. Add the address and send a test.")
    assert not read(text)[0]


def test_a_changes_table_may_repeat_what_a_section_says_and_table_rows_are_not_compared_with_each_other():
    text = page(
        "## Rule for reminders\n\nA court held in 2026 that an automatic reminder text needs the person's consent before it is sent, so get written consent first.",
        FILLER[0], FILLER[1],
        "## What changed in 2026\n\n| Date | Change |\n|---|---|\n| March 2026 | A court held an automatic reminder text needs the person's consent before it is sent, so get written consent first |\n| May 2026 | A court held an automatic reminder text needs the person's consent before it is sent, so get written consent first, again |",
        h1="Texting Rules for Clinics")
    assert not read(text)[0]


def test_example_text_and_a_page_details_block_are_left_alone():
    text = ("## Page details\n\n| Detail | Value |\n|---|---|\n| Title (H1) | Pump Alarm Texts |\n\n---\n\n" +
            page("## Sample text\n\n```text\nPump 4 low level at the east station, check the wet well now.\n```\n\nSend a sample text like that to every operator.",
                 "## Another sample\n\n```text\nPump 4 low level at the east station, check the wet well now.\n```\n\nSend one more sample like that.", FILLER[0]))
    assert not read(text)[0]


def test_different_numbers_are_a_different_fact():
    text = page("## Free plan\n\nThe free plan includes 100 messages a month and one seat for a single sender at no charge.", FILLER[0],
                "## Paid plan\n\nThe paid plan includes 5,000 messages a month and one seat for a single sender at no charge.", FILLER[1])
    assert not read(text)[0]


def test_the_same_idea_twice_in_one_section_is_only_a_note():
    text = page("## Handoffs\n\nThe night foreman signs the pump log at six in the morning before leaving the site.\n\nBefore he leaves the site the night foreman signs the pump log at six in the morning.", FILLER[0], FILLER[1])
    p, n = read(text)
    assert not p and any("one section" in x for x in n)


# ---- the editor and the reader run it ---------------------------------------------------------------------------------------------------------
def make(tmp_path, text: str):
    tmp_path.mkdir(parents=True, exist_ok=True)
    (tmp_path / "growth.json").write_text(json.dumps({"name": "demo", "site_url": "https://example.test"}))
    folder = tmp_path / "page"
    (folder / "research").mkdir(parents=True)
    (folder / "page-draft.md").write_text(text)
    (folder / "BRIEF.md").write_text("# Brief\n\n| Detail | Value |\n|---|---|\n| Shape | use-case-page |\n\nFAQ: none - every question is answered in the sections\n")
    (folder / "research" / "reader-map.md").write_text("# Reader map\n\nShape: use-case-page\n")
    return folder


def test_the_editor_report_includes_the_paraphrase_checks(tmp_path):
    problems, notes = editor.editor_report(make(tmp_path, IDEA_FIVE))
    assert any("this idea is said in" in x for x in problems)
    clean, _ = editor.editor_report(make(tmp_path / "b", GUIDE))
    assert not [x for x in clean if "said in" in x or "adds nothing new" in x or "FAQ answer" in x]


def test_a_pair_the_3_8_0_check_already_reports_is_not_reported_twice(tmp_path):
    same = page("## Parts\n\nKeep a dated record of every opt-out you receive and every consent you collect for each sender.", FILLER[0], FILLER[1],
                "## Records\n\nKeep a dated record of every opt-out you receive and every consent you collect for each sender.")
    problems, _ = editor.editor_report(make(tmp_path, same))
    assert sum("dated record" in x for x in problems) == 1


def test_the_editor_command_fails_a_page_that_says_an_idea_five_times(tmp_path):
    folder = make(tmp_path, IDEA_FIVE)
    run = subprocess.run([sys.executable, str(ROOT / "growth"), "research", "editor", str(folder)], capture_output=True, text=True)
    assert run.returncode == 1 and "this idea is said in" in run.stdout and "one home" in run.stdout


def test_the_modules_stay_under_a_thousand_lines():
    for f in ("research_repeats.py", "research_editor.py"):
        assert len((ROOT / "kit" / "tools" / f).read_text().splitlines()) < 1000


def test_the_book_and_checklist_mention_the_new_check():
    assert "13.11" in (ROOT / "book" / "lessons.md").read_text()
    assert "in other words" in (ROOT / "book" / "playbooks" / "deep-research.md").read_text()
    assert "in any words" in (ROOT / "kit" / "checklists" / "draft-review.md").read_text()
    assert tuple(map(int, (ROOT / "kit" / "VERSION").read_text().split()[0].split("."))) >= (3, 8, 1)


def test_a_summary_heading_that_goes_on_after_its_first_words_is_still_a_summary():
    body = ("## How the text gets sent\n\nYour control system keeps the alarm rules, the priorities and the call order it already uses, and the delivery tool only turns each alarm email into a text.")
    for head in ("The Quick Answer: Purpose Decides the Rules", "At a glance: who sends what", "Summary of the setup", "Key takeaways for operators", "TL;DR - the short version"):
        text = page(f"## {head}\n\n| Part | Job |\n|---|---|\n| Control system | Keeps the alarm rules, the priorities and the call order |\n\nYour control system keeps the alarm rules, the priorities and the call order; the delivery tool only turns each alarm email into a text.",
                    body, FILLER[0], FILLER[1], FILLER[2], lead=False)
        assert not read(text)[0] and not [x for x in read(text)[1] if "two sections" in x], head
    # the same text under a plain body heading is a repeat
    text = page("## Setup details\n\nYour control system keeps the alarm rules, the priorities and the call order; the delivery tool only turns each alarm email into a text.", body, FILLER[0], FILLER[1], FILLER[2])
    assert read(text)[0] or read(text)[1]
    # a FAQ answer may still never repeat a summary
    faq = page("## The Quick Answer: Purpose Decides\n\nYour control system keeps the alarm rules, the priorities and the call order; the delivery tool only turns each alarm email into a text.",
               FILLER[0], FILLER[1], FILLER[2], "## Frequently asked questions\n\n### Who decides which alarm is urgent?\n\nThe control system decides, since it keeps the alarm rules, the priorities and the call order. The delivery tool only turns the alarm email into a text.", lead=False)
    assert any("FAQ answer" in x for x in read(faq)[0])


def test_summary_and_changes_headings_do_not_match_body_headings():
    import research_editor as E, research_repeats as R
    for h in ("The Quick Answer: Purpose Decides the Rules", "Summary", "At a Glance", "Summary of the Rules", "TL;DR"):
        assert E.SUMMARY_SECTIONS.match(h), h
    for h in ("Summary Judgment in TCPA Cases", "In Short Supply: Staff", "Short Answers Are Not Enough"):
        assert not E.SUMMARY_SECTIONS.match(h), h
    for h in ("What Changed", "What Changed in 2026", "Updates", "Updates since March", "Timeline: 2025 to 2026", "Release Notes"):
        assert R.CHANGES_SECTIONS.search(h), h
    for h in ("Send Delivery Updates by Text", "Order Updates Customers Want", "Project Timeline Texts"):
        assert not R.CHANGES_SECTIONS.search(h), h
