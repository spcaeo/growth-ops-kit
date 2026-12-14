"""#131 / #103: intl.own-text (rule 162) compares a copy's main text with the copies in its own language. A copy 99% the same as its
sibling fails on both; it passes once one copy has its own sections. #103: words.own-copy leaves a page's own locale copy out and
still flags a different page that copies a fold."""
from pathlib import Path

import pytest

from gatelib import CHECKS
from gatelib.core import Ctx, run_check
from test_gate_intl import BASE, FOUR, PREFIX, SITE, sitemap, tags, where

P1 = ("Moving your customer records from one system to another takes planning, because every field must land in the right place and "
      "every old note must stay readable for the people who will keep working with those accounts long after the move is finished. "
      "Start with a full export, check the counts, and keep the old system open in read only mode for a month.")
P2 = ("Our fixed monthly plan covers setup, training and support for a team of up to twenty people, and it includes two review calls "
      "each quarter where we look at how the tool is used, remove unused fields and agree the next small improvement together with you.")
OFFICE_US = "<p>We are based in Canada.</p>"
OFFICE_CA = "<p>Offices in Brampton, Ontario and Mesa, Arizona.</p>"
OWN_CA = ("<h2>Taxes and payroll in Canada</h2><p>Canadian teams pay HST or GST on the monthly plan depending on the province, and we invoice in "
          "Canadian dollars with the tax number printed on every statement so your bookkeeper can file the return without asking us anything extra. "
          "Payroll exports use the CRA field names, and the setup call is booked in Eastern time with a Toronto based engineer.</p>")


def page(loc, body, title="Pricing guide", desc="How pricing works", h1="Pricing guide"):
    return (f'<!doctype html><html lang="{loc}"><head><title>{title}</title><meta name="description" content="{desc}">'
            f'<link rel="canonical" href="{SITE}{where(loc)}">{tags()}</head><body><header><nav>Home Pricing Contact</nav></header>'
            f'<main><h1>{h1}</h1>{body}</main><footer>Footer words on every page.</footer></body></html>')


def site(us, ca):
    return {where("en-US"): us, where("en-CA"): ca, where("fr-CA"): page("fr-CA", "<p>Bonjour.</p>"), where("es-US"): page("es-US", "<p>Hola.</p>"),
            "/sitemap.xml": sitemap()}


def run(pages, path):
    cfg = {"site_url": SITE, "market": {"primary_country": "US", "locales": FOUR}}
    ctx = Ctx(project=Path("/nonexistent"), path=path, key="pricing", ptype="money", cfg=cfg, html=pages.get(path), url="http://127.0.0.1:3999" + path, status=200)
    ctx.cache["intl_fetch"] = lambda url: (200, pages[url.split("3999", 1)[1]]) if url.split("3999", 1)[1] in pages else (404, "")
    run_check(ctx, CHECKS["intl.own-text"])
    return ctx.lines[-1]


def twins(**ca):
    us = page("en-US", f"<p>{P1}</p><p>{P2}</p>{OFFICE_US}")
    return site(us, page("en-CA", f"<p>{P1}</p><p>{P2}</p>{OFFICE_CA}", **ca))


def test_a_copy_99_percent_like_its_sibling_fails_on_both_and_names_the_lines_that_differ():
    pages = twins(title="Pricing guide", desc="How pricing works", h1="Pricing guide")
    for path, other in ((where("en-US"), "en-CA"), (where("en-CA"), "en-US")):
        ln = run(pages, path)
        assert ln.level == "FAIL", ln.what
        assert f"the {other} copy" in ln.what and "% of this page's text is the same" in ln.what
        assert "same title, meta description, H1" in ln.what
        assert "We are based in Canada" in ln.what and "Offices in Brampton" in ln.what
        assert "prices and currency" in ln.fix and "--locale" in ln.fix
    assert int(run(pages, where("en-US")).what.split("%")[0]) >= 97


def test_a_copy_with_its_own_sections_passes():
    own = page("en-CA", f"<p>{P1}</p>{OWN_CA}<p>{P2}</p>{OFFICE_CA}", title="Pricing in Canada", desc="Canadian dollars and tax", h1="Pricing for Canadian teams")
    pages = site(page("en-US", f"<p>{P1}</p><p>{P2}</p>{OFFICE_US}"), own)
    for path in (where("en-US"), where("en-CA")):
        ln = run(pages, path)
        assert ln.level == "OK", ln.what


