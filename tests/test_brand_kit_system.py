"""Brand kit as a full design system, and four learn fixes (#114).

1. The kit holds secondary and ghost buttons with states, form fields, layout, motion, icons, a dark band and a usage rule per
   colour, with the same leaf / source / override model; the guidelines page, the four token files and `check` use them
   (field edges and outlines need 3:1, every tap target 44px).
2. With no button, learn takes the logo's own colour and the link colour before the most painted strong colour, and says which.
3. A BRAND.md voice bullet that wraps onto the next line is read whole.
4. BRAND.md section 1a rows sourced "owner, <date>" win over docs/brand-scan.json.
5. WARN under 16px body text and for spacing steps off the grid (with a one-command snap); onPrimary follows the button override.
Made-up site (example addresses), recorded data, no browser, no network."""
import json

import pytest

from brandkit import extract, learn, ops, store, system, tokens

import brand_kit_data as data
from test_brand_kit import gen, kit, project, run


def v(tree, path):
    return store.val(tree, path)


@pytest.fixture
def built(demo_project):
    proj = project(demo_project)
    kit(proj)
    return proj


def overrides(proj, ovr):
    d = store.brand_dir(proj)
    (d / "brand.overrides.json").write_text(json.dumps(ovr))
    ops.build(proj)


# ---- 1. the schema holds a full design system ----------------------------------------------------------------------------
def test_the_merged_kit_holds_every_part_of_a_design_system():
    t = store.merge(gen(), {})
    btn = t["components"]["button"]
    for variant in ("primary", "secondary", "ghost"):
        assert {"rest", "hover", "focus"} <= set(btn[variant]), variant
        assert v(btn[variant], "rest.height") == 44 or v(btn[variant], "rest.height") >= 44
    assert v(btn["ghost"], "rest.color") == "#0B6E4F" and btn["ghost"]["rest"]["color"]["source"] == "default"
    field = t["components"]["field"]
    assert set(field) == {"rest", "placeholder", "focus", "error"}
    assert v(field, "rest.min_height") == 44 and v(field, "rest.label_position") == "above" and v(field, "error.border_color") == v(t, "colors.error")
    assert v(t, "layout.breakpoints") == [390, 768, 1024, 1366] and v(t, "layout.max_width") == 1200
    assert v(t, "motion.duration_base") == 250 and "reduce" in v(t, "motion.reduced_motion") and v(t, "motion.easing").startswith("cubic-bezier")
    assert v(t, "icons.grid") == 24 and v(t, "icons.accent") == v(t, "colors.primary")
    assert v(t, "colors.dark") and v(t, "colors.onDark") in ("#FFFFFF", "#000000") and "dark" in store.ROLES


def test_a_field_edge_passes_three_to_one_by_default_and_a_weak_primary_gets_a_usage_rule():
    t = store.merge(gen(), {"colors": {"primary": {"value": "#4582E6"}}})
    from brandkit import colors as C
    assert C.contrast(v(t, "components.field.rest.border_color"), v(t, "colors.background")) >= 3
    assert "Fails AA as small text" in v(t, "usage.primary") and t["usage"]["primary"]["source"] == "default"
    assert v(t, "components.button.secondary.rest.color") == "#0B6E4F"          # the learned outline button keeps its own colour
    plain = store.merge(gen([data.snapshot(buttons=[])]), {"colors": {"primary": {"value": "#4582E6"}, "link": {"value": "#1D4ED8"}}})
    assert v(plain, "components.button.ghost.rest.color") == "#1D4ED8"         # the primary fails as text: the label uses the link colour
    assert "usage" not in t or "text" not in t["usage"]                          # a colour that passes needs no rule


def test_set_takes_new_states_parts_and_rules_and_refuses_the_rest(built):
    for path, value in [("components.button.ghost.hover.background", "#eef2f0"), ("components.field.error.ring_width", "3"),
                        ("components.field.disabled.background", "#f0f0f0"), ("layout.max_width", "1280"), ("layout.gutter", "24"),
                        ("motion.easing", "ease-out"), ("icons.set", "Lucide"), ("usage.text", "Body text and headings only."),
                        ("colors.dark", "#0f1720")]:
        r = run(built, "set", path, value)
        assert r.returncode == 0, (path, r.stderr)
    t = store.read_json(store.brand_dir(built) / "brand.json")
    assert v(t, "components.field.disabled.background") == "#F0F0F0" and v(t, "layout.gutter") == 24 and v(t, "icons.set") == "Lucide"
    assert t["usage"]["text"]["source"] == "override" and v(t, "colors.dark") == "#0F1720"
    for path, value in [("colors.nonsense.deep", "x"), ("layout.a.b", "1"), ("components.field", "x"), ("components.field.focus.ring_color", "nope")]:
        assert run(built, "set", path, value).returncode != 0, path


