"""Reading a page draft for the language check: which lines are page text, and the text of each paragraph, list item, table row and heading with everything that
is not ours masked. Library; no network, standard library only.

Masked over a whole block (not line by line), with newlines kept so a hit is reported on the right line of the file: fenced, indented and <pre> code, code spans,
HTML comments, [content notes] and other bracketed notes, HTML tags, link addresses, bare addresses, file names, handles and hashtags, and the words and phrases of
growth.json spelling_allow. Not read at all: the Page details table (also when it sits after the H1), footnote definitions with their wrapped lines, <style> and <script> blocks, a `Sources:` line,
the citations in a list under any other heading that names sources ("Our sources"), and Sources, References and Further reading sections (a heading that says only that, or a bold label line followed by a list of citations; "Source Code Ownership" is page text).
Code spans and fenced or indented code are masked first, so a code span that names an opener (`<!--`, `<pre>`, a fence) opens nothing. A quote runs to the end of its own paragraph at most, and a quote that never
closes is masked without a word.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

import draft_words_data as D
import draft_words_rules as R
import research_text as T

FENCE_OPEN = re.compile(r"^(\s*)(`{3,}|~{3,})(.*)$")
RAW_OPEN = re.compile(r"(?i)^\s*<(pre|style|script)\b")                  # a code, style or script block opens at the start of a line only
INLINE_CODE = re.compile(r"(`+)(?!`).+?(?<!`)\1(?!`)")
HEAD = re.compile(r"^\s{0,3}(#{1,6})\s+(.*\S)\s*$")
DETAILS_HEAD = re.compile(r"(?i)^\s{0,3}#{1,6}\s+page details\b")
# A Sources heading is the WHOLE heading: Sources, References and Citations, Works cited, Bibliography, Further reading (joined by "and", "&" or a comma), then a bracket or a
# "checked <date>" note at most. "Source Code Ownership" and "Reference Checks Before You Hire" are page text.
_SW = r"(?:sources?|references?|citations?|bibliography|works\s+cited|further\s+reading|footnotes?|content\s+notes?)"
SOURCES_HEAD = re.compile(rf"(?i)^\W*(?:\d+[.)]\s*)?{_SW}(?:\s*(?:,|and|&|/)\s*(?:{_SW}|notes?))*\s*(?:[(\[][^)\]]*[)\]])?\s*(?:[:,\u2014\u2013-]\s*)?"
                          rf"(?:(?:last\s+)?(?:checked|verified|updated|accessed|retrieved)\b.*)?\W*$")
# A heading that says sources with a few set words round it ("Our data sources", "Sources and methodology", "Where we got the numbers") may be a section of the page, so its text
# is read and only its citations are not. It is the WHOLE heading again: "Data Sources We Connect" and "How to Check References" are ordinary sections.
_FACTS = r"(?:numbers|figures|facts|data)"
LOOSE_HEAD = re.compile(rf"""(?ix)^\W*(?:\d+[.)]\s*)?(?:
      (?:(?:a|the|our|all|full|list\s+of|data|official|primary|main|key|article|page|research|medical|scientific|selected)\s+){{0,4}}(?:sources|references|citations|bibliography)
      (?:\s+(?:we\s+)?(?:used|cited|read|checked|consulted))?(?:\s*(?:,|and|&)\s*(?:our\s+)?(?:methods?|methodology|fact[ -]checks?|notes?|data|credits?|{_SW}))*
      (?:\s+(?:for|in|of|behind)\s+(?:this|the|our)\s+(?:guide|page|article|post|report|{_FACTS}))?
    | where\s+(?:we\s+(?:got|get|found|took)\s+(?:the|our|these)\s+{_FACTS}|(?:the|our|these)\s+{_FACTS}\s+(?:come|came)\s+from)(?:\s*:\s*sources)?
    )\W*$""")
# words of a sentence, which a citation never holds outside its quoted title; and the small-letter words a citation does hold
SENTENCE = re.compile(r"\b(?:[Ww]e|[Oo]ur|[Uu]s|[Yy]ou|[Yy]our|[Tt]hey|[Tt]heir|[Ii]t|[Ii]ts|I(?!\.)|is|are|was|were|be|been|has|have|had|do|does|did|will|can|should|must|not|so|then|if|before|since|until|every|each)\b")
CITE_WORDS = set("accessed retrieved checked verified updated published read viewed report survey paper working edition volume issue chapter page pages table press release dataset data archive annual monthly".split())
AUTHOR_YEAR = re.compile(r"^\W*[A-Z][\w'\u2019-]+,\s+(?:[A-Z]\.[\s-]*)+(?:(?:,|&|and|et al\.?)[\w'\u2019.,& -]*)?\((?:19|20)\d\d\b[^)]*\)")      # Roe, D. (2026). Labour markets in four towns.
QUOTED = re.compile(r"\"[^\"]+\"|\u201c[^\u201d]+\u201d")
YEARISH = re.compile(rf"\b(?:19|20)\d\d\b|\bet al\b|\bpp?\.\s*\d|\b(?:{D.MONTHS})\b")
SOURCES_LINE = re.compile(r"(?i)^\W*(?:(?:our|the|data|primary|official)\s+)?(?:sources?|references?|works cited|further reading)\W*$")
SOURCES_INLINE = re.compile(r"(?i)^\W*(?:sources?|references?|works cited|further reading)\s*:\s*\S")
REF_DEF = re.compile(r"^\s*\[[^\]]+\]:\s*\S+")
NOTE_OPEN = re.compile(r"(?i)\[\s*(?:content\s+notes?|notes?|note\s+to\s+(?:writer|editor)|editor'?s?\s+notes?|to-?do)\b")
CODE_SPAN = re.compile(r"(?<!`)(`+)(?!`)((?:(?!\n[ \t]*\n).)+?)(?<!`)\1(?!`)", re.S)
TAG = re.compile(r"<[A-Za-z/!][^<>]{0,400}>")
LINK = re.compile(r"!?\[([^\]]*)\]\([^)]{0,400}\)")
REF_LINK = re.compile(r"\[([^\]]*)\]\[[^\]]*\]")
INLINE_RAW = re.compile(r"(?is)<(code|kbd|samp|var|pre|style|script)\b[^>]*>.*?</\1\s*>")
SEPARATOR_ROW = re.compile(r"^\s*\|?[\s:|-]+\|?\s*$")


@dataclass
class Block:
    kind: str                                   # h (a heading), prose, list or table
    lines: list[tuple[int, str]]                # (line number in the file, the line's own text)
    level: int = 0                              # heading level
    sec: int = 0                                # the n-th H2 the block is under

    @property
    def text(self) -> str:
        return "\n".join(t for _, t in self.lines)

    def line_of(self, row: int) -> int:
        return self.lines[min(max(row, 0), len(self.lines) - 1)][0]


def strip_md(s: str) -> str:
    return re.sub(r"[*_`]+", "", T.LINK_RE.sub(r"\1", s)).strip()


def is_sources_heading(title: str) -> bool:
    return bool(SOURCES_HEAD.search(strip_md(title)))


def _sub_nl(rx, token: str, t: str) -> str:
    return rx.sub(lambda m: token + "\n" * m.group(0).count("\n"), t)


def _fence(l: str, list_ctx: bool):
    """The fence mark a line opens ('```' or '~~~~'), else None. A fence sits at most three spaces in, or at any depth inside a list; a backtick fence's info string
    holds no backtick (so a line that starts with a code span is not a fence)."""
    m = FENCE_OPEN.match(l)
    if not m or (len(m.group(1).expandtabs(4)) > 3 and not list_ctx):
        return None
    if m.group(2)[0] == "`" and "`" in m.group(3):
        return None
    return m.group(2)


def _blank_code(lines: list[str]) -> list[bool]:
    """Which lines are code: fenced (a fence is closed only by its own mark and length; inside a list it may be indented), a <pre>, <style> or <script> block that opens at the
    start of a line and closes later (`<pre>` named in a code span or in a sentence opens nothing), or indented four spaces after a blank line outside a list."""
    code = [False] * len(lines)
    fence, raw, list_ctx, prev_blank, prev_code = None, None, False, True, False
    for i, l in enumerate(lines):
        if fence:
            code[i] = True
            if re.match(rf"^\s*{re.escape(fence[0])}{{{len(fence)},}}\s*$", l):
                fence = None
        elif raw:
            code[i] = True
            if re.search(rf"(?i)</{raw}\s*>", l):
                raw = None
        else:
            f = _fence(l, list_ctx)
            m = RAW_OPEN.match(INLINE_CODE.sub("", l))
            if f:
                fence, code[i] = f, True
            elif m and RAW_OPEN.match(l):
                code[i] = True
                tag = m.group(1).lower()
                if not re.search(rf"(?i)</{tag}\s*>", l):
                    later = any(re.search(rf"(?i)</{tag}\s*>", x) for x in lines[i + 1:])
                    raw = tag if later else None
            elif l.strip() and re.match(r"^(?: {4}|\t)", l) and (prev_blank or prev_code) and not list_ctx:
                code[i] = True
        if not code[i]:
            if T.LIST_RE.match(l):
                list_ctx = True
            elif l.strip() and not l.startswith((" ", "\t")):
                list_ctx = False
        prev_blank, prev_code = not l.strip(), code[i]
    return code


def _citation(l: str) -> bool:
    """A list item that is written like a citation, never a sentence of the page: a link whose words are a name ("[Labour Centre report](...)"), or a year or date with a
    link, a quoted title or a name up to the first comma ("Labour Office, 3 March 2026"). When it is not clear, the item is page text and is read."""
    if AUTHOR_YEAR.match(strip_md(l)):
        return True
    rest = R.URLISH.sub(" ", T.LINK_RE.sub(" ", l))
    linked = rest != l
    rest = QUOTED.sub(" ", rest)
    if SENTENCE.search(rest):
        return False
    ws = [w for w in re.findall(r"[^\W\d_]{3,}", strip_md(rest)) if w.lower() not in D.MINOR and w.lower() not in CITE_WORDS]
    if 2 * sum(w[0].isupper() for w in ws) < len(ws):
        return False
    if not YEARISH.search(l):
        names = [w for m in T.LINK_RE.finditer(l) for w in re.findall(r"[^\W\d_]{3,}", m.group(1)) if w[0].isupper()]
        return linked and len(ws) <= 4 and (len(names) >= 2 or bool(ws) or not T.LINK_RE.search(l))
    quoted = bool(QUOTED.search(l))
    return linked or quoted or _titled(re.split(r"[,(.:]", l, maxsplit=1)[0])


def _titled(l: str) -> bool:
    """Every word of three letters or more starts with a capital (Labour Office), as a source's name does and "Check the license" does not."""
    words = [w for w in re.findall(r"[^\W\d_]{3,}", strip_md(l)) if w.lower() not in D.MINOR and not (w.islower() and w in CITE_WORDS)]
    return bool(words) and all(w[0].isupper() for w in words)


