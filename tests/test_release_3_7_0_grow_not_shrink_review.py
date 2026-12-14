"""3.7.0 (#132) review fixes: the depth-kept check tested as a user would, on realistic page folders. A 9,000-word live guide with 12
earning sections and 2 low-value ones; drafts that shrink it to an FAQ, game it (headings kept, sections gutted, fake cut reasons),
or rewrite it honestly and deeper under new headings with a Moved table."""
import json
import random
import subprocess
import sys
from pathlib import Path

import research_growth as growth

ROOT = Path(__file__).resolve().parent.parent

# heading, the search it earns, the words only this section uses
TOPICS = [
    ("How much solar panels cost", "solar panel cost", "price quote dollars financing loan lease rebate incentive payback budget upfront "
     "estimate invoice deposit installment interest lender savings bill tariff utility credit kilowatt markup discount cash"),
    ("Is your roof right for solar", "roof suitable for solar", "shingle rafter pitch slope orientation shade chimney skylight tile slate "
     "membrane flashing truss load structural engineer survey decking gable hip valley overhang gutter attic"),
    ("Choosing panels and inverters", "best solar inverter", "monocrystalline polycrystalline inverter microinverter optimizer efficiency "
     "wattage module cell bifacial datasheet string rating tolerance degradation brand series voltage amperage clipping thin film"),
    ("Battery storage options", "solar battery storage", "battery lithium backup outage capacity chemistry discharge cycle depth reserve "
     "island blackout generator storage kilowatthour charge controller nickel lead acid rack enclosure firmware"),
    ("Permits and inspections", "solar permit process", "permit inspection municipal zoning application inspector paperwork approval "
     "variance setback fire code electrical drawing stamp clerk fee hearing ordinance council review signoff"),
    ("Net metering explained", "net metering", "metering meter export import bidirectional surplus billing rollover tariff feed buyback "
     "true-up exchange grid interconnect agreement retail wholesale rate schedule annual settlement banked netting"),
    ("Installation day step by step", "solar installation process", "crew ladder harness racking rail bolt lag drill conduit wiring "
     "junction combiner trench scaffolding torque sealant clamp grounding lug breaker panelboard commissioning walkthrough"),
    ("Tax credits and rebates", "solar tax credit", "federal deduction refund liability carryover form filing accountant eligibility "
     "residential clean energy percent claim receipt documentation phaseout exemption assessment statewide grant voucher"),
    ("How long payback takes", "solar payback period", "breakeven horizon return investment yield appreciation resale equity "
     "escalation forecast scenario sensitivity spreadsheet calculator assumptions decades lifetime cumulative compounding discount rate"),
    ("Choosing an installer", "how to choose a solar installer", "installer contractor license certification reviews references "
     "warranty workmanship subcontract bids proposal salesperson pressure contract cancellation insurance bonded portfolio vetting"),
    ("Cleaning and maintenance", "solar panel maintenance", "cleaning dust pollen bird droppings hose brush squeegee monitoring app alert "
     "underperformance snow leaves debris pigeon guard mesh soiling rinse detergent schedule technician visit"),
    ("Warranties that matter", "solar panel warranty", "warranty product performance guarantee coverage claim transferable manufacturer "
     "bankruptcy defect replacement labor terms exclusion fine print registration serial years linear output promise void"),
]
COMMON = ("people usually really important because often simple better always right know good home house owner time years most every "
          "plan start check look think want help makes sure clear easy might still other same kind part list step next last whole small "
          "large early later common typical general basic local average family neighbors month season sunny weather energy power system").split()
SMALL = "the and to of a in for with is on it that as be at".split()
LOW = [("Our company story", "founded garage brothers family business heritage values mission story humble beginnings growth award "
        "celebrated anniversary milestone community sponsor charity"),
       ("Meet the installers", "team portrait biography hobbies fishing coffee mentor apprentice veteran crew lead smile friendly "
        "dedicated passion weekend favorite dog")]


def prose(vocab: list[str], words: int, seed: int, lead: str = "") -> str:
    """Readable-ish text: the section's own words mixed with common words and small words, never repeating another section's text."""
    rnd = random.Random(seed)
    out = lead.split()
    while len(out) < words:
        r = rnd.random()
        out.append(rnd.choice(vocab) if r < 0.4 else rnd.choice(COMMON) if r < 0.7 else rnd.choice(SMALL))
    return " ".join(out[:words]) + "."


