"""Word lists for the language check on drafts (`growth words`, rule 93). Data only; no network.

Every list here is short on purpose: a FAIL rule must never fire on correct US English, so a pattern is in only when it is
wrong nearly every time. The spelling list is not here: it is gatelib/spelling.py, the one list rule 93 uses on built pages.
"""
from __future__ import annotations

import re

MONTHS = ("Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?")
MONTH_NAMES = {"jan": "January", "feb": "February", "mar": "March", "apr": "April", "may": "May", "jun": "June", "jul": "July",
               "aug": "August", "sep": "September", "oct": "October", "nov": "November", "dec": "December"}
DATE_PREPOSITIONS = r"(?:on|by|until|till|before|since|from|after|through|between|and|to)"

# British wording that is wrong in a US page nearly every time: (pattern, what to say). Every pattern is matched without regard to case.
# "saving" as a verb ("saving time"), "the cover" as a noun (a book cover, a cover letter) and "goes on to" are right, so each pattern
# says what it needs around the word.
SAVING_NOT_NOUN = r"(?!s\b|\s+(?:time|money|energy|costs?|effort|face|grace|throw|account|plan|goal|for|on|up|you|us|them|it|your|our|their|a|an|the|that|of|measures?|strateg(?:y|ies)|tips?|ideas?|hacks?|methods?|features?|mode|rates?|targets?|ratio|habits?|\$|\d))"
def _case(old: str, new: str) -> str:
    return new.capitalize() if old[:1].isupper() else new


def _handle(m) -> str:
    return {"cope": "handle", "copes": "handles", "coped": "handled", "coping": "handling"}[m.group(1).lower()] + " "


DETERMINERS = r"(?:the|a|an|your|our|their|his|her|its|my|this|that|these|those|each|every|top|some|any)"
AGREE_SUBJECTS = {"experts", "doctors", "everyone", "everybody", "most", "many", "all", "scientists", "researchers", "analysts", "critics", "studies",
                  "economists", "people", "lawyers", "engineers", "reviewers", "sides", "who"}
CLAUSE_VERB = re.compile(r"(?i)\b(?:is|are|was|were|will|would|can|could|should|must|may|might|has|have|had|does|do|did|comes|makes|saves|works|matters|means|looks|seems|takes)\b")


def _agree_guard(m, text) -> bool:
    """True when "agree the ..." is the British verb-and-object ("agree the plan"). False for a clause ("agreed the deal was fair": right in US English)
    and for a subject that is a group of people who share a view ("experts agree the best time is")."""
    before = re.findall(r"[A-Za-z']+", text[max(0, m.start() - 40):m.start()])[-2:]
    if any(w.lower() in AGREE_SUBJECTS for w in before):
        return False
    rest = re.split(r"[.;!?\n]", text[m.end():m.end() + 90])[0].split()[:7]
    return not CLAUSE_VERB.search(" ".join(rest))


def _saving(f: str) -> str:
    return _case(f, "savings") if re.match(r"(?i)an?\s+saving$", f) else f + "s"


# (pattern, fix of the found words, optional guard(match, text) -> True when it is a fault)
BRITISH = [
    (r"\bagree(?:s|d)?\s+(?:the|a|an|what|your|our|their|terms|prices?|plans?)\b", lambda f: re.sub(r"^(\w+)\s+", r"\1 on ", f), _agree_guard),
    (r"\b(?:a|an|the|any|no|real|net|actual|possible|potential|claimed|promised|annual|monthly|yearly|total|overall|offshore)\s+saving\b" + SAVING_NOT_NOUN,
     _saving, None),
    (r"\b(?:no|without|any|enough|adequate|sick|holiday|absence|annual[ -]leave|staff|emergency)\s+cover\b(?!\s+(?:letters?|stor(?:y|ies)|pages?|art|image|photos?|charge|price|fees?|songs?|bands?|versions?))",
     lambda f: f[:-5] + _case(f[-5:], "backup"), None),
    (r"\b(?:control|cost|staff|holiday|sickness)\s+and\s+cover\b", lambda f: f[:-5] + _case(f[-5:], "backup"), None),
    (r"\b(?:money|budget|costs?|fees?|spend|salary|salaries|revenue|profits?|most of it|the rest|the bulk|much of it|half)\s+(?:mostly\s+|largely\s+|usually\s+|typically\s+|all\s+)?goes\s+on\s+(?!to\b|sale\b|for\b|and\b|forever\b|" + DETERMINERS + r"\b)",
     lambda f: re.sub(r"(?i)goes on$", "goes to", f.strip()), None),
    (r"\bcop(?:e|es|ed|ing)\s+with\s+(?:(?:the|a|an|this|that|your|our|their)\s+)?(?=(?:demand|load|volume|traffic|workload|growth|peaks?|spikes?|rush|orders|more|extra|increased|rising|growing|higher|heavy|peak|seasonal|busier)\b)",
     lambda f: re.sub(r"(?i)^(cop(?:e|es|ed|ing))\s+with\s+", _handle, f).rstrip() + " ", None),
]

