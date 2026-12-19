---
title: Playbook - internal links
version: 2.1.0
updated: 2026-12-18
license: CC BY 4.0
---

# Playbook: internal links (structure, rules, checks, and the link plan for a page)

**Version 2.1.0 (generic edition) · 18 Dec 2026**

From a real project: "Based on clusters and semantic SEO principles, you have not optimized internal linking from GSC
data, prompts and content ... these need to be documented for each page we want to optimize, so when we reach that
page we have it."

This is the one home for internal links: how a site links (part A), the rules and the checks that guard them (part B),
how to make any link edit (part C), the job for one page you want to rank: which pages should link to it, with which
words, from which sentence, filed on the page it must be added to (part D), and how to choose the link words and write
the link matrix (part E). Every check is a command:
`growth link_map check <path>` (one page) or `check --all` (the site) exits 1 on any flag, and the rule gate
(`growth gate page`, rules 75, 88, 88a, 90) runs it.

## In short

- A **cluster** is one topic: a **hub** (the main page, which is often also the money page) and its **spokes** (the
  posts and feature pages of that topic). The clusters are in `growth.json` (`silos`). For Brightline Lawn Care: hub
  `/lawn-aeration`, spokes `/lawn-aeration/blog/<slug>`.
- Spokes link **up** to the hub, in their text. The hub links **down** to every spoke. Spokes link **across** to
  siblings: two or three is the **minimum**, and in a small cluster (up to about 8 blogs) every blog links to every
  other blog where a sentence already supports it (E.4). Links to another cluster only where the reader needs that
  other topic.
- A money page needs **links written in the text of other pages** ("body links"). The menu, footer and breadcrumbs are
  on every page and count for little. Rule 88: at least two content links in; for a money page, every spoke of its
  cluster plus the strongest pages outside it that talk about its subject.
- **Link words come from what people search.** Each link uses one of the page's real search phrases from Search
  Console, and **no two pages use the same words** for it (rule 90). Vary them. The words must name the page: never a
  fragment ("step by step", "support your app"), never a promise the page does not keep (E.1 to E.3).
- **Strongest pages first.** A link from a page Google already shows a lot (impressions, clicks) passes more than one
  from a page nobody sees.
- **The plan is stored in the journal** on every source page, so whoever opens that page later finds the link waiting.

## Words used here

| Word | Plain meaning |
| --- | --- |
| Internal link | A link from one page of the site to another page of the same site. |
| Anchor text (link words) | The words a reader clicks. Search engines read them as "what the target page is about". |
| Hub | The main page of a cluster. |
| Spoke | A post or feature page of the cluster. |
| Orphan, weak page | An orphan has no links in from other pages. A weak page has only one. |
| Redirect (301), gone (410) | An old address that sends the visitor to a new one, or says the page was removed for good. |
| nofollow | A label on a link that says "we do not vouch for this site". |
| Date gate | A page whose `date` is in the future does not exist on the live site until its day. |

## A. How a site links

### A.1 Links the templates add by themselves

You do not write these, and they cannot fix a weak page.

| Where | What it links |
| --- | --- |
| Top menu and footer | the main pages, pricing, blog, the booking page, about, legal |
| HTML sitemap (if any) | every hub and page |
| Breadcrumbs | home, the hub, the page |
| A hub's guide list | the posts of that cluster, hand-ordered |
| Related stories at the end of a post | a few posts, ranked by cluster, shared topics and nearness in date |
| Blog list | every post, with filters |

The project's `SETUP.md` says which files build these.

### A.2 Links written in the text

These you control. Posts write them in Markdown, `[words](/path)`. Count them with `growth link_map check --all` and
`growth link_graph report`. Flags to know: orphan, weak, no-hub, not-on-hub, siblings under 2, dead-end links,
`dup-anchor` (the same words linking to two pages).

## B. The rules and the checks that guard them

