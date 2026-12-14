---
title: Page shape - guide (how-to or explainer)
version: 1.1.0
updated: 2026-12-14
license: CC BY 4.0
---

# Page shape: guide (how-to or explainer)

Gate type: post

A long page that teaches one job from start to finish: "how to [do the job]", "[topic] checklist", "[topic] rules
explained". The reader wants to finish the job, not to meet a company.

## When this shape wins

- Google's top results are blog posts and guides, with how-to or explainer titles. Few of them are product pages.
- Result titles contain "how to", "guide", "checklist", "steps", "rules", "explained". Often a numbered list or a step
  list shows in the results, and People also ask holds "how do I..." questions.
- The best results have a copyable checklist, a worked example, or a template the reader takes away.
- **Wrong shape if** the top results are company pages that sell the thing (use a product or use-case page), or two
  products side by side (use a comparison), or one-sentence meanings (use a definition).

## The reader

- **Who lands:** someone doing the job now, or about to. For a dental clinic's "how to prepare for a root canal" it is
  a patient with an appointment. For "how to size running shoes" it is a shopper with a pair in the basket. For "how to
  set up SSO" it is an admin with a ticket open.
- **Buying stage:** mostly problem-aware or solution-aware. A few are comparing.
- **Worry:** "I will do it wrong and it will cost me."
- **Job:** finish the task correctly, once, with the least effort.
- **Objection:** "Is this advice current? Does it fit my case? Is this just a sales page?"

## Questions this reader always asks

These seed the reader map. Research must prove or drop each one.

<!-- shape-questions -->
1. What is the short answer to [the job], before I read everything?
2. Does this apply to my case, or is there a different route for [my situation]?
3. What do I need before I start (tools, papers, accounts, time)?
4. What are the steps, in order?
5. What does [step] look like in a real example?
6. How do I know I did it right?
7. What goes wrong most often, and how do I fix it?
8. When should I stop and get a professional or another kind of help?
9. Is there a checklist or template I can copy?
10. What does it cost, or how long does it take, to do this properly?
11. What changed lately that older advice gets wrong?
<!-- /shape-questions -->

## Sections that answer them, in order

Example skeleton (the job: "how to prepare a lawn for winter", Brightline Lawn Care):

| # | Section | Must contain | Proof that works here |
|---|---|---|---|
| hero | Short answer (40 to 60 words) | The answer in one passage, who it fits, the one thing most people get wrong | A real number with its source |
| 1 | Does this fit your case? | A two or three line fork: "if [A], do this; if [B], go to [other page]" | A small table |
| 2 | What you need first | A list: tools, time, cost | Real prices or times, each with its source and date |
| 3 | The steps | One H2 per big step, or a numbered list with one short paragraph each. Each step says what to do, how to know it worked, and the usual slip | A worked example with [brackets] for the reader's own numbers |
| 4 | The checklist | A copyable list that repeats the steps in one line each. Do not add new facts here | A copy box |
| 5 | What goes wrong | The 3 to 5 mistakes people really report, with the fix for each | Quotes from forums, reviews or support questions |
| 6 | When to get help | A plain line on when the job is beyond a guide | A rule or standard cited at source |
| 7 | What to do next | One next step that fits (see below) | n/a |

Rules for the steps: one action per step; the verb first; a step the reader cannot test is not finished.
Paragraphs stay under 60 words. A step the reader asks about in a different order moves; follow the reader map.

## The ending

<!-- shape-ending: wrap-up=yes faq=yes -->
The page ends with a wrap-up under its own heading (for example 'Next steps' or 'The bottom line'): what to do next after the steps (the one next step that fits the reader), in 3 to 6 lines. It says what to do next; it is not a summary of every section. A FAQ is expected, and it holds only questions the page did not answer (take them from stage 5 and People also ask; a question that repeats a heading of the page is deleted, not reworded). If every question is answered in the sections, the brief says `FAQ: none - <why>`.

## Proof that works for this shape

- A worked example with real-looking brackets: `Order [number]: [item] sent on [date]`.
- A checklist the reader can copy.
- Numbers with a source and a read date: prices, times, limits, rule text.
- Screenshots of the real screens or real photos of the real thing, with alt text.
- The reader's own words, quoted short, for the mistakes section.

## The next step that fits

- A problem-aware reader: the next guide in the chain, or the checklist. Not a sales call.
- A solution-aware reader finishing the job: one line that offers the tool or service that does the job for them,
  after the steps, once.
- **Do not ask for:** a demo, a quote or a purchase in the first half. Do not put the same ask in three places.

## Traps

- **A long guide cut down to an FAQ.** A guide that ranks at 9,000 words stays deep: the brief states the target depth from the live page's words and the winning range, and a long page gets reading aids (a contents list, jump links, a short summary at the top of each long section), not cuts. Content moves, merges or gets deeper (a moved or rewritten section goes in the brief's Moved table); it is cut only with a data reason in the Cuts table.
- **An FAQ that repeats the sections above.** An FAQ holds only questions the page did not answer. Delete, do not reword.
- **Legal or medical rules taken from forums.** State a rule only from its official text. Say what you did not check.
  A health, legal or money guide is checked by a qualified person before it goes up.
- **Filler written for search engines:** "In today's fast-paced world..." and three paragraphs before the answer.
- **A YAML block on top of the draft.** Use the Page details table.
- **Claiming what the product does not do** in the "what next" line. Check the product facts file.
- **A sourced answer labelled as a proven question.** A source proves the answer is right, not that anyone asks.
- **Steps in the author's order, not the reader's.** Check the reader map order.
- **No date.** Advice about prices, rules or software without a read date ages without showing it.

## By site kind

- **SaaS:** steps use the reader's own tool first, then yours; a "do it by hand" route is honest and earns trust.
- **E-commerce:** the guide ends at the product type, never a single product; link the category page.
- **Local service:** say which parts the reader can do alone and which need a visit; give the service area.
- **B2B services:** a guide for the buyer's boss counts: add a "what to tell your team" section.
- **Publisher:** a guide may be longer and carry the byline and review date; a newsletter line is the next step.
- **Marketplace:** write for both sides (the buyer and the seller) as two clear parts.

## Reader-review checklist

- [ ] Does the first screen give the short answer in a passage of about 40 to 60 words?
- [ ] Are the steps in the order a beginner does them, with a way to check each one?
- [ ] Is there a copyable checklist or template, and does it add no new facts?
- [ ] Is every number or rule tied to a source with a read date?
- [ ] Does the mistakes section use things real people report, not guesses?
- [ ] Does any section answer no question on the reader map (filler)?
- [ ] Does the closing step fit the reader's stage, with one kind of ask (rule 32)?
