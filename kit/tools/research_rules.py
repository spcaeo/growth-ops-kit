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
    r"\b\d+\s+O\.S\.|\bO\.S\.\s|\bCode\s+§|\bRegulation\s+\((?:EU|EC)\)|\bDirective\s+\d|\bBill\s+C-\d+|\bRCW(?=\s+\d)|\b\d+\s+(?:FR|Fed\.?\s?Reg\.?)\s+\d+")
BILL = re.compile(r"\b(?:SB|HB|AB|SF|HF)\s?\d{1,4}\b")      # a bare SB 200 may be a speaker: a bill only beside a state or a bill word
BILL_CTX = re.compile(r"(?i)\b(?:bill|bills|act|legislature|legislative|senate|house|assembly|statute|law|laws|session|enacted|signed)\b")
LAW_SUFFIX = r"(?:Act|Law|Rule|Regulation|Code|Directive|Statute|Ordinance|Legislation)"
NOT_A_LAW = r"(?!\s+(?:[Oo]f\s+[Cc]onduct|[Ff]irms?\b|[Oo]ffices?\b|[Ss]chool|[Ee]nforcement|[Dd]egree|[Pp]ractice))"     # Law Firm, Code of Conduct
LAW = re.compile(rf"((?:[A-Z][\w'’&.-]*\s+(?:(?:of|for|and|on|to|the|in)\s+)*){{1,7}}){LAW_SUFFIX}\b{NOT_A_LAW}(?:\s*\(([A-Z][A-Za-z-]{{2,9}})\))?")
WEAK_SUFFIX = ("Code", "Rule", "Law")                                   # these end ordinary names too (QR Code, Away Message Rule): a law only with an acronym or a rule word beside it
GOV_CTX = re.compile(r"(?i)\b(?:statutes?|regulations?|regulators?|regulatory|court|courts|federal|government|governments|agency|commission|congress|legislature|legislation|senate|attorney general|department of|ruling|rulings|"
                     r"enforce\w*|penalt\w+|fines?|fined)\b|§")      # a word of government: "comply" and "legal" alone also describe a company's own policy
OWN = re.compile(r"(?i)\b(?:our|your|my|their|its|his|her|team|team's|company|company's|the team's)\s+(?:[\w'’-]+\s+){0,3}$")
DOMAIN = {"telemarketing", "consumer", "protection", "privacy", "rights", "safety", "labor", "tax", "communications", "trade", "securities", "health", "data", "fair", "credit", "anti-spam",
          "financial", "electronic", "children's", "wire", "commerce", "unfair", "deceptive", "debt", "collection", "reporting"}
UI_VERBS = {"install", "click", "scan", "use", "set", "enter", "open", "add", "select", "tap", "choose", "press", "type", "copy", "paste", "download", "create", "edit", "apply",
            "visit", "try", "find", "enable", "disable", "turn", "save", "submit", "update", "remove", "delete", "view", "write", "send", "ask", "check", "activate",
            "configure", "manage", "define", "customize", "review", "see", "set up", "deactivate", "adjust", "change", "pick", "toggle"}
LEAD_STOP = {"the", "a", "an", "this", "that", "these", "those", "our", "your", "each", "every", "any", "under", "following", "which", "what", "when", "if", "for",
             "in", "on", "of", "and", "or", "but", "see", "read", "check", "with", "by", "to", "from", "is", "are", "was", "does", "do", "no", "not", "one", "any", "all",
             "same", "other", "new", "old", "safe", "default", "federal", "state", "local", "first", "second", "good", "best", "opt-out", "consent", "quiet", "hours",
             "stop", "word", "business", "texting", "text", "sms", "email", "reply", "rule", "law", "act", "code", "plain", "simple", "short", "long", "every"} | UI_VERBS
ACRONYMS = ("GDPR", "CCPA", "CPRA", "HIPAA", "TCPA", "CASL", "CAN-SPAM", "COPPA", "FERPA", "GLBA", "PIPEDA", "FDCPA", "FCRA", "DMCA")
REGULATORS = ("FCC", "FTC", "CFPB", "SEC", "IRS", "HHS", "OCR", "DOJ", "CRTC", "ICO", "CNIL", "EDPB", "Supreme Court", "appeals court", "Attorney General",
              "Court of Appeals", "Federal Register", "Commissioner")
