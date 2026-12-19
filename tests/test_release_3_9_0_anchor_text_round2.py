"""3.9.0 (issue 140), second review (N1 to N6 and the small leftovers): the same anchor library, with the inputs the second review found. Fixtures and helpers
are the ones of test_release_3_9_0_anchor_text.py. Every name is made up."""
import re

import pytest

import anchor_text as A
import research_anchors as RA
from test_release_3_9_0_anchor_text import (ROOT, SCHEDULING, cluster, codes, doc, growth, lawn_site, link_map, lnk04, make_page, run, texts,  # noqa: F401  (fixtures)
                                            tgt)


# ---- round 2 (second review, N1 to N6 and the leftovers) -----------------------------------------------------------------------------
@pytest.mark.parametrize("sentence", [
    "Our client's checkout page shows the delivery day, thanks to [payment gateway integration](/services/payments).",
    "After our audit your page shows the right stock level, and [app maintenance](/services/app-maintenance) keeps it that way.",
    "During our tests one page shows the old price, so we added [software testing](/services/software-testing).",
    "Wholesalers order via our order page for trade buyers, built with [Rivet development](/services/rivet-development).",
    "Our landing page has one form, made by the [UI/UX design](/services/ui-ux-design) team.",
    "From our post to your door, [shipping](/services/shipping) takes two days.",
    "Prices are listed in our price overview, and [pricing](/pricing) follows it.",
    "We tested it on our booking page for two seconds with [Rivet hosting](/hosting) under it."])
def test_n1_an_honest_sentence_with_page_in_it_is_never_a_problem(sentence):
    f = A.wording_finding(sentence)
    assert f is None or f[0] == "warning", (sentence, f)
    anchor = re.search(r"\[([^\]]+)\]", sentence).group(1)
    assert not [c for c in codes(anchor, tgt("/x", anchor), sentence) if c[0] == "problem"]


@pytest.mark.parametrize("sentence,level", [
    ("The rates are compared in our guide to [Rivet hosting](/hosting).", "problem"),
    ("Our guide to Rivet hosting covers [the prices of five hosts](/hosting).", "problem"),
    ("Our Rivet upgrade guide covers [the module price list](/x).", "problem"),
    ("For the steps, see our page on [Rivet upgrades](/x).", "problem"),
    ("Our pricing page explains [what a module costs](/x).", "problem"),
    ("Our hosting page also explains [what a plan holds](/x).", "problem"),
    ("We cover the steps in our app guide, and [Rivet hosting](/hosting) comes next.", "problem"),
    ("Our guide will show you how to run [Rivet hosting](/hosting).", "problem"),
    ("Our pricing page explains the plans, and we also run [Rivet hosting](/hosting).", "warning"),
    ("Hosts are listed in our price overview, with [Rivet hosting](/hosting) first.", "warning")])
def test_n1_the_issues_own_wording_is_still_found_and_a_far_link_makes_it_a_warning(sentence, level):
    anchor = re.search(r"\[([^\]]+)\]", sentence).group(1)
    f = A.wording_finding(sentence, anchor)
    assert f and f[0] == level, (sentence, f)
    assert ("problem" in [c[0] for c in codes(anchor, tgt("/hosting", "Rivet Hosting"), sentence)]) == (level == "problem")


def test_n1_the_book_may_not_use_the_wording_even_as_a_warning():
    hits = []
    for base in ("book", "kit", "templates", "examples"):
        for f in (ROOT / base).rglob("*.md"):
            for n, line in enumerate(f.read_text(errors="replace").splitlines(), 1):
                if A.wording_finding(re.sub(r'"[^"]*"|`[^`]*`|\u201c[^\u201d]*\u201d', " ", line)):
                    hits.append(f"{f.relative_to(ROOT)}:{n}: {line.strip()[:100]}")
    assert hits == [], "\n".join(hits)


def test_n2_support_your_app_to_a_page_that_is_called_app_maintenance_is_a_warning():
    for title in ("App Maintenance and Support", "App Support Services"):
        got = codes("support your app", tgt("/services/app-maintenance", title))
        assert ("warning", "fragment") in got, (title, got)
    assert ("warning", "fragment") in codes("maintain your website", tgt("/services/website-maintenance", "Website Maintenance"))
    assert ("warning", "fragment") in codes("migrate your site", tgt("/services/site-migration", "Site Migration Services"))
    for a, title in (("maintain your website", "Website Maintenance"), ("migrate your site", "Site Migration Services")):
        why = A.fragment_reason(a, tgt("/x", title))
        assert "no word of it is in the page's title" not in why
    assert A.fragment_finding("build an app", tgt("/guides/build-an-app", "How to Build an App")) is None
    assert A.fragment_finding("build an app", tgt("/guides/build", "Build an App in a Week")) is None


def test_n2_the_books_before_example_is_caught_by_the_tool(cluster):
    root, pages = cluster
    make_page(root, "maint", "/services/app-maintenance", "App Maintenance and Support", "Body.\n")
    f = make_page(root, "post", "/blog/launch-day", "Launch Day", "Our team can [support your app](/services/app-maintenance) after launch.\n")
    rep = RA.analyse([f, root / "pages" / "maint"], growth.project_cfg(f), RA._project(f), cluster=True)
    got = [i for i in rep.level("warning") if "support your app" in i.text]
    assert got and "verb phrase" in got[0].text and not rep.level("problem")
    book = (ROOT / "book" / "playbooks" / "internal-linking.md").read_text()
    assert '"support your app" to the maintenance page' in book


