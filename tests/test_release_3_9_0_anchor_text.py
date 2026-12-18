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


def tgt(path, title="", **k):
    return T(path=path, title=title, source="test", **k)


LARAVEL = tgt("/services/rivet-development", "Rivet Development Services | Orchard Apps")
SAAS = tgt("/services/saas-development", "SaaS Development Company")
CRM = tgt("/services/crm-development", "CRM Development Services")
CONSULT = tgt("/services/rivet-consulting", "Rivet Consulting")
HIRE_PHP = tgt("/hire/php-developers", "Hire PHP Developers")
PRICING = tgt("/pricing", "Pricing")
ABOUT = tgt("/about", "About Orchard Apps")


def codes(anchor, target, sentence="", at_start=False):
    return [(f.level, f.code) for f in A.check_anchor(anchor, target, sentence, at_start)]


# ---- the anchor itself ----------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("anchor", ["step by step", "click here", "this page", "read more", "here", "Learn more", "our guide", "the full guide", "support your app",
                                    "grow your business", "and the", "to hire", "how to", "  ", "our complete guide", "see more", "Step-by-step"])
def test_a_fragment_or_generic_anchor_is_a_problem(anchor):
    got = codes(anchor, LARAVEL)
    assert ("problem", "fragment") in got, (anchor, got)


@pytest.mark.parametrize("anchor,target", [
    ("Rivet development services", LARAVEL), ("outsourcing Rivet development", LARAVEL), ("hire PHP developers", HIRE_PHP), ("SaaS development services", SAAS),
    ("CRM development", CRM), ("Pricing", PRICING), ("Rivet", LARAVEL), ("About", ABOUT), ("1991", tgt("/usc", "")), ("Rivet development for subscription startups", LARAVEL), ("Log in", tgt("/login", "Log in")), ("Blog", tgt("/blog", "Blog"))])
def test_a_good_anchor_has_no_problem_and_no_warning(anchor, target):
    got = [(lv, c) for lv, c in codes(anchor, target) if lv != "note"]
    assert got == [], (anchor, got)


def test_a_contextual_anchor_that_shares_no_word_is_a_warning_not_a_problem():
    assert codes("a team that has shipped billing before", LARAVEL) == [("warning", "no-shared-word")]


def test_one_word_that_is_the_pages_name_is_only_a_note():
    assert codes("Pricing", PRICING) == [("note", "one-word")]
    assert codes("Rivet", LARAVEL) == [("note", "one-word")]


def test_one_word_that_is_generic_is_a_problem_and_one_that_shares_nothing_a_warning():
    assert codes("here", LARAVEL) == [("problem", "fragment")]
    assert codes("guide", LARAVEL) == [("problem", "fragment")]
    assert codes("Hosting", LARAVEL) == [("warning", "no-shared-word")]


def test_the_issues_examples_are_flagged_at_the_right_level():
    assert ("problem", "fragment") in codes("step by step", LARAVEL)
    assert ("problem", "fragment") in codes("support your app", tgt("/services/app-maintenance", "App Maintenance and Support"))
    assert codes("subscription products", SAAS) == [("warning", "no-shared-word")]                     # a detail, not the offering: no word shared
    assert ("warning", "promise") in codes("short Rivet code review", CONSULT)                         # promises a review; the page is consulting
    assert ("warning", "name-unsaid") in codes("PHP Rivet developers", HIRE_PHP)                       # names Rivet; the page is general PHP
    assert codes("custom CRMs", CRM) == []                                                             # shares "crm": the offering's own name, nothing to flag by machine


def test_a_review_anchor_is_fine_for_a_review_page_and_pricing_for_a_price_page():
    assert ("warning", "promise") not in codes("independent Rivet code review", tgt("/rivet-code-review", "Rivet Code Review"))
    assert ("warning", "promise") in codes("Rivet development pricing", LARAVEL)
    assert ("warning", "promise") not in codes("Rivet development pricing", tgt("/rivet-development-pricing", "Rivet Development Pricing"))
    assert ("warning", "promise") in codes("the complete Rivet guide", LARAVEL)
    assert ("warning", "promise") not in codes("cost-effective Rivet development", LARAVEL)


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
    assert A.anchor_type("Rivet development services", LARAVEL) == "exact"
    assert A.anchor_type("outsourcing Rivet development", LARAVEL) == "partial"
    assert A.anchor_type("Rivet", LARAVEL) == "partial"
    assert A.anchor_type("a team that has already shipped billing", LARAVEL) == "contextual"
    assert A.anchor_type("Rivet development for subscription startups", LARAVEL) == "long-tail"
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
    assert "'support your app'" in probs and "'step by step'" in probs and "our guide to" in probs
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
    r = lnk04('<p>Support: <a href="/services/app-support">support your app</a>.</p>')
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
    assert len(set(a.lower() for a in anchors)) == len(anchors)                      # no two sources get the same words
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


def test_a_small_cluster_lists_every_other_blog_as_an_outbound_link(link_map):
    docs = {"/rivet": doc("/rivet", "Rivet hub", "Hub text is long enough to be the body of a hub page here.", "hub")}
    for i in range(1, 6):
        docs[f"/rivet/blog/p{i}"] = doc(f"/rivet/blog/p{i}", f"Rivet post {i}", "Some text of a post that is long enough to be counted as a body.")
    site, gsc = FakeSite(docs), FakeSearch({})
    r = link_map.plan(site, gsc, "/rivet/blog/p1", [], 25)
    wanted = {o["target"] for o in r["outbound_missing"]}
    assert wanted == {"/rivet", "/rivet/blog/p2", "/rivet/blog/p3", "/rivet/blog/p4", "/rivet/blog/p5"}
    assert all("type" in o for o in r["outbound_missing"])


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
