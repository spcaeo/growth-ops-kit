"""brand.json -> one neutral model of the design tokens, the contrast table, and every export format (CSS, DTCG JSON, Tailwind, SCSS).
Pure functions that return text: the same brand.json always gives the same bytes."""
from __future__ import annotations

import json
import re

from . import colors as C
from .store import ROLES, SCALE_LEVELS, is_leaf, val

SCALED = ("primary", "accent", "success", "warning", "error")
GENERIC = {"serif", "sans-serif", "monospace", "system-ui", "cursive", "fantasy", "ui-sans-serif", "ui-serif", "ui-monospace", "-apple-system"}


def extra_colors(tree: dict) -> list[str]:
    """Colours the owner added beyond the standard roles (colors.partner): a hex value that is not a role or the palette list."""
    return sorted(k for k, v in (tree.get("colors") or {}).items() if k not in ROLES and k != "palette" and is_leaf(v) and C.valid_hex(v.get("value")))


def role_colors(tree: dict) -> dict[str, str]:
    """{role: hex} for every colour that exists, roles first, then added colours, each in a fixed order."""
    out = {}
    for r in ROLES + extra_colors(tree):
        v = val(tree, f"colors.{r}")
        if C.valid_hex(v):
            out[r] = v.upper()
    return out


def font_stack(node) -> list[str]:
    """["Inter", "system-ui", "sans-serif"] from a font leaf: its stack when it has one, else the name and a generic fallback."""
    name = node["value"]
    stack = node.get("stack") or ""
    names = [p.strip().strip("'\"") for p in re.findall(r"""(?:[^,'"]|'[^']*'|"[^"]*")+""", stack) if p.strip()] if stack else []
    if not names or names[0] != name:
        names = [name] + [n for n in names if n != name]
    if not any(n in GENERIC for n in names):
        names.append("monospace" if re.search(r"(?i)mono|code|courier", name) else "sans-serif")
    return names


def css_stack(names: list[str]) -> str:
    return ", ".join(n if (n in GENERIC or re.fullmatch(r"[A-Za-z][\w-]*", n)) else f'"{n}"' for n in names)


def px_num(v) -> float:
    m = re.match(r"^\s*(-?[\d.]+)", str(v))
    return float(m.group(1)) if m else 0.0


def model(tree: dict) -> dict:
    """The tokens in one shape every exporter reads."""
    cols = role_colors(tree)
    scales = {}
    for r in SCALED:
        if r in cols:
            scales[r] = C.scale(cols[r])
    if "text" in cols:
        scales["neutral"] = C.scale(cols["text"])
    fams = {}
    for role in ("heading", "body", "mono"):
        n = (tree.get("typography") or {}).get("families", {}).get(role)
        if is_leaf(n):
            fams[role] = font_stack(n)
    scale = {}
    for lvl in SCALE_LEVELS:
        n = (tree.get("typography") or {}).get("scale", {}).get(lvl)
        if is_leaf(n):
            scale[lvl] = {"size": px_num(n["value"]), "line_height": float(n.get("line_height") or 1.5), "weight": int(n.get("weight") or 400),
                          "letter_spacing": px_num(n.get("letter_spacing") or 0), "family": "heading" if lvl.startswith("h") else "body"}
    steps = val(tree, "spacing.steps") or []
    radius = {k: val(tree, f"radius.{k}") for k in ("control", "card", "pill") if val(tree, f"radius.{k}") is not None}
    shadows = {k: val(tree, f"shadows.{k}") for k in ("sm", "md", "lg") if val(tree, f"shadows.{k}")}
    return {"colors": cols, "scales": scales, "families": fams, "scale": scale, "unit": val(tree, "spacing.unit") or 8,
            "steps": [int(s) for s in steps if isinstance(s, (int, float))], "radius": radius, "shadows": shadows,
            "button": _button_tokens(tree), "field": _field_tokens(tree), "layout": _group(tree, "layout"), "motion": _group(tree, "motion"),
            "icons": _group(tree, "icons"), "usage": {k: v for k, v in _group(tree, "usage").items() if k in cols and isinstance(v, str)}}


