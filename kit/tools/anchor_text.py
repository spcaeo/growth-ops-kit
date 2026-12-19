"""Anchor text: the words a reader clicks (kit 3.9.0; issue 140). Library only, no network, no reading of files.

One set of functions that three places share, so they cannot disagree about what a good anchor is:
  growth research anchors   the links of a page draft (research_anchors.py), also run by growth research reader
  growth link_map suggest   the anchors the planner proposes (adapters/nextjs/link_map.py): a candidate that fails here is dropped or re-picked
  growth techseo (LNK-04)   the built page: a fragment anchor is a WARN there too

THE FIVE CHECKS an anchor must pass (rules 89 and 90; playbook internal-linking part E):
  1. contextual relevance   the sentence already talks about the target; the link is not forced
  2. search intent          the words say what the reader gets (a service, a price, a how-to), and the target is that kind of page
  3. keyword relevance      the words come from what people search for the target (its title, H1 or core search)
  4. natural readability    the anchor reads as part of the sentence and is not a cut-off fragment
  5. destination relevance  the target delivers what the words promise (not a review when the page is a service, not "Rivet" when the page is PHP)
This library does what a machine can do for checks 2 to 5 (levels below). Check 1 and the rest of 2 and 5 are a reader's: kit/checklists/draft-review.md.

THE FOUR ANCHOR TYPES (the target's "core" is its core search when known, else its title or H1, without the site's name and without filler words
such as "services" or "guide"; compared as stemmed content words):
  exact          the anchor's words are the core's words and nothing else: "Rivet development services" for a page titled "Rivet Development Services"
  long-tail      five or more words that still share a core word and add a scope: "Rivet development for subscription startups"
  partial        shares at least half of the core's words, with more words around them or fewer of them: "outsourcing Rivet development", "Rivet"
  contextual     shares less than half of the core's words: it reads as part of the sentence and points to the topic: "a team that has shipped billing before"
Vary them (rule 89): a page's links should not all be exact.

THE LEVELS
  problem  a fault no honest page could have: an empty anchor, or one of the fixed generic phrases ("click here", "step by step", "this page", "read more",
           "learn more", "our guide", ...) that is not the target's own name; "click ..." as an instruction; "our guide covers ..." wording that holds the link or
           points at it; the same words going to two different pages. `growth research reader` fails on these.
  warning  needs a person's eye: anything found by a pattern (a verb phrase such as "support your app", a clause that stops on a small word, small words only),
           and each of them stays quiet when the anchor shares a topic word with the target's title, H1 or address; no word shared with the target's
           title; a promise the target is not (a review, a price, a guide, developers to hire); a proper name the target never says; the same words to the
           same page on several pages of a cluster.
  note     for information: a one-word anchor (fine when it IS the target's name), a target that is not known offline ("target not known, check by reading").
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

# ---- words ------------------------------------------------------------------------------------------------------------------
SMALL = set("""a an the and or but nor so yet of to in on at by for with from into onto over under about as is are was were be been being am it its this that these those
there their them they you your we our us he she his her i me my do does did done have has had having can could will would shall should may might must not no
if then than when where which who whom whose what why how also just only any all each every both either neither such very more most less much many some other another
same own out up down off again once here per via vs""".split())
# filler that names no topic when it is all there is: "our complete guide", "read more here", "step by step"
FILLER = set("""guide guides page pages post posts article articles blog resource resources link links step steps tip tips way ways thing things read learn click tap see check
visit view find more here our full complete ultimate comprehensive detailed website site get go continue next previous back overview info information details""".split())
# words every title carries and no title is "about": they never count as a shared topic word
NOISE = set("""service services company companies agency agencies guide guides best top complete ultimate how what why when who which page pages blog article articles post
posts online near free new your our official home welcome""".split())
GENERIC = {"guide", "article", "post", "blog", "resource", "resources", "tutorial", "click here", "here", "read more", "learn more", "more", "this", "this page", "this post", "this article", "this guide", "this link", "this one",
           "link", "the link", "the page", "the post", "the article", "the guide", "our page", "our post", "our article", "our guide", "our blog", "our website",
           "our site", "step by step", "see more", "see here", "find out more", "more info", "more information", "more details", "details", "continue",
           "keep reading", "read on", "read the guide", "read the article", "check it out", "check this out", "go here", "right here", "tap here", "view more",
           "click", "go", "view", "page", "website", "site", "it", "that", "here s how", "learn how", "see how", "full guide", "the full guide", "our full guide",
           "the complete guide", "our complete guide", "this blog post", "this blog", "this resource", "this checklist", "this template"}
ENDS_OPEN = {"the", "a", "an", "of", "to", "and", "or", "with", "for", "from", "your", "our", "their", "is", "are", "that", "as", "but"}
CLAUSE_END = {"is", "are", "for", "with", "to", "from", "at", "in", "on", "do", "does"}      # may end an anchor that is a question or a "we" clause: "what a discovery phase is", "who it is for"
WH = {"what", "who", "how", "where", "why", "when", "which", "we", "you", "it"}
# honest anchors that are small words or filler on purpose: menu-like phrases, and "all posts" / "view all" for an index page
NAV_OK = re.compile(r"^(?:home|homepage|who we are|what we do|how we work|about us|about me|our work|our team|our story|our services|our process|why us|why choose us|meet the team|get in touch|"
                    r"(?:(?:view|see|browse|read)\s+)?all(?:\s+(?:the\s+)?[\w-]+)?|(?:the\s+)?(?:latest|recent|older|newer|more)\s+(?:posts|articles|stories|news|guides|updates))$")
STARTS_OPEN = {"and", "or", "but", "nor", "to", "of", "so", "then"}
VERBS = set("""support grow build scale improve manage launch ship start run fix boost speed create make get hire use try find keep save protect secure
test review audit maintain upgrade migrate move plan write design develop code deploy handle power take turn help""".split())
PLAIN_ADJECTIVES = {"growing", "new", "existing", "current", "own", "whole", "entire", "live"}          # "support your growing app" says no more than "support your app"
DETERMINERS = {"your", "our", "the", "a", "an", "my", "their", "this", "that", "these", "those", "its"}
FILLER_NOUNS = set("""app apps site sites website websites business businesses team teams product products project projects code idea ideas startup startups
company software platform system systems work stack""".split())
_OBJ = r"(?:call|demo|consultation|consult|quote|meeting|appointment|session|slot|visit|trial|estimate|callback|tour|proposal|audit|walkthrough|chat|time|spot|seat|place)s?"
_MOD = r"(?:(?:free|quick|short|\d+[- ]minute|discovery|strategy|project|sales|intro|introductory|technical|product|onboarding|consulting|initial|no[- ]obligation|personal|custom|live|private)\s+){0,3}"
# a button asks for something: it needs its object (a call, a demo, a quote). "claim management software" and "schedule maker" are page names, not buttons.
CTA = re.compile(r"(?i)^(?:book|schedule|request|claim|reserve|arrange|start|get|try|take)\s+(?:a|an|your|my|the|our|this)?\s*" + _MOD + _OBJ + r"(?:\s+(?:now|today|with us|with an expert))?$"
                 r"|^(?:get|start)\s+(?:started|going|free|now|today)$|^(?:try|start)\s+(?:it\s+|for\s+)?free$|^(?:talk|speak|chat)\s+(?:to|with)\s+(?:an?\s+|our\s+|the\s+|one\s+of\s+our\s+)?(?:(?:sales|support|technical|product|engineering|friendly|senior|real|local)\s+)*(?:experts?|specialists?|sales|human|team|engineers?|advisors?|consultants?|developers?|us|someone|people|staff|professionals?)$"
                 r"|^(?:contact|email|call|hire|message|text|ask)\s+(?:us|sales|me|now|an expert|our team)$|^get in touch$|^contact$|^sign[ -]?up(?:\s+(?:free|now|today|here))?$"
                 r"|^(?:apply|shop|buy|order|donate|book|enroll|enrol|register|call|subscribe)\s+(?:now|today|online|here)$|^(?:book|reserve)\s+(?:a|your)\s+(?:table|room|seat|place)$|^ask\s+(?:us\s+)?a\s+question$|^get\s+directions$"
                 r"|^join\s+(?:the\s+|our\s+)?(?:waitlist|waiting list|newsletter|community|list)$|^subscribe(?:\s+(?:now|today|to our newsletter|free))?$|^download\s+(?:the|our|your|a)\s+\w+$")

# the wording that points at a page instead of saying what is on it (the writer talks about "our guide" instead of the subject)
_GAP = (r"(?:(?!(?:the|a|an|each|every|this|that|has|have|is|are|was|were|your|my|their|its|no|one|another|any|some)\b)(?![\w'’-]*['’]s?\s)[\w'’-]+\s+){0,3}?")
# up to 3 words between "our" and the page noun, and none of them an article, a determiner, a possessive ("client's") or a verb:
# "our audit the page has" and "our client's checkout page shows" are not "our page has"
_GUIDE = r"(?:guide|article|post|blog post|checklist|tutorial)"                                    # the forms the issue quotes: a PROBLEM
_PAGE = r"(?:page|walkthrough|resource|breakdown|overview)"                                         # "page" wording: a WARNING, a PROBLEM only when the link is what the phrase points at
_VERB = r"(?:explains?|covers?|describes?|walks?|shows?|details?|outlines?|lists?|goes|breaks|answers?|compares?|gives|provides|looks|notes|says|discusses|explores|tells|teaches|helps)"
_AUX = r"(?:(?:also|will|can|then|only|briefly|fully|clearly|further|even|always|just|now|both)\s+)*"          # "our guide will show you", "our page also explains"
_TO = r"(?:on|to|about|for|of)\b(?!\s+(?:your|my|his|her|their|its|our)\b)"                          # "our post to your door" is not "our post to <subject>"


def _wording(noun: str, gap: str = _GAP) -> list[str]:
    return [r"(?i)\bour\s+" + gap + noun + r"(?:\s+" + _TO + r"(?:\s+[\w'’-]+){0,5}?)?\s+" + _AUX + _VERB + r"\b",
            r"(?i)\b(?:in|from|see|read|check out|visit|via|per|consult)\s+our\s+" + gap + noun + r"\s+" + _TO,
            r"(?i)\b(?:see|read|check out|visit)\s+our\s+" + gap + noun + r"\b",
            r"(?i)\b(?:explained|covered|described|compared|listed|detailed|outlined|discussed|answered|summed up)\s+in\s+our\s+" + gap + noun + r"\b",
            r"(?i)\bas\s+our\s+" + gap + noun + r"\s+(?:notes|says|explains|shows|describes|states|points out)\b",
            r"(?i)\b(?:take\s+a\s+)?look\s+at\s+our\s+" + gap + noun + r"\b",
            r"(?i)\b(?:cover|covers|covered|explain|explains|explained|describe|described|list|listed|show|shown|walk through|walked through)\b(?:\s+[\w'’-]+){1,6}?\s+in\s+our\s+" + gap + noun + r"\b"]


# A PROBLEM only when the link is inside the phrase or is what it points at, else a WARNING: in "our month-end checklist covers the bank, the ledger and the
# [payroll run]" the link is fine. "Our guide shows you the old town" is a person at work (a tour guide): a WARNING at most.
NARRATION = [re.compile(r) for r in _wording(_GUIDE)] + [re.compile(r"(?i)\bin\s+our\s+" + _GAP + r"(?:guide|article|post|blog post|tutorial)\s*:")]        # "prices are in our guide: [X]"
PERSON = re.compile(r"(?i)^our\s+" + _GAP + r"guides?\s+" + _AUX + _VERB + r"$")
# "our pricing page explains [what a module costs](...)" and "see our page on [Rivet upgrades](...)" are the issue's own examples: a PROBLEM only when the link is
# inside the phrase or is what it points at; the same words around a link that is somewhere else in the sentence are only a WARNING
NARRATION_PAGE = [re.compile(_wording(_PAGE)[0]), re.compile(r"(?i)\b(?:in|from|see|read|check out|visit|via|per|consult)\s+our\s+page\s+" + _TO)]
NARRATION_SOFT = [re.compile(r) for r in _wording(_PAGE)]


def norm(s: str) -> str:
    """Lower case, no markdown, no punctuation (a hyphen is a space): the form anchors are compared in. Any script (letters of every language stay),
    and "C++" and "C#" stay different words from "C"."""
    s = unicodedata.normalize("NFC", s or "")
    s = re.sub(r"(?<!!)\[([^\]]*)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"[*_`]+", "", s).lower().replace("\u2019", "'")
    s = re.sub(r"'s\b|'", "", s)
    s = re.sub(r"(?<=[a-z0-9])(\++)", lambda m: " plus" * len(m.group(1)) + " ", s)
    s = re.sub(r"(?<=[a-z0-9])#", " sharp ", s)
    s = re.sub(r"(?<![\w.])\.(?=[a-z])", " dot ", s)
    return re.sub(r"\s+", " ", re.sub(r"[\W_]+", " ", s)).strip()


def stem(w: str) -> str:
    """A light stem, enough for developer / development / developers to agree: plural, -ing, -ed, -ment, -er, a trailing e. Never under 3 letters."""
    w = w.lower()
    if w.endswith("ies") and len(w) > 4:
        w = w[:-3] + "y"
    for suf in ("ments", "ment", "ers", "ing", "ed", "er", "es", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 3 and not (suf == "s" and w.endswith(("ss", "us", "is"))):
            w = w[:-len(suf)]
            break
    if w.endswith("e") and len(w) > 3:
        w = w[:-1]
    return w


_STEMMED_SMALL = {stem(w) for w in SMALL}


def words(s: str) -> list[str]:
    return norm(s).split()


def topic_words(s: str, drop=NOISE) -> list[str]:
    """The stemmed content words of a text: no small words, no digits, none in `drop` (default: the words every title carries)."""
    dropped = {stem(w) for w in drop}
    return [st for w in words(s) if w not in SMALL and not w.isdigit() and (len(w) > 1 or not w.isascii()) and (st := stem(w)) not in dropped]


def strip_site_name(title: str) -> str:
    """A title without the site's name after a bar or a dash ("Rivet Development | Acme Studio")."""
    t = re.split(r"\s+[|–—]\s+|\s+-\s+|\s*::\s*", (title or "").strip())
    return t[0].strip() if t and t[0].strip() else (title or "").strip()


