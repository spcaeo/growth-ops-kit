"""3.9.0 (issue 140), third review: guide wording and where the link is, outbound links that need a sentence of their own, generic phrases a title happens to
hold, and the first word of a list item. Fixtures and helpers are the ones of test_release_3_9_0_anchor_text.py. Every name is made up."""
import re

import pytest

import anchor_text as A
import research_anchors as RA
from test_release_3_9_0_anchor_text import FakeSearch, FakeSite, cluster, codes, doc, link_map, make_page, run, texts, tgt  # noqa: F401  (fixtures)


def level(sentence):
    anchor = re.search(r"\[([^\]]+)\]", sentence).group(1)
    f = A.wording_finding(sentence, anchor)
    return f[0] if f else None


# ---- P1: wording about a guide, checklist or article is a problem only when the link is what it points at
@pytest.mark.parametrize("sentence", [
    "Our guide shows you the streets they grew up in, so no two [old town walks](/tours/old-town) are the same.",
    "On the water, our guide gives you a short lesson before the [kayak trip](/tours/kayak) leaves the beach.",
    "Our guide shows you the [old town](/tours/old-town) on foot.",
    "Our month-end checklist covers the bank, the sales ledger and the [payroll run](/services/payroll) in one sitting.",
    "Here is how the two planners compared in our trial week: both were fast. The [test team](/services/qa) rode along.",
    "Prices rose when compared in our region, so [menus](/m) changed.",
    "Our guide tells you about the birds, and the [boat tour](/tours/boat) ends at noon.",
])
def test_p1_honest_wording_is_never_a_problem(sentence):
    assert level(sentence) in (None, "warning"), sentence


@pytest.mark.parametrize("sentence", [
    "The rates are compared in our guide to [Rivet hosting](/hosting).", "The rates are [compared in our guide to Rivet hosting](/hosting).",
    "Our guide covers [what Rivet hosting costs](/hosting).", "Our guide to [Rivet hosting](/hosting) covers the prices.", "Our [Rivet hosting guide](/hosting) covers the prices.",
    "The steps are explained in our [Rivet hosting guide](/hosting).", "For prices, see our guide: [Rivet hosting costs](/hosting).", "Read our article on [Rivet upgrades](/up) first.",
    "Our checklist lists [the five checks](/x) to run.",
])
def test_p1_the_issues_wording_is_still_a_problem(sentence):
    assert level(sentence) == "problem", sentence


@pytest.mark.parametrize("title", ["The Fernway Blog", "Blog", "Our Blog"])
def test_p1_our_blog_is_the_name_of_the_blog_page(title):
    assert [c for c in codes("our blog", tgt("/blog", title)) if c[0] != "note"] == []
    assert ("problem", "fragment") in codes("our blog", tgt("/hosting", "Rivet Hosting"))


# ---- P2: an outbound link needs a sentence about that page, not only about the cluster's shared topic
def cluster_site(body, titles, queries=None):
    docs = {"/pump": doc("/pump", "Heat Pump Services", "Hub text long enough to be a body of the hub page here.", "hub"),
            "/pump/blog/p0": doc("/pump/blog/p0", "Heat Pump Repair", body)}
    for i, t in enumerate(titles, 1):
        docs[f"/pump/blog/p{i}"] = doc(f"/pump/blog/p{i}", t, "A body long enough to count as the text of this post.")
    site = FakeSite(docs)
    site.silo_of = lambda p: "pump" if p.startswith("/pump") else None
    site.hubs = ["pump"]
    return site, FakeSearch(queries or {})


TITLES = ["Heat Pump Grants", "Heat Pump Noise at Night", "Heat Pump or Gas Boiler", "Painting a Heat Pump Cover", "Noisy Heat Pump: Causes"]


def test_p2_a_sentence_about_the_shared_topic_supports_no_sibling(link_map):  # noqa: F811
    site, gsc = cluster_site("We repair heat pumps of every make. Call early in the week for a quick visit.", TITLES)
    r = link_map.plan(site, gsc, "/pump/blog/p0", [], 25)
    assert [o["target"] for o in r["outbound_missing"]] == ["/pump"], "only the hub, whose own name is the shared topic"
    assert len(r["outbound_not_added"]) == 5 and all("forced" in o["reason"] for o in r["outbound_not_added"])