COURTS = ("Supreme Court", "appeals court", "Court of Appeals", "Attorney General")
# "Circuit" alone is a breaker or a track: a court only as an ordinal circuit, a Circuit Court or an appeals court for a circuit
CIRCUIT = re.compile(r"\b(?:First|Second|Third|Fourth|Fifth|Sixth|Seventh|Eighth|Ninth|Tenth|Eleventh|Federal|D\.C\.|\d{1,2}(?:st|nd|rd|th))\s+(?:Circuit|Cir\.)|\bCircuit Court\b(?!\s+(?:Road|Rd|Street|St|Avenue|Ave|Drive|Dr|Lane|Ln|Boulevard|Blvd|Way|Plaza|Square|Parking)\b)")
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
    for i in range(len(toks) - 1, 0, -1):                       # "Moore's Law and the Data Protection" (Act): the name starts after the "and"
        if toks[i].lower() in ("and", "or") and toks[i - 1].lower().strip("’'s") in ("law", "laws", "rule", "rules", "code", "act", "acts", "regulation", "regulations"):
            toks = toks[i + 1:]
            break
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
        self.law_regulator: dict[str, str] = {}                 # law -> the regulator named beside it (same sentence, paragraph or section)
        self.place_cites: dict[str, list[str]] = {}             # place -> the rule texts cited in the same sentence or table row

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


def _cites_at(s: str) -> list[tuple[str, int]]:
    """(the rule citation, where it starts) for each one in a sentence or table row; a bill number counts only beside a state, a place or a bill word."""
    out = [(_cite(s, m), m.start()) for m in CITATIONS.finditer(s)]
    if BILL_CTX.search(s) or any(_has(s, p) for p in STATES + PLACES) or any(a in s for a in ABBREVIATED):
        out += [(_cite(s, m), m.start()) for m in BILL.finditer(s)]
    return out


def _cites_in(s: str) -> list[str]:
    return [c for c, _ in _cites_at(s)]


# a citation that carries its own place: "Fla. Stat. 501.059" is Florida's, "15 O.S. 775C.4" Oklahoma's, "RCW 19.86" Washington's, "S.C. 2010, c. 23" Canada's
CITE_PLACE = [(re.compile(rf"(?<![\w]){re.escape(ab)}(?=\s)"), full) for ab, full in ABBREVIATED.items()] + \
             [(re.compile(r"\bO\.S\.|\bOkla\. Stat"), "Oklahoma"), (re.compile(r"\bRCW\b"), "Washington"), (re.compile(r"\bVa\.? Code\b"), "Virginia"),
              (re.compile(r"\bS\.C\.\s+\d{4}\b|\bBill C-\d"), "Canada"), (re.compile(r"\bCal(?:ifornia)?\.? (?:Civ|Bus|Code|Penal)"), "California"),
              (re.compile(r"\bTex(?:as)?\.? (?:Bus|Code|Civ)"), "Texas"), (re.compile(r"\bN\.?Y\.? (?:Gen|Gen\.)"), "New York")]


def _cite_owner(cite: str) -> str:
    for rx, place in CITE_PLACE:
        if rx.search(cite):
            return place
    return ""


def _pos(s: str, place: str) -> int:
    """Where a place is named in a sentence (its name, or its abbreviation such as Fla.); -1 when it is not."""
    names = [place] + [ab for ab, full in ABBREVIATED.items() if full == place] + ({"EU": ["EU"], "United Kingdom": ["UK"]}.get(place, []))
    hits = [m.start() for nm in names for m in re.finditer(rf"(?<![\w-]){re.escape(nm)}(?![\w-])", s)]
    return min(hits) if hits else -1


def _has(s: str, g: str) -> bool:
    return bool(re.search(rf"(?<![\w-]){re.escape(g)}(?![\w-])", s))