| Rule | What it says | Guarded by |
| --- | --- | --- |
| Hub | A post links up to its hub, in its text: `[words](/<hub>)`. | the site's hub test (if the hub is marked "spokes linked"); `link_map check` `no-hub` |
| Hub list | Every post of a cluster is in its hub's guide list. | `link_map check` `not-on-hub` |
| Siblings | A post links to at least two or three sibling posts of its own cluster, in sentences that already talk about them. In a small cluster (about 8 blogs or fewer) every blog links to every other where a sentence supports it. | `link_map check` `siblings<2` |
| Both ways | A new post gets links in from older posts. Every post has at least two other pages that link to it (a hub list counts). | `link_map check` `orphan`, `weak` (rule 88) |
| The ask | Posts end with one link through the shared ask card. | review (rule 136) |
| One words, one page | The same words never link to two different pages. | `link_map check` `dup-anchor` (rule 90) |
| Words that name the page | No fragment ("step by step", "click here"), no "our guide covers ..." wording, no promise the page does not keep, the same words to one page on only one page of a cluster. | `growth research anchors` on drafts, `link_map suggest` on the plan, the page check LNK-04 on built pages (rules 89, 90) |
| No dead ends | Never link to a redirect, a removed page or a draft. | `link_map check` `to-redirect`, `to-gone`, `to-not-live`, `to-unknown` (rule 75) |
| Frozen addresses | Link to a page by its current address. The URL scheme never changes. | rule 73 |
| Outside links | Name the source in the words ("the agency's guidance"), never "source" or "click here". Outside links carry `rel="noopener"` and, where you do not vouch for them, `nofollow` (rule 91); let the site's code add it, never by hand. | the build |
| Facts | Check a page is true before you link to it, and cite the other company's own page when a post states a fact about it. | review |

### Links to posts that are not live yet

Many sites turn a link to a post that exists but is not live (a draft, or dated for later) into **plain text** on the
live site, and back into a link once the target is live. So you may write the link early, but until the target is
live the reader sees no link. Link order matters when you publish a set of posts over several days.

### B.1 Outside links

- Do not add `rel` or `target` by hand, unless the owner decides a particular outside link should be followed.
- Cite the other company's own pages for facts about it (price pages, help pages), with the month and year read.
- A link to a government or standards page is wanted in a post that states a rule or interval.

### B.2 Anchor text, how many links, and where

- **Words.** Words that already sit in a sentence about the target. Describe the target ("lawn aeration prices",
  "when to aerate a lawn in autumn"). Never "here", "read more", "click here" or a bare URL.
- **One set of words, one page.** Before you link words, search for them in the content. If they already link to
  another page, choose other words. `growth link_map inbound <path>` prints every link in with its words; `check
  --all` lists every shared anchor (`dup-anchor`).
- **Vary the words** for one target. If most links to a page use the same words, reword some. Across a cluster, the
  same words to the same page on two pages is already a repeat: keep the exact words on one page and give the others
  a different part of the target's name (a partial, a long-tail or a contextual phrase, E.1).
- **Name the page, not a detail of it.** Link "CRM development", not "custom CRMs" inside a sentence about one kind
  of CRM; link "SaaS development services", not "subscription products". The words are what the page is called.
- **Do not say it is a page.** Write the subject, then link its name. Write
  "Rivet upgrades are priced by the module, as [Rivet upgrade pricing](/...) shows".
  Never write "our guide covers ...", "compared in our guide to ...", "see our page on ..." or "our X page explains ...":
  they point at a page instead of saying what is on it. On a draft they are a problem when the link is inside that phrase or is what it points at,
  and a warning when the link is somewhere else in the sentence ("our month-end checklist covers the bank, the ledger and the [payroll run](...)").
  "Our guide shows you the old town" may be a person, so it is a warning at most. Any other wording about a page ("see our booking page", "listed in our price overview") is a warning.
- **How many.** No fixed number in the code. The plan: one link up to the hub, two or three to siblings (the minimum, E.4), one ask.
- **Where.** In body text, early enough to be read, in a sentence that is already about the target. Not in a heading.
  Do not stack links in one sentence.
