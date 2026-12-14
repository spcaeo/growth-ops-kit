"""#82: claims.box-numbers names an approved claim and tells the writer to state it in the text (never to delete it).
#108: geo.updated compares dateModified and the shown date as calendar days in the project's timezone."""
import datetime as dt
import json
from pathlib import Path

import pytest

from gatelib import CHECKS
from gatelib.core import Ctx, run_check


def line(html, cid, cfg=None, project="/nonexistent", today=dt.date(2026, 11, 30)):
    c = Ctx(project=Path(project), path="/guides/x", key="x", ptype="post", cfg=cfg or {}, html=html,
            url="http://127.0.0.1/guides/x", status=200, today=today)
    run_check(c, CHECKS[cid])
    return c.lines[-1]


def page(body):
    return f"<html><body><main>{body}</main></body></html>"


def test_an_approved_box_number_is_named_and_the_fix_never_says_delete(tmp_path):
    (tmp_path / "BRAND.md").write_text("# Proof\nWe have served 110+ clients since 2019.\n# Never\nNever claim 500 clients.\n")
    box = "<aside class='stat'><p>110+ clients served. 500 sites.</p></aside>"
    ln = line(page(f"<p>No numbers here.</p>{box}"), "claims.box-numbers", project=tmp_path)
    assert ln.level == "FAIL"
    assert "'110' only in a box (approved claim: keep it)" in ln.what
    assert "'500' only in a box" in ln.what and "'500' only in a box (approved" not in ln.what      # a never-claim is not approved
    assert "state this number once in the page's own text too (keep the proof in the box)" in ln.fix
    assert "delete" not in ln.fix.replace("never delete", "")
    ok = line(page(f"<p>We have served 110 clients. We run 500 sites.</p>{box}"), "claims.box-numbers", project=tmp_path)
    assert ok.level == "OK"


def test_an_own_claim_in_growth_json_counts_as_approved():
    cfg = {"research": {"own_claims": ["Trusted by 2,400 teams"]}}
    ln = line(page("<p>Hello.</p><aside class='stat'><p>2,400 teams</p></aside>"), "claims.box-numbers", cfg)
    assert ln.level == "FAIL" and "(approved claim: keep it)" in ln.what


def updated_page(shown, modified):
    ld = json.dumps({"@context": "https://schema.org", "@type": "Article", "headline": "x", "dateModified": modified})
    return (f"<html><head><title>x</title><script type='application/ld+json'>{ld}</script></head><body><main>"
            f"<h1>x</h1><p>By Example Co · Updated <time datetime='{shown}'>shown</time></p></main></body></html>")


TORONTO = {"timezone": "America/Toronto", "product": "Example Co"}


def test_an_evening_edit_west_of_utc_passes_when_the_shown_day_is_the_readers_day():
    html = updated_page("2026-11-26", "2026-11-27T01:20:00Z")      # 8:20 PM on 26 Nov in Toronto
    assert line(html, "geo.updated", TORONTO).level == "OK"
    assert line(updated_page("2026-11-25", "2026-11-27T01:20:00Z"), "geo.updated", TORONTO).level == "FAIL"
    assert line(updated_page("2026-11-27", "2026-11-27T01:20:00Z"), "geo.updated", TORONTO).level == "FAIL"   # that is the UTC day, not Toronto's


def test_same_plain_dates_and_a_zoned_shown_value_still_work():
    assert line(updated_page("2026-11-26", "2026-11-26"), "geo.updated", TORONTO).level == "OK"
    assert line(updated_page("2026-11-26", "2026-11-26T09:00:00-05:00"), "geo.updated", TORONTO).level == "OK"
    assert line(updated_page("2026-11-26T20:20:00-05:00", "2026-11-27T01:20:00Z"), "geo.updated", TORONTO).level == "OK"
    assert line(updated_page("2026-11-26", "2026-11-20"), "geo.updated", TORONTO).level == "FAIL"
    assert line(updated_page("2026-11-26", "2026-11-26T23:59:00"), "geo.updated", TORONTO).level == "OK"     # no zone: already the project's day


def test_a_number_with_a_comma_in_brand_md_is_an_approved_claim(tmp_path):
    (tmp_path / "BRAND.md").write_text("# Proof\nWe have served 1,200+ clients since 2019.\n")
    ln = line(page("<p>No numbers here.</p><aside class='stat'><p>1,200 clients served.</p></aside>"), "claims.box-numbers", project=tmp_path)
    assert ln.level == "FAIL" and "'1,200' only in a box (approved claim: keep it)" in ln.what, ln.what
