"""The rest of a design system, beyond colours, type and the primary button (#114): secondary and ghost buttons with their
states, form fields, layout, motion, icons, the dark band and a usage rule per colour. Each is a leaf like every other value
(value, source, evidence), so `set`, `unset`, the guidelines page and the token files treat them the same way.

  fill(tree)            the defaults for every part neither the site nor the owner gave (marked "default")
  tap_targets(tree)     [(name, height px)] of every button variant and the form field, for the 44 px check
  warnings(tree)        plain WARN lines: body text under 16 px, spacing steps off the grid unit
  snap_steps(steps, u)  the spacing steps moved onto the grid (multiples of half the unit), for `growth brand-kit snap`
"""
from __future__ import annotations

import re

from . import colors as C

TAP = 44                     # px: the smallest tap target the kit allows (WCAG 2.5.5 asks 44 x 44)
BODY_MIN = 16                # px: body text under this is hard to read on a phone
BREAKPOINTS = [390, 768, 1024, 1366]          # the kit's screenshot widths, so a layout is designed where it is checked
VARIANTS = ("primary", "secondary", "ghost")
FIELD_STATES = ("rest", "placeholder", "focus", "error")
USAGE_ROLES = ("primary", "accent", "link", "success", "warning", "error", "muted")


def _s():
    from . import store
    return store


def _dflt(tree, path, value, why, **extra):
    s = _s()
    if s.get(tree, path) is None:
        s.put(tree, path, s.leaf(value, "default", why, **extra))


def _col(tree, role, fallback):
    v = _s().val(tree, f"colors.{role}")
    return v if C.valid_hex(v) else fallback


def softest_passing(fg, bgs, need):
    """The share of `fg` mixed toward the first background that still gives `need`:1 on every background (the softest edge or
    text that still passes), as (hex, share)."""
    for s in range(60, -1, -5):
        c = C.mix(fg, bgs[0], s / 100)
        if all(C.contrast(c, b) >= need for b in bgs):
            return c, s / 100
    return C.to_hex(fg), 0.0


def text_colour_for(tree, bg):
    """The colour a secondary or ghost button writes its label in: the primary when it passes AA as text, else the link colour,
    else a darker shade of the primary. Returns (hex, ref or "", why)."""
    pr, link = _col(tree, "primary", "#2563EB"), _col(tree, "link", "")
    if C.contrast(pr, bg) >= 4.5:
        return pr, "colors.primary", "the primary colour (it passes AA as text on the page)"
    if link and C.contrast(link, bg) >= 4.5:
        return link, "colors.link", "the link colour (the primary fails AA as text on the page)"
    shade = next((h for k, h in sorted(C.scale(pr).items()) if k >= 500 and C.contrast(h, bg) >= 4.5), "#111827")
    return shade, "", "a darker shade of the primary (the primary and the link colour fail AA as text on the page)"


def fill(tree: dict) -> None:
    """Defaults for the dark band, the other buttons, form fields, layout, motion, icons and usage rules."""
    bg, tx = _col(tree, "background", "#FFFFFF"), _col(tree, "text", "#111827")
    dark = tx if C.contrast(tx, "#FFFFFF") >= 10 else "#111827"
    _dflt(tree, "colors.dark", dark, "the text colour, as the fill of a dark band or footer" if dark == tx else "a near-black band colour")
    dk = _col(tree, "dark", dark)
    _dflt(tree, "colors.onDark", "#FFFFFF" if C.contrast("#FFFFFF", dk) >= C.contrast("#000000", dk) else "#000000", "the better of white and black on the dark band")
    _fill_buttons(tree, bg)
    _fill_field(tree, bg, tx)
    _dflt(tree, "layout.max_width", 1200, "the widest the content runs, in px")
    _dflt(tree, "layout.text_width", "68ch", "the widest a paragraph runs, so lines stay easy to read")
    _dflt(tree, "layout.side_margin", 20, "the space at each side on a phone, in px")
    _dflt(tree, "layout.breakpoints", list(BREAKPOINTS), "the kit's screenshot widths (phone, tablet, laptop, desktop)")
    _dflt(tree, "motion.duration_fast", 150, "in ms: hover and focus changes")
    _dflt(tree, "motion.duration_base", 250, "in ms: panels opening, folds revealing")
    _dflt(tree, "motion.duration_slow", 400, "in ms: the largest moves")
    _dflt(tree, "motion.easing", "cubic-bezier(0.2, 0, 0, 1)", "starts quick, settles softly")
    _dflt(tree, "motion.reduced_motion", "With prefers-reduced-motion: reduce, nothing slides, zooms or moves: changes show at once or as a short fade.",
          "the reduced-motion rule (WCAG 2.3.3)")
    _dflt(tree, "icons.set", "one line-icon set for the whole site", "name the set here (for example Lucide); never mix sets")
    _dflt(tree, "icons.stroke_width", 1.5, "line width in px at the grid size")
    _dflt(tree, "icons.grid", 24, "icons are drawn on a 24 px square")
    _dflt(tree, "icons.color", tx, "icons take the text colour", ref="colors.text")
    _dflt(tree, "icons.accent", _col(tree, "primary", "#2563EB"), "an icon that marks an action takes the primary colour", ref="colors.primary")
    for role in USAGE_ROLES:
        rule = default_usage(tree, role, bg)
        if rule:
            _dflt(tree, f"usage.{role}", rule, "worked out from the contrast with the page colour")


