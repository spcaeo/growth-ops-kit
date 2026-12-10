"""growth research outline <url|file> [--save <raw folder>]: read a rival page without flooding the agent's context.

For a web address it makes ONE polite request (a normal browser-like user agent that names nobody, no retries, no links
followed), saves the page text with a standard header (Source, Read date, HTTP status) when --save is given, and prints ONLY
the title, the H1, the H2 and H3 headings with the words under each, the total words, the dates found and a soft-404
warning. For a saved file (.md, .txt or .html) it prints the same outline. Read a section in full only when it matters.

Rules it keeps: a shortened result address (it contains "..." or a "›") is refused; a 403 or 429 is reported and the tool
stops (never retried, never worked around); the project's own live site, when growth.json says live_site_rule no-crawl, is
not fetched page by page; one fetch per page.

Library: outline(text) and the pure helpers are tested with saved fixtures; the fetch is the only part that touches the network.
"""
from __future__ import annotations

import datetime as dt
import html as _html
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import research_saved as saved  # noqa: E402

USER_AGENT = "Mozilla/5.0 (compatible; growth-ops-kit-research/3.6; reading one page for research)"
MAX_BYTES = 3_000_000
FULL_MIN_WORDS = 40          # a page with a heading and at least this many words is saved as "Read in full: yes"
TIMEOUT_S = 25
SHORTENED = re.compile(r"\.\.\.|…|›|»")
SKIP_TAGS = {"script", "style", "noscript", "svg", "template", "nav", "footer", "aside", "iframe",
             "select", "textarea", "button", "option", "datalist"}        # form is NOT skipped: some sites wrap the whole page in one <form>
HARD_SKIP = {"script", "style", "noscript", "svg", "template", "iframe", "select", "textarea", "button", "option", "datalist"}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
CONTENT_START = {"main", "article", "h1"}                                # an unclosed <nav> ends where the page's own content starts
SWALLOWED = 0.2                                                          # kept words under this share of all words: the skip ate the page
BLOCK_TAGS = {"p", "div", "li", "tr", "section", "article", "br", "ul", "ol", "table", "main", "blockquote", "td", "th", "dd", "dt", "figcaption"}
MONTHS = ("January|February|March|April|May|June|July|August|September|October|November|December|"
          "Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec")
DATE_RES = (re.compile(r"\b(20\d\d|19\d\d)-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])\b"),
            re.compile(rf"\b(?:{MONTHS})\.?\s+\d{{1,2}},?\s+(?:20|19)\d\d\b"),
            re.compile(rf"\b\d{{1,2}}\s+(?:{MONTHS})\.?,?\s+(?:20|19)\d\d\b"),
            re.compile(rf"\b(?:{MONTHS})\.?\s+(?:20|19)\d\d\b"))


class OutlineError(Exception):
    """A clean refusal or failure: the message is printed and the tool exits with `code` (2 = refused or blocked, 1 = failed)."""

    def __init__(self, msg: str, code: int = 2):
        super().__init__(msg)
        self.code = code


