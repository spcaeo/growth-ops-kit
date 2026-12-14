"""The design-system sections of the guidelines (#114): the dark band, forms, layout, motion and icons, for the page
(html_*) and the text (md_lines). Pure functions: the same brand.json gives the same bytes."""
from __future__ import annotations

import html

from .store import is_leaf, val

ICON = ('<svg viewBox="0 0 24 24" width="{s}" height="{s}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="round" '
        'stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>')


def e(x) -> str:
    return html.escape(str(x), quote=True)


def _badge(node) -> str:
    s = node.get("source", "") if isinstance(node, dict) else ""
    return f'<span class="badge {e(s)}">{e(s)}</span>' if s else ""


def _rows(tree, group: str, labels: dict) -> str:
    out = []
    for k, label in labels.items():
        n = (tree.get(group) or {}).get(k)
        if is_leaf(n):
            v = n["value"]
            shown = ", ".join(f"{x}px" if isinstance(x, (int, float)) else str(x) for x in v) if isinstance(v, list) else v
            out.append(f"<tr><th>{e(label)}</th><td class=\"mono\">{e(shown)}</td><td>{_badge(n)}</td><td>{e(n.get('evidence', ''))}</td></tr>")
    return "<table>" + "".join(out) + "</table>" if out else ""


def html_usage(tree, role: str) -> str:
    n = (tree.get("usage") or {}).get(role)
    return f'<dd style="font-family:inherit;color:var(--fg)"><strong>Use:</strong> {e(n["value"])}{_badge(n)}</dd>' if is_leaf(n) and n["value"] else ""


def html_dark(tree, btn_style) -> str:
    dark, on = val(tree, "colors.dark"), val(tree, "colors.onDark")
    if not dark or not on:
        return ""
    label = val(tree, "components.button.primary.text") or "Book a call"
    return (f'<h3>On the dark band</h3><div style="background:{e(dark)};color:{e(on)};border-radius:10px;padding:24px;display:flex;gap:18px;flex-wrap:wrap;align-items:center">'
            f'<span>Text on the dark band ({e(on)} on {e(dark)})</span><span style="display:inline-block;{btn_style(tree, "primary", "rest")}">{e(label)}</span></div>')


def _field_style(tree, state: str) -> str:
    f = ((tree.get("components") or {}).get("field") or {})
    rest, st = f.get("rest") or {}, f.get(state) or {}
    g = lambda k: val(st, k) if val(st, k) not in (None, "") else val(rest, k)  # noqa: E731
    parts = [f"background:{g('background') or '#fff'}", f"color:{g('color') or 'inherit'}",
             f"border:{g('border_width') or 1}px solid {g('border_color') or '#888'}", f"border-radius:{g('radius') if g('radius') is not None else 8}px",
             f"min-height:{g('min_height') or 44}px", f"padding:{g('padding') or '10px 12px'}", f"font:{g('font_size') or '16px'}/1.3 var(--bk-body)",
             "width:100%;max-width:280px;box-sizing:border-box;display:flex;align-items:center"]
    if state in ("focus", "error") and val(st, "ring_color"):
        parts.append(f"box-shadow:0 0 0 {val(st, 'ring_width') or 2}px {val(st, 'ring_color')}")
    return ";".join(parts)