def _group(tree: dict, name: str) -> dict:
    """{key: value} of a flat group of leaves (layout, motion, icons, usage), in key order."""
    return {k: v["value"] for k, v in sorted((tree.get(name) or {}).items()) if is_leaf(v) and v["value"] not in (None, "")}


def _field_tokens(tree: dict) -> dict:
    node = ((tree.get("components") or {}).get("field") or {})
    out = {}
    for state in ("rest", "placeholder", "focus", "error"):
        for k, v in (node.get(state) or {}).items():
            if is_leaf(v) and v["value"] not in (None, ""):
                out[f"{state}-{k.replace('_', '-')}"] = v["value"]
    return dict(sorted(out.items()))


def _button_tokens(tree: dict) -> dict:
    out = {}
    for variant in ("primary", "secondary", "ghost"):
        node = ((tree.get("components") or {}).get("button") or {}).get(variant)
        if not isinstance(node, dict):
            continue
        for state in ("rest", "hover", "focus"):
            for k, v in (node.get(state) or {}).items():
                if is_leaf(v) and v["value"] not in (None, ""):
                    out[f"{variant}-{state}-{k.replace('_', '-')}"] = v["value"]
    return dict(sorted(out.items()))


# ---- contrast ------------------------------------------------------------------------------------------------------------
PAIRS = [("text", "background", "Body text on the page", "body"), ("text", "surface", "Body text on panels", "body"),
         ("muted", "background", "Muted text on the page", "body"), ("muted", "surface", "Muted text on panels", "body"),
         ("link", "background", "Links on the page", "body"), ("link", "surface", "Links on panels", "body"),
         ("onPrimary", "primary", "Button text on the primary colour", "button"), ("primary", "background", "Primary colour used as text or an icon", "accent"),
         ("accent", "background", "Accent colour used as text or an icon", "accent"), ("success", "background", "Success message", "status"),
         ("warning", "background", "Warning message", "status"), ("error", "background", "Error message", "status"),
         ("onDark", "dark", "Text on the dark band", "body")]
NEED = {"body": 4.5, "button": 4.5, "nontext": 3.0}         # nontext: a field's edge, an outline (WCAG 1.4.11 asks 3:1)


def contrast_table(tree: dict) -> list[dict]:
    """The usable text and background pairs with their WCAG ratio and grade. `use` says what the pair is for: body and button pairs
    are the ones `growth brand-kit check` insists on."""
    cols = role_colors(tree)
    rows = []
    for fg, bg, label, use in PAIRS:
        if fg in cols and bg in cols:
            rows.append(_row(label, use, cols[fg], cols[bg], fg, bg))
    btn = ((tree.get("components") or {}).get("button") or {})
    for variant in ("primary", "secondary", "ghost"):
        node = btn.get(variant) or {}
        for state in ("hover", "focus"):
            st, rest = node.get(state) or {}, node.get("rest") or {}
            fgv = val(st, "color") or val(rest, "color")
            bgv = val(st, "background") or val(rest, "background")
            if C.valid_hex(fgv) and C.valid_hex(bgv) and state in node and (val(st, "color") or val(st, "background")):
                rows.append(_row(f"{variant.capitalize()} button text, {state}", "button", fgv.upper(), bgv.upper(), f"button.{variant}.{state}.color", f"button.{variant}.{state}.background"))
    sec = btn.get("secondary") or {}
    rest = sec.get("rest") or {}
    if C.valid_hex(val(rest, "color")) and not C.valid_hex(val(rest, "background")) and "background" in cols:
        rows.append(_row("Secondary button text (outlined) on the page", "button", val(rest, "color").upper(), cols["background"], "button.secondary.rest.color", "background"))
    elif C.valid_hex(val(rest, "color")) and C.valid_hex(val(rest, "background")):
        rows.append(_row("Secondary button text on its fill", "button", val(rest, "color").upper(), val(rest, "background").upper(), "button.secondary.rest.color", "button.secondary.rest.background"))
    if C.valid_hex(val(rest, "border_color")) and not C.valid_hex(val(rest, "background")) and "background" in cols:
        rows.append(_row("Secondary button outline on the page", "nontext", val(rest, "border_color").upper(), cols["background"], "button.secondary.rest.border_color", "background"))
    grest = ((btn.get("ghost") or {}).get("rest") or {})
    if C.valid_hex(val(grest, "color")) and not C.valid_hex(val(grest, "background")) and "background" in cols:
        rows.append(_row("Ghost button text on the page", "button", val(grest, "color").upper(), cols["background"], "button.ghost.rest.color", "background"))
    field = ((tree.get("components") or {}).get("field") or {})
    frest = field.get("rest") or {}
    fbg = val(frest, "background") if C.valid_hex(val(frest, "background")) else cols.get("background")
    if fbg:
        fbg = fbg.upper()
        for label, path, use in (("Text in a form field", "rest.color", "body"), ("Placeholder in a form field", "placeholder.color", "body"),
                                 ("Form field edge on the field", "rest.border_color", "nontext"), ("Form field edge, focused", "focus.border_color", "nontext"),
                                 ("Form field edge, error", "error.border_color", "nontext")):
            v = val(field, path)
            if C.valid_hex(v):
                rows.append(_row(label, use, v.upper(), fbg, f"field.{path}", "field.rest.background"))
        if "background" in cols and C.valid_hex(val(frest, "border_color")) and cols["background"] != fbg:
            rows.append(_row("Form field edge on the page", "nontext", val(frest, "border_color").upper(), cols["background"], "field.rest.border_color", "background"))
    return rows


