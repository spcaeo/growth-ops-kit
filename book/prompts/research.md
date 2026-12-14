# Brief: deep content research for one page (read-only)

You are doing DEEP CONTENT RESEARCH (read-only; no page edits) for ONE existing page of __SITE_NAME__ that will be
rebuilt. Pages must have real depth. Your output is the evidence the page is built from. Be fair: say where a rival, a
do-it-yourself way, or "do nothing" is the better answer for a reader.

Page: `__FILE__` (read it fully first; note every claim). Live path `__URL__`.
Related pages to read: __RELATED__
Search results for "__KW__" (from `__PROJECT__/research/serp/`, with People Also Ask): __SERP__

Follow the stages of [playbooks/deep-research.md](../playbooks/deep-research.md): one core search, one folder
(the page's own work folder, with only `BRIEF.md` and `page-draft.md` on top and everything else in its `research/`
folder: `PROGRESS.md`, `raw/`, one file per stage), a section-by-section brief at stage 8 that opens with a "Page to make" table (the page type to make and why, **the shape, linked to its file in `book/page-shapes/`**) and a "Reader and stage" block, with every section naming the reader-map question ids (Q1, Q2, ...) it answers. Stage 3 ends by naming the page's shape with its evidence (how many top results are that shape). Before the brief, stage 5b writes `research/reader-map.md` (with a `Shape:` line) from the people who would buy or do the job (stage 5 cannot be skipped; look where this site kind's readers talk): start from the shape's question block and keep each seed only with evidence or list it as dropped with a reason. Read `research/lessons.md` first. Read rival pages with `growth research outline <url> --save research/raw --page <page folder>`, not as full text. The
lead writes the stage 9 page draft straight after the brief, with no wait for a yes. Every output names the kit that made it: a `Made with` row (kit version, playbook version, date) at the end of the brief's "Page to make" table and the draft's "Page details" table, and a `Kit:` line under the heading of the reader map and every stage file; `growth research stamp-version <page folder>` writes them. The list below is what the stage files must contain.

## Research questions
__QUESTIONS__

## How
- Read vendors' and agencies' OWN pages (docs, help centre, pricing where public, release notes), the regulator or
  standards pages the topic needs (read the official page, never a summary site), and the top readable results. One
  request at a time. A page behind a bot check: write "not readable".
- Forums and communities where readable: real pain points in the readers' own words. Quote short phrases and link them.
- Every fact gets: the claim, the exact source URL, the date read (`__DATE__`), and confidence. Never invent a number. Read a number in the page's raw text or a real browser
  (`growth vendor_page`), never from a summary tool alone, in every view the page offers (monthly and yearly, regions,
  cloud and self-hosted), and name the view each number came from. The facts also go into the page's record
  (`growth research fact`), which the gate reads.
  "Not published" is an answer.
- Note what changed in the last year (rules, prices, products) where it matters.

## Deliver
One file: `__PROJECT__/research/__SLUG__-research-__DATE__.md` with:
1. Who searches this and why (intents, ranked; the jobs they need done; their fears). Name the roles.
2. What the top results offer: per page its page type (landing page or blog/guide), words and heading outline; the
   count of page types per search and the shape to build with its evidence; a coverage map (what every page covers, what one or two cover, what none covers well).
   Our own Search Console data and index history, also for sibling pages on the same topic. Search numbers per variant.
3. The fact base (tables: claim / source / date / confidence), grouped.
4. Every claim of the current page: true / false / outdated / unsourced, with the fix.
5. Real pain points with quotes and links, from the people who would buy or do the job first (at least 5 saved sources from 2 kinds of places), then the reader map: shape, reader, buying stage, worry, job, objection, next step, and at least 8 questions in the order the reader asks them (shape seeds kept with evidence or listed as dropped).
6. Ideas for interactive elements a reader would actually use (for Brightline: a "what will my lawn cost" calculator
   on an entered lawn size): each with what it does, what data it needs, where the data comes from. Practical, not
   decoration.
7. An honest fit check (reader need / product does, partly, does not / what the page says), then the outline challenge (sections that answer no reader question: move, merge or deepen them, list a moved or rewritten one in the Moved table, cut only with a data reason in the Cuts table, and never cut a section that earns searches; questions no section answers), then the brief section by
   section: reader question, must-haves, facts with raw files, keep/cut/add with the reader reason, a plain heading.
8. What you could not verify.

## Rules
Paste Block 2 (READ-ONLY RULES) from the README.

## Report (simple English)
The 5 biggest findings, the gaps, then "done, nothing left", and end yourself. Aim to finish within 40 minutes.