def _source_item(l: str, strict: bool = False) -> bool:
    """A line under a bare "Sources" label that is a citation (a link or address; a year, a date or "et al"; or a short title) and not page text (a run of sentences, or a long one).
    strict: under "References" or "Data sources", which are also everyday words, only a citation counts, or a short line that is written like a name."""
    if strict:
        return _citation(l) or (len(l.split()) <= 6 and not l.rstrip().endswith(".") and not SENTENCE.search(l) and _titled(l))
    if T.LINK_RE.search(l) or R.URLISH.search(l):
        return True
    if re.search(r"[a-z]{3,}[.!?]\s+[A-Z][a-z]+\s+[a-z]", l):
        return False
    if YEARISH.search(l):
        return True
    return len(l.split()) <= 6 and not l.rstrip().endswith(".")


def _inline_sources(l: str, item: bool = False) -> bool:
    """"**Sources:** Labour Office (3 March 2026)." on one line. "References: ask for two" is page text, and so is a list item such as "Source: our own catalogue"."""
    m = SOURCES_INLINE.match(strip_md(l))
    return bool(m) and (not (item or "reference" in m.group(0).lower()) or _source_item(re.sub(r"^[^:]*:[*_]*\s*", "", l), True))


def page_blocks(text: str) -> list[Block]:
    """The blocks of the draft that are page text, each with its lines."""
    raw = text.splitlines()
    body = T.body_lines(text)
    start = body[0].n - 1 if body else len(raw)
    blocks: list[Block] = []
    h1 = next((i for i, l in enumerate(raw) if re.match(r"^#\s+\S", l) and not re.match(r"(?i)^#\s+page details\b", l)), None)
    if h1 is not None and h1 < start:
        blocks.append(Block("h", [(h1 + 1, re.sub(r"^#\s+", "", raw[h1]).strip())], level=1))
    lines = raw[start:]
    code = _blank_code(lines)
    t = "\n".join("" if c else l for c, l in zip(code, lines))
    t = _sub_nl(CODE_SPAN, "\u00a7", t)
    t = re.sub(r"<!--.*?(?:-->|\Z)", lambda m: " " + "\n" * m.group(0).count("\n"), t, flags=re.S)
    lines = t.split("\n")
    skip_level, skip_list, skip_para, in_foot, foot_lazy, details, sec = None, False, False, False, False, False, 0
    loose_level, loose_item, strict, wrapping, under_line = None, False, False, False, False       # under_line: the list straight under a one-line "Sources: ..." label
    cur: Block | None = None

    def whole_item(i: int, first: str) -> str:
        """A list item with the lines that wrap under it."""
        out = [first]
        for x in lines[i + 1:]:
            if not x.strip() or T.LIST_RE.match(x) or HEAD.match(x) or x.lstrip().startswith("|"):
                break
            out.append(x.strip())
        return " ".join(out)

    def close():
        nonlocal cur
        if cur is not None:
            blocks.append(cur)
        cur = None

    for i, l in enumerate(lines):
        n = start + i + 1
        if not l.strip():
            close()
            skip_para = foot_lazy = loose_item = wrapping = False
            if under_line:
                skip_list = under_line = False
            continue
        if DETAILS_HEAD.match(l):
            close()
            details = True
            continue
        if details:
            if re.fullmatch(r"\s*---+\s*", l):
                details = False
                continue
            if not HEAD.match(l):
                continue
            details = False
        m = HEAD.match(l)
        if m:
            close()
            lvl, title = len(m.group(1)), m.group(2)
            if skip_level is not None and lvl <= skip_level:
                skip_level = None
            if skip_level is None and is_sources_heading(title):
                skip_level = lvl
            if loose_level is not None and lvl <= loose_level:
                loose_level = None
            if loose_level is None and skip_level is None and LOOSE_HEAD.search(strip_md(title)):
                loose_level = lvl
            skip_list = skip_para = in_foot = loose_item = under_line = False
            if lvl == 2:
                sec += 1
            if skip_level is None:
                blocks.append(Block("h", [(n, title)], level=lvl, sec=sec))
            continue
        if skip_level is not None:
            close()
            continue
        if in_foot:
            if l.startswith((" ", "\t")) or (foot_lazy and not REF_DEF.match(l) and not T.LIST_RE.match(l)):
                close()                                           # a footnote that wraps: its next lines are the footnote
                continue
            in_foot = False
        if REF_DEF.match(l):
            close()
            in_foot = foot_lazy = True
            continue
        if skip_para and not T.LIST_RE.match(l):
            close()
            continue
        skip_para = False
        if loose_level is not None:
            item = T.LIST_RE.match(l)
            loose_item = _citation(whole_item(i, item.group(1))) if item else loose_item
            if loose_item:
                close()
                continue
        if not T.LIST_RE.match(l) and _inline_sources(l):
            close()
            skip_para = skip_list = under_line = True             # "**Sources:** Labour Office (3 March 2026)." and what wraps under it, or the list straight under it
            strict = "reference" in l.lower()
            continue
        if SOURCES_LINE.match(strip_md(l)) and not T.LIST_RE.match(l):
            close()
            skip_list, under_line = True, False
            strict = bool(re.search(r"(?i)reference|\b(?:data|primary|official)\s", l))
            continue
        if skip_list:
            item = T.LIST_RE.match(l)
            if (item and _source_item(whole_item(i, item.group(1)), strict)) or (not item and wrapping) or l.startswith((" ", "\t", "|")):
                wrapping = True
                close()
                continue
            skip_list = False
        if l.lstrip().startswith("|"):
            close()
            if not SEPARATOR_ROW.match(l):
                blocks.append(Block("table", [(n, l)], sec=sec))
            continue
        lm = T.LIST_RE.match(l)
        if lm and _inline_sources(whole_item(i, lm.group(1)), True):
            close()
            skip_para = True                                      # "- **Sources:** Labour Office, 3 March 2026" as one item of a list
            continue
        if lm:
            close()
            cur = Block("list", [(n, lm.group(1))], sec=sec)
        elif cur is not None and cur.kind in ("prose", "list"):
            cur.lines.append((n, re.sub(r"^\s*>+\s?", "", l)))
        else:
            close()
            cur = Block("prose", [(n, re.sub(r"^\s*>+\s?", "", l))], sec=sec)
    close()
    return blocks


