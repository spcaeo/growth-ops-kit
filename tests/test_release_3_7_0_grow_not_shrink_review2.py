"""3.7.0 (#132) review fixes, round 2: depth-kept tested on a realistic folder, a 6,250-word heat pump guide with 6 sections that
earn 1,400 impressions each and 2 low-value ones. Every section talks about "heat pumps", as real pages do, so headings share the
page's topic words. Three ways to game the check that passed before: an earning section lost because its heading shares the topic
words with another heading; a Cuts row that contradicts the record or cuts an earning section to a stub; a Moved row to a section
that holds one line of the moved section's words."""
import json
import random
from pathlib import Path

import research_growth as growth

TITLE = "The complete heat pump guide"
# heading, the search it earns, the words only this section uses
TOPICS = [
    ("What a heat pump costs", "heat pump cost", "price quote dollars financing loan lease upfront estimate invoice deposit installment "
     "interest lender markup discount cash budget contractor bid labor equipment ductwork total range premium"),
    ("Sizing a heat pump for your home", "heat pump sizing", "tonnage load calculation manual square footage insulation window "
     "airtightness oversized undersized btu design temperature room survey blower door leakage zone ceiling basement"),
    ("Cold climate performance", "cold climate heat pump", "freezing below zero defrost frost backup furnace resistance strip "
     "coefficient rating hspf capacity output drop icing snow winter subzero wind chill baseboard"),
    ("Rebates", "heat pump rebates", "rebate grant utility program federal provincial state application voucher incentive "
     "eligibility audit paperwork deadline approval claim receipt credit funding assessor reimbursement"),
    ("Heat pump installation steps", "heat pump installation", "crew mount pad bracket lineset refrigerant vacuum brazing "
     "condensate drain wiring disconnect breaker commissioning walkthrough thermostat drilling sleeve flare torque"),
    ("Maintenance and filters", "heat pump maintenance", "filter cleaning coil fins debris leaves hose inspection technician "
     "visit schedule refrigerant charge pressure airflow vacuum dust pollen spring autumn checklist"),
]
WORDS = [902, 925, 925, 925, 925, 925]
COMMON = ("heat pump heat pumps home house people usually really important because often simple better always right know good owner "
          "time years most every plan start check look think want help makes sure clear easy might still other same kind part list "
          "step next last whole small large early later common typical general basic local average family season weather energy").split()
SMALL = "the and to of a in for with is on it that as be at".split()
LOW = [("Our company story", "founded garage brothers family business heritage values mission humble beginnings award anniversary"),
       ("Meet the team", "portrait biography hobbies fishing coffee mentor apprentice veteran smile friendly dedicated weekend")]


def prose(vocab: list[str], words: int, seed: int, lead: str = "") -> str:
    rnd = random.Random(seed)
    out = lead.split()
    while len(out) < words:
        r = rnd.random()
        out.append(rnd.choice(vocab) if r < 0.35 else rnd.choice(COMMON) if r < 0.7 else rnd.choice(SMALL))
    return " ".join(out[:words]) + "."


def own(i: int, share: float = 1.0) -> list[str]:
    v = TOPICS[i][2].split()
    return v[:max(1, round(len(v) * share))]


def live_page() -> str:
    parts = [f"# {TITLE}", prose(COMMON, 120, 1)]
    for i, (head, query, _) in enumerate(TOPICS):
        parts += [f"## {head}", prose(own(i), WORDS[i], 100 + i, lead=f"This part covers {query} for a typical home.")]
    for i, (head, v) in enumerate(LOW):
        parts += [f"## {head}", prose(v.split(), 300, 200 + i)]
    return "\n\n".join(parts)


DETAILS = ["# Page details", "", "| Detail | Value |", "|---|---|", f"| Title (H1) | {TITLE} |", "", "---", ""]


def draft(sections) -> str:
    return "\n\n".join(DETAILS + [f"# {TITLE}", prose(COMMON, 120, 2)] + [f"{h}\n\n{b}" for h, b in sections])


