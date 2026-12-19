---
title: Playbook - deep research before any page is written
version: 0.6.0
updated: 2026-12-14
license: CC BY 4.0
---

# Playbook: deep research before any page is written

**Version 0.6.0 (trial) · 14 Dec 2026.** Tried on five real pages (an industry landing page, a blog guide, a use-case
landing page, then a use-case page and a rules guide done fast with 3.5.0), and reviewed three times. It becomes 1.0.0
when the scorecard below passes on three page types.
Until then, treat each stage as required, and add what each trial teaches to "Traps we already fell into".

0.6.0 adds **a fresh look and an editor's eye** (kit 3.8.0, a trial on one rules guide). A rules guide cited the right statute, passed every
check, an independent review and the gate, and a human editor then found six faults in ten minutes: an opening fact with no source link, two different
"checked" dates, no wrap-up and no FAQ, the same 14-line checklist printed twice, one piece of advice given in two sections, and two real legal changes
(an appeals court ruling and a state attorney general opinion) that the page missed while it said "checked Dec 9". So: a new **stage 6b** searches for what
changed in the last 24 months in every rule the page states (`growth research sweep`), the editor's five checks run in `growth research reader`
(`growth research editor`), each page shape says whether it needs a wrap-up and a FAQ, and reviewers read the draft with `kit/checklists/draft-review.md`.
See lessons 13.9, 13.10 and 13.11 in the book (13.11, kit 3.8.1: the editor also catches the same idea said in other words).

