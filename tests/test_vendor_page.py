"""growth vendor_page reads a vendor page's raw text and embedded data, never through a summariser (#43): the exact quoted
line, both billing views, the page's toggles, and a fact filed only when the value is inside the vendor's own words.
A saved page and an invented vendor; no network."""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "kit" / "tools"
sys.path.insert(0, str(TOOLS))
import vendor_page  # noqa: E402

PAGE = """<html><head><script type="application/json" id="__NEXT_DATA__">{"plans":[{"name":"Pro","price":"$30 user / mo, billed annually"}]}</script></head>
<body><div class="banner">Our recommendation: at least 25 users for best results.</div>
<div role="tablist"><button role="tab" aria-selected="true">Yearly</button><button role="tab" aria-selected="false">Monthly</button></div>
<select><option>USD</option><option>CAD</option></select><label>Self-hosted</label>
<div class="plan"><h3>Basic</h3><p>$12 user / mo · billed monthly</p><p>Minimum 5 users</p></div></body></html>"""


def test_the_plan_line_is_quoted_from_the_text_and_the_embedded_data():
    rows = vendor_page.find(PAGE, "Basic")
    assert any("Minimum 5 users" in r["quote"] and r["from"] == "page text" for r in rows)
    pro = vendor_page.find(PAGE, "Pro")
    assert any(r["from"] == "embedded data" and "$30" in r["quote"] for r in pro)        # the price a summary missed
    assert vendor_page.view_hint("$12 user / mo · billed monthly") == "Monthly"
    assert vendor_page.view_hint("$10 user / mo, billed annually") == "Yearly"


def test_the_pages_toggles_are_listed_so_every_view_is_read():
    kinds = {(t["kind"], t["label"]) for t in vendor_page.toggles(PAGE)}
    assert ("billing", "Monthly") in kinds and ("billing", "Yearly") in kinds
    assert ("currency", "CAD") in kinds and ("deployment", "Self-hosted") in kinds


def run(project, *args):
    env = {**os.environ, "GROWTH_PROJECT": str(project), "PYTHONDONTWRITEBYTECODE": "1"}
    return subprocess.run([sys.executable, str(TOOLS / "vendor_page.py"), *args], capture_output=True, text=True, env=env, cwd=project)


def test_record_files_a_raw_fact_only_when_the_value_is_in_the_quoted_line(demo_project, tmp_path):
    saved = tmp_path / "pricing.html"
    saved.write_text(PAGE)
    (demo_project / "research").mkdir(exist_ok=True)
    init = subprocess.run([sys.executable, str(TOOLS / "research.py"), "init", "/pm", "--key", "pm"], capture_output=True, text=True,
                          env={**os.environ, "GROWTH_PROJECT": str(demo_project)}, cwd=demo_project)
    assert init.returncode == 0, init.stderr
    base = ["--file", str(saved), "--find", "Basic", "--record", "/pm", "--key", "pm", "--vendor", "Acme", "--fact", "Basic a user a month", "--view", "Monthly",
            "--source-url", "https://acme.example.com/pricing"]
    wrong = run(demo_project, *base, "--value", "$25")                              # the banner's number is not Basic's line
    assert wrong.returncode != 0 and "vendor's own words" in wrong.stderr
    assert run(demo_project, *base[:-2], "--value", "$12").returncode != 0           # a saved file needs its source address
    ok = run(demo_project, *base, "--value", "$12")
    assert ok.returncode == 0, ok.stderr
    row = json.loads((demo_project / "research" / "pm-record.json").read_text())["vendor_facts"][0]
    assert row["how_read"] == "raw" and row["view"] == "Monthly" and "billed monthly" in row["quote"] and row["source_url"].startswith("https://acme.example.com")
    assert "controls that can change the numbers" in ok.stdout
    # audit H9: the raw text is saved with its hash, and the record check finds the quote in it
    import research
    assert (demo_project / row["raw_file"]).is_file() and len(row["raw_sha256"]) == 64
    assert research.raw_problem(row, demo_project) is None
    (demo_project / row["raw_file"]).write_text("changed")
    assert "changed after" in research.raw_problem(row, demo_project)


def test_two_pages_of_one_vendor_keep_two_raw_files(demo_project, tmp_path):
    # 24 Nov 2026: every page of the same vendor on the same day wrote one raw file, so each read made the earlier rows stale
    saved = tmp_path / "pricing.html"
    saved.write_text(PAGE)
    (demo_project / "research").mkdir(exist_ok=True)
    subprocess.run([sys.executable, str(TOOLS / "research.py"), "init", "/pm", "--key", "pm"], capture_output=True, text=True,
                   env={**os.environ, "GROWTH_PROJECT": str(demo_project)}, cwd=demo_project)
    for url in ("https://acme.example.com/pricing", "https://acme.example.com/pricing-2"):
        r = run(demo_project, "--file", str(saved), "--find", "Basic", "--record", "/pm", "--key", "pm", "--vendor", "Acme",
                "--fact", "Basic a user a month", "--view", "Monthly", "--source-url", url, "--value", "$12")
        assert r.returncode == 0, r.stderr
    rows = json.loads((demo_project / "research" / "pm-record.json").read_text())["vendor_facts"]
    assert len({r["raw_file"] for r in rows}) == 2
    import research
    assert all(research.raw_problem(r, demo_project) is None for r in rows)


def test_a_second_read_of_the_same_page_on_the_same_day_keeps_the_first_copy(demo_project, tmp_path):
    # #112: a dynamic page (a build hash in the markup) read twice in one day wrote the second read over the first file,
    # so the first fact's raw_sha256 no longer matched. Each read now has its own file and every fact keeps its own.
    (demo_project / "research").mkdir(exist_ok=True)
    subprocess.run([sys.executable, str(TOOLS / "research.py"), "init", "/pm", "--key", "pm"], capture_output=True, text=True,
                   env={**os.environ, "GROWTH_PROJECT": str(demo_project)}, cwd=demo_project)
    for i, (term, value) in enumerate((("Basic", "$12"), ("Minimum", "5 users"))):
        saved = tmp_path / f"read{i}.html"
        saved.write_text(PAGE.replace("<body>", f'<body data-build="abc{i}">'))
        r = run(demo_project, "--file", str(saved), "--find", term, "--record", "/pm", "--key", "pm", "--vendor", "Acme", "--fact", f"{term} a user a month",
                "--view", "Monthly", "--source-url", "https://acme.example.com/pricing", "--value", value)
        assert r.returncode == 0, r.stderr
    rows = json.loads((demo_project / "research" / "pm-record.json").read_text())["vendor_facts"]
    assert len({r["raw_file"] for r in rows}) == 2
    import research
    assert all(research.raw_problem(r, demo_project) is None for r in rows)          # fact 1 still matches its own copy
    again = run(demo_project, "--file", str(tmp_path / "read1.html"), "--find", "Minimum", "--record", "/pm", "--key", "pm", "--vendor", "Acme",
                "--fact", "Minimum again", "--view", "Monthly", "--source-url", "https://acme.example.com/pricing", "--value", "5 users")
    assert again.returncode == 0                                                      # the same page again reuses its one copy
    rows = json.loads((demo_project / "research" / "pm-record.json").read_text())["vendor_facts"]
    assert rows[1]["raw_file"] == rows[2]["raw_file"]