def rewrite(i: int, words: int = 950, share: float = 0.7, head: str | None = None, seed: int = 0) -> tuple[str, str]:
    """An honest rewrite: new sentences from most of the live section's own words, as deep or deeper."""
    return f"## {head or TOPICS[i][0]}", prose(own(i, share), words, 500 + i + seed)


def honest(skip=(), heads: dict | None = None) -> list:
    return [rewrite(i, head=(heads or {}).get(i)) for i in range(6) if i not in skip]


CUTS_LOW = "| Our company story | 300 | not what a reader came for | 0 impressions in 90 days |\n| Meet the team | 300 | lives on the About page | /about/ |\n"


def folder(tmp: Path, name: str, page: str, cuts: str = CUTS_LOW, moved: str = "", sizes=(4200, 4800, 5400, 6000)) -> Path:
    f = tmp / name
    (f / "research" / "raw").mkdir(parents=True)
    (f / "research" / "old-version").mkdir()
    (f / "research" / "old-version" / "page.md").write_text(live_page())
    (f / "page-draft.md").write_text(page)
    (f / "BRIEF.md").write_text("# Brief\n\n## Page to make\n\n| | |\n|---|---|\n| Page type to make | guide |\n"
                                + (f"\n## Moved\n\n| Live section | Draft section |\n|---|---|\n{moved}" if moved else "")
                                + (f"\n## Cuts\n\n| Section | Words | Reason | Data |\n|---|---|---|---|\n{cuts}" if cuts else ""))
    rows = []
    for i, w in enumerate(sizes):
        (f / "research" / "raw" / f"top-{i}.md").write_text(f"Source: https://example.com/top{i}\nRead date: 2026-12-10\nHTTP status: 200\n\n"
                                                           + prose(COMMON, w, 900 + i))
        rows.append(f"| {i + 1} | https://example.com/top{i} | raw/top-{i}.md |")
    (f / "research" / "stage-3-top.md").write_text("# Stage 3\n\n| # | Page | File |\n|---|---|---|\n" + "\n".join(rows) + "\n")
    queries = [{"query": q, "clicks": 12 if i == 2 else 0, "impressions": 1400, "position": 7} for i, (_, q, _) in enumerate(TOPICS)]
    (f / "research" / "page-record.json").write_text(json.dumps({"schema": 1, "page": "/heat-pump-guide/", "key": "page", "search": {"queries": queries}}))
    return f


def about(problems: list[str], head: str) -> list[str]:
    return [p for p in problems if f"'{head}'" in p]


def keyword_line(i: int) -> str:
    return "Also: " + " ".join(own(i)) + "."


# ---- the honest cases still pass on this folder ---------------------------------------------------------------------------
def test_the_live_page_is_realistic_and_an_honest_rewrite_passes(tmp_path):
    assert 6100 <= growth.page_words(live_page()) <= 6400
    f = folder(tmp_path, "honest", draft(honest()))
    problems, _, _, line = growth.depth_kept_report(f)
    assert problems == [], problems
    assert "6 of 6 earning sections kept; 2 cuts with reasons" in line, line


def test_an_honest_rewrite_under_new_headings_passes_with_and_without_a_moved_table(tmp_path):
    heads = {0: "Paying for the system", 2: "When winter really bites", 4: "What happens on the day"}
    f = folder(tmp_path, "new-heads", draft(honest(heads=heads)))
    problems, _, _, line = growth.depth_kept_report(f)
    assert problems == [] and "6 of 6 earning sections kept" in line, (problems, line)
    moved = "".join(f"| {TOPICS[i][0]} | {h} |\n" for i, h in heads.items())
    f = folder(tmp_path, "new-heads-moved", draft(honest(heads=heads)), moved=moved)
    problems, _, _, line = growth.depth_kept_report(f)
    assert problems == [] and "6 of 6 earning sections kept" in line, (problems, line)


