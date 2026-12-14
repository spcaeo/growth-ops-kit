"""Calls to action: one booking path, one label with a reason, one colour, sticky bar, exit offer, hints,
call dialog, events, dialog backdrop, footer call row (rules 32, 32a, 32b, 35, 35b, 36a, 132-134, 140)."""
from __future__ import annotations

import re

from techseo.dom import find_all

from . import domx
from .core import Skip, check, short  # noqa: F401  (the Next.js adapter star-imports this module)

RAW_BOOKING = r"calendly\.com|zoom\.us/|cal\.com/|hubspot\.com/meetings|neetocal\.com"   # well-known booking hosts; growth.json booking_hosts adds more
BARE_LABELS = r"(book (an? )?(intro |free |discovery )?(call|demo)|book now|book a time|get started|schedule (a )?(call|demo))"
# What a reason line beside a booking button talks about (growth.json cta.reason_words replaces it).
REASON_WORDS = r"(?i)\b(call|minutes?|zoom|pric\w*|cost\w*|quotes?|visit|estimate|appointment)\b"
EVENTS = []                                          # growth.json cta.events: the dataLayer events the CTA components push


def cta(ctx):
    """growth.json "cta": label, path, reason_words, events, color ... (all optional)."""
    return ctx.cfg.get("cta") or {}


def reason_words(ctx):
    return r"(?i)\b(" + cta(ctx)["reason_words"] + r")\b" if cta(ctx).get("reason_words") else REASON_WORDS


def dialog_class(ctx):
    """The call dialog's class: growth.json features.call_dialog.class, else the one learned into design.json, else the
    kit's 'call-dialog'."""
    from .design import feature_names
    return feature_names(ctx, "call_dialog").get("class") or "call-dialog"


def primaries(ctx, root, include_header=True):
    out = []
    for a in domx.booking_links(ctx, root):
        if not domx.is_primary(a) or domx.in_call_dialog(a, dialog_class(ctx)):
            continue
        if not include_header and any(x.tag in ("header", "nav") or domx.has_cls(x, r"site-header") for x in a.ancestors()):
            continue
        out.append(a)
    return out


def block_text(cur):
    """The text in a block that is not inside a link or a button (what a reason line is made of)."""
    parts = []
    for n in cur.iter():
        if n.tag in ("p", "span", "li", "small", "div") and not any(x.tag in ("a", "button") for x in [n, *n.ancestors()]):
            own = " ".join(c for c in n.children if isinstance(c, str)).strip()
            if own:
                parts.append(own)
    return " ".join(parts)


def reason_for(a, words=REASON_WORDS):
    """The reason line beside a booking button: text in its block (3 levels up) that is not a link or a button."""
    cur = a
    for _ in range(3):
        cur = cur.parent
        if cur is None:
            break
        txt = block_text(cur)
        if len(txt.split()) >= 8 and re.search(words, txt):
            return txt
    return ""


def conversion_page(ctx) -> bool:
    """Is this page the conversion page (growth.json conversion_path, or cta.contact_path)?"""
    here = (ctx.path or "").split("?")[0].split("#")[0].rstrip("/")
    return bool(here) and here in ctx.booking_paths()


def main_form_submit(root):
    """The conversion page's main <form> (the body form with a submit button and most fields) and its submit button, or (None, None)."""
    best = None
    for f in find_all(root, "form"):
        if domx.in_chrome(f) or (f.get("role") or "").lower() == "search":
            continue
        subs = [b for b in f.iter() if (b.tag == "button" and (b.get("type") or "submit").lower() == "submit")
                or (b.tag == "input" and (b.get("type") or "").lower() in ("submit", "image"))]
        if not subs:
            continue
        fields = len([x for x in f.iter() if x.tag in ("input", "select", "textarea") and (x.get("type") or "").lower() not in ("hidden", "submit")])
        if best is None or fields > best[0]:
            best = (fields, f, subs[-1])
    return (best[1], best[2]) if best else (None, None)