# ---- what the target is ----------------------------------------------------------------------------------------------------
@dataclass
class Target:
    """What is known offline about a link's destination. `source` says where the title came from (cluster draft, inventory, link graph, slug)."""
    path: str = ""
    title: str = ""
    h1: str = ""
    core: str = ""                      # the core search (BRIEF.md "Core search" row, or the planner's own search phrase) when known
    source: str = ""
    extra: list[str] = field(default_factory=list)

    def texts(self) -> list[str]:
        """Every text the target says about itself, without the site's name."""
        out = [strip_site_name(t) for t in (self.title, self.h1, self.core) if t]
        slug = re.sub(r"[-_]+", " ", (self.path or "").rstrip("/").rsplit("/", 1)[-1])
        if slug.strip() and not re.fullmatch(r"[\d ]*", slug):
            out.append(slug)
        return out + list(self.extra)

    @property
    def known(self) -> bool:
        """True when a real title, H1 or core search is known. The words of the address alone are not enough to judge a promise: "target not known, check by reading"."""
        return any(t.strip() for t in (self.title, self.h1, self.core, *self.extra))

    def label(self) -> str:
        return strip_site_name(self.h1 or self.title or self.core) or (self.path or "")

    def core_words(self) -> list[str]:
        """The stemmed words the page is about: the core search, else the H1, else the title, else the address slug."""
        for t in (self.core, self.h1, self.title):
            w = topic_words(strip_site_name(t))
            if w:
                return list(dict.fromkeys(w))
        w = topic_words(self.texts()[-1]) if self.texts() else []
        return list(dict.fromkeys(w))