- **Address style.** The site's own links are paths in the site's one style (rule 80), no full domain.
- **No tracking tags** (`utm_...`) on internal links (rule 34).

### B.3 Never link to a redirected or removed address

Old addresses are listed in the site's redirect config. A link to one works for the reader but wastes search value and
may end on the home page. Before you link an address, check it is not in that list. `growth link_map check <path>`
does it for you and flags `to-redirect` or `to-gone`. How to add one: [lost-pages](lost-pages.md).

## C. Making any link change

1. **Worktree and branch** `fix/links-<topic>` ([agent-steps](agent-steps.md)).
2. Edit the content file (or the hub's guide list). Link words that already exist; add one short sentence only when no
   sentence fits.
3. A link-only edit keeps `updated` and `date` as they are (a new link is not a content change; the sitemap date must
   not move for it). Change `updated` only when the text itself changes.
4. Run the checks (C.1). Open the page and click the new link.
5. A change on another lane's page goes on that lane's "sibling changes" list ([04-lanes-and-releases.md](../04-lanes-and-releases.md)).

**Worked example (not applied).** `link_map check` flags `/lawn-mowing/blog/mowing-height-guide` as `no-hub`: it never
links to `/lawn-mowing`. Find a sentence in that post that already names the service, for example "weekly lawn mowing
schedules", and link those words: `[weekly lawn mowing schedules](/lawn-mowing)`. Make sure those words do not
already link to another page.

### C.1 The checks that guard links

| Check | Command | What fails | Time |
| --- | --- | --- | --- |
| Anchor words, a draft | `growth research anchors <page folder>` (also run by `growth research reader`) | exit 1 on a known generic phrase ("click here", "step by step", "this page"), "our guide covers" wording, or the same words to two pages; warnings for a fragment found by pattern ("support your app" is a warning even for a page called "App Maintenance and Support"; a phrase that stops on a small word is quiet when the page's title or address says it), other wording about a page ("see our booking page"), words that share nothing with the target's title, that promise a kind of page it is not, or a name it never says | 1 s |
| Anchor words, a cluster of drafts | `growth research anchors --cluster <folder> <folder> ...` | the above, plus the same words to the same page on several pages (a warning naming every page and line) | 1 s |
| Link flags, one page | `growth link_map check <path> [--repo <worktree>]` | exit 1 on any flag: orphan, weak, no-hub, not-on-hub, siblings<2, to-redirect, to-gone, to-not-live, to-unknown, dup-anchor | 0.1 s |
| Link flags, the site | `growth link_map check --all [--repo <worktree>]` | the same, for every live page | 0.1 s |
| Links in and out of one page | `growth link_map inbound <path>` / `outbound <path>` | nothing fails; every link with its words and where it sits | 1 s |
| The rule gate | `growth gate page <path> --url <local url> --repo <worktree> --type <type>` | rules 75, 88, 88a, 88b, 89, 90 among all the page rules | seconds |
| The site's own tests | the project's test command | a hub missing from the sitemap; a spoke-linked hub with a post that does not link back | seconds |
| The whole site builds | the project's build command | bad front matter, a missing cover | minutes |

`orphan` and `weak` count content links only (body text and hub guide lists), not the menu, footer, breadcrumbs or
related cards, so a page can be reachable and still be weak. That is the point: it shows what the writing does for a
page. Only live posts count (not drafts, not future-dated) unless you add `--include-scheduled`.

### C.2 Small link jobs

#### C.2.1 Link a new post in

1. **Place it.** Its cluster. Search first for a post on the same question: update it instead.
2. **Links out, in the new post's own text:** one to the hub, two or three to siblings, one ask.
3. **Check each target and its words.** The target is live and is not a redirect (B.3). The words are not already used
   for another page (B.2). The target is true today.
4. **Add it to the hub's guide list.**
5. **Links in from older posts** (both ways): for the hub's most relevant posts, find a sentence that already talks
   about the new post's subject. List these as sibling changes; the lead makes them as one `fix/links-<new-slug>`
   change, because they touch other lanes' files.
6. **Check:** `growth link_map check <new path>` exits 0 (links in from at least 2 pages, no flags); then the tests and
   the build.

#### C.2.2 Fix a weak or orphan page

1. Find them: `growth link_map check --all` (orphan, weak).
2. Decide whether the page should rank. About, privacy and terms pages are reached through the menu and footer by
   design. A post or feature page needs written links in.
3. See who links to it now: `growth link_map inbound <path>`.
4. Find two or three posts whose text already talks about it: same cluster first, then another cluster only where the
   reader needs it.
5. Edit each, part C. Re-run `check <path>`.

#### C.2.3 Fix a missing hub, hub list or sibling link

Same as C.2.2, but the edit goes on the flagged page itself (`no-hub`, `siblings<2`) or on the hub's guide list
(`not-on-hub`).

### C.3 Do and don't

| Do | Don't |
| --- | --- |
| Link words that already sit in a sentence about the target. | Link "here", "read more", "source" or a bare URL. |
| Link up to the hub, across to 2 or 3 siblings, and end on the ask. | Leave a new post with no links in from older posts. |
| Use the target's current address, in the site's one style. | Link an old address, a redirect, or the full domain. |
| Search the words first; one set of words for one page. | Reuse the same words for two pages. |
| Name an outside source in the link words. | Write `rel` or `target` by hand. |
| Run `link_map check`, the tests and the build. | Trust "in 1" as proof a page is fine; read its links. |

## D. The link plan for one page

### The tool: `growth link_map`

Read-only on the site, standard library only, about 1 second. Run it in the project folder. `--repo` points at a
branch worktree when the page is being rebuilt there (the default is `growth.json` `site_repo`).

```
growth link_map inbound  /lawn-aeration [--repo ../wt-lawn-aeration-v2]
growth link_map outbound /lawn-aeration
growth link_map orphans                     # pages with fewer than 2 content links in (rule 88)
growth link_map suggest  /lawn-aeration [--limit 25] [--research 'research/*aeration*']
growth link_map check    /lawn-aeration     # exit 1 on any flag (C.1)
growth link_map check --all
(--json on any command; --include-scheduled counts future-dated posts)
```

What it reads: the content files, the coded pages and the components they import, the menu, the footer, the
breadcrumbs and the "related stories" box. Redirects come from the redirect config: a page that now 301s somewhere is
gone (never a source, never a target), and a link to an old address counts for its final page. Search Console data
comes from the page tracker's database, read-only (when connected).

Every link gets a **where**: `body` (the page's own text), `hub-list` (a hub's guide list or shelves), `nav`,
`footer`, `breadcrumb`, `related`.

How `suggest` scores a page that does not link yet (the scores are printed, so a person can check them):

| Signal | What it looks at | Points |
| --- | --- | --- |
| (a) cluster | same cluster as the target; an old generic post in the topic | 3; 1 |
| (b) Search Console | the source ranks for the target's own searches (overlapping words) | log2(1 + impressions/5), max 4 |
| | the source's own strength, 90-day impressions | log10(1 + impressions)/1.5, max 2 |
| (c) the text | it already says a target search phrase without a link; or names the business and a topic word | 3; 1.5; topic word only 1 |
| (d) buyer questions | AI prompts and buyer questions in the research files that the source's title and headings answer | 0.5 each, max 2 |

The target's search phrases are its Search Console queries **plus the queries of pages that now 301 into it** (their
searches move with them), plus the dossier's "Own" list. Anchors are handed out most impressions first; a phrase
already used for the target, or used for any other page, is skipped.

Each anchor it proposes also passes the anchor checks (part E: no fragment, no promise the page does not keep, a word
shared with the page's title), is printed with its **type** (exact, partial, contextual, long-tail), and is never a
phrase another page already uses for the target. A source with **no sentence that talks about the target** is not
forced: it goes into **"Not added, and why"**. It also prints **anchor fixes** (links already there with repeated words,
a fragment, or no search phrase) and **outbound gaps** (a hub's spokes it does not link; a spoke's missing hub and
siblings: all of them in a cluster of about 8 blogs or fewer, else the closest four).

The tool finds candidates; a person decides. It cannot judge meaning: a word that means two things matched the wrong
topic once. Read every sentence it prints.

### Steps for one page

1. **Measure.** `inbound <page>` on the live clone and on the branch. Write down body links (distinct pages), the
   different link words, and the repeats. Menu, footer and breadcrumbs separately.
2. **Plan.** `suggest <page> --repo <worktree>`. Read the research first: the dossier (search words, the "Own" list),
   the AI-answers check and the GEO search check (buyer prompts).
3. **Choose, best first.** In this order:
   - every spoke of the cluster links up in its text;
   - pages outside the cluster that already rank for the target's searches (the strongest signal: Google already ties
     them to the topic);
   - repeated or generic link words on existing links, moved to unused search phrases;
   - other clusters, only where the reader needs it.
   Never link from or to an address in the redirect config, a draft or a future-dated post.
4. **Write it in the journal, on the source page**, one entry per link, before editing:
   ```
   growth journal add --page <source> --page <target> --kind finding --tag internal-link \
     --recheck <day 28> --title "Link to <target> from <source>: anchor '<words>'" \
     --text "<the exact sentence, where it sits, and why, with the Search Console numbers>"
   ```
   Plus one summary entry on the target with the counts before and after. A link that waits for the owner (their page,
   or a decision on the source) stays open with the reason in the text.
5. **Edit** (content files only unless the brief says otherwise; one natural sentence; words the page already uses;
   `BRAND.md` claims only, never a banned word). Link-only edits do not change `updated`.
6. **Check.** The content tests the change touches (rule 105, `growth checks`), including the link-card tests because
   the "+" previews read the links. Re-run `inbound` and `check <page>` (exit 0): the counts went up and the repeats
   went down.
7. **Close.** Commit only the files you edited. `growth journal done <id> "applied in <commit>"`.
8. **Re-check at day 28** (`growth journal due`): `inbound` again (a later edit can drop a link), and in Search
   Console the position of each anchor phrase for the target.

### The "+" previews (rule 36c)

Every internal text link gets the "+" preview card by itself, built from the site's own content. Nothing to add per
link. A link to a redirect or a draft gets no card, which is one more reason never to write one.

### Where the plans are

- `journal/pages/<page>.md`: every link waiting on that page (tag `internal-link`), open or done.
- `research/<page>-internal-links-<date>.md`: the full report per target page.

## E. Anchor words and the link matrix

Written after a real project added links across a cluster of 7 pages (4 blogs, 3 service pages): every link met the
placement rules and many still had poor words. The words were a fragment ("step by step", "support your app"), a detail
and not the offering ("subscription products" to a SaaS development page), a promise the page did not keep ("short
Rivet code review" to a consulting page; "PHP Rivet developers" to a general PHP hiring page), the same words five
times for one page, a link forced into a one-line card to fill a matrix, or "compared in our guide to X".

### E.1 The four anchor types and how to pick one

The target's **core** is its core search when you know it, else its title or H1, without the site's name and without
filler words such as "services" or "guide". Compare stemmed content words (the tool does this):

| Type | What it is | Example for a page titled "Rivet Development Services" |
| --- | --- | --- |
| **Exact** | The core's words and nothing else. | "Rivet development services" |
| **Partial** | At least half of the core's words, with more words around them or fewer of them. | "outsourcing Rivet development", "Rivet" |
| **Contextual** | Less than half of the core's words: it reads as part of the sentence and points at the topic. | "a team that has already shipped billing" |
| **Long-tail (service-specific)** | Five words or more that still share a core word and add a scope. | "Rivet development for subscription startups" |

**Pick the type from the source sentence, not from a list.** Read the sentence. If it already names the offering, link
those words (exact or partial). If it talks about the situation, link the phrase that carries the topic (contextual).
If it names a scope, link the scoped phrase (long-tail). Do not bend a sentence to fit an exact anchor. Do not make
every link exact: vary the types across a page and across a cluster (rule 89).

### E.2 The five checks every anchor passes

| # | Check | Ask | A machine checks |
| --- | --- | --- | --- |
| 1 | Contextual relevance | Does this sentence already need this link? | no (a reader; [draft-review](../../kit/checklists/draft-review.md)) |
| 2 | Search intent | Do the words say what the reader gets, and is the page that kind of page (a service, a price, a how-to)? | the kind words: review, pricing, guide, checklist, developers for hire |
| 3 | Keyword relevance | Do the words come from what people search for the page, its title, H1 or core search? | a shared topic word with the title or H1 |
| 4 | Natural readability | Does the anchor read as part of the sentence and is it whole (not "support your app", not "step by step")? | generic phrases (a problem); fragments found by pattern (a warning, quiet when the page says it); "our guide covers" wording round the link (a problem) |
| 5 | Destination relevance | Does the page deliver what the words promise? | a name the page never says ("Rivet" for a general PHP page) |

What a machine cannot judge stays with the reader: whether the sentence needs the link, whether the page delivers what the
words promise, and whether the anchor is the offering and not a detail of it.

### E.3 Before and after (made-up names)

| Before | Why it fails | After |
| --- | --- | --- |
| "step by step" to the Orchard Apps development page | a fragment; names nothing of the page | "Orchard Apps development services" |
| "support your app" to the maintenance page | a verb phrase with "your app"; not the offering | "app maintenance and support" |
| "subscription products" to the SaaS development page | a detail of the offering | "SaaS development services" |
| "custom CRMs" to the CRM development page | a detail of the offering | "CRM development" |
| "short Rivet code review" in a sentence about an independent reviewer, linked to our own consulting page | promises a review; the page is consulting | link an independent-review page if there is one, else leave the sentence unlinked |
| "PHP Rivet developers" to a general PHP hiring page | names "Rivet", which the page never says | "hire PHP developers" |
| "Rivet development services" on five pages for the same service page | the same words on every page | exact on one page; "outsourcing Rivet development", "Rivet for subscription startups", "a team that has shipped Rivet billing before" on the others |
| "...the rates are compared in our guide to Rivet hosting" | talks about a page instead of saying what is on it | "Rivet hosting costs more once a site passes 50,000 visits a month, which [the hosting price comparison](/...) shows plan by plan" |

### E.4 The link matrix for a cluster

Wherever a link plan for several pages is written (a money-page dossier, a cluster redesign, a link plan in the journal),
use one row per link, and **a "Not added, and why" row wherever no sentence supports a link**. A link added only to fill
a cell of the matrix is a forced link.

| Source page | Target | The sentence | Anchor | Type | Added |
| --- | --- | --- | --- | --- | --- |
| /blog/rivet-billing | /services/rivet-development | "Most teams buy a billing library before they hire anyone." | "a team that has shipped Rivet billing before" | contextual | yes |
| /blog/rivet-hosting | /services/rivet-development | none: the post is one line of cards | none | none | **Not added: no sentence talks about the service; a link here would be forced** |

The strategy for the whole cluster:

1. **Blogs link all-to-all.** In a small cluster (about 8 blogs or fewer) every blog links to every other blog, in a
   sentence that already supports it. The minimum for any cluster is two or three siblings (rule 89). A blog with no
   fitting sentence for a sibling gets a "Not added, and why" row, not a forced link.
2. **Service pages link by commercial priority first**: the money pages that matter most to the business, then the
   blogs that help a buyer decide, then the related service and hire pages.
3. Every blog links up to its service page or hub, in words from the page's own name or search.
4. Vary the anchors for one target across the cluster: one exact, the rest partial, contextual or long-tail. The same
   words to the same page on two pages is a warning in `growth research anchors --cluster`.

Run `growth research anchors --cluster <folder> <folder> ...` on the drafts before they go to the independent review.