0.5.0 makes the method **fit any site and any kind of page** with **page shapes** ([book/page-shapes/](../page-shapes/README.md)).
Until now every page got the same research and the writer had to guess what a comparison page, a pricing page or a local
page must hold. Now stage 3 ends by **naming the shape** of the page to make (from the page types of the top results),
stage 5b **seeds the reader map from that shape's usual questions** (each one kept only with evidence, or dropped with a
reason), stage 8 follows the shape's skeleton, and stage 9's reader review uses the shape's checklist. The playbook also
reads the **site kind** (SaaS, e-commerce, local service, B2B services, publisher, marketplace) and tells stage 5 where
that kind of reader talks. It folds in the snags of the two latest trials (full result addresses, soft error pages,
context floods, the Google pace, the numbers ledger). See "Fourth and fifth trials".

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
- almost every heading was a question, and rebuilt pages came out shorter than the pages they replaced (a 9,000-word guide that ranked came back as 1,500 to 2,000 words that read like an FAQ; 14 Dec 2026, issue #132). Since 3.7.0 `growth research depth-kept` stops it.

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
3b. **Read the site kind.** Take it from the project config (a `site_kind` entry in `growth.json`, or the "Site kind" line of
   `docs/01-project-understanding.md`) when it is there. If not, ask the owner once, in one line with the six choices
   (SaaS, e-commerce, local service, B2B services, publisher, marketplace; a site may be two), and record the answer in
   `docs/01-project-understanding.md`. It sets where stage 5 looks for real people (the table in stage 5) and which
   "By site kind" line of the shape file applies.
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
1. Before you start: core search from data (stage 0), site kind, the project's own facts and research read, page folder with only BRIEF.md and page-draft.md on top, the rest in research/
2. Stage 1. Who searches and what they want
3. Stage 2. Our own data
4. Stage 3. The top results, read in full, the page shape named with its evidence
5. Stage 4. Search numbers
6. Stage 5. Real people (buyers or doers first; 5+ sources; never skipped; places chosen by site kind)
7. Stage 5b. The reader map seeded from the shape's questions (each kept with evidence or dropped with a reason) and `growth research reader`
8. Stage 6. Facts for each section, and stage 6b for a page that states rules (what changed in the last 24 months: `growth research sweep`)
9. Stage 7. Honest fit check and outline challenge
10. Stage 8. The brief, section by section, in the reader's order and the shape's skeleton
11. Stage 9. The updated page draft, written from the brief, checked, scored
12. Reader review with the shape's checklist: an independent reader reads the draft as the reader; fix, then show the owner the brief and the draft
<!-- /growth-steps -->

## Run stages side by side

The stages are numbered for the brief, not for the clock. Start every stage whose inputs exist, at the same time (one
agent or one browser tab each, inside the project's limits on agents and browsers):

| Stage | Needs first | Runs alongside |
|---|---|---|
| 1 Who searches | nothing | 2, 4, 5 |
| 2 Our own data | nothing | 1, 4, 5 |
| 3 Top results read in full, shape named | the result list from stage 1 | 2, 4, 5; the pages themselves are read side by side (they are not Google) |
| 4 Search numbers | nothing (the core search) | 1, 2, 3, 5 |
| 5 Real people | nothing | all of 1 to 4 |
| 5b Reader map | 1, 3 (the shape) and 5 | 2, 4 and 6 |
| 6 Facts per section | the must-haves and gaps from stage 3 | facts already known to be needed can start at once |
| 6b What changed recently (rules pages only) | the rules the draft or the brief names (stage 6) | 7 |
| 7 Fit check and outline challenge | 1, 3, 5b and 6 | nothing |
| 8 Brief | 1 to 7, with 5b | nothing |
| 9 Draft, then the reader review | 8 (it starts the moment the brief is written; no yes needed) | nothing |

Limits that stay serial whatever the speed: Google reads go through `growth pace google`, one turn for all agents together;
a site marked no-crawl gets one fetch per page; the owner's keyword tool is read in one tab. In the trial, stages 1 to 7 took
about 75 minutes one after another; run side by side, 2, 4 and 5 fit inside the time of 1 and 3.

## Steps

### Stage 1. Who searches and what they want
- Read Google for the core search in the primary market and a second market (`growth pace google` before every read;
  add `pws=0`; one request at a time). **Run `growth pace google` as its own command, never chained with another
  (`growth pace google && ...`).** A chain hides the wait: a read went out too early in a trial. The command waits for the turn
  and prints a line that starts with `GO`; with `--max-wait 0` it never waits and prints `WAIT <n> s` (exit 3). Read Google only after GO. Save: AI answer (yes/no and what it covers), the organic order, People also ask,
  related searches.
- **Re-check the browser's tab list before every Google read.** Another agent's work can close or recreate the shared
  tab group; never assume it lives.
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
- **Keep the FULL result addresses.** Read them from the result links on the page, never from the shortened text Google
  shows (the shortened form was wrong 4 times out of 11, and guessed addresses gave a 404, a soft 404 and a redirect). The
  page-text read does not show addresses. How to get them without a script on the result page: find the result with the
  browser tool's find action, then read that element: it prints the real link. If a script is allowed on the page, print
  only the host and path (an address with a query string may be blocked). **Save the full addresses in the stage 3
  raw file**, one per result with its rank. Never build an address from the display text. Helpers get these full URLs;
  `growth research outline` refuses a shortened one (it contains "..." or "›"). Name a fallback reader in the helper
  brief: a plain page request, if the browser read fails.
- **Read rival pages without flooding your context.** `growth research outline <url> --save research/raw --page <page folder>` fetches the
  page once, saves it with its header, and prints only the title, H1, the H2 and H3 list with words per section, total
  words, dates found and a soft-404 warning. Read a section in full only when it matters. Nine rival pages read as full
  text put about 60 KB into one conversation. On a site marked no-crawl, one fetch per page, and never retry around a block
  (403 or 429: say so and stop).
- Every saved page starts with a header (address, read date, HTTP status). A page read with an HTTP 4xx or 5xx answer is
  an error page, not a source: read it again or take another. **So is a "soft" error page:** a site may answer HTTP 200
  with a page that says "not found" or "doesn't exist", or with only a script shell of under about 150 words.
  `growth research sources research/raw` flags both kinds. A log of tries (not a page read) is not a source: keep it out of the numbers.
- **How many pages.** Read as many pages of the page's own type as the results hold, up to 10; add 3 to 5 close variants
  only when the variants show a different page type. On a small search with seven vendor pages, seven is enough: say so.
- Per page: address, rank per market, **page type (landing page or blog/guide)**, rough words, the heading outline.
- Count the page types per search: the type that wins the core search is the type we build. A different type that wins
  the variants is a candidate for a second page later, linked, never competing.
- **List every top result in a numbered table** in the stage 3 file: `rank | full address | raw file`, one row per page, each
  page saved in its own raw file (`growth research outline <url> --save research/raw --page <page folder>` does that). The reader check counts the
  top pages from this table. A page read whole that is short by nature (a help article, a local page) gets the header line
  `Read in full: yes (N words)`; a file of headings and word counts only is an outline, not a full read.
- **Name the shape.** End the stage 3 file with a "Shape" block: the shape (the file name in
  [book/page-shapes/](../page-shapes/README.md), for example `use-case-page`), the evidence (how many of the top results
  are that shape, and two or three titles that show it), what the other shapes in the results win, and its gate type.
  Open the shape file now: its "When this shape wins" part also lists the signs of a wrong pick. If no file fits, pick the
  closest and write what is missing.
- **Winning range.** Write down the words of each top page read in full. The middle half of them (25th to 75th percentile) is the **winning range** for this shape; `growth research reader` prints it. Stage 8 states the target depth from it.
- **Coverage map:** what every or nearly every top page covers (must have), what only one or two cover (ideas to do
  better), what none covers well (our chance). Add a column for **claims that disagree** between rival pages (three
  guides disagreed on one rule in a trial); check each against the primary source in stage 6. Then our current page against the map.

### Stage 4. Search numbers
- Use the owner's own keyword tool first, read only (for example a keyword research account already signed in in the
  owner's browser). Never spend credits on refreshes without a yes.
- A paid source only with the owner's yes, and only from an account that is clearly the owner's. Check whose account it
  is before the first call.
- Record: monthly searches for the core and its variants per market, difficulty, the tool's "parent topic" (it shows
  which of our pages chase the same topic), the cluster's total, and what the top pages also rank for.
- A missing difficulty score is no reason to spend a credit: write "unknown".
- **Keyword tool addresses (owner's tool):** put a space as `%20` in the phrase (a `+` is read as part of the phrase and
  answers "No data"); open the Matching terms report from its own address, not the overview, which can say "No data"
  while the phrase has a volume. Search Console data starts on the date `list_sites` gives as the first day: do not read
  earlier windows.
- Mark brand-new or company-name phrases as doubtful; do not plan on them.
- The total decides how many pages the topic can feed. A small niche gets one strong page, not several thin ones.

### Stage 5. Real people
- Forums, communities, reviews, Q&A: the readers' own words for their pains and questions. Short quotes with links.
- **Read the people who would buy or do the job the page is for** (the business side), not only the people it affects.
  Read that group first; a page about sending messages is read from the sender's side, not the receiver's.
- **At least 5 saved sources, from at least 2 kinds of places** (forums, Q&A, reviews, community threads, support
  questions, the project's own sales or support emails). If fewer exist, write how many and where you looked.
- **Where real readers talk, by site kind** (from "Before you start", step 3b):

| Site kind | Look first at | Then at |
|---|---|---|
| SaaS | Review sites, community forums and subreddits, support tickets and sales call notes | The vendor's help-centre questions, comparison threads |
| E-commerce | Product reviews and Q&A on shops and marketplaces, returns reasons, size and fit threads | Hobby forums, social comments, customer-service emails |
| Local service | Map reviews, local groups, call notes and booking questions | Neighbourhood forums, review sites of the trade |
| B2B services | Sales call questions, RFP and tender questions, procurement threads | LinkedIn posts and community groups of the buyer's role, trade forums |
| Publisher | Comments, newsletter replies, social replies | Search questions, forum threads on the topic |
| Marketplace | Both sides' forums (sellers and buyers), support tickets, app reviews | Seller groups, dispute and fee complaints |

- **A quote file is an excerpt.** Write the word `excerpt` in the header of a file that holds only a few quotes from a thread
  (`Read: ... (HTTP 200, excerpt)`); without it the sources check flags a short file as a script shell. A log of tries, a page
  read with HTTP 403 and a "not found" page are not sources: the reader check leaves them out of the count and names them.
- **Always add** (they work when forums block automated reads): Google People also ask and related searches; searches
  with volume (stage 4); the site's own support and sales emails (never names, numbers or addresses). A Discourse forum
  thread's `.json` address returns every reply when the page text shows only the first.
- **No public proof for the core buyer?** Some buyers never write in public. Label their questions **guess, no public
  proof**, say so in the stage file, and ask the owner for anonymised support or sales emails (one question, with an
  example). Never fill the gap from the receiver's side or rival pages.
- **Reuse a sibling page's saved sources** by copying the file with a first line saying which page and day it came from.
- **Privacy:** a browser signed in as the owner can show the owner's own data inside a result (a Search Console box, an
  account email in the page tree). Use the figure only if it matches the analytics; never copy account details into a
  raw file.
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
- **Start from the shape.** Put a `Shape: <shape file name>` line at the top of the map. Copy the shape's question block
  (its "Questions this reader always asks") into the table as seeds. **Each seeded question is kept only with evidence**
  (a source and a label as below) **or dropped with a one-line reason** in a "Dropped seed questions" list under the table
  (for example "Q [n] dropped: no reader asks it; the product has no such feature"). Add every new question research found.
  The shape's questions save time; they are never proof. `growth research reader` prints a note for a seed question that
  is neither in the map nor listed as dropped.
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

### Stage 6b. What changed recently (rules pages)
**When it applies:** the page states laws, regulations, a regulator's rules or a platform's rules (the draft cites a statute or a regulation, names a law, a
court, a regulator or an attorney general, or says what a state or country requires). A page that states no rules (a tour of a product, a how-to with no law
in it) skips this stage; `growth research sweep` says "no rule sources found: no sweep needed" and the reader check leaves it alone. Stage 6 reads the primary
text of each rule; it never searched for what CHANGED after that text was read. A page can cite the statute correctly and still be out of date (a court has since
said it needs less than the page claims; a state attorney general has since changed what a state law covers).
- **Plan it:** `growth research sweep <page folder>` lists the rule sources it finds in the draft (statute and regulation citations, named laws and their
  acronyms, courts and regulators, places named beside a rule; `growth.json` `research.rule_markers` adds your own words) and prints the search plan for the last
  **24 months**: for each law a court ruling this year and last year, an appeals court ruling, the regulator's order, a new rule and one news search; for each place
  four searches for the place's own law as the page cites it (for example "Texas SB 140 attorney general opinion 2026", "SB 140 amendment 2026"), the topic, and new laws on the topic. `--save` writes `research/stage-6b-changes-sweep.md` (it never overwrites a file that differs from a fresh template in any
  way unless `--force`). It makes no web calls: you run the searches.