def vocab(i: int, share: float = 1.0, low=False) -> list[str]:
    v = (LOW[i][1] if low else TOPICS[i][2]).split()
    return v[:max(1, round(len(v) * share))]


def live_page() -> str:
    parts = ["# The complete home solar guide", prose(COMMON, 120, 1)]
    for i, (head, query, _) in enumerate(TOPICS):
        parts += [f"## {head}", prose(vocab(i), 740, 100 + i, lead=f"This part covers {query} for a typical home.")]
    parts += ["## Before you start", prose("checklist paperwork deed documents measurements photos electricity bills usage history "
                                           "questions notebook folder homeowner association approval letter".split(), 400, 300)]
    for i, (head, _) in enumerate(LOW):
        parts += [f"## {head}", prose(vocab(i, low=True), 300, 200 + i)]
    return "\n\n".join(parts)


DETAILS = ["# Page details", "", "| Detail | Value |", "|---|---|", "| Title (H1) | The complete home solar guide |", "", "---", ""]


def draft(sections: list[tuple[str, str]], intro_words=120) -> str:
    return "\n\n".join(DETAILS + ["# The complete home solar guide", prose(COMMON, intro_words, 2)] + [f"{h}\n\n{b}" if b else h for h, b in sections])


def folder(tmp: Path, name: str, page: str, live=True, cuts="", moved="", shape="", sizes=(7400, 8200, 9300, 10500)) -> Path:
    f = tmp / name
    (f / "research" / "raw").mkdir(parents=True)
    (f / "page-draft.md").write_text(page)
    (f / "BRIEF.md").write_text("# Brief\n\n## Page to make\n\n| | |\n|---|---|\n| Page type to make | guide |\n" + (f"| Shape | {shape} |\n" if shape else "")
                                + (f"\n## Moved\n\n| Live section | Draft section |\n|---|---|\n{moved}" if moved else "")
                                + (f"\n## Cuts\n\n| Section | Words | Reason | Data |\n|---|---|---|---|\n{cuts}" if cuts else ""))
    if live:
        (f / "research" / "old-version").mkdir()
        (f / "research" / "old-version" / "page.md").write_text(live if isinstance(live, str) else live_page())
    rows = []
    for i, w in enumerate(sizes):
        (f / "research" / "raw" / f"top-{i}.md").write_text(f"Source: https://example.com/top{i}\nRead date: 2026-12-10\nHTTP status: 200\n\n"
                                                           + prose(COMMON, w, 900 + i))
        rows.append(f"| {i + 1} | https://example.com/top{i} | raw/top-{i}.md |")
    (f / "research" / "stage-3-top.md").write_text("# Stage 3\n\n| # | Page | File |\n|---|---|---|\n" + "\n".join(rows) + (f"\n\nShape: {shape}\n" if shape else "\n"))
    (f / "research" / "page-record.json").write_text(json.dumps({"schema": 1, "page": "/solar-guide/", "key": "page", "search": {
        "queries": [{"query": q, "clicks": 0, "impressions": 400 + 50 * i, "position": 6} for i, (_, q, _) in enumerate(TOPICS)]}}))
    return f


def deep_rewrite(i: int, words=800, share=0.7, head=None) -> tuple[str, str]:
    """An honest rewrite: new sentences from most of the live section's own words, as deep or deeper."""
    return f"## {head or TOPICS[i][0]}", prose(vocab(i, share), words, 500 + i)


GOOD_CUTS = "| Our company story | 300 | not what a reader came for | 0 impressions in 90 days |\n| Meet the installers | 300 | lives on the About page | said again on /about/ |\n"


# ---- 1. the Cuts table needs a real data form --------------------------------------------------------------------------------
def test_a_bare_number_or_see_n_is_not_a_data_reason_and_real_forms_are():
    heads = ["How much solar panels cost", "Battery storage options", "Warranties that matter"]
    row = lambda data, reason="": {"section": "x", "words": "300", "reason": reason, "data": data}   # noqa: E731
    for fake in ["1", "see 2 above", "2", "said again in section 40", "same as section Gardening tips", "see section 3", "trust me", "n/a"]:
        assert not growth.real_reason(row(fake), heads), fake
    for real in ["0 impressions in 90 days", "3 clicks in 16 months", "no searches", "said again in section 3", "same as section 'Battery storage'",
                 "repeated in section Warranties that matter", "https://example.com/about/", "said again on /about/", "price out of date",
                 "not allowed by the brand rules", "the product no longer has it", "the figure is wrong"]:
        assert growth.real_reason(row(real), heads), real
    assert growth.real_reason(row("", "said again in section 2"), heads)            # the reason cell may hold it when the data cell is empty