def reason_for_form(form, submit, words=REASON_WORDS):
    """The reason line of a form's submit: the text before the submit inside the form or around it (reason_for), or the
    text after the form (its next siblings, then its parent's next siblings)."""
    txt = reason_for(submit, words)
    if txt:
        return txt
    cur = form
    for _ in range(2):
        if cur is None or cur.parent is None:
            break
        sibs = cur.parent.children
        after = [x for x in sibs[sibs.index(cur) + 1:][:3] if not isinstance(x, str) and x.tag not in ("form", "script", "style")]
        t = " ".join(block_text(x) for x in after)
        if len(t.split()) >= 8 and re.search(words, t):
            return t
        cur = cur.parent
    return ""


def raw_booking(ctx):
    """The well-known booking hosts plus the project's own (growth.json booking_hosts)."""
    extra = [re.escape(h) for h in ctx.cfg.get("booking_hosts") or []]
    return "|".join([RAW_BOOKING] + extra)


def booking_allowed(ctx):
    """(allowed [(match, why)], problems): growth.json booking_allowed, the site's OWN booking links that it uses on
    purpose (for example inside its booking dialog). Every entry needs a match and a reason in words."""
    allowed, probs = [], []
    for e in ctx.cfg.get("booking_allowed") or []:
        match = (e.get("match") or "").strip() if isinstance(e, dict) else ""
        why = (e.get("why") or "").strip() if isinstance(e, dict) else ""
        if not match or len(why) < 10:
            probs.append(f"growth.json booking_allowed entry {e!r} needs a 'match' and a 'why' (the reason, in words)")
        else:
            allowed.append((match, why))
    return allowed, probs


@check("cta.one-path", "32", what="every call to action goes to the one booking path; no raw booking link", needs="live")
def one_path(ctx):
    root = ctx.root()
    allowed, probs = booking_allowed(ctx)
    excused = {}
    for a in find_all(root, "a"):
        href = a.get("href")
        if not re.search(raw_booking(ctx), href):
            continue
        hit = next((m for m, _ in allowed if m in href), None)
        if hit:
            excused[hit] = excused.get(hit, 0) + 1
        else:
            probs.append(f"raw booking link {href[:60]}")
    if not domx.booking_links(ctx, root):
        probs.append("no link to the booking path at all")
    fix = (f"link to {ctx.cfg.get('conversion_path', 'the booking path')} through the site's shared booking button, never a "
           "pasted booking URL (rule 32)")
    if probs or not excused:
        ctx.verdict(probs, f"{len(domx.booking_links(ctx, root))} booking links, all through {sorted(ctx.booking_paths())}", fix)
        return
    why = dict(allowed)
    ctx.warn("allowed exception: " + "; ".join(f"{n} link(s) to {m} (why: {why[m]})" for m, n in excused.items())
             + f"; every other call to action goes through {sorted(ctx.booking_paths())}",
             "allowed by growth.json booking_allowed; remove the entry to make these links FAIL again")


@check("cta.label-same", "32a", types=("money", "hub", "core"), what="every primary booking button has the same label (growth.json cta.label when set)", needs="live")
def label_same(ctx):
    from .c_layout import is_legal
    if is_legal(ctx):
        raise Skip("legal page: a quiet contact link only, no booking button (rule 49; growth.json layout.legal_paths)")
    if conversion_page(ctx):
        raise Skip("the conversion page: its form is the action (rule 38), there is no booking button to label")
    root = ctx.root()
    labels = {}
    # growth.json cta.header_label {label, why}: the site header's own short label, an owner-approved exception (it fits
    # beside the logo and menu); only header buttons with exactly that label are left out
    hl = cta(ctx).get("header_label") or {}
    hl_ok = isinstance(hl, dict) and hl.get("label") and len(str(hl.get("why") or "")) >= 10
    for a in primaries(ctx, root):
        in_head = any(x.tag in ("header", "nav") or domx.has_cls(x, r"site-header") for x in a.ancestors())
        if hl_ok and in_head and domx.label(a).strip().rstrip("→↗ ").strip().lower() == str(hl["label"]).strip().lower():
            continue
        labels.setdefault(domx.label(a), []).append(a.get("href").split("cta=")[-1][:40])
    want = cta(ctx).get("label")
    if not labels:
        ctx.fail("no primary booking button found", "add the page's booking button (the shared button component) (rules 32, 32a)")
    elif len(labels) > 1:
        ctx.fail("primary buttons use " + str(len(labels)) + " labels: " + "; ".join(f"'{k}' ({', '.join(v)})" for k, v in labels.items()),
                 "use one benefit-led label on every primary booking button" + (f": '{want}'" if want else "") + " (rule 32a)")
    elif want and next(iter(labels)).strip().rstrip("→↗ ").strip().lower() != want.strip().lower():
        ctx.fail(f"the primary buttons say '{next(iter(labels))}', not the site's one label '{want}'",
                 f"use '{want}' (growth.json cta.label) on every primary booking button (rule 32a)")
    else:
        ctx.ok(f"one label on {sum(len(v) for v in labels.values())} primary buttons: '{next(iter(labels))}'")


