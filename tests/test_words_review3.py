"""The language check after the third independent review (issue 141): quotes that end in a number, long official titles, citation lists under any sources
heading, and numbers that belong to a name near a date word. Every company, place and name is made up."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "kit" / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_words_review import fails, hits  # noqa: E402


def rules(body):
    return sorted({h.rule for h in fails(body)})


# ---- P1: a digit before a quote mark is an inch mark only when the quote goes on after it
@pytest.mark.parametrize("body", [
    'The sign said "closed until 24 February 2027" and the clerk said "come back then."',
    'The old map says "Labour Centre 1912" and the new one says "City Hall."',
    'She quoted "the catalogue of 2026" and "the list of 2025" in her talk.',
    'The label read "grey, no. 7" and the box read "white."',
    'The plaque reads "Opened 15 December 1926" and the guide calls it "a gem."',
    'The label read "grey, no. 7" and the pipe is 5" wide.',
    'The label read "grey, no. 7" (the box read "white").',
    '"It didn\'t go past 46", and my grey back knew it."',
    'He said "a 27" screen in grey, which is big, is fine."',
    'The form asks for "a colour from 1 to 9" or "a grey from 10 to 12" first.',
])
def test_p1_a_quote_that_ends_in_a_number_is_still_a_quote(body):
    assert hits(body) == [], [(h.rule, h.found) for h in hits(body)]


@pytest.mark.parametrize("body,want", [
    ('They call it "the best of 2026". Others say "not yet."', ["quote-punct"]),
    ('She said "we sold out in 2026", and then "we closed."', ["quote-punct"]),
    ('He said "we sold all 46". Others say "not yet."', ["quote-punct"]),
    ('It opened "in 2026". The catalogue fits a 5" pipe.', ["spelling"]),
    ('The label read "no. 7" and the catalogue said "white."', ["spelling"]),
    ('A 5" pipe and a 7" pipe are in the catalogue.', ["spelling"]),
])
def test_p1_and_it_hides_nothing_after_it(body, want):
    assert rules(body) == want


# ---- P2: official titles, short and long
@pytest.mark.parametrize("title", [
    "Regulation (EU) 2016/679 of the European Parliament and of the Council of 27 April 2016",
    "Directive 2003/88/EC of the European Parliament and of the Council of 4 November 2003",
    "Council Regulation (EC) No 1/2003 of 16 December 2002",
    "Regulation (EU, Euratom) 2018/1046 of the European Parliament and of the Council of 18 July 2018",
    "Commission Decision 2010/87/EU of 5 February 2010",
    "Directive 2003/88/EC of 4 November 2003",
])
def test_p2_an_official_title_is_not_flagged(title):
    assert hits(f"The rule is {title}. It still holds.") == []


def test_p2_a_date_after_a_law_that_is_not_its_title_still_fails():
    for s in ("The Code of Conduct took effect as of 3 March 2026.", "The Council of Elders met on 27 April 2016.", "The Act took effect on 27 April 2016."):
        assert rules(s) == ["date-format"], s


# ---- P3: citations under any heading that names sources; the text of such a section is read
CITE = 'Example Centre for Labour Studies, "Wages," 3 March 2026'
LOOSE = ["Our sources", "Data sources", "Sources and methodology", "Sources used", "Sources cited", "9. Sources", "Official sources", "Primary sources", "Article Sources",
         "List of sources", "Sources for this guide", "Sources and fact checks", "Where we got the numbers", "Where these facts come from: sources"]


@pytest.mark.parametrize("head", LOOSE)
def test_p3_a_citation_under_a_sources_heading_is_not_read_and_its_text_is(head):
    assert hits(f"## {head}\n\n- {CITE}.\n- [Labour Centre report](https://example.org/a)\n1. {CITE}\n") == []
    assert rules(f"## {head}\n\nThe catalogue is ready.\n\n- {CITE}.\n") == (["spelling"] if head != "9. Sources" else [])
    assert rules(f"## {head}\n\n- Sync the catalogue with your own data every night.\n") == (["spelling"] if head != "9. Sources" else [])
    assert rules(f"## {head}\n\n- {CITE}.\n\n## Next\n\n- The catalogue opened in 2026.\n") == ["spelling"], "the next section is read"


@pytest.mark.parametrize("label", ["**Sources**", "**Our sources**", "Sources:"])
def test_p3_a_long_citation_under_a_bold_label_is_not_read(label):
    long = 'Example Centre for Labour Studies, "How Small Shops in Four Towns Set Their Wages and Hours Over Ten Years," Working Paper, 3 March 2026.'
    assert hits(f"{label}\n\n- {long}\n- {CITE}\n\nFine text.") == []
    assert rules(f"{label}\n\n- {long}\n\nThe catalogue is ready.") == ["spelling"]


def test_p3_a_citation_that_wraps_is_judged_whole():
    wrapped = '- Example Labour Office, "Wages in Four Towns,"\n  Centre for Work, 3 March 2026.\n- Example Labour Office, "Hours,"\nCentre for Work, 3 March 2026.\n'
    for head in ("## Our sources", "**Sources**"):
        assert hits(f"{head}\n\n{wrapped}") == [], head
        assert rules(f"{head}\n\n{wrapped}\nThe catalogue is ready.") == ["spelling"], head
    assert rules("## Our Data Sources\n\n- [CRM](https://example.org/a): syncs the catalogue every night with your team.\n") == ["spelling"]


def test_p3_a_sources_item_in_a_list_is_not_read():
    assert hits("- The shop is open.\n- **Sources:** Labour Office, 3 March 2026\n") == []


def test_references_as_an_ordinary_word_are_read():
    assert rules("References: ask for two, and the catalogue ends there.") == ["spelling"]
    assert rules("**References**\n\n- Check the catalogue license\n") == ["spelling"]


# ---- P4: a number that belongs to a name, near a date word
@pytest.mark.parametrize("body", [
    "Updated for Windows 11 October 2026 update.", "We updated Windows 11 October 2026 builds.", "Reviewed on Windows 11 October 2026 builds.",
    "Published in Chapter 7 March 2026 filings.", "Compared to 12 May 2026 orders, June was slow.", "The best of 12 May 2026 releases.",
    "We cut our bug list from 10 May 2026 reports to 3.", "We reviewed 12 May 2026 invoices.", "Powered by Windows 11 October 2026 builds.",
    "We added 10 May 2026 entries to the list.", "By Section 12 May 2026 filings were due.", "By Windows 11 October 2026 builds it was gone.",
    "iPhone 17 March 2026 sales rose.", "Room 12 March 2026 bookings are full.",
])
def test_p4_a_number_of_something_is_at_most_a_warning(body):
    assert rules(body) == [] and [h.level for h in hits(body) if h.rule == "date-format"] == ["WARN"]


@pytest.mark.parametrize("body", [
    "On 15 December 2026 prices rose.", "On Monday 15 December 2026 we met.", "Last Updated 15 December 2026", "Posted by Dana Roe 15 December 2026",
    "Posted by Dana Roe on 15 December 2026", "The plan starts as of 3 March 2026.", "It ran from 10 May 2026 to 12 May 2026.", "Compared to 12 May 2026, June was slow.",
    "Figures checked 15 December 2026.", "The meeting of 15 December 2026 was short.", "We met after 15 December 2026.", "Since 3 March 2026 sales doubled.",
    "Updated 15 December 2026.", "By Dana Roe, 15 December 2026",
])
def test_p4_a_real_date_still_fails(body):
    assert rules(body) == ["date-format"]


# ---- small ones
def test_an_apostrophe_typed_as_an_opening_mark_hides_nothing():
    assert rules("The \u201890s catalogue and the rock \u2019n\u2019 roll years.") == ["spelling"]
    assert rules("The \u201890s catalogue and the rock \u2018n\u2019 roll years.") == ["spelling"]


def test_a_fail_says_where_a_reviewed_exception_goes():
    import draft_words as W
    import draft_words_rules as R
    h = R.Hit("spelling", "FAIL", "catalogue", "catalog", 3)
    assert "spelling_allow" in W.render("x", [h], "en-US", "why") and "spelling_allow" not in W.render("x", [], "en-US", "why")
