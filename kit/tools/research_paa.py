#!/usr/bin/env python3
"""growth research: is every chosen People-also-ask question answered on the page (#113).

A chosen question passes when its own words are on the page, or the words filed in answered_in (12+ characters) are. The failure
message points at the honest fix: answer in natural words, then record where. It never says to paste the question in.
A WARN (paa_stuffing) names a paragraph that repeats 3 or more chosen questions word for word: that is a list of search phrases.
"""
from __future__ import annotations

import re

STUFFED = 3          # chosen questions in one paragraph that make it a list of search phrases


def problems(rec: dict, text: str, norm) -> list[str]:
    low = norm(text)
    out = []
    for q in rec.get("paa") or []:
        if not isinstance(q, dict) or q.get("status") != "chosen":
            continue
        question, mark = norm(q.get("question", "")), norm(q.get("answered_in", ""))
        if question and question in low:
            continue
        if len(mark) >= 12 and mark in low:
            continue
        out.append(f"'{str(q.get('question'))[:70]}' is chosen but neither the question nor its answered_in words are on the page. "
                   "Answer it in natural words, then record where: growth research paa <path> --key K \"<the question>\" --source <where you saw it> "
                   "--answered-in \"<a phrase from your answer>\". Do not paste the question into the page")
    return out


def stuffing(rec: dict, paragraphs: list[str], norm) -> list[str]:
    """Paragraphs that hold STUFFED or more chosen questions, each written out in full: 'first words of the paragraph (N questions)'."""
    qs = {norm(q.get("question", "")) for q in rec.get("paa") or [] if isinstance(q, dict) and q.get("status") == "chosen"}
    qs.discard("")
    out = []
    for p in paragraphs:
        low = norm(p)
        n = sum(1 for q in qs if q in low)
        if n >= STUFFED:
            start = re.sub(r"\s+", " ", p).strip()[:60]
            out.append(f"'{start}' repeats {n} chosen questions word for word")
    return out
