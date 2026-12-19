"""Rule 93 on drafts: `growth words <page folder>` (eight checks), `growth words --cluster`, the reader check that runs it, and the gate check words.language.

The patterns are the ones a real seven-page cluster reached its owner with (issue 141); every company, product and place here is made up."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "kit" / "tools"))
import draft_words as W  # noqa: E402
import draft_words_rules as R  # noqa: E402
import draft_words_terms as TERMS  # noqa: E402
from gatelib import CHECKS  # noqa: E402
from gatelib.core import Ctx, run_check  # noqa: E402

TEL = "55" + "5-12" + "34"                                          # built from parts: the leak check reads a phone number in a file
TOLL = "1-80" + "0-55" + "5-01" + "00"
PAREN = "(55" + "5) 123" + "-4567"

DETAILS = """## Page details

For whoever builds the page. This table is not part of the page.

| Detail | Value |
|---|---|
| Title (H1) | Hire Acme Developers |
| Address (URL) | {addr} |
| Note | Figures checked 15 December 2026 by the colour team |

---

"""


def draft(body: str, addr="/hire-acme-developers/") -> str:
    return DETAILS.format(addr=addr) + "# Hire Acme Developers\n\n" + body.strip() + "\n"


def folder(tmp_path, body, name="K101-cost", cfg=None, addr="/hire-acme-developers/") -> Path:
    root = tmp_path / "project"
    d = root / "deliverables" / name
    d.mkdir(parents=True, exist_ok=True)
    (root / "growth.json").write_text(json.dumps(cfg or {"spelling": "en-US"}))
    (d / "page-draft.md").write_text(draft(body, addr))
    return d


def hits_of(tmp_path, body, **kw):
    f = folder(tmp_path, body, **kw)
    hits, loc, _ = W.check_folder(f)
    return hits


def by_rule(hits, rule):
    return [h for h in hits if h.rule == rule]


# ---- FAIL rules: the issue's own sentence patterns ---------------------------------------------------------------------------
def test_british_spellings_fail_with_a_line_number_and_the_us_form(tmp_path):
    hits = hits_of(tmp_path, "A simple catalogue with standard checkout.\n\n| Type | Open-source framework under the [MIT licence] |\n\nLabour is the biggest line.")
    sp = {(h.line, h.found.lower(), h.fix.lower()) for h in by_rule(hits, "spelling")}
    assert len(sp) == 3 and {x[2] for x in sp} == {"catalog", "license", "labor"}
    assert all(h.level == "FAIL" for h in by_rule(hits, "spelling"))
    assert all(h.line > 10 for h in hits)                             # the Page details table (a "colour team" in its Note row) is never read


def test_day_month_year_dates_fail_and_us_dates_pass(tmp_path):
    hits = by_rule(hits_of(tmp_path, "Figures checked 15 December 2026.\n\nAcme 12's fixes end on 24 February 2027, and Acme 13's on 17th March 2028.\n\n"
                                      "We checked on December 15, 2026, in May 2026, and on 2026-12-15. Sales ran 5-10 May 2026. The 15th century."), "date-format")
    assert sorted((h.found, h.fix) for h in hits) == [("15 December 2026", "December 15, 2026"), ("17th March 2028", "March 17, 2028"),
                                                      ("24 February 2027", "February 24, 2027"), ("5-10 May 2026", "May 5-10, 2026")]
    assert all(h.level == "FAIL" for h in hits)


def test_a_day_and_month_with_no_year_is_read_only_after_a_date_word(tmp_path):
    hits = by_rule(hits_of(tmp_path, "The offer ends on 24 February. We hired 3 March graduates. Meet on 25/12/2026."), "date-format")
    assert [h.found for h in hits] == ["24 February", "25/12/2026"]
    assert hits[1].fix == "December 25, 2026"


def test_a_period_or_comma_outside_the_closing_quote_fails(tmp_path):
    body = ('Most say "top 10" lists "written by one of the companies on the list". This list has the same problem.\n\n'
            'They "typically take on larger or more complex projects", such as enterprise rollouts.\n\n'
            'One commenter on offshoring said "The quality of the work has been abysmal". **Fix:** compare cost.')
    hits = by_rule(hits_of(tmp_path, body), "quote-punct")
    assert len(hits) == 3 and all(h.level == "FAIL" for h in hits)
    assert hits[0].found.endswith('list".') and hits[0].fix.endswith('list."')
    assert hits[1].found.endswith('projects",') and hits[1].fix.endswith('projects,"')


def test_curly_quotes_are_read_too(tmp_path):
    hits = by_rule(hits_of(tmp_path, "They called it \u201cthe worst list we have seen\u201d. Then \u201cit was fine.\u201d Done."), "quote-punct")
    assert len(hits) == 1 and hits[0].level == "FAIL"


def test_one_quoted_word_is_only_a_warn(tmp_path):
    hits = by_rule(hits_of(tmp_path, 'The word "free", used alone, is a promise.'), "quote-punct")
    assert [h.level for h in hits] == ["WARN"]


# ---- WARN rules --------------------------------------------------------------------------------------------------------------
def test_british_wording_warns_in_headings_and_text(tmp_path):
    body = ("## Is the Claimed Saving Real?\n\n- **Main risk** is one person, so there is no cover when the owner is away.\n\n"
            "Confirm you can deploy without the vendor, then agree the rollout plan.\n\nThe budget goes on tools, hosting and licenses.\n\n"
            "Teams are coping with demand.")
    hits = by_rule(hits_of(tmp_path, body), "british-usage")
    assert {(h.found, h.fix) for h in hits} == {("Claimed Saving", "Claimed Savings"), ("no cover", "no backup"), ("agree the", "agree on the"),
                                               ("budget goes on", "budget goes to"), ("coping with", "handling")}
    assert {h.level for h in hits} == {"WARN"}


def test_numeral_at_a_sentence_start_warns_but_a_list_item_cell_heading_and_year_do_not(tmp_path):
    body = ("Crews plan on a route board. 300 to 400 drivers use the app each winter.\n\n- 800 crew members use it.\n\n1. 24 hours later\n\n"
            "| Crew | Count |\n|---|---|\n| North | 800 |\n\n## 5 Ways to Save\n\n2026 was busy. In 1999, 3 teams won. Version 0.6.0 adds a look. 5G is here. 3D tools help.")
    hits = by_rule(hits_of(tmp_path, body), "number-start")
    assert len(hits) == 1 and hits[0].found.startswith("300 to 400") and hits[0].level == "WARN"


def test_the_second_sentence_of_a_list_item_can_start_with_a_numeral(tmp_path):
    hits = by_rule(hits_of(tmp_path, "- Crews use the board. 800 crew members log in daily."), "number-start")
    assert len(hits) == 1


def test_hyphenated_ranges_warn_but_other_number_pairs_do_not(tmp_path):
    body = ("We answer within 12-24 hours. A fee of $10-$25 or 10-20% applies.\n\nCall " + TEL + " or " + TOLL + " or " + PAREN + " on 2026-12-15 for COVID-19 advice. "
            "Open 24-7. The 2026-27 season ended 3-2. ZIP 90210-1234, version 2.4-3, ISO 9001-2015.\n\n| Delay | 24-48 hours |\n|---|---|")
    hits = by_rule(hits_of(tmp_path, body), "range")
    assert sorted((h.found, h.fix) for h in hits) == [("$10-$25", "$10 to $25"), ("10-20%", "10 to 20%"), ("12-24 hours", "12 to 24 hours")]


TITLE_CASE = """## Projects Delivered By Our Acme Team

