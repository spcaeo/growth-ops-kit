---
name: deep-research
description: Deep research for one core search before any page is written or rebuilt. Walks the stages of book/playbooks/deep-research.md (who searches, our own data, the top results read in full with page types and a coverage map and the page shape named, search numbers, real people by site kind, the reader map of questions in order seeded from the shape's questions, facts per section, a fresh look at what changed in the rules the page states (stage 6b), an honest fit check with an outline challenge, a section-by-section brief in the reader's order, the updated page draft written from that brief, and a reader review before the owner sees anything). Use when the user asks to research, redo or rebuild a page, a landing page, a guide or a post, or asks how a page should be done.
---

# Deep research (one core search)

Follow [book/playbooks/deep-research.md](../../../book/playbooks/deep-research.md) stage by stage. It is the research step of
every page playbook. Every run produces the brief and the updated page draft together; the owner reviews both and may send the brief back. Only publishing waits for the owner's yes.

## How to work

- Start: find the core search from Search Console, set up the page's own work folder (on top only `BRIEF.md` and `page-draft.md`; everything else, `PROGRESS.md`, stage files, `raw/`, ledgers, notes and the old version, in its `research/` folder), open a task
  with `growth tasks add ... --playbook deep-research` (it copies the stages as steps), and tell the owner the plan in a few lines.
- Read the site kind from the project (ask the owner once if it is not recorded): it says where stage 5 looks for real people. Stage 3 ends by naming the page's **shape** (a file in [book/page-shapes/](../../../book/page-shapes/README.md), for example `use-case-page`) with its evidence; open that file. List every top result in a numbered table (`rank | full address | raw file`), each page saved in its own raw file: the reader check counts "read in full" from it.
- Read rival pages with `growth research outline <url> --save research/raw --page <page folder>` (title, headings with words per section, dates, a soft-404 warning), not as full text. Keep the FULL result addresses from the result links, never Google's shortened text. Run `growth pace google` as its own command, never chained, and read only after GO.
- Before calling any fact open, read the project's product facts, brand rules and earlier research. Read `research/lessons.md` (if any) and the kit's `book/lessons.md` first, and apply them.
- Start every stage whose inputs exist at the same time (the playbook's "Run stages side by side" table): stages 1, 2, 4
  and 5 start together; the top pages of stage 3 are read side by side. Google stays one paced turn at a time.
- Save every source to `research/raw/` the same day. Write each stage to its own short file of tables.
  Tick the task step with the output file and add a timed line to `PROGRESS.md`.
- One short progress line to the owner per finished stage, in simple English, findings marked proven, likely or untested.
- Google: `growth pace google` before every read, one request at a time. Never get round a robot check; write "not readable".
- Search numbers: the owner's own keyword tool first, read only. A paid source only with the owner's yes, from an account
  that is clearly the owner's.
- Close every browser tab you open when the stage ends.
- Stage 5 (real people) cannot be skipped: read the people who would buy or do the job first, at least 5 saved sources from 2 kinds of places. Blocked? Use the fallback sources in the playbook, in order, record which were used, and hold stages 8 and 9 until it is done.
- Stage 6b (a page that states laws, regulations or platform rules): run `growth research sweep <page folder> --save`, then the searches it lists for the last 24 months (court rulings, regulator orders, attorney general opinions, new laws), save each change's primary text in `research/raw/`, fill `research/stage-6b-changes-sweep.md` (`Swept:`, `Status: done`, where the draft handles each change or why not). The page's own check date is never later than `Swept:`. A page that states no rules skips it.
- Stage 5b: write `research/reader-map.md` (a `Shape:` line, reader, buying stage, worry, job, objection, next step, and at least 8 questions in the reader's order; `growth research reader --template` prints it). Seed it from the shape's question block: keep each seed only with evidence, or list it as dropped with a reason; add what research found. Stage 7 adds an outline challenge: sections that answer no question are cut or shrunk, questions no section answers are added. Every brief section names the Q ids it answers.
- The brief opens with a "Page to make" table (page type and shape, linked to its file, and why, from stage 3; address; core search) and follows the shape's skeleton unless the reader map shows a better order (say why); the
  draft opens with a "Page details" table (page type, shape, why, URL, title, SEO title, meta description), never a YAML block.
- Every output names the kit that made it: the brief's "Page to make" table and the draft's "Page details" table end with `| Made with | Growth Ops Kit 3.6.1, deep-research playbook 0.5.0, 10 Dec 2026 |`, and the reader map and each stage file start (under the heading) with `Kit: 3.6.1 (deep-research 0.5.0)` (the numbers are examples: the installed kit's).
  `growth research stamp-version <page folder>` writes or updates all of them from the installed kit; run it BEFORE the reviews (a project that keeps a hash of the reviewed draft would otherwise ask for a new review), and again when a later kit re-runs the page.
- Stage 9, straight after stage 8 (no wait for a yes): write the draft from the brief only, [brackets] in example texts, run the project's page checks
  on the draft, and score it beside the old version on level 2 of `scorecard.md`, then run `growth research reader <page folder>` (it also runs `growth research editor`: sourced intro facts, one date, no list or advice said twice in the same words or other words, the wrap-up and FAQ the shape asks for, and the language check `growth words`: fix every FAIL) and a reader review (an independent reviewer, not the writer, reads the draft AS the reader with the map, the shape's reader-review checklist and `kit/checklists/draft-review.md` (an editor's eye): questions answered N of M, out of order, missing, filler, next step, verdict). Fix, then show the owner the brief and the draft together. Add one dated line to `research/lessons.md` for each review or owner comment. Never publish or change anything live.
- Questions to the owner: one at a time, with a short real example and 2 or 3 choices, your suggestion first.