# ---- masking a block --------------------------------------------------------------------------------------------------------
def mask_notes(t: str) -> str:
    """[content notes: ...] and other bracketed notes, balanced and over several lines (a bracket that is a link or reference is not a note)."""
    out, pos = [], 0
    for m in NOTE_OPEN.finditer(t):
        if m.start() < pos:
            continue
        depth, end = 0, None
        for j in range(m.start(), len(t)):
            if t[j] == "[":
                depth += 1
            elif t[j] == "]":
                depth -= 1
                if depth == 0:
                    end = j + 1
                    break
        if end is None:
            end = len(t)
        elif t[end:end + 1] in ("(", "["):
            continue
        out.append(t[pos:m.start()])
        out.append(" " + "\n" * t.count("\n", m.start(), end))
        pos = end
    out.append(t[pos:])
    return "".join(out)


def mask_allow(t: str, allow) -> str:
    """The words and phrases of growth.json spelling_allow, masked: a reviewed exception holds for every rule of the language check."""
    for a in sorted((str(x) for x in allow if str(x).strip()), key=len, reverse=True):
        rx = r"(?i)(?<![\w-])" + re.escape(a.strip()).replace(r"\ ", r"\s+") + r"(?![\w-])"
        t = re.sub(rx, lambda m: " \u00a7 " + "\n" * m.group(0).count("\n"), t)
    return t