def _row(label, use, fg, bg, fg_name, bg_name) -> dict:
    r = C.contrast(fg, bg)
    if use == "nontext":       # an edge, not text: it passes or fails 3:1, and "large text" does not apply
        g = "AA" if r >= 3 else "fail"
        return {"label": label, "use": use, "fg": fg, "bg": bg, "fg_name": fg_name, "bg_name": bg_name, "ratio": round(r, 2), "grade": g,
                "large": g, "need": 3.0}
    return {"label": label, "use": use, "fg": fg, "bg": bg, "fg_name": fg_name, "bg_name": bg_name, "ratio": round(r, 2), "grade": C.grade(r),
            "large": C.grade(r, large=True), "need": NEED.get(use, 4.5)}


def failures(tree: dict) -> list[dict]:
    """The pairs `growth brand-kit check` insists on: body text, button text and edges (fields, outlines) under their AA level."""
    return [r for r in contrast_table(tree) if r["use"] in NEED and r["ratio"] < r["need"]]


# ---- exports -------------------------------------------------------------------------------------------------------------
def _kebab(name: str) -> str:
    return re.sub(r"(?<!^)(?=[A-Z])", "-", name).lower()


def _num(n) -> str:
    return str(int(n)) if float(n) == int(n) else str(round(float(n), 3))


def tokens_css(tree: dict) -> str:
    m = model(tree)
    L = ["/* Brand tokens. Built by `growth brand-kit build` from brand/brand.json: change brand/brand.overrides.json, not this file. */", ":root {"]
    for r, h in m["colors"].items():
        L.append(f"  --color-{_kebab(r)}: {h};" + (f" /* {_comment(m['usage'][r])} */" if r in m["usage"] else ""))
    for r, steps in m["scales"].items():
        L += [f"  --color-{r}-{s}: {h};" for s, h in steps.items()]
    for role, names in m["families"].items():
        L.append(f"  --font-{role}: {css_stack(names)};")
    for lvl, t in m["scale"].items():
        L.append(f"  --text-{lvl}: {_num(t['size'])}px;")
        L.append(f"  --leading-{lvl}: {_num(t['line_height'])};")
        L.append(f"  --weight-{lvl}: {t['weight']};")
        if t["letter_spacing"]:
            L.append(f"  --tracking-{lvl}: {_num(t['letter_spacing'])}px;")
    L.append(f"  --space-unit: {_num(m['unit'])}px;")
    L += [f"  --space-{i}: {s}px;" for i, s in enumerate(m["steps"], start=1)]
    for k, v in m["radius"].items():
        L.append(f"  --radius-{k}: {_num(v)}px;")
    for k, v in m["shadows"].items():
        L.append(f"  --shadow-{k}: {v};")
    for k, v in m["button"].items():
        if "padding" in k or "color" in k or "background" in k or "radius" in k or "font" in k or "outline" in k or "shadow" in k or "height" in k \
                or "decoration" in k or "border-width" in k:
            L.append(f"  --button-{k}: {_css_val(k, v)};")
    for k, v in m["field"].items():
        L.append(f"  --field-{k}: {_css_val(k, v)};")
    for k, v in m["layout"].items():
        if k == "breakpoints":
            L += [f"  --breakpoint-{i}: {_num(b)}px;" for i, b in enumerate(v, start=1) if isinstance(b, (int, float))]
        else:
            L.append(f"  --layout-{_dash(k)}: {_num(v) + 'px' if isinstance(v, (int, float)) else v};")
    for k, v in m["motion"].items():
        if k != "reduced_motion":
            L.append(f"  --motion-{_dash(k)}: {_num(v) + 'ms' if isinstance(v, (int, float)) else v};")
    for k, v in m["icons"].items():
        if k != "set":
            L.append(f"  --icon-{_dash(k)}: {_num(v) + 'px' if isinstance(v, (int, float)) else v};")
    L.append("}")
    durations = [k for k, v in m["motion"].items() if k.startswith("duration") and isinstance(v, (int, float))]
    if durations:      # the reduced-motion rule, as CSS: nothing moves for a reader who asked for less motion
        L.append("@media (prefers-reduced-motion: reduce) {")
        L.append("  :root {" + " ".join(f"--motion-{_dash(k)}: 0ms;" for k in durations) + "}")
        L.append("}")
    return "\n".join(L) + "\n"