# ---- (a) a 9,000-word page rebuilt as an 1,800-word FAQ ----------------------------------------------------------------------
def faq_draft() -> str:
    secs = [(f"## {q.capitalize()}?", prose(vocab(i), 150, 600 + i)) for i, (_, q, _) in enumerate(TOPICS[:4])]
    secs[0] = ("## How much do solar panels cost?", secs[0][1])
    secs.append(("## Frequently asked questions", ""))
    secs += [(f"### What about {q}?", prose(vocab(i + 4), 120, 700 + i)) for i, (_, q, _) in enumerate(TOPICS[4:])]
    return draft(secs, intro_words=100)


def test_a_9000_word_page_rebuilt_as_an_1800_word_faq_fails_with_a_clear_message(tmp_path):
    f = folder(tmp_path, "faq", faq_draft(), cuts=GOOD_CUTS)
    problems, notes, warns, line = growth.depth_kept_report(f)
    text = "\n".join(problems)
    assert any("fewer than the live page" in p and "under the low end of the winning range (8,200-9,300" in p for p in problems), text
    thin = [p for p in problems if "kept in name only" in p]
    assert len(thin) == 12, text                                       # every earning section (a Cuts row for 'Meet the installers' is not one for 'Choosing an installer'): a short H2 question or an FAQ question
    assert any("'Net metering explained'" in p and "-> draft " in p and "Frequently asked questions" in p for p in thin), text
    assert all("A heading or an FAQ question alone does not keep it" in p for p in thin)
    assert any("4 of the draft's 4 H2 headings are written as questions" in w for w in warns), warns
    assert "-> draft 1,7" in line and "0 of 12 earning sections kept (12 in name only)" in line, line


# ---- 2. (b) headings kept, sections gutted, fake cut reasons -------------------------------------------------------------------
def test_a_gamed_draft_with_every_heading_kept_but_gutted_and_fake_cut_reasons_fails(tmp_path):
    secs = [(f"## {h}", prose(vocab(i), 160, 800 + i)) for i, (h, _, _) in enumerate(TOPICS)]
    secs += [("## Before you start", prose(COMMON, 200, 899))]
    fake = ("| Our company story | 300 | trimmed | 1 |\n| Meet the installers | 300 | trimmed | see 2 above |\n"
            "| How much solar panels cost | 740 | shorter is better | see 2 above |\n")
    f = folder(tmp_path, "gamed", draft(secs), cuts=fake)
    problems, notes, warns, line = growth.depth_kept_report(f)
    text = "\n".join(problems)
    thin = [p for p in problems if "kept in name only" in p]
    assert len(thin) == 12, text
    assert any("'How much solar panels cost'" in p and "its Cuts row has no data reason" in p and "a bare number or 'see 2 above' is not one" in p for p in thin), text
    low = [p for p in problems if "'Our company story'" in p or "'Meet the installers'" in p]
    assert len(low) == 2 and all("has no data reason" in p and "number with its unit" in p for p in low), text
    assert not [x for x in notes if "Cuts table row" in x], notes                 # each bad row is told once, in its problem
    assert "0 of 12 earning sections kept (12 in name only); 0 cuts with reasons" in line, line


def test_a_short_draft_heading_sharing_one_word_does_not_keep_a_long_live_section(tmp_path):
    assert growth.heading_overlap("Battery storage options", "Options") < growth.OVERLAP                  # was 1.0: divided by the smaller set
    assert growth.heading_overlap("How much solar panels cost", "Solar panel cost and financing") >= growth.OVERLAP
    secs = [deep_rewrite(i) for i in range(12) if i != 3] + [("## Options", prose(COMMON, 120, 3))]
    f = folder(tmp_path, "oneword", draft(secs), cuts=GOOD_CUTS)
    lost = [p for p in growth.depth_kept_report(f)[0] if "'Battery storage options'" in p]
    assert len(lost) == 1 and "is not in the draft" in lost[0], lost


