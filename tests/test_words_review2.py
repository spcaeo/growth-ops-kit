"""The language check after the second independent review (issue 141): a code span that names a masker's opener, Sources headings that are whole headings, honest layouts,
dates after a date word, apostrophes, quotes after common words, and the issue's own lines. Every company, product and name is made up."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "kit" / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import draft_words_terms as TERMS  # noqa: E402
from test_words import by_rule  # noqa: E402
from test_words_review import fails, found, gate, hits  # noqa: E402

PAIR = "The catalogue costs a lot. We met on 15 December 2026."


def levels(body, rule=None):
    return [(h.rule, h.level) for h in hits(body) if rule is None or h.rule == rule]


# ---- N2: every opener the masker knows, named inside a code span, must not hide what follows ---------------------------------
OPENERS = ["<!--", "<pre>", "<code>", "</code>", "<kbd>", "<style>", "<script>", "<samp>", "[Content notes:", "[note:", "```", "~~~", '"', "\u201c", "\u2018", "'", "<", "[x](",
           "[^1]:", "**Sources:**", "Sources:", "## Sources", "> ", "|", "- ", "    ", "<details>", "<br>", "&nbsp;"]


@pytest.mark.parametrize("opener", OPENERS)
@pytest.mark.parametrize("shape", ["start", "middle", "same-paragraph", "own-line"])
def test_n2_an_opener_inside_a_code_span_hides_nothing_after_it(opener, shape):
    span = f"`` {opener} ``"
    body = {"start": f"{span} is what we mean.\n\n{PAIR}",
            "middle": f"Use the {span} marker for that.\n\n{PAIR}",
            "same-paragraph": f"Use the {span} marker for that. {PAIR}",
            "own-line": f"Use the marker:\n{span}\n\n{PAIR}"}[shape]
    assert {h.rule for h in fails(body)} == {"spelling", "date-format"}, (opener, shape)


def test_n2_pre_named_in_a_code_span_or_a_sentence_is_not_a_code_block():
    for body in (f"Use the `<pre>` tag for code. {PAIR}", f"Use the <pre> tag for code, never <pre> alone.\n\n{PAIR}", f"`<pre>`\n\n{PAIR}"):
        assert {h.rule for h in fails(body)} == {"spelling", "date-format"}, body


def test_n2_a_real_pre_style_or_script_block_is_still_not_read():
    assert hits("<pre>\ncolour: grey\n</pre>\n\n<style>\n.note { color: grey; }\n</style>\n\n<script>\nvar colour = 1;\n</script>\n\nFine text.") == []
    assert hits("Text <code>colour grey</code> and <kbd>labour</kbd> here.") == []


def test_n2_a_style_tag_that_never_closes_does_not_hide_the_rest():
    assert {h.rule for h in fails(f"<style>\n\n{PAIR}")} == {"spelling", "date-format"}


# ---- N3: a Sources section is skipped only when the whole heading is a sources heading ---------------------------------------------
READ = ["Source Code Ownership", "Source Code and IP: Who Owns It?", "Reference Checks Before You Hire", "References From Past Clients", "Reference Architecture",
        "Sources We Trust and Why", "Citation Building Services", "Citations: How They Help", "Source records to keep", "Bibliography Tools We Like",
        "Where the facts come from: sources", "Reference or Source?"]


@pytest.mark.parametrize("head", READ)
def test_n3_an_ordinary_heading_that_starts_with_a_sources_word_is_read(head):
    assert {h.rule for h in fails(f"## {head}\n\n{PAIR}")} == {"spelling", "date-format"}, head


@pytest.mark.parametrize("head", ["Sources", "References", "Citations", "Works cited", "Bibliography", "Further reading", "Sources and further reading", "Sources & References",
                                  "Sources, References and Notes", "Sources (checked December 15, 2026)", "Sources: checked December 15, 2026", "References and Citations",
                                  "**Sources**", "Footnotes"])
def test_n3_a_whole_sources_heading_is_skipped(head):
    assert hits(f"Fine text.\n\n## {head}\n\n- Labour Office, 15 December 2026.\n\nThe colour of the catalogue.") == []


def test_n3_a_bold_references_label_over_real_page_text_is_read():
    assert {h.rule for h in fails(f"**References**\n\n- {PAIR}\n- Ask each firm for three references.")} == {"spelling", "date-format"}
    assert hits("**References**\n\n- Labour Office, Prices, 15 December 2026.\n- [Centre for Labour](https://example.com/labour)\n\nFine text.") == []


def test_n3_the_built_page_reads_the_same_headings():
    assert gate("<h2>Source Code Ownership</h2><p>We met on 3 March 2026.</p>").level == "WARN"
    assert gate("<h2>Reference Checks Before You Hire</h2><p>We met on 3 March 2026.</p>").level == "WARN"
    assert gate("<h2>Sources</h2><p>We met on 3 March 2026.</p>").level == "OK"
    assert gate("<p>Sources: Labour Office, 3 March 2026.</p>").level == "OK"


# ---- N4: honest layouts give no FAIL -----------------------------------------------------------------------------------------
@pytest.mark.parametrize("name,body", [
    ("inline-sources", "**Sources:** Labour Office (3 March 2026).\n\nFine text."),
    ("inline-sources-wraps", "Sources: Labour Office (3 March 2026)\nand the Centre for Labour, 15 December 2026.\n\nFine text."),
    ("style", "<style>\n.note { color: grey; }\n</style>\n\nFine text."),
    ("script", "<script>\nvar colour = 1;\n</script>\n\nFine text."),
    ("fence-in-list", "1. Open the file.\n\n    ```\n    one\n\n    colour = \"grey\"\n    ```\n\n2. Save it."),
    ("fence-in-nested-list", "- Step one:\n  - Run:\n\n        ```\n        a\n\n        colour = 1\n        ```\n- Step two."),
    ("footnote-wraps", "Fine text.[^1]\n\n[^1]: A note that wraps\n    onto Labour Office, 3 March 2026.\n\nMore text."),
    ("footnote-lazy", "Fine text.[^1]\n\n[^1]: A note that wraps\nonto Labour Office, 3 March 2026.\n\nMore text."),
    ("footnote-two-paragraphs", "Fine text.[^1]\n\n[^1]: First part.\n\n    Second part about Labour Office, 3 March 2026.\n\nMore text."),
    ("inch-in-quote", 'He wrote: "It didn\'t go past 46", and my back knew it."'),
    ("inch-in-quote-2", 'She said "a 24" screen, a 27" screen and a 32" screen are all fine."'),
    ("curly-single", "\u2018The catalogue is late\u2019, he said."),
    ("curly-single-2", "She called it \u2018the worst colour we have seen\u2019. Then she left."),
])
def test_n4_honest_layouts_give_no_fail(name, body):
    assert fails(body) == [], [(h.line, h.rule, h.found) for h in fails(body)]


def test_n4_text_after_a_wrapped_footnote_and_an_inline_sources_line_is_read():
    assert {h.rule for h in fails(f"Fine.[^1]\n\n[^1]: A note\n    that wraps.\n\n{PAIR}")} == {"spelling", "date-format"}
    assert {h.rule for h in fails(f"**Sources:** Labour Office (3 March 2026).\n\n{PAIR}")} == {"spelling", "date-format"}


def test_n4_a_digit_before_a_quote_mark_closes_it_when_no_other_mark_follows():
    assert [h.level for h in by_rule(hits('The sign reads "Chapter 5". Then more.'), "quote-punct")] == ["WARN"]


# ---- N5 and N6: dates -------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("sentence", [
    "The Code of Conduct took effect as of 3 March 2026.", "The Fair Pay Law sets rates as of 3 March 2026.", "Under the Act, rates rose as of 3 March 2026.",
    "Order before the end of 3 March 2026.", "Prices are valid as of 3 March 2026.", "The Order was signed on or after 3 March 2026."])
def test_n5_a_day_first_date_after_as_of_or_end_of_is_a_fail(sentence):
    assert levels(sentence, "date-format") == [("date-format", "FAIL")], sentence


@pytest.mark.parametrize("sentence", [
    "Directive 2003/88/EC of 4 November 2003 sets the limit.", "The Act of 4 July 1946 stands.", "Regulation (EU) 2016/679 of 27 April 2016 applies.",
    "Council Directive 93/104/EEC of 23 November 1993 was replaced.", "Law No. 5 of 3 March 1931 is old.", "Decision 2009/1 of 7 May 2009 passed."])
def test_n5_an_official_title_itself_is_not_flagged(sentence):
    assert levels(sentence, "date-format") == [], sentence


@pytest.mark.parametrize("sentence", [
    "On 15 December 2026 prices rose.", "On Monday 15 December 2026 we met.", "Since 15 December 2026 customers pay more.", "We met on 15 December 2026 Acme said.",
    "Last Updated 15 December 2026", "Posted by Dana Roe 15 December 2026.", "Prices hold until 15 December 2026 Acme says.",
    "Updated 15 December 2026", "The sale ends Friday 18 December 2026.", "By 15 December 2026 teams grew."])
def test_n6_a_date_after_a_date_word_or_a_weekday_is_a_fail(sentence):
    assert levels(sentence, "date-format") == [("date-format", "FAIL")], sentence


@pytest.mark.parametrize("sentence", ["The Windows 11 October 2026 update broke this.", "Our top 10 May 2026 picks are below.", "We sent 12 May 2026 invoices.",
                                      "We cut our list from 10 May 2026 Harbor Labs reports to 3."])
def test_n6_a_day_with_no_date_word_before_it_stays_a_warn(sentence):
    assert levels(sentence, "date-format") == [("date-format", "WARN")], sentence


# ---- N7: an apostrophe is not a quote ---------------------------------------------------------------------------------------
@pytest.mark.parametrize("body", [
    "The '90s were big. Our catalogue ran on 15 December 2026, and the teams' work grew.",
    "Rock 'n' roll was big in the '60s. The catalogue ran long, and the teams' work grew.",
    "The '90s were big, and the catalogue grew. The teams' work grew too.",
    "The owners' catalogue and the clients' colour charts.",
    "The 'cool' era. The teams' catalogue grew and then the teams' labour cost fell.",
])
def test_n7_an_apostrophe_never_opens_or_closes_a_quote_over_real_errors(body):
    assert {h.rule for h in hits(body)} >= {"spelling"}, found(body)


def test_n7_a_single_quoted_phrase_is_still_masked():
    assert hits("He said 'the catalogue is late' today.") == []


# ---- N8: a quote after a common word is a WARN, not silence -----------------------------------------------------------------
@pytest.mark.parametrize("sentence", ['The answer was "we do not know yet".', 'In reply she said "we do not know yet".', 'Her text said "we do not know yet".',
                                      'The value is "in the people who stay".', 'He said "it runs Node.js very well".', 'They send "we do not know yet".'])
def test_n8_a_quote_after_answer_reply_text_value_or_send_is_a_warn_not_silence(sentence):
    assert [h.level for h in by_rule(hits(sentence), "quote-punct")] == ["WARN"], sentence


def test_n8_a_short_quote_that_is_a_literal_stays_quiet():
    assert by_rule(hits('Type "node.js", then press Enter.'), "quote-punct") == []
    assert by_rule(hits('Open "report.pdf", then close it.'), "quote-punct") == []


def test_small_a_comma_with_no_space_after_the_quote_is_read():
    assert [h.level for h in by_rule(hits('He said "the list is long",and left.'), "quote-punct")] == ["FAIL"]


# ---- the terms setting -------------------------------------------------------------------------------------------------------
def test_a_wrong_terms_setting_is_reported_and_the_builtin_entry_stays_on():
    terms, problems = TERMS.merged_terms({"terms": {"ecommerce": 5}})
    assert any('"ecommerce"' in p and "stays on" in p for p in problems)
    assert any(t["preferred"] == "ecommerce" and "eCommerce" in t["variants"] for t in terms)
    terms, problems = TERMS.merged_terms({"terms": {"ecommerce": []}})
    assert problems == [] and not any(t["preferred"] == "ecommerce" for t in terms)


# ---- the issue's own lines, one table (made-up names) ------------------------------------------------------------------------
TITLE_CASE = "## Success Stories Created By Our Team\n\n## Why Choose Harbor Labs As Your Partner\n\n## How We Price Plans\n\n## What to Look For\n\n### 5. 64 Foxes\n"
CARDS = "## Success Stories\n\n### Built a Scalable Learning Platform for Crews\n\n### Fleet App for Crews\n\n### Marketplace Platform\n"
ISSUE_FAIL = [
    ("spelling", "A simple catalogue with standard checkout."), ("spelling", "A licence is needed for the fulfilment centre."), ("spelling", "Labour costs fell."),
    ("date-format", "Figures checked 15 December 2026."), ("date-format", "Prices hold until 24 February 2027."), ("date-format", "We met on 3 March 2026 in town."),
    ("quote-punct", 'Lists "written by one of the companies on the list". This list has the same problem.'),
    ("quote-punct", 'They "typically take on larger or more complex projects", such as rollouts.'),
    ("quote-punct", 'One commenter said "The quality of the work has been abysmal". **Fix:** compare cost.'),
]
ISSUE_WARN = [
    ("british-usage", "Confirm you can deploy, then agree the support plan."), ("british-usage", "## Offshore Saving\n\nText."), ("british-usage", "There is no cover when the owner is away."),
    ("british-usage", "The budget goes on tools."), ("british-usage", "Teams are coping with demand."), ("british-usage", "We agree the rollout plan."),
    ("number-start", "Crews plan on a route board. 800 to 900 crew members use the app each winter."), ("range", "We reply within 24-48 hours."),
    ("range", "A fee of $10-$25 applies."), ("heading-case", TITLE_CASE), ("heading-case", TITLE_CASE.replace("Delivered", "Created")), ("heading-verb", CARDS),
]


@pytest.mark.parametrize("rule,text", ISSUE_FAIL)
def test_the_issues_fail_lines_still_fail(rule, text):
    assert any(h.rule == rule and h.level == "FAIL" for h in hits(text)), (rule, text)


@pytest.mark.parametrize("rule,text", ISSUE_WARN)
def test_the_issues_warn_lines_still_warn(rule, text):
    got = [h for h in hits(text) if h.rule == rule]
    assert got and {h.level for h in got} == {"WARN"}, (rule, text)


def test_the_issues_two_false_positives_never_fail():
    assert fails(TITLE_CASE) == []
    assert not [h for h in hits(TITLE_CASE) if "64" in h.found or "Look For" in h.found]


def test_the_issue_table_is_nine_fail_lines_and_twelve_warn_lines():
    assert (len(ISSUE_FAIL), len(ISSUE_WARN)) == (9, 12)


# ---- honest drafts of the second review: no FAIL ----------------------------------------------------------------------------
MUSIC = """
The '90s were a loud decade. Rock 'n' roll had come back, and the teams' work showed it. Critics called it "the loudest year on record," and most agreed.