def _dash(k: str) -> str:
    return k.replace("_", "-")


PX_KEYS = ("radius", "outline-width", "outline-offset", "height", "border-width", "ring-width", "min-height")


def _css_val(k: str, v) -> str:
    return _num(v) + "px" if isinstance(v, (int, float)) and any(p in k for p in PX_KEYS) else str(v)


SHADOW = re.compile(r"^(inset\s+)?(rgba?\([^)]*\)|#[0-9a-fA-F]{3,8})\s+(-?[\d.]+)px\s+(-?[\d.]+)px\s+(-?[\d.]+)px(?:\s+(-?[\d.]+)px)?$")


def _shadow_token(v: str):
    m = SHADOW.match(v.strip()) or re.match(r"^(inset\s+)?(-?[\d.]+)px\s+(-?[\d.]+)px\s+(-?[\d.]+)px(?:\s+(-?[\d.]+)px)?\s+(rgba?\([^)]*\)|#[0-9a-fA-F]{3,8})$", v.strip())
    if not m:
        return None
    g = m.groups()
    color, x, y, blur, spread = (g[1], g[2], g[3], g[4], g[5]) if g[1].startswith(("rgb", "#")) else (g[5], g[1], g[2], g[3], g[4])
    if g[0] or color is None:
        return None
    rgb = re.match(r"rgba?\(\s*(\d+)[\s,]+(\d+)[\s,]+(\d+)(?:[\s,/]+([\d.]+))?", color)
    if rgb:
        a = float(rgb.group(4)) if rgb.group(4) else 1.0
        color = C.to_hex([int(rgb.group(i)) for i in (1, 2, 3)]) + (f"{int(round(a * 255)):02X}" if a < 1 else "")
    return {"color": color, "offsetX": f"{_num(x)}px", "offsetY": f"{_num(y)}px", "blur": f"{_num(blur)}px", "spread": f"{_num(spread or 0)}px"}


def _comment(text: str) -> str:
    return str(text).replace("*/", "* /")