def test_a_merge_of_two_earning_sections_and_a_split_of_one_pass(tmp_path):
    merged = ("## Paying for a heat pump", prose(own(0, 0.7) + own(3, 0.7), 1900, 610))
    secs = [merged] + honest(skip=(0, 3))
    moved = "| What a heat pump costs | Paying for a heat pump |\n| Rebates | Paying for a heat pump |\n"
    for name, mv in (("merge", ""), ("merge-moved", moved)):
        problems, _, _, line = growth.depth_kept_report(folder(tmp_path, name, draft(secs), moved=mv))
        assert problems == [] and "6 of 6 earning sections kept" in line, (name, problems, line)
    v = own(4)
    split = [("## Before the crew arrives", prose(v[:12], 520, 620)), ("## On the day itself", prose(v[10:], 520, 621))]
    secs = honest(skip=(4,)) + split
    for name, mv in (("split", ""), ("split-moved", "| Heat pump installation steps | Before the crew arrives + On the day itself |\n")):
        problems, _, _, line = growth.depth_kept_report(folder(tmp_path, name, draft(secs), moved=mv))
        assert problems == [] and "6 of 6 earning sections kept" in line, (name, problems, line)


# ---- 1. headings that share the page's topic words -----------------------------------------------------------------------
def test_an_earning_section_removed_is_not_kept_by_another_heading_that_shares_the_topic_words(tmp_path):
    f = folder(tmp_path, "cost-gone", draft(honest(skip=(0,))))
    problems, _, _, line = growth.depth_kept_report(f)
    lost = about(problems, "What a heat pump costs")
    assert len(lost) == 1 and "is not in the draft" in lost[0] and "'heat pump cost' (1,400 impressions)" in lost[0], problems
    assert "5 of 6 earning sections kept" in line, line


def test_an_earning_section_gutted_beside_a_topic_word_filler_section_fails(tmp_path):
    secs = [("## What a heat pump costs", prose(own(0), 40, 630)), ("## Heat pump basics for beginners", prose(COMMON, 900, 631))] + honest(skip=(0,))
    problems, _, _, line = growth.depth_kept_report(folder(tmp_path, "cost-gutted", draft(secs)))
    thin = about(problems, "What a heat pump costs")
    assert len(thin) == 1 and "kept in name only: live 902 words -> draft 4" in thin[0], problems
    assert "(1 in name only)" in line, line


def test_the_page_topic_words_are_left_out_of_heading_matching():
    common = {"heat", "pump"}
    assert growth.heading_overlap("What a heat pump costs", "Sizing a heat pump for your home", common) == 0.0
    assert growth.heading_overlap("What a heat pump costs", "Heat pump costs and financing", common) == 1.0
    assert growth.heading_overlap("Heat pumps", "Heat pump basics for beginners", common) < growth.OVERLAP   # only topic words: nearly the same heading
    assert growth.heading_overlap("Heat pumps", "About heat pumps", common) >= growth.OVERLAP
    lsecs = growth.split_sections(live_page())[1]
    words = growth.topic_words(live_page(), draft([]), lsecs)
    assert {"heat", "pump", "guide", "complete"} <= words and "cost" not in words and "climate" not in words


def test_a_draft_section_is_shared_only_with_the_live_sections_whose_words_it_holds(tmp_path):
    # both live sections claim the draft heading "Sizing and costs"; it holds only the sizing section's words
    secs = [("## Sizing and costs", prose(own(1), 1000, 640))] + honest(skip=(0, 1))
    moved = "| What a heat pump costs | Sizing and costs |\n| Sizing a heat pump for your home | Sizing and costs |\n"
    problems, _, _, _ = growth.depth_kept_report(folder(tmp_path, "shared", draft(secs), moved=moved))
    assert about(problems, "Sizing a heat pump for your home") == [], problems
    lost = about(problems, "What a heat pump costs")
    assert len(lost) == 1, problems


