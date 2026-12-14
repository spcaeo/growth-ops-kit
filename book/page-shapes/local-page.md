---
title: Page shape - local or location page
version: 1.1.0
updated: 2026-12-14
license: CC BY 4.0
---

# Page shape: local or location page ("[service] in [place]", "[service] near me", one page per branch or city)

Gate type: money

A page for one place: one branch, one city, or one service area. It tells a nearby reader that the business is
here, open, and able to do the job.

## When this shape wins

- Google shows a map pack (three businesses with stars, hours and a phone number) above the results, then business
  pages and directories.
- Titles hold the service plus the place. The reader's phrase includes "near me", a town, a suburb, a district.
- Results are mostly business pages with an address, hours, photos and reviews; some directories.
- **Wrong shape if** there is no map pack and results are guides (use a guide), or if the business has no real presence in
  that place. A page for a place where you do no work is a doorway page and gets pages demoted.

## The reader

- **Who lands:** someone nearby, often on a phone, often with an urgent need. For a dental clinic: a patient with a
  toothache. For a shoe shop: someone who wants to try on a pair today. For a law firm: someone with a letter to answer.
- **Buying stage:** ready to try. Many act in the same hour.
- **Worry:** "Are they open now, can they see me soon, can I trust them?"
- **Job:** pick one nearby business and go or call.
- **Objection:** "Is it really near? Is it too expensive? Will they take my case?"

## Questions this reader always asks

<!-- shape-questions -->
1. Are you open now, and where exactly are you?
2. How do I get there (parking, transit, a map)?
3. Can you do [service] for my case?
4. What does it cost, or what is the usual range?
5. How soon can I be seen or served?
6. How do I book or call right now?
7. Do you serve my area (suburb, postcode, distance)?
8. Who will I meet, and are they qualified?
9. What do other people nearby say?
10. What should I bring, and what happens at the first visit?
11. Do you take my insurance, card or payment way?
12. What are your hours on holidays and weekends?
<!-- /shape-questions -->

## Sections that answer them, in order

Example skeleton ("emergency dentist in [place]"; a shoe shop's version is "[brand] shoes store in [place]"):

| # | Section | Must contain | Proof that works here |
|---|---|---|---|
| hero | The name, the place, the phone button and today's hours (40 to 60 word passage) | What you do, where, when open, the one call or book button | The same name, address and phone as the map listing, to the letter |
| 1 | Address, map and how to get here | Full address, parking, transit, entrances | A real map and a photo of the door |
| 2 | Hours | Weekly hours, holiday hours, after-hours route | Matches the map listing |
| 3 | What we do here | The 3 to 6 main services at this place, with price bands where the owner allows | The facts file |
| 4 | Who you will meet | Names, roles, training, a real photo | The team page, with permission |
| 5 | Your first visit | What to bring, how long, what happens | Plain steps |
| 6 | Areas we serve | The suburbs, postcodes or radius we really serve | A real list, not a copied list |
| 7 | What nearby customers say | Real reviews with first name and place if allowed | Map reviews, linked |
| 8 | Payment and insurance | What is taken | Facts file |
| 9 | Book or call | One call and one book route | n/a |

Each place page needs something only true for that place: a photo of the front, the parking, the local team,
the local reviews, a local fact. Without one, do not build the page.

## The ending

<!-- shape-ending: wrap-up=no faq=yes -->
No separate wrap-up: the closing section is how to book or visit; no separate wrap-up is needed. A FAQ is expected, and it holds only questions the page did not answer (take them from stage 5 and People also ask; a question that repeats a heading of the page is deleted, not reworded). If every question is answered in the sections, the brief says `FAQ: none - <why>`.

## Proof that works for this shape

- The same name, address and phone number as on the map listing and every directory (check each one).
- Real photos of the place and the team.
- Local reviews, linked to their source.
- Hours that match the map listing.
- A real service-area list.
- **LocalBusiness structured data** (JSON-LD) whose name, address, phone and hours equal what the page shows and the map
  listing holds. Mark up only what a visitor can see on the page.

## The next step that fits

- The reader is ready: a phone button that dials (on a phone), a booking button, a "get directions" link.
- **Do not ask for:** a long form, or an email address before a phone number. **Never write** fake reviews, fake team
  names or an address you do not serve from.

## Traps

- **Doorway pages:** a page per suburb with only the place name changed.
- **Hours that disagree** with the map listing.
- **A different phone number or name format** on the page than in the listing.
- **Made-up reviews or counts.** Use only real ones with their source. Review markup (stars in search results) only for
  reviews of the business that the page itself shows; never mark up reviews copied from another site.
- **Health, legal or money advice with no expert check.** A dental, law or finance page is read by a qualified person
  before it goes up (the owner says who); name that person only with their consent.
- **Claiming a licence or service that the business does not hold.**
- **Legal or professional rules from forums.**
- **An FAQ that repeats the sections.**
- **Filler written for search engines:** the town's history.
- **A YAML block on top of the draft.**

## By site kind

- **SaaS:** rarely needed; use only for an office, a support desk or a local event.
- **E-commerce:** a store page: address, stock check, click and collect, opening hours, parking, returns in store.
- **Local service:** the home of this shape; one page per branch and, where real, per service area.
- **B2B services:** an office page: address, who is there, how to meet; plus the regions served.
- **Publisher:** a local edition or event page: date, place, how to attend.
- **Marketplace:** a city page for each side: sellers or buyers in [city], local meetups, local rules.

## Reader-review checklist

- [ ] Do name, address and phone on the page equal the map listing exactly?
- [ ] Are today's hours and a call or book button on the first screen?
- [ ] Is there something true only for this place (photo, team, parking, local reviews)?
- [ ] Is the service area a real list the business serves?
- [ ] Are reviews and team names real and sourced?
- [ ] Does the first visit section say what to bring and what happens?
- [ ] Is it a page for a real place, not a doorway for a name?