def test_the_guidelines_page_and_text_show_the_new_parts(built):
    overrides(built, {"usage": {"accent": {"value": "Highlights only, never body text."}}})
    page = (store.brand_dir(built) / "brand-guidelines.html").read_text()
    for part in ('id="forms"', 'id="layout"', 'id="motion"', 'id="icons"', "Ghost button", "On the dark band", "Text on the dark band",
                 "Form field edge on the field", "Secondary button outline on the page", "Highlights only, never body text.", ">dark<", "390px, 768px, 1024px, 1366px"):
        assert part in page, part
    assert "<script" not in page
    md = (store.brand_dir(built) / "BRAND-GUIDELINES.md").read_text()
    for part in ("## Forms", "## Layout", "## Motion", "## Icons", "## Colour usage rules", "**ghost, rest**", "| dark |"):
        assert part in md, part


def test_the_token_files_carry_the_new_parts(built):
    ex = store.brand_dir(built) / "exports"
    css = (ex / "tokens.css").read_text()
    for line in ("--color-dark:", "--color-on-dark:", "--field-rest-border-color:", "--field-rest-min-height: 44px;", "--field-focus-ring-width: 2px;",
                 "--button-ghost-rest-color: #0B6E4F;", "--button-secondary-rest-height: 44px;", "--breakpoint-1: 390px;", "--layout-max-width: 1200px;",
                 "--motion-duration-fast: 150ms;", "--motion-easing: cubic-bezier(0.2, 0, 0, 1);", "--icon-stroke-width: 1.5px;"):
        assert line in css, line
    assert "--motion-duration-fast: 0ms;" in css.split("prefers-reduced-motion")[1]
    dt = json.loads((ex / "tokens.json").read_text())
    assert dt["field"]["rest"]["border-color"]["$type"] == "color" and dt["button"]["ghost"]["rest"]["color"]["$value"] == "#0B6E4F"
    assert dt["layout"]["breakpoint"]["1366"]["$value"] == "1366px" and dt["motion"]["easing"] == {"$type": "cubicBezier", "$value": [0.2, 0.0, 0.0, 1.0]}
    assert dt["motion"]["duration_base"]["$value"] == "250ms" and "reduce" in dt["motion"]["$description"] and dt["icon"]["grid"]["$value"] == "24px"
    tw = (ex / "tailwind.brand.cjs").read_text()
    assert '"tablet": "768px"' in tw and '"content": "1200px"' in tw and '"base": "250ms"' in tw and '"tap": "44px"' in tw
    scss = (ex / "tokens.scss").read_text()
    assert "$field-rest-min-height: 44px;" in scss and '$breakpoints: ("phone": 390px' in scss and "$motion-duration-slow: 400ms;" in scss


def test_check_reads_field_edges_outlines_and_tap_targets(built):
    assert run(built, "check").returncode == 0
    overrides(built, {"components": {"field": {"rest": {"border_color": {"value": "#E5E7EB"}}},
                                     "button": {"secondary": {"rest": {"border_color": {"value": "#D9E6E1"}}}, "primary": {"rest": {"height": {"value": 36}}}}}})
    r = ops.check(built)
    labels = {row["label"] for row in r["contrast"]}
    assert "Form field edge on the field" in labels and "Secondary button outline on the page" in labels
    assert all(row["need"] == 3.0 for row in r["contrast"] if "edge" in row["label"] or "outline" in row["label"])
    assert any("components.button.primary.rest.height is 36px" in p and "44" in p for p in r["problems"])
    out = run(built, "check")
    assert out.returncode == 1 and "AA needs 3:1" in out.stdout and "growth brand-kit set components.button.primary.rest.height 44" in out.stdout