def default_usage(tree, role, bg) -> str:
    """A plain usage rule for a colour that fails AA as small text on the page ("" when it passes)."""
    c = _s().val(tree, f"colors.{role}")
    if not C.valid_hex(c):
        return ""
    r = C.contrast(c, bg)
    if r >= 4.5:
        return ""
    alt = "the link colour" if role != "link" and C.contrast(_col(tree, "link", "#000000"), bg) >= 4.5 else "the text colour"
    if r >= 3:
        return (f"Fails AA as small text on the page ({r:.2f}:1). Use it for large text (24 px, or 19 px bold), buttons, fills and icons; "
                f"for small text use {alt}.")
    return f"Not for text or icons on the page ({r:.2f}:1, under 3:1). Use it for fills and decoration only; for text use {alt}."


def _fill_buttons(tree, bg):
    s = _s()
    btn = "components.button"
    pr = _col(tree, "primary", "#2563EB")
    rest = lambda k: s.val(tree, f"{btn}.primary.rest.{k}")  # noqa: E731
    fg, ref, why = text_colour_for(tree, bg)
    tint = C.scale(pr)[50]
    for variant in ("secondary", "ghost"):
        base = f"{btn}.{variant}"
        if s.get(tree, base) is None:
            extra = {"ref": ref} if ref else {}
            _dflt(tree, f"{base}.rest.color", fg, why, **extra)
            if variant == "secondary":
                _dflt(tree, f"{base}.rest.border_color", fg, "an outline in the label's colour", **extra)
                _dflt(tree, f"{base}.rest.border_width", 1, "1px outline")
            _dflt(tree, f"{base}.rest.radius", rest("radius") if rest("radius") is not None else 8, "as the primary button")
            _dflt(tree, f"{base}.rest.padding", rest("padding") or "12px 24px", "as the primary button")
            _dflt(tree, f"{base}.rest.font_size", rest("font_size") or "16px", "as the primary button")
            _dflt(tree, f"{base}.rest.font_weight", rest("font_weight") or 600, "as the primary button")
            _dflt(tree, f"{base}.hover.background", tint, "the lightest tint of the primary")
            _dflt(tree, f"{base}.hover.color", fg, "as at rest", **extra)
            if variant == "ghost":
                _dflt(tree, f"{base}.hover.text_decoration", "underline", "underlined on hover, so it reads as a link-like action")
        _dflt(tree, f"{base}.rest.height", TAP, f"the smallest tap target ({TAP}px)")
        if s.get(tree, f"{base}.focus") is None:
            _dflt(tree, f"{base}.focus.outline_color", pr, "a ring in the primary colour", ref="colors.primary")
            _dflt(tree, f"{base}.focus.outline_width", 2, "2px ring")
            _dflt(tree, f"{base}.focus.outline_offset", 2, "2px gap")


