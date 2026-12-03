# paged-pdf

Rules for building designed, multi-page PDFs from HTML, and the checks that
enforce them. Bring any fonts.

![Three looks built on the same rules](preview.png)

Three books, three sets of typefaces, three palettes. The same eleven rules
and the same checks underneath each one.

## Where this came from

Three travel books, built with an AI coding agent over a long back-and-forth:
an anniversary guide to a hotel in South Tyrol, four days of galleries in
London, and a Formula 1 trip to Spain. Each went through rounds of feedback
from the person they were for.

"Some of the text lines up in different spots." "Did we lose the outfit
details?" "Why do some of the tan boxes reach further left than the dividing
lines?" "It seems like there's more space between the second and third line
than between the first and second."

The useful move was never to fix the page that was pointed at. It was to ask
what kind of fault had been described, and write the check that finds every
instance of it. This repo is those checks, the rules they add up to, and the
three books rebuilt on them.

## The rules

Short versions. `reference/rules.md` has the reason, the CSS and the check
for each.

1. **One grid.** A label starts at one x and a value at another, on every
   page. Text inside a box steps in by one padding.
2. **Two edges.** Rules, panels and frames start and end on the column. Only
   a callout runs wider, and it bleeds by exactly what it pads back in.
3. **Whole pixels, down the page.** A line pitch of 13.71px renders as gaps
   of 14, 13, 14. So every vertical measure is a whole number.
4. **One line, one baseline.** A label a pixel above its value is a fault.
5. **Centre on the letters.** Text in a filled box is centred on its
   capitals, which is what the eye measures.
6. **Density changes rhythm, never size.**
7. **The same furniture on every page.**
8. **One rule, not two; full, or empty on purpose.**
9. **Type stays type.** Fonts that are not static TrueType go into the PDF
   as drawn shapes and come out rough at the edges.
10. **Every face has one job, every size has a name.**
11. **Nothing lost, nothing moved.**

None of them names a typeface. That is the point: the fonts, the palette and
the signature pieces belong to a look, and `looks/README.md` shows what
changes between three of them and how to start a fourth.

## What is in here

```
looks/san-luis/           a 13-page book: content, components, stylesheet, fonts
looks/london/             four pages of a second look
looks/spain/              four pages of a third
samples/                  the three books as built, to look at without building anything
fixtures/rejected-draft/  a draft that passed every check of its day and was rejected on sight
scripts/                  the checks
reference/                the rules, the grid, the type notes, the traps, the method
SKILL.md                  the same material as an agent skill
```

People's names, phone numbers and booking references in the looks are
stand-ins. The places and plans are as they were made.

## The checks

| check | what it catches |
|---|---|
| `render.py` | a page overflows, so content is cut out of the PDF with no trace |
| `audit.py` | labels or values that do not share one left edge; a third edge; a type scale that has sprawled |
| `lint.py` | collisions, boxes that escape their rows, text wider than its column, tints clipped by a parent, bleeds whose text left the grid, rows of uneven height, text off-centre in a box, measures that are not whole pixels, doubled rules, figure labels that overlap |
| `consistency.py` | running heads, feet or first lines at different heights on different pages; pages that are mostly empty |
| `pdffonts` | a face nobody chose; type written into the PDF as shapes |
| `leading.py` | line gaps that differ inside a paragraph; baselines that nearly meet |
| `coverage.py` | a word in the source never made it into the book |
| `refdiff.py` | type has moved since the build somebody approved |

`check.py` runs all of them from one config file.

## What the checks cannot tell you

The first worked example written for this repo passed every check that
existed at the time. It was shown to the person whose feedback the checks were
built from, and the answer was that it looked sloppy: the alignment, the
spacing, the things the checks were supposed to be about.

![The rejected draft beside a page of the San Luis book](reference/rejected-vs-approved.png)

It was right to reject it. The pages were half empty. Every tinted band was
clipped flush against its own text by a parent with `overflow:hidden`. Rows
were three different heights. Rules doubled up. None of that moved a label
off its axis, so none of it was measured.

So that draft is kept, unfixed, in `fixtures/rejected-draft/`, and five checks
were written from it. They fail on the draft and pass on the books.

The rounds after that went the same way at a smaller scale. A panel a few
millimetres wider than the rule beneath it. A paragraph with half a pixel more
space after its second line. Type that looked jagged in one viewer. Each one
became a rule and a check, and each time the three approved originals turned
out to have the fault too.

That is the method, including the part where it is uncomfortable. Passing
means nothing here is measurably wrong. It does not mean the page is good.
The checks hold the ground a person has already won; they do not replace the
person.

## Quick start

```bash
pip install playwright fonttools brotli pillow pymupdf && playwright install chromium
# pdffonts comes from poppler:  apt install poppler-utils | brew install poppler

cd looks/san-luis
python3 build.py
python3 ../../scripts/check.py check.json
```

That builds the 13-page book, writes `book.pdf`, page images and a contact
sheet, and runs the checks. Each look keeps its fonts and their licences in
its own `fonts/` folder, so it builds the same on any machine.

```bash
python3 scripts/selftest.py
```

builds everything and asserts that the three looks pass and the rejected
draft fails, for the reasons it should.

## Making your own

`looks/README.md` has the steps. The short version: copy the closest look,
replace the content, choose your own faces (one job each, static TrueType,
converted with `scripts/make_ttf.py` if they are not), set the tokens at the
top of the stylesheet, point `check.json` at your selectors, and build four
pages before you build forty.

## Licence

The rules, scripts, stylesheets and docs are MIT licensed: see `LICENSE`.

The fonts are not part of that. Each keeps its own licence, in its look's
`fonts/` folder, with a `NOTE.txt` saying where each file came from. The TeX
Gyre fonts in the London and Spain looks were converted to TrueType outlines
and renamed, as the GUST Font License asks of modified versions.

Made by [hijinx](https://hijinx.studio).
