"""3.9.0 (issue 140): the kit picked weak, repeated or misleading anchor text. The checks are one library (anchor_text.py) used by
`growth research anchors` (drafts), `growth research reader`, `link_map suggest` (the planner) and the built-page link check LNK-04.

Every fixture is made up. The sentence patterns are the ones the issue quotes ("step by step", "support your app", "subscription products", a review
anchor for a consulting page, developers for a general hiring page, one anchor on five pages, "compared in our guide to X"), with invented
company, framework and page names."""
import importlib.util
import json
import re
import sqlite3
import sys
import types
from pathlib import Path

import pytest

import anchor_text as A
import research
import research_anchors as RA
import research_growth as growth

ROOT = Path(__file__).resolve().parent.parent
T = A.Target
TOPICS = {1: "billing", 2: "hosting", 3: "queues", 4: "testing", 5: "caching"}


def tgt(path, title="", **k):
    return T(path=path, title=title, source="test", **k)


RIVET = tgt("/services/rivet-development", "Rivet Development Services | Orchard Apps")
SAAS = tgt("/services/saas-development", "SaaS Development Company")
CRM = tgt("/services/crm-development", "CRM Development Services")
CONSULT = tgt("/services/rivet-consulting", "Rivet Consulting")
HIRE_PHP = tgt("/hire/php-developers", "Hire PHP Developers")
PRICING = tgt("/pricing", "Pricing")
ABOUT = tgt("/about", "About Orchard Apps")


def codes(anchor, target, sentence="", at_start=False):
    return [(f.level, f.code) for f in A.check_anchor(anchor, target, sentence, at_start)]


# ---- the anchor itself ----------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("anchor", ["step by step", "click here", "this page", "read more", "here", "Learn more", "our guide", "the full guide", "  ", "our complete guide",
                                    "see more", "Step-by-step", "click the link", "tap here", "guide"])
def test_a_known_generic_phrase_is_a_problem(anchor):
    got = codes(anchor, RIVET)
    assert ("problem", "fragment") in got, (anchor, got)


@pytest.mark.parametrize("anchor", ["support your app", "grow your business", "and the", "to hire", "how to", "who it is"])
def test_a_pattern_fragment_is_a_warning_not_a_problem(anchor):
    got = codes(anchor, RIVET)
    assert ("warning", "fragment") in got and not [c for c in got if c[0] == "problem"], (anchor, got)


@pytest.mark.parametrize("anchor,target", [
    ("Rivet development services", RIVET), ("outsourcing Rivet development", RIVET), ("hire PHP developers", HIRE_PHP), ("SaaS development services", SAAS),
    ("CRM development", CRM), ("Pricing", PRICING), ("Rivet", RIVET), ("About", ABOUT), ("1991", tgt("/usc", "")), ("Rivet development for subscription startups", RIVET), ("Log in", tgt("/login", "Log in")), ("Blog", tgt("/blog", "Blog"))])
def test_a_good_anchor_has_no_problem_and_no_warning(anchor, target):
    got = [(lv, c) for lv, c in codes(anchor, target) if lv != "note"]
    assert got == [], (anchor, got)


def test_a_contextual_anchor_that_shares_no_word_is_a_warning_not_a_problem():
    assert codes("a team that has shipped billing before", RIVET) == [("warning", "no-shared-word")]


def test_one_word_that_is_the_pages_name_is_only_a_note():
    assert codes("Pricing", PRICING) == [("note", "one-word")]
    assert codes("Rivet", RIVET) == [("note", "one-word")]


def test_one_word_that_is_generic_is_a_problem_and_one_that_shares_nothing_a_warning():
    assert codes("here", RIVET) == [("problem", "fragment")]
    assert codes("guide", RIVET) == [("problem", "fragment")]
    assert codes("Hosting", RIVET) == [("warning", "no-shared-word")]


def test_the_issues_examples_are_flagged_at_the_right_level():
    assert ("problem", "fragment") in codes("step by step", RIVET)
    assert ("warning", "fragment") in codes("support your app", tgt("/services/rivet-care", "Rivet Care Plans"))        # a warning: it names nothing else of the page
    assert ("warning", "fragment") in codes("support your app", tgt("/services/app-maintenance", "App Maintenance and Support"))          # the title says "Support", the anchor is still a verb phrase (N2)
    assert codes("subscription products", SAAS) == [("warning", "no-shared-word")]                     # a detail, not the offering: no word shared
    assert ("warning", "promise") in codes("short Rivet code review", CONSULT)                         # promises a review; the page is consulting
    assert ("warning", "name-unsaid") in codes("PHP Rivet developers", HIRE_PHP)                       # names Rivet; the page is general PHP
    assert codes("custom CRMs", CRM) == []                                                             # shares "crm": the offering's own name, nothing to flag by machine


def test_a_review_anchor_is_fine_for_a_review_page_and_pricing_for_a_price_page():
    assert ("warning", "promise") not in codes("independent Rivet code review", tgt("/rivet-code-review", "Rivet Code Review"))
    assert ("warning", "promise") in codes("Rivet development pricing", RIVET)
    assert ("warning", "promise") not in codes("Rivet development pricing", tgt("/rivet-development-pricing", "Rivet Development Pricing"))
    assert ("warning", "promise") in codes("the complete Rivet guide", RIVET)
    assert ("warning", "promise") not in codes("cost-effective Rivet development", RIVET)


def test_developers_is_a_hire_promise_but_development_is_not():
    assert ("warning", "promise") in codes("Rivet developers", tgt("/services/rivet-consulting", "Rivet Consulting"))
    assert ("warning", "promise") not in codes("Rivet development", tgt("/services/rivet-consulting", "Rivet Consulting"))


def test_a_target_that_is_not_known_is_never_guessed():
    unknown = T(path="/services/rivet-consulting")
    assert not unknown.known
    assert codes("short Rivet code review", unknown) == []
    assert codes("subscription products", unknown) == []
    assert ("problem", "fragment") in codes("step by step", unknown)          # a fragment needs no target


@pytest.mark.parametrize("sentence", [
    "The rates are compared in our guide to [Rivet hosting](/hosting).",
    "Our Rivet upgrade guide covers [the module price list](/x).",
    "For the steps, see our page on [Rivet upgrades](/x).",
    "Our pricing page explains [what a module costs](/x).",
    "Read more in our guide to [Rivet testing](/x)."])
def test_banned_wording_is_a_problem(sentence):
    assert ("problem", "narration") in codes("Rivet hosting", tgt("/hosting", "Rivet Hosting"), sentence)


