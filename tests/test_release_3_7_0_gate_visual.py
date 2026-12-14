"""3.7.0 (rule 158a): a wrapped inline post-meta line is not a card grid (#81); text past its box and content under the
sticky header, measured at 1366 as well, and for boxes drawn by a fill (#100). Small pages are served from a temp folder
on a free 127.0.0.1 port; skipped when Playwright's chromium cannot launch."""
import functools
import http.server
import socket
import tempfile
import threading
from pathlib import Path
from urllib.request import urlopen

import pytest

from gatelib import CHECKS
from gatelib.core import Ctx, run_check

CSS = "body{margin:0;font:16px/20px sans-serif}p{margin:0}"
META_ITEMS = ["Author name", "Nov 21, 2026", "8 min read", "Updated", "Guide"]


def page(body, head="", css=""):
    return f"<!doctype html><html><head><style>{CSS}{css}</style></head><body>{head}<main>{body}</main></body></html>"


def post(meta_html, css=""):
    return page(f"<section data-fold='hero' style='padding:20px'><h1>Post title</h1>{meta_html}</section>"
                "<section data-fold='b' style='padding:20px'><p>Body words.</p></section>", css=css)


def spans(n):
    return "".join(f"<span>{t}</span>" for t in META_ITEMS[:n])


W = ".post-meta{width:280px}.post-meta>*{width:70px;box-sizing:content-box}"      # three items fit a row, the fourth wraps
PAGES = {}
for n in (4, 5):        # 4 items wrap 3 + 1, 5 items wrap 3 + 2
    # the literal repro of #81: a block paragraph of inline spans and middle dots
    PAGES[f"meta-inline{n}"] = post(f"<p class='post-meta'>{' &middot; '.join(f'<span>{t}</span>' for t in META_ITEMS[:n])}</p>",
                                    css=".post-meta{width:200px}")
    # the same line as a wrapping flex row; the separators are drawn with a left border
    PAGES[f"meta-flex-border{n}"] = post(f"<p class='post-meta'>{spans(n)}</p>",
                                         css=W + ".post-meta{display:flex;flex-wrap:wrap;gap:4px 8px}.post-meta span+span{border-left:1px solid #999;padding-left:8px}")
    PAGES[f"meta-inline-block{n}"] = post(f"<p class='post-meta'>{spans(n)}</p>", css=W + ".post-meta span{display:inline-block;padding:0 4px}")
    PAGES[f"meta-list{n}"] = post("<ul class='post-meta'>" + "".join(f"<li>{t}</li>" for t in META_ITEMS[:n]) + "</ul>",
                                  css=W + ".post-meta{display:flex;flex-wrap:wrap;list-style:none;margin:0;padding:0}.post-meta li+li::before{content:'\\00b7';margin-right:8px}")
    # a grid of plain one-line text cells
    PAGES[f"meta-grid{n}"] = post(f"<p class='post-meta'>{spans(n)}</p>", css=".post-meta{display:grid;grid-template-columns:repeat(3,1fr);width:280px}")
    # real cards in a wrapping row: still fail
    cards = "<div class='cards'>" + "".join(f"<div>Card {i}</div>" for i in range(n)) + "</div>"
    PAGES[f"cards-boxed{n}"] = post(cards, css=".cards{display:flex;flex-wrap:wrap;gap:10px;width:300px}.cards div{width:80px;height:50px;border:1px solid #999;border-radius:6px}")
    PAGES[f"cards-filled{n}"] = post(cards, css=".cards{display:flex;flex-wrap:wrap;gap:10px;width:300px}.cards div{width:80px;height:50px;background:#eef}")


@pytest.fixture(scope="module")
def serve():
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            p.chromium.launch(headless=True).close()
    except Exception as e:  # noqa: BLE001
        pytest.skip(f"chromium cannot launch: {str(e).splitlines()[0][:100]}")
    with tempfile.TemporaryDirectory() as d:
        for k, v in PAGES.items():
            (Path(d) / f"{k}.html").write_text(v)
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
        s.close()
        quiet = type("H", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *a: None})
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(quiet, directory=d))
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            yield f"http://127.0.0.1:{port}"
        finally:
            srv.shutdown()
            srv.server_close()
            t.join(5)


@pytest.fixture(scope="module")
def run(serve):
    def go(name, cid):
        url = f"{serve}/{name}.html"
        c = Ctx(project=Path("/nonexistent"), path=f"/{name}.html", key="x", ptype="post", cfg={}, html=urlopen(url).read().decode(), url=url, status=200)
        run_check(c, CHECKS[cid])
        return c.lines[-1]
    return go


# ---- #81: a wrapped inline meta line is not a card grid ---------------------------------------------------------
@pytest.mark.parametrize("n", [4, 5])
@pytest.mark.parametrize("kind", ["meta-inline", "meta-flex-border", "meta-inline-block", "meta-list", "meta-grid"])
def test_a_wrapped_post_meta_line_is_not_a_card_grid(run, kind, n):
    ln = run(f"{kind}{n}", "layout.card-orphan")
    assert ln.level == "OK", f"{kind}{n}: {ln.text()}"