@check("cta.reason-line", "32a", types=("money", "hub", "core"), what="every primary booking button has a reason line in its block", needs="live")
def reason_line(ctx):
    from .c_layout import is_legal
    if is_legal(ctx):
        raise Skip("legal page: a quiet contact link only, no booking button (rule 49; growth.json layout.legal_paths)")
    root = ctx.root()
    btns = primaries(ctx, root, include_header=False)
    form, submit = main_form_submit(root) if conversion_page(ctx) else (None, None)   # on the booking page its form is the primary action
    if not btns and form is None:
        ctx.fail("no primary booking button in the page body", "add the page's booking button with its reason line (rule 32a)")
        return
    probs = [f"'{domx.label(a)}' ({a.get('href').split('cta=')[-1][:40]})" for a in btns if not reason_for(a, reason_words(ctx))]
    if form is not None and not reason_for_form(form, submit, reason_words(ctx)):
        probs.append(f"the booking form's submit '{domx.text(submit) or submit.get('value') or 'Submit'}'")
    n = len(btns) + (form is not None)
    ctx.verdict(probs, f"all {n} body booking buttons have a reason line beside them",
                "add one line beside the button from what the visit or call offers: what the reader gets, how long it takes, what it costs (rule 32a)")


@check("cta.no-bare-book", "32a", what="no booking link says only 'Book a call', 'Book now' or 'Get started'", needs="live")
def no_bare(ctx):
    root = ctx.root()
    probs = []
    for a in domx.booking_links(ctx, root):
        lab = domx.label(a).strip().rstrip("→↗ ").strip()
        own = (cta(ctx).get("label") or "").strip().lower()
        if own and lab.lower() == own and reason_for(a, reason_words(ctx)):
            continue                               # the site's own label, with its reason line beside it (rule 32a)
        if re.fullmatch(r"(?i)" + BARE_LABELS + r"[.!]?", lab):
            where = "footer" if any(domx.has_cls(x, r"site-footer") or x.tag == "footer" for x in a.ancestors()) else "page"
            probs.append(f"'{lab}' in the {where}")
    ctx.verdict(probs, "no bare booking label", f"say what the reader gets, e.g. '{cta(ctx).get('label') or 'Get my quote'}' (rule 32a)")


CONTROL_EXCLUDE = r"(nav-|faq|sticky|exit-offer|call-dialog|site-)"


def controls(root):
    m = domx.main(root)
    out = []
    for n in m.iter():
        if domx.in_chrome(n) or any(x.tag == "details" for x in n.ancestors()):
            continue
        is_ctl = (n.tag == "input" and n.get("type") not in ("hidden", "submit")) or n.tag in ("select", "textarea") \
            or n.get("role") in ("slider", "switch", "tab", "radio") \
            or (n.tag == "button" and (n.get("aria-pressed") or re.search(r"(?i)copy|approve", n.get("class") + " " + n.get("aria-label") + " " + domx.text(n))))
        if is_ctl and not domx.has_cls(n, CONTROL_EXCLUDE + r".*"):
            out.append(n)
    return out