def test_p2_the_sentence_about_the_page_is_taken_not_the_first_one(link_map):  # noqa: F811
    site, gsc = cluster_site("We repair heat pumps of every make. A noisy heat pump is often a worn bearing. A grant for a heat pump pays part of it.", TITLES,
                             {"/pump/blog/p1": [dict(query="heat pump", impr=900, clicks=9, pos=4.0)]})
    r = link_map.plan(site, gsc, "/pump/blog/p0", [], 25)
    got = {o["target"]: o["sentence"] for o in r["outbound_missing"]}
    assert "noisy heat pump" in got["/pump/blog/p5"] and "A grant" in got["/pump/blog/p1"]
    assert "/pump/blog/p3" not in got and "/pump/blog/p4" not in got


def test_p2_the_longest_search_phrase_of_the_sentence_is_proposed(link_map):  # noqa: F811
    site, gsc = cluster_site("A body long enough to count as the text of this post.", [])
    site.docs["/pump/blog/q"] = doc("/pump/blog/q", "Winter Costs", "An emergency heat pump repair costs more at night. A second sentence of the post follows here.")
    gsc.queries["/pump/blog/p0"] = [dict(query="heat pump repair", impr=400, clicks=4, pos=7.0), dict(query="emergency heat pump repair", impr=90, clicks=1, pos=9.0)]
    link_map.PRODUCT_WORDS = link_map.PRODUCT_WORDS | {"repair"}
    r = link_map.plan(site, gsc, "/pump/blog/p0", [], 25)
    assert [c["anchor"] for c in r["suggestions"] if c["source"] == "/pump/blog/q"] == ["emergency heat pump repair"]


# ---- P3: a generic phrase is quiet only when it is the page's whole name
@pytest.mark.parametrize("anchor,title", [("the complete guide", "Rivet Hosting: The Complete Guide"), ("learn more", "Learn Rivet"), ("read more", "Read the Blog"), ("see how", "See Our Work"),
                                          ("step by step", "App Launch Step by Step"), ("guide", "Rivet Hosting Guide"), ("here", "Start Here: Rivet Basics")])
def test_p3_a_generic_phrase_the_title_happens_to_hold_is_a_warning(anchor, title):
    got = codes(anchor, tgt("/x", title))
    assert ("warning", "fragment") in got and "problem" not in [c[0] for c in got], (anchor, title, got)


@pytest.mark.parametrize("anchor,title", [("the guide", "The Guide"), ("resources", "Resources"), ("Blog", "Blog"), ("the blog", "Blog")])
def test_p3_the_whole_name_is_quiet(anchor, title):
    assert [c for c in codes(anchor, tgt("/x", title)) if c[0] != "note"] == []


# ---- P4: the first word of a list item is the start of a sentence
def test_p4_the_first_word_of_every_list_item_is_not_a_name(cluster):  # noqa: F811
    root, _ = cluster
    make_page(root, "beans", "/beans/espresso", "Espresso Beans", "Body.\n")
    make_page(root, "slots", "/slots", "Emergency Appointment Slots", "Body.\n")
    f = make_page(root, "shop", "/shop", "Shop", "We sell:\n\n- tea from two farms\n- [Fresh beans](/beans/espresso), roasted on Monday\n- [Same-day emergency slots](/slots) by phone\n")
    assert not [t for t in texts(run(f), "warning") if "names Fresh" in t or "names Same-day" in t]
    g = make_page(root, "shop2", "/shop2", "Shop Two", "We sell:\n\n- our guide is here to help\n- [Fresh beans](/beans/espresso), roasted on Monday\n- the best Zorro [Zorro beans](/beans/espresso)\n")
    assert [t for t in texts(run(g), "warning") if "names Zorro" in t]


# ---- the small ones
@pytest.mark.parametrize("path", ["/de-ux", "/id-ai", "/vi-ew", "/it-support"])
def test_a_page_whose_name_starts_like_a_language_is_a_page(path):
    assert RA.page_key(path) == path


@pytest.mark.parametrize("path", ["/en-us/x", "/en-gb/x", "/de-at/x", "/pt-br/x", "/fr-ca/x", "/zh-tw/x", "/es-419/x", "/ja-jp/x"])
def test_a_language_folder_is_still_taken_off(path):
    assert RA.page_key(path) == "/x"