# ---- 3. (c) an honest deeper rewrite under new headings ------------------------------------------------------------------------
def honest_sections(moved_heads: dict[int, str] | None = None, drop=()):
    secs = []
    for i in range(12):
        if i in drop:
            continue
        head = (moved_heads or {}).get(i)
        secs.append(deep_rewrite(i, words=820, head=head))
    secs.append(("## Prepare your roof and papers first", prose("checklist paperwork deed documents measurements photos electricity bills usage "
                                                                "history questions notebook folder".split(), 450, 950)))
    return secs


def test_an_honest_rewrite_under_new_headings_passes_by_its_words(tmp_path):
    secs = honest_sections({1: "Checking the house above you", 5: "Selling power back to the grid", 9: "Picking who does the work"})
    f = folder(tmp_path, "honest", draft(secs), cuts=GOOD_CUTS)
    problems, notes, warns, line = growth.depth_kept_report(f)
    assert problems == [], problems                                   # 'Before you start' -> 'Prepare your roof and papers first' is found too
    assert "12 of 12 earning sections kept; 2 cuts with reasons" in line, line


def test_two_earning_sections_merged_under_a_new_heading_are_kept_when_the_merge_holds_both(tmp_path):
    secs = [deep_rewrite(i) for i in range(10)]
    both = prose(vocab(10, 0.7) + vocab(11, 0.7), 1500, 960)
    f = folder(tmp_path, "merged", draft(secs + [("## Keeping the system healthy for decades", both)] + honest_sections()[-1:]), cuts=GOOD_CUTS)
    problems, _, _, line = growth.depth_kept_report(f)
    assert problems == [] and "12 of 12 earning sections kept" in line, (problems, line)
    thin = folder(tmp_path, "merged-thin", draft(secs + [("## Keeping the system healthy for decades", prose(vocab(10, 0.7) + vocab(11, 0.7), 500, 961))]
                                                 + honest_sections()[-1:]), cuts=GOOD_CUTS)
    p = [x for x in growth.depth_kept_report(thin)[0] if "kept in name only" in x]
    assert len(p) == 2, p                                             # one 500-word section cannot keep two 740-word sections


def test_a_section_rewritten_beyond_recognition_is_checked_by_reading_or_needs_the_moved_table(tmp_path):
    # 3.7.0 review round 4: a rewrite under a new heading, as long as the live section or longer, with some of its own words, is a
    # "check by reading" warning (words cannot tell it from padding); it was a FAIL "not in the draft" before
    secs = [deep_rewrite(i) for i in range(12) if i != 6] + [deep_rewrite(6, words=900, share=0.3, head="What happens on the big day")]
    secs += honest_sections()[-1:]
    f = folder(tmp_path, "nomove", draft(secs), cuts=GOOD_CUTS)
    problems, _, warns, line = growth.depth_kept_report(f)
    assert problems == [] and "12 of 12 earning sections kept (1 to check by reading)" in line, (problems, line)
    assert [w for w in warns if w.startswith("check by reading: the live page's section 'Installation day step by step'")], warns
    # shorter than the live section (600 of 740 words) and under a new heading: still not in the draft, and the message says so
    short = [s for s in secs if "big day" not in s[0]] + [deep_rewrite(6, words=600, share=0.3, head="What happens on the big day")]
    lost = [p for p in growth.depth_kept_report(folder(tmp_path, "nomove-short", draft(short), cuts=GOOD_CUTS))[0] if "'Installation day step by step'" in p]
    assert len(lost) == 1 and "Moved table (live section | draft section)" in lost[0] and "cannot be cut" in lost[0], lost
    moved = "| Installation day step by step | What happens on the big day |\n"
    ok = folder(tmp_path, "moved", draft(secs), cuts=GOOD_CUTS, moved=moved)
    problems, _, _, line = growth.depth_kept_report(ok)
    assert problems == [] and "12 of 12 earning sections kept" in line, problems
    wrong = folder(tmp_path, "moved-wrong", draft(secs), cuts=GOOD_CUTS, moved="| Installation day step by step | Gardening tips |\n")
    lost = [p for p in growth.depth_kept_report(wrong)[0] if "'Installation day step by step'" in p]
    assert len(lost) == 1 and "the draft has no section called 'Gardening tips'" in lost[0], lost
    empty = folder(tmp_path, "moved-empty", draft([s for s in secs if "big day" not in s[0]] + [("## What happens on the big day", prose(COMMON, 900, 7))]),
                   cuts=GOOD_CUTS, moved=moved)
    lost = [p for p in growth.depth_kept_report(empty)[0] if "'Installation day step by step'" in p]
    assert len(lost) == 1 and "a moved section keeps its content" in lost[0], lost