def all_target_words(t: Target) -> set[str]:
    """Every content word any text of the target holds (title, H1, core, address words), noise kept out unless nothing else is left."""
    w = {x for s in t.texts() for x in topic_words(s)}
    return w or {stem(x) for s in t.texts() for x in words(s) if x not in SMALL}


# ---- one anchor ------------------------------------------------------------------------------------------------------------
def is_cta(anchor: str) -> bool:
    return bool(CTA.search(norm(anchor)))


def fragment_finding(anchor: str, target: Target | None = None) -> tuple[str, str] | None:
    """("problem" | "warning", why) when the anchor looks like a fragment, else None.
    A PROBLEM only when no honest page could have that anchor: it is empty, or one of the fixed generic phrases ("click here", "step by step", "this page",
    "read more", ...), or "click ..." with no page of that name. Everything found by a pattern (a verb phrase, a clause that stops on a small word, small words only,
    filler only) is a WARNING, and stays quiet when the anchor shares a topic word with the target's title, H1 or address, or is the page's own name."""
    n = norm(anchor)
    if not n:
        return "problem", "the anchor is empty"
    ws = n.split()
    shown = anchor.strip()
    caps = {t.lower() for t in re.findall(r"\b[A-Z]{2,}\b", anchor)}                          # "the US", "IT services": capitals make a small word a name
    small = lambda w: w in SMALL and w not in caps                                          # noqa: E731
    bare = lambda t: re.sub(r"^(?:our|the)\s+(?=\S)", "", t)                                 # noqa: E731
    own = bool(target) and bare(n) in {bare(norm(strip_site_name(t))) for t in target.texts()}      # "About" for /about, "our blog" for the blog page: the page's own name
    own = own or bool(target) and bare(n) == "blog" and any(norm(strip_site_name(t)).endswith(" blog") for t in (target.title, target.h1))      # "The Fernway Blog" at /news
    topic = set(topic_words(anchor, drop=())) | {stem(w) for w in ws if w in caps}
    filler_nouns = {stem(w) for w in FILLER_NOUNS}                                         # "app" in "support your app" and in "App Maintenance" is not a shared topic
    shares = bool(target) and bool((topic - filler_nouns) & all_target_words(target))
    every = {stem(w) for t in (target.texts() if target else []) for w in words(t)}
    inside = bool(target) and bool(every) and all(stem(w) in every for w in ws)             # every word of the anchor is a word of the page's title or address
    quiet = own or shares or inside
    # a generic phrase is excused only when it is the page's whole name. When every word of it is a word of the title ("the complete guide" -> "Rivet Hosting:
    # The Complete Guide"), or it is a "read ..." call and the title begins with that verb ("read more" -> "Read the Blog"), it is a warning: honest, and still
    # silent about the topic. Sharing some other word is not enough: "this page" -> "Page Speed Audits" is a problem.
    lead_verb = bool(target) and ws[0] in ("read", "see", "learn", "view", "visit", "explore", "browse") and any(norm(strip_site_name(t)).startswith(ws[0] + " ") for t in target.texts())
    if n in GENERIC and (inside or lead_verb) and not own:
        return "warning", f"'{shown}' is a generic link phrase: the page's title holds the words, but they do not say what the page is about"
    if n in GENERIC and not own:
        return "problem", f"'{shown}' is a generic link phrase: it says nothing about the page it opens"
    if re.match(r"(?:click|tap)(?:\s+(?:here|this|the|to|on|below|above|it|now|and))?\b", n) and (len(ws) == 1 or ws[1] in ("here", "this", "the", "to", "on", "below", "above", "it", "now", "and")) and not quiet:
        return "problem", f"'{shown}' tells the reader to click instead of saying what is behind the link"
    if 3 <= len(ws) <= 6 and ws[0] in VERBS and ws[1] in DETERMINERS and ws[-1] in FILLER_NOUNS | SMALL and all(w in FILLER_NOUNS | PLAIN_ADJECTIVES or small(w) for w in ws[2:]):
        # "support your app": what the reader wants to do, not the name of what is on offer. A page called "App Maintenance and Support" shares its words but is
        # not a "support your app" page. Quiet only for the page's own name, the whole phrase inside the title, or a title that uses the verb as a verb
        # ("How to Build an App", "Build an App in a Week")
        verb_first = target is not None and any(re.match(r"(?:(?:how|ways?|steps?)\s+to\s+|to\s+)?" + re.escape(ws[0]) + r"\b", norm(strip_site_name(t))) or f" to {ws[0]} " in f" {norm(t)} "
                                                for t in target.texts())
        if own or inside or verb_first:
            return None
        label = f" (the page is '{target.label()}')" if target and target.known else ""
        return "warning", f"'{shown}' is a verb phrase, what the reader wants to do, and not the name of the page{label}: link the offering's own name"
    if quiet or NAV_OK.match(n):
        return None
    if all(small(w) for w in ws):
        return "warning", f"'{shown}' is only small words and says nothing about the page"
    if ws[0] in STARTS_OPEN and len(ws) > 1 and ws[:2] != ["to", "do"]:
        return "warning", f"'{shown}' starts in the middle of a phrase (a fragment): link the words that name the page"
    if ws[-1] in ENDS_OPEN and len(ws) > 1 and not (ws[-1] in CLAUSE_END and WH & set(ws)):
        return "warning", f"'{shown}' stops in the middle of a phrase (a fragment): link the words that name the page"
    if all(small(w) or w in FILLER for w in ws):
        return "warning", f"'{shown}' is only filler words: it names no topic"
    return None