- Nirvana's "Smells Like Teen Spirit" opened the decade.
  - It sold in the millions.
    - Fans still say 'it changed everything for us' today.
- The '80s ended in March 1991.

| Band | Quote |
|---|---|
| Acme Five | "We played too loud." |
| Harbor Trio | "We never stopped." |

## A short timeline

1. In 1991, the first album came out.
2. By 1994, the label sold 4 million copies.

He wrote, "It didn't go past 46", and my back knew it."
"""
TAX = """
The Fair Pay Act of 4 July 1946 set the rate.[^1] Directive 2003/88/EC of 4 November 2003 sets the limit.

> "The employer bears the burden of proof in all cases of this kind, as the court held in its decision,
> and the burden does not shift."

## What to keep

- Keep each invoice for six years.

## Sources

- Labour Office, "Rates," 3 March 2026.

[^1]: Acme Tax Office, Fair Pay Act, 4 July 1946,
    as amended on 3 March 2026 by the Labour Office.
"""
DESK = """
We tested the Riser Pro, a 27" standing desk, and a 24" monitor arm. The 15" laptop tray is too small.

<table>
<tr><td>Desk</td><td>Height</td></tr>
<tr><td>Riser Pro</td><td>29" to 48"</td></tr>
</table>

The 16" riser costs $120. Updated for the Riser Pro 2 May 2026 firmware.
"""
HOWTO_2 = """
## Step 1: Set up

1. Create the file:

    ```
    colour = "grey"

    labour = 3
    ```

2. Add the style:

<style>
.note { color: grey; }
</style>

<details>
<summary>More</summary>

Text about the setup.

</details>

~~~~
```
colour
```
~~~~

Run `growth words` when you are done. The `<pre>` tag is not needed.
"""
ROUNDUP = """
We compared six plans on price and support.
**Sources:** Labour Office (3 March 2026) and Acme Research (15 December 2026).

Plan A costs $25 per month. Plan B costs $40, and Plan C costs $60.

## Sources

- Pricing page, 3 March 2026.
"""


@pytest.mark.parametrize("name,body", [("music", MUSIC), ("tax", TAX), ("desk", DESK), ("howto", HOWTO_2), ("roundup", ROUNDUP)])
def test_the_second_reviews_honest_drafts_give_no_fail(name, body):
    fs = fails(body)
    assert fs == [], [(h.line, h.rule, h.found) for h in fs]
