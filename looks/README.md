# Three looks, one set of rules

A look is everything the rules leave open: the faces, the palette, the sizes,
and a few signature pieces. Each folder here is a complete, buildable book
with its own fonts and its own `check.json`. All three share `scripts/` and
pass the same checks.

They are worked examples, not templates to fill in. Use one as a starting
point, or read two side by side to see what changes between looks and what
does not.

| | san-luis | london | spain |
|---|---|---|---|
| pages | 13, a whole book | 4 | 4 |
| mood | alpine, calm | gallery ticket stub | race weekend |
| Display | Young Serif | TG Pagella bold + italic | Lora medium + italic |
| Text | Work Sans | IBM Plex Sans | IBM Plex Sans |
| Sign (labels, heads) | National Park | TG Heros | TG Heros Condensed |
| Data | Geist Mono | Space Mono | Space Mono |
| body text | 8pt on 14px | 8pt on 14px | 8pt on 15px |
| edges | 2: callouts bleed | 1: nothing bleeds | 2: callouts bleed |
| signature pieces | chapter panel, hike cards with an elevation profile, contents page | tickets with a stub, numbered entries, checker on the foot rule | chapter panel with a trip progress bar, a dark page, driver cards |
| worth reading for | density tiers; a full book's worth of components on one row | boxes and tickets that stay on the column; converted fonts | a dark page made only of colour tokens; text aligned to a tile |

What is the same in all three: one label axis and one value axis at 29mm, one
row component, whole-pixel rhythm, the running head and foot at the same
height on every page, static TrueType fonts, and a `check.json` that says
which selectors sit on which axis.

People's names, phone numbers and booking references are stand-ins. The
places, hotels and plans are real.

## Build one

```bash
cd looks/spain
python3 build.py
python3 ../../scripts/check.py check.json
open out/contact.png
```

## Start your own

1. Copy the look closest to what you want. Keep `scripts/` where it is.
2. Replace the content in `build.py`. It is plain Python data, apart from the
   markup, so moving a block to another page never touches the stylesheet.
3. Choose your faces in `SPECS`: one job each. Put the files in `fonts/` with
   their licences. If a file is an `.otf` or a variable font, convert it with
   `scripts/make_ttf.py` first (rule 9 in `reference/rules.md` says why).
4. List every non-ASCII character your copy uses in `GLYPHS`, against the
   face that has to carry it.
5. Point `fonts.aligned_face` at your label face and your text face, so a
   label and its value land on one baseline.
6. Set the tokens at the top of `style.css`: palette, sizes, tracking, the
   line pitch. Change the values, not the structure.
7. Update the selectors in `check.json` to match your components.
8. Build four pages first: the cover, the densest page, the odd one out and
   one page of cards or lists. Get a yes on those before building the rest.
   The London and Spain looks are exactly those four pages.
9. Run the checks, fix causes, look at the contact sheet, show a person.

## Rebuilding a book somebody already approved

Each of these was rebuilt from a finished PDF. `reference/feedback-to-check.md`
describes the method: read positions, sizes and colours out of the PDF, build
to them, and compare with `scripts/refdiff.py` until the lines sit where they
sat. Then apply the rules, which will move some of them on purpose.

That last step is worth knowing about in advance. All three approved PDFs
had uneven line gaps, labels a pixel off their values and a third edge. They
were approved anyway, because larger faults were in the way at the time.
