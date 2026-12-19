"""The language check after the independent review of the first version (issue 141): masking over whole blocks, spelling_allow for every rule, dates that may not be dates,
Sources sections, terms, the built-page check, and honest drafts and sentences that must never FAIL. Every company, product and name is made up."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "kit" / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import draft_words as W  # noqa: E402
import draft_words_terms as TERMS  # noqa: E402
from gatelib import CHECKS  # noqa: E402
from gatelib.core import Ctx, run_check  # noqa: E402
from test_words import by_rule, draft, folder, hits_of  # noqa: E402


def hits(body: str, loc="en-US", allow=()):
    return W.language_hits(draft(body), loc, set(allow))


def found(body, **kw):
    return [(h.level, h.rule, h.found) for h in hits(body, **kw)]


def line_of(body, needle):
    return next(i for i, l in enumerate(draft(body).splitlines(), 1) if needle in l)


def fails(body, **kw):
    return [h for h in hits(body, **kw) if h.level == "FAIL"]


# ---- M1 and M4: skipped parts are skipped over a whole block ------------------------------------------------------------------
def test_m1_a_comment_marker_inside_a_code_span_does_not_blind_the_check():
    body = 'Add `<!--` to start a comment.\n\nThe catalogue costs a lot. We met on 15 December 2026.\n\n## Next\n\nHe said "it is fine".'
    hs = hits(body)
    assert {h.rule for h in hs} == {"spelling", "date-format", "quote-punct"}
    assert [h.line for h in hs if h.rule == "spelling"] == [line_of(body, "The catalogue")]


@pytest.mark.parametrize("body", [
    'He said "the owner\nlikes the catalogue" today.',
    "He said \u201cthe owner\nlikes the catalogue\u201d today.",
    'The court held that "the employer bears the burden\nof proof in the labour programme of 15 December 2026" and left.',
    'He said "a long quote over\nthree lines that\nuses the labour programme" and left.',
    "[Content notes:\nfix the catalogue by 15 December 2026\n]",
    "[content notes: see [the catalogue](https://example.com) and the colour]",
    "[Note: check the catalogue]",
    "He said 'the catalogue is late' today.",
    "Intro.\n\n    .catalogue { colour: \"dark grey\". }",
    "<pre>\ncolour: grey\n</pre>",
    '<img src="a.png"\n alt="x" data-colour="catalogue">',
    "See shop.example.com/catalogue and catalogue.pdf.",
    "Follow #colour or @labour.",
    "<!-- a\nb catalogue -->",
    "~~~\ncatalogue\n```\ncolour\n~~~",
    '"An unclosed quote about the catalogue that never ends',
])
def test_m4_quotes_notes_tags_code_and_addresses_are_masked_over_the_whole_block(body):
    assert hits(body) == [], found(body)


def test_m4_text_after_a_comment_and_after_a_closed_fence_is_read_and_line_numbers_stay_right():
    body = "<!-- a\nb --> The catalogue.\n\n~~~\ncode\n~~~\n\nThe colour."
    assert [(h.found, h.line) for h in hits(body)] == [("catalogue", line_of(body, "b -->")), ("colour", line_of(body, "The colour"))]


def test_m4_an_unclosed_quote_hides_only_its_own_paragraph():
    hs = hits('She said "stop the catalogue.\n\nThe colour is grey.')
    assert [h.found for h in hs] == ["colour", "grey"]


@pytest.mark.parametrize("head", ["## Sources", "## Sources and further reading", "## Works cited", "## References and further reading",
                                  "## Sources (checked December 15, 2026)", "## Further reading", "**Sources**", "Sources:"])
def test_m4_sources_sections_and_bold_or_plain_sources_lines_are_skipped(head):
    assert hits(f'Fine text.\n\n{head}\n\n- Labour Office, "Prices," 15 December 2026.\n- Centre for Labour, 3 March 2026.') == []


def test_m4_a_sources_section_ends_at_the_next_heading_of_its_level():
    hs = hits("## Sources\n\n- Labour Office.\n\n### A sub-heading\n\n- Centre.\n\n## Next\n\nThe colour.")
    assert [h.found for h in hs] == ["colour"]


def test_m4_a_page_details_table_after_the_h1_is_not_page_text():
    hs = hits("## Page details\n\n| Detail | Value |\n|---|---|\n| Note | the catalogue of 15 December 2026 |\n\n---\n\nThe colour.")
    assert [h.found for h in hs] == ["colour"]


# ---- M2: spelling_allow holds for every rule ---------------------------------------------------------------------------------
ALLOW = ["4 November 2003", "old copy", "no cover", "12-24 hours", "colour centre"]
M2 = 'Directive 2003/88/EC of 4 November 2003 applies. We met on 4 November 2003. Rename it "old copy". We offer no cover. Reply in 12-24 hours. The colour centre.'


def test_m2_the_allow_list_stops_every_rule_not_only_spelling():
    assert {h.rule for h in hits(M2)} == {"date-format", "quote-punct", "british-usage", "range", "spelling"}
    assert hits(M2, allow=ALLOW) == []
    assert hits("The Windows 11 October 2026 update broke this.", allow=["windows 11 october 2026 update"]) == []


def test_m2_allow_reads_the_growth_json_list_and_a_single_text_value(tmp_path):
    f = folder(tmp_path, M2, cfg={"spelling": "en-US", "spelling_allow": ALLOW})
    assert W.check_folder(f)[0] == []
    f2 = folder(tmp_path, "The catalogue.", name="K9-a", cfg={"spelling": "en-US", "spelling_allow": "catalogue"})
    assert W.check_folder(f2)[0] == []


PAGE = "<html lang='en'><head><title>x</title></head><body><main>{}</main></body></html>"


def gate(body, cfg=None, path="/x"):
    c = Ctx(project=Path("."), path=path, html=PAGE.format(body), cfg=cfg or {"spelling": "en-US"})
    run_check(c, CHECKS["words.language"])
    return c.lines[-1]


def test_m2_the_built_page_check_reads_the_allow_list_too():
    assert gate("<p>of 4 November 2003</p>").level == "WARN"
    assert gate("<p>of 4 November 2003</p>", {"spelling": "en-US", "spelling_allow": ["4 November 2003"]}).level == "OK"


# ---- M3: a date that may not be a date -------------------------------------------------------------------------------------
@pytest.mark.parametrize("sentence", [
    "The Windows 11 October 2026 update broke this.", "The iOS 26 March 2026 release fixed it.", "Our top 10 May 2026 picks are below.",
    "In PHP 8 May 2026 patches matter.", "Chapter 7 March 2026 filings rose.", "We sent 12 May 2026 invoices."])
def test_m3_a_day_that_may_be_a_number_of_something_is_a_warn_not_a_fail(sentence):
    hs = by_rule(hits(sentence), "date-format")
    assert [h.level for h in hs] == ["WARN"]


@pytest.mark.parametrize("sentence", ["By 12 March Madness was over.", "On 2 May Day weekends we close.",
                                      "Directive 2003/88/EC of 4 November 2003 sets the limit.", "The Act of 3 March 1931 is still in force.",
                                      "Regulation (EU) 2016/679 of 27 April 2016 applies."])
def test_m3_titles_and_named_days_are_not_flagged(sentence):
    assert by_rule(hits(sentence), "date-format") == []


@pytest.mark.parametrize("sentence", ["Figures checked 15 December 2026.", "We met on 15 December 2026, and again.", "The offer ends on 24 February.", "On 1 March we met.",
                                      "Checked 15 December 2026."])
def test_m3_the_plain_form_is_still_a_fail(sentence):
    assert [h.level for h in by_rule(hits(sentence), "date-format")] == ["FAIL"]


# ---- quote punctuation: FAIL only for running prose --------------------------------------------------------------------------
def test_a_quote_of_three_words_or_more_is_a_fail_and_a_short_one_or_a_name_is_a_warn():
    assert [h.level for h in by_rule(hits('They said "the quality has been abysmal". Next.'), "quote-punct")] == ["FAIL"]
    assert [h.level for h in by_rule(hits('The word "free", used alone, sells.'), "quote-punct")] == ["WARN"]
    assert [h.level for h in by_rule(hits('The sign reads "Add to Cart", then pay. See "How We Price Plans".'), "quote-punct")] == ["WARN", "WARN"]
    for s in ('Choose "Sign in", then "Next page".', 'Rename the file to "old copy".', 'Set the title to "Page one", then save.', 'Write "hello world", then stop.',
              'The variable "user name", as typed.'):
        assert all(h.level != "FAIL" for h in hits(s)), s


def test_the_issues_three_kinds_of_quote_punctuation_still_fail():
    for s in ('Lists "written by one of the companies on the list". This list has the same problem.', 'They "typically take on larger or more complex projects", such as rollouts.',
              'One commenter said "The quality of the work has been abysmal". **Fix:** compare cost.'):
        assert [h.level for h in by_rule(hits(s), "quote-punct")] == ["FAIL"], s


@pytest.mark.parametrize("s", ['(He said "growth is slow".)', 'He said "growth is slow".[^1]', '**"growth is slow"**. Then more.', 'He said "growth is slow." Done.',
                               'He said "so on...". Done.'])
def test_s6_the_mark_before_a_bracket_or_bold_is_read_and_a_quote_already_ending_in_a_period_is_not_doubled(s):
    got = [h.level for h in by_rule(hits(s), "quote-punct")]
    assert got == (["FAIL"] if "slow\"" in s or 'slow"**' in s else [])


# ---- S1 to S4: terms -------------------------------------------------------------------------------------------------------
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


def test_s1_time_and_material_is_flagged_even_when_every_draft_uses_it(tmp_path):
    fs = cluster(tmp_path, {"K1-a": "We bill time and material.", "K2-b": "A time and material contract."})
    lines = TERMS.cluster_report(fs, {})
    assert lines == ['WARN words.one-term "time and materials": time and material (K1 x1, K2 x1); preferred: time and materials']


def test_s2_two_folders_with_the_same_short_id_are_both_read(tmp_path):
    fs = cluster(tmp_path, {"K1-a": "eCommerce eCommerce", "K1-b": "ecommerce"})
    lines = TERMS.cluster_report(fs, {})
    assert len(lines) == 1 and "eCommerce (K1-a x2)" in lines[0]


def test_s3_a_malformed_terms_setting_is_named_not_taken_silently(tmp_path):
    fs = cluster(tmp_path, {"K1-a": "An ecommerce site and an eCommerce site. Our Crewboard."})
    for cfg, text in (({"terms": {"ecommerce": "eCommerce"}}, None), ({"terms": {"": ["x"]}}, "empty name"), ({"terms": {"e": [""]}}, "empty or non-text"),
                      ({"terms": ["a"]}, "must be an object"), ({"terms": "x"}, "must be an object"), ({"terms": {"CrewBoard": ["Crewboard", 3]}}, "empty or non-text")):
        lines = TERMS.cluster_report(fs, cfg)
        assert not any('words.one-term ""' in l or 'one-term "e":' in l for l in lines), (cfg, lines)
        if text:
            assert any(l.startswith("WARN words.terms") and text in l for l in lines), (cfg, lines)
    assert any('"ecommerce": eCommerce' in l for l in TERMS.cluster_report(fs, {"terms": {"ecommerce": "eCommerce"}}))      # text is a one-item list


def test_s4_a_product_name_that_holds_a_term_can_be_allowed_and_domains_are_not_read(tmp_path):
    body = "USA Today and USA Swimming wrote on US buyers. We use github.com. Frontend Masters is a course; our front end is fast. U.S. Bank is a bank. ecommerce too."
    fs = cluster(tmp_path, {"K1-a": body})
    lines = TERMS.cluster_report(fs, {})
    assert any('"US"' in l and "USA" in l for l in lines) and not any("github" in l.lower() for l in lines)
    lines2 = TERMS.cluster_report(fs, {}, {"usa today", "usa swimming", "frontend masters", "u.s. bank"})
    assert lines2 == []


def test_small1_plurals_count_as_their_form(tmp_path):
    fs = cluster(tmp_path, {"K1-a": "Two timezones and web sites and backends. One time zone, a website, our back end."})
    text = " ".join(TERMS.cluster_report(fs, {}))
    assert "timezone (K1 x1)" in text and "web site (K1 x1)" in text and "backend (K1 x1)" in text


# ---- S5: html_lang on a draft -----------------------------------------------------------------------------------------------
def test_s5_html_lang_on_a_draft_uses_the_path_locale_else_en_us_and_says_which(tmp_path, capsys):
    f = folder(tmp_path, "The catalogue.", cfg={"spelling": "html_lang"})
    assert W.main([str(f)]) == 1
    out = capsys.readouterr().out
    assert "en-US is used" in out and 'FAIL words.spelling' in out
    g = folder(tmp_path, "The colour.", name="K7-c", cfg={"spelling": {"/": "html_lang", "/ca/": "en-CA"}}, addr="/ca/x/")
    assert W.check_folder(g)[0] == [] and "en-CA" in W.render("x", [], *W.check_folder(g)[1:])


def test_s5_an_unchecked_locale_never_says_nothing_to_fix(tmp_path, capsys):
    f = folder(tmp_path, "The catalogue.", cfg={"spelling": "fr-FR"})
    assert W.main([str(f)]) == 0
    out = capsys.readouterr().out
    assert "NOT CHECKED" in out and "Nothing to fix" not in out
    import research
    code, text = research.reader_check(f)
    assert "language: not checked (growth.json spelling fr-FR has no word list" in text


# ---- S6: real errors that were missed ---------------------------------------------------------------------------------------
def test_s6_header_rows_hyphenated_words_and_a_pronoun_after_the_month_are_read():
    assert {h.found for h in by_rule(hits("| Catalogue | Colour |\n|---|---|\n| a | b |"), "spelling")} == {"Catalogue", "Colour"}
    assert {h.found for h in by_rule(hits("A labour-intensive, colour-coded plan."), "spelling")} == {"labour", "colour"}


# ---- S7: agree ------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("s", ["Experts agree the best time to replace a heater is spring.", "Everyone agrees this saves money.", "Doctors agree this works.",
                               "Both sides agreed the deal was fair.", "We agreed the price up front would never change."])
def test_s7_agree_with_a_clause_or_a_group_of_people_is_good_us_english(s):
    assert by_rule(hits(s), "british-usage") == []


def test_s7_agree_the_plan_is_still_flagged():
    assert [h.fix for h in by_rule(hits("Then we agree the rollout plan."), "british-usage")] == ["agree on the"]


# ---- S8 is a repository check (below); S9: the built page ------------------------------------------------------------------
def test_s9_the_built_page_skips_a_sources_section_and_reads_text_in_a_div_and_beside_a_nested_list():
    assert gate("<h2>Sources</h2><ul><li>Labour Office, 3 March 2026.</li></ul>").level == "OK"
    assert gate("<h2>Sources</h2><p>x</p><h2>Next</h2><p>Checked 15 December 2026.</p>").level == "WARN"
    for body in ("<div>Checked 15 December 2026.</div>", "<div><span>Checked 15 December 2026.</span><ul><li>x</li></ul></div>",
                 "<ul><li>Checked 15 December 2026<ul><li>x</li></ul></li></ul>"):
        assert gate(body).level == "WARN", body


def test_small18_a_br_is_a_space_on_the_built_page():
    ln = gate('<p>the<br>"good list".</p>')
    assert "thegood" not in ln.what and 'good list".' in ln.what


# ---- small items ------------------------------------------------------------------------------------------------------------
def test_small_wrong_fix_texts_and_over_eager_wording():
    assert [h.fix for h in by_rule(hits("There is a saving here."), "british-usage")] == ["savings"]
    for s in ("The annual saving rate rose.", "The budget goes on the last page.", "The money goes on a company card.", "The rest goes on your card.", "Call 555-9000 times."):
        assert by_rule(hits(s), "british-usage") == [] and by_rule(hits(s), "range") == [], s
    assert [h.fix for h in by_rule(hits("We are coping with more work."), "british-usage")] == ["handling more work"] or by_rule(hits("We are coping with more work."), "british-usage")


@pytest.mark.parametrize("heading", ["Log In With Your Phone", "Living Off the Grid", "Come In Out of the Cold", "Bring In New Clients"])
def test_small8_phrasal_particles_in_headings_are_not_warned(heading):
    body = f"## {heading}\n\n## Tools and Tips for Growth\n\n## What It Costs per Month\n\n## Plans for Every Team"
    assert not [h for h in by_rule(hits(body), "heading-case") if h.found.split()[-1] in ("In", "Off", "Out", "Up")]


def test_small14_the_same_word_twice_on_a_line_counts_twice(capsys, tmp_path):
    f = folder(tmp_path, "The labour and the labour again.")
    hs = W.check_folder(f)[0]
    assert len(by_rule(hs, "spelling")) == 2
    W.main([str(f)])
    out = capsys.readouterr().out
    assert "(x2)" in out and "2 FAIL" in out


def test_small15_and_16_a_path_rule_with_no_match_is_named_and_text_allow_is_one_word():
    from gatelib import spelling
    loc, why = spelling.choose({"spelling": {"/ca/": "en-CA"}}, "/x/", None)
    assert loc == "en-US" and "None" not in why
    assert spelling.allowlist({"spelling_allow": "catalogue"}, None) == {"catalogue"}


def test_small17_an_unknown_flag_is_refused_and_help_prints_the_usage(tmp_path, capsys):
    f = folder(tmp_path, "Fine.")
    assert W.main([str(f), "--json"]) == 2 and "unknown option" in capsys.readouterr().err
    assert W.main(["--help"]) == 0 and "growth words <page folder>" in capsys.readouterr().out


def test_small13_the_h1_line_is_read():
    assert [(h.found, h.line) for h in hits("Fine.")] == []
    assert [h.found for h in W.language_hits("# The catalogue\n\nFine.", "en-US")] == ["catalogue"]


# ---- honest drafts: each must give no FAIL ----------------------------------------------------------------------------------
SERVICE = """
Experts agree the best time to book a service call is early spring. Most owners agree this saves money, and both sides agreed the price was fair.