def test_the_middle_band_is_a_warn_and_a_big_difference_passes():
    extra = "<p>Canadian teams also get a bilingual onboarding sheet and an invoice in dollars.</p>"
    own = dict(title="Pricing in Canada", desc="Canadian dollars", h1="Canadian pricing")
    near = site(page("en-US", f"<p>{P1}</p><p>{P2}</p>"), page("en-CA", f"<p>{P1}</p><p>{P2}</p>{extra}", **own))
    ln = run(near, where("en-US"))
    pct = int(ln.what.split("%")[0])
    assert ln.level == "WARN" and 90 <= pct < 97, ln.what
    far = site(page("en-US", f"<p>{P1}</p><p>{P2}</p>"), page("en-CA", f"<p>{P1}</p>{OWN_CA}{extra}", **own))
    assert run(far, where("en-US")).level == "OK"


def test_the_same_title_alone_is_a_warn():
    own = page("en-CA", f"<p>{P1}</p>{OWN_CA}<p>{P2}</p>", title="Pricing guide", desc="Canadian dollars", h1="Pricing for Canadian teams")
    pages = site(page("en-US", f"<p>{P1}</p><p>{P2}</p>{OFFICE_US}"), own)
    ln = run(pages, where("en-US"))
    assert ln.level == "WARN" and "the same title as the en-CA copy" in ln.what


def test_a_named_exception_needs_a_reason():
    pages = twins()
    cfg_ok = {"site_url": SITE, "market": {"primary_country": "US", "locales": FOUR,
                                           "own_text": {"ok": [{"path": "/pricing/", "reason": "the legal text is the same in both countries"}]}}}
    bad = {"site_url": SITE, "market": {"primary_country": "US", "locales": FOUR, "own_text": {"ok": [{"path": "/pricing/"}]}}}
    for cfg, level, words in ((cfg_ok, "OK", "excused by growth.json market.own_text.ok"), (bad, "FAIL", "has no reason")):
        ctx = Ctx(project=Path("/nonexistent"), path=where("en-CA"), key="pricing", ptype="money", cfg=cfg, html=pages[where("en-CA")], url="http://127.0.0.1:3999" + where("en-CA"), status=200)
        ctx.cache["intl_fetch"] = lambda url: (200, pages[url.split("3999", 1)[1]]) if url.split("3999", 1)[1] in pages else (404, "")
        run_check(ctx, CHECKS["intl.own-text"])
        assert ctx.lines[-1].level == level and words in ctx.lines[-1].what, ctx.lines[-1].what


def test_the_thresholds_are_configurable():
    pages = twins()
    cfg = {"site_url": SITE, "market": {"primary_country": "US", "locales": FOUR, "own_text": {"warn": 0.9, "fail": 1.1}}}
    ctx = Ctx(project=Path("/nonexistent"), path=where("en-US"), key="pricing", ptype="money", cfg=cfg, html=pages[where("en-US")], url="http://127.0.0.1:3999" + where("en-US"), status=200)
    ctx.cache["intl_fetch"] = lambda url: (200, pages[url.split("3999", 1)[1]]) if url.split("3999", 1)[1] in pages else (404, "")
    run_check(ctx, CHECKS["intl.own-text"])
    assert ctx.lines[-1].level == "WARN"


def test_a_copy_in_another_language_is_not_compared_and_a_missing_copy_is_a_skip():
    pages = twins()
    ln = run(pages, where("fr-CA"))
    assert ln.level == "SKIP" and "no other locale" in ln.what
    del pages[where("en-CA")]
    ln = run(pages, where("en-US"))
    assert ln.level == "SKIP" and not ln.blocked and "intl.copies reports" in ln.what


def test_copies_too_short_to_compare_are_a_skip_never_an_ok():
    """#131: under 60 words in the main text nothing was compared, so the line must not say OK."""
    pages = site(page("en-US", "<p>Short.</p>"), page("en-CA", "<p>Short too.</p>", title="Pricing in Canada", desc="Canadian dollars", h1="Canadian pricing"))
    for path in (where("en-US"), where("en-CA")):
        ln = run(pages, path)
        assert ln.level == "SKIP" and "text not compared" in ln.what and "under 60 words" in ln.what, ln.what


