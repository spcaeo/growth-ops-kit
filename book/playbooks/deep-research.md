---
title: Playbook - deep research before any page is written
version: 0.1.0
updated: 2026-12-08
license: CC BY 4.0
---

# Playbook: deep research before any page is written

**Version 0.1.0 (trial) · 8 Dec 2026.** Being tried on one real page first. It becomes 1.0.0 when the owner approves the
trial page's brief and the page's numbers are measured. Until then, treat each stage as required, and add what the trial
teaches to "Traps we already fell into".

## Why this playbook exists

A real project's owner read finished pages and found them thin, written like an FAQ, and not deep (8 Dec 2026): "the
process of growth kit to generate content", "the way we are writing content" and "the way we are using GSC and analytics
data" were all wrong, and "each section research done before the content is written is not correct and deep, and what
needs to go and what actually matters is also important". The checks in the old method showed why:
- research was done per page, never per section, and the research record had no place for what the top results contain;
- most rules were bans, so review found wording faults, not missing depth;
- Search Console was read as a baseline, not to decide what the page must answer;
- keep or cut was decided by "has a source", not by "does the reader need it";
- almost every heading was a question, and rebuilt pages came out shorter than the pages they replaced.

This playbook puts the reader and the search results first, then facts, then an honest fit check, and ends in a
**section-by-section brief the owner approves before a word of the page is written.**

## When to use it

Before any page is written or rebuilt: money page, industry or use-case landing page, guide, post. It is the research
step of [money-page](money-page.md), [cluster-redesign](cluster-redesign.md), [new-post](new-post.md) and
[update-post](update-post.md). Unit of work = **one core search** (the phrase the page should win), not one URL.

## Before you start

1. Find the core search from data, not guesswork: the page's Search Console queries (the analytics connector gives the
   top queries per page; read every 93-day window back to the start of the data you need).
2. Make the folder `deep-research/` inside the page's own work folder (for example `deliverables/<row>/deep-research/`) with `PROGRESS.md` (a stage table: stage, status, output file;
   and a log with a time on every line) and `raw/` (every source read, saved the same day, word for word for the parts used).
3. Open a task with the eight stages as steps (`growth tasks add`, then `growth tasks step`). Tick each step with its
   output file as it finishes.
4. Tell the owner the plan in a few lines, and give one short progress line per finished stage.

## Steps

### Stage 1. Who searches and what they want
- Read Google for the core search in the primary market and a second market (`growth pace google` before every read;
  add `pws=0`; one request at a time). Save: AI answer (yes/no and what it covers), the organic order, People also ask,
  related searches.
- Say what the search **means** to Google (count the results per meaning) and to whom.
- A reader table: role, the job they are trying to get done, which top result shows it.
- "For" and "not for": which readers the page serves and which it should send elsewhere.

### Stage 2. Our own data
- Search Console for the page: showings, clicks, average position per 93-day window; the named searches and their
  share of all showings; countries.
- **Index history:** days with no rows, "crawled, not indexed", last crawl. Do the same for **sibling pages on the same
  topic**: if two of our pages were dropped together, they compete, and the brief must give each a separate job.
- Other pages of ours that show for the same searches.
- Analytics: visits by source, search and AI visits, leads, exits. Flag visits that look like the team's own.

### Stage 3. The top results, read in full
- Read the top 8 to 10 pages for the core search, plus 3 to 5 close variants (other phrasings in Search Console or
  related searches). Read the rendered page (page text if scripts are blocked).
- Per page: address, rank per market, **page type (landing page or blog/guide)**, rough words, the heading outline.
- Count the page types per search: the type that wins the core search is the type we build. A different type that wins
  the variants is a candidate for a second page later, linked, never competing.
- **Coverage map:** what every or nearly every top page covers (must have), what only one or two cover (ideas to do
  better), what none covers well (our chance). Then our current page against the map.

### Stage 4. Search numbers
- Use the owner's own keyword tool first, read only (for example a keyword research account already signed in in the
  owner's browser). Never spend credits on refreshes without a yes.