# ---- HTML to text ------------------------------------------------------------------------------------------------------
class _Text(HTMLParser):
    """Visible text as markdown-ish lines: headings as '#'..'######', blocks as lines. Navigation, footers, scripts and form controls
    are skipped (their words are not the page's). Open tags are tracked on a stack, so an end tag closes everything opened inside
    it: an unclosed <nav> cannot swallow the rest of the page. `light` skips only scripts, styles and form controls."""

    def __init__(self, light: bool = False):
        super().__init__(convert_charrefs=True)
        self.skipset = HARD_SKIP if light else SKIP_TAGS
        self.out: list[str] = []
        self.buf: list[str] = []
        self.stack: list[str] = []
        self.skipped = 0                       # open tags on the stack that are skipped
        self.head: int | None = None
        self.title = ""
        self.in_title = False
        self.title_done = False
        self.meta_dates: list[str] = []

    def _flush(self):
        t = re.sub(r"\s+", " ", "".join(self.buf)).strip()
        self.buf = []
        if t:
            self.out.append(("#" * self.head + " " if self.head else "") + t)

    def _pop_to(self, tag: str) -> bool:
        if tag not in self.stack:
            return False
        while self.stack:
            t = self.stack.pop()
            if t in self.skipset:
                self.skipped -= 1
            if t == tag:
                break
        return True

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "meta":
            key = (a.get("property") or a.get("name") or a.get("itemprop") or "").lower()
            if key in ("article:published_time", "article:modified_time", "datepublished", "datemodified", "date", "og:updated_time"):
                self.meta_dates.append(a.get("content") or "")
        if tag == "time" and a.get("datetime"):
            self.meta_dates.append(a["datetime"])
        if tag == "title" and not self.skipped and not self.title_done:
            self.in_title = True                                  # only the first <title>, never one inside an <svg>
        if tag in CONTENT_START and self.skipped:
            while "nav" in self.stack:                            # an unclosed <nav>: the page's own content starts here
                self._pop_to("nav")
        if tag in VOID:
            if tag == "br" and not self.skipped:
                self._flush()
            return
        self.stack.append(tag)
        if tag in self.skipset:
            self.skipped += 1
            return
        if self.skipped:
            return
        if re.fullmatch(r"h[1-6]", tag):
            self._flush()
            self.head = int(tag[1])
        elif tag in BLOCK_TAGS:
            self._flush()

    def handle_startendtag(self, tag, attrs):
        if tag == "br" and not self.skipped:
            self._flush()

    def handle_endtag(self, tag):
        if tag == "title" and self.in_title:
            self.in_title, self.title_done = False, True
        if tag in VOID:
            return
        if not self._pop_to(tag) or self.skipped:
            return
        if re.fullmatch(r"h[1-6]", tag):
            self._flush()
            self.head = None
        elif tag in BLOCK_TAGS:
            self._flush()

    def handle_data(self, data):
        if self.in_title:
            self.title += data
        elif not self.skipped:
            self.buf.append(data)


def _parse(raw: str, light: bool) -> _Text:
    p = _Text(light)
    try:
        p.feed(raw)
        p.close()
    except Exception:  # noqa: BLE001  broken markup: use what was read
        pass
    p._flush()
    return p


def _word_count(lines: list[str]) -> int:
    return saved.words(re.sub(r"(?m)^#{1,6}\s+", "", "\n".join(lines)))


def html_to_text_ex(raw: str) -> tuple[str, str, list[str], str]:
    """(text, <title>, dates, note). The note is '' normally; when skipping navigation and footers would leave under a fifth of the
    page's words, the page is read again without that skip and the note says so (the counts then include menu and footer words)."""
    jsonld = re.findall(r'"(?:datePublished|dateModified)"\s*:\s*"([^"]+)"', raw)
    p = _parse(raw, False)
    note = ""
    kept = _word_count(p.out)
    light = _parse(raw, True)
    every = _word_count(light.out)
    if every >= 50 and kept < every * SWALLOWED:
        p, note = light, (f"the page's navigation or footer markup could not be told apart from its content: only {kept} of {every} words "
                          "were outside it, so the counts below include menu and footer words")
    return "\n".join(p.out), re.sub(r"\s+", " ", _html.unescape(p.title)).strip(), p.meta_dates + jsonld, note


def html_to_text(raw: str) -> tuple[str, str, list[str]]:
    """(text as markdown-ish lines, the <title>, dates the markup names: meta tags, <time datetime>, JSON-LD)."""
    text, title, dates, _ = html_to_text_ex(raw)
    return text, title, dates