- **Run it:** write the day each search ran and what it found. For every change in the window (a court ruling, an order, an attorney general opinion, a new or
  amended law) save its **primary text** as a file in `research/raw/` (the draft and the brief never count) and add a row to the "Changes found" table: the change, its date, the raw file, **where the draft handles it**
  (a real heading of the draft, or `section N`) or **why it does not apply** (a sentence). Then set `Swept:` to the day you finished and `Status: done`.
- **The date rule:** the page's own check date ("as of", "checked", "updated", "reviewed") is **never later than `Swept:`**. Sweep again or change the date.
  `Swept:` older than 30 days is a note: sweep again before publishing.
- **The check:** `growth research reader` fails a rules page with no sweep file (an old folder made before 3.8.0 is swept the same way), with `Swept:` or `Status`
  not done, with fewer distinct searches (a valid day and a written finding) than one per law and one per place named with a rule (at least 3), with a law or place no search names, or with a change that has no saved raw file or no home
  in the draft. It prints `changes sweep: done <date>, N searches, M changes` on the depth line.

### Stage 7. Honest fit check
- A table: reader need | what the product does today (does / partly / does not) | what the page says.
- Never delete a reader need because the product does not meet it: say how the reader gets it done (another kind of
  tool, a work-around), in one honest line.