@pytest.fixture
def lawn_brand(link_map):
    link_map.CFG = {"site_url": "https://orchard.example", "product": "Orchard", "name": "Orchard"}
    yield link_map
    link_map.CFG = {"site_url": "https://orchard.example"}


def test_n3_the_sentences_own_phrase_comes_before_any_phrase_that_is_not_in_the_sentence(lawn_brand):
    site, gsc = lawn_site()
    for k, v in {"h": "Good lawn care scheduling software keeps the drive between jobs short.",
                 "i": "With lawn care scheduling software a second crew can start on day one."}.items():
        site.docs[f"/lawn/blog/{k}"] = doc(f"/lawn/blog/{k}", f"Post {k}", v + " A second sentence of the post follows here with more words.")
    r = lawn_brand.plan(site, gsc, SCHEDULING, [], 25)
    got = {c["source"].split("/")[-1]: c for c in r["suggestions"]}
    assert got["h"]["anchor"] == "lawn care scheduling software" and got["i"]["anchor"] == "lawn care scheduling software"
    for k in "abdfhi":
        assert got[k]["anchor"] == "lawn care scheduling software", (k, got[k]["anchor"])
    assert sum(1 for c in r["suggestions"] if c.get("repeat")) >= 4          # said once in each source's own words; the repeats are marked
    for c in r["suggestions"]:
        if c.get("repeat"):
            assert "same words are proposed for another source" in c["where"]
    assert "no two sources get the same words" not in (ROOT / "kit" / "adapters" / "nextjs" / "link_map.py").read_text()


@pytest.mark.parametrize("anchor", ["book a free 30-minute call", "request a project estimate", "talk to our sales team", "book a discovery call", "talk to our engineers",
                                    "Book a free intro call", "Request a free quote", "speak with a senior consultant"])
def test_n4_a_button_with_a_modifier_is_still_a_button(anchor):
    assert A.is_cta(anchor), anchor


def test_n4_a_bare_link_in_the_page_layout_is_a_button_on_the_built_page():
    assert lnk04('<a href="/services/build">Build your app</a>').level == "OK"
    assert lnk04('<p>You can <a href="/services/rivet-care">support your app</a> with us.</p>').level == "WARN"


@pytest.mark.parametrize("anchor,title", [("guide", "Rivet Hosting Guide"), ("here", "Start Here: Rivet Basics"), ("more", "Do More with Rivet"), ("read more", "Read the Blog"),
                                          ("support for the", "Rivet Support"), ("and Rivet development", "Rivet Development")])
def test_n5_no_problem_and_no_warning_when_the_title_holds_the_word(anchor, title):
    assert [c for c in codes(anchor, tgt("/x", title)) if c[0] != "note"] == [], (anchor, title)


@pytest.mark.parametrize("anchor,title", [("guide", "Rivet Hosting"), ("this page", "Page Speed Audits"), ("read more", "Rivet Hosting"), ("more info", "Rivet Info Center"), ("here", "Rivet Hosting")])
def test_n5_a_generic_phrase_that_only_shares_some_word_is_still_a_problem(anchor, title):
    assert ("problem", "fragment") in codes(anchor, tgt("/x", title)), (anchor, title)


@pytest.mark.parametrize("path", ["/ai-chat", "/ui-kit", "/qa-team", "/ai/chat", "/sale-items"])
def test_n6_a_page_that_starts_like_a_language_code_is_not_a_language_folder(path):
    assert RA.page_key(path) == path


def test_n6_real_language_folders_are_still_taken_off():
    assert RA.page_key("/en-us/pricing") == RA.page_key("/en-ca/pricing") == "/pricing"
    assert RA.page_key("/de/preise") == "/preise" and RA.page_key("/pt-br/x") == "/x" and RA.page_key("/zh-hans/y") == "/y" and RA.page_key("/es-419/z") == "/z"
    cfg = {"market": {"locales": [{"locale": "en-US"}, {"locale": "fr-CA", "prefix": "/fr-ca/"}]}}
    assert RA.page_key("/fr-ca/pricing", cfg) == "/pricing"


def test_n6_the_same_words_to_two_such_pages_are_a_problem(cluster):
    root, pages = cluster
    f = make_page(root, "twice", "/blog/twice", "Twice", "Try [our tools](/ai-chat) first and [our tools](/ui-kit) later.\n")
    rep = run(f)
    assert any("different pages" in t for t in texts(rep, "problem"))


def test_a11_more_ways_of_pointing_at_a_page_are_found_in_a_draft(cluster):
    root, pages = cluster
    f = make_page(root, "wording", "/blog/wording", "Wording", "We cover the steps in our app guide, then [Rivet development services](/services/rivet-development) after it.\n\n"
                  "Our guide will show you how to use [Rivet consulting](/services/rivet-consulting) well.\n")
    assert len([t for t in texts(run(f), "problem") if "talks about the page" in t]) == 2


def test_a12_a_shortcut_link_and_a_tag_broken_over_two_lines_are_read(cluster):
    root, pages = cluster
    f = make_page(root, "forms", "/blog/forms", "Forms", 'Plan it with [Rivet development services] and then read\n<a href="/services/rivet-consulting"\n>click here</a> too.\n\n'
                  "[Rivet development services]: /services/rivet-development\n")
    rep = run(f)
    assert sorted(l.anchor for l, _, _ in rep.links) == ["Rivet development services", "click here"]
    assert any("click here" in t for t in texts(rep, "problem"))
