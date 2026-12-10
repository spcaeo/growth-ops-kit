"""Saved sources (research/raw/*): split a saved page into header and body, count its words, and spot a "soft" error page.

A saved page starts with a header (where it came from, when it was read, the HTTP status), then a blank line, then the text.
An HTTP 4xx or 5xx status in the header is a hard error page (research.error_page_problem). A SOFT error page answers
HTTP 200 and says "page not found" or "doesn't exist" in its title or first lines, or is a script-only shell with almost no
text. Neither is a source (growth research sources).

Library only; no network, no project needed.
"""
from __future__ import annotations

import html as _html
import re
from pathlib import Path

HEADER_LINES = 15
SOFT_NOT_FOUND_MAX_WORDS = 300        # a long page that mentions "not found" in its first lines is a real article, not an error page
SHELL_WORDS = 150                     # a page saved as read in full (HTTP 200) with fewer words is a script-only shell or an excerpt
THIN_WORDS = 300                      # a rival page under this is probably headings or excerpts, not a full read

NOT_FOUND = re.compile(                                 # words that name a missing page by themselves
    r"(?i)(?<![\w$.,])(?:page not found|(?:does|do)\s*n[o']?t\s+exist|doesn[’']t exist|can[’']?not be found|"
    r"can[’']t be found|could not (?:be )?find|couldn[’']t (?:be )?find|nothing (?:here|found|to see)|no longer (?:exists?|available)|"
    r"we (?:can[’']t|cannot|could not|couldn[’']t) find)(?![\w])")
WEAK_NOT_FOUND = re.compile(r"(?i)(?<![\w$.,])(?:404|not found)(?![\w])")    # also in the title of a help article about a 404 error
PAGE_WORD = re.compile(r"(?i)\b(?:page|oops|sorry)\b")
WEAK_SHORT_WORDS = 120                # under this, a bare "404" or "not found" in the first lines is an error page
HEADINGS_SAVE = 100                   # from this many words on, a page with H2 or H3 headings is a real page, not an error page
DECLARED_FULL = re.compile(r"(?i)^\W*read in full\W*:?\s*yes\b")
HTTP_CODE = re.compile(r"(?i)\b(?:HTTP(?:/\d(?:\.\d)?)?|status)(?:[ :=]+(?:status|code))?[ :=(]*\s*(\d{3})\b")
HTTP_CHAIN = re.compile(r"(?:->|=>|→)\s*(\d{3})\b")
PARTIAL = re.compile(r"(?i)\b(?:excerpt|excerpts|partial|snippet|snippets|summary|digest|not read|headings only|log of|tries)\b")


def html_text(raw: str) -> str:
    """The visible text of an HTML page: scripts, styles and tags removed, entities decoded."""
    raw = re.sub(r"(?is)<(script|style|noscript|svg|template)\b.*?</\1>", " ", raw)
    raw = re.sub(r"(?is)<!--.*?-->", " ", raw)
    raw = re.sub(r"(?i)</(p|div|li|h[1-6]|tr|section|article|br)\s*>|<br\s*/?>", "\n", raw)
    return _html.unescape(re.sub(r"<[^>]+>", " ", raw))


def read_text(path) -> str:
    """The text of a saved file (HTML is stripped to its visible text); at most 3 MB are read."""
    p = Path(path)
    with p.open("rb") as fh:
        raw = fh.read(3_000_000).decode(errors="replace")
    return html_text(raw) if p.suffix == ".html" else raw


HEADER_KEY = re.compile(r"(?i)^\W*(?:source|url|read(?: date)?|fetched|http(?:/\d(?:\.\d)?)?|status|date|title|address|captured|final url)\b")


def split_saved(text: str) -> tuple[list[str], list[str], str]:
    """(header lines, title lines, body) of a saved page. The header is the run of leading lines that start with a header word
    (Source, URL, Read, HTTP, Status, Date, Title...) in the first 15 lines, ended by a blank line or by any other line; '#'
    lines above it are titles. A file with no such header has an empty header and all its text is body."""
    lines = text.splitlines()
    n, i, titles = min(len(lines), HEADER_LINES), 0, []
    while i < n and (not lines[i].strip() or lines[i].lstrip().startswith("#")):
        if lines[i].strip():
            titles.append(lines[i].lstrip("# ").strip())
        i += 1
    j = i
    while j < n and lines[j].strip() and HEADER_KEY.match(lines[j]):
        j += 1
    if j > i:
        return lines[i:j], titles, "\n".join(lines[j:])
    return [], titles, "\n".join(lines[i:])