@check("hints.present", "36a", types=("money", "hub"), what="every block of interactive controls has a hint marker (aria-hidden)", needs="live")
def hints(ctx):
    ctx.feature("hints")
    root = ctx.root()
    ctls = controls(root)
    if not ctls:
        ctx.fail("no interactive control found on the page", "a money page has its own interactive element (book/02-owner-rules.md 'Money pages are unique')")
        return
    groups = {}
    for c in ctls:
        sec = domx.up(c, lambda x: x.tag == "section") or domx.main(root)
        groups.setdefault(id(sec), (sec, []))[1].append(c)
    probs = []
    for sec, cs in groups.values():
        marks = [n for n in sec.iter() if domx.has_cls(n, r"(.*-)?hint") or n.get("data-hint")]
        if not marks:
            name = sec.get("aria-labelledby") or sec.get("id") or sec.get("data-fold") or " ".join(domx.classes(sec)[:2])
            probs.append(f"{len(cs)} control(s) in '{name}' without a hint")
        elif not all(m.get("aria-hidden") == "true" for m in marks if domx.has_cls(m, r"(.*-)?hint")):
            probs.append(f"a hint in '{sec.get('id') or domx.classes(sec)[:1]}' is not aria-hidden")
    ctx.verdict(probs, f"{len(groups)} control block(s), each with an aria-hidden hint",
                "add the shared <Hint> (2-4 words, CTA colour, aria-hidden) beside each control block (rule 36a)")


@check("dialog.call", "132", types=("money", "hub", "core"), what="the shared call dialog: its links, its points, its length line, its named host (growth.json features.call_dialog)", needs="live")
def call_dialog(ctx):
    f = ctx.feature("call_dialog")
    root = ctx.root()
    cls = f.get("class", "call-dialog")
    d = [x for x in find_all(root, "dialog") if domx.has_cls(x, cls)]
    import paths
    off = f.get("not_on", [ctx.cfg.get("conversion_path", ""), (ctx.cfg.get("cta") or {}).get("contact_path", "")])
    if paths.normalize(ctx.need_path()) in {paths.normalize(x) for x in off if x}:      # "/x/" and "/x" are one page (2.4.2)
        ctx.verdict(["call dialog present"] if d else [], "no call dialog on this page (correct)", "remove it here (rule 132)")
        return
    if not d:
        ctx.fail(f"no shared call dialog (dialog.{cls})", "render the call dialog with the page's reason line (rule 132)")
        return
    d, probs = d[0], []
    t = domx.text(d)
    links = {domx.label(a): ctx.internal_path(a.get("href")) for a in find_all(d, "a")}
    pick, msg = f.get("pick_label"), f.get("message_label")
    if pick and (links.get(pick) or "").rstrip("/") != ctx.cfg.get("conversion_path", ""):
        probs.append(f"no '{pick}' link to {ctx.cfg.get('conversion_path')}")
    if msg and (links.get(msg) or "").rstrip("/") != (ctx.cfg.get("cta") or {}).get("contact_path", ""):
        probs.append(f"no '{msg}' link to {(ctx.cfg.get('cta') or {}).get('contact_path')}")
    if f.get("points") and len([li for li in find_all(d, "li")]) != int(f["points"]):
        probs.append(f"{len(find_all(d, 'li'))} points ({f['points']} required)")
    for rx in f.get("must_say", []):
        if not re.search(rx, t, re.I):
            probs.append(f"missing text matching '{rx}'")
    # only the dialog's own pictures count (a staff photo elsewhere on the page is not the dialog's host)
    host = ctx.cfg.get("call_host", "")
    if f.get("host_check"):
        for img in find_all(d, "img"):
            alt = img.get("alt") or ""
            if re.search(f["host_check"], alt + (img.get("src") or ""), re.I) and (not host or host.lower() not in alt.lower()):
                probs.append(f"shows a person who is not the named host ({alt or img.get('src')}); host: {host or 'not named'}")
    ctx.verdict(probs, "call dialog complete", "fix the call dialog as listed (rule 132)")


