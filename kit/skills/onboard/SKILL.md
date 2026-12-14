---
name: onboard
description: Onboard a website onto this growth kit, or re-check an existing setup. Walks stage A of the flow (the setup steps `growth doctor` lists), using `growth doctor` to see what is done, asks the owner only what is still open, records every answer, and stops when doctor's last line says every step is done (the count is whatever doctor prints; it grows with the kit). Use on a new project, when the user asks to set up, check, connect or re-run onboarding, or at the start of a session when doctor is not green.
---

# Onboard (re-runnable)

Goal: `growth doctor` says **every step OK** (its last line, `N/N setup steps done.`, with N equal to the number of steps it lists; BUSY counts as done), and the project's `growth.json`, `SETUP.md` and `BRAND.md` are true. The skill never
starts from zero: it reads what is recorded, skips what is done, and asks only what is open. The steps and their
"done when" are in the book, [01-flow.md](../../../book/01-flow.md) stage A; the rules are [02-owner-rules.md](../../../book/02-owner-rules.md)
(the project may add its own `OWNER-RULES.md`). Work inside the project folder (the one holding `growth.json`), made with
`growth new-project <folder> --site <url>`.

## How to ask

- Keep the owner informed, quietly: one short line when a step finishes, in simple English (for example "Step 3 of 9 done: analytics keys saved."). At the start, show the numbered steps once and say which need the owner. Never paste wizard output, logs or hook text; never report book-keeping.
- One question at a time (AskUserQuestion): 2–4 options, your recommendation first, simple English.
- Look for the answer yourself first (files, the site, the repo). Ask only what you cannot find, and say what you found.
- Record each answer the moment you get it (`growth.json`, `SETUP.md` row with date and source, or `BRAND.md`), and log
  the owner's words in `docs/steps-log.md`, so a stopped run resumes.
- Never ask for a secret in chat. Keys come only through the analytics tool's one-time code into
  the file named in `growth.json` `keys_file` (outside git, mode 600) and are never printed.

## Step 0. Run the setup

Run `growth setup` in the project folder (or `growth setup <folder> --site <url>` for a new one). With a person at a terminal it asks
plain questions; as an agent you have no terminal, so it runs the wizard's question-and-answer protocol described next (`growth wizard`
is the same thing, called directly). It does the setup in
order and remembers where it is in `setup-state.json` (each answer with its date, source and test), so a stopped run
resumes at the first open step. When it prints `QUESTION <step>: ...` and stops (exit code 3), ask the owner that one
question (see "How to ask"), record the answer with `growth wizard answer <step> '<json>'`, and run `growth setup` again. When it
prints `WAITING browser` or `WAITING region`, walk the owner through the guided step (A14 below). The wizard opens the
setup task ("Project setup": one step per doctor step) and doctor ticks it, so the status bar shows setup progress from
the first question. Setup is **not done** until the research browser is connected and the target country's Google region
is set and confirmed by the owner (A14); no research step may start before that.

## Step 1. Where are we

Run `growth doctor`. Read the project's `growth.json`, `SETUP.md`, `BRAND.md`, `docs/steps-log.md` and
`growth tasks list`, and the book's `01-flow.md`. Make the list of steps not yet OK.

## Step 2. Do each open step, in order (every step doctor lists, in the order it lists them; book/01-flow.md stage A)