# ---- the outline -----------------------------------------------------------------------------------------------------------
def outline(text: str) -> dict:
    """{title, h1, sections: [(level, heading, words)], total, dates} of markdown-ish text (headers already removed).
    Words of a section run from its heading to the next H1, H2 or H3; H4 to H6 count inside their section."""
    sections, cur, total, h1, intro = [], None, 0, "", 0
    for line in text.splitlines():
        m = re.match(r"^(#{1,6})\s+(.*\S)\s*$", line)
        if m and len(m.group(1)) <= 3:
            level, head = len(m.group(1)), re.sub(r"[*_`]", "", m.group(2))
            if level == 1 and not h1:
                h1 = head
            elif level > 1:
                cur = [level, head, 0]
                sections.append(cur)
            continue
        n = saved.words(re.sub(r"^#{4,6}\s+", "", line))
        total += n
        if cur is not None:
            cur[2] += n
        else:
            intro += n
    return {"h1": h1, "sections": [tuple(s) for s in sections], "total": total, "intro": intro}


def dates_in(text: str, extra=()) -> list[str]:
    """Dates found in the text and the markup, as written, first seen first, at most 8."""
    found: list[str] = []
    for d in list(extra) + [m.group(0) for r in DATE_RES for m in r.finditer(text)]:
        d = d.strip()
        if d and d not in found:
            found.append(d)
    return found[:8]


def render(src: str, header: list[str], title: str, o: dict, dates: list[str], warning: str | None, saved_to: str | None = None,
           note: str = "") -> str:
    code = saved.header_status(header)
    out = [f"source: {src}" + (f"  (HTTP {code})" if code else ""),
           f"title: {title or '(none found)'}", f"h1: {o['h1'] or '(none found)'}", "outline (words under each heading):"]
    out += [f"  {'  ' * (lvl - 2)}H{lvl} [{w} words] {h}" for lvl, h, w in o["sections"]] or ["  (no H2 or H3 headings)"]
    out.append(f"total words: {o['total']} (words before the first H2: {o['intro']})")
    out.append("dates found: " + (", ".join(dates) if dates else "none"))
    if note:
        out.append(f"NOTE: {note}")
    if warning:
        out.append(f"WARNING soft 404: {warning}")
    if saved_to:
        out.append(f"saved: {saved_to}")
    return "\n".join(out)


def outline_file(path) -> str:
    p = Path(path)
    if not p.is_file():
        raise OutlineError(f"{path} is not a file", 1)
    raw = p.read_bytes()[:MAX_BYTES].decode(errors="replace")
    extra: list[str] = []
    page_title, note = "", ""
    if p.suffix == ".html":
        raw, page_title, extra, note = html_to_text_ex(raw)
    header, titles, _ = saved.split_saved(raw)
    body = saved.without_header(raw)
    o = outline(body)
    title = page_title or saved.title_of(header, titles, body)
    src = next((re.sub(r"(?i)^\W*(?:source|url)\W*:\s*", "", l).strip() for l in header if re.match(r"(?i)^\W*(source|url)\b", l)), str(p))
    return render(src, header, title, o, dates_in("\n".join(header) + "\n" + body, extra),
                  saved.soft_error_problem(raw, p.name), None, note)


# ---- the fetch (the only part that touches the network) ------------------------------------------------------------------
def check_url(url: str, project_host: str = "", live_rule: str = "") -> str:
    """The address to fetch, or a clean refusal."""
    if SHORTENED.search(url):
        raise OutlineError("refused: the address looks shortened (it holds '...' or a '›'). Copy the FULL result link from "
                           "the results page (the link itself, not Google's display text); a guessed address gave a 404, a soft 404 and a redirect")
    u = urllib.parse.urlparse(url)
    if u.scheme not in ("http", "https") or not u.netloc:
        raise OutlineError(f"refused: '{url[:80]}' is not a web address (http or https) and not a saved file")
    host = u.netloc.lower().split("@")[-1].split(":")[0]
    if project_host and live_rule == "no-crawl" and host.removeprefix("www.") == project_host.removeprefix("www."):
        raise OutlineError("refused: this is the project's own live site and growth.json says live_site_rule no-crawl "
                           "(never read the live site page by page). Read the page from the local build or the saved copy")
    return url


