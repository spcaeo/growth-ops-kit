"""The language check after the fourth independent review (issue 141): list items of the page are read under a heading that only has the word sources, references or
citations in it, and a list straight under a one-line Sources label is the Sources list. Every company, place and name is made up."""
import pytest

from test_words_review3 import CITE, LOOSE, hits, rules


# ---- T1: a heading is about sources only when the whole heading says so, and an item under it is a citation only when it is written like one
@pytest.mark.parametrize("body,want", [
    ("## Data Sources We Connect\n\n- In 2025, we moved the catalogue of a shop to a new system.\n- Live since 15 December 2026, the sync runs each night.\n", ["date-format", "spelling"]),
    ("## How to Check References\n\n- Ask for two clients from 2025, and read their catalogue.\n- Call by 15 December 2026, before you sign.\n", ["date-format", "spelling"]),
    ("## Lead Sources That Work\n\n- Referrals brought 40% of sales in 2026, so agree the plan with your labour team.\n", ["spelling"]),
    ("## Traffic Sources\n\n1. Search: 53% of visits in 2026, says our catalogue.\n2. Social, up since 15 December 2026.\n", ["date-format", "spelling"]),
    ("## Local Citations\n\n- Fix your listing by 15 December 2026, or the catalogue drops.\n", ["date-format", "spelling"]),
    ("## Where the Numbers Go Wrong\n\n- In 2026, labour was 40% of cost.\n", ["spelling"]),
    ("## Data Sources\n\n- [Product catalogue](https://example.com/c)\n", ["spelling"]),
    ("**Data sources:**\n\n- Product catalogue\n- Labour hours\n", ["spelling"]),
    ("- Source: our catalogue, as of 15 December 2026\n", ["date-format", "spelling"]),
    ("### Data Sources We Connected\n\n- The driver catalogue, kept on a whiteboard until March 2026\n", ["spelling"]),
    ("## Check References\n\n- Did the final catalogue match the bid from January, and if not, why?\n", ["spelling"]),
    ("## Data Sources We Connect\n\n### CRM\n\n- In 2025, we moved the catalogue.\n", ["spelling"]),
    ("## Sources and Methodology\n\n- We counted shops on 3 March 2026, then again in June, and noted the colour of each sign.\n", ["spelling"]),
    ("## Our sources\n\n- In 2025, we read the catalogue of each shop.\n", ["spelling"]),
    ("**References**\n\n- Ask for two clients from 2025, and read their catalogue.\n", ["spelling"]),
])
def test_t1_list_items_of_the_page_are_read(body, want):
    got = rules(body)
    assert set(want) <= set(got) or got == want, (body, got)


CITATIONS = ["Labour Office, 3 March 2026", "Example Centre for Labour Studies, 2026", "[Labour Centre report](https://example.org/a)", "Labour Office: [Wages in the grey market](https://example.org/a), 3 March 2026",
             '"How the labour market changed," Centre for Work, 3 March 2026', "Roe, D. (2026). Labour in Four Towns. Centre Press.", "Centre for Work, Labour Force Survey, 3 March 2026 (read 4 March 2026)"]


@pytest.mark.parametrize("head", LOOSE + ["Our Data Sources", "Our references", "Data Sources:", "Sources & Methodology"])
@pytest.mark.parametrize("cite", CITATIONS)
def test_t1_real_citations_are_still_not_read(head, cite):
    assert hits(f"## {head}\n\n- {cite}\n") == [], (head, cite)


# ---- T2: the list straight under a one-line label
@pytest.mark.parametrize("label", ["**Sources:** Labour Office, 3 March 2026", "**Sources:** checked March 3, 2026"])
def test_t2_a_list_under_a_one_line_label_is_the_sources_list(label):
    assert hits(f"{label}\n- Centre for Work, 2026\n- {CITE}\n\nFine text.") == []
    assert rules(f"{label}\n- Centre for Work, 2026\n\nThe catalogue is ready.") == ["spelling"]
    assert rules(f"{label}\n\n- Read the catalogue\n- Open the shop\n") == ["spelling"], "after a blank line it is a list of the page"


# ---- the small ones
@pytest.mark.parametrize("title", ["Regulation 2016/679 of the European Parliament and of the Council (GDPR) of 27 April 2016", "Directive 2003/88/EC of the European Parliament and Council of 4 November 2003",
                                   "Convention (No. 81) of 11 July 1947"])
def test_more_official_titles(title):
    assert hits(f"The rule is {title}. It still holds.") == []


# ---- fifth review, U1: citations in the usual forms, under a heading or label that is not plain "Sources"
@pytest.mark.parametrize("head", ["## Our sources", "**References**", "## Medical References", "## Selected sources"])
@pytest.mark.parametrize("cite", ["Labour Office annual report, 2026", "Labour Office press release, 3 March 2026", "Park, I. (2026). Labour in Four Towns. Centre Press.",
                                  "Roe, D. (2026). Labour markets in four small towns: a review of evidence. Centre Press.", "Roe, D., & Park, J. (2026, March 3). Labour markets and how they are read. Centre Press."])
def test_u1_citations_in_the_usual_forms_are_not_read(head, cite):
    assert hits(f"{head}\n\n- {cite}\n") == [], (head, cite)


@pytest.mark.parametrize("item", ["Catalogue moved (2026). We then synced the labour data.", "The shop opened in March 2026, and the catalogue followed.", "Labour report for your team, due 3 March 2026"])
def test_u1_page_items_near_those_forms_are_read(item):
    assert "spelling" in rules(f"## Our sources\n\n- {item}\n"), item