@check("footer.call-row", "140", what="the footer has a call row (button + reason line), the topic links and Back to top (growth.json features.footer_call_row)", needs="live")
def footer(ctx):
    ctx.feature("footer_call_row")
    root = ctx.root()
    f = next((n for n in root.iter() if n.tag == "footer" or domx.has_cls(n, r"site-footer")), None)
    if f is None:
        ctx.fail("no footer", "render the shared footer (rule 51)")
        return
    probs = []
    bk = domx.booking_links(ctx, f)
    # a button-styled link counts, primary or secondary: next to the closing act fold the footer's button is secondary,
    # so the screen keeps one primary (cta.one-per-view, rule 158a) (2.4.1)
    btns = [a for a in bk if domx.is_primary(a) or domx.has_cls(a, r"(.*[-_])?(btn|button)([-_].*)?")]
    if not btns:
        probs.append(f"no booking button in the footer (only {len(bk)} text link(s))")
    elif not any(reason_for(a, reason_words(ctx)) for a in btns):
        probs.append("the footer booking button has no reason line")
    if not any(re.search(r"(?i)back to top", domx.text(a)) for a in find_all(f, "a")):
        probs.append("no 'Back to top' link")
    import paths
    hrefs = {paths.normalize(h) for h in (ctx.internal_path(a.get("href")) for a in find_all(f, "a")) if h}   # "/x/" and "/x" are one page (2.4.1)
    miss = [s for s in ctx.cfg.get("silos", {}) if paths.normalize("/" + s) not in hrefs]
    if miss:
        probs.append(f"topic links missing: {', '.join(miss)}")
    ctx.verdict(probs, "footer call row, topic links and Back to top present", "fix the shared footer as listed (rule 140)")


def not_on(ctx, f):
    return f.get("not_on", [p for p in (ctx.cfg.get("conversion_path"), (ctx.cfg.get("cta") or {}).get("contact_path")) if p])


def page_css(ctx):
    """The CSS the page uses: on Next.js the site's CSS files; on any other stack the served page's inline <style>
    blocks plus its linked stylesheets, read from the same local server (2.3.0)."""
    if ctx.stack() == "nextjs":
        return ctx.css_text()
    if "served_css" in ctx.cache:
        return ctx.cache["served_css"]
    import urllib.request
    from urllib.parse import urljoin
    html = ctx.need_html()
    parts = re.findall(r"<style\b[^>]*>(.*?)</style>", html, re.S | re.I)
    for tag in re.findall(r"<link\b[^>]*>", html, re.I):
        if re.search(r"rel=[\"']?stylesheet", tag, re.I):
            m = re.search(r"href=[\"']([^\"']+)", tag)
            if m and ctx.url:
                try:
                    with urllib.request.urlopen(urljoin(ctx.url, m.group(1)), timeout=5) as r:
                        parts.append(r.read().decode("utf-8", "replace"))
                except Exception:
                    pass
    ctx.cache["served_css"] = "\n".join(parts)
    return ctx.cache["served_css"]


