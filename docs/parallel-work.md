# Parallel work in the kit

The aim: do independent work side by side, never one thing after another when nothing forces the order. Done with the
standard library only (threads for waiting on a browser, a server or a program; no new runtime packages).

## The switch and the limits

- `GROWTH_WORKERS=<n>` is the most things any tool runs at once. Default: the smaller of 8 and the number of CPUs.
  `GROWTH_WORKERS=1` gives the old one-after-another behaviour everywhere (gate, inventory, ready batch, runner, link graph,
  tech SEO probes, phone check, pre-flight).
- One helper holds all of it: `kit/tools/parallel.py` (`workers`, `capped`, `pmap`, `fetch_many`, `HostLimiter`,
  `browser_capacity`, `BrowserPool`).
- Results always come back in the input order, so what is printed never depends on which job finished first.
- **Google is never run side by side.** Every Google turn goes through `growth pace google` (`pace.py`), one turn every 20 to
  30 seconds for all agents together. `parallel.py` does not touch `pace.py`; a test fails if a job that reads Google stops
  being `paced`.
- **Live-site fetches.** `live_site_rule: no-crawl` still refuses the live host before anything is sent (`fetch_rule`). Where
  the kit already fetches, pages are read side by side with at most 4 requests at once to this computer's own addresses and 2
  to any other host. No tool makes more requests than before; they overlap.
- **Browsers.** The pool is `kits.json` `resources.browser.capacity` (growth.json `resources.browser` changes it; default 3).
  `parallel.BrowserPool` counts the places across every process with file locks, so three `growth ready` runs side by side
  open at most 3 browsers in all (before this, nothing counted the gate's own browsers). The work board's own browser leases
  (`shots`, `click-test`) are counted by the board and are separate from the gate's.

## Audit: where work ran one after another

| # | Place | Serial before? | What can run together | Limit that applies | Status |
|---|-------|----------------|-----------------------|--------------------|--------|
| 1 | `gate page`: the 6 checks that open a headless browser (tags.not-local, ui.contrast-states, ui.phone, page.surfaces-paint, and the shared layout and overflow measurements) | yes, one after another: 17 of the 17 s on the demo page | all of them, each in its own browser | browser pool (3), `GROWTH_WORKERS`; serial with `--no-browser`, static mode, a page that did not load | **done** (`gatelib/schedule.py`): 20.2 s to 6.8 s on the demo page, output identical |
| 2 | `gate page`: the other 177 checks | yes | they read one shared page object and each other's cache | none | **not done**: all 177 together take about 0.1 s, so threads would add risk (shared results list, shared cache) for no gain |
| 3 | `gate page`: the checks that share one measurement (layout x12, overflow x3) | the first one measured, the rest read the kept result | the measurement is taken once, in a browser job beside the others | browser pool | **done** (`@prewarm` in `c_layout.py`, `c_overflow.py`) |
| 4 | `ui.contrast-states`: widths 1366 and 390 | yes, in one browser | two browsers | pool; the on-disk cache is shared between widths | **not done**: Playwright's sync browser cannot be shared between threads, two browsers would double the memory for about 2 s |
| 5 | `ui.phone`: four widths | already side by side (one browser, async) | | | already done; now serial with `GROWTH_WORKERS=1` |
| 6 | tech SEO: link status, image files (`techseo/c_links.py`, `c_images.py`) | already 3 at once | | local preview only (never the live host without `--allow-live`) | already done; now follows `GROWTH_WORKERS` |
| 7 | `ready --batch` (many pages) | already side by side (`ready_jobs`, default 3) | | each page is its own gate run | already done; now follows `GROWTH_WORKERS`, and the browser pool now holds across the runs |
| 8 | `ready` one page | = the gate (row 1) | | | done through row 1 |
| 9 | `preflight`: the gate run and the plan-file checks | yes, one after the other | both | none (local files and programs) | **done** (2 jobs, results read in the same order) |
| 10 | `inventory`: read every page of the sitemap | yes, a loop of fetches | all pages | per-host cap (4 local, 2 other) | **done**; same `inventory.json` serial and side by side (test) |
| 11 | `sitemaps.read`: the children of a sitemap index | yes | children | callers pass request counters that are not thread-safe | **not done**: an index has 1 to 5 children |
| 12 | `link_graph crawl` / `check` | already side by side (`--concurrency`, default 8, with a delay per worker) | | `live_site_rule`, delay | already done; `GROWTH_WORKERS` lowers the number |
| 13 | `runner` (the board's machine jobs) | already side by side (`--jobs`, default 3) | | board ways and resources | already done; follows `GROWTH_WORKERS` |
| 14 | work board `claim` | hands out every job whose needs are done and whose resource has room: `ahead` and `parallel` jobs run together, `single` holds one per kind, `paced` waits for the pacer | | kits.json ways and resources | already right; tests added |
| 15 | `doctor` | yes | the checks | none | **not done**: the whole run takes 0.1 s on the demo project; its one slow step is a single optional network call, with nothing to overlap |
| 16 | `brand_scan` | yes, one request every `delay` seconds | no | one fetch at a time with a pause is the rule for a site that is read live | **not done, on purpose** |
| 17 | `page_snapshot` | one fetch per page | no | the "one fetch per page" rule | **not done, on purpose** |
| 18 | `index_pages` (indexing) | one call per submission, one journal line per page | no | a paid, capped service; the journal is one file written in order | **not done, on purpose** |
| 19 | `measure`, `journal` writers | one `journal add` per page | no | one journal file, written in order | **not done** (local, fast) |
| 20 | `page_archive capture`: 2 widths | yes, in one browser | two browsers | pool | **not done**: about 3 s for a page, and it would need an async rewrite |
| 21 | research / research_gate / tech_seo_check | local reads, one page | nothing to overlap | | nothing to do |
| 22 | Google reads (`figures`, `ai-baseline`, `market`) | paced | **never** | `growth pace google` | **left as is, on purpose** |
| 23 | the test suite (1269 tests) | yes, about 8 minutes | the test files, in separate processes | each test makes its own temp folders and picks its own free port | **done** with pytest-xdist: see below |

## Test suite

`requirements-dev.txt` adds `pytest-xdist`. Run `python3 -m pytest -q -n 4` (or `-n auto`). The plain `python3 -m pytest -q`
still works with no extra install. `-n` is not in `pytest.ini`, so a machine without xdist is not broken.

Why it is safe: every test works in `tmp_path`, the demo servers pick a free port, and the board tests use their own port
range inside a temp project. Found and fixed on the way: `journal` was imported lazily by gate checks, so a worker whose first test was a gate test failed
with "No project found" (the tests only passed in a fixed order; `tests/conftest.py` now imports it once against a scratch
copy of the demo project); a new test of mine that set `GROWTH_PROJECT` for the whole process; `GROWTH_WORKERS` set in the
shell no longer changes what a test expects (conftest clears it); and the module list in `tests/test_cli.py`.

| Run | Time |
|-----|------|
| one after another (`python3 -m pytest -q`) | 8 min 4 s to 8 min 40 s (1269 passed) |
| `-n 4` | 2 min 18 s |
| `-n 6` | 1 min 44 s (the best on a 14-core Mac; `-n 8` was slower, 2 min 17 s, because the browser tests compete) |

## What a person sees

- `growth gate page ...` prints the same lines in the same order as before; it just finishes sooner. `--profile` now shows
  each check's own seconds (the browser ones overlap, so the total can be more than the real time).
- `growth ready --batch`, `growth run`, `growth link_graph crawl` and the tech SEO probes keep their own numbers and are lowered
  by `GROWTH_WORKERS`, never raised.
