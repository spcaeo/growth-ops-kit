---
title: Page shape - integration page (X with Y)
version: 1.1.0
updated: 2026-12-14
license: CC BY 4.0
---

# Page shape: integration page ("[product] + [other tool]", "[product] for [platform]", "connect X to Y")

Gate type: money

A page about connecting our product to one other tool the reader already uses. It answers "does it work with my [tool]
and how".

## When this shape wins

- The top results are marketplace listings, the tool's own app page, setup articles and vendor pages titled "[A] +
  [B]", "[A] [B] integration", "connect [A] to [B]".
- Results mix vendor pages and help articles. People also ask: "does [A] work with [B]", "how do I connect [A] and [B]".
- The reader has one tool and wants it to talk to another.
- **Wrong shape if** the search is how to do a task with no named tool (use a guide), or names both as rivals (use a
  comparison).

## The reader

- **Who lands:** a person who uses [B] daily and wants [A] added without a new routine. An admin, an ops lead, a
  developer, a shop owner on a platform.
- **Buying stage:** solution-aware, often ready to try.
- **Worry:** "It will not sync well, it will double enter data, or it will break after an update."
- **Job:** connect the two, once, and trust it.
- **Objection:** "Is this a real integration or a hack? Who supports it?"

## Questions this reader always asks

<!-- shape-questions -->
1. Does [product] work with [tool], yes or no?
2. What does the connection do (what goes from one to the other, which way)?
3. How do I set it up, step by step?
4. What do I need (a plan, a key, permission, a developer)?
5. What does it not do or not sync?
6. How fast does data move, and how do I know it worked?
7. What does it cost (an add-on, a plan, the other tool's fee)?
8. Who supports it when it breaks?
9. Is there another way (an export, a webhook, an email route)?
10. Is my data safe in the connection?
11. Which versions or plans of [tool] does it work with?
<!-- /shape-questions -->

## Sections that answer them, in order

Example skeleton ("[product] with [e-commerce platform]"; a clinic's booking tool with a calendar works the same):

| # | Section | Must contain | Proof that works here |
|---|---|---|---|
| hero | The answer (40 to 60 word passage) | Yes or no, what moves, which way, who it is for, the one button | A diagram: A, B, arrows |
| 1 | What the connection does | A short table: from, to, what, when | The tool's own docs or marketplace page |
| 2 | Set it up | Numbered steps with real screens, the time it takes | The product's real screens |
| 3 | What you need | Plan, role, key, permissions | Both vendors' help pages, with read dates |
| 4 | What it does not do | Honest list | The facts file |
| 5 | Check it works, fix it | A test you can run; the 3 usual failures and fixes | Support questions, forums |
| 6 | Cost | What each side charges | Both price pages, read date |
| 7 | Another way | Export, webhook, email, API; when it fits | Docs |
| 8 | Support and security | Who helps, how data is kept | Terms, docs |
| 9 | Start | One button | n/a |

## The ending

<!-- shape-ending: wrap-up=no faq=optional -->
No separate wrap-up: the closing section is the next step; no separate wrap-up is needed. A FAQ is optional, and when there is one it holds only questions the page did not answer (a question that repeats a heading of the page is deleted, not reworded).

## Proof that works for this shape

- Screens of both sides during setup.
- The other tool's own page or marketplace listing, with a read date.
- A tested example (a record created in [A] shows in [B] in [time], with [brackets]).
- The list of what syncs, as a table.

## The next step that fits

- Ready to try: connect it now, with a link to the first setup step.
- Comparing: the pricing, or the other way (export, API) for readers whose tool is not supported.
- **Do not ask for:** a sales call to enable a connection that is self-serve. **Never say** "works with" for something
  not tested.

## Traps

- **Claiming an integration that does not exist,** or does less than the page says. Test it or cite the other tool's
  own listing.
- **Not saying which direction data moves.**
- **Setup steps from memory.** Use the real screens and re-check them each quarter.
- **Version rot:** a screen or plan that changed. Write the read date.
- **An FAQ that repeats the sections.**
- **Filler written for search engines.**
- **A YAML block on top of the draft.**
- **Two pages for the same pair.** One page per pair.

## By site kind

- **SaaS:** the home of this shape; one page per partner tool, plus an integrations hub.
- **E-commerce:** "for [platform]" pages (shop software, marketplaces, payment, shipping); stock, orders and returns data.
- **Local service:** booking, calendar, accounting and payment tools; what a clinic's staff must do by hand.
- **B2B services:** the tools we work in (a reporting or ticket system); what we give you in it.
- **Publisher:** newsletter, ads and analytics tools; what they track.
- **Marketplace:** the seller's own tools: inventory, shipping labels, accounting.

## Reader-review checklist

- [ ] Does the first screen say yes or no and what moves in which direction?
- [ ] Are the setup steps shown on real screens, in order?
- [ ] Does the page say what it does not sync?
- [ ] Are plans, keys and permissions needed stated, with a read date?
- [ ] Is there a way to check it works and a fix for the usual failure?
- [ ] Is support named, and is there a route for readers whose tool is not supported?
- [ ] Is every "works with" tested or cited to the other side's own page?