def fetch(url: str, opener=urllib.request.urlopen) -> tuple[int, str, str, str]:
    """ONE request: (status, final address, content type, text). Errors become OutlineError; a 403 or 429 is never retried."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml,text/plain;q=0.9,*/*;q=0.5",
                                               "Accept-Language": "en"})
    try:
        with opener(req, timeout=TIMEOUT_S) as r:
            status, final, ctype = getattr(r, "status", 200), r.geturl(), r.headers.get("Content-Type", "")
            data = r.read(MAX_BYTES)
    except urllib.error.HTTPError as e:
        if e.code in (403, 429):
            raise OutlineError(f"blocked: the site answered HTTP {e.code} (it refuses automated reads). Stopped; nothing was retried or saved. "
                               "Read the page in the browser tool, or take another source and log the try", 2)
        raise OutlineError(f"HTTP {e.code}: an error page, not a source. Nothing was saved; check the address or take another source", 1)
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise OutlineError(f"could not fetch it ({getattr(e, 'reason', e)}). Nothing was saved; try the browser tool once, never a retry loop", 1)
    if "html" not in ctype.lower() and "text" not in ctype.lower() and ctype:
        raise OutlineError(f"not a web page (content type {ctype.split(';')[0]}): not outlined, not saved. Read it with the right tool", 1)
    charset = re.search(r"charset=([\w-]+)", ctype)
    try:
        text = data.decode(charset.group(1) if charset else "utf-8", errors="replace")
    except LookupError:
        text = data.decode("utf-8", errors="replace")
    return status, final, ctype, text


def save_folder(save: str, page: str = "") -> str | None:
    """The folder the page text is saved in, as a full path: a relative --save is taken from the page folder when --page is given
    (and the page folder must exist: a typo must not make a new folder tree), else from the folder the command runs in."""
    if not save:
        return None
    p = Path(save).expanduser()
    if page and not p.is_absolute():
        base = Path(page).expanduser()
        if not base.is_dir():
            raise OutlineError(f"refused: --page {page} is not a folder; nothing was saved", 2)
        p = base / p
    return str(p.resolve())


def file_name(url: str, today: dt.date) -> str:
    u = urllib.parse.urlparse(url)
    slug = re.sub(r"[^a-z0-9]+", "-", (u.netloc.removeprefix("www.") + u.path).lower()).strip("-")[:70] or "page"
    return f"{today.isoformat()}-{slug}.md"


def outline_url(url: str, save: str | None = None, project_host: str = "", live_rule: str = "", opener=urllib.request.urlopen,
                today: dt.date | None = None) -> str:
    today = today or dt.date.today()
    check_url(url, project_host, live_rule)
    status, final, ctype, raw = fetch(url, opener)
    note = ""
    if "html" in ctype.lower() or re.search(r"(?i)<html|<body|<!doctype", raw[:2000]):
        text, page_title, meta, note = html_to_text_ex(raw)
    else:
        text, page_title, meta = raw, "", []
    header = [f"Source: {url}", f"Read date: {today.isoformat()}", f"HTTP status: {status}"]
    if final.rstrip("/") != url.rstrip("/"):
        header.append(f"Final URL: {final}")
    if page_title:
        header.append(f"Title: {page_title}")
    o = outline(text)
    if o["total"] >= FULL_MIN_WORDS and (o["h1"] or o["sections"]):
        header.append(f"Read in full: yes ({o['total']} words)")   # the sources check and the depth check then accept a short page
    why = saved.soft_error_problem("\n".join(header) + "\n\n" + text, "this page")
    dates = dates_in(text, meta)
    to = None
    if save and not why:
        folder = Path(save)
        folder.mkdir(parents=True, exist_ok=True)
        dest = folder / file_name(url, today)
        dest.write_text("\n".join(header) + "\n\n" + text + "\n")
        to = str(dest.resolve())
    out = render(url, header, page_title or o["h1"], o, dates, why, to, note)
    if why:
        return out + "\nnot saved: an error page or a script-only shell is not a source (read it in the browser tool, or take another page)"
    return out if save else out + "\nnot saved (add --save <raw folder> to keep the text with its header)"