- The positioning falls out of this table: who the page is strongest for, and who it is not for.
- **Live-page claims the owner's rules ban.** List any claim on the live page that the brand rules or the facts file ban
  (an old price, a banned word, a promise the product does not keep); the brief removes each one.
- **Outline challenge.** Lay the live page's (or old version's) outline against the reader map. List the sections that
  answer no question (move, merge or deepen them, with their word count; **cut one only with a data reason**) and the questions no section answers (add them). **A section that earns searches is never filler:** it answers a reader question the map is missing, so add that question. Put the live page's searches (the research record, stage 2) next to each live section first: a section with impressions is an answer to a reader question. A brief
  may only keep the old outline (a "tune-up") when the challenge shows every question is answered, in order.

**Every stage file starts with a kit line.** `research/reader-map.md` and each `research/stage-*.md` carry, right under their heading,
`Kit: 3.6.1 (deep-research 0.5.0)` (for example; the installed kit's numbers): the kit and playbook that made them. `growth research stamp-version <page folder>` adds or updates it
(and the two `Made with` rows below) in one step, and changes nothing else.

### Stage 8. The brief, section by section (reviewed with the draft)
**Open the brief with a "Page to make" table**, before anything else: the page type to make (blog guide, landing page,
use-case page, comparison, list...), why that type (what stage 3 found: the types of the pages that win the core search),
the address, the core search, **the shape (with a link to its file in `book/page-shapes/`)**, and links to `page-draft.md` and `research/`. The owner sees at a glance what is being
built and why (a real project's owner, 10 Dec 2026, asked for the suggested page type on top).
**The table's last row says which kit made the brief:** `| Made with | Growth Ops Kit 3.6.1, deep-research playbook 0.5.0, 10 Dec 2026 |` (for example; the installed kit's numbers)
(the installed kit's version from `kit/VERSION`, this playbook's own version, today's date). `growth research stamp-version <page folder>`
writes it, and updates it when a later kit re-runs the page. Run it before the reviews: a project that keeps a hash of the reviewed draft would otherwise ask for a new review. It lets anyone tell which drafts were made before a new check existed;
`growth research reader` only notes an older or missing line, it never fails a page for its age.
Then a short **"Reader and stage"** block from the reader map (reader, buying stage, worry, job, objection). Sections
follow the reader's order, and the last section gives the next step that fits the stage. **Follow the shape's skeleton**
(its "Sections that answer them, in order") unless the reader map shows a better order; if you leave it, write one line
saying why in the brief.
For every section of the planned page:
- the reader question it answers (its **Q ids** from the reader map) and who asks it (stage 1, 5);
- the must-haves it covers (stage 3) and the gap it wins on;
- the facts it uses, each with its raw file (stage 6);
- keep / move / merge / deepen / add against the current page, **with the reader reason**, not "has a source"; a cut needs a data reason (below);
- **the ending, per the shape:** the brief names the wrap-up (3 to 6 lines of what to do next, not a summary of every section) and the FAQ plan from the shape's `shape-ending` block: a FAQ holds only questions the page did not answer, or the brief says `FAQ: none - <why>`;
- the heading as a plain statement that answers the reader's question (a question only where people really ask it that way);
- the length the content needs (no fixed word target): the brief states **the target depth from the data**: the live page's words, the winning range from stage 3 and the shape. A long page gets reading aids (a contents list, jump links, a short summary at the top of each long section), never cuts to a length.
- **A "Moved" table** in the brief (`## Moved`, columns `live section | draft section`): every live section that now sits under a new heading, merged into another section or split across several (join them with `+`). The draft section must exist and hold the live section's content: a row to a section that holds one line of its keywords is not believed. A section rewritten in new words under a new heading is often found without a row (by its own words), but the row makes it certain. A section that now lives on another page gets that page's address in the draft column (`/heat-pump-rebates/`).
- **A "Cuts" table** in the brief (`## Cuts`, columns `section | words | reason | data`), only for a real cut: every live section that is not in the draft, with a data reason. A real data reason is a number with its unit ("0 impressions in 90 days", "2 clicks in 16 months"), "said again in section 4" naming a real section of the draft, the address of the page that now owns it ("/about/"), or a named cause ("price out of date", "wrong", "not allowed by the brand rules", "the product no longer has it"). A bare number or "see 2 above" is not one, and neither is a count the research record contradicts ("0 impressions in 90 days" for a section whose searches show 1,400 impressions). A cut with no data reason fails `growth research depth-kept`. A section that earns searches is never cut: a data reason allows a shorter version, never under a quarter of its live words; to take it off the page, give the page that now holds it in the Moved table, or ask the owner.
Fill the Section column of the reader map as you go. Then: the page type, the core search and its variants, which sibling page owns which search, the measures
(searches and pages to watch at day 7, 14, 28 and 56). The brief is `BRIEF.md` on top of the page folder. Stage 9 starts at once; the brief does not wait for a yes. The
owner sees a short summary in chat plus both files (brief and draft) and may send the brief back; if so, the draft is
redone from the changed brief.

### Stage 9. The updated page draft (runs straight after stage 8)
- **Open the draft with a "Page details" table, not a YAML block** (`---` lines with `title:` ...): a YAML block reads
  as one run-on paragraph in many Markdown viewers (the owner's screenshot, 10 Dec 2026). Rows: page type to make, why
  this type, address (URL), slug, title (H1), SEO title, meta description (whole sentences, as the page check reads them), category, author, the shape, and a link to `BRIEF.md`.
  Its last row is the same `Made with` row as the brief's (kit version, playbook version, date; `growth research stamp-version <page folder>` writes it).
  Say the table is not part of the page, and end it with a `---` line before the page's H1. A page check that reads
  the old YAML block must read these rows too.
- Write the draft section by section from the brief, in its order, with its headings. A section the brief does not have
  is not written; a fact the brief does not point to is not used. It is `page-draft.md` on top of the page folder, beside `BRIEF.md`; nothing live changes.
- Example messages and templates use **[brackets]** for the details (`Load [id]: pickup moved to [time]`), never made-up
  numbers: invented figures fail the number check and read as real data.
- **Run the project's page checks on the draft before the owner sees it** (the article gate or `growth gate`): banned
  claims, sourced numbers, paragraph length, each page linked once, the closing call. In the trial the check caught a
  sentence the owner's rules ban, before anyone read it.
- **Run the language check on the draft** (rule 93): `growth words <page folder>` reads `page-draft.md` and prints FAIL for a spelling of another locale, a day-month-year date (when nothing suggests another reading) and a period or comma right after a closing quote of three words or more, and WARN for British wording, a numeral at a sentence start, a hyphenated range (`24-48 hours`), heading case and a verb in a case-study heading. Fix every FAIL before the reader review; a person confirms each WARN. For a cluster of pages, `growth words --cluster <page folders...>` flags one term written two or three ways (`ecommerce`, `eCommerce`, `E-Commerce`); set the form once in `growth.json` `terms`. The same list and locale as the built-page check (`growth.json` `spelling`, `spelling_allow`). What no pattern finds (misplaced modifiers, broken lists, missing verbs) is the "Language" block of the reader-review checklist.
- **Say where the draft lives.** A project's page check may find its evidence by the page's folder name. Run the check on
  `page-draft.md` in the page's own folder (evidence and ledger are looked up in its `research/` too), or pass the page id, and never trust a pass on a copy in an odd folder (the check may
  have read other evidence than the draft's).
- **Keep a draft numbers ledger in `research/`** (`research/numbers-ledger.json` or `research/draft-numbers.md`): every number in the draft, the raw file it comes from,
  or "ours" for the business's own figure. The sourced-numbers check and the reviewer read it. **Match rule of a
  project's check:** a ledger entry's text may have to be a verbatim piece of the draft sentence that holds the number (without
  its final full stop), with each table row listed as its own row, and dates and legal citations (a date written out, "6(6)")
  may need the full form. Read what your check expects before writing the ledger, or run it once on the first heading and
  one paragraph. The same goes for banned words: print the project's list of banned patterns before writing.
- Keep the old version untouched in `research/old-version/` (the live page's text, `.md`, `.html` or `.txt`; `growth research depth-kept` reads it); score both on level 2 of the scorecard below and show the owner the
  table with the draft and the brief.
- **Reader review, before the owner sees anything.** An independent reviewer (not the writer, a different model where
  possible) reads the draft AS the reader of the map, at that buying stage, with the reader map and **the shape's
  "Reader-review checklist"** in hand (each of its lines answered yes or no). They return:
  questions answered, N of M; answers that come out of order; missing questions; sections that serve no question
  (filler, with their words); whether the next step fits the stage; and a verdict. Fix what they find, then show the
  owner. Also run `growth research reader <page folder>`; it checks the same mapping by count and runs the language check (a FAIL is a problem, a WARN a note). **The reviewer reads with
  `kit/checklists/draft-review.md`** (an editor's eye: every opening fact sourced, one date, no list or advice said twice, the ending and FAQ per the
  shape, the changes sweep done, and the "Language" block: misplaced modifiers, broken lists, missing verbs, comparisons with nothing to compare against) and answers "would a human editor flag this in ten minutes?" before the owner sees the draft.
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

## Fourth and fifth trials (10 Dec 2026): a use-case landing page and a rules blog guide, done fast with 3.5.0

Two pages were done fast with the reader-first method (3.5.0), by agents who had not run it before.

**What worked**
- The reader map gave the draft its order. Reader reviews found the drafts answered nearly every question on the map, in order.
- The **outline challenge** found six sections that answered no reader question and moved or merged them into the sections that did.
  The lesson since 3.7.0 is to move, merge or deepen such a section and to cut one only with a data reason in the Cuts table:
  a section that earns searches is never filler, and rebuilt pages that cut freely came out shorter than the pages they replaced.
- The reader review found real faults the page checks missed: a forum sentence used as law, a rival's cell built from a
  page nobody opened, a missing setup rule (which field holds the value)  that would have failed silently, an FAQ that only
  repeated the sections, and a "proven" label on questions that were only sourced answers.
- Reading the buyer's side (the senders), not the receivers, changed the questions.

**The snags** (now fixed in this playbook or the tools)
1. The task steps copied 10 steps while the playbook listed 12 (an older copy of the kit). One source of truth: the
   steps come from the `growth-steps` block.
2. The kit's commands differed between two copies of the kit. Every project runs the same `growth` command.
3. Saved Google reads kept only the shortened address. Stage 3 now says how to keep the full address and save it.
4. A soft "not found" page (HTTP 200) and script-only pages passed the sources check. It now flags both.
5. Nine rival pages read as full text flooded the context (about 60 KB). `growth research outline` prints only the outline.
6. A chained `growth pace google && ...` skipped the wait. The pace is its own command and its answer starts with GO or WAIT.
7. The keyword tool's own address forms and the `+` in a phrase cost time. Stage 4 lists them.
8. The numbers ledger and the banned-word check were found only by running them. Stage 9 says to read what the check
   expects and to run it early.
9. Stage 5 had no way to say "this buyer never writes in public". It now allows "guess, no public proof" and asks for the
   project's own support or sales emails.
10. Reading 8 to 10 pages was too much for a small search. Stage 3 now says: as many as the results hold of the page's type.

## Checks

- Every stage file exists and is ticked in the task with its output.
- Every fact in stage 6 and every claim in the brief points to a raw file read on a stated date.
- Stages with no inputs between them were started together (see "Run stages side by side"), and `PROGRESS.md` shows it.
- Every finding is marked **proven** (from data or a source), **likely** (a reading of the evidence) or **untested** (a plan).
- The brief has no section without a reader question, and no reader need from stage 7 is missing.
- Stage 3 names the shape with its evidence, `research/reader-map.md` has a `Shape:` line, every seeded shape question is kept with evidence (marked "seed N" in the question cell of its row, or "seeds 9, 12"; or worded as the seed) or listed as dropped, and the brief's "Page to make" table names the shape and links its file.
- `research/reader-map.md` exists, has at least 8 questions in the reader's order, and `growth research reader <page folder>` passes.
- The reader review answered every line of the shape's checklist and of `kit/checklists/draft-review.md`.
- **A rules page was swept, checked by `growth research reader <page folder>`** (stage 6b; it prints `changes sweep: done 2026-12-09, 12 searches, 2 changes`, or `not needed` for a page that states no rules): `research/stage-6b-changes-sweep.md` has a `Swept:` day, `Status: done`, a dated search for each law and each place named with a rule (at least 3), a saved primary text for each change, where the draft handles it or why not, and the page's own check date is not later than `Swept:`.
- **An editor's read, checked by `growth research editor <page folder>`** (also run by `growth research reader`): the intro's years, money figures and percentages have a source link in their sentence or paragraph (a problem on a rules page, a note otherwise); the page says one check date; no list repeats another (a linked list and the same lines again in a copy box); no sentence of advice is given in two sections, in the same words or in other words (an idea said in three or more sections, a section whose sentences mostly repeat other sections, and a FAQ answer that repeats a section are problems; lesson 13.11); the page has the wrap-up and the FAQ its shape asks for (`FAQ: none - <why>` in the brief when every question is answered in the sections); no FAQ question repeats a heading.
- **The link words, checked by `growth research anchors <page folder>`** (also run by `growth research reader`; for several drafts of one cluster `growth research anchors --cluster <folder> <folder> ...`): each internal link of the draft (not outside links, not in-page links, not the Sources list) is printed with its line, its anchor, its target and its type (exact, partial, contextual or long-tail: [internal-linking](internal-linking.md) part E). **Problems** (the reader fails on them): a known generic anchor ("step by step", "click here", "this page", "read more"), wording that points at a page instead of saying what is on it ("our guide covers ...", "compared in our guide to ...", "see our page on ..."), the same words going to two different pages. **Warnings** (a person decides): a fragment found by pattern ("support your app", a phrase that stops on a small word, small words only; quiet when the page's title or address says it), no word shared with the target's title or H1, an anchor that promises a kind of page or a name the target is not (a review, a price, a guide, developers to hire), and across a cluster the same words to the same page on more than one page. **Notes**: a one-word anchor, and a target whose title is not known offline ("target not known, check by reading"). The link plan of a cluster names the anchor type per link and lists "Not added, and why" for a link no sentence supports.
- **The language check is clean of FAILs** (`growth words <page folder>`, also run by `growth research reader`): no spelling of another locale, day-month-year date or period outside a quote mark in the draft; WARNs read and confirmed.
- Stage 5 was done (at least 5 sources from 2 kinds of places), and the reader review ran before the owner saw the draft.
- **Growth, checked by `growth research depth-kept <page folder>`** (also run by `growth research reader`; it prints `growth: live 9,020 words -> draft 8,400 (winning range 6,500-11,000); 14 of 14 earning sections kept; 2 cuts with reasons; 3 of 18 headings are questions`): every live section that earns searches (impressions in the research record or stage 2) is in the draft, moved, merged, split or rewritten is fine (found by its heading, its searches, 40% of its own words, or a row of the brief's Moved table), and keeps at least half of its words there: a heading or an FAQ question alone is "kept in name only" and fails, unless a Cuts row gives a data reason for the shorter version (never under a quarter of the live words, never a count the record contradicts). The page's topic words (the title's, and those in most headings) do not match one heading to another, and a draft section counts only for the part that really holds the live section's text, however it was found (a kept heading over generic filler, or over text copied from another section, is name only; a rewrite in new sentences that keeps the topic's own words counts); a merged section gives each live section what it needs and passes the rest on, so an honest merge keeps both; a section rewritten in new words that the check cannot match with certainty (some of the live section's own words, at the live length or more) is shown as a "check by reading" warning and counted as kept, and the reader review confirms it covers the live section and is not padding (shorter than the live section, it still fails); the draft is not both more than 20% shorter than the live page and under the low end of the winning range; every other live section left out is in the brief's Cuts table with a data reason; more than half of the H2s as questions is a warning (an FAQ's own questions and a help article do not count). A short-by-nature shape (definition, help article, local page, pricing, homepage) is judged by the winning range only; a new page (no live copy) is judged by the winning range and shape, as a warning.
- **Depth, checked by `growth research reader <page folder>`** (it prints `depth: stage 5 N sources / K kinds; top pages read in full X of Y; core search in title: yes|no`): (1) the stage 5 file links at least 5 saved raw sources from at least 2 kinds of places (forum or Q&A, reviews, community thread, support or sales email, People also ask, search volumes), a problem when its Status is done, a note when partial; a linked file that is not a source (header says HTTP 4xx or 5xx, a log of tries, a "not found" page, a script shell) is left out of the count and named in a note; (2) the stage 3 file lists every top result in a numbered table (`rank | full address | raw file`) and each page is saved in its own raw file (link it in the table row or as a markdown link; once the table links the pages, a combined notes or outlines file that is only named in a sentence is left out and named in a note; one combined file counts toward the total as its numbered `## 1. Page` blocks, but never as a full read: outlines, notes and summaries are not page text; a file whose header has no single Source address is one page, not read in full; a stage 3 file that cannot be counted is a problem); a page saved in its own file (header with one Source address, then the text) counts as read in full at 300 words of body text (120 for a local or help page, 150 for pricing or a homepage, 200 for a definition) or when its header says `Read in full: yes (N words)` (`growth research outline` writes it for a short page it read whole); more than half thin is a problem, one thin page gets the note "read in full?"; (3) the core search from the brief's "Page to make" table (the row holds ONE search; variants written `a / b` count as one search: any of them may be on the page; "or", "vs", "and" and a comma are part of the phrase and must all be there) is in the draft's title (H1) or SEO title, and in the meta description or the first 100 words of the page text (the H1 and the other headings do not count as opening words; word order kept, small words and a plural "s" ignored).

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
- **A page of the wrong shape.** A page built as a landing page for a search where guides win (or the other way round)
  loses on shape, not on facts. Stage 3 names the shape and shows the count.
- **A soft error page saved as a source** (HTTP 200, text "not found", or a script shell of 9 to 96 words). Run
  `growth research sources`; read such a page in the browser or mark it "not read".
- **A guessed result address.** Built from Google's display text, it gave a 404, a soft 404 and a redirect. Keep the full
  address from the link.
- **A Google read sent too early.** `growth pace google && ...` failed in its second part and the pace never ran. Run the
  pace as its own command and wait for GO.
- **A context flood from reading rival pages as full text.** Use `growth research outline`.
- **A rival's figure read in one place only.** Search the whole saved page for the figure before you call a wording
  wrong or accept that a rival removed it.
- **A source's sentence copied into a legal row.** A forum reply about a law is not the law. State a rule only from its
  official text, and say what was not checked.
- **The old method's outputs:** about 97% question headings and rebuilt pages shorter than the old ones (a 9,000-word guide came back as 1,500 to 2,000
  words). Stage 8's heading and length rules exist because of this, and `growth research depth-kept` (run by `growth research reader`) fails a draft that
  drops a section the live page earns searches with, cuts without a data reason, or shrinks below the winning range.

## Done when

The page folder has only `BRIEF.md` and `page-draft.md` on top, and `research/` holds the stage files (stages 1 to 7, with the reader map as stage 5b, each with its raw files), the stage 3 file names the page's shape and the brief's "Page to make" table links it, the task's steps are ticked with their outputs, and `PROGRESS.md`
says every stage is done (stage 5 done or partial; any other stage done or blocked, with the reason). The depth checks of `growth research reader` pass (stage 5: 5 sources from 2 kinds; the top pages read in full; the core search in the title and in the meta description or the opening words), and so do its editor checks; a page that states rules also has its changes sweep done (stage 6b). Stage 9 is done too: the draft is written from the brief, passes
the project's page checks, passes the reader review, and is scored on level 2 of the scorecard beside the old
version, and the **project's** `research/lessons.md` (not the page's) has a line for each review. The owner has the brief and the draft together. Nothing is published: the page's own playbook takes it from
there, and publishing waits for the owner's yes.