def test_a_one_locale_site_skips():
    ctx = Ctx(project=Path("/nonexistent"), path="/pricing/", key="p", ptype="money", cfg={"site_url": SITE, "market": {"primary_country": "US"}},
              html="<html><body><main>x</main></body></html>", url="http://127.0.0.1:3999/pricing/", status=200)
    run_check(ctx, CHECKS["intl.own-text"])
    assert ctx.lines[-1].level == "SKIP"


# ---- #103: words.own-copy leaves a page's own locale copy out, and still flags a real copier --------------------------------------
HIRE = ("Our healthcare developers join your team within days and work inside your sprint rhythm, your tickets and your review rules, "
        "so the first merged change lands in the first week and the handover notes stay current for every release that follows after it.")


def fold(name, inner):
    return f'<section data-fold="{name}"><div><h2>{name}</h2>{inner}</div></section>'


def built(body):
    return f"<html><body><header>Menu</header><main>{body}</main><footer>Footer</footer></body></html>"


def cfgl(root):
    return {"build_dir": str(root), "market": {"primary_country": "US", "locales": FOUR}}


def test_without_market_locales_a_locale_copy_is_compared_like_any_page(tmp_path):
    a = built(fold("why", f"<p>{HIRE}</p>"))
    for rel in ("a", "en-ca/a"):
        f = tmp_path / rel / "index.html"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(a)
    c = Ctx(project=Path("/nonexistent"), path="/a/", key="p", ptype="money", cfg={"build_dir": str(tmp_path)}, html=a, url="http://127.0.0.1:9/a/", status=200)
    run_check(c, CHECKS["words.own-copy"])
    ln = c.lines[-1]
    assert ln.level == "FAIL" and "of /en-ca/a" in ln.what and "list it in market.locales so intl.own-text judges it" in ln.what, ln.what




def test_own_copy_ignores_the_locale_twin_but_flags_the_page_that_copies(tmp_path):
    a = built(fold("why", f"<p>{HIRE}</p>"))
    for rel, html in {"a": a, "en-ca/a": a, "b": built(fold("why-b", f"<p>{HIRE}</p>"))}.items():
        f = tmp_path / rel / "index.html"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(html)
    c = Ctx(project=Path("/nonexistent"), path="/a/", key="p", ptype="money", cfg={"build_dir": str(tmp_path), "market": {"primary_country": "US", "locales": FOUR}}, html=a, url="http://127.0.0.1:9/a/", status=200)
    run_check(c, CHECKS["words.own-copy"])
    ln = c.lines[-1]
    assert ln.level == "FAIL" and "of /b" in ln.what and "/en-ca/a" not in ln.what, ln.what
    (tmp_path / "b" / "index.html").unlink()
    c = Ctx(project=Path("/nonexistent"), path="/a/", key="p", ptype="money", cfg=cfgl(tmp_path), html=a, url="http://127.0.0.1:9/a/", status=200)
    run_check(c, CHECKS["words.own-copy"])
    assert c.lines[-1].level == "OK", c.lines[-1].what
    c = Ctx(project=Path("/nonexistent"), path="/en-ca/a/", key="p", ptype="money", cfg=cfgl(tmp_path), html=a, url="http://127.0.0.1:9/en-ca/a/", status=200)
    run_check(c, CHECKS["words.own-copy"])
    assert c.lines[-1].level == "OK", c.lines[-1].what


def test_the_localize_job_asks_for_country_content_and_runs_the_text_check(monkeypatch):
    import work
    monkeypatch.setattr(work, "_copy_line", lambda j: "")      # no project folder here
    j = {"id": 7, "kind": "localize", "locale": "en-CA", "page": "/pricing", "page_type": "money", "page_key": "pricing", "kit": "build", "way": "page",
         "runner": "agent:build", "needs_info": [], "resource": "none", "lease_until": "x", "task": None, "why": ""}
    out = work.describe(j)
    assert "prices and currency, laws and tax" in out and "--only intl.own-text" in out and "only its tags changed is folded by Google" in out
    assert "intl.own-text" in work.kits.jobs()["localize"]["what"]
    assert "steps:" not in work.describe({**j, "kind": "intl-check", "locale": None})
