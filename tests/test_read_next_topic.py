"""#83: links.read-next-topic (rule 54) names Read next targets that are off the post's topic, by growth.json topic_map or by the post's own
keywords. WARN only, and one story of another topic is allowed (rule 54's cross-group slot)."""
import json
from pathlib import Path

from gatelib import CHECKS
from gatelib.core import Ctx, run_check

PATH = "/guides/migration-timing/"


def page(links, h1="When to schedule your data migration", box="aside"):
    items = "".join(f'<li><a href="{h}">{t}</a></li>' for h, t in links)
    return (f"<html><head><title>{h1} | Example</title></head><body><main><h1>{h1}</h1><p>Text of the guide.</p>"
            f'<{box} aria-label="Read next"><h2>Read next</h2><ul>{items}</ul></{box}></main></body></html>')


def line(html, cfg=None, project="/nonexistent"):
    c = Ctx(project=Path(project), path=PATH, key="migration-timing", ptype="post", cfg=cfg or {}, html=html, url="http://127.0.0.1:9" + PATH, status=200)
    run_check(c, CHECKS["links.read-next-topic"])
    return c.lines[-1]


OFF = [("/blog/crm-for-charities/", "CRM for charities"), ("/blog/automation-recipes/", "Automation recipes")]
ON = [("/blog/export-crm-data/", "How to export your CRM data before a migration")]


def test_two_off_topic_targets_warn_and_are_named_by_keyword():
    ln = line(page(OFF))
    assert ln.level == "WARN" and "2 of 2 Read next targets are off this post's topic" in ln.what
    assert "/blog/crm-for-charities (" in ln.what and "/blog/automation-recipes (" in ln.what
    assert "pick Read next by hand" in ln.fix and "topic_map" in ln.fix


def test_one_story_of_another_topic_is_the_allowed_slot():
    assert line(page(ON + OFF[:1])).level == "OK"
    assert line(page(ON + OFF)).level == "WARN"
    assert line(page(ON + OFF), {"read_next": {"cross_slots": 2}}).level == "OK"


def test_the_topic_map_decides_when_the_page_is_in_a_group():
    cfg = {"topic_map": {"data-migration": ["/guides/migration-timing/", "/blog/export-crm-data/", "/blog/import-*"],
                         "crm": ["/blog/crm-for-charities/"], "automation": ["/blog/automation-recipes/"]}}
    ln = line(page(OFF + [("/blog/import-checklist", "A checklist")]), cfg)
    assert ln.level == "WARN" and "1 of" not in ln.what and "2 of 3" in ln.what
    assert "topic crm, not data-migration" in ln.what and "topic automation, not data-migration" in ln.what
    assert "/blog/import-checklist" not in ln.what                       # a glob match, in either slash form
    assert line(page(ON + [("/blog/import-checklist/", "A checklist")]), cfg).level == "OK"
    unlisted = line(page(OFF[:1] + [("/blog/random-post/", "Random")]), cfg)
    assert unlisted.level == "WARN" and "in no topic group" in unlisted.what


def test_the_inventory_text_of_a_target_counts(tmp_path):
    (tmp_path / "inventory").mkdir()
    (tmp_path / "inventory" / "inventory.json").write_text(json.dumps({"pages": [
        {"path": "/blog/zk-7/", "title": "Moving records: the migration checklist", "h1": "Moving records", "meta_description": ""},
        {"path": "/blog/zk-8/", "title": "Cats and dogs", "h1": "Pets", "meta_description": ""}]}))
    both = [("/blog/zk-7/", "Read more"), ("/blog/zk-8/", "Read more")]
    assert line(page(both), project=tmp_path).level == "OK"                # one on topic by its inventory title, one in the slot
    assert line(page(both + [("/blog/gardening-tips/", "Read more")]), project=tmp_path).level == "WARN"


def test_no_read_next_links_is_a_skip_and_a_target_can_be_in_a_heading_section():
    html = "<html><body><main><h1>When to schedule your data migration</h1><h2>Read next</h2><p>none yet</p></main></body></html>"
    assert line(html).level == "SKIP"
    html = ("<html><body><main><h1>When to schedule your data migration</h1><h2>Read next</h2><ul>"
            + "".join(f'<li><a href="{h}">{t}</a></li>' for h, t in OFF) + "</ul><h2>About us</h2><p><a href='/blog/other-thing/'>x</a></p></main></body></html>")
    ln = line(html)
    assert ln.level == "WARN" and "2 of 2" in ln.what                      # the link after the next heading is not a target


def test_a_rule_54_check_exists_with_its_registry_entry():
    from pathlib import Path as P
    reg = json.loads((P(__file__).resolve().parent.parent / "kit" / "rules" / "registry.json").read_text())
    rules = reg["rules"] if isinstance(reg, dict) else reg
    r54 = next(r for r in rules if r["id"] == "54")
    assert "links.read-next-topic" in r54["checks"] and CHECKS["links.read-next-topic"].rule == "54"