def test_a_dropped_section_with_no_searches_points_at_the_moved_table_first_and_the_cuts_table_only_for_a_real_cut(tmp_path):
    secs = honest_sections()[:-1]
    f = folder(tmp_path, "dropped", draft(secs), cuts=GOOD_CUTS)
    lost = [p for p in growth.depth_kept_report(f)[0] if "'Before you start'" in p]
    assert len(lost) == 1, lost
    assert "name where it went in the brief's Moved table" in lost[0] and "use the Cuts table" in lost[0] and "only for a real cut" in lost[0]


# ---- (d) a short definition page, (e) a new page -------------------------------------------------------------------------------
def test_a_short_definition_page_passes(tmp_path):
    live = ("# What is net metering\n\n## What net metering means\n\n" + prose(vocab(5), 260, 1, lead="This part covers net metering.")
            + "\n\n## Who offers it\n\n" + prose(vocab(7), 140, 2))
    page = draft([("## What net metering means", prose(vocab(5), 100, 3)), ("## Who offers it", prose(vocab(7), 90, 4))], intro_words=40)
    f = folder(tmp_path, "def", page, live=live, shape="definition", sizes=(200, 260, 300, 380))
    problems, notes, warns, line = growth.depth_kept_report(f)
    assert problems == [], problems
    assert any("short by nature" in x for x in notes), notes            # the shorter section is a note on this shape


def test_a_new_page_with_no_live_copy_is_judged_by_the_winning_range(tmp_path):
    f = folder(tmp_path, "new", draft([deep_rewrite(i, words=250) for i in range(12)]), live=False)
    problems, notes, warns, line = growth.depth_kept_report(f)
    assert problems == [] and any("under the low end of the winning range (8,200-9,300" in w for w in warns), warns
    assert line.startswith("growth: new page")


# ---- 4. reader and depth-kept read the same growth.json ------------------------------------------------------------------------
def test_reader_and_depth_kept_use_the_projects_earning_floor(tmp_path):
    proj = tmp_path / "proj"
    proj.mkdir()
    (proj / "growth.json").write_text(json.dumps({"research": {"earning_min_impressions": 5000}}))
    f = folder(proj, "page", draft(honest_sections()), cuts=GOOD_CUTS)
    rows = [f"| Q{i} | q{i} text? | early | research/raw/top-0.md | proven | {i} |" for i in range(1, 9)]
    (f / "research" / "reader-map.md").write_text("# Map\n\nReader: r\nBuying stage: s\nWorry: w\nJob: j\nObjection: o\n\n"
                                                  "| Q | Question (the reader's words) | When they ask it | Source | Label | Section |\n|---|---|---|---|---|---|\n"
                                                  + "\n".join(rows) + "\n")
    tool = [sys.executable, str(ROOT / "kit" / "tools" / "research.py")]
    kept = subprocess.run(tool + ["depth-kept", str(f)], capture_output=True, text=True).stdout
    reader = subprocess.run(tool + ["reader", str(f)], capture_output=True, text=True).stdout
    line = lambda out: next(x for x in out.splitlines() if x.startswith("growth: live "))   # noqa: E731
    assert "0 of 0 earning sections kept" in line(kept), kept           # every search is under the project's floor of 5,000 impressions
    assert line(reader) == line(kept), reader
    assert "earns searches but no reader question names it" not in reader


# ---- 5. the book no longer praises cutting, and the Moved table sits next to the Cuts table ------------------------------------
def test_the_playbook_does_not_celebrate_cuts_and_documents_the_moved_table():
    pb = (ROOT / "book" / "playbooks" / "deep-research.md").read_text()
    assert "cut six filler sections" not in pb
    assert "moved or merged them" in pb and "cut one only with a data reason" in pb
    i, j = pb.index('**A "Moved" table**'), pb.index('**A "Cuts" table**')
    assert 0 < j - i < 800 and "live section | draft section" in pb and "see 2 above" in pb
    assert "Moved table" in (ROOT / "book" / "03-page-rulebook.md").read_text()
