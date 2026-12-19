---
title: Playbook - update a post
version: 2.0.0
updated: 2026-11-18
license: CC BY 4.0
---

# Playbook: update a post

**Version 2.0.0 (generic edition) · 18 Nov 2026**

## When to use it

A post that is live needs new facts, a new section, a removed section, a new cover, or a full refresh. One wrong fact
alone is [fix-a-fact](fix-a-fact.md).

## Before you start

- **The address stays the same.** The slug and its group never change (rule 73). The title, the meta title, the
  description and the canonical of a live page change only with the owner's OK (rule 74).
- Read the file's history so you build on it: `git log --oneline -- <file>`.
- Re-check every fact about another company on its official page today, not only the one you came to change.
  Comparison posts carry "as of <month year>" dates; refresh the dates you re-checked (rule 5).
- Run `growth link_map inbound <path> --repo <worktree>` so you know who links in and with which words. Keep those
  words working.

## Step 0a: the research record (rules 5, 7)

Research is data the gate reads, not a file that only has to exist. Before the first edit, fill the page's record,
`research/<key>-record.json`, with `growth research` (`growth research init <path> --key <key>`):

- `search`: `growth research search` copies the page's own Search Console numbers from the tracker with the date window,
  the top searches and the definition. The site-wide numbers go in `site_search`, never in `search`. `growth research
  baseline` freezes them; `growth measure` compares the released page with these same numbers.
  A planned new page has no Search Console rows yet: run `growth research search <path> --key <key> --new-page
  [--demand-from /existing-a,/existing-b]`. It asks the tracker, refuses if the page does have rows, and writes the window,
  `new_page: true` and the searches of the pages you name (or a "no rows yet" reason).
- `paa`: each People-also-ask question, `chosen` (the page must answer it) or `declined` with a reason. Answer a chosen
  question in natural words, then record where: `growth research paa <path> --key <key> "<question>" --source <where you
  saw it> --answered-in "<a phrase from your answer>"`. Never paste the questions into the page as a list of search phrases:
  the gate warns on a paragraph that repeats 3 or more chosen questions word for word.
- `ai_answers`: each AI answer seen (engine, market, query, date, what it said).
- `vendor_facts`: every number about another product: the vendor, the fact, the value, **the view it was read in**
  (Monthly or Yearly, region, cloud or self-hosted), the vendor's own quote, the address, the date, and how it was read.
  Read it with `growth vendor_page <url> --find "<plan>"` (raw text, no summariser) or a real browser. **A summary tool
  is never the source** (a summary once turned a "5 minimum users" plan into 25, and a Yearly default hid a correct Monthly
  price). Read every view the page offers and file one row per view. Every read of a page is saved in its own file under
  `research/raw/`, so a second read the same day never changes the copy an earlier fact was filed against; a fact filed
  against the wrong copy is filed again in place with `growth research fact ... --replace <index>`.
- `ev.fact-sources` asks for a source for every number on the page, except numbers inside `<code>`, `<pre>` or `<kbd>`, inside
  an element with `aria-live`, and inside an element that has an attribute named in `growth.json`
  `research.counter_attributes` (for example `["data-count"]`): a widget's live counter or a date in a code sample is no
  claim. A vendor who writes a number as a word ("up to ten conversations") covers the page's "10": zero to twenty,
  "a dozen" and "twenty-four" style words are read as digits.
- A section with no rows says why: `growth research none <path> --key <key> paa "no People also ask box"`.

`growth research plan <path> --key <key>` writes the plan's target searches from the record, and `growth brief` puts the
record in the helper's brief. The gate then reads it: `ev.research-record` (complete, dated, no summary-only number),
`ev.vendor-numbers` (every amount of money on the page is a row read within 30 days; `growth.json` `research.fact_days`
changes the 30) and `ev.paa-answered` (every chosen question is answered on the page).

## Step 0b: pre-flight, then check as you go (rule 0a)

Before the first edit, `growth preflight <path> --type post --key <key>` must say PASS: shared site problems that
would fail the page are fixed first (their own commit), the planning evidence for this page type exists, and
`research/<key>-checkpoints.md` lists every check by when it runs. Give the helper that file with its generated brief
(`growth brief`). After **every** commit, run the gate on the preview and fix its FAILs before the next edit; the end
is a confirmation, not a repair. Nothing goes to the owner until `growth ready` says READY (the golden rule).

## Steps

1. **Worktree:** branch `article/<slug>-update` (or `fix/` for a small correction).
2. Edit the content. Set `updated` to today: it drives the byline date, the structured data and the sitemap
   `lastmod` (rule 12). **Never change `date`** (the publish day) on a live post: moving it forward can hide the post
   at the next build.
2a. When the new copy is written as a `page-draft.md` first (the research playbook's stage 9), run `growth words <page folder>` before the
   reader review (rule 93): fix every FAIL (British spelling, day-month-year date, a period outside the quote mark) and have a person
   confirm each WARN.
3. A removed section: check no other page links to its heading (`#anchor`). A heading's anchor is its text, lower
   case, with hyphens (rule 85).
4. A new cover: [images](images.md).
5. A post taken down: mark it as a draft and add its old address to the redirect list (a 301 to the page that took its
   topic, or a 410). See [lost-pages](lost-pages.md). That needs the owner's yes.

## Checks

Everything in [new-post](new-post.md), plus: search the whole site source for the old wording; nothing is left.

## Traps we already fell into

- Moving `date` forward to "refresh" a post: it disappears. Use `updated`.
- Moving a post to another group changes its address. That is a redirect job with the owner's yes.
- A post refreshed but its excerpt and meta description still describe the old version.
- More in [../lessons.md](../lessons.md).

## Done when

The live page shows the change, `updated` shows the day it was released, every check passes, and the task step is
ticked.