@pytest.mark.parametrize("sentence", [
    "Rivet upgrades are priced by the module, as [the upgrade price list](/x) shows.",
    "Use our checklist to plan the move, then [book the review](/x).",
    "We compared three hosts in [Rivet hosting compared](/x).",
    "Our team wrote [the upgrade guide](/x) after the 12.0 release."])
def test_ordinary_sentences_are_quiet(sentence):
    assert A.banned_wording(sentence) is None


def test_the_four_anchor_types():
    assert A.anchor_type("Rivet development services", RIVET) == "exact"
    assert A.anchor_type("outsourcing Rivet development", RIVET) == "partial"
    assert A.anchor_type("Rivet", RIVET) == "partial"
    assert A.anchor_type("a team that has already shipped billing", RIVET) == "contextual"
    assert A.anchor_type("Rivet development for subscription startups", RIVET) == "long-tail"
    assert A.anchor_type("anything", T(path="/x")) == "unknown"
    assert A.anchor_type("Rivet development", tgt("/x", "Rivet Development Services"), ) == "exact"
    assert A.anchor_type("Rivet development", T(path="/x", title="Rivet Development Services", core="rivet development company")) == "exact"


# ---- a draft ----------------------------------------------------------------------------------------------------------------------
def details(addr, title):
    return f"| Detail | Value |\n|---|---|\n| Address (URL) | https://orchard.example{addr} |\n| Title (H1) | {title} |\n\n---\n\n"


def make_page(root, name, addr, title, body, brief_core=""):
    f = root / "pages" / name
    (f / "research").mkdir(parents=True)
    (f / "page-draft.md").write_text(details(addr, title) + f"# {title}\n\n" + body)
    if brief_core:
        (f / "BRIEF.md").write_text(f"# Brief\n\n| Detail | Value |\n|---|---|\n| Core search | {brief_core} |\n")
    return f


@pytest.fixture
def cluster(tmp_path):
    (tmp_path / "growth.json").write_text(json.dumps({"name": "demo", "site_url": "https://orchard.example"}))
    pages = {
        "svc": make_page(tmp_path, "svc", "/services/rivet-development", "Rivet Development Services", "Body of the service page.\n", "rivet development services"),
        "saas": make_page(tmp_path, "saas", "/services/saas-development", "SaaS Development Company", "Body.\n"),
        "hire": make_page(tmp_path, "hire", "/hire/php-developers", "Hire PHP Developers", "Body.\n"),
        "consult": make_page(tmp_path, "consult", "/services/rivet-consulting", "Rivet Consulting", "Body.\n"),
    }
    return tmp_path, pages


def run(folder, **k):
    return RA.analyse([folder], growth.project_cfg(folder), RA._project(folder), **k)


def texts(rep, level):
    return [i.text for i in rep.level(level)]


def test_the_issues_bad_anchors_in_a_draft(cluster):
    root, pages = cluster
    f = make_page(root, "blog", "/blog/rivet-saas", "Building a SaaS App with Rivet", """
Our team can [support your app](/services/rivet-development) after launch.

You can plan it [step by step](/services/rivet-development) with a team.

Billing is the hard part of [subscription products](/services/saas-development), and Rivet handles it well.

An independent reviewer gives a [short Rivet code review](/services/rivet-consulting) in a week.

Hire [PHP Rivet developers](/hire/php-developers) for the build.

The rates are [compared in our guide to Rivet hosting](/blog/rivet-hosting).
""")
    rep = run(f)
    probs, warns = "\n".join(texts(rep, "problem")), "\n".join(texts(rep, "warning"))
    assert "'step by step'" in probs and "our guide to" in probs and "'support your app'" not in probs        # a verb phrase is a warning
    assert "'support your app'" in warns and "verb phrase" in warns
    assert "'subscription products'" in warns and "shares no topic word" in warns
    assert "'short Rivet code review'" in warns and "review page" in warns
    assert "'PHP Rivet developers'" in warns and "Rivet" in warns and "never say" in warns
    assert [i.line for i in rep.level("problem")] == sorted(i.line for i in rep.level("problem"))
    assert any("target not known, check by reading" in t and "/blog/rivet-hosting" in t for t in texts(rep, "note"))


def test_a_good_draft_has_no_problem_and_no_warning(cluster):
    root, pages = cluster
    f = make_page(root, "good", "/blog/rivet-saas", "Building a SaaS App with Rivet", """
Most teams buy a billing library before they hire anyone, and [Rivet development services](/services/rivet-development) are cheaper once the model is clear.

Rivet suits [SaaS development](/services/saas-development) because queues and billing come with the framework.

When you need a few people for a quarter, [hire PHP developers](/hire/php-developers) by the month.

A day with an expert is cheaper than a rewrite: [Rivet consulting](/services/rivet-consulting) starts with a one-day review of the code.

Outside: [the framework docs](https://rivet.example/docs), the [section below](#costs) and a pricing note.

## Sources

- [A source on our own site](/services/rivet-development)
""")
    rep = run(f)
    assert texts(rep, "problem") == [] and texts(rep, "warning") == [], (texts(rep, "problem"), texts(rep, "warning"))
    types = [t for l, t, _ in rep.links]
    assert len(rep.links) == 4 and "exact" in types                  # the Sources list, the outside link and the in-page link are not read


def test_outside_links_in_page_links_sources_and_the_details_table_are_not_read(cluster):
    root, _ = cluster
    f = make_page(root, "x", "/blog/x", "A page", "See [click here](https://rivet.example/a) and [step by step](#costs) and [here](mailto:a@b.example) and ![pic](/img/a.png).\n\n"
                  "## Keep reading\n\n- [click here](/services/rivet-development)\n\n## Sources\n\n- [click here](/services/rivet-development)\n")
    assert run(f).links == []
    text = (f / "page-draft.md").read_text().replace("| Title (H1) |", "| Related | [click here](/services/rivet-development) |\n| Title (H1) |")
    (f / "page-draft.md").write_text(text)
    assert run(f).links == []


def test_a_full_address_on_the_projects_own_site_is_an_internal_link(cluster):
    root, _ = cluster
    f = make_page(root, "x", "/blog/x", "A page", "Read [click here](https://orchard.example/services/rivet-development/?utm=1#top) and [read more](https://www.orchard.example/pricing) or "
                  "[learn more](https://other.example/pricing).\n")
    rep = run(f)
    assert [l.path for l, _, _ in rep.links] == ["/services/rivet-development", "/pricing"]
    assert len(rep.level("problem")) == 2