def html_forms(tree) -> str:
    f = ((tree.get("components") or {}).get("field") or {})
    if not f:
        return ""
    rest = f.get("rest") or {}
    lab = val(rest, "label_color") or "inherit"
    cells = []
    for state, label, text in (("rest", "rest", "Typed text"), ("placeholder", "placeholder", "Example of what to type"),
                               ("focus", "focus", "Typed text"), ("error", "error", "Typed text")):
        style = _field_style(tree, state)
        if state == "placeholder":
            style += f";color:{val(f.get('placeholder') or {}, 'color') or 'inherit'}"
        msg = (f'<span style="display:block;margin-top:6px;font-size:13px;color:{e(val(f.get("error") or {}, "message_color") or "#B91C1C")}">'
               "Say what is wrong and how to fix it.</span>") if state == "error" else ""
        cells.append(f'<div><small>{label}</small><span style="display:block;font-size:14px;font-weight:600;margin-bottom:6px;color:{e(lab)}">Field label</span>'
                     f'<span style="{e(style)}">{e(text)}</span>{msg}</div>')
    specs = []
    for state in ("rest", "placeholder", "focus", "error"):
        bits = [f"{k.replace('_', ' ')} {v['value']}" for k, v in sorted((f.get(state) or {}).items()) if is_leaf(v) and v["value"] not in (None, "")]
        if bits:
            specs.append(f"<li><strong>{state}</strong>: {e('; '.join(bits))}</li>")
    where = val(rest, "label_position") or "above"
    return (f'<section id="forms"><h2>Forms</h2><p class="lead">The label sits {e(where)} the field; a placeholder is an example, never the label. '
            f'A field is at least {e(val(rest, "min_height") or 44)}px high, and its edge passes 3:1 against the page.</p>'
            f'<div class="states">{"".join(cells)}</div><ul class="words">{"".join(specs)}</ul></section>')


def html_layout(tree) -> str:
    t = _rows(tree, "layout", {"max_width": "Content max width (px)", "text_width": "Text max width", "side_margin": "Side margin on a phone (px)",
                               "breakpoints": "Breakpoints"})
    return f'<section id="layout"><h2>Layout</h2><p class="lead">The page is designed at the widths it is checked at.</p>{t}</section>' if t else ""


def html_motion(tree) -> str:
    t = _rows(tree, "motion", {"duration_fast": "Fast (ms)", "duration_base": "Base (ms)", "duration_slow": "Slow (ms)", "easing": "Easing"})
    rule = (tree.get("motion") or {}).get("reduced_motion")
    note = f'<p><strong>Reduced motion:</strong> {e(rule["value"])}{_badge(rule)}</p>' if is_leaf(rule) else ""
    return f'<section id="motion"><h2>Motion</h2><p class="lead">Short and calm: motion explains a change, it never decorates.</p>{t}{note}</section>' if t else ""


def html_icons(tree) -> str:
    ic = tree.get("icons") or {}
    if not ic:
        return ""
    size = int(val(tree, "icons.grid") or 24)
    w = val(tree, "icons.stroke_width") or 1.5
    samples = "".join(f'<span class="box">{ICON.format(s=size, c=e(val(tree, f"icons.{k}") or "currentColor"), w=e(w))}<br><span class="mono">{k}</span></span>'
                      for k in ("color", "accent") if val(tree, f"icons.{k}"))
    t = _rows(tree, "icons", {"set": "Set", "stroke_width": "Stroke width (px)", "grid": "Grid (px)", "color": "Colour", "accent": "Accent colour"})
    return f'<section id="icons"><h2>Icons</h2><p class="lead">One set, one stroke width, one grid.</p><div>{samples}</div>{t}</section>'


def md_lines(tree) -> list[str]:
    """The same sections, in words."""
    L = []
    f = ((tree.get("components") or {}).get("field") or {})
    if f:
        L += ["", "## Forms", ""]
        for state in ("rest", "placeholder", "focus", "error"):
            bits = [f"{k.replace('_', ' ')} {v['value']}" for k, v in sorted((f.get(state) or {}).items()) if is_leaf(v) and v["value"] not in (None, "")]
            if bits:
                L.append(f"- **{state}**: " + "; ".join(bits))
    for group, title in (("layout", "Layout"), ("motion", "Motion"), ("icons", "Icons")):
        g = tree.get(group) or {}
        rows = [(k, n) for k, n in sorted(g.items()) if is_leaf(n)]
        if rows:
            L += ["", f"## {title}", ""]
            for k, n in rows:
                v = n["value"]
                L.append(f"- {k.replace('_', ' ')}: " + (", ".join(str(x) for x in v) if isinstance(v, list) else str(v)) + f" ({n.get('source', '')})")
    u = tree.get("usage") or {}
    rules = [(k, n) for k, n in sorted(u.items()) if is_leaf(n) and n["value"]]
    if rules:
        L += ["", "## Colour usage rules", ""]
        L += [f"- **{k}**: {n['value']} ({n.get('source', '')})" for k, n in rules]
    return L
