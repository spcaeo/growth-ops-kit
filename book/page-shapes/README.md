---
title: Page shapes
version: 1.1.0
updated: 2026-12-14
license: CC BY 4.0
---

# Page shapes

**Version 1.1.0 · 14 Dec 2026 · licence CC BY 4.0**

A **shape** is a kind of page with its own job, reader and skeleton: a guide, a comparison, a pricing page, a local
page. Google shows a different shape for different searches, and each shape must hold different things. A writer who
has never built a comparison page should not have to guess what one needs.

The [page rulebook](../03-page-rulebook.md) says **how every page is built** (claims, links, layout, checks). A shape
file says **what this kind of page must hold**: who lands, the questions they ask, the sections that answer them, the
proof that works, the traps. Use both.

## How stage 3 picks the shape

[Deep research](../playbooks/deep-research.md) stage 3 counts the page types of the top results for the core search.

1. Read the table below and the "When this shape wins" part of the closest shapes.
2. Pick the shape most of the top results are, and write its name in the stage 3 file with the evidence: how many of the
   top results are that shape, and two or three titles that show it.
3. Open the shape file. Its question block seeds the reader map at stage 5b. Its skeleton guides stage 8. Its
   checklist is used by the reader review at stage 9.
4. **Mixed results.** When two shapes split the results, pick the one that wins the core search itself and say what
   the other one wins (a candidate for a second page, linked, never competing).
5. **No file fits.** Pick the closest, write why, and note what the shape file lacks. Add a new shape file after the
   run (see "Adding a shape").

Write the shape's file name without `.md` (for example `use-case-page`) on a `Shape:` line in `research/reader-map.md`
and in the brief's "Page to make" table.

## The shapes

| Shape | File | Google shows it when | Gate type |
|---|---|---|---|
| Guide (how-to or explainer) | [guide](guide.md) | The results are how-to posts, checklists and explainers | post |
| Definition (what is X) | [definition](definition.md) | The results open with a short meaning, a glossary or an answer box | post |
| Comparison (X vs Y) | [comparison](comparison.md) | Titles hold "vs" or "or"; two named options side by side | post |
| Alternatives (best X alternatives) | [alternatives](alternatives.md) | One product is named plus "alternatives" or "competitors" | post |
| Best-of list (best X for Y) | [best-of-list](best-of-list.md) | Ranked lists for a need, with no product named first | post |
| Pricing (our pricing, or what X costs) | [pricing](pricing.md) | "[brand] pricing", "plans", "how much does [thing] cost" | money |
| Product or feature landing page | [product-page](product-page.md) | Company pages for one product or feature, one per result | money |
| Use-case landing page | [use-case-page](use-case-page.md) | Vendor pages named after a job ("[job] with [product]") | money |
| Industry landing page | [industry-page](industry-page.md) | Vendor pages that name a trade ("[category] for [industry]") | money |
| Integration page (X with Y) | [integration-page](integration-page.md) | Marketplace listings and "[A] + [B]" pages; "connect A to B" | money |
| Help or docs article | [help-article](help-article.md) | The product's own help pages, forum threads, error texts | post |
| Local or location page | [local-page](local-page.md) | A map pack, "near me", a service plus a place | money |
| Homepage | [homepage](homepage.md) | A brand search; the page at `/` | money |
| Case study | [case-study](case-study.md) | A customer name plus the product; specific "how [customer] did X" | post |
| Topic hub | [hub-page](hub-page.md) | A broad topic; overview and "complete guide" pages that link to many deeper pages | hub |

**Gate type** is the type the page gate knows (`growth gate page ... --type <money|hub|post|core>`): the four gate types
do not change. Core pages of the site (about, contact, legal) are not shapes; the rulebook (for example rules 38 and
146) covers them.

## What every shape file holds

Every file has the same sections, in this order:

1. **When this shape wins:** what the top results look like, and signs it is the wrong shape.
2. **The reader:** who lands, their buying stage, worry, job and objection.
3. **Questions this reader always asks:** 6 to 12 numbered questions in the reader's words, in their usual order, in a
   block between the two marker lines named `shape-questions` (an HTML comment pair). The kit's reader check reads this
   block. These questions **seed** the reader map. Research must prove or drop each one with evidence.
4. **Sections that answer them, in order:** a worked skeleton: each section, what it must contain, the proof that works.
5. **The ending:** whether the page ends with a wrap-up under its own heading (3 to 6 lines: what to do next, not a summary of every
   section) and whether it has a FAQ (only questions the page did not answer), in a block `<!-- shape-ending: wrap-up=yes|no faq=yes|optional|no -->`.
   `growth research editor` reads this block: `wrap-up=yes` and no wrap-up heading is a problem, `faq=yes` and no FAQ is a problem unless the
   brief says `FAQ: none - <why>`, and a FAQ question that repeats a heading of the page is a problem.
6. **Proof that works for this shape.**
7. **The next step that fits** (by buying stage) and what not to ask for.
8. **Traps:** lessons that repeat across pages (an FAQ that repeats sections, legal rules from forums, filler written for
   search engines, the YAML block on top of a draft, claiming what the product does not do, comparison tables without a
   read date, unfair rival rows, a sourced answer labelled as a proven question).
9. **By site kind:** one line each for SaaS, e-commerce, local service, B2B services, publisher and marketplace.
10. **Reader-review checklist:** 5 to 8 yes or no lines the stage 9 reader review must answer.

Examples use generic businesses (a dental clinic, a shoe shop, a SaaS tool, a law firm, and the book's Brightline Lawn
Care). Questions use placeholders: [product], [category], [place], [job], [rival].

## Site kind

The playbook's "Before you start" reads the project's site kind (one of: SaaS, e-commerce, local service, B2B
services, publisher, marketplace) from the project config when it is there, and otherwise asks the owner once and
records it. The "By site kind" part of a shape file says where the shape changes for that kind. A site can be two kinds
(a shop with a blog is e-commerce and publisher): read both lines.

## Adding a shape

Copy an existing file and keep the ten sections and the question block. Add a row to the table above. Add it to the
test's list if the kit has one. A shape earns a file when at least two real pages needed it and no existing shape
fitted. Add what each run teaches to the shape's "Traps", with the date.

## Change log

| Date | Version | What changed |
|---|---|---|
| 2026-12-10 | 1.0.0 | First version: fifteen shapes (the fourteen page kinds and the topic hub), made with the 3.6.0 release. |
| 2026-12-10 | 1.0.1 | Review fixes: "one kind of ask" matches rules 32 and 35; local page adds LocalBusiness data and review markup rules; health, legal and money pages get an expert check; neutral examples. |
| 2026-12-14 | 1.1.0 | New "The ending" part with a machine-readable `shape-ending` block in every shape: whether the page needs a wrap-up and a FAQ (kit 3.8.0, `growth research editor`). |