def fragment_reason(anchor: str, target: Target | None = None) -> str | None:
    """The why of fragment_finding at either level, or None."""
    f = fragment_finding(anchor, target)
    return f[1] if f else None


def shared_words(anchor: str, target: Target) -> list[str]:
    """The stemmed topic words the anchor and the target's title, H1 or core search both hold."""
    a = set(topic_words(anchor))
    if a:
        return sorted(a & all_target_words(target))
    every = {stem(w) for t in target.texts() for w in words(t)}                  # only small words in the anchor ("About"): the page's own name counts
    return sorted({stem(w) for w in words(anchor)} & every)


def _plain_spans(sentence: str) -> tuple[str, list[tuple[int, int]]]:
    """The sentence as plain text, and where each link's words sit in it."""
    out, spans, pos = [], [], 0
    sentence = re.sub(r"\s+", " ", sentence or "")
    for m in re.finditer(r"(?<!!)\[([^\]]*)\](?:\([^)]*\)|\[[^\]]*\])|<a\b[^>]*>(.*?)</a>", sentence, re.I):
        inner = m.group(1) if m.group(1) is not None else m.group(2)
        out.append(sentence[pos:m.start()])
        start = sum(len(x) for x in out)
        out.append(inner)
        spans.append((start, start + len(inner)))
        pos = m.end()
    out.append(sentence[pos:])
    text = "".join(out)
    clean = re.sub(r"[*_`]+", "", text)
    if len(clean) != len(text):                                   # emphasis marks shift the spans: take them out of both
        text, spans = _unmark(text, spans)
    return text, spans


