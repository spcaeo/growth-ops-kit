"""Which rules a page relies on (kit 3.8.0). Library; no network, any site and any page shape.

A page that states a law, a regulation, a court ruling, a regulator's order or a platform's rule can be out of date even when every
citation is right: the text it cites was changed by a court or an agency after it was read. `find_rules` reads the page and lists what
it relies on, so `growth research sweep` can plan the searches for what CHANGED, and `growth research reader` can tell a rules page
from a page that states no rules (a tour of a product, a how-to with no law in it) and leave the second kind alone.

What counts as a rule source (all found in the text, nothing fixed to one country or one law):
  citations   47 U.S.C. 227, 47 CFR 64.1200, S.C. 2010, c. 23, Fla. Stat. 501.059, a section sign, O.S., Regulation (EU) 2016/679, Directive 2002/58, SB 140, Bill C-27
  laws        a capitalised name that ends in Act, Law, Rule, Regulation, Code, Directive, Statute, Ordinance or Legislation, and the acronym in
              brackets after it ("Telephone Consumer Protection Act (TCPA)") which is then looked for on its own too
  regulators  a built-in list (FCC, FTC, SEC, IRS, Supreme Court, Circuit, Attorney General ...) plus growth.json research.rule_markers; an
              agency counts when it stands in a sentence about a rule, so an acronym that means something else (OCR) is not a rule
  places      a US state, a Canadian province, a country or the EU named in a sentence that talks about a law or rule
"""
from __future__ import annotations

import re
from collections import OrderedDict

import research_text as T

CITATIONS = re.compile(
    r"\b\d{1,3}\s+(?:U\.?\s?S\.?\s?C\.?|C\.?\s?F\.?\s?R\.?)(?=[\s§.,;)]|$)|\bS\.?\s?C\.?\s+\d{4},\s*c\.|\b[A-Z][a-z]{1,5}\.\s+Stat\.|\bStat\.\s|§|"
    r"\b\d+\s+O\.S\.|\bO\.S\.\s|\bCode\s+§|\bRegulation\s+\((?:EU|EC)\)|\bDirective\s+\d|\bBill\s+C-\d+|\b(?:SB|HB|AB|SF|HF)\s?\d{1,4}\b|\b\d+\s+(?:FR|Fed\.?\s?Reg\.?)\s+\d+")
LAW_SUFFIX = r"(?:Act|Law|Rule|Regulation|Code|Directive|Statute|Ordinance|Legislation)"
LAW = re.compile(rf"((?:[A-Z][\w'’&.-]*\s+(?:(?:of|for|and|on|to|the|in)\s+)*){{1,7}}){LAW_SUFFIX}\b(?:\s*\(([A-Z][A-Za-z-]{{2,9}})\))?")
LEAD_STOP = {"the", "a", "an", "this", "that", "these", "those", "our", "your", "each", "every", "any", "under", "following", "which", "what", "when", "if", "for",
             "in", "on", "of", "and", "or", "but", "see", "read", "check", "with", "by", "to", "from", "is", "are", "was", "does", "do", "no", "not", "one", "any", "all",
             "same", "other", "new", "old", "safe", "default", "federal", "state", "local", "first", "second", "good", "best", "opt-out", "consent", "quiet", "hours",
             "stop", "word", "business", "texting", "text", "sms", "email", "reply", "rule", "law", "act", "code", "plain", "simple", "short", "long", "every"}
ACRONYMS = ("GDPR", "CCPA", "CPRA", "HIPAA", "TCPA", "CASL", "CAN-SPAM", "COPPA", "FERPA", "GLBA", "PIPEDA", "FDCPA", "FCRA", "DMCA")
REGULATORS = ("FCC", "FTC", "CFPB", "SEC", "IRS", "HHS", "OCR", "DOJ", "CRTC", "ICO", "CNIL", "EDPB", "Supreme Court", "Circuit", "appeals court", "Attorney General",
              "Court of Appeals", "Federal Register", "Commissioner")
COURTS = ("Supreme Court", "Circuit", "appeals court", "Court of Appeals", "Attorney General")
RULE_WORD = re.compile(r"(?i)\b(?:laws?|rules?|regulations?|statutes?|acts?|bills?|code|ruling|rulings|ruled|opinion|orders?|ordinances?|legislation|amendments?|"
                       r"penalt(?:y|ies)|fines?|fined|enforce\w*|requires?|required|requirements?|prohibit\w*|banned?|compliance|comply|consent|attorney general|court|statutory|legal)\b")
STATES = ("Alabama Alaska Arizona Arkansas California Colorado Connecticut Delaware Florida Georgia Hawaii Idaho Illinois Indiana Iowa Kansas Kentucky Louisiana Maine Maryland "
          "Massachusetts Michigan Minnesota Mississippi Missouri Montana Nebraska Nevada Ohio Oklahoma Oregon Pennsylvania Tennessee Texas Utah Vermont Virginia Washington Wisconsin Wyoming").split() + \
         ["New Hampshire", "New Jersey", "New Mexico", "New York", "North Carolina", "North Dakota", "Rhode Island", "South Carolina", "South Dakota", "West Virginia", "District of Columbia"]