def prepare(t: str, allow=frozenset()) -> str:
    """One block's text with everything that is not ours masked, quotes still in place (quote punctuation reads them)."""
    t = mask_notes(t)
    t = _sub_nl(INLINE_RAW, " \u00a7 ", t)
    t = _sub_nl(TAG, " ", t)
    t = LINK.sub(lambda m: m.group(1) + "\n" * (m.group(0).count("\n") - m.group(1).count("\n")), t)
    t = REF_LINK.sub(r"\1", t)
    t = _sub_nl(R.URLISH, " \u00a7 ", t)
    return mask_allow(t, allow)


def plain(s: str) -> str:
    """Emphasis marks out of a block (so `**Labour**` and `_labour_` are read as words)."""
    return re.sub(r"(?<!\w)_+|_+(?!\w)|\*+", "", s)


def prepared_blocks(text: str, allow=frozenset()):
    """(block, prepared text with its quotes, the same with quotes masked) for each block of the draft."""
    for b in page_blocks(text):
        prep = prepare(b.text, allow)
        yield b, prep, plain(R.mask_quotes(prep))


def masked_text(text: str, allow=frozenset()) -> str:
    """The draft's page text, quotes and everything else that is not ours masked, one string (growth words --cluster reads it)."""
    return "\n".join(m for _, _, m in prepared_blocks(text, allow))