def test_the_target_title_comes_from_sibling_drafts_then_inventory_then_the_link_graph(cluster):
    root, pages = cluster
    f = make_page(root, "blog", "/blog/x", "A page", "Try [subscription products](/services/saas-development) and [a team that ships](/services/legacy-audit) and [crm work](/services/crm).\n")
    rep = run(f)
    assert any("'subscription products'" in t for t in texts(rep, "warning"))                    # the sibling draft's title is known
    assert any("target not known" in t and "/services/legacy-audit" in t for t in texts(rep, "note"))
    inv = root / "inventory"
    inv.mkdir()
    (inv / "inventory.json").write_text(json.dumps({"pages": [{"path": "/services/legacy-audit", "title": "Legacy Code Audit", "h1": "Legacy Code Audit"}]}))
    rep = run(f)
    assert any("'a team that ships'" in t and "shares no topic word" in t for t in texts(rep, "warning"))
    c = sqlite3.connect(inv / "link-graph.db")
    c.execute("create table pages(url TEXT PRIMARY KEY, status INT, title TEXT, h1 TEXT, cluster TEXT, hub TEXT, type TEXT, noindex INT, canonical TEXT, in_sitemap INT, crawled_at TEXT)")
    c.execute("insert into pages(url, title, h1) values ('/services/crm', 'CRM Development | Orchard', 'CRM Development')")
    c.commit()
    c.close()
    rep = run(f)
    assert any("'crm work'" in t for t in texts(rep, "warning")) is False                     # shares "crm" with the graph's title
    assert not any("/services/crm" in t for t in texts(rep, "note"))


def test_a_nav_line_a_breadcrumb_and_a_button_are_not_read_as_anchors(cluster):
    root, _ = cluster
    f = make_page(root, "x", "/blog/x", "A page", "[Home](/) > [Services](/services) > [click here](/services/rivet-development)\n\n**[Book a call](/contact)**\n\n"
                  "[Talk to an expert](/contact) \u2192\n\nA sentence with [Rivet development services](/services/rivet-development) in it.\n")
    rep = run(f)
    roles = {l.anchor: l.role for l, _, _ in rep.links}
    assert roles["click here"] == "nav" and roles["Book a call"] == "cta" and roles["Talk to an expert"] == "cta" and roles["Rivet development services"] == "body"
    assert texts(rep, "problem") == []


def test_the_same_anchor_to_one_page_on_several_pages_of_a_cluster_is_a_warning(cluster):
    root, pages = cluster
    a = make_page(root, "a", "/blog/a", "Post A", "Plan with [Rivet development services](/services/rivet-development) early.\n")
    b = make_page(root, "b", "/blog/b", "Post B", "Pick [Rivet development services](/services/rivet-development) after a trial.\n\nBook [Rivet development services](/services/rivet-development) last.\n")
    c = make_page(root, "c", "/blog/c", "Post C", "Our [outsourcing Rivet development](/services/rivet-development) pitch.\n\n[Get a quote](/contact)\n")
    d = make_page(root, "d", "/blog/d", "Post D", "A different [rivet development services](/services/rivet-development), same words in lower case.\n")
    rep = RA.analyse([a, b, c, d], growth.project_cfg(a), RA._project(a), cluster=True)
    w = [i for i in rep.level("warning") if "goes to /services/rivet-development" in i.text]
    assert len(w) == 1
    def at(f, needle):
        return next(i for i, l in enumerate((f / "page-draft.md").read_text().splitlines(), 1) if needle in l)
    for name, f, needle in (("a", a, "Plan with"), ("b", b, "Pick ["), ("b", b, "Book ["), ("d", d, "A different")):
        assert f"{name} line {at(f, needle)}" in w[0].text, w[0].text
    assert "on 3 pages, 4 times" in w[0].text and "c line" not in w[0].text
    assert texts(rep, "problem") == []
    assert not any("goes to" in i.text for i in run(a, cluster=False).level("warning"))              # one page alone is never a cluster repeat


def test_buttons_and_navigation_do_not_count_as_repeats(cluster):
    root, _ = cluster
    a = make_page(root, "a", "/blog/a", "Post A", "**[Book a call](/contact)**\n\nText.\n")
    b = make_page(root, "b", "/blog/b", "Post B", "**[Book a call](/contact)**\n\n[Home](/) > [Services](/services)\n\nText.\n")
    rep = RA.analyse([a, b], None, None, cluster=True)
    assert rep.level("warning") == [] and rep.level("problem") == []


def test_the_same_anchor_to_two_pages_is_a_problem(cluster):
    root, _ = cluster
    a = make_page(root, "a", "/blog/a", "Post A", "Plan with [Rivet development services](/services/rivet-development).\n")
    b = make_page(root, "b", "/blog/b", "Post B", "Plan with [Rivet development services](/services/saas-development).\n")
    rep = RA.analyse([a, b], growth.project_cfg(a), RA._project(a), cluster=True)
    assert any("go to 2 different pages" in t and "Rule 90" in t for t in texts(rep, "problem"))
    one = run(a)
    assert not any("different pages" in t for t in texts(one, "problem"))


def test_the_anchor_types_are_printed_and_counted(cluster, capsys):
    root, _ = cluster
    f = make_page(root, "blog", "/blog/x", "A page", "Use [Rivet development services](/services/rivet-development), [outsourcing Rivet development](/services/rivet-development) "
                  "and [Rivet development for subscription startups](/services/rivet-development) together.\n\nAlso [a team that has shipped billing](/services/rivet-development).\n")
    assert RA.main([str(f)]) == 0
    out = capsys.readouterr().out
    for typ in ("exact", "partial", "long-tail", "contextual"):
        assert re.search(rf"line \d+\s+{typ}\s", out), out
    assert "anchors: 4 internal links (exact 1, partial 1, contextual 1, long-tail 1); 0 problems" in out


def test_the_command_exit_codes(cluster, capsys):
    root, pages = cluster
    bad = make_page(root, "bad", "/blog/bad", "A page", "Read [click here](/services/rivet-development).\n")
    assert RA.main([str(bad)]) == 1
    assert "problem:" in capsys.readouterr().out
    assert RA.main([str(root)]) == 2                                                  # no page-draft.md
    assert RA.main([]) == 2
    assert RA.main(["--cluster", str(bad), str(pages["svc"])]) == 1
    assert "bad line" in capsys.readouterr().out                                      # a cluster run names the page of each finding


