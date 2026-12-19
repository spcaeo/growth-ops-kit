"""growth words --cluster <page folders...>: one spelling for each term across the drafts of a cluster (rule 93, WARN only).

Each page looks fine on its own; the drift shows only across pages (ecommerce, eCommerce and E-Commerce; back end and backend). A built-in starter list
covers common web terms (draft_words_data.STARTER_TERMS). growth.json `terms` adds to it:

  "terms": {"ecommerce": ["eCommerce", "e-commerce"], "back end": ["backend"], "CrewBoard": ["Crewboard"], "US": []}

The key is the form the project wants; the list holds the forms to flag. A term whose list is empty (or false) switches the built-in of the same name off.
A project term replaces any built-in that knows one of its forms. A project's own term flags every use of another form; a built-in flags only a page set
that really mixes forms. Text inside quotes, code, link addresses, the Page details table and Sources lists is not read.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import draft_words as W
import draft_words_data as D
import draft_words_text as X


def merged_terms(cfg: dict | None) -> tuple[list[dict], list[str]]:
    """([{preferred, variants, own}], problems) from the starter list and growth.json terms (the project's preferred form wins; an empty entry switches a built-in
    off). A setting that cannot be read is named in `problems`, never taken silently."""
    problems: list[str] = []
    raw = (cfg or {}).get("terms")
    if raw is None:
        raw = {}
    if not isinstance(raw, dict):
        problems.append(f"growth.json terms must be an object like {{\"back end\": [\"backend\"]}}, not {type(raw).__name__}: it is ignored")
        raw = {}
    own: dict[str, list[str]] = {}
    for k, vs in raw.items():
        if str(k).startswith("_"):
            continue
        key = str(k).strip()
        if not key:
            problems.append("growth.json terms has an entry with an empty name: it is ignored")
            continue
        items = [vs] if isinstance(vs, str) else vs if isinstance(vs, list) else []
        if not isinstance(vs, (str, list)) and vs not in (None, False):
            problems.append(f"growth.json terms \"{key}\" must be a list of forms to flag: it is ignored, and a built-in entry of that name stays on")
            continue
        forms = [v.strip() for v in items if isinstance(v, str) and v.strip()]
        if len(forms) != len(items):
            problems.append(f"growth.json terms \"{key}\" holds an empty or non-text form: that form is ignored")
        own[key] = forms

    def known(pref, vs):
        return {pref.lower(), *(v.lower() for v in vs)}

    out = []
    for pref, vs in D.STARTER_TERMS.items():
        if any(known(pref, vs) & known(k, v) for k, v in own.items()):
            continue                                          # the project's own entry covers this term
        out.append({"preferred": pref, "variants": list(vs), "own": pref in D.ALWAYS_WRONG})
    out += [{"preferred": k, "variants": v, "own": True} for k, v in own.items() if v]
    return out, problems


def _case_sensitive(form: str) -> bool:
    """US, U.S. and USA are matched as written (the word 'us' is not the country); every other form is matched in any case and then read by _normal."""
    return not any(c.islower() for c in form)


def count_forms(text: str, term: dict) -> dict[str, int]:
    """{form as written (a sentence-start capital counts as the same form): count} for one term in one text."""
    forms = [term["preferred"], *term["variants"]]
    spans = []
    for form in forms:
        plural = "" if _case_sensitive(form) or form.lower().endswith("s") else "s?"
        rx = re.compile(r"(?<![\w-])" + re.escape(form).replace(r"\ ", r"\s+") + plural + r"(?!\w)", 0 if _case_sensitive(form) else re.I)
        spans += [(m.start(), m.end(), m.group(0)) for m in rx.finditer(text)]
    out: dict[str, int] = {}
    end = -1
    for a, b, written in sorted(spans, key=lambda x: (x[0], -x[1])):
        if a < end:
            continue                                          # one place is counted once, whichever listed form matched it
        end = b
        low = [f.lower() for f in forms]
        if written.lower() not in low and written.lower().endswith("s") and written[:-1].lower() in low:
            written = written[:-1]                           # timezones, backends: the plural is the same form
        key = _normal(written, forms)
        out[key] = out.get(key, 0) + 1
    return out


def _normal(written: str, forms: list[str]) -> str:
    """The listed form a written one stands for: 'Backend' at a sentence start is 'backend'; 'eCommerce' stays itself."""
    w = re.sub(r"\s+", " ", written)
    for f in forms:
        if w == f:
            return f
    for f in forms:
        mixed = any(c.isupper() for c in f[1:])
        if not mixed and w.lower() == f.lower() and w in (f.capitalize(), f.title()):
            return f
    for f in forms:
        if w.lower() == f.lower():
            return w                                          # the same letters in a case nobody listed: its own form
    return w


def draft_text(folder: Path, allow=frozenset()) -> str:
    """The draft's page text with quotes, code, addresses and the allowed words and phrases masked, one string."""
    return X.masked_text((folder / "page-draft.md").read_text(errors="replace"), allow)


def short_id(name: str) -> str:
    m = re.match(r"^([A-Za-z]{0,3}\d+)(?=[-_.]|$)", name)
    return m.group(1) if m else name


def labels(folders: list[Path]) -> dict[Path, str]:
    """A short name for each draft (K102 from K102-firms); the whole folder name when two share a short name."""
    short = {f: short_id(f.name) for f in folders}
    seen = [v for v in short.values()]
    return {f: (v if seen.count(v) == 1 else f.name) for f, v in short.items()}


def cluster_report(folders: list[Path], cfg: dict | None, allow=frozenset()) -> list[str]:
    terms, problems = merged_terms(cfg)
    names = labels(folders)
    texts = {names[f]: draft_text(f, allow) for f in folders}
    out = [f"WARN words.terms {p}" for p in problems]
    for t in terms:
        per: dict[str, dict[str, int]] = {}                   # form -> {page id: count}
        for pid, text in texts.items():
            for form, n in count_forms(text, t).items():
                per.setdefault(form, {})[pid] = n
        pref = t["preferred"]
        wrong = {f: p for f, p in per.items() if f != pref}
        if not wrong or (not t["own"] and len(per) < 2):
            continue
        shown = " | ".join(f"{f} ({', '.join(f'{pid} x{n}' for pid, n in sorted(p.items()))})" for f, p in sorted(wrong.items(), key=lambda kv: -sum(kv[1].values())))
        out.append(f"WARN words.one-term \"{pref}\": {shown}; preferred: {pref}")
    return out


def main(argv: list[str]) -> int:
    paths = [Path(a) for a in argv if not a.startswith("--")]
    folders = [p.parent if p.is_file() else p for p in paths]
    bad = [f for f in folders if not (f / "page-draft.md").is_file()]
    if not folders or bad:
        print("usage: growth words --cluster <page folders...>" + (f"  (no page-draft.md in {bad[0]})" if bad else ""), file=sys.stderr)
        return 2
    cfg, proj = W.project_of(folders[0])
    from gatelib import spelling
    lines = cluster_report(folders, cfg, spelling.allowlist(cfg, proj))
    print("\n".join(lines))
    print(f"{len(lines)} WARN in {len(folders)} drafts. " + ("Pick one form for each term and use it in every draft (growth.json terms sets the form)." if lines else "Every term is written one way."))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
