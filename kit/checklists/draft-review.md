# Draft review: read it with an editor's eye (deep-research stage 9)

What an independent reviewer reads for, in this order, before the owner sees a draft. It is a reading guide, not a gate: the
fixed list for READY is `review.md` (rule 109). The reviewer is a different model from the writer. Answer each line
`pass`, `fixed` or `n/a: <reason>`, with the line numbers you looked at. Run `growth research reader <page folder>` first: it
already runs the machine checks below (`growth research editor`, `growth research sweep` and the language check `growth words`), so spend your reading on what a tool cannot judge. A FAIL from `growth words` is fixed before you read; for a cluster of pages also run `growth words --cluster <page folders...>` once.

1. **The reader's questions are answered.** Walk the reader map in order; each question has a clear answer in the section it names.
2. **Every opening fact is sourced.** Each year, money figure and percentage in the intro has a link in its sentence or paragraph (or an in-page link to the section that proves it).
3. **One date.** The page says one check date, once. It is not later than the day the changes sweep ran.
4. **No list or advice twice, in any words.** No list is printed twice (a linked list, then the same lines again in a copy box), and no idea is said in two sections, even in other words: not in the opening, a short-answer list, a process step, a limits section and a FAQ answer; not in a restored section or a FAQ answer pasted from the old page. The tool now catches rewordings that share most of their words, but it cannot see a repeat that shares none, so read for them yourself: for each section ask "what does this say that no other section says?". Merge into one home and link to it from the others; never drop depth.
5. **The ending and the FAQ fit the shape.** A wrap-up (3 to 6 lines of what to do next) where the shape asks for one; a FAQ that holds only questions the sections did not answer, or `FAQ: none - <why>` in the brief.
6. **The changes sweep is done and each change is handled.** `research/stage-6b-changes-sweep.md` says `Status: done`; every change found (a court ruling, a regulator's order, an attorney general's opinion, a new law) has a saved primary text and a place in the draft, or a reason it does not apply.
7. **Legal or regulated claims come only from saved primary texts.** Not from a forum, a rival's blog or memory. Say what was not checked.
8. **Would a human editor flag this in ten minutes?** Read it once, fast, as a stranger: anything that makes you stop (a claim with no source, two dates, the same thing said twice, a page that just ends) is a finding.
9. **Links: what only a reader can judge.** `growth research reader` already ran `growth research anchors` (fragments, "our guide covers" wording, words that share nothing with the target, a kind of page the target is not). Read each internal link with its sentence and its page:
   - Does the sentence need this link? A link added to fill a linking matrix, or in a one-line card, is forced: remove it and write "Not added, and why" in the link plan.
   - Does the target deliver what the words promise? Open it. "Independent code review" must not open our consulting page; "PHP Rivet developers" must not open a general PHP hiring page.
   - Is the anchor the offering, or a detail of it? Link "SaaS development services", not "subscription products"; "CRM development", not "custom CRMs".
   - Do two pages of the cluster use the same words for the same target? Keep the exact words on one and vary the rest (exact, partial, contextual, long-tail).

## Language (what no pattern finds)

`growth words` finds a spelling, a date format, a misplaced period and a range written with a hyphen. It cannot find a sentence that is wrong in itself. Read the draft once for these and answer each line `yes` or `no`, quoting the line numbers (examples are made up):

- **Does a modifier sit next to the thing it describes?** No: L64 `Priced at $200 a month, the buyer compared the two plans` (the buyer is not priced; write "The plan, priced at $200 a month, ...").
- **Does every list keep its pattern?** No: L90 `a Python developer, a designer and QA` (write "a Python developer, a designer and a QA engineer").
- **Does every sentence have its verb?** No: L132 `a basic site $2,000 to $5,000, and a store with payments $8,000 to $20,000` (write "... and a store with payments is often $8,000 to $20,000").
- **Is each comparison between like things, with something to compare against?** No: L140 `Our plan costs less than other vendors` (write "costs less than other vendors' plans"); also `faster` or `cheaper` with no `than`.
- **Does each sentence say what it means, not the opposite?** No: L155 `Cheap does not mean low cost.` (say what the first word really stands for: "Cheap hosting does not mean low total cost.").