@pytest.mark.parametrize("anchor", ["apply now", "book a table", "ask us a question", "order online", "Shop now", "get directions"])
def test_more_buttons(anchor):
    assert A.is_cta(anchor)


@pytest.mark.parametrize("anchor", ["order management software", "book a table app", "shop online store design", "apply now pay later plans"])
def test_a_page_name_is_not_a_button(anchor):
    assert not A.is_cta(anchor)


@pytest.mark.parametrize("anchor", ["support your growing app", "support your apps and team", "support your app"])
def test_a_verb_phrase_with_a_plain_adjective_is_the_same_fragment(anchor):
    assert ("warning", "fragment") in codes(anchor, tgt("/services/app-maintenance", "App Maintenance"))
    assert ("warning", "fragment") not in codes("build a mobile app", tgt("/x", "Mobile App Development"))


# ---- fourth review
@pytest.mark.parametrize("sentence", ["Our local guide shows you the [sea caves](/trips/caves) at low tide.", "Our mountain guide helps you with [ice axe skills](/i).",
                                      "The steps listed in our release checklist include [load testing](/s/load-testing) and a rollback plan.", "Visit our guide before [the boat trip](/b) leaves."])
def test_m6_a_person_and_a_link_after_a_verb_are_not_the_wording(sentence):
    assert level(sentence) in (None, "warning"), sentence


@pytest.mark.parametrize("sentence", ["The steps are listed in our release checklist for [load testing](/s).", "See our guide: [load testing](/s).", "See our guide to choosing [a load test](/s).",
                                      "Our release checklist covers [load testing](/s).", "The hosts are compared in our guide to [Rivet hosting](/b)."])
def test_m6_the_wording_that_points_at_the_link_is_still_a_problem(sentence):
    assert level(sentence) == "problem", sentence


def test_s1_the_worst_link_of_a_sentence_decides(cluster):  # noqa: F811
    root, _ = cluster
    f = make_page(root, "two", "/two", "Two", "Apps need [load testing](/a), and the hosts are compared in our guide to [Rivet hosting](/b).\n")
    rep = run(f)
    assert len([t for t in texts(rep, "problem") if "talks about the page" in t]) == 1 and not [t for t in texts(rep, "warning") if "talks about the page" in t]


@pytest.mark.parametrize("titles", [["Heat Pump Grants", "Boiler Noise at Night"], ["Heat Pump Grants", "Boiler Noise at Night", "Radiator Paint", "Underfloor Pipes"],
                                    ["Heat Pump Grants", "Boiler Noise at Night", "Radiator Paint", "Underfloor Pipes", "Chimney Sweeping", "Heat Pump Noise at Night", "Oil Tank Removal"]])
def test_m5_the_pages_own_topic_supports_no_sibling(link_map, titles):  # noqa: F811
    site, gsc = cluster_site("We repair heat pumps of every make. A grant can pay for part of the work on heat pumps.", titles)
    site.docs["/pump"]["title"] = "Home Heating"
    r = link_map.plan(site, gsc, "/pump/blog/p0", [], 25)
    assert [(o["target"], o["sentence"][:7]) for o in r["outbound_missing"]] == [("/pump/blog/p1", "A grant")]


def test_a_cluster_with_no_hub_page_is_planned(link_map):  # noqa: F811
    site, gsc = cluster_site("We repair heat pumps of every make. A grant can pay for part of the work on heat pumps.", TITLES)
    del site.docs["/pump"]
    assert [o["target"] for o in link_map.plan(site, gsc, "/pump/blog/p0", [], 25)["outbound_missing"]] == ["/pump/blog/p1"]


# ---- fifth review, F1: a topic that only some of the titles hold
RIVET = {"vet": ("How to Vet an App Agency", "A good agency shows you work in Rivet development from the last year."), "cost": ("Rivet Development Cost in 2026", "The price of a first version depends on its screens."),
         "time": ("Rivet Development Timeline", "Most teams ship a first version in a few months."), "fixed": ("Fixed Price or Hourly Contracts", "Rivet development is often paid by the hour."),
         "move": ("Moving an Old App to Rivet", "Rivet development moves one screen at a time."), "test": ("Testing a Rivet App Before Launch", "Rivet development needs tests on real phones. The timeline for Rivet work is set by them."),
         "fast": ("Keeping Your App Fast After Launch", "Good Rivet development keeps the app fast after launch day. The cost of Rivet hosting is small.")}