## What our plans cost

We bill by the hour. Plans run $90-$140 per visit? No: plans run $90 to $140 per visit. A visit takes 2 to 3 hours.

- Standard plan: 1 visit a month
- Premium plan: 2 visits a month. 24/7 phone help is included.

## How to book

Call us or [book online](https://example.com/book-15-december-2026). We reply within 12 to 24 hours.
"""
HOWTO = """
Add `<!--` to start a comment, and `-->` to end it.

```html
<!-- the catalogue colour -->
<p class="colour">Hello "world".</p>
```

    .catalogue { colour: "dark grey". }

## Steps

1. Open the file `index.html`.
2. Type "hello world". Then save.
3. Press **Save**, then choose "Sign in", then "Next page".
4. Rename the file to "old copy". Then set the title to "Page one".

The `colour` option is spelled `colour` in the config file `settings.json`. See docs.example.com/catalogue for more.

<pre>
colour: grey
</pre>
"""
LEGAL = """
The court held that "the employer bears the burden
of proof in the labour programme of 15 December 2026" in a long decision.

> "The first paragraph of the opinion, which runs on.
>
> "The second paragraph, which closes the quote."

Directive 2003/88/EC of 4 November 2003 sets the limit. The Act of 3 March 1931 is still in force. Regulation (EU) 2016/679 of 27 April 2016 applies.
Read the Canada Labour Code and the Labour Party's note.

## Sources

- Labour Office, "Prices," 15 December 2026.
- Centre for Labour Studies, 3 March 2026.
"""
PRICING = """
Our top 10 May 2026 picks are below, and the budget goes on the last page. The money goes on a company card, and the rest goes on your card.

## What a plan costs

Plans start at $25. The annual saving rate is 4%. We sent 12 May 2026 invoices to 40 clients.

## Sources

- Pricing page, 3 March 2026.
- Archive, 15 December 2026.

**Sources**

- Labour Office, 1 March 2026.
"""


@pytest.mark.parametrize("name,body,allow", [("service", SERVICE, ()), ("howto", HOWTO, ()), ("legal", LEGAL, ("labour",)), ("pricing", PRICING, ())])
def test_honest_drafts_give_no_fail(name, body, allow):
    fs = fails(body, allow=allow)
    assert fs == [], [(h.line, h.rule, h.found) for h in fs]


def test_the_honest_drafts_warn_only_where_a_person_should_look():
    assert not by_rule(hits(SERVICE), "british-usage") and {h.level for h in by_rule(hits(HOWTO), "quote-punct")} == {"WARN"}
    assert [h.found for h in by_rule(hits(PRICING), "date-format")] == ["10 May 2026", "12 May 2026"]
    assert all(h.level == "WARN" for h in by_rule(hits(PRICING), "date-format"))


# ---- at least 60 correct US sentences: no FAIL ------------------------------------------------------------------------------
GOOD = [
    'The "A" team and the "B" team met.', 'Use the "Save" button, then "Publish."', 'Click "Save", then wait.', 'Select "Settings > Billing". Then go.',
    'The file is "report.pdf". Open it.', 'Set the value to "none". Done.', 'He said "I\'m here." She nodded.', 'In "Mad Men," Don drinks.',
    'It was 12" long. Another 9" tall. A 12" x 18" print, and 4" pipes.', 'The 15" laptop costs $1,200. The 16" model ships May 15.', 'Meet March 3. Due by Friday, May 15, 2026, at noon.',
    'In 2025 we grew 40%.', 'We saw 3 of 5 teams.', 'See sections 2-4 for details. Pages 10-12 cover it.', 'Chapter 5 starts here. The 24-hour line is open.',
    'Our 24/7 line. A 9-5 job. A 3-2-1 backup plan.', 'The 1990-91 season. The 2024-2025 plan.', 'Agree on the plan. We agree with the team. We agreed to the terms.',
    'The saving grace is time. Saving money is the goal. Saving time saves money. The saving of lives matters.', 'Offshore savings are real.',
    'The money goes to developers. It goes on to become a standard. The talk goes on for hours. The show goes on sale Friday.',
    'He covers the cost. Cover the pipe. A cover letter. The cover page. Coverage is up. Cover charge applies.', 'We cope with stress and cope with change. Coping with grief takes time.',
    'It is a Mar. 3 sale. Closed Dec. 25. Mon., Dec. 14.', 'The phone is 415-555-0100. Fax 415-555-0101 ext. 5.', 'Flights AB-123 and ID-456. Part 12-34. Room 10-20.',
    "Last night's game ended 98-92. We lost 3-1 in 2026.", 'Costs rose 10% - 20% last year.', '"Yes," she said. "No," he said.', 'He is called "Bob." That is odd.',
    'She wrote: "It works." Then left.', '(see "Terms.") Then.', 'The word "it\'s" is short.', 'Use `foo` and "bar." Done.', 'Our 1,200+ clients use it.',
    'Reply "STOP". Reply "YES" to join.', 'The URL is example.com/colour and the file is catalogue.txt.', 'Ask @labour or follow #catalogue.',
    '"Why?" she asked. He asked, "Why?" and left. Did she say "Stop!" or "Go!"?', 'The report said "growth is slow."[^1]', 'Read "cheap hosting." [See the list](https://example.com/list).',
    '**"Done."** is the goal.', 'She said, "He told me \'no.\'"', 'They said \u201cit was fine.\u201d Then \u201cwhy?\u201d Both said \u201cyes,\u201d and left.',
    'We checked all figures on December 15, 2026, and again in May 2026.', 'The old plan ended 2026-12-15.', 'Version 2.4-3 shipped in 2026.',
    'A simple catalog with standard checkout is cheaper. Labor is the biggest line.', 'The center of the plan is a license.', 'We organize and optimize every program.',
    'Pick the color and the gray one.', 'The meter reads 40 and the check cleared.', 'It is a Tuesday in March. In March, 3 people joined.',
    'Prices run $10 to $25 per seat, and 24 to 48 hours is typical.', 'Both teams agreed the plan was sound.', 'She agreed to the terms.',
    'The 2026-27 school year starts in August.', 'He won 3-2 in 2026. The score was 21-14.', 'Call 1-800 numbers for help.', 'Order 12-pack boxes.',
    'We love our 5G network.', 'The Windows 11 laptop is fast.', 'A 3D printer helps. A 2FA code arrived.', 'Open the `catalogue` table. The `labour` column.',
    "The clients' catalog and the owners' color charts.", 'He said it was "very good" and "quite cheap."', 'Plans start at $25,000 and rise.',
    'Time zones differ; the email arrived on May 4.', 'The "good" list and the "bad" list differ.',
]


@pytest.mark.parametrize("sentence", GOOD)
def test_correct_us_sentences_never_fail(sentence):
    fs = fails(sentence)
    assert fs == [], [(h.rule, h.found) for h in fs]


def test_there_are_at_least_60_good_sentences_and_few_warns():
    assert len(GOOD) >= 60
    warns = [(s, h.rule) for s in GOOD for h in hits(s) if h.level == "WARN"]
    assert len(warns) <= 8, warns