ABBREVIATED = {"Fla.": "Florida", "Cal.": "California", "Tex.": "Texas", "Okla.": "Oklahoma", "Md.": "Maryland", "Va.": "Virginia", "Wash.": "Washington", "Ill.": "Illinois",
               "Mass.": "Massachusetts", "N.Y.": "New York", "Pa.": "Pennsylvania", "Ga.": "Georgia", "Ore.": "Oregon", "Conn.": "Connecticut", "Colo.": "Colorado",
               "Ariz.": "Arizona", "Minn.": "Minnesota", "Wis.": "Wisconsin", "Mich.": "Michigan", "Tenn.": "Tennessee"}
PLACES = ("Ontario Quebec Alberta Manitoba Saskatchewan Yukon Nunavut Newfoundland Canada Australia Ireland Germany France Spain Italy Netherlands Sweden Brazil Mexico Japan Singapore India "
          "Nigeria Kenya Switzerland Norway Denmark Finland Poland Belgium Austria Portugal Israel Korea").split() + \
         ["British Columbia", "Nova Scotia", "New Brunswick", "Prince Edward Island", "New Zealand", "United Kingdom", "South Africa", "European Union", "Hong Kong"]
PLACE_ALIAS = {"European Union": "EU", "UK": "United Kingdom"}


def markers(cfg) -> tuple[str, ...]:
    """Extra regulators, courts or law names from growth.json research.rule_markers (a list of words or phrases)."""
    r = (cfg or {}).get("research") if isinstance(cfg, dict) else None
    m = (r or {}).get("rule_markers") if isinstance(r, dict) else None
    return tuple(str(x).strip() for x in m if str(x).strip()) if isinstance(m, list) else ()


def _prose(lines):
    """The lines a rule can be found in: not headings, code, the Keep reading / Related / Sources-style link lists, nor a table's header row."""
    skip = False
    for x in lines:
        if x.kind in ("h2", "h3"):
            skip = x.kind == "h2" and bool(re.match(r"(?i)^\W*(keep reading|read more|related\b.*|further reading|see also|more reading|learn more)\W*$", T.strip_md(x.text).lstrip("# ")))
            continue
        if skip or x.kind in ("code", "fence", "blank", "h1") or (x.kind == "table" and x.head):
            continue
        yield x


def _units(lines) -> list[tuple[int, str, str]]:
    """(line number, text, section title): a sentence of prose or list, or a whole table row."""
    out = []
    for x in _prose(lines):
        if x.kind == "table":
            out.append((x.n, " ".join(c for c in T.cells(T.strip_md(x.text)) if c), x.title))
        else:
            for s in T.sentences(T.strip_md(re.sub(r"^\s*(?:[-*+]|\d{1,3}[.)])\s+", "", x.text))):
                out.append((x.n, s, x.title))
    return out


def _cite(s: str, m) -> str:
    """The cited text: the match and the section number that follows it ('47 CFR 64.1200(a)(1)', 'Fla. Stat. 501.059', 'SB 140')."""
    tail = re.match(r"\s*§?\s*[\w.()/-]*\d[\w.()/-]*", s[m.end():]) if not re.search(r"\d$", m.group(0)) else None
    c = re.sub(r"\s+", " ", (m.group(0) + (tail.group(0) if tail else "")).strip(" ,;:."))
    while c.endswith(")") and c.count(")") > c.count("("):
        c = c[:-1]
    return c


def _initials(name: str) -> str:
    return "".join(w[0] for w in re.findall(r"[A-Za-z]+", name.replace("'s", "").replace("’s", "")) if w[0].isupper())


def _law_name(prefix: str) -> str:
    toks = prefix.split()
    while toks and toks[0].lower().strip("’'s") in LEAD_STOP:
        toks.pop(0)
    while toks and toks[-1].lower() in ("of", "for", "and", "on", "to", "the", "in"):
        toks.pop()
    return " ".join(toks)