# A heading in title case writes these in lower case (a first or last word never counts, and neither does a word after a colon or dash).
MINOR = {"a", "an", "the", "and", "but", "or", "nor", "for", "at", "by", "in", "of", "on", "to", "up", "as", "off", "per", "via",
         "with", "from", "into", "onto", "upon", "than"}
PARTICLES = {"up", "off", "on", "in", "for", "out", "over", "at"}                    # "What to Look For", "Sign Up", "Log In": a phrasal verb keeps its particle in capitals
PHRASAL = set("""bring bringing come coming living live get getting keep keeping stay put putting look looking looks log logging sign signing set setting opt opting check checking carry carrying figure figuring find finding hand start starting back
pick picking hold holding wrap wrapping roll rolling build break breaking call calling cut cutting fill filling give giving go going grow growing hang kick line move
moving pay paying plug pull push run running shut sort sorting stand step stepping take taking team tie top turn turning wake work working wind try sit speed ramp
reach count depend ask wait plan pass opt zoom drop dig lock key sell show showing""".split())

# Case-study card headings: a past-tense verb then a determiner ("Built a Scalable Platform ...") where the other cards are noun phrases.
PAST_VERBS = {"built", "made", "led", "ran", "grew", "won", "cut", "drove", "wrote", "took", "sold", "saved", "boosted", "created", "developed",
              "delivered", "designed", "launched", "migrated", "rebuilt", "reduced", "increased", "scaled", "automated", "integrated"}
HEADING_VERB_NEXT = {"a", "an", "the", "our", "its", "their", "his", "her", "your", "this", "that", "more", "over", "up", "down"}

# Units that make "24-48" a range worth writing as "24 to 48" (a bare pair of numbers is a phone number, a score or an id, never read as a range).
RANGE_UNITS = (r"hours?|hrs?|days?|weeks?|months?|years?|minutes?|mins?|seconds?|business\s+days?|working\s+days?|people|users|employees|engineers|developers|"
               r"customers|clients|pages|words|items|steps|times|percent|%|miles|km|lbs|pounds|dollars|ms|GB|MB|TB|hours\s+a\s+week|per\s+\w+")

# A line a person typed, so a period outside its quote marks may be on purpose: the words that introduce a literal string.
LITERAL_WARN = re.compile(r"(?i)\b(?:choose|chooses|choosing|rename|renamed|set|sets|setting|write|writes|writing|variable|variables|named|called|labelled|labeled|titled|tab|menu|option|options|heading|filename|file name|folder|page|answer|answers|answered|reply|replies|replied|respond|responds|responded|text|texts|value|values|send|sends|sent)\b[^\"\u201c]{0,25}$")  # a name or a literal string: a WARN at most
LITERAL_BEFORE = re.compile(r"(?i)\b(?:type|types|typed|typing|enter|enters|entered|entering|input|inputs|search(?:es|ed|ing)?(?:\s+for)?|google|googling|query|queries|"
                            r"keywords?|command|commands|string|strings|label|labeled|labelled|button|buttons|field|fields|click|clicks|clicking|"
                            r"press|presses|select|selects|tap|taps|paste|literal(?:ly)?|exactly)\b[^\"\u201c]{0,25}$")

# One term, one spelling across a cluster. {preferred form: [the other forms]}. growth.json "terms" adds to this list or replaces an entry
# (same preferred form, or any form this list also knows); a term set to [] or false switches the built-in off.
STARTER_TERMS: dict[str, list[str]] = {
    "ecommerce": ["eCommerce", "e-commerce", "E-Commerce", "e-Commerce"],
    "back end": ["backend"],
    "front end": ["frontend"],
    "time and materials": ["time and material"],
    "US": ["U.S.", "USA"],
    "time zone": ["timezone", "time-zone"],
    "website": ["web site"],
    "email": ["e-mail"],
    "WordPress": ["Wordpress"],
    "JavaScript": ["Javascript"],
    "GitHub": ["Github"],
    "LinkedIn": ["Linkedin"],
    "YouTube": ["Youtube"],
    "Wi-Fi": ["wifi", "WiFi", "Wi-fi"],
}

# A starter term whose other forms are always the wrong term, even when every draft uses the same one ("time and material" for "time and materials").
ALWAYS_WRONG = {"time and materials"}