# ---- sticky call bar (35) and exit offer (35b): read from the served page on every stack (2.3.0; were Next.js only) ----
@check("sticky.present", "35", types=("money",), what="sticky call bar: shared component, replaces the header, close x, progress line, text <= 70, button <= 30", needs="live")
def sticky(ctx):
    f = ctx.feature("sticky_cta")
    comp, src_file = f.get("component", "StickyCta"), f.get("source", "components/sticky-cta.tsx")
    max_text, max_btn = int(f.get("max_text", 70)), int(f.get("max_button", 30))
    # a site names its own parts: features.sticky_cta {class, text_class, header_class, state_attr}
    f = f if isinstance(f, dict) else {}
    bar_cls = re.escape(f.get("class") or "sticky-cta")
    text_cls = re.escape(f.get("text_class") or "sticky-cta-text")
    head_cls = re.escape(f.get("header_class") or "site-header")
    state = re.escape(f.get("state_attr") or "data-sticky-cta")
    root = ctx.root()
    bars = [n for n in root.iter() if domx.has_cls(n, bar_cls)]
    if ctx.need_path() in not_on(ctx, f):
        ctx.verdict([f"{len(bars)} sticky bar(s) on {ctx.path}"] if bars else [], "no sticky bar on this page (correct)",
                    "remove the sticky bar from this page (rule 35)")
        return
    if not bars:
        ctx.fail(f"no sticky call bar (.{f.get('class') or 'sticky-cta'}) in the page", f"render the shared <{comp}> on the page (rule 35)")
        return
    bar = bars[0]
    probs = []
    btn = [a for a in domx.booking_links(ctx, bar)]
    if not btn:
        probs.append("no booking button in the bar")
    if not any(b.get("aria-label") and re.search(r"(?i)dismiss|close|hide", b.get("aria-label")) for b in find_all(bar, "button")):
        probs.append("no close x with an aria-label")
    if not any(domx.has_cls(n, r".*progress.*") for n in bar.iter()):
        probs.append("no reading-progress line")
    txt = next((n for n in bar.iter() if domx.has_cls(n, text_cls)), None)
    line = domx.label(txt) if txt is not None else ""
    if not line:
        probs.append("no bar text")
    elif len(line) > max_text:
        probs.append(f"bar text is {len(line)} chars (max {max_text}): '{short(line, 60)}'")
    if btn and len(domx.label(btn[0])) > max_btn:
        probs.append(f"button label is {len(domx.label(btn[0]))} chars (max {max_btn})")
    css = page_css(ctx)
    if not re.search(r"\[" + state + r"\][^{]*\." + head_cls + r"[^{]*\{[^}]*(display\s*:\s*none|visibility\s*:\s*hidden|transform)", css):
        probs.append(f"no CSS rule hides .{f.get('header_class') or 'site-header'} under [{f.get('state_attr') or 'data-sticky-cta'}] "
                     "(the bar must replace the header)")
    if ctx.stack() == "nextjs":                      # the code-level part: only where the kit can read the page's component tree
        src = "\n".join(ctx.tree_sources().values())
        sticky_src = ctx.need_repo() / src_file
        if f"<{comp}" not in src or not sticky_src.exists() or "data-sticky-cta" not in sticky_src.read_text():
            probs.append(f"the page does not render the shared {comp} that sets data-sticky-cta")
    ctx.verdict(probs, f"sticky bar ok: '{short(line, 50)}' ({len(line)} chars)",
                f"fix the sticky bar as listed: text from the page's offer, at most {max_text} chars; button at most {max_btn} (rule 35)")


@check("exit.present", "35b", types=("money",), what="exit offer: the shared dialog, close x, the same booking button with its reason", needs="live")
def exit_offer(ctx):
    """Read from the served page on any stack; on Next.js the page's source must also use the shared component.
    growth.json features.exit_offer.class names a site's own dialog class (default 'exit-offer')."""
    f = ctx.feature("exit_offer")
    f = f if isinstance(f, dict) else {}
    comp = f.get("component", "ExitOffer")
    cls = re.escape(f.get("class") or "exit-offer")
    root = ctx.root()
    dl = [d for d in find_all(root, "dialog") if domx.has_cls(d, cls + r"|" + cls + r"[-_].*") and not domx.has_cls(d, r"call-dialog")]
    if ctx.need_path() in not_on(ctx, f):
        ctx.verdict(["exit offer present"] if dl else [], "no exit offer on this page (correct)", "remove it (rule 35b)")
        return
    if not dl:
        ctx.fail("no exit offer dialog (dialog.exit-offer) in the page", f"render the page's exit offer through the shared {comp} (rule 35b)")
        return
    d = dl[0]
    probs = []
    if not any(re.search(r"(?i)close|dismiss", b.get("aria-label")) for b in find_all(d, "button")):
        probs.append("no close x with an aria-label")
    bk = [a for a in domx.booking_links(ctx, d) if domx.is_primary(a)]
    if not bk:
        probs.append("no booking button in the offer")
    pl = {domx.label(a) for a in primaries(ctx, root) if not any(x is d for x in a.ancestors())}
    if bk and pl and domx.label(bk[0]) not in pl:
        probs.append(f"offer button '{domx.label(bk[0])}' differs from the page's '{next(iter(pl))}'")
    if bk and not reason_for(bk[0], reason_words(ctx)) and not re.search(reason_words(ctx), domx.text(d)):
        probs.append("no reason line in the offer")
    if ctx.stack() == "nextjs":
        src = "\n".join(ctx.tree_sources().values())
        if comp not in src:
            probs.append(f"the page does not use the shared {comp} component")
    ctx.verdict(probs, "exit offer present with close, booking button and reason line",
                "fix the exit offer as listed (rule 35b)")
