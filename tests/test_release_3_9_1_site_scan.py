"""3.9.1: `tech_seo_check --site-scan` read only the first 100 sitemap pages, so on a 1,000-page site the duplicate-title
check (TTL-04) skipped 900 pages and still said "unique". It now reads every page; --scan-limit N reads fewer on purpose and
the result says how many were not read. No network beyond 127.0.0.1."""
import functools
import http.server
import os
import shutil
import subprocess
import sys
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
DEMO = ROOT / "examples" / "demo-site"
HOST = "https://brightline.example"
N = 150


def _page(title):
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{title}</title>'
            f'<meta name="description" content="About {title}."></head><body><h1>{title}</h1></body></html>')


@pytest.fixture
def big_site(tmp_path):
    """The demo site plus 150 extra pages; pages 120 and 140 share one title (past the old cap of 100)."""
    sys.path.insert(0, str(DEMO))
    import serve
    site = tmp_path / "site"
    shutil.copytree(DEMO / "site", site)
    locs = []
    for i in range(1, N + 1):
        title = "Mowing in wet weather" if i in (120, 140) else f"Lawn topic {i}"
        (site / f"topic-{i}.html").write_text(_page(title))
        locs.append(f"{HOST}/topic-{i}")
    demo_locs = [line.split("<loc>")[1].split("</loc>")[0] for line in (DEMO / "site" / "sitemap.xml").read_text().split("<url>")[1:]]
    urls = "".join(f"<url><loc>{u}</loc><lastmod>2026-12-01</lastmod></url>" for u in demo_locs + locs)
    (site / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>')
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(serve.Clean, directory=str(site)))
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        yield f"http://127.0.0.1:{srv.server_address[1]}", len(demo_locs) + N
    finally:
        srv.shutdown()
        srv.server_close()


def _ttl04(demo_project, base, *extra):
    env = {**os.environ, "GROWTH_PROJECT": str(demo_project)}
    r = subprocess.run([sys.executable, str(ROOT / "growth"), "tech_seo_check", base + "/lawn-mowing", "--site-origin", HOST,
                        "--site-scan", "--no-link-status", *extra], capture_output=True, text=True, env=env, cwd=demo_project, timeout=240)
    out = r.stdout + r.stderr
    lines = [line for line in out.splitlines() if "TTL-04" in line]
    assert lines, out[-2000:]
    return lines[0], out


def test_site_scan_reads_every_page_and_finds_a_duplicate_past_page_100(demo_project, big_site):
    base, total = big_site
    line, out = _ttl04(demo_project, base)
    assert "duplicate titles: 1" in line, line
    assert "only" not in line, line
    assert f"all {total} sitemap URLs answer 200" in out, out[-2000:]


def test_scan_limit_reads_fewer_and_says_so(demo_project, big_site):
    base, total = big_site
    line, _ = _ttl04(demo_project, base, "--scan-limit", "50")
    assert f"only 50 of {total} sitemap pages read" in line, line