def test_a_button_with_no_height_is_measured_from_its_text_and_padding():
    assert system.tap_targets({"components": {"button": {"primary": {"rest": {"font_size": store.leaf("14px"), "padding": store.leaf("6px 12px")}}}}}) == \
        [("components.button.primary.rest.height", 33.0)]


# ---- 5. warnings, the snap, onPrimary -----------------------------------------------------------------------------------
def test_small_body_text_and_off_grid_steps_warn_and_snap_fixes_the_steps(built):
    overrides(built, {"typography": {"scale": {"body": {"value": "14px"}}}, "spacing": {"steps": {"value": [8, 10, 12, 14, 15, 24]}}})
    r = ops.check(built)
    assert any("body text is 14px" in w and "16px" in w for w in r["warnings"])
    assert any("10px, 14px, 15px are off the 8px grid" in w and "growth brand-kit snap" in w for w in r["warnings"])
    out = run(built, "check")
    assert "WARN     body text is 14px" in out.stdout
    s = run(built, "snap")
    assert s.returncode == 0 and "8, 10, 12, 14, 15, 24 -> 8, 12, 16, 24" in s.stdout
    t = store.read_json(store.brand_dir(built) / "brand.json")
    assert v(t, "spacing.steps") == [8, 12, 16, 24] and t["spacing"]["steps"]["source"] == "override"
    assert "already sit on the grid" in run(built, "snap").stdout


def test_on_primary_follows_the_primary_button_text_override():
    g = gen([data.snapshot(buttons=[])])
    t = store.merge(g, {"components": {"button": {"primary": {"rest": {"color": {"value": "#FFFFFF"}}}}}, "colors": {"primary": {"value": "#4582E6"}}})
    assert v(t, "colors.onPrimary") == "#FFFFFF" and t["colors"]["onPrimary"]["source"] == "override" and "follows" in t["colors"]["onPrimary"]["evidence"]
    t2 = store.merge(g, {"components": {"button": {"primary": {"rest": {"color": {"value": "#111111"}}}}}, "colors": {"onPrimary": {"value": "#FFFFFF"}}})
    assert v(t2, "colors.onPrimary") == "#FFFFFF"                                 # an onPrimary the owner set itself wins
    rows = {r["label"]: r for r in tokens.contrast_table(t)}
    assert rows["Button text on the primary colour"]["fg"] == "#FFFFFF"


# ---- 2. the primary colour without a button ------------------------------------------------------------------------------
GREEN, BLUE = [0, 191, 8, 1], [69, 130, 230, 1]


def no_button_site(**over):
    s = data.snapshot(buttons=[], vars={}, varColors={}, **over)
    s["bg"] = [{"c": [255, 255, 255, 1], "w": 500000, "tags": {}}, {"c": GREEN, "w": 60000, "tags": {"th": 9}}]      # a comparison table's header
    s["link"] = [{"c": BLUE, "w": 900}]
    s["border"] = [{"c": [215, 221, 217, 1], "w": 3000}]
    return s


LOGO_SVG = '<svg viewBox="0 0 120 32"><path fill="#4582E6" d="M0 0h20v20H0z"/><path fill="#1A1A1A" d="M30 0h80v20H30z"/></svg>'


def test_the_logo_and_the_link_colour_beat_the_most_painted_colour():
    s = no_button_site(logo={**data.snapshot()["logo"], "kind": "svg", "src": "", "svg": LOGO_SVG})
    g = gen([s])
    assert v(g, "colors.primary") == "#4582E6" and "logo" in g["colors"]["primary"]["evidence"] and "links" in g["colors"]["primary"]["evidence"]
    links_only = gen([no_button_site(logo=None)])
    assert v(links_only, "colors.primary") == "#4582E6" and "colour of the links" in links_only["colors"]["primary"]["evidence"]
    painted = no_button_site(logo=None)
    painted["link"] = []
    assert v(gen([painted]), "colors.primary") == "#00BF08"                     # only when neither exists