class Rules:
    """What the page relies on. `found` is true when the page states rules (the sweep then applies)."""
    def __init__(self):
        self.citations: OrderedDict[str, int] = OrderedDict()   # text -> first line
        self.laws: OrderedDict[str, dict] = OrderedDict()       # name -> {"acronym": "", "line": n}
        self.regulators: OrderedDict[str, int] = OrderedDict()
        self.courts: OrderedDict[str, int] = OrderedDict()
        self.places: OrderedDict[str, int] = OrderedDict()
        self.law_regulator: dict[str, str] = {}                 # law -> the regulator that stands with it in a sentence

    @property
    def found(self) -> bool:
        return bool(self.citations or self.laws or self.courts or len(self.regulators) >= 2)

    def subjects(self) -> list[str]:
        """What the sweep searches for: each named law once (by its acronym when the page gives one), else the cited rule texts."""
        names = [v["acronym"] or k for k, v in self.laws.items()]
        if names:
            return names
        by_title = OrderedDict()
        for c in self.citations:
            m = re.match(r"(\d{1,3}\s+\S+)", c)
            by_title.setdefault(m.group(1) if m else c, c)
        return list(by_title)[:6]

    def summary(self) -> str:
        bits = []
        if self.laws:
            bits.append("laws: " + ", ".join(v["acronym"] or k for k, v in list(self.laws.items())[:4]))
        if self.citations:
            bits.append("citations: " + ", ".join(list(self.citations)[:3]))
        if self.courts:
            bits.append("courts: " + ", ".join(list(self.courts)[:3]))
        if self.regulators and not self.laws:
            bits.append("regulators: " + ", ".join(list(self.regulators)[:3]))
        return "; ".join(bits)


def find_rules(lines, cfg=None) -> Rules:
    """Read the page's body lines (research_text.body_lines) and list the rule sources it relies on."""
    r = Rules()
    units = _units(lines)
    extra = markers(cfg)
    acronyms = list(ACRONYMS)
    for n, s, _ in units:
        for m in CITATIONS.finditer(s):
            r.citations.setdefault(_cite(s, m), n)
        for m in LAW.finditer(s):
            name = _law_name(m.group(1))
            full = f"{name} {re.search(LAW_SUFFIX, m.group(0)).group(0)}".strip() if name else ""
            ac = m.group(2) or ""
            one = len(name.split()) == 1
            suffix = re.search(LAW_SUFFIX, m.group(0)).group(0)
            plain = [w for w in name.split() if not w.isupper()]
            if not name or (one and not (ac or name.isupper() or "-" in name)) or len(full) < 8 or (suffix in ("Code", "Rule") and (len(name.split()) < 2 or not plain)):
                continue                                        # "Privacy Act" alone is too likely a heading word; with an acronym or in capitals it is a law
            r.laws.setdefault(full, {"acronym": ac, "line": n})
            if ac:
                r.laws[full]["acronym"] = ac
                acronyms.append(ac)
    seen_acr = {v["acronym"] for v in r.laws.values() if v["acronym"]}
    for n, s, _ in units:                                       # an acronym from the built-in set, or learnt from the page, with no long name
        for a in OrderedDict.fromkeys(acronyms):
            if re.search(rf"(?<![\w-]){re.escape(a)}(?![\w-])", s) and a not in seen_acr and not any(v["acronym"] == a for v in r.laws.values()):
                r.laws.setdefault(a, {"acronym": a, "line": n})
    for k in [k for k, v in r.laws.items() if k == v["acronym"]]:   # a bare acronym is dropped when a long name already carries it
        for kk, v in r.laws.items():
            ini = _initials(kk)
            if kk != k and (v["acronym"] == k or (not v["acronym"] and len(ini) >= 3 and (k == ini or k.endswith(ini)))):
                v["acronym"] = k
                del r.laws[k]
                break
    regs = list(REGULATORS) + list(extra)
    for n, s, _ in units:
        for g in regs:
            if re.search(rf"(?<![\w-]){re.escape(g)}(?![\w-])", s) and (g in extra or RULE_WORD.search(s)):
                (r.courts if g in COURTS or g in extra else r.regulators).setdefault(g, n)
        if re.search(r"\b(?:Circuit|appeals? court)\b", s) is None and re.search(r"\bCourt of Appeals\b", s):
            r.courts.setdefault("Court of Appeals", n)
    for n, s, _ in units:
        for name, v in r.laws.items():
            if v["acronym"] and v["acronym"] in s or name in s:
                for g in r.regulators:
                    if re.search(rf"(?<![\w-]){re.escape(g)}(?![\w-])", s):
                        r.law_regulator.setdefault(v["acronym"] or name, g)
    r.places = _places(units, {x.n for x in lines if x.kind == "table"})
    return r


def _places(units, table_rows=frozenset()) -> OrderedDict:
    out: OrderedDict[str, int] = OrderedDict()
    for n, s, title in units:
        if not (RULE_WORD.search(s) or (n in table_rows and RULE_WORD.search(title))):
            continue
        for p in STATES + PLACES:
            if re.search(rf"(?<![\w-]){re.escape(p)}(?![\w-])", s):
                out.setdefault(PLACE_ALIAS.get(p, p), n)
        for ab, full in ABBREVIATED.items():
            if re.search(rf"(?<![\w]){re.escape(ab)}\s", s):
                out.setdefault(full, n)
        if re.search(r"\bEU\b", s):
            out.setdefault("EU", n)
        if re.search(r"\bUK\b", s):
            out.setdefault("United Kingdom", n)
    return out


def required_searches(r: Rules) -> int:
    """How many searches the sweep must have run: one for each law (or cited rule text) and one for each place named with a rule, at least 3."""
    return max(3, len(r.subjects()) + len(r.places))
