---
title: Playbook - deep research before any page is written
version: 0.4.0
updated: 2026-12-10
license: CC BY 4.0
---

# Playbook: deep research before any page is written

**Version 0.4.0 (trial) · 10 Dec 2026.** Tried on three real pages (an industry landing page, then a blog guide and a
use-case landing page that were already live), and reviewed three times. It becomes 1.0.0 when the scorecard below passes on three page types.
Until then, treat each stage as required, and add what each trial teaches to "Traps we already fell into".

0.4.0 makes the research **reader-first**. Three drafts passed every page check and still missed what the reader needed,
because each was built from rival pages' topics and our own facts, not from the reader's questions in the order they ask
them. So: stage 5 (real people) is stricter and cannot be skipped; a new **stage 5b writes the reader map** (who the reader
is, their buying stage, and their questions in order); stage 7 adds an **outline challenge**; the brief and the draft follow
the reader's order; a **reader review** reads the draft as the reader before the owner does; and every review adds a line to
a **lessons file** the next run reads first. See "Third review".

0.3.0 changes the method: **a run no longer stops at the brief.** Every run produces the brief and the updated page draft
together; the owner reviews both at once and may send the brief back. Only publishing, and any live change, waits for the
owner's yes. It also adds the lessons of the second trial (see "Second trial") and the first-time notes below.

0.2.0 added: stages run side by side where they can; a fallback for stage 5 when forums are blocked; stage 9, writing from
the brief; the scorecard that measures the method; and the first trial's results.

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
**section-by-section brief and the updated page draft, produced together.** The owner reviews both at once. The draft is
a file beside the old page, so writing it needs no approval; only publishing does.

## When to use it

Before any page is written or rebuilt: money page, industry or use-case landing page, guide, post. It is the research
step of [money-page](money-page.md), [cluster-redesign](cluster-redesign.md), [new-post](new-post.md) and
[update-post](update-post.md). Unit of work = **one core search** (the phrase the page should win), not one URL.

## Before you start

0. **Read the lessons first.** Read the project's `research/lessons.md` (if it exists) and the kit's
   [book/lessons.md](../lessons.md), and apply them. Every reader review and every owner comment on a draft adds a line to
   `research/lessons.md` (see "The lessons file").
1. Find the core search from data, not guesswork: the page's Search Console queries (the analytics connector gives the
   top queries per page; read every 93-day window back to the start of the data you need).