def _unmark(text: str, spans):
    keep = [i for i, ch in enumerate(text) if ch not in "*_`"]
    new = {old: n for n, old in enumerate(keep)}
    fix = lambda i: next((new[j] for j in range(i, len(text)) if j in new), len(keep))      # noqa: E731
    return "".join(text[i] for i in keep), [(fix(a), fix(b)) for a, b in spans]


def _points_at_link(text: str, spans, m, anchor: str | None, stops: str = ",;:.") -> bool:
    """True when a link sits inside the matched phrase or is what it points at (starts within two words after it, with none of `stops` between). No links in the sentence: True.
    A phrase that ends on the page noun ("listed in our release checklist") points at a link only through "on", "to", "about", "for", "of" or a colon: in "listed in our
    release checklist include [load testing]" the link is the subject itself."""
    ends_on_noun = re.search(r"(?i)\b(?:" + _GUIDE + "|" + _PAGE + r")$", m.group(0))
    if not spans:
        return True
    if anchor:
        mine = [sp for sp in spans if norm(text[sp[0]:sp[1]]) == norm(anchor)]
        spans = mine or spans
    for s0, e0 in spans:
        if s0 < m.end() and e0 > m.start():
            return True
        if s0 >= m.end() and ends_on_noun and not re.fullmatch(r"(?i)\W*(?:(?:on|to|about|for|of)\b[^,;.]*)?", text[m.end():s0]):
            continue
        if s0 >= m.end() and len(re.findall(r"[\w'’-]+", text[m.end():s0])) <= 2 and not set(stops) & set(text[m.end():s0]):
            return True
    return False


