"""3.2.0: rule 163, article readability (a real owner's feedback on a finished article): paragraphs of 60 words at most,
each internal page linked once from the text, and a FAQ that never repeats a section heading."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gatelib import CHECKS  # noqa: E402
from gatelib.core import Ctx, run_check  # noqa: E402

LONG = " ".join(["word"] * 65)
SHORT = " ".join(["word"] * 40)


def page(tmp_path, main):
    project = tmp_path / "project"
    project.mkdir(exist_ok=True)
    c = Ctx(project=project, docs=project / "docs", path="/blog/short-code", repo=None, ptype="post", key="blog__short-code",
            cfg={"name": "Tiny", "site_url": "https://tiny.example", "stack": "static"})
    c.html = f"<html><body><nav><a href='/blog/a/'>A</a><a href='/blog/a/'>A</a></nav><main><h1>Short codes</h1>{main}</main></body></html>"
    return c


def line(c, cid):
    run_check(c, CHECKS[cid])
    return c.lines[-1]


def test_a_paragraph_over_60_words_fails_and_a_short_one_passes(tmp_path):
    assert line(page(tmp_path, f"<p>{LONG}</p>"), "words.paragraph-length").level == "FAIL"
    assert line(page(tmp_path, f"<p>{SHORT}</p><blockquote><p>{LONG}</p></blockquote>"), "words.paragraph-length").level == "OK"


def test_the_same_page_linked_twice_in_the_text_fails_but_nav_does_not_count(tmp_path):
    two = "<p>See <a href='/blog/10dlc/'>10DLC</a>.</p><p>Again <a href='https://tiny.example/blog/10dlc/#x'>the guide</a>.</p>"
    ln = line(page(tmp_path, two), "links.once")
    assert ln.level == "FAIL" and "/blog/10dlc" in ln.what, ln.text()
    assert line(page(tmp_path, "<p>See <a href='/blog/10dlc/'>10DLC</a>.</p>"), "links.once").level == "OK"


def test_a_faq_question_that_repeats_a_section_fails(tmp_path):
    faq = ("<h2>What is a short code?</h2><p>{s}</p><section><h2>Frequently asked questions</h2>"
           "<details><summary><h3>{q}</h3></summary><p>Answer here in a sentence.</p></details>"
           "<details><summary><h3>Can a toll-free number send MMS?</h3></summary><p>Yes it can, in the US.</p></details></section>")
    ln = line(page(tmp_path, faq.format(s=SHORT, q="What is a short code?")), "faq.no-repeat")
    assert ln.level == "FAIL", ln.text()


def test_release_3_2_0():
    root = Path(__file__).resolve().parent.parent
    assert (root / "kit" / "VERSION").read_text().strip() == "3.2.0"
    assert "## 3.2.0 - 2026-12-04" in (root / "CHANGELOG.md").read_text()