def tokens_dtcg(tree: dict) -> str:
    """W3C Design Tokens (DTCG) format: groups of {"$type", "$value", "$description"} tokens."""
    m = model(tree)
    tok = lambda t, v, d="": ({"$type": t, "$value": v, **({"$description": d} if d else {})})  # noqa: E731
    out: dict = {"color": {r: tok("color", h, f"colors.{r}" + (f": {m['usage'][r]}" if r in m["usage"] else "")) for r, h in m["colors"].items()}}
    out["colorScale"] = {r: {str(s): tok("color", h) for s, h in steps.items()} for r, steps in m["scales"].items()}
    out["font"] = {"family": {role: tok("fontFamily", names) for role, names in m["families"].items()}}
    out["typography"] = {}
    for lvl, t in m["scale"].items():
        fam = m["families"].get(t["family"]) or m["families"].get("body") or ["sans-serif"]
        out["typography"][lvl] = tok("typography", {"fontFamily": fam, "fontSize": f"{_num(t['size'])}px", "fontWeight": t["weight"], "lineHeight": t["line_height"],
                                                    "letterSpacing": f"{_num(t['letter_spacing'])}px"})
    out["spacing"] = {"unit": tok("dimension", f"{_num(m['unit'])}px")}
    out["spacing"].update({str(i): tok("dimension", f"{s}px") for i, s in enumerate(m["steps"], start=1)})
    out["radius"] = {k: tok("dimension", f"{_num(v)}px") for k, v in m["radius"].items()}
    sh = {k: _shadow_token(v) for k, v in m["shadows"].items()}
    out["shadow"] = {k: tok("shadow", v) for k, v in sh.items() if v}
    out["button"] = _dtcg_parts(m["button"], tok)
    out["field"] = _dtcg_parts(m["field"], tok)
    lay = {}
    for k, v in m["layout"].items():
        if k == "breakpoints":
            lay["breakpoint"] = {str(b): tok("dimension", f"{_num(b)}px") for b in v if isinstance(b, (int, float))}
        else:
            lay[k] = tok("dimension", f"{_num(v)}px") if isinstance(v, (int, float)) else tok("dimension", v)
    out["layout"] = lay
    mo = {}
    for k, v in m["motion"].items():
        if k == "easing":
            bez = re.match(r"cubic-bezier\(\s*([-\d.]+)\s*,\s*([-\d.]+)\s*,\s*([-\d.]+)\s*,\s*([-\d.]+)\s*\)", str(v))
            mo[k] = tok("cubicBezier", [float(x) for x in bez.groups()]) if bez else tok("cubicBezier", v)
        elif isinstance(v, (int, float)):
            mo[k] = tok("duration", f"{_num(v)}ms")
    if "reduced_motion" in m["motion"] and mo:
        mo["$description"] = m["motion"]["reduced_motion"]
    out["motion"] = mo
    ic = {k: (tok("color", v) if C.valid_hex(v) else tok("dimension", f"{_num(v)}px") if isinstance(v, (int, float)) else None) for k, v in m["icons"].items()}
    out["icon"] = {k: v for k, v in ic.items() if v}
    if m["icons"].get("set"):
        out["icon"]["$description"] = m["icons"]["set"]
    return json.dumps({k: v for k, v in out.items() if v}, indent=2, ensure_ascii=False) + "\n"


def _dtcg_parts(parts: dict, tok) -> dict:
    """{"primary-rest-background": "#..."} -> nested DTCG groups: button.primary.rest.background."""
    out: dict = {}
    for k, v in parts.items():
        bits = k.split("-")
        cut = 2 if bits[0] in ("primary", "secondary", "ghost") else 1
        group, name = bits[:cut], "-".join(bits[cut:])
        cur = out
        for g in group:
            cur = cur.setdefault(g, {})
        if C.valid_hex(v):
            cur[name] = tok("color", v)
        elif isinstance(v, (int, float)) and any(p in name for p in ("radius", "width", "offset", "height")):
            cur[name] = tok("dimension", f"{_num(v)}px")
        elif isinstance(v, (int, float)) and "weight" in name:
            cur[name] = tok("fontWeight", v)
        elif re.fullmatch(r"[\d.]+px", str(v)) and "padding" not in name:
            cur[name] = tok("dimension", v)
        # a value with no DTCG type (padding shorthand, a label position) stays in the CSS and SCSS files only
    return {k: v for k, v in out.items() if v}