def wording_finding(sentence: str, anchor: str | None = None) -> tuple[str, str] | None:
    """("problem" | "warning", the words) for wording that talks ABOUT a page instead of saying what is on it, or None.
    A PROBLEM: the forms the issue quotes about a guide, article, post, checklist or tutorial ("compared in our guide to X", "our guide covers X"), and
    "our pricing page explains X" / "see our page on X", when the link is inside that phrase or is what it points at (`anchor` says which link).
    A WARNING: the same words round a link that is somewhere else in the sentence, "our guide shows you ..." (it may be a person), and any other wording of
    the kind about a page ("see our booking page", "listed in our price overview")."""
    text, spans = _plain_spans(sentence)
    soft = None
    for rx in NARRATION:
        for m in rx.finditer(text):
            person = PERSON.match(m.group(0)) and re.match(r"\s+(?:you|us|them|him|her|me|everyone|visitors|guests|groups?)\b", text[m.end():], re.I)
            if not person and _points_at_link(text, spans, m, anchor, ",;."):              # "see our guide: [what it costs]"
                return "problem", m.group(0)
            soft = soft or m.group(0)
    for rx in NARRATION_PAGE:
        for m in rx.finditer(text):
            if _points_at_link(text, spans, m, anchor):
                return "problem", m.group(0)
    if soft:
        return "warning", soft
    for rx in NARRATION_SOFT:
        m = rx.search(text)
        if m:
            return "warning", m.group(0)
    return None


