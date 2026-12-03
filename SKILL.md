---
name: paged-pdf
description: Build a designed, print-quality multi-page PDF (trip guide, programme, field guide, short report, zine) from HTML with any fonts, following eleven layout rules and the automated checks that enforce them. Use when a document will be read closely and alignment, spacing and type quality matter.
---

# paged-pdf

Build a paged document from HTML and CSS, render it with headless Chromium,
then measure the rendered pages and the finished PDF for the faults a careful
reader sees and the source hides.

The skill is the rules and the checks. The fonts, colours and components are
a look, and a look is yours to choose. `looks/` has three, built on the same
rules, to start from or to read.

## When to use this

A multi-page document a person will hold or read closely: a trip guide, an
event programme, a field guide, a short report, a menu, a zine.

Not for a one-page poster, a slide deck, or a document whose content is still
moving. Settle the content first.

## What passing means

Read this before anything else. The checks tell you that nothing they measure
is wrong. They do not tell you the page is good. A draft can sit on one grid,
overflow nowhere, embed the right fonts, and still be half empty, flat and
careless. `fixtures/rejected-draft/` is exactly that, and it is kept so nobody
forgets.

So the loop always ends with a person looking at the contact sheet. Never
describe a document as finished, polished or verified because the checks
passed. Say what was checked, show the pages, and ask.

## The pipeline

```
content (python data) -> build.py -> book.html -> headless Chromium
        -> book.pdf + page PNGs + contact sheet -> check.py -> a person
```

Chromium's `page.pdf()` with `prefer_css_page_size` and a CSS `@page` rule is
the whole PDF engine. Each page is a fixed-size `<section>`; nothing flows
between pages, so where a block lands is always a decision.

## The rules

`reference/rules.md` has each one with its reason, its CSS and its check.
Read it before writing a stylesheet. In short:

1. **One grid.** Labels on one x, values on another, boxed text one step in.
2. **Two edges.** Everything starts and ends on the column. Only a callout
   runs wider, by exactly what it pads back in.
3. **Whole pixels, down the page.** Every line-height, vertical margin,
   padding and height. Fractions make line gaps of 14, 13, 14.
4. **One line, one baseline.** A label and its value share one. A pixel
   apart is a fault.
5. **Centre on the letters.** Text in a filled box is centred on its
   capitals, not its line box. Even gaps along a strip. Even rows.
6. **Density changes rhythm, never size.**
7. **The same furniture on every page.**
8. **One rule, not two; full, or empty on purpose.**
9. **Type stays type.** Static TrueType files only, a real file for every
   weight. Anything else goes into the PDF as drawn shapes.
10. **Every face has one job, every size has a name.**
11. **Nothing lost, nothing moved.**

## The loop

```bash
cd looks/spain            # or your own look
python3 build.py
python3 ../../scripts/check.py check.json
```

1. Build.
2. Run `check.py`. If overflow fails, stop and fix that first: every later
   measurement is of the wrong layout.
3. Fix the cause of each failure, not the instance. A label that collided
   with the row below because it was absolutely positioned does not need a
   taller row. It needs to stop being absolutely positioned.
4. Look at the contact sheet yourself, at full size, page by page. Then zoom
   in: crop a callout, a row, a card at four times size and look at the
   edges and the gaps. Most of what a critical reader catches is one or two
   pixels.
5. Show a person. When they say something is off, go to "Feedback becomes a
   check" below before touching the page.

## The checks

| # | script | catches |
|---|---|---|
| 1 | `render.py` | overflow (content cut from the PDF); reports slack |
| 2 | `audit.py` | more than one x per axis; more than two edges; the type inventory |
| 3 | `lint.py` | collision, escaped-box, overflow-x, outside-type-area, bleed-misaligned, clipped, uneven-rows, off-centre, off-grid, double-rule, svg-clipped, svg-collision, svg-crowded |
| 4 | `consistency.py` | head, foot and first-block heights across pages; `min_fill` |
| 5 | `pdffonts` | a substituted face; type written as shapes (Type 3) |
| 6 | `leading.py` | uneven line gaps in a paragraph; baselines a pixel or two apart |
| 7 | `coverage.py` | source words missing from the PDF |
| 8 | `refdiff.py` | lines of type that moved since an approved PDF |

Each script's docstring says what it measures and why. Run them one at a time
while iterating. `scripts/selftest.py` builds every book in the repo and
asserts that the three looks pass and the rejected draft fails for the right
reasons.

## Starting a book

Ask first, if it is not already clear: what the document is for and who
reads it, whether there is an existing document or brand to match, and which
fonts they want or already own. Then:

1. Copy the closest look from `looks/` (see `looks/README.md` for what each
   one shows). Keep `scripts/` beside it.
2. Put the content in `build.py` as plain data.
3. Choose faces in `SPECS`, one job each, as static TrueType files. Convert
   an `.otf` or a variable font with `scripts/make_ttf.py` and check its
   licence. List every non-ASCII character in `GLYPHS`.
4. Call `fonts.aligned_face` for the label face against the text face.
5. Set the tokens at the top of `style.css`. Keep every vertical measure in
   whole px.
6. Point `check.json` at your selectors: `axes`, `bleed`, `max_edges`.
7. Build four pages first: the cover, the densest page, the odd one out and
   a page of cards. Show those. Build the rest after a yes.
8. When the book is approved, save the PDF and name it in `check.json` as
   `reference`, so `refdiff.py` holds later edits to it.

## Feedback becomes a check

When a person says a page is wrong:

1. Name the class of fault out loud before editing anything. "That is a grid
   problem." "That is content loss." "That is a line pitch that is not a
   whole pixel."
2. Ask whether an existing check should have caught it. If one should have
   and did not, the check is wrong: fix that first.
3. If none could have, write the check. Make it fail on the current build
   before you fix the build. A check that passes the first time you run it is
   usually not checking what you think.
4. Fix the cause. Re-run everything, on every look.
5. If the fault was in a build you had called finished, keep that build as a
   fixture, as `fixtures/rejected-draft/` is kept.

`reference/feedback-to-check.md` has eleven real cases, from the sentence
that was said to the script it became.

## Files

```
looks/san-luis/           a 13-page book
looks/london/             four pages of a second look
looks/spain/              four pages of a third
looks/README.md           what differs between them, and how to start your own
samples/                  the three books as built PDFs
fixtures/rejected-draft/  a draft a person rejected on sight, kept unfixed as a test
scripts/                  fonts, make_ttf, render, audit, lint, consistency,
                          leading, coverage, refdiff, check, selftest
reference/rules.md        the eleven rules, each with its check
reference/grid.md         the grid, the two edges and the arithmetic of a bleed
reference/type.md         faces, sizes, rhythm, baselines, fonts as files
reference/traps.md        browser and PDF behaviour that costs an afternoon
reference/feedback-to-check.md   the method, with cases
```