## Why Choose Harbor Labs As Your Planning Partner

## What to Look For

### 5. 64 Foxes

## How to Sign Up for the Program

## Tools and Tips for Growth

## What It Costs: A Plain Answer

## Pay as You Go
"""


def test_heading_case_warns_on_small_words_in_a_title_case_page_only(tmp_path):
    hits = by_rule(hits_of(tmp_path, TITLE_CASE), "heading-case")
    assert {(h.found, h.fix) for h in hits} == {("Delivered By", "Delivered by"), ("Labs As", "Labs as")}
    assert {h.level for h in hits} == {"WARN"}
    sentence_case = "## Success stories created By our team\n\n## Why we chose Acme As a partner\n\n## What it costs By the hour\n\n## Plans With extras"
    assert by_rule(hits_of(tmp_path, sentence_case), "heading-case") == []


def test_a_company_name_heading_and_a_phrasal_verb_never_fail(tmp_path):
    hits = hits_of(tmp_path, TITLE_CASE)
    assert not [h for h in hits if h.line and h.found in ("5. 64 Foxes", "64 Foxes", "What to Look For", "Look For", "To Look")]
    assert not [h for h in hits if h.level == "FAIL"]
    assert by_rule(hits_of(tmp_path, "## What to Look For\n\n## Where to Look For It\n\n## How to Log In\n\n## Set Up and Go"), "heading-case") == []


def test_heading_verb_warns_when_the_other_cards_are_noun_phrases(tmp_path):
    body = "## Success Stories\n\n### Built a Fast Booking App That Cut Wait Times by 40 Percent\n\n### Fleet App for Crews\n\n### Marketplace Platform\n"
    hits = by_rule(hits_of(tmp_path, body), "heading-verb")
    assert len(hits) == 1 and hits[0].level == "WARN" and hits[0].fix.startswith("A Fast Booking App")
    assert by_rule(hits_of(tmp_path, "### Built a Fleet App\n\n### Built a Marketplace\n\n### Built a Crew Board"), "heading-verb") == []
    assert by_rule(hits_of(tmp_path, "### Managed Hosting\n\n### Fleet App\n\n### Marketplace"), "heading-verb") == []


# ---- false positives: correct US English must give 0 FAIL and 0 WARN ----------------------------------------------------------
CLEAN = """
Acme builds apps for crews. We checked all figures on December 15, 2026, and again in May 2026. The old plan ended 2026-12-15.