def banned_wording(sentence: str, anchor: str | None = None) -> str | None:
    """The wording of wording_finding when it is a PROBLEM, else None."""
    f = wording_finding(sentence, anchor)
    return f[1] if f and f[0] == "problem" else None


# ---- the promise an anchor makes ---------------------------------------------------------------------------------------------
def plain(w: str) -> str:
    """A word with its plural s taken off and nothing else (developers -> developer, but development stays): kinds are compared by whole words, because
    stem() makes developer and development the same word, which is right for a shared topic and wrong for "this is a hire page"."""
    w = w.lower()
    return w[:-1] if w.endswith("s") and not w.endswith(("ss", "us", "is")) and len(w) > 3 else w


def _st(*ws: str) -> set[str]:
    return {plain(w) for w in ws}


KINDS = {
    "review": (_st("review", "reviews", "audit", "audits"), _st("review", "audit", "assessment", "inspection", "evaluation", "critique")),
    "pricing": (_st("pricing", "price", "prices", "cost", "costs", "rates", "fees"), _st("pricing", "price", "cost", "rates", "rate", "fee", "fees", "quote", "budget", "plans", "packages")),
    "guide": (_st("guide", "tutorial", "handbook", "walkthrough", "how-to"), _st("guide", "how", "tutorial", "what", "checklist", "tips", "handbook", "learn", "explained", "steps",
                                                                                    "ways", "mistakes", "vs", "versus", "best", "basics", "introduction", "101", "explain", "why")),
    "checklist": (_st("checklist", "template", "cheatsheet"), _st("checklist", "template", "cheat", "list", "steps", "worksheet")),
    "hire": (_st("developers", "engineers", "programmers", "freelancers"), _st("hire", "hiring", "developer", "developers", "engineer", "engineers", "programmer", "programmers",
                                                                                "freelance", "freelancer", "dedicated", "staff", "augmentation", "outsourcing", "outsource", "team",
                                                                                "talent", "recruit", "recruiting", "consultant", "consultants", "experts", "expert")),
}


def kind_promises(anchor: str, target: Target) -> list[str]:
    """Page kinds the anchor names that the target does not say it is: a "review" anchor for a consulting page, a "pricing" anchor for a service page.
    Mechanical only where it is safe: the target's own title, H1, core search and slug are the evidence, and a target that is not known says nothing."""
    if not target.known:
        return []
    a = re.sub(r"(?i)\bcost[ -](?:effective|efficient|saving|savings)\b", " ", norm(anchor))
    aw = {plain(w) for w in a.split()}
    tw = {plain(w) for s in target.texts() for w in words(s)}
    out = []
    for kind, (anchor_ws, target_ws) in KINDS.items():
        if aw & anchor_ws and not tw & target_ws:
            out.append(kind)
    if re.search(r"\bhow to\b", a) and "guide" not in out and not tw & KINDS["guide"][1]:
        out.append("guide")
    return out


def unsaid_names(anchor: str, target: Target, at_start: bool = False, ignore=()) -> list[str]:
    """Capitalised names in the anchor ("Rivet") that the target never says, while it does share another word with the anchor: the anchor promises
    something more specific than the page is. Skipped for title-case anchors and for the anchor's first word at the start of a sentence."""
    raw = re.sub(r"(?<!!)\[([^\]]*)\]\([^)]*\)", r"\1", anchor or "")
    raw = re.sub(r"[*_`]+", "", raw)
    toks = re.findall(r"[A-Za-z][\w'’-]*", raw)
    if not target.known or len(toks) < 2 or len(toks) > 5:
        return []
    caps = [i for i, t in enumerate(toks) if (t[0].isupper() or t.isupper()) and t.lower() not in SMALL]
    if len(caps) * 10 >= len([t for t in toks if t.lower() not in SMALL]) * 6 and len(caps) >= 3:
        return []                                                # title case: every word is a capital
    tw = all_target_words(target) | {stem(w) for s in target.texts() for w in words(s)}
    if not [w for w in topic_words(raw) if w in tw]:
        return []                                                # nothing shared: the no-shared-word warning covers it
    out = []
    for i in caps:
        if i == 0 and at_start:
            continue
        low = toks[i].lower().removesuffix("'s").removesuffix("’s")
        if stem(low) not in tw and low not in NOISE | FILLER and low not in {w.lower() for w in ignore}:
            out.append(toks[i])
    return out