def words(text: str) -> int:
    """Words of real text: letters and digits runs; markdown marks, table bars and bare links do not count."""
    text = re.sub(r"https?://\S+", " ", text)
    return len(re.findall(r"[^\W_][\w'’-]*", text))


def header_status(header: list[str]) -> str:
    """The last HTTP code the header names ('200', '404'...), or ''."""
    for line in header:
        found = HTTP_CHAIN.findall(line) or HTTP_CODE.findall(line)
        if found:
            return found[-1]
    return ""


def declared_full(header: list[str]) -> bool:
    """The header says 'Read in full: yes' (for example `Read in full: yes (short page, 90 words)`): a short page read whole, not a shell."""
    return any(DECLARED_FULL.match(l) for l in header)


def title_of(header: list[str], titles: list[str], body: str) -> str:
    for line in header:
        m = re.match(r"(?i)^\W*title\W*:\s*(.+)$", line)
        if m:
            return m.group(1).strip()
    if titles:
        return titles[0]
    m = re.search(r"(?m)^#\s+(.+)$", body)
    return m.group(1).strip() if m else ""


def soft_error_problem(text: str, name: str = "the saved file") -> str | None:
    """Why a saved page that did NOT say HTTP 4xx/5xx is still not a usable source, or None. Two cases:
    1. its title or first lines say 'page not found', '404', 'doesn't exist', 'nothing here' and it is short (under 300 words);
    2. its header says HTTP 200 (a full page) but the body holds under 150 words (a script-only shell). A digest of Google's
       result page, a file marked excerpt/partial/summary, or a short page whose header says 'Read in full: yes' is not held to this.
    A bare '404' or 'not found' counts only with the words page, oops or sorry in the first lines, or under 120 words, and a page of
    100 words or more with its own H2 or H3 headings is a real page (a help article about a 404 error is not an error page)."""
    header, titles, body = split_saved(text)
    code = header_status(header)
    if code and code[0] in "45":
        return None                                   # a hard error page: research.error_page_problem reports it
    n = words(body)
    first = [l for l in body.splitlines() if l.strip()][:4]
    zone = " ".join([title_of(header, titles, body)] + titles + first)
    hit = NOT_FOUND.search(zone)
    if not hit:
        weak = WEAK_NOT_FOUND.search(zone)
        hit = weak if weak and (n < WEAK_SHORT_WORDS or PAGE_WORD.search(zone)) else None
    if hit and n >= HEADINGS_SAVE and re.search(r"(?m)^#{2,3}\s+\S", body):
        hit = None                                    # a short real page with its own sections (for example a help article about a 404 error)
    if hit and n < SOFT_NOT_FOUND_MAX_WORDS:
        return (f"{name} answered HTTP {code or '200'} but its title or first lines say '{hit.group(0).strip()}' ({n} words): "
                "a soft error page is not a source; read the page again (browser) or take another, and do not cite this file")
    head_text = " ".join(header)
    if code.startswith("2") and n < SHELL_WORDS and not PARTIAL.search(head_text) and not declared_full(header) and "google.com/search" not in head_text:
        return (f"{name} says HTTP {code} (a full page) but holds only {n} words of text: a script-only shell or an excerpt, "
                "not a source; read it in a real browser, or mark it 'not read' and do not cite it")
    return None


def soft_problems(folder, skip=()) -> list[str]:
    """Every saved source (.md, .txt, .html) under a folder whose text is a soft error page: 'path: why'."""
    skip = {str(s) for s in skip}
    out = []
    for f in sorted(Path(folder).rglob("*")):
        if f.is_file() and f.suffix in (".md", ".txt", ".html") and str(f) not in skip:
            why = soft_error_problem(read_text(f), f.name)
            if why:
                out.append(f"{f}: {why}")
    return out


def body_words(path) -> int:
    """Words of the body (header and top title lines removed) of a saved file."""
    return words(split_saved(read_text(path))[2])


def without_header(text: str) -> str:
    """The saved text with its header paragraph removed; the '#' title lines above the header stay."""
    header, titles, body = split_saved(text)
    if not header:
        return text
    return "\n".join([f"# {t}" for t in titles] + [body])