def find_rules(lines, cfg=None) -> Rules:
    """Read the page's body lines (research_text.body_lines) and list the rule sources it relies on."""
    r = Rules()
    units = _units(lines)
    extra = markers(cfg)
    acronyms = list(ACRONYMS)
    for n, s, _ in units:
        for c in _cites_in(s):
            r.citations.setdefault(c, n)
        for m in LAW.finditer(s):
            name = _law_name(m.group(1))
            suffix = re.findall(LAW_SUFFIX, m.group(0)[:m.end(1) - m.start() + 12])[-1]          # the word that ends the name ("Moore's Law and the Data Protection Act": Act)
            full = f"{name} {suffix}".strip() if name else ""
            ac = m.group(2) or ""
            one = len(name.split()) == 1
            plain = [w for w in name.split() if not w.isupper()]
            if not name or (one and not (ac or name.isupper() or "-" in name)) or len(full) < 8:
                continue                                        # "Privacy Act" alone is too likely a heading word; with an acronym or in capitals it is a law
            cut = m.group(1).lower().find(name.lower())
            before = s[:m.start()] + m.group(1)[:max(cut, 0)]                # everything in front of the name itself: "Please enable the ", "Our "
            if OWN.search(before + " "):
                continue                                        # "our Data Retention Rule", "your team's Away Message Rule": the company's own setting, not a law
            ui = any(w.strip(",.:;()").lower() in UI_VERBS for w in before.split()[-4:])
            known_long = suffix in ("Act", "Rule") and len(name.split()) >= 2 and not ui and any(w.lower() in DOMAIN for w in name.split())
            if suffix in WEAK_SUFFIX and not ac and not known_long:
                outside = s[:m.start()] + " " + s[m.end():]
                if len(name.split()) < 2 or not plain or not (GOV_CTX.search(outside) or _cites_in(outside) or any(_has(outside, g) for g in REGULATORS)):
                    continue                                    # QR Code, Away Message Rule, Two-Pizza Rule: no word of government in the sentence
            r.laws.setdefault(full, {"acronym": ac, "line": n})
            if ac:
                r.laws[full]["acronym"] = ac
                acronyms.append(ac)
    seen_acr = {v["acronym"] for v in r.laws.values() if v["acronym"]}
    for n, s, _ in units:                                       # an acronym from the built-in set, or learnt from the page, with no long name
        for a in OrderedDict.fromkeys(acronyms):
            if _has(s, a) and a not in seen_acr and not any(v["acronym"] == a for v in r.laws.values()):
                r.laws.setdefault(a, {"acronym": a, "line": n})
    for k in [k for k, v in r.laws.items() if k == v["acronym"]]:   # a bare acronym is dropped when a long name already carries it
        for kk, v in r.laws.items():
            ini = _initials(kk)
            if kk != k and (v["acronym"] == k or (not v["acronym"] and len(ini) >= 3 and (k == ini or k.endswith(ini)))):
                v["acronym"] = k
                del r.laws[k]
                break
    for n, s, _ in units:
        for g in list(REGULATORS) + list(extra):
            if _has(s, g) and (g in extra or RULE_WORD.search(s)):
                (r.courts if g in COURTS or g in extra else r.regulators).setdefault(g, n)
        m = CIRCUIT.search(s)
        if m:
            r.courts.setdefault(m.group(0), n)
    _pair_regulators(r, units, lines)
    r.places = _places(units, {x.n for x in lines if x.kind == "table"}, r)
    return r


def _pair_regulators(r: Rules, units, lines) -> None:
    """Name the regulator that stands beside each law: in the same sentence, else the same paragraph, else the same section when only one is named there."""
    para = {x.n: (x.para, x.sec) for x in lines}
    for key, v in r.laws.items():
        names = [x for x in (v["acronym"], key) if x]
        hits = [(n, s) for n, s, _ in units if any(_has(s, x) for x in names)]
        for level in ("sentence", "paragraph", "section"):
            found = []
            for g in r.regulators:
                if level == "sentence":
                    ok = any(_has(s, g) for _, s in hits)
                else:
                    idx = 0 if level == "paragraph" else 1
                    where = {para[n][idx] for n, _ in hits if n in para}
                    ok = any(_has(s, g) and n in para and para[n][idx] in where for n, s, _ in units)
                if ok:
                    found.append(g)
            if found and (level != "section" or len(found) == 1):
                r.law_regulator[v["acronym"] or key] = found[0]
                break
        else:
            if len(r.regulators) == 1:                          # only one regulator is named on the whole page: it is the one
                r.law_regulator[v["acronym"] or key] = next(iter(r.regulators))


def _places(units, table_rows=frozenset(), r=None) -> OrderedDict:
    out: OrderedDict[str, int] = OrderedDict()
    for n, s, title in units:
        if not (RULE_WORD.search(s) or (n in table_rows and RULE_WORD.search(title))):
            continue
        here = []
        for p in STATES + PLACES:
            if _has(s, p):
                here.append(PLACE_ALIAS.get(p, p))
        for ab, full in ABBREVIATED.items():
            if re.search(rf"(?<![\w]){re.escape(ab)}\s", s):
                here.append(full)
        if re.search(r"\bEU\b", s):
            here.append("EU")
        if re.search(r"\bUK\b", s):
            here.append("United Kingdom")
        cites = _cites_at(s)
        owners = {c: _cite_owner(c) for c, _ in cites}
        for c, o in owners.items():
            if o:
                here.append(o)                                  # a citation that names its own place puts that place on the page
        here = list(dict.fromkeys(here))
        where = {p: _pos(s, p) for p in here}
        for p in here:
            out.setdefault(p, n)
            if r is not None:
                r.place_cites.setdefault(p, [])
        for c, at in cites:
            owner = owners[c] or (min((p for p in here if where[p] >= 0), key=lambda p: abs(where[p] - at), default=""))
            if owner and r is not None and c not in r.place_cites[owner]:
                r.place_cites[owner].append(c)                  # a citation goes to its own place, else the nearest place named in the sentence
    return out


def required_searches(r: Rules) -> int:
    """How many searches the sweep must have run: one for each law (or cited rule text) and one for each place named with a rule, at least 3."""
    return max(3, len(r.subjects()) + len(r.places))