- A paid source only with the owner's yes, and only from an account that is clearly the owner's. Check whose account it
  is before the first call.
- Record: monthly searches for the core and its variants per market, difficulty, the tool's "parent topic" (it shows
  which of our pages chase the same topic), the cluster's total, and what the top pages also rank for.
- Mark brand-new or company-name phrases as doubtful; do not plan on them.
- The total decides how many pages the topic can feed. A small niche gets one strong page, not several thin ones.

### Stage 5. Real people
- Forums, communities, reviews, Q&A: the readers' own words for their pains and questions. Short quotes with links.
- A site behind a robot check or blocked by the browser: write "not readable" and move on. Never get round a check.

### Stage 6. Facts for each section
- For each must-have and each gap: the facts it needs, from **primary sources** (the official text of a law or rule,
  a vendor's own help pages and pricing, the product's own docs). Word for word in `raw/`, with address and read date.
- Note the date on the source; an old figure is checked against the current one before it is quoted.
- Read what **neighbouring tools already do** (the platforms the reader already uses). If they already do the job, the
  pitch changes; the fit check needs this.
- Reuse facts checked earlier (point to the raw file); list every check still open.

### Stage 7. Honest fit check
- A table: reader need | what the product does today (does / partly / does not) | what the page says.
- Never delete a reader need because the product does not meet it: say how the reader gets it done (another kind of
  tool, a work-around), in one honest line.
- The positioning falls out of this table: who the page is strongest for, and who it is not for.

### Stage 8. The brief, section by section (the owner approves it)
For every section of the planned page:
- the reader question it answers and who asks it (stage 1, 5);
- the must-haves it covers (stage 3) and the gap it wins on;
- the facts it uses, each with its raw file (stage 6);
- keep / cut / add against the current page, **with the reader reason**, not "has a source";
- the heading as a plain statement (a question only where people really ask it that way);
- the length the content needs (no word target; stage 3 shows the range that wins).
Then: the page type, the core search and its variants, which sibling page owns which search, the measures
(searches and pages to watch at day 7, 14, 28 and 56). The owner sees a short summary in chat plus the file, and says
yes before any writing starts.

## Checks

- Every stage file exists and is ticked in the task with its output.
- Every fact in stage 6 and every claim in the brief points to a raw file read on a stated date.
- Every finding is marked **proven** (from data or a source), **likely** (a reading of the evidence) or **untested** (a plan).
- The brief has no section without a reader question, and no reader need from stage 7 is missing.

## Traps we already fell into (trial, 8 Dec 2026)

- **Pages that compete.** Two pages of the same topic were dropped from Google's index for about a month and came back
  together. The keyword tool put both phrases in one "parent topic". Check siblings' index history (stage 2) and parent
  topics (stage 4) before planning the page.
- **The keyword tool reads a comma list in the address as one phrase.** Paste the list into its keyword box instead.
- **The "related terms" report** returned only generic phrases (mass texting) for a niche search: use matching terms
  per seed phrase instead.
- **A data marketplace login that was not the owner's.** The connected account belonged to another team. Check the
  account before spending; spend nothing when it is unclear.
- **Unreadable sources:** a large forum blocked by the browser extension, another behind a robot check, a vendor help
  centre behind a sign-in. Record them as "not readable" and use the next primary source.
- **A neighbouring platform already does the job.** A large fleet platform already sends its own text alerts, which
  made the obvious pitch weak. Read the neighbours' own help pages before writing a pitch.
- **Old rule pages.** A regulator's fact sheet carried 2013 penalty amounts. Check the current amounts before quoting.
- **The old method's outputs:** about 97% question headings and rebuilt pages shorter than the old ones. Stage 8's
  heading and length rules exist because of this.

## Done when

The eight stage files exist, the task's steps are ticked with their outputs, `PROGRESS.md` says every stage is done
(or blocked, with the reason), and the owner said yes to the stage 8 brief. Only then does the page's playbook move on
to writing.