def test_growth_research_anchors_runs_from_the_cli(cluster):
    import subprocess
    root, _ = cluster
    bad = make_page(root, "bad", "/blog/bad", "A page", "Read [click here](/services/rivet-development).\n")
    env = {k: v for k, v in __import__("os").environ.items() if k != "GROWTH_PROJECT"}
    r = subprocess.run([sys.executable, str(ROOT / "kit" / "tools" / "research.py"), "anchors", str(bad)], capture_output=True, text=True, env=env, cwd=root)
    assert r.returncode == 1 and "generic link phrase" in r.stdout, r.stdout + r.stderr


# ---- growth research reader ----------------------------------------------------------------------------------------------------------
def reader(folder):
    (folder / "research").mkdir(exist_ok=True)
    (folder / "research" / "reader-map.md").write_text("# Reader map\n\nShape: guide\n")
    return research.reader_check(folder)[1]


def test_reader_fails_on_a_fragment_and_stays_quiet_on_judgement(cluster):
    root, _ = cluster
    bad = make_page(root, "bad", "/blog/bad", "A page", "Read [step by step](/services/rivet-development).\n")
    out = reader(bad)
    assert "problem: line" in out and "'step by step'" in out and re.search(r"anchors: 1 internal link .*1 problem", out)
    judged = make_page(root, "judged", "/blog/judged", "A page", "Billing is the hard part of [subscription products](/services/saas-development).\n")
    out = reader(judged)
    assert "warning: line" in out and "subscription products" in out
    assert not re.search(r"^problem: .*subscription", out, re.M)


def test_reader_prints_no_anchors_line_for_a_draft_with_no_internal_links(cluster):
    root, _ = cluster
    f = make_page(root, "plain", "/blog/plain", "A page", "No links here, only [an outside source](https://rivet.example/docs).\n")
    assert "anchors:" in reader(f) and "no internal links" in reader(f)


# ---- the built page (LNK-04) ----------------------------------------------------------------------------------------------------------
class _Resp:
    def __init__(self, html):
        self._h, self.status, self.headers, self.url = html, 200, {}, ""

    def text(self):
        return self._h


class _Fetch:
    def __init__(self, html):
        self.html = html

    def get(self, url, **k):
        return _Resp(self.html)


def lnk04(main_html, chrome_html=""):
    from techseo import c_links
    from techseo.page import Page
    from techseo.report import Report
    html = f"<html><body><nav>{chrome_html}</nav><main>{main_html}</main></body></html>"
    rep = Report(url="https://orchard.example/x", mode="dev")
    p = Page(_Fetch(html), rep, "https://orchard.example/x", site_origin="https://orchard.example")
    c_links.run_links(p, check_status=False)
    return next(r for r in rep.results if r.cid == "LNK-04")


def test_the_built_page_warns_on_a_fragment_and_on_our_guide_wording():
    assert lnk04('<p>Read <a href="/a">click here</a>.</p>').level == "WARN"
    r = lnk04('<p>You can plan it <a href="/services/rivet-development">step by step</a> with us.</p>')
    assert r.level == "WARN" and "fragment" in r.msg
    r = lnk04('<p>The rates are compared in our guide to <a href="/hosting">Rivet hosting</a>.</p>')
    assert r.level == "WARN" and "talks about a page" in r.msg
    r = lnk04('<p>Support: <a href="/services/rivet-care">support your app</a>.</p>')
    assert r.level == "WARN"


def test_the_built_page_is_quiet_on_good_anchors_and_menu_links():
    assert lnk04('<p>Try <a href="/services/rivet-development">Rivet development services</a> and <a href="/pricing">Pricing</a>.</p>',
                 '<a href="/about">who we are</a>').level == "OK"