def _fill_field(tree, bg, tx):
    s = _s()
    f = "components.field"
    sf = _col(tree, "surface", bg)
    edge, share = softest_passing(tx, [bg, sf], 3.0)
    _dflt(tree, f"{f}.rest.background", bg, "the page colour", ref="colors.background")
    _dflt(tree, f"{f}.rest.color", tx, "the text colour", ref="colors.text")
    _dflt(tree, f"{f}.rest.border_color", edge, f"the text colour {round((1 - share) * 100)}% toward the page colour: the softest edge that still passes 3:1 (WCAG 1.4.11)")
    _dflt(tree, f"{f}.rest.border_width", 1, "1px edge")
    _dflt(tree, f"{f}.rest.radius", s.val(tree, "radius.control") if s.val(tree, "radius.control") is not None else 8, "the control radius")
    _dflt(tree, f"{f}.rest.min_height", TAP, f"the smallest tap target ({TAP}px)")
    _dflt(tree, f"{f}.rest.padding", "10px 12px", "inner space")
    _dflt(tree, f"{f}.rest.font_size", s.val(tree, "typography.scale.body") or "16px", "the body size (under 16px, phones zoom in on focus)")
    _dflt(tree, f"{f}.rest.label_position", "above", "the label sits above the field, never only as a placeholder")
    _dflt(tree, f"{f}.rest.label_color", tx, "the text colour", ref="colors.text")
    _dflt(tree, f"{f}.placeholder.color", _col(tree, "muted", tx), "the muted text colour", ref="colors.muted")
    pr, er = _col(tree, "primary", "#2563EB"), _col(tree, "error", "#B91C1C")
    _dflt(tree, f"{f}.focus.border_color", pr, "the primary colour", ref="colors.primary")
    _dflt(tree, f"{f}.focus.ring_color", pr, "a ring in the primary colour", ref="colors.primary")
    _dflt(tree, f"{f}.focus.ring_width", 2, "2px ring")
    _dflt(tree, f"{f}.error.border_color", er, "the error colour", ref="colors.error")
    _dflt(tree, f"{f}.error.ring_color", er, "the error colour", ref="colors.error")
    _dflt(tree, f"{f}.error.message_color", er, "the message under the field, in the error colour", ref="colors.error")


# ---- checks ---------------------------------------------------------------------------------------------------------------
def px(v) -> float | None:
    m = re.match(r"^\s*(-?[\d.]+)\s*(px)?\s*$", str(v)) if v not in (None, "") else None
    return float(m.group(1)) if m else None


def _height(node: dict) -> float | None:
    """A button's height: the height it was read or set at, else its text size x 1.5 plus the padding above and below."""
    s = _s()
    rest = node.get("rest") or {}
    h = px(s.val(rest, "height"))
    if h is not None:
        return h
    size = px(s.val(rest, "font_size")) or 16
    pads = [px(p) or 0 for p in str(s.val(rest, "padding") or "12px 24px").split()]
    top, bottom = pads[0], (pads[2] if len(pads) >= 3 else pads[0])
    return round(size * 1.5 + top + bottom, 1)


def tap_targets(tree: dict) -> list[tuple[str, float]]:
    s = _s()
    out = []
    btn = ((tree.get("components") or {}).get("button") or {})
    for v in VARIANTS:
        if isinstance(btn.get(v), dict):
            out.append((f"components.button.{v}.rest.height", _height(btn[v])))
    fh = px(s.val(tree, "components.field.rest.min_height"))
    if fh is not None:
        out.append(("components.field.rest.min_height", fh))
    return out


def off_grid(steps, unit) -> list:
    """Spacing steps that are not a multiple of half the grid unit (4 and 12 sit on an 8px grid; 10, 14 and 15 do not)."""
    half = unit / 2 if unit and unit % 2 == 0 else unit
    return [x for x in steps if isinstance(x, (int, float)) and half and x % half]


def snap_steps(steps, unit) -> list[int]:
    half = unit // 2 if unit % 2 == 0 else unit
    out = sorted({max(half, int(round(x / half)) * half) for x in steps if isinstance(x, (int, float)) and x > 0})
    return out


def warnings(tree: dict) -> list[str]:
    s = _s()
    out = []
    body = px(s.val(tree, "typography.scale.body"))
    if body is not None and body < BODY_MIN:
        out.append(f"body text is {body:g}px: under {BODY_MIN}px it is hard to read on a phone. "
                   f"Set it with: growth brand-kit set typography.scale.body {BODY_MIN}px")
    unit = s.val(tree, "spacing.unit") or 8
    steps = s.val(tree, "spacing.steps") or []
    bad = off_grid(steps, unit) if isinstance(steps, list) and isinstance(unit, (int, float)) else []
    if bad:
        out.append(f"spacing steps {', '.join(f'{b:g}px' for b in bad)} are off the {unit:g}px grid (each step should be a multiple of "
                   f"{unit / 2 if unit % 2 == 0 else unit:g}px). Snap them with: growth brand-kit snap "
                   f"(gives {', '.join(str(x) for x in snap_steps(steps, int(unit)))})")
    return out