def tailwind_preset(tree: dict) -> str:
    m = model(tree)
    colors: dict = {}
    for r, h in m["colors"].items():
        if r in m["scales"] and r != "neutral":
            colors[r] = {"DEFAULT": h, **{str(s): c for s, c in m["scales"][r].items()}}
        else:
            colors[r] = h
    if "primary" in colors and "onPrimary" in m["colors"]:
        colors["primary"]["foreground"] = m["colors"]["onPrimary"]
        colors.pop("onPrimary", None)
    if "neutral" in m["scales"]:
        colors["neutral"] = {str(s): c for s, c in m["scales"]["neutral"].items()}
    theme = {"colors": colors, "fontFamily": {role: names for role, names in m["families"].items()},
             "fontSize": {lvl: [f"{_num(t['size'])}px", {"lineHeight": _num(t["line_height"]), "fontWeight": str(t["weight"]), **({"letterSpacing": f"{_num(t['letter_spacing'])}px"} if t["letter_spacing"] else {})}]
                          for lvl, t in m["scale"].items()},
             "borderRadius": {k: ("9999px" if v >= 999 else f"{_num(v)}px") for k, v in m["radius"].items()},
             "boxShadow": dict(m["shadows"])}
    bps = [b for b in m["layout"].get("breakpoints") or [] if isinstance(b, (int, float))]
    if bps:
        theme["screens"] = {name: f"{_num(b)}px" for name, b in zip(("phone", "tablet", "laptop", "desktop", "wide"), bps)}
    if isinstance(m["layout"].get("max_width"), (int, float)):
        theme["maxWidth"] = {"content": f"{_num(m['layout']['max_width'])}px", **({"text": m["layout"]["text_width"]} if m["layout"].get("text_width") else {})}
    dur = {k.replace("duration_", ""): f"{_num(v)}ms" for k, v in m["motion"].items() if k.startswith("duration_") and isinstance(v, (int, float))}
    if dur:
        theme["transitionDuration"] = dur
    if m["motion"].get("easing"):
        theme["transitionTimingFunction"] = {"brand": m["motion"]["easing"]}
    if m["field"]:
        theme["minHeight"] = {"tap": f"{_num(m['field'].get('rest-min-height', 44))}px"}
    theme = {k: v for k, v in theme.items() if v}
    body = json.dumps({"theme": {"extend": theme}}, indent=2, ensure_ascii=False)
    return ("// Tailwind preset. Built by `growth brand-kit build` from brand/brand.json: change brand/brand.overrides.json, not this file.\n"
            "// Use it:  presets: [require('./brand/exports/tailwind.brand.cjs')]\n"
            f"module.exports = {body};\n")


def tokens_scss(tree: dict) -> str:
    m = model(tree)
    L = ["// Brand tokens. Built by `growth brand-kit build` from brand/brand.json: change brand/brand.overrides.json, not this file."]
    L += [f"$color-{_kebab(r)}: {h};" for r, h in m["colors"].items()]
    for r, steps in m["scales"].items():
        L += [f"$color-{r}-{s}: {h};" for s, h in steps.items()]
    L += [f"$font-{role}: {css_stack(names)};" for role, names in m["families"].items()]
    for lvl, t in m["scale"].items():
        L += [f"$text-{lvl}: {_num(t['size'])}px;", f"$leading-{lvl}: {_num(t['line_height'])};", f"$weight-{lvl}: {t['weight']};"]
    L.append(f"$space-unit: {_num(m['unit'])}px;")
    L += [f"$space-{i}: {s}px;" for i, s in enumerate(m["steps"], start=1)]
    L += [f"$radius-{k}: {_num(v)}px;" for k, v in m["radius"].items()]
    L += [f"$shadow-{k}: {v};" for k, v in m["shadows"].items()]
    L += [f"$button-{k}: {_css_val(k, v)};" for k, v in m["button"].items()]
    L += [f"$field-{k}: {_css_val(k, v)};" for k, v in m["field"].items()]
    for k, v in m["layout"].items():
        if k == "breakpoints":
            L.append("$breakpoints: (" + ", ".join(f'"{n}": {_num(b)}px' for n, b in zip(("phone", "tablet", "laptop", "desktop", "wide"), v) if isinstance(b, (int, float))) + ");")
        else:
            L.append(f"$layout-{_dash(k)}: {_num(v) + 'px' if isinstance(v, (int, float)) else v};")
    L += [f"$motion-{_dash(k)}: {_num(v) + 'ms' if isinstance(v, (int, float)) else v};" for k, v in m["motion"].items() if k != "reduced_motion"]
    L += [f"$icon-{_dash(k)}: {_num(v) + 'px' if isinstance(v, (int, float)) else v};" for k, v in m["icons"].items() if k != "set"]
    L.append("$colors: (" + ", ".join(f'"{r}": {h}' for r, h in m["colors"].items()) + ");")
    return "\n".join(L) + "\n"