# ---- link_map suggest (the planner) ------------------------------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def link_map():
    sys.path.insert(0, str(ROOT / "kit" / "adapters" / "nextjs"))
    spec = importlib.util.spec_from_file_location("link_map_under_test", ROOT / "kit" / "adapters" / "nextjs" / "link_map.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    # the planner reads these from growth.json at import; another test may have bound a different project first, so set what the scenario needs
    mod.PRODUCT_WORDS = {"service", "services", "app", "software"}
    mod.BRAND_WORDS = set()
    mod.STEM = {}
    mod.GENERIC = {"for", "the", "a", "an", "of", "in", "to", "and", "with", "best", "what", "how", "is", "do", "does", "can", "my", "our", "your", "on", "that", "it", "or",
                   "vs", "free", "tool", "tools", "platform", "service", "services", "company", "companies", "business"}
    mod.CFG = {"site_url": "https://orchard.example"}
    return mod


class FakeSite:
    def __init__(self, docs, links=()):
        self.docs, self.links, self.hubs = docs, list(links), ["rivet"]
        self.repo, self.today = Path("orchard-site"), "2026-12-18"

    def silo_of(self, p):
        return "rivet" if p.startswith("/rivet") or p == "/services/rivet-development" else None

    def final(self, p):
        return p

    def inbound(self, target):
        return [l for l in self.links if l["final"] == target and l["moved"] is None]

    def outbound(self, src):
        return [l for l in self.links if l["src"] == src]


class FakeSearch:
    def __init__(self, queries):
        self.queries, self.clusters = queries, {}

    def total(self, p):
        return dict(impr90=0, clicks90=0, impr28=0, clicks28=0)


def doc(path, title, body, kind="post"):
    return dict(path=path, kind=kind, vertical="rivet", title=title, date="", state="live", body=body, tags=[], file=f"content/{path.strip('/')}.md", editable="content")


TARGET = "/services/rivet-development"


def planner_site():
    docs = {
        "/rivet": doc("/rivet", "Rivet hub", "The hub page of the cluster, with a body long enough to count here.", "hub"),
        "/rivet/blog/z": doc("/rivet/blog/z", "Post Z", "A post that already links to the service page with its own words, long enough."),
        TARGET: doc(TARGET, "Rivet Development Services", "The service page text goes here and is long enough to count as a body.", "page"),
        "/rivet/blog/a": doc("/rivet/blog/a", "Post A", "Our team will support your app after the launch day, with a retainer. A second sentence of the post follows here."),
        "/rivet/blog/b": doc("/rivet/blog/b", "Post B", "Many startups ask for outsourcing rivet development services once the first release is out. More words follow."),
        "/rivet/blog/c": doc("/rivet/blog/c", "Post C", "A short card.\n\nTwo lines of cards.", "post"),
        "/rivet/blog/d": doc("/rivet/blog/d", "Post D", "Teams that buy rivet development services early save time on billing later in the year, in practice."),
    }
    queries = {TARGET: [dict(query="support your app", impr=300, clicks=3, pos=8.0), dict(query="rivet development services", impr=200, clicks=2, pos=7.0),
                        dict(query="outsourcing rivet development services", impr=90, clicks=1, pos=9.0), dict(query="rivet app development", impr=40, clicks=0, pos=12.0)]}
    return FakeSite(docs), FakeSearch(queries)


def test_the_planner_never_proposes_a_fragment_and_prints_the_type(link_map):
    site, gsc = planner_site()
    r = link_map.plan(site, gsc, TARGET, [], 25)
    anchors = [c["anchor"] for c in r["suggestions"]]
    assert anchors and "support your app" not in anchors
    assert all(c["anchor"] for c in r["suggestions"])                                 # a source whose sentence holds the phrase may share it with another: marked as a repeat (N3)
    assert all(c["repeat"] for c in r["suggestions"][1:] if c["anchor"].lower() in {x["anchor"].lower() for x in r["suggestions"][:1]})
    assert all(c["type"] in ("exact", "partial", "contextual", "long-tail") for c in r["suggestions"])
    assert {c["source"] for c in r["suggestions"]} >= {"/rivet/blog/b", "/rivet/blog/d"}


def test_the_planner_does_not_reuse_an_anchor_already_on_another_page(link_map):
    site, gsc = planner_site()
    site.links.append(dict(src="/rivet/blog/z", to=TARGET, final=TARGET, moved=None, words="rivet development services", where="body", file="x.md"))
    r = link_map.plan(site, gsc, TARGET, [], 25)
    assert "rivet development services" not in [link_map.norm(c["anchor"]) for c in r["suggestions"]]
    assert r["suggestions"]


def test_a_source_with_no_sentence_is_listed_as_not_added_and_why(link_map, capsys):
    site, gsc = planner_site()
    r = link_map.plan(site, gsc, TARGET, [], 25)
    na = {n["source"]: n for n in r["not_added"]}
    assert "/rivet/blog/c" in na and "forced" in na["/rivet/blog/c"]["reason"]
    assert "/rivet/blog/c" not in {c["source"] for c in r["suggestions"]}
    args = types.SimpleNamespace(path=TARGET, json=False, research=None, limit=25)
    link_map.cmd_suggest(site, gsc, args)
    out = capsys.readouterr().out
    assert "Not added, and why" in out and "why not:" in out and re.search(r'anchor: "[^"]+" \((exact|partial|contextual|long-tail)\)', out)


def test_the_planner_drops_an_anchor_that_promises_what_the_page_is_not(link_map):
    site, gsc = planner_site()
    gsc.queries[TARGET] = [dict(query="rivet code review service", impr=500, clicks=5, pos=6.0), dict(query="rivet development services", impr=200, clicks=2, pos=7.0)]
    r = link_map.plan(site, gsc, TARGET, [], 25)
    assert all("review" not in c["anchor"].lower() for c in r["suggestions"])


def small_cluster(body):
    docs = {"/rivet": doc("/rivet", "Rivet hub", "Hub text is long enough to be the body of a hub page here.", "hub")}
    for i in range(1, 6):
        docs[f"/rivet/blog/p{i}"] = doc(f"/rivet/blog/p{i}", f"Rivet {TOPICS[i]} guide", "Some text of a post that is long enough to be counted as a body.")
    docs["/rivet/blog/p1"]["body"] = body
    return FakeSite(docs), FakeSearch({})


SUPPORTED = ("Rivet billing is the first thing teams ask about. Rivet hosting costs change once a site grows. Rivet queues keep slow work off the page. "
             "Rivet testing saves a rewrite later. The Rivet hub explains the whole stack.")


def test_a_small_cluster_lists_every_other_blog_with_a_sentence_as_an_outbound_link(link_map):
    site, gsc = small_cluster(SUPPORTED)
    r = link_map.plan(site, gsc, "/rivet/blog/p1", [], 25)
    assert {o["target"] for o in r["outbound_missing"]} == {"/rivet", "/rivet/blog/p2", "/rivet/blog/p3", "/rivet/blog/p4"}
    assert all(o["type"] and o["sentence"] for o in r["outbound_missing"])


def test_an_outbound_link_with_no_supporting_sentence_is_not_added_and_says_why(link_map, capsys):
    site, gsc = small_cluster(SUPPORTED)
    r = link_map.plan(site, gsc, "/rivet/blog/p1", [], 25)
    assert [o["target"] for o in r["outbound_not_added"]] == ["/rivet/blog/p5"]
    assert "forced" in r["outbound_not_added"][0]["reason"]
    link_map.cmd_suggest(site, gsc, types.SimpleNamespace(path="/rivet/blog/p1", json=False, research=None, limit=25))
    out = capsys.readouterr().out
    assert "C2. Not added, and why (1)" in out and "/rivet/blog/p5" in out


def test_a_hub_still_links_every_spoke_from_its_guide_list(link_map):
    site, gsc = small_cluster(SUPPORTED)
    site.docs["/rivet"]["body"] = "A hub with one line of text that is long enough to count."
    r = link_map.plan(site, gsc, "/rivet", [], 25)
    assert len(r["outbound_missing"]) == 5 and r["outbound_not_added"] == []


# ---- the book -----------------------------------------------------------------------------------------------------------------------
def test_no_template_or_example_in_the_book_tells_a_writer_to_use_our_guide_wording():
    hits = []
    for base in ("book", "kit", "templates", "examples"):
        for f in (ROOT / base).rglob("*.md"):
            for n, line in enumerate(f.read_text(errors="replace").splitlines(), 1):
                unquoted = re.sub(r'"[^"]*"|`[^`]*`|\u201c[^\u201d]*\u201d', " ", line)         # the book may quote the wording it bans; it may not use it
                if A.banned_wording(unquoted):
                    hits.append(f"{f.relative_to(ROOT)}:{n}: {line.strip()[:100]}")
    assert hits == [], "\n".join(hits)


def test_the_book_defines_the_four_types_the_five_checks_and_the_cluster_strategy():
    pb = (ROOT / "book" / "playbooks" / "internal-linking.md").read_text()
    for needle in ("**Exact**", "**Partial**", "**Contextual**", "**Long-tail", "Not added, and why", "Blogs link all-to-all", "commercial priority",
                   "Contextual relevance", "Search intent", "Keyword relevance", "Natural readability", "Destination relevance", "growth research anchors"):
        assert needle in pb, needle
    rb = (ROOT / "book" / "03-page-rulebook.md").read_text()
    r89 = re.search(r"(?m)^89\. .*$", rb).group(0)
    assert "at least two or three siblings" in r89 and "every blog links to every other" in r89 and "Not added, and why" in r89
    r90 = re.search(r"(?m)^90\. .*$", rb).group(0)
    assert "our guide covers" in r90 and "step by step" in r90
    assert "Links: what only a reader can judge" in (ROOT / "kit" / "checklists" / "draft-review.md").read_text()
    # the words of the book and the checks agree: the playbook's four types are the library's four types
    assert all(t in A.__doc__ for t in ("exact", "long-tail", "partial", "contextual"))
    assert "link_map check" in pb and "siblings<2" in pb                       # the minimum stays checked as written


def test_the_tools_are_registered():
    kits = json.loads((ROOT / "kit" / "kits.json").read_text())["kits"]
    tools = {t for k in kits.values() for t in k["tools"]}
    assert {"research_anchors", "anchor_text"} <= tools
    assert '"research_anchors"' in (ROOT / "growth").read_text() and '"anchor_text"' in (ROOT / "growth").read_text()
    assert len((ROOT / "kit" / "tools" / "research.py").read_text().splitlines()) < 1000


# ---- review fixes: honest anchors are never a problem ---------------------------------------------------------------------------------------
GOOD = [
    # questions and "how to" titles
    ("what a discovery phase is", "/blog/discovery-phase", "What Is a Discovery Phase?"),
    ("what to look for", "/blog/vet-an-agency", "How to Vet an App Agency: What to Look For"),
    ("what Rivet is", "/blog/what-is-rivet", "What Is Rivet?"),
    ("who it is for", "/blog/who-is-it-for", "Who Is It For?"),
    ("how to build an app", "/blog/how-to-build-an-app", "How to Build an App"),
    ("how to hire a Rivet developer", "/blog/how-to-hire-a-rivet-developer", "How to Hire a Rivet Developer"),
    ("why projects run late", "/blog/why-projects-run-late", "Why Projects Run Late"),
    ("when to rewrite", "/blog/when-to-rewrite", "When to Rewrite an App"),
    ("is Rivet fast enough", "/blog/is-rivet-fast", "Is Rivet Fast Enough?"),
    # verb phrases that are the page's own words
    ("build an app", "/blog/how-to-build-an-app", "How to Build an App"),
    ("build a website", "/blog/build-website", "How to Build a Website Step by Step"),
    ("test your idea", "/blog/test-app-idea", "How to Test Your App Idea"),
    ("grow your audience", "/blog/grow-your-audience", "Grow Your Audience"),
    # click and tap inside real names
    ("click fraud protection", "/products/click-fraud", "Click Fraud Protection"),
    ("click-through rate", "/glossary/click-through-rate", "Click-Through Rate"),
    ("click and collect software", "/products/click-and-collect", "Click and Collect Software"),
    ("Tap to Pay", "/features/tap-to-pay", "Tap to Pay"),
    # product names with + # . and digits
    ("C++ development", "/services/cpp-development", "C++ Development Services"),
    ("C# development", "/services/csharp-development", "C# Development Services"),
    ("Node.js", "/stack/node-js", "Node.js"),
    ("ASP.NET Core", "/stack/asp-net-core", "ASP.NET Core"),
    ("Rivet 12", "/blog/rivet-12", "What Is New in Rivet 12"),
    ("Python 3.12", "/blog/python-312", "Python 3.12 Features"),
    ("F# services", "/services/fsharp", "F# Services"),
    ("Web3 apps", "/services/web3", "Web3 App Development"),
    # places
    ("the US", "/locations/united-states", "App Development in the United States"),
    ("the UK", "/locations/united-kingdom", "App Development in the UK"),
    ("app development in Toronto", "/locations/toronto", "App Development in Toronto"),
    ("Toronto", "/locations/toronto", "App Development in Toronto"),
    ("IT services", "/services/it", "IT Services"),
    # about and contact
    ("who we are", "/about", "About Orchard"),
    ("what we do", "/services", "Services"),
    ("how we work", "/process", "Our Process"),
    ("About", "/about", "About Orchard"),
    ("Contact", "/contact", "Contact Orchard"),
    ("contact us", "/contact", "Contact Orchard"),
    ("Home", "/", "Orchard Apps"),
    ("All posts", "/blog", "Blog"),
    ("all articles", "/blog", "Blog"),
    ("View all", "/blog", "Blog"),
    # other scripts and accents
    ("開発サービス", "/ja/services", "開発サービス"),
    ("日本語", "/ja/blog/loc", "日本語"),
    ("한국어", "/ko/blog/loc", "한국어"),
    ("तकनीक", "/hi/tech", "तकनीक"),
    ("Über uns", "/de/about", "Über uns"),
    ("tarifs et prix", "/fr/tarifs", "Tarifs et prix"),
    # ordinary offerings
    ("Rivet development services", "/services/rivet-development", "Rivet Development Services"),
    ("outsourcing Rivet development", "/services/rivet-development", "Rivet Development Services"),
    ("hire PHP developers", "/hire/php-developers", "Hire PHP Developers"),
    ("Pricing", "/pricing", "Pricing"),
    ("our pricing", "/pricing", "Pricing"),
    ("the pricing page", "/pricing", "Pricing"),
    ("a short checklist for the move", "/blog/move-checklist", "The Rivet Move Checklist"),
    ("maintain your website", "/services/website-maintenance", "Website Maintenance"),
]


def test_fifty_good_anchors_give_no_problem():
    problems, warns = [], []
    for anchor, path, title in GOOD:
        for lv, code in codes(anchor, tgt(path, title)):
            if lv == "problem":
                problems.append((anchor, code))
            elif lv == "warning":
                warns.append((anchor, code))
    assert len(GOOD) >= 50
    assert problems == [], problems
    # one warning of 54: a verb phrase whose page says it with another word (maintain / maintenance)
    assert warns == [("maintain your website", "fragment")], warns
    print(f"{len(GOOD)} good anchors: 0 problems, {len(warns)} warnings {warns}")


def test_service_page_blog_and_pricing_page_drafts_have_no_problem(cluster):
    root, pages = cluster
    pricing = make_page(root, "pricing", "/pricing", "Pricing", "Body.\n")
    blog_t = make_page(root, "t-blog", "/blog/how-to-build-an-app", "How to Build an App", "Body.\n")
    service = make_page(root, "service", "/services/rivet-development", "Rivet Development Services | Orchard Apps", """
Rivet suits teams that need billing and queues from day one. If you are still deciding what to build, read [how to build an app](/blog/how-to-build-an-app) first.

We also do [SaaS development](/services/saas-development) and, for a few people a quarter, you can [hire PHP developers](/hire/php-developers).
See [Pricing](/pricing), or learn [who we are](/about) and [what we do](/services).

Our team is in [Toronto](/locations/toronto) and the [US](/locations/united-states).

**[Book a call](/contact)**

## Sources

- [A source](/pricing)
""")
    blog = make_page(root, "blog", "/blog/rivet-saas", "Building a SaaS App with Rivet", """
Most teams buy billing before hiring, so [Rivet development services](/services/rivet-development) cost less once the model is clear.

Before you start, [build an app](/blog/how-to-build-an-app) on paper, and see [Pricing](/pricing) for what a build costs.

[the stack guide][r1] about the stack, or <a href="/services/saas-development">SaaS development</a> for the full build.

[r1]: /services/rivet-consulting
""")
    price = make_page(root, "price", "/pricing", "Pricing", """
Plans start with a fixed [Rivet development services](/services/rivet-development) quote. For help with a plan, [talk to an expert](/contact) or read [what we do](/services).

| Plan | Details |
|---|---|
| Build | [SaaS development](/services/saas-development) |
""")
    for f in (service, blog, price):
        rep = run(f)
        assert texts(rep, "problem") == [], (f.name, texts(rep, "problem"))
        print(f.name, "warnings:", len(texts(rep, "warning")))


# ---- review fixes: each finding -----------------------------------------------------------------------------------------------------------
def test_a1_a_verb_phrase_is_a_warning_and_quiet_when_the_page_says_it():
    assert codes("build an app", tgt("/blog/how-to-build-an-app", "How to Build an App")) == []
    assert codes("maintain your website", tgt("/services/website-care", "Website Care Plans")) == [("warning", "fragment")]
    assert codes("support your app", tgt("/services/rivet-care", "Rivet Care Plans")) == [("warning", "fragment")]


def test_a2_click_is_a_problem_only_as_an_instruction():
    assert ("problem", "fragment") in codes("click the link", RIVET) and ("problem", "fragment") in codes("click to read", RIVET)
    assert codes("click fraud protection", tgt("/click-fraud", "Click Fraud Protection")) == []
    assert codes("Tap to Pay", tgt("/features/tap-to-pay", "Tap to Pay")) == []


def test_a3_a_clause_may_end_on_a_small_word_and_a_cut_phrase_is_a_warning():
    assert codes("what to look for", tgt("/x", "How to Vet an Agency: What to Look For")) == []
    assert codes("tools we work with", tgt("/stack", "Our Tools and Stack")) == []
    assert codes("how to hire the", RIVET) == [("warning", "fragment")]


def test_a4_capitals_make_a_small_word_a_name_and_menu_words_are_allowed():
    assert codes("the US", tgt("/locations/united-states", "App Development in the United States")) == []
    assert codes("who we are", tgt("/about", "About Orchard")) == [] and codes("what we do", tgt("/services", "Services")) == []
    assert codes("All posts", tgt("/blog", "Blog")) == [] and codes("View all", tgt("/blog", "")) == []
    assert codes("the", RIVET) == [("warning", "fragment")]


def test_a5_other_scripts_are_read_as_words_and_accents_are_kept():
    assert A.words("開発サービス") == ["開発サービス"] and A.words("Über uns") == ["über", "uns"]
    assert A.fragment_finding("開発サービス", tgt("/ja/services", "開発サービス")) is None
    assert A.fragment_finding("日本語", T(path="/ja/blog/loc")) is None
    assert A.fragment_finding("तकनीक", T(path="/hi/x")) is None


def test_a6_different_words_are_not_the_same_words(cluster):
    assert A.repeat_key("app development") != A.repeat_key("app developers")
    assert A.repeat_key("C++ development") != A.repeat_key("C# development")
    assert A.repeat_key("Rivet testing") != A.repeat_key("Rivet tester") and A.repeat_key("Apps") == A.repeat_key("app")
    root, _ = cluster
    a = make_page(root, "a", "/blog/a", "Post A", "See [app development](/services/app-development) and [C++ development](/services/cpp).\n")
    b = make_page(root, "b", "/blog/b", "Post B", "See [app developers](/hire/app-developers) and [C# development](/services/csharp).\n"
                  "Plus [開発サービス](/ja/services) here.\n\nAnd [日本語のサービス](/ja/blog/loc).\n")
    rep = RA.analyse([a, b], growth.project_cfg(a), RA._project(a), cluster=True)
    assert texts(rep, "problem") == []
    c = make_page(root, "c", "/blog/c", "Post C", "Our [Orchard pricing](/en-us/pricing) in the US and [Orchard pricing](/en-ca/pricing) in Canada.\n")
    assert texts(RA.analyse([c], None, None, cluster=True), "problem") == []                   # a language copy is the same page
    d = make_page(root, "d", "/blog/d", "Post D", "Our [Orchard pricing](/en-us/pricing) and [Orchard pricing](/services/pricing-model).\n")
    assert any("different pages" in t for t in texts(RA.analyse([d], None, None), "problem"))


@pytest.mark.parametrize("sentence", [
    "After our audit the page has no broken links.",
    "Since our last update the page shows every price.",
    "For our clients a landing page has one goal.",
    "With our builder each page has its own address."])
def test_a7_our_and_a_page_noun_far_apart_is_not_the_wording(sentence):
    assert A.banned_wording(sentence) is None


@pytest.mark.parametrize("sentence", [
    "Our guide to Rivet hosting covers the prices of five hosts.",
    "Hosting prices are explained in our Rivet hosting guide.",
    "As our Rivet guide notes, a cache is not a backup.",
    "Take a look at our guide on hosting.",
    "Our hosting page for small sites explains what a plan holds."])
def test_a11_more_ways_of_pointing_at_a_page_are_found(sentence):
    assert A.banned_wording(sentence), sentence


def test_a8_two_folders_with_the_same_name_are_told_apart(tmp_path):
    (tmp_path / "growth.json").write_text(json.dumps({"name": "demo", "site_url": "https://orchard.example"}))
    one = make_page(tmp_path / "blog", "rivet", "/blog/rivet", "Rivet", "Read [click here](/services/rivet-development) and [Rivet development services](/services/rivet-development).\n")
    two = make_page(tmp_path / "services", "rivet", "/services/rivet-development", "Rivet Development Services",
                    "Plan with [Rivet development services](/services/rivet-development-2) first.\n")
    three = make_page(tmp_path / "blog", "three", "/blog/three", "Three", "Use [Rivet development services](/services/rivet-development) too.\n")
    rep = RA.analyse([one, two, three], growth.project_cfg(one), RA._project(one), cluster=True)
    probs = texts(rep, "problem")
    assert any("click here" in t for t in probs) and any(i.page.endswith("blog/pages/rivet") for i in rep.items)
    assert {l.page for l, _, _ in rep.links} == {"blog/pages/rivet", "services/pages/rivet", "blog/pages/three"}


def test_a12_reference_links_and_html_links_are_read(cluster):
    root, _ = cluster
    f = make_page(root, "x", "/blog/x", "A page", "You can [read more here][r1] about it, or <a href=\"/services/saas-development\">click here</a>.\n\n"
                  "| Option | Link |\n|---|---|\n| One | [step by step][r2] |\n| Two | [see more][] |\n\n[r1]: /services/rivet-development\n[r2]: /services/rivet-consulting \"A title\"\n[see more]: https://orchard.example/pricing\n")
    rep = run(f)
    assert sorted(l.anchor for l, _, _ in rep.links) == ["click here", "read more here", "see more", "step by step"]
    assert len([i for i in rep.level("problem") if "generic link phrase" in i.text]) == 3


def test_a13_a_button_needs_its_object():
    for a in ("claim management software", "schedule maker", "book publishing apps", "join tables in Rivet", "request tracking app", "start a subscription business"):
        assert not A.is_cta(a), a
    for a in ("Book a call", "Get a quote", "Request a demo", "Schedule a call", "Talk to an expert", "Contact us", "Get started", "Start your free trial"):
        assert A.is_cta(a), a


def test_the_built_page_leaves_buttons_and_honest_names_alone():
    assert lnk04('<main><p><a class="btn btn-primary" href="/services/build">Build your app</a></p></main>'.replace("<main>", "").replace("</main>", "")).level == "OK"
    assert lnk04('<p>See <a href="/blog">View all</a> or <a href="/locations/us">the US</a> and <a href="/click-fraud">click fraud protection</a>.</p>').level == "OK"
    assert lnk04('<p>After our audit the page has no broken <a href="/x/links">links page</a>.</p>').level == "OK"


# ---- review fixes: the planner ---------------------------------------------------------------------------------------------------------------
SCHEDULING = "/lawn/scheduling-software"


def lawn_site():
    docs = {"/lawn": doc("/lawn", "Lawn hub", "Hub text long enough to be a body of the hub page here.", "hub"),
            SCHEDULING: doc(SCHEDULING, "Lawn Care Scheduling Software", "The product page text is long enough to be counted as a body here.", "page")}
    sentences = {
        "a": "Crews that use lawn care scheduling software finish routes earlier every week.",
        "b": "Many owners compare lawn care scheduling software before they hire a second crew.",
        "c": "A route planner for mowing crews saves fuel on long days across town.",
        "d": "Picking lawn care scheduling software starts with how many crews you run.",
        "e": "Seasonal work in lawn care needs a calendar that handles rain delays.",
        "f": "Our lawn care scheduling software checklist covers quotes, routes and invoices.",
        "g": "Customers expect a text the night before a mowing visit happens in town."}
    for k, v in sentences.items():
        docs[f"/lawn/blog/{k}"] = doc(f"/lawn/blog/{k}", f"Post {k}", v + " A second sentence of the post follows here with more words.")
    site = FakeSite(docs)
    site.silo_of = lambda p: "lawn" if p.startswith("/lawn") else None
    site.hubs = ["lawn"]
    queries = {SCHEDULING: [dict(query="lawn care scheduling software", impr=400, clicks=4, pos=7.0), dict(query="mowing route planner app", impr=200, clicks=2, pos=9.0),
                            dict(query="lawn crew scheduling app", impr=120, clicks=1, pos=11.0), dict(query="lawn care calendar software", impr=60, clicks=0, pos=14.0)]}
    return site, FakeSearch(queries)


def test_a9_every_source_with_the_exact_phrase_is_still_proposed_and_the_brand_may_be_in_the_anchor(link_map):
    """What origin/main (4d55d42) proposed for this fixture: sources a, b, d, f, c, the hub, e and g, 8 in all. The first four hold the exact search phrase or a
    phrase of the page in a sentence and are proposed again here; c is proposed with the brand's name in the anchor ("Orchard's ...", which the page never says: allowed).
    The three lost are the hub, e and g: none has a sentence that talks about the product, so main added them as "add one sentence" links, which are forced."""
    link_map.CFG = {"site_url": "https://orchard.example", "product": "Orchard", "name": "Orchard"}
    site, gsc = lawn_site()
    r = link_map.plan(site, gsc, SCHEDULING, [], 25)
    got = {c["source"].split("/")[-1]: c["anchor"] for c in r["suggestions"]}
    assert set(got) == {"a", "b", "d", "f", "c"}, got
    assert got["a"] == "lawn care scheduling software"
    assert got["c"] == "mowing route planner app"                  # not in c's sentence, so it comes after the phrases the other sentences hold; the brand only when the search phrases run out
    assert all(c["sentence"] for c in r["suggestions"])
    lost = {n["source"].split("/")[-1]: n for n in r["not_added"]}
    assert set(lost) == {"lawn", "e", "g"} and all(n["sentence"] is None and "no sentence" in n["reason"] for n in lost.values())
    link_map.CFG = {"site_url": "https://orchard.example"}


def test_a9_a_source_that_holds_the_phrase_is_not_lost_when_the_phrases_run_out(link_map):
    link_map.CFG = {"site_url": "https://orchard.example"}                                  # no brand: no "Orchard's ..." fallbacks
    site, gsc = lawn_site()
    r = link_map.plan(site, gsc, SCHEDULING, [], 25)
    exact = {"a", "b", "d", "f"}
    assert exact <= {c["source"].split("/")[-1] for c in r["suggestions"]}
    for n in r["not_added"]:
        assert n["sentence"] is None or "no anchor could be proposed" in n["reason"]       # a lost source says which words were tried and why not