def rivet_site(queries=None):
    docs = {"/rivet": doc("/rivet", "Rivet Development Services", "Hub text long enough to be a body of the hub page here.", "hub")}
    docs.update({f"/rivet/blog/{k}": doc(f"/rivet/blog/{k}", t, body + " A last sentence closes the post here.") for k, (t, body) in RIVET.items()})
    site = FakeSite(docs)
    site.silo_of = lambda p: "rivet" if p.startswith("/rivet") else None
    site.hubs = ["rivet"]
    return site, FakeSearch(queries or {})


@pytest.mark.parametrize("queries", [None, {"/rivet/blog/cost": [dict(query="rivet development", impr=900, clicks=9, pos=4.0)]}])
def test_f1_a_topic_some_titles_share_supports_none_of_them(link_map, queries):  # noqa: F811
    got = {}
    for k in RIVET:
        site, gsc = rivet_site(queries)
        r = link_map.plan(site, gsc, f"/rivet/blog/{k}", [], 25)
        got[k] = {o["target"].rsplit("/", 1)[-1] for o in r["outbound_missing"]} - {"rivet"}
    assert got == {"vet": set(), "cost": set(), "time": set(), "fixed": set(), "move": set(), "test": {"time"}, "fast": {"cost"}}


def test_f1_a_search_phrase_that_tells_the_page_apart_still_wins(link_map):  # noqa: F811
    site, gsc = cluster_site("Good wall mounts cut heat pump noise in half.", ["Heat Pump Noise at Night", "Boiler Noise at Night", "Heat Pump Grants"],
                             {"/pump/blog/p1": [dict(query="heat pump noise", impr=90, clicks=2, pos=8.0)]})
    r = link_map.plan(site, gsc, "/pump/blog/p0", [], 25)
    assert {o["target"]: o["anchor"] for o in r["outbound_missing"] if o["target"] != "/pump"} == {"/pump/blog/p1": "heat pump noise"}


def test_our_blog_at_another_address_and_in_our_guide_with_a_colon():
    assert [c for c in codes("our blog", tgt("/news", "The Fernway Blog")) if c[0] != "note"] == []
    assert ("problem", "fragment") in codes("our blog", tgt("/news", "How to Start a Blog for Shops"))
    assert level("Prices are in our guide: [Rivet hosting](/g).") == "problem" and level("Three jobs are in our checklist: [load testing](/l), then a backup.") is None


# ---- sixth review, G1: a title whose words are all in other titles too, but never together
@pytest.mark.parametrize("sentence", ["Heat pump noise rules decide where the unit may stand.", "Heat pump noise is lower, about as loud as a fridge."])
def test_g1_words_side_by_side_that_no_other_title_holds_support_the_link(link_map, sentence):  # noqa: F811
    site, gsc = cluster_site(sentence + " Call early in the week for a quick visit.", ["Boiler Noise at Night", "Heat Pump Grants", "Heat Pump Noise at Night"])
    r = link_map.plan(site, gsc, "/pump/blog/p0", [], 25)
    assert {o["target"] for o in r["outbound_missing"]} - {"/pump"} == {"/pump/blog/p3"}


def test_g1_a_renovation_cluster(link_map):  # noqa: F811
    titles = ["Kitchen Renovation Cost in Toronto", "Bathroom Renovation Cost in Toronto", "Kitchen Renovation Timeline", "Bathroom Renovation Permits", "Small Kitchen Layouts"]
    site, gsc = cluster_site("The kitchen renovation cost goes up when the order changes late. A bathroom renovation needs a dry week.", titles)
    r = link_map.plan(site, gsc, "/pump/blog/p0", [], 25)
    assert {o["target"] for o in r["outbound_missing"]} - {"/pump"} == {"/pump/blog/p1"}


def test_g1_words_spread_over_the_sentence_do_not_count(link_map):  # noqa: F811
    site, gsc = cluster_site("Good rivet work keeps the app fast in its launch week.", ["Rivet App Launch Plan", "Rivet Plan", "An App Launch", "Old App Plan"])
    r = link_map.plan(site, gsc, "/pump/blog/p0", [], 25)
    assert {o["target"] for o in r["outbound_missing"]} <= {"/pump", "/pump/blog/p3"}