## What a catalog costs

A simple catalog with standard checkout is cheaper. Labor is the biggest line, and the center of the plan is a license.

Saving time matters more than saving money. The book cover is red, and a cover letter helps. The story goes on to explain why. Life goes on. The list goes on.
We agree on the plan, and we agree that the price is fair. Coping with stress is hard. There is no coverage gap.

Reply "STOP". Type `"yes".` and press enter. Search for "acme pricing". Type "hello world".
"Why?" she asked. He asked, "Why?" and left. Did she say "Stop!" or "Go!" before leaving?
The report said "growth is slow."[^1] Read "cheap hosting." [See the list](https://example.com/list).
**"Done."** is the goal. She said, "He told me 'no.'" The sign read "15 December 2026." A 5" screen and a 6'2" player met.
They said \u201cit was fine.\u201d Then \u201cwhy?\u201d Both said \u201cyes,\u201d and left. The `"a".` snippet stays.
Dates in links stay: [the March post](https://example.com/archive/15-december-2026) and https://example.com/2026/15-December-2026/ too.
She quoted a client: "We answer within 12-24 hours." He added "On 15 December 2026 we agreed the plan."

- 800 crew members use it.
- Call @@TEL@@ or @@TOLL@@. Open 24-7 for COVID-19 help, score 3-2, the 2026-27 season, ZIP 90210-1234, version 2.4-3.
- A fee of $10 to $25 and 24 to 48 hours.

1. 24 hours later

| Crew | Count | Delay |
|---|---|---|
| North | 800 | 24 to 48 hours |

2026 was busy. In 1999, 3 teams won. A 5G rollout helps. Version 0.6.0 adds a look. $25,000 is typical.

## Why 5 teams switch

### 5. 64 Foxes

[content note: replace 15 December 2026 and catalogue with the client's own words]

## Sources

- Labour office catalogue, 15 December 2026. "A quote", cited.
"""


def test_a_clean_us_page_gives_no_fail_and_no_warn(tmp_path):
    hits = hits_of(tmp_path, CLEAN.replace("\\u201c", "\u201c").replace("\\u201d", "\u201d").replace("@@TEL@@", TEL).replace("@@TOLL@@", TOLL))
    assert hits == [], [(h.line, h.rule, h.found) for h in hits]


def test_the_check_reads_the_page_after_its_h1_and_skips_comments_code_and_notes(tmp_path):
    body = "<!-- catalogue 15 December 2026 -->\n\n```\ncatalogue 15 December 2026 \"x\".\n```\n\nFine text.\n\n[Content notes: fix the catalogue]\n"
    assert hits_of(tmp_path, body) == []


def test_text_in_quotes_is_not_edited(tmp_path):
    assert hits_of(tmp_path, 'One buyer wrote "the catalogue was ready on 15 December 2026 at 24-48 hours of labour." That was all.') == []


def test_a_links_words_are_page_text_but_its_address_is_not(tmp_path):
    hits = hits_of(tmp_path, "See the [catalogue of options](https://example.com/catalogue-colour-15-December-2026) for details.")
    assert [h.found for h in hits] == ["catalogue"]


# ---- locales -----------------------------------------------------------------------------------------------------------------
def test_an_en_gb_project_is_not_faulted_for_british_forms_and_the_output_says_the_us_rules_did_not_run(tmp_path, capsys):
    body = ('A simple catalogue. Figures checked 15 December 2026. They "typically take on larger projects", such as rollouts. We agree the plan; there is no cover.\n\n'
            "## Success Stories Created By Our Team\n\n## Why Choose Us As Your Partner\n\n## What to Look For")
    f = folder(tmp_path, body, cfg={"spelling": "en-GB"})
    assert W.main([str(f)]) == 0
    out = capsys.readouterr().out
    assert "en-GB" in out and "are en-US rules and are not run" in out and "0 FAIL, 0 WARN" in out
    hits = W.check_folder(f)[0]
    assert W.language_hits(draft("A simple catalog."), "en-GB")[0].fix == "catalogue"                # the US form is the fault in en-GB
    assert hits == []


def test_en_ca_checks_spelling_but_not_the_us_only_rules(tmp_path):
    f = folder(tmp_path, "Pick the colour and the catalogue. Checked on 15 December 2026, with a tyre. We answer within 12-24 hours.", cfg={"spelling": "en-CA"})
    hits, loc, _ = W.check_folder(f)
    assert loc == "en-CA" and {h.rule for h in hits} == {"spelling", "range"}
    assert {h.found for h in by_rule(hits, "spelling")} == {"tyre"}                       # colour and catalogue are right in en-CA


def test_a_locale_per_path_is_read_from_the_drafts_address(tmp_path):
    cfg = {"spelling": {"/": "en-US", "/ca/": "en-CA"}}
    f = folder(tmp_path, "Pick the colour.", cfg=cfg, addr="https://example.com/ca/pricing/")
    assert W.check_folder(f)[0] == []
    f2 = folder(tmp_path, "Pick the colour.", name="K106-x", cfg=cfg, addr="/pricing/")
    assert [h.found for h in W.check_folder(f2)[0]] == ["colour"]


def test_a_locale_with_no_list_is_not_checked_and_says_so(tmp_path, capsys):
    f = folder(tmp_path, "La couleur. 15 December 2026.", cfg={"spelling": "fr-CA"})
    assert W.main([str(f)]) == 0
    out = capsys.readouterr().out
    assert "NOT CHECKED" in out and "Nothing was checked" in out and "Nothing to fix" not in out


def test_spelling_allow_and_the_allow_file_keep_brand_words(tmp_path):
    f = folder(tmp_path, "Our Trust Centre has a catalogue and a colour chart.", cfg={"spelling": "en-US", "spelling_allow": ["trust centre", "colour"]})
    assert [h.found for h in W.check_folder(f)[0]] == ["catalogue"]
    root = f.parent.parent
    (root / "allow.txt").write_text("catalogue  # the product's own name\n")
    (root / "growth.json").write_text(json.dumps({"spelling": "en-US", "spelling_allow_file": "allow.txt"}))
    assert [h.found for h in W.check_folder(f)[0]] == ["Centre", "colour"]


# ---- the command and the reader check ----------------------------------------------------------------------------------------
def test_exit_code_is_1_with_a_fail_and_0_with_only_warns(tmp_path, capsys):
    f = folder(tmp_path, "Figures checked 15 December 2026.\n\nWe answer within 12-24 hours.")
    assert W.main([str(f)]) == 1
    out = capsys.readouterr().out
    assert 'FAIL words.date-format' in out and '"15 December 2026" -> en-US "December 15, 2026"' in out and "L" in out
    assert out.strip().splitlines()[-1] == "1 FAIL, 1 WARN. Fix the FAILs before the reader review."
    g = folder(tmp_path, "We answer within 12-24 hours.", name="K104-y")
    assert W.main([str(g)]) == 0
    assert 'WARN words.range' in capsys.readouterr().out
    assert W.main([str(tmp_path)]) == 2


def test_the_growth_command_runs_it(tmp_path):
    f = folder(tmp_path, "A simple catalogue.")
    r = subprocess.run([str(ROOT / "growth"), "words", str(f)], capture_output=True, text=True, env={**__import__("os").environ, "GROWTH_QUIET": "1"})
    assert r.returncode == 1 and "words.spelling" in r.stdout


def test_research_reader_runs_the_language_check(tmp_path):
    import research
    f = folder(tmp_path, "Figures checked 15 December 2026. We answer within 12-24 hours.")
    code, text = research.reader_check(f)
    assert code == 1
    assert "problem: words.date-format line" in text and "note: language: 1 WARN (range x1)" in text
    g = folder(tmp_path, "We answer within 12-24 hours.", name="K105-z")
    code2, text2 = research.reader_check(g)
    assert "problem: words." not in text2 and "note: language: 1 WARN" in text2


# ---- one term across a cluster -----------------------------------------------------------------------------------------------
def cluster(tmp_path, texts, cfg=None):
    root = tmp_path / "project"
    root.mkdir(exist_ok=True)
    (root / "growth.json").write_text(json.dumps(cfg or {}))
    out = []
    for name, body in texts.items():
        d = root / "deliverables" / name
        d.mkdir(parents=True, exist_ok=True)
        (d / "page-draft.md").write_text(draft(body))
        out.append(d)
    return out


def test_one_term_written_three_ways_is_flagged_with_counts_per_page(tmp_path):
    fs = cluster(tmp_path, {"K102-firms": "eCommerce stores. " * 6 + "We run ecommerce.", "T07-hire": "An eCommerce app, an E-Commerce app and an ecommerce app.",
                            "K103-out": "We use ecommerce and backend tools. Our back end is fast. The backend, a U.S. buyer and USA rules. In the US we sell. Tell us."})
    lines = TERMS.cluster_report(fs, {})
    ecom = next(l for l in lines if l.startswith('WARN words.one-term "ecommerce"'))
    assert "eCommerce (K102 x6, T07 x1)" in ecom and "E-Commerce (T07 x1)" in ecom and ecom.endswith("preferred: ecommerce")
    assert any('"back end": backend (K103 x2)' in l for l in lines)
    us = next(l for l in lines if l.startswith('WARN words.one-term "US"'))
    assert "U.S. (K103 x1)" in us and "USA (K103 x1)" in us and "us (" not in us


def test_a_term_used_one_way_by_every_draft_is_not_flagged_unless_the_project_chose_another(tmp_path):
    fs = cluster(tmp_path, {"K1-a": "Our backend is fast.", "K2-b": "The backend scales."})
    assert TERMS.cluster_report(fs, {}) == []
    lines = TERMS.cluster_report(fs, {"terms": {"back end": ["backend"]}})
    assert lines and "preferred: back end" in lines[0]


def test_the_projects_preferred_form_wins_and_can_switch_a_builtin_off(tmp_path):
    fs = cluster(tmp_path, {"K1-a": "An ecommerce site and an eCommerce site.", "K2-b": "Our Crewboard ad and CrewBoard post. The timezone and time zone."})
    lines = TERMS.cluster_report(fs, {"terms": {"eCommerce": ["ecommerce"], "CrewBoard": ["Crewboard"], "time zone": []}})
    assert any(l.startswith('WARN words.one-term "eCommerce": ecommerce (K1 x1)') for l in lines)
    assert any(l.startswith('WARN words.one-term "CrewBoard": Crewboard (K2 x1)') for l in lines)
    assert not any('"time zone"' in l for l in lines) and not any('"ecommerce"' in l.split(":")[0] for l in lines)


def test_cluster_command_prints_warns_and_exits_0(tmp_path, capsys):
    fs = cluster(tmp_path, {"K1-a": "ecommerce", "K2-b": "E-Commerce here."})
    assert W.main(["--cluster", *map(str, fs)]) == 0
    out = capsys.readouterr().out
    assert 'WARN words.one-term "ecommerce": E-Commerce (K2 x1); preferred: ecommerce' in out and "1 WARN in 2 drafts" in out
    assert W.main(["--cluster", str(tmp_path / "nope")]) == 2


def test_text_in_quotes_and_code_is_not_counted_as_a_term(tmp_path):
    fs = cluster(tmp_path, {"K1-a": 'ecommerce and a client said "our eCommerce shop". Use `eCommerce` in the config.', "K2-b": "ecommerce again."})
    assert TERMS.cluster_report(fs, {}) == []


# ---- the same functions on a built page (rule 93, words.language) -------------------------------------------------------------
PAGE = "<html lang='en'><head><title>x</title></head><body><header><p>Offer ends 15 December 2026</p></header><main>{}</main></body></html>"


def gate(body, cfg=None, path="/x"):
    c = Ctx(project=Path("."), path=path, html=PAGE.format(body), cfg=cfg or {"spelling": "en-US"})
    run_check(c, CHECKS["words.language"])
    return c.lines[-1]


def test_gate_check_warns_on_a_day_first_date_and_a_period_outside_the_quote_marks():
    ln = gate('<p>Figures checked 15 December 2026.</p><p>They said "the list". Next.</p>')
    assert ln.level == "WARN" and "15 December 2026 -> December 15, 2026" in ln.what and 'list".' in ln.what and "growth words" in ln.fix


def test_gate_check_passes_clean_us_text_and_ignores_quotes_code_blockquotes_and_the_site_chrome():
    body = ('<p>Checked December 15, 2026. They said "the list." <a href="/a-15-december-2026">See the list</a>.</p>'
            '<blockquote><p>On 15 December 2026 "they agreed".</p></blockquote><p>Type <code>"x".</code> and <q>on 3 May 2026</q> or "a 5" screen".</p>'
            '<p>Reply "STOP".</p><p>She asked "Why?".</p>')
    assert gate(body).level == "OK"


def test_gate_check_skips_en_gb_and_unknown_locales_and_never_fails():
    assert gate("<p>Checked 15 December 2026.</p>", {"spelling": "en-GB"}).level == "SKIP"
    assert gate("<p>Checked 15 December 2026.</p>", {"spelling": "fr-CA"}).level == "SKIP"
    assert gate("<p>Checked 15 December 2026.</p>").level != "FAIL"


def test_rule_93_names_both_checks_in_the_registry():
    reg = json.loads((ROOT / "kit" / "rules" / "registry.json").read_text())
    e = next(x for x in (reg["rules"] if isinstance(reg, dict) else reg) if x["id"] == "93")
    assert e["checks"] == ["words.us-spelling", "words.language"]