2. **Keep the page's own work folder clean** (for example `deliverables/<row>/`): on top it holds only the two files the
   owner reads, `BRIEF.md` (stage 8) and `page-draft.md` (stage 9). Everything else goes in its `research/` folder:
   `PROGRESS.md` (a stage table: stage, status, output file; and a log with a time on every line), the stage files,
   `scorecard.md`, the draft's numbers ledger, review notes, any older version of the page (`research/old-version/`),
   and `raw/` (every source read, saved the same day, word for word for the parts used). A page folder with many files on
   top hides the two that matter (a real project's owner, 10 Dec 2026).
3. **Read what the project already knows before calling anything "open":** its product facts file, its brand rules and
   earlier research records. In the trial a fact was put to the owner as an open question while the answer sat in the
   project's own product facts file.
4. Open a task with the stages as steps: `growth tasks add "<title>" "<owner's words>" --playbook deep-research` copies
   the list below into the task. Tick each step with its output file as it finishes (`growth tasks tick`).
5. Tell the owner the plan in a few lines, and give one short progress line per finished stage.
6. **Stage 0, pick the core search from data.** Take it from Search Console's named searches for the page first, then
   the keyword tool (stage 4). Write down when it differs from the phrase in the page's title, and why: in the second
   trial the real search was not the title's phrase on the landing page.
7. **Page already researched?** Reuse its facts and raw sources: point to the raw files, do not read them again. Re-read
   Google if the saved read is older than about 14 days or the page changed since. Always redo stage 1 when the earlier
   work skipped it.
8. **First-time notes.** Run every command from the project folder with full paths, and never leave the shell inside a
   deliverable folder (session tools may write files into the current folder). Times in the log come from the tools
   (`growth tasks step`, `growth tasks tick`), never typed by hand.

The task steps (copied by `growth tasks add ... --playbook deep-research`):

<!-- growth-steps -->
1. Before you start: core search from data (stage 0), the project's own facts and earlier research read, page folder made with only BRIEF.md and page-draft.md on top, the rest in research/ (PROGRESS.md, raw/)
2. Stage 1. Who searches and what they want
3. Stage 2. Our own data
4. Stage 3. The top results, read in full
5. Stage 4. Search numbers
6. Stage 5. Real people (buyers or doers first; 5+ sources; never skipped)
7. Stage 5b. The reader map (the reader, their buying stage, their questions in order) and `growth research reader`
8. Stage 6. Facts for each section
9. Stage 7. Honest fit check and outline challenge
10. Stage 8. The brief, section by section, in the reader's order
11. Stage 9. The updated page draft, written from the brief, checked, scored
12. Reader review: an independent reader reads the draft as the reader; fix, then show the owner the brief and the draft
<!-- /growth-steps -->

## Run stages side by side

The stages are numbered for the brief, not for the clock. Start every stage whose inputs exist, at the same time (one
agent or one browser tab each, inside the project's limits on agents and browsers):

| Stage | Needs first | Runs alongside |
|---|---|---|
| 1 Who searches | nothing | 2, 4, 5 |
| 2 Our own data | nothing | 1, 4, 5 |
| 3 Top results read in full | the result list from stage 1 | 2, 4, 5; the pages themselves are read side by side (they are not Google) |
| 4 Search numbers | nothing (the core search) | 1, 2, 3, 5 |
| 5 Real people | nothing | all of 1 to 4 |
| 5b Reader map | 1, 3 and 5 | 2, 4 and 6 |
| 6 Facts per section | the must-haves and gaps from stage 3 | facts already known to be needed can start at once |
| 7 Fit check and outline challenge | 1, 3, 5b and 6 | nothing |
| 8 Brief | 1 to 7, with 5b | nothing |
| 9 Draft, then the reader review | 8 (it starts the moment the brief is written; no yes needed) | nothing |

Limits that stay serial whatever the speed: Google reads go through `growth pace google`, one turn for all agents together;
a site marked no-crawl gets one fetch per page; the owner's keyword tool is read in one tab. In the trial, stages 1 to 7 took
about 75 minutes one after another; run side by side, 2, 4 and 5 fit inside the time of 1 and 3.

## Steps

### Stage 1. Who searches and what they want
- Read Google for the core search in the primary market and a second market (`growth pace google` before every read;
  add `pws=0`; one request at a time). Save: AI answer (yes/no and what it covers), the organic order, People also ask,
  related searches.
- **Read Google with the browser tool's read-the-page-text action, not a script run in the page**: browser extensions block scripts on result pages.
- **Check for the browser's real location leaking** into the AI answer and the local results (a second market read can
  show the real city). Set the region in Google's settings, or write the leak in the raw file so nobody counts it as
  that market's answer.
- Say what the search **means** to Google (count the results per meaning) and to whom.
- A reader table: role, the job they are trying to get done, which top result shows it.
- "For" and "not for": which readers the page serves and which it should send elsewhere.
- **Name two groups of people:** the ones who would **buy or do** the job the page is for (the business side, for example
  the fleet that sends the messages) and the ones it **affects** (for example the people who receive them). Stage 5 reads
  the first group first.

### Stage 2. Our own data
- Search Console for the page: showings, clicks, average position per 93-day window; the named searches and their
  share of all showings; countries.
- **Index history:** days with no rows, "crawled, not indexed", last crawl. Do the same for **sibling pages on the same
  topic**: if two of our pages were dropped together, they compete, and the brief must give each a separate job.
- Other pages of ours that show for the same searches.
- Analytics: visits by source, search and AI visits, leads, exits. Flag visits that look like the team's own.

### Stage 3. The top results, read in full
- Read the top 8 to 10 pages for the core search, plus 3 to 5 close variants (other phrasings in Search Console or
  related searches). Read the rendered page (use the browser tool's read-the-page-text action if scripts are blocked).
- **Helpers get full URLs copied from the results**, never the shortened address Google displays (the shortened form was
  wrong 4 times out of 11). Name a fallback reader in the helper brief: a plain page request, if the browser read fails.
- Every saved page starts with a header (address, read date, HTTP status). A page read with an HTTP 4xx or 5xx answer is
  an error page, not a source: read it again or take another. `growth research sources research/raw` flags any
  saved file whose header says so.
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
- A missing difficulty score is no reason to spend a credit: write "unknown".
- Mark brand-new or company-name phrases as doubtful; do not plan on them.
- The total decides how many pages the topic can feed. A small niche gets one strong page, not several thin ones.

### Stage 5. Real people
- Forums, communities, reviews, Q&A: the readers' own words for their pains and questions. Short quotes with links.
- **Read the people who would buy or do the job the page is for** (the business side), not only the people it affects.
  Read that group first; a page about sending messages is read from the sender's side, not the receiver's.
- **At least 5 saved sources, from at least 2 kinds of places** (forums, Q&A, reviews, community threads, support
  questions, the project's own sales or support emails). If fewer exist, write how many and where you looked.
- A site behind a robot check or blocked by the browser: write "not readable" and move on. Never get round a check.
- **Start the stage 5 file with a line `Status: done | partial | blocked`** (in its first 15 lines); the reader check reads it.
- **When the forums are closed, use the next sources of the readers' own words**, in this order: People also ask and
  related searches (stage 1); the wording of the page's own Search Console queries (stage 2); review sites' public
  reviews of the tools the reader uses (the complaints are the pains); public Q&A on the vendor help pages read in stage 6;
  the project's own support or sales notes (anonymised, never names or numbers). Record which ones were used.
- **Stage 5 cannot be skipped.** If it is blocked, stages 8 and 9 wait. When every site blocked automated reads, log the tries and mark it partial (see stage 5b). Never write the brief from rival pages alone (three
  drafts did, and missed the reader's questions).

### Stage 5b. The reader map (after stages 1, 3 and 5)
Write `research/reader-map.md`. Print the template with `growth research reader --template`.
- One line each: **Reader** (their role), **Buying stage** (one of: problem-aware, solution-aware, comparing, ready to
  try) with its evidence, **Worry**, **Job**, **Objection**, and the **Next step** that fits the stage.
- A question table, the reader's first question to their last, at least 8 rows:
  `| Q | Question (the reader's words) | When they ask it | Source | Label | Section |`.
  Ids are Q1, Q2, ... Source is a raw file under `research/raw/` or a stage file. Label is proven, likely or guess.
  Section is the number of the draft's H2 section that answers it (0 or "hero" for content above the first H2); it is
  filled at stage 8 from the brief's plan and checked against the draft at stage 9.
- **"Proven" means the reader asks it, not that the answer is sourced.** Label a question proven only when there is
  evidence that readers ask it: their own words in a forum, review or support message, a search with volume, or a People
  also ask box. A fact from a primary source (stage 6) shows the answer is right; it does not show anyone asks. Use
  likely or guess for the rest.
- **Write the Label cell as one word** (proven, likely or guess); a short note may follow it ("proven (small group)").
  **Section** is the number of the draft's H2 section that answers the question; "hero" (or 0) means the part above the
  first H2, and a cell may list several ("hero, 3" or "2 + 5"). A source may be written relative to `research/`, to the page
  folder or to the project, and one cell may list several, separated by commas, semicolons or "+".
- **Every stage 5 file carries one line in its first 15 lines: `Status: done | partial | blocked`.** The reader check
  reads that line, not the free text (blocked is a problem, partial a note, no line a note asking for one).
- **When every forum and review site blocks automated reads,** record the tries in a raw log file (what was tried, when,
  what came back), label the questions "likely", and let the stage-5 file say `Status: partial` (not blocked). The reader
  check allows it and prints a note. Stages 8 and 9 may go on; say in the brief that the questions are likely.
- Questions come from stage 5 first, then People also ask, Search Console queries and the top results' headings. A
  topic that only rival pages cover is not a reader question until a real person asks it.
- Run `growth research reader <page folder>` to check the map (and, once there is a draft, the draft against it).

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
- **Outline challenge.** Lay the live page's (or old version's) outline against the reader map. List the sections that
  answer no question (cut or shrink them, with their word count) and the questions no section answers (add them). A brief
  may only keep the old outline (a "tune-up") when the challenge shows every question is answered, in order.

### Stage 8. The brief, section by section (reviewed with the draft)
**Open the brief with a "Page to make" table**, before anything else: the page type to make (blog guide, landing page,
use-case page, comparison, list...), why that type (what stage 3 found: the types of the pages that win the core search),
the address, the core search, and links to `page-draft.md` and `research/`. The owner sees at a glance what is being
built and why (a real project's owner, 10 Dec 2026, asked for the suggested page type on top).
Then a short **"Reader and stage"** block from the reader map (reader, buying stage, worry, job, objection). Sections
follow the reader's order, and the last section gives the next step that fits the stage.
For every section of the planned page:
- the reader question it answers (its **Q ids** from the reader map) and who asks it (stage 1, 5);
- the must-haves it covers (stage 3) and the gap it wins on;
- the facts it uses, each with its raw file (stage 6);
- keep / cut / add against the current page, **with the reader reason**, not "has a source";
- the heading as a plain statement that answers the reader's question (a question only where people really ask it that way);
- the length the content needs (no word target; stage 3 shows the range that wins).
Fill the Section column of the reader map as you go. Then: the page type, the core search and its variants, which sibling page owns which search, the measures
(searches and pages to watch at day 7, 14, 28 and 56). The brief is `BRIEF.md` on top of the page folder. Stage 9 starts at once; the brief does not wait for a yes. The
owner sees a short summary in chat plus both files (brief and draft) and may send the brief back; if so, the draft is
redone from the changed brief.

### Stage 9. The updated page draft (runs straight after stage 8)
- **Open the draft with a "Page details" table, not a YAML block** (`---` lines with `title:` ...): a YAML block reads
  as one run-on paragraph in many Markdown viewers (the owner's screenshot, 10 Dec 2026). Rows: page type to make, why
  this type, address (URL), slug, title (H1), SEO title, meta description, category, author, and a link to `BRIEF.md`.
  Say the table is not part of the page, and end it with a `---` line before the page's H1. A page check that reads
  the old YAML block must read these rows too.
- Write the draft section by section from the brief, in its order, with its headings. A section the brief does not have
  is not written; a fact the brief does not point to is not used. It is `page-draft.md` on top of the page folder, beside `BRIEF.md`; nothing live changes.
- Example messages and templates use **[brackets]** for the details (`Load [id]: pickup moved to [time]`), never made-up
  numbers: invented figures fail the number check and read as real data.
- **Run the project's page checks on the draft before the owner sees it** (the article gate or `growth gate`): banned
  claims, sourced numbers, paragraph length, each page linked once, the closing call. In the trial the check caught a
  sentence the owner's rules ban, before anyone read it.
- **Say where the draft lives.** A project's page check may find its evidence by the page's folder name. Run the check on
  `page-draft.md` in the page's own folder (evidence and ledger are looked up in its `research/` too), or pass the page id, and never trust a pass on a copy in an odd folder (the check may
  have read other evidence than the draft's).
- **Keep a draft numbers ledger in `research/`** (`research/numbers-ledger.json` or `research/draft-numbers.md`): every number in the draft, the raw file it comes from,
  or "ours" for the business's own figure. The sourced-numbers check and the reviewer read it.
- Keep the old version untouched in `research/old-version/`; score both on level 2 of the scorecard below and show the owner the
  table with the draft and the brief.
- **Reader review, before the owner sees anything.** An independent reviewer (not the writer, a different model where
  possible) reads the draft AS the reader of the map, at that buying stage, with the reader map in hand. They return:
  questions answered, N of M; answers that come out of order; missing questions; sections that serve no question
  (filler, with their words); whether the next step fits the stage; and a verdict. Fix what they find, then show the
  owner. Also run `growth research reader <page folder>`; it checks the same mapping by count.
- The independent review and the usual release steps of the page's own playbook follow; **publishing and any live
  change wait for the owner's yes**. This playbook ends at the draft.

## The lessons file

Every reader review and every owner comment on a draft adds **one dated line** to the project's `research/lessons.md`: what
the reader needed that we missed, and the rule for next time (no names, no addresses). The next run reads it first
("Before you start", step 0), together with the kit's [book/lessons.md](../lessons.md). This is how the method learns.

## Measure the method: the scorecard

The method is judged on three levels, on more than one kind of page. Keep `scorecard.md` in the page's `research/` folder.

| Level | When | Measures |
|---|---|---|
| 1. The research | after stage 8 (shown with the draft) | core search found from data; top pages read in full; page type checked; search numbers; sibling pages checked; real people's words; facts from primary sources; fit check; a plan per section; time and money spent |
| 2. The page | after stage 9, shown to the owner with the draft | must-haves covered (of the coverage map); gaps covered; reader questions answered, in order: N of M; reader needs from the fit table answered; pains told as real moments; question headings (FAQ only); claims proven false or unsourced (0); the owner's own read |
| 3. Results | day 7, 14, 28 and 56 after going live | indexed with no gap days; average position of the core search; showings and clicks; variant searches that show the page; search and AI visits and leads; sibling pages keep their own searches |

Run it on three page types before 1.0.0: an industry or use-case landing page, a blog post, and a money or comparison
page. Pass: all three win levels 1 and 2, and none does worse than before at level 3 by day 28. A small search (tens a
month) gives small numbers, so day 56 counts more than day 7.

## First trial: what the method changed (an industry landing page, 8-9 Dec 2026)

Old method vs this playbook, on the same page:

| Measure | Old method | This playbook |
|---|---|---|
| Core search found from the page's own data | no ("no queries named") | yes, with its showings and position |
| Top results read in full | 0 pages | 9 rival pages plus ours, page type of each |
| Page type checked against what wins | no | yes (landing pages won 6 of 8 and 7 of 8 in two markets) |
| Sibling page competition | not checked | found (two pages dropped from the index together) and split by audience |
| Reader needs in a fit table | none | 12, of which 4 the product does not meet, each with what to do instead |
| Must-haves covered by the page | 6 of 7 | 7 of 7 |
| Gaps no top result covers, covered | 3.5 of 4 | 4 of 4 |
| Question headings | 10 of 10 | 3, the FAQ only |
| Time and money | not recorded | about 75 minutes of research, nothing spent |

Fair note: the old draft already had good, sourced facts. What it lacked was the frame: the readers' problems, the page
type, the honest fit and the split with a sibling page. The old method's research was weak at understanding the search
and the reader, and strong at checking facts; this playbook keeps the second and adds the first. Level 3 is not measured
yet, and real people's words (stage 5) are still missing.

## Second trial (9 Dec 2026): a blog guide and a use-case landing page, both already live

Both pages already had strong, current facts. What the method found was not wrong facts:
- **(a) The real search is not always the title's phrase.** On the landing page, the search people really used differed
  from the phrase in the page's title (stage 0 now checks this).
- **(b) The readers' top worry was answered by a product feature the page never mentioned.** Readers wanted proof that a
  message arrived; the product already had a feature for it. Stage 7's fit table found it.
- **(c) The blog guide lost on shape, not facts.** It had no copyable checklist; the pages that won did.
- **(d) One saved source was an error page.** Its header said HTTP 404 and it was nearly cited. The kit now flags it.

## Third review (10 Dec 2026): the facts were right, the questions were not

Three independent reviews of three drafts (a blog guide, a use-case landing page, an industry landing page) agreed. The
page checks passed, yet the drafts did not cover the depth, the questions or the mindset of the reader. Four causes:
1. **No stage turned the reader into questions.** Nothing listed what the reader asks, in the order they ask it, and at
   which buying stage. Stage 5b now does.
2. **Stage 5 read the wrong people, or was skipped.** It read the people who receive messages, not the businesses that
   send them, or it was marked blocked and the brief went ahead anyway. Stage 5 now reads the buyers first, needs 5
   sources, and cannot be skipped.
3. **The brief was capped as a tune-up.** "Nothing removed, about 300 words more" meant the old outline was never
   questioned. Stage 7's outline challenge now tests it against the reader's questions.
4. **Nobody read the draft as the reader before the owner did.** The reader review now does, and its findings go in the
   lessons file.

## Checks

- Every stage file exists and is ticked in the task with its output.
- Every fact in stage 6 and every claim in the brief points to a raw file read on a stated date.
- Stages with no inputs between them were started together (see "Run stages side by side"), and `PROGRESS.md` shows it.
- Every finding is marked **proven** (from data or a source), **likely** (a reading of the evidence) or **untested** (a plan).
- The brief has no section without a reader question, and no reader need from stage 7 is missing.
- `research/reader-map.md` exists, has at least 8 questions in the reader's order, and `growth research reader <page folder>` passes.
- Stage 5 was done (at least 5 sources from 2 kinds of places), and the reader review ran before the owner saw the draft.

## Traps we already fell into (trials, 8 and 9 Dec 2026)

- **Pages that compete.** Two pages of the same topic were dropped from Google's index for about a month and came back
  together. The keyword tool put both phrases in one "parent topic". Check siblings' index history (stage 2) and parent
  topics (stage 4) before planning the page.
- **The keyword tool reads a comma list in the address as one phrase.** Paste the list into its keyword box instead.
- **The "related terms" report** returned only broad, generic phrases for a niche search: use matching terms
  per seed phrase instead.
- **A data marketplace login that was not the owner's.** The connected account belonged to another team. Check the
  account before spending; spend nothing when it is unclear.
- **Unreadable sources:** a large forum blocked by the browser extension, another behind a robot check, a vendor help
  centre behind a sign-in. Record them as "not readable" and use the next primary source.
- **A neighbouring platform already does the job.** A large platform the readers already use already sends the same alerts itself, which
  made the obvious pitch weak. Read the neighbours' own help pages before writing a pitch.
- **Old rule pages.** A regulator's fact sheet carried 2013 penalty amounts. Check the current amounts before quoting.
- **A question put to the owner that the project's own files already answered.** Read the product facts and earlier
  research first (Before you start, step 3).
- **Made-up numbers in example texts** failed the number check; use [brackets].
- **A banned sentence reached the draft** (a free extra the owner never wants mentioned). The page check caught it; run it
  before the owner reads (stage 9).
- **A saved source that was an error page** (second trial): the file header said it was read with HTTP 404. Check the
  header of every saved page (`growth research sources`).
- **Shortened result URLs sent to helpers** were wrong 4 times out of 11. Copy the full address.
- **A second market read showed the real city** in the AI answer and local results: the browser's own location leaked.
- **Files written into a deliverable folder** by session tools when the shell was left inside it. Run every command from
  the project folder with full paths.
- **Log times typed by hand** drifted from the tools' clock. Let `growth tasks step` and `growth tasks tick` stamp them.
- **The old method's outputs:** about 97% question headings and rebuilt pages shorter than the old ones. Stage 8's
  heading and length rules exist because of this.

## Done when

The page folder has only `BRIEF.md` and `page-draft.md` on top, and `research/` holds the stage files (stages 1 to 7, with the reader map as stage 5b, each with its raw files), the task's steps are ticked with their outputs, and `PROGRESS.md`
says every stage is done (stage 5 done or partial; any other stage done or blocked, with the reason). Stage 9 is done too: the draft is written from the brief, passes
the project's page checks, passes the reader review, and is scored on level 2 of the scorecard beside the old
version, and the **project's** `research/lessons.md` (not the page's) has a line for each review. The owner has the brief and the draft together. Nothing is published: the page's own playbook takes it from
there, and publishing waits for the owner's yes.
