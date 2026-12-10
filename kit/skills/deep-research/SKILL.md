---
name: deep-research
description: Deep research for one core search before any page is written or rebuilt. Walks the stages of book/playbooks/deep-research.md (who searches, our own data, the top results read in full with page types and a coverage map, search numbers, real people, the reader map of questions in order, facts per section, an honest fit check with an outline challenge, a section-by-section brief in the reader's order, the updated page draft written from that brief, and a reader review before the owner sees anything). Use when the user asks to research, redo or rebuild a page, a landing page, a guide or a post, or asks how a page should be done.
---

# Deep research (one core search)

Follow [book/playbooks/deep-research.md](../../../book/playbooks/deep-research.md) stage by stage. It is the research step of
every page playbook. Every run produces the brief and the updated page draft together; the owner reviews both and may send the brief back. Only publishing waits for the owner's yes.

## How to work

- Start: find the core search from Search Console, set up the page's own work folder (on top only `BRIEF.md` and `page-draft.md`; everything else, `PROGRESS.md`, stage files, `raw/`, ledgers, notes and the old version, in its `research/` folder), open a task
  with `growth tasks add ... --playbook deep-research` (it copies the stages as steps), and tell the owner the plan in a few lines.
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
- Stage 5b: write `research/reader-map.md` (reader, buying stage, worry, job, objection, next step, and at least 8 questions in the reader's order; `growth research reader --template` prints it). Stage 7 adds an outline challenge: sections that answer no question are cut or shrunk, questions no section answers are added. Every brief section names the Q ids it answers.
- The brief opens with a "Page to make" table (page type to make and why, from stage 3; address; core search); the
  draft opens with a "Page details" table (page type, why, URL, title, SEO title, meta description), never a YAML block.
- Stage 9, straight after stage 8 (no wait for a yes): write the draft from the brief only, [brackets] in example texts, run the project's page checks
  on the draft, and score it beside the old version on level 2 of `scorecard.md`, then run `growth research reader <page folder>` and a reader review (an independent reviewer, not the writer, reads the draft AS the reader with the map: questions answered N of M, out of order, missing, filler, next step, verdict). Fix, then show the owner the brief and the draft together. Add one dated line to `research/lessons.md` for each review or owner comment. Never publish or change anything live.
- Questions to the owner: one at a time, with a short real example and 2 or 3 choices, your suggestion first.
