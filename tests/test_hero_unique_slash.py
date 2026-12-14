"""#102: hero.unique never passes with 0 siblings compared. A trailing-slash site whose preview answers 404 for /x (growth.json has no
trailing_slash key) is read through the other slash form; when no sibling can be read at all the check is a BLOCKED-SKIP."""
import http.server
import json
import socket
import tempfile
import threading
from pathlib import Path
from urllib.request import urlopen

import pytest

from gatelib import CHECKS
from gatelib.core import Ctx, run_check

FRAME = ('<section class="hero"><div class="hero__text"><h1>{t}</h1><p>{t} lead line.</p></div>'
         '<figure class="draw"><svg><path d="{d}"/><rect width="9" height="9"/></svg></figure></section>')
OTHER = ('<section class="intro"><h1>{t}</h1><div class="tool"><input type="range"><output>4</output></div>'
         '<ol class="steps"><li>a</li><li>b</li></ol></section>')
D1 = "M0 0 L10 10 L20 0 L30 10 L40 0 L50 10 L60 0 L70 10"


def page(sec):
    return f"<html><body><main>{sec}<section><h2>More</h2></section></main></body></html>"


PAGES = {"/c/a/": page(FRAME.format(t="A", d=D1)), "/c/b/": page(FRAME.format(t="B", d=D1)), "/c/x/": page(OTHER.format(t="X"))}


class StrictSlash(http.server.BaseHTTPRequestHandler):
    """A static host that serves /c/a/ and answers 404 for /c/a (no redirect), like the preview in the issue."""
    pages = PAGES

    def do_GET(self):
        body = self.pages.get(self.path)
        self.send_response(200 if body else 404)
        self.end_headers()
        self.wfile.write((body or "not found").encode())

    def log_message(self, *a):
        pass


@pytest.fixture
def server():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), StrictSlash)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        srv.shutdown()
        srv.server_close()
        t.join(5)


def project(tmp_path, inv_paths):
    (tmp_path / "inventory").mkdir()
    (tmp_path / "inventory" / "inventory.json").write_text(json.dumps({"pages": [{"path": p} for p in inv_paths]}))
    return tmp_path


def line(base, proj, name, cfg=None):
    url = f"{base}{name}"
    c = Ctx(project=proj, path=name, key="x", ptype="post", cfg=cfg or {}, html=urlopen(url).read().decode(), url=url, status=200)
    run_check(c, CHECKS["hero.unique"])
    return c.lines[-1]


def test_a_slash_site_with_no_trailing_slash_key_still_compares_its_siblings(server, tmp_path):
    ln = line(server, project(tmp_path, list(PAGES)), "/c/a/")                # inventory spells /c/b/ with the slash
    assert ln.level == "FAIL" and "same hero design as /c/b" in ln.what


def test_the_other_slash_form_is_tried_after_a_404(server, tmp_path):
    ln = line(server, project(tmp_path, ["/c/a", "/c/b", "/c/x"]), "/c/a/", {"trailing_slash": False})     # a wrong setting and a wrong spelling
    assert ln.level == "FAIL" and "same hero design as /c/b" in ln.what


def test_an_own_hero_passes_with_siblings_really_compared(server, tmp_path):
    ln = line(server, project(tmp_path, ["/c/a", "/c/b", "/c/x"]), "/c/x/")
    assert ln.level == "OK" and "among 2 sibling page(s)" in ln.what


def test_siblings_that_cannot_be_read_are_never_an_ok(server, tmp_path):
    ln = line(server, project(tmp_path, ["/c/a/", "/c/gone-1/", "/c/gone-2/"]), "/c/a/")
    assert ln.level == "SKIP" and ln.blocked
    assert "0 of 2 sibling page(s) could be read" in ln.what and "answered 404" in ln.what


def test_a_page_with_no_siblings_says_so(server, tmp_path):
    ln = line(server, project(tmp_path, ["/c/a/", "/other/deep/er/"]), "/c/a/")
    assert ln.level == "OK" and "no sibling pages" in ln.what