def test_learn_reads_the_colours_of_a_logo_file(demo_project):
    proj = project(demo_project)
    asked = []

    def fetch(url):
        asked.append(url)
        return LOGO_SVG.encode() if url.endswith("/img/logo.svg") else b""
    s = no_button_site()
    s["link"] = [{"c": [26, 32, 29, 1], "w": 900}]                                # grey links: only the logo file can tell
    g = learn.learn(proj, json.loads((proj / "growth.json").read_text()), data.BASE, snapshots=[s], today="2026-12-14", fetch_bytes=fetch)
    assert v(g, "colors.primary") == "#4582E6" and g["colors"]["primary"]["evidence"] == "no button was found: the logo's own colour"
    assert asked and all(u.startswith(data.BASE) for u in asked)
    assert extract.svg_colors('<svg><rect style="fill:#fff"/><circle stroke="rgb(69,130,230)"/></svg>') == [("#4582E6", 1)]


# ---- 3 and 4. BRAND.md: the whole voice bullet, the owner's facts first --------------------------------------------------
BRAND = """## 1a. Company and contact facts

| Field | Wording | Source |
| --- | --- | --- |
| Legal name | Example Widgets Inc. | owner, 2026-12-01 |
| Registered or postal address | 1 Main Street, Springfield | /contact |
| Email, sales or new business | sales@example.com | owner, 2026-12-01 |
| Email, support | <fill in> | <fill in> |
| Phone numbers | +1 202-555-0100, +1 202-555-0101 | owner, 2026-12-02 |
| Booking link (Calendly, Cal.com, HubSpot meetings ...) | https://cal.example.com/intro | owner, 2026-12-02 |

## 7. What we never claim

- Words never to use (also in `growth.json` `words`): turnkey,
  synergy

## 8. Voice

- Plain, concrete, written by someone who does the work. Short sentences. No filler words (seamless, unlock, leverage,
  empower, streamline, cutting-edge, robust, world-class).
- Warm, never salesy.

## 9. Open items
"""
SCAN = {"findings": {"company": {"legal_names": [{"name": "Widgets Inc"}], "addresses": [{"address": "9 Old Road"}]},
                     "phones": [{"phone": "+1 202-555-0199"}], "emails": [{"email": "old@example.com", "group": "company"}],
                     "booking_links": [{"url": "https://calendly.com/old/intro", "provider": "Calendly"}]}}


def test_a_wrapped_voice_bullet_is_read_whole():
    p = extract.parse_brand_md(BRAND)
    assert p["voice"][0].endswith("No filler words (seamless, unlock, leverage, empower, streamline, cutting-edge, robust, world-class).")
    assert p["voice"][1] == "Warm, never salesy." and p["never"] == ["turnkey", "synergy"]


def test_the_owners_rows_in_brand_md_win_over_the_scan():
    g = gen([data.snapshot()], SCAN, BRAND)
    c = g["contact"]
    assert v(g, "contact.legal_name") == "Example Widgets Inc." and "owner, 2026-12-01" in c["legal_name"]["evidence"]
    assert v(g, "contact.phones") == ["+1 202-555-0100", "+1 202-555-0101"] and v(g, "contact.emails") == ["sales@example.com"]
    assert v(g, "contact.address") == "9 Old Road"                              # a row sourced from a page, not the owner: the scan stays
    assert v(g, "cta.booking") == "https://cal.example.com/intro"
    only_md = gen([data.snapshot()], None, BRAND)
    assert v(only_md, "contact.legal_name") == "Example Widgets Inc."             # no scan at all: the owner's rows still count


# ---- an older kit's build is not reopened by the new defaults -----------------------------------------------------------
def test_a_kit_built_by_an_older_kit_stays_done_and_check_says_to_rebuild(built):
    d = store.brand_dir(built)
    t = store.read_json(d / "brand.json")
    for k in ("layout", "motion", "icons", "usage"):
        t.pop(k, None)
    t["components"].pop("field", None)
    (d / "brand.json").write_text(store.dump(t))
    (d / ".build-stamp").write_text(store.sha(d / "brand.json") + "\n")
    ok, note = store.status(built)
    assert ok is True and "older kit" in note
    assert any("older kit" in s for s in ops.check(built)["stale"])
    t["colors"]["primary"]["value"] = "#123456"                                  # a real change still reopens it
    (d / "brand.json").write_text(store.dump(t))
    (d / ".build-stamp").write_text(store.sha(d / "brand.json") + "\n")
    assert store.status(built)[0] is None