def anchor_type(anchor: str, target: Target | None) -> str:
    """exact | long-tail | partial | contextual for a link to a target; "unknown" when the target's words are not known (see the module docstring)."""
    if not target or not target.known:
        return "unknown"
    a = list(dict.fromkeys(topic_words(anchor)))
    core = target.core_words()
    if not core:
        return "unknown"
    overlap = [w for w in a if w in core]
    if a and set(a) == set(core):
        return "exact"
    if len(words(anchor)) >= 5 and overlap:
        return "long-tail"
    if overlap and len(overlap) * 2 >= len(core):
        return "partial"
    return "contextual"


# ---- all the checks on one anchor ------------------------------------------------------------------------------------------
@dataclass
class Finding:
    level: str                          # problem | warning | note
    code: str                           # fragment | one-word | no-shared-word | promise | name-unsaid | narration | target-unknown | repeat | two-targets
    message: str


def suggest_fix(target: Target | None) -> str:
    """The words to link instead: the target's own name, when it is known."""
    if target and target.known:
        return f' Fix: link words from the sentence that name the page, for example "{target.label()}" (or a search phrase of the page).'
    return " Fix: link the words that name what the reader gets on that page."


def check_anchor(anchor: str, target: Target | None, sentence: str = "", at_start: bool = False, ignore=()) -> list[Finding]:
    """Every finding for one link: the anchor, its target (None or not known: said so) and the sentence it sits in. Order: problems first.
    `ignore`: words that are the site's own name (the brand): "Orchard's scheduling software" may name the brand without the page saying it."""
    target = target or Target()
    out: list[Finding] = []
    n_words = len(words(anchor))
    ff = fragment_finding(anchor, target)
    frag = ff[1] if ff else None
    if ff:
        out.append(Finding(ff[0], "fragment", ff[1] + "." + suggest_fix(target)))
    wf = wording_finding(sentence, anchor) if sentence else None
    if wf:
        out.append(Finding(wf[0], "narration", f"the sentence says '{wf[1]}': it talks about the page instead of saying what is on it. "
                           "Fix: put the page's subject in the sentence and link its name, for example \"Rivet upgrades are priced by the module ([...](/...))\"."))
    if frag:
        return out
    if NAV_OK.match(norm(anchor)):
        return out                                                  # "who we are", "all posts": menu-like words that are honest for an about page or an index
    if n_words == 1:
        if target.known and not shared_words(anchor, target):
            out.append(Finding("warning", "no-shared-word", f"'{anchor.strip()}' is one word and shares no word with the page's title or H1 ('{target.label()}')." + suggest_fix(target)))
        else:
            out.append(Finding("note", "one-word", f"'{anchor.strip()}' is one word: fine when it is the page's own name or topic"))
    elif target.known and not shared_words(anchor, target):
        out.append(Finding("warning", "no-shared-word", f"'{anchor.strip()}' shares no topic word with the page's title or H1 ('{target.label()}'). A sentence's own words can be right: "
                           "read the sentence and the page, and keep it only if the reader gets what the words promise." + suggest_fix(target)))
    for kind in kind_promises(anchor, target):
        out.append(Finding("warning", "promise", f"'{anchor.strip()}' names a {kind} page, but the page's title and H1 ('{target.label()}') do not say it is one: "
                           "make the words say what the page is, or link a page that is."))
    names = unsaid_names(anchor, target, at_start, ignore)
    if names:
        out.append(Finding("warning", "name-unsaid", f"'{anchor.strip()}' names {', '.join(names)}, which the page's title and H1 ('{target.label()}') never say: the reader expects it. "
                           "Link the words the page does say."))
    return out


def repeat_key(anchor: str) -> str:
    """The form two anchors are compared in to say they are the same words: case, punctuation and a plural s do not matter; "app development" and
    "app developers" are different words, and so are "C++" and "C#"."""
    return " ".join(plain(w) for w in words(anchor))