@pytest.mark.parametrize("n", [4, 5])
@pytest.mark.parametrize("kind", ["cards-boxed", "cards-filled"])
def test_real_cards_in_a_wrapping_row_still_fail(run, kind, n):
    ln = run(f"{kind}{n}", "layout.card-orphan")
    assert ln.level == "FAIL" and ("last row has" in ln.what or "one alone" in ln.what), f"{kind}{n}: {ln.text()}"


# ---- #100 parts 2 and 3: text past its box, content under the sticky bar, a clipped breadcrumb --------------------------
LONGLINE = "A line of text that is much longer than its card"
ONLY1366 = "@media (min-width:1300px) and (max-width:1400px){.c{width:130px!important}}"
PAGES.update({
    # the card is wide enough at 1024, 1440 and 390 and too narrow only at 1366
    "of-1366": page(f"<section><div class='c' style='width:400px;border:2px solid #000;padding:6px'><p style='white-space:nowrap'>{LONGLINE}</p></div></section>", css=ONLY1366),
    # a hero drawing card drawn with a fill and no stroke
    "of-svg-fill": page(f"<section><svg width='300' height='100'><rect x='10' y='10' width='100' height='60' fill='#dde' stroke='none'/>"
                        f"<text x='20' y='45' font-size='14'>{LONGLINE}</text></svg></section>"),
    "of-svg-fill-ok": page("<section><svg width='300' height='100'><rect width='300' height='100' fill='#eef'/><rect x='10' y='10' width='240' height='60' fill='#dde'/>"
                           "<text x='20' y='45' font-size='14'>Short line</text></svg></section>"),
    "of-html-fill": page(f"<section><div style='width:140px;background:#dde;padding:8px'><p style='white-space:nowrap'>{LONGLINE}</p></div></section>"),
    "of-html-fill-ok": page(f"<section><div style='width:140px;background:#dde;padding:8px'><p>{LONGLINE}</p></div><span style='background:#ffd'>A short marked phrase</span></section>"),
    # a bordered card that holds a tinted panel: the text runs past the card's border, so the panel must not decide the box (a hard fail)
    "of-card-panel": page(f"<section><div style='width:200px;border:2px solid #000;padding:8px'><div style='background:#eef;padding:4px'>"
                          f"<p style='white-space:nowrap'>{LONGLINE}</p></div></div></section>"),
    "of-card-panel-ok": page("<section><div style='width:300px;border:2px solid #000;padding:8px'><div style='background:#eef;padding:4px'>"
                             f"<p>{LONGLINE}</p></div></div></section>"),
    # the text fits the bordered card but runs past the tinted panel inside it: still a warning
    "of-card-panel-warn": page(f"<section><div style='width:400px;border:2px solid #000;padding:8px'><div style='width:100px;background:#eef;padding:4px'>"
                               f"<p style='white-space:nowrap'>{LONGLINE}</p></div></div></section>"),
    # a floating bar 12 px from the top, over the first heading
    "hdr-float": page("<section><h1 style='margin:0'>Title under the bar</h1><p>Words.</p></section>",
                      "<header style='position:fixed;top:12px;left:5%;right:5%;height:60px;background:#fff'><a href='/'>Home</a></header>"),
})


def test_text_past_its_card_at_1366_only_fails(run):
    ln = run("of-1366", "layout.text-overflow")
    assert ln.level == "FAIL" and "at 1366" in ln.what and "at 1440" not in ln.what, ln.text()


def test_text_past_a_filled_drawing_card_is_a_warning_and_a_fitting_one_passes(run):
    ln = run("of-svg-fill", "layout.text-overflow")
    assert ln.level == "WARN" and "svg" in ln.what and "fill alone" in ln.what, ln.text()
    assert run("of-svg-fill-ok", "layout.text-overflow").level == "OK"


def test_text_past_a_filled_html_box_is_a_warning_and_a_wrapped_one_passes(run):
    ln = run("of-html-fill", "layout.text-overflow")
    assert ln.level == "WARN" and "html box" in ln.what, ln.text()
    assert run("of-html-fill-ok", "layout.text-overflow").level == "OK"


def test_text_past_a_bordered_card_with_a_tinted_panel_inside_is_a_fail(run):
    ln = run("of-card-panel", "layout.text-overflow")
    assert ln.level == "FAIL" and "html box" in ln.what, ln.text()
    assert run("of-card-panel-ok", "layout.text-overflow").level == "OK"
    warn = run("of-card-panel-warn", "layout.text-overflow")
    assert warn.level == "WARN" and "html box" in warn.what, warn.text()


def test_content_under_a_floating_bar_a_little_below_the_top_fails(run):
    ln = run("hdr-float", "layout.under-header")
    assert ln.level == "FAIL" and "under the sticky header" in ln.what, ln.text()