# ---- 2. a Cuts row that contradicts the record, or cuts an earning section to a stub ---------------------------------------
def test_a_cuts_row_the_record_contradicts_does_not_excuse_an_earning_section(tmp_path):
    secs = honest(skip=(2,)) + [("## Cold climate performance", prose(own(2), 40, 650))]
    cuts = CUTS_LOW + "| Cold climate performance | 925 | nobody reads it | 0 impressions in 90 days |\n"
    problems, notes, _, line = growth.depth_kept_report(folder(tmp_path, "cold-cut", draft(secs), cuts=cuts))
    p = about(problems, "Cold climate performance")
    assert len(p) == 1 and "'0 impressions'" in p[0] and "1,400 impressions and 12 clicks" in p[0], problems
    assert not [x for x in notes if "Cuts table row 'Cold climate" in x], notes
    assert "1 cut with reasons" not in line and "2 cuts with reasons" in line, line
    # gone entirely, with the same row: still a problem, and the row is named as contradicted
    gone = folder(tmp_path, "cold-gone", draft(honest(skip=(2,))), cuts=cuts)
    p = about(growth.depth_kept_report(gone)[0], "Cold climate performance")
    assert len(p) == 1 and "is not in the draft" in p[0] and "1,400 impressions and 12 clicks" in p[0], p


def test_a_count_the_record_contradicts_is_found_in_any_form():
    mine = [{"query": "cold climate heat pump", "impressions": 1400, "clicks": 12}]
    row = lambda data: {"section": "x", "words": "900", "reason": "", "data": data}   # noqa: E731
    for bad in ["0 impressions in 90 days", "no searches", "zero clicks", "2 clicks in 16 months", "900 impressions", "1.2k impressions"]:
        assert growth.record_conflict(row(bad), mine), bad
    for fine in ["1,400 impressions but 12 clicks", "price out of date", "1.4k impressions", "updated 400 days ago", ""]:
        assert not growth.record_conflict(row(fine), mine), fine


def test_a_named_cause_never_cuts_an_earning_section_under_a_quarter_of_its_words(tmp_path):
    cuts = CUTS_LOW + "| Rebates | 925 | programs changed | out of date |\n"
    stub = honest(skip=(3,)) + [("## Rebates", prose(own(3), 60, 660))]
    problems, _, _, line = growth.depth_kept_report(folder(tmp_path, "rebates-stub", draft(stub), cuts=cuts))
    p = about(problems, "Rebates")
    assert len(p) == 1 and "under a quarter" in p[0] and "Moved table" in p[0] and "ask the owner" in p[0], problems
    shorter = honest(skip=(3,)) + [("## Rebates", prose(own(3), 300, 661))]        # a third of the live words, with a named cause: allowed
    problems, _, _, line = growth.depth_kept_report(folder(tmp_path, "rebates-short", draft(shorter), cuts=cuts))
    assert problems == [] and "6 of 6 earning sections kept; 3 cuts with reasons" in line, (problems, line)


def test_an_earning_section_moved_to_another_page_by_address_is_accounted_for(tmp_path):
    moved = "| Rebates | https://example.com/heat-pump-rebates/ |\n"
    f = folder(tmp_path, "rebates-away", draft(honest(skip=(3,))), moved=moved)
    problems, notes, _, line = growth.depth_kept_report(f)
    assert problems == [], problems
    assert "5 of 6 earning sections kept, 1 moved to another page" in line, line
    assert any("https://example.com/heat-pump-rebates/" in x and "answers those searches" in x for x in notes), notes
    self_move = folder(tmp_path, "rebates-self", draft(honest(skip=(3,))), moved="| Rebates | /heat-pump-guide/ |\n")
    assert len(about(growth.depth_kept_report(self_move)[0], "Rebates")) == 1          # the page's own address is not another page


# ---- 3. a Moved row to a section that holds one line of keywords -------------------------------------------------------------
def test_a_moved_row_to_filler_with_one_line_of_keywords_is_not_believed(tmp_path):
    filler = ("## Things to think about", prose(COMMON, 1100, 670) + "\n\n" + keyword_line(2))
    secs = honest(skip=(2,)) + [filler]
    moved = "| Cold climate performance | Things to think about |\n"
    problems, _, _, line = growth.depth_kept_report(folder(tmp_path, "cold-moved", draft(secs), moved=moved))
    p = about(problems, "Cold climate performance")
    assert len(p) == 1 and "Things to think about" in p[0] and "6 of 6" not in line, (problems, line)
    # the same filler, no Moved row: found by its words only, still not kept
    problems, _, _, line = growth.depth_kept_report(folder(tmp_path, "cold-words", draft(secs)))
    assert len(about(problems, "Cold climate performance")) == 1 and "6 of 6" not in line, (problems, line)