| Step | What you do | Ask the owner only |
| --- | --- | --- |
| A1 Understand | Ask first: the primary market (country and language), saved to `growth.json` `market`. Then run `growth brand-scan` (plain requests, no browser on the live site: it counts as a visit; when growth.json says `live_site_rule: no-crawl`, the kit's own crawlers refuse the live host and need `--base <preview address>`). It reads home, about, pricing, contact, the legal pages (terms, privacy, cookie, security), sitemap, robots.txt, llms.txt and llms-full.txt, and writes `docs/brand-scan.json` and a draft in `docs/brand-scan.md`. Read the draft, then write `docs/01-project-understanding.md` from it and from the pages. | the short name; anything the site does not say |
| A2 Adapt the project | Fill `growth.json` (site, sitemap, `stack`, repo, committer email, keys file, time zone, silos, money pages, core pages, old brand words, `cta`, `words`, `features`). Write `SETUP.md` and `BRAND.md` (claims with their source), and `OWNER-RULES.md` if the owner has rules of their own. **Fill BRAND.md section 1a and the section 4 rows from the scan** (legal name, address, governing law, every email by purpose, phones, booking link, social profiles, the terms and privacy dates, the real CTA wording), each row with the page it came from; never type a value the scan did not find. Ask the owner only about what the scan could not find, and where it found two different values (for example two support emails, two booking links): one question each, with both values and where each was seen. Remove every old-brand fact until doctor A2 is OK; doctor A2 also checks that BRAND.md names every company-domain email and the booking link the scan found, or says why one is left out. | which repo publishes the site, or none (then the live-page checks still run); the scan's gaps and conflicts |
| A2b Brand kit | Run `growth brand-kit learn --base <preview address>` (one headless browser on 3 to 6 pages; never the live site of a no-crawl project), then `growth brand-kit build`. Open `brand/brand-guidelines.html` and show the owner the colours with their jobs (background, text, primary, accent, the dark band ...) and their usage rules, the fonts, the primary, secondary and ghost buttons in each state, the form fields (rest, placeholder, focus, error), layout, motion, icons, the contrast table and the logo. `learn` says where the primary colour came from (the main button, else the logo, else the links); the owner's own rows in BRAND.md section 1a (source "owner, <date>") win over the brand scan. Take each change the owner wants with `growth brand-kit set <path> <value>` (for example `colors.primary "#0B6E4F"`; `growth brand-kit show` lists the paths and where each value came from: site, override or default), then `growth brand-kit build` again and `growth brand-kit check` (text, buttons and field edges must pass AA, every tap target 44px; it warns under 16px body text and for spacing off the grid: `growth brand-kit snap` fixes the steps). `learn` never touches the owner's changes (`brand/brand.overrides.json`), so it can be re-run. A kit made for another site: `growth brand-kit import <folder>`. | whether the colours, fonts and logo are right, one question at a time; any pair `check` lists under AA |
| A2c Customer profiles | Run `growth icp draft`: it drafts `ICP.md` from what the project already holds (BRAND.md sections 1 to 3, `docs/brand-scan.json`, saved Search Console queries in the page tracker, the inventory and the site's built pages); local files only, no paid or network call. Go through each profile with the owner: who they are with their size and the money they move, what they buy, how they do it today, the trigger, their worries, and the evidence rows (product facts, search data, real quotes with links). Fill "Good fit", "Not a fit (do not target)" and "People who already know us". The owner confirms each profile in their own terminal with `growth approve icp <n>` (signed, hashed over the profile: an edit voids it; `growth icp confirm <n>` only prints that command, and a "Confirmed by" row typed into ICP.md counts for nothing). Doctor A2c fails until one is confirmed, and warns about a profile with no evidence row. A project that finished onboarding before this step existed gets a WARN with this command, never a block. | whether each profile is right, one profile at a time; who is not a fit |
| A3 Study the site repo | Clone; read README, agent rules, ops guide; map page types to files; trace publishing (branch → checks → approval → live; queues, cron jobs and whether they really work); run its tests and build in a worktree. Write `docs/02-<site>.md`. On a Next.js site, map its tests to `kit/adapters/nextjs/checks.sh`. | who says yes before a merge |
| A4 Analytics + Search Console | Read the analytics tool's setup page; take the keys with the owner's one-time code (curl only, umask 077); add the MCP server in this project's folder; test a read-only call. Record the first numbers as the baseline. Optional: switch the connectors on in `growth.json` `connectors` only when their keys exist. | the one-time code (pasted by the owner) |
| A5 Prove control | A tiny visible edit on a branch, checks it touches, the owner's yes, live check; rollback on the owner's word. Fill the SETUP row "Control check": the commit ids of the release and the rollback, and "done" in the status cell. | the yes to publish, then to roll back |
| A6 Task tracker | `docs/tasks.json` via `growth tasks` (`growth new-project` opens task T1 "Project setup" with one step per doctor step; add your own tasks next to it). | nothing |
| A7 Inventory | Production build of the site, serve it, then `growth inventory --base <preview address>` (never the live site on a no-crawl project). Live pages must equal the sitemap count. | nothing |
| A7b Link graph | `growth link_graph crawl --base <preview address>` (weekly, or after each release); file the fix list in the journal. | nothing |
| A7c Site design learned and calibrated | On the preview: `growth design learn --base <preview address> --page / --page <a post> --page <a money page> --page /contact --shots`. It finds each part of a page (site header and footer, main, cover image, byline, updated date, FAQ, tables and their source line, read-next, disclosure ...) by meaning first, proposes a selector from the site's own class names where meaning misses, and learns the site's own names for the house features (call dialog, exit offer, sticky bar, the fold reveals start at). It writes `docs/design-proposal.json` and one screenshot per part in `docs/design-shots/`. Show the owner each part with its screenshot (or its sample text when there is no browser), then `growth design confirm` (`--set <part>=<selector>` corrects one, `--drop <part>` leaves one out, `--only <parts>` takes just those), which writes design.json but confirms nothing: the owner approves it in their own terminal with `growth approve design` (an edit voids it; the gate ignores a learned design until then). Ask the owner one more thing and put the answer in growth.json: `house_components` true (the site is built with the kit's own components) or false (its own design: the kit's house components print WARN); doctor A7c stays open until it says true or false. Then `growth design calibrate --base <preview address> --page ...` on 3 to 5 pages the owner calls good: a FAIL there is a detector miss, not a page fault; map the part or file a kit issue, and calibrate again until nothing is SUSPECT. | whether each part in the screenshots is right; which 3 to 5 pages are good examples |
| A8 Tracker + backfill | Find Search Console's first stored day (3-month windows), put it in `growth.json` `search_console_history_start`, run `growth page-tracker search-history`, then `growth page-tracker sync` and `serve` once. Never install a start-up or scheduled job. | nothing |
| A9 Owner journal | `growth owner_journal --no-open` rebuilds `journal/owner-journal.html`. BUSY right after a log line is normal: the Stop hook rebuilds it. | nothing |
| A10 Agent guards | `growth wizard --repair` adds the missing `.claude` files (the Stop hook); never overwrites. | nothing |
| A11 Preview address | Set `preview_url` in `growth.json` to the one address every review happens on. | the preview address, if you cannot find it |
| A12 Hook commands find the kit | `growth wizard --repair` rewrites old absolute-path hook commands to `growth hook stop` / `growth statusline`. | nothing |
| A13 Agent harness complete | `growth wizard --repair` installs what is missing (Stop hook with its status message, status bar, permissions block, skills, CLAUDE.md lines, git hooks the owner said yes to); never overwrites the owner's own settings. | nothing, unless git hooks were never answered |
| A14 Research browser connected, market region set | The wizard's two guided steps; you check, not the owner (chat mode, the default). Browser: call `list_connected_browsers` yourself; when one is connected, run `growth wizard confirm browser --name "<its name>"` (done at once). Only when none is connected, ask the owner to type `/chrome` in Claude Code, pick the browser and check "By default: on", then check again. Region: in that browser open `https://www.google.com/preferences?hl=en`, read "Results region" (never trust a note that it is set; "Current Region" is a failure), if it differs: click "Results region", pick the target country from the list by clicking it (scroll to it; never type into the list's search box), click Confirm, then reload the page and read Results region again. If Google says "Can't update your setting right now" or the page reads "Current Region" after the reload, try once more; if it still does not stick, stop and ask the owner to pick it by hand in the open tab (Google can refuse a tool's click and accept a person's), then reload and read it again. When it reads the target country after a reload, run `growth wizard confirm region --seen "<what the page says>"`. In terminal mode (`approvals.mode: "terminal"`, opt-in) the owner confirms each with `growth approve browser|region` in their own terminal instead. Re-check at the start of each research step with `growth wizard research-check --connected "<names from list_connected_browsers>"`. | only to type `/chrome`, when no browser is connected |
| A15 Work is tracked in a task | Open a task for the work (`growth tasks add "<job>: <page>" "<owner's words>" --playbook <name>` copies the playbook's steps; tick each with proof). A chat that is not page work: `growth tasks add "Chat: <topic>" "" --type chat`. | nothing |
| A16 Interactive lock is not stale | `growth session_lock status` says who holds the lock. A lock whose session is gone, or with no sign of life for 30 minutes, is stale: `growth session_lock clear` removes it (a scheduled run clears it by itself with `growth session_lock check`). | nothing |

## Step 3. Drift check (on a re-run)

When everything was already OK, check the record is still true: sitemap count and silos, the repo's last commit and
stack versions, publishing files (CI workflows and the host's config files), the site's call-to-action and price wording
against `BRAND.md`, tracking ids. Re-run `growth brand-scan` and compare its emails, main CTA and booking link with
`BRAND.md` (and the terms and privacy last-updated dates). Update any row that changed, with the date and its source.

## Step 4. Report

Doctor's table, then in simple English: what changed, what waits on the owner (numbered), and the next job from book/01-flow.md
stage B (the top money page in the inventory). Log the run in `docs/steps-log.md`.

## Never

Push or merge to the site's `main` or deploy; change how the site stores or publishes content; browse the live site in a
browser; print, copy or commit a key; install start-up or scheduled jobs; leave worktrees, servers or browsers behind
(end with "Cleaned: ...").
