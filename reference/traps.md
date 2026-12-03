# Traps

Browser, CSS and PDF behaviour that will cost you an afternoon each. All of
these were found the expensive way.

## `overflow:hidden` on the type area clips every bleed

It seems like the safe choice: content that runs long gets cut instead of
spilling onto the footer. But it also cuts every tint that bleeds past the
column, flush against its own text. The page looks as if the bleed was never
written, and `getBoundingClientRect()` still reports the box at its full
width, so geometry checks pass.

Leave the type area unclipped and let the sheet clip at the paper edge.
`render.py` finds vertical overflow by measurement, so nothing needs hiding.

## A custom property is resolved where the declaration sits

```css
body { line-height: var(--lh-body); }     /* resolved here: 15px */
.tighter { --lh-body: 13px; }             /* changes nothing below */
```

Every page inherits the computed `15px`, not the expression. The tier class
redefines a variable that nothing underneath reads. Declare
`line-height: var(--lh-body)` on the element that carries the tier class, or
below it.

The symptom is a density tier that tightens the gaps between blocks and
leaves the leading alone, so pages overflow by a line or two and nobody can
see why.

## A reset that zeroes padding flattens the first block

```css
.body > :first-child { margin-top:0; padding-top:0; }   /* do not */
```

The intent is good: every page should start at the same height. But a filled
panel that opens a page loses its top inset and its text sits against the
edge. Zero the margin only, and handle the one component that draws a top
rule by name.

## Overflow leaves no trace in the PDF

A page that overflows does not grow. Content past the bottom is cut, and the
PDF holds no evidence it was ever there. You can only find it in the browser,
before the PDF exists.

Two measurements, and the second is the one people miss:

```js
let over = page.scrollHeight - page.clientHeight;
if (body) over = Math.max(over, body.scrollHeight - body.clientHeight);
```

The type area is usually `flex:1` inside a fixed-height sheet with the footer
below it, so content runs out of it and over the footer without the sheet
growing. `scrollHeight` reports that whether or not the element clips.

## Slack cannot be read from `scrollHeight`

`scrollHeight` never reads less than `clientHeight`, so their difference is
zero on every page that fits. Measure the gap from the bottom of the last
block to the bottom of the type area. A closing block pinned to the bottom
with `margin-top:auto` makes a page read as full; that is correct, it was
placed there.

## Absolutely positioned children escape their parent's box

```css
.row b { position:absolute; left:0; width:25mm; }   /* do not */
```

Fine until the label wraps to two lines. Then it hangs below the row and
lands on the row beneath, and the row's own box never grew, so no
parent-and-child geometry shows it. Only the painted rectangles do, which is
why `lint.py` compares every pair of text boxes on a page.

The fix is not a taller row. Put the label in the flow of the shared row,
where it cannot escape anything.

## An inline badge taller than the line inflates its row

A small tag set as `inline-block` with its own padding makes the line box
taller wherever it appears. Rows with a tag come out two or three pixels
taller than rows without, and a list that should tick evenly limps.
`lint.py` reports `uneven-rows`. Give the badge a line-height of 1 and
vertical padding that fits inside the row's leading.

## `table-layout:auto` drags the value axis off the grid

One wide first-column cell, a time written `3:00–5:00 approx.`, widens the
whole column and the value axis moves on that page only. Use
`table-layout:fixed` with an explicit `<colgroup>`, or do not use a table.

## CSS gradients rasterise, once per page

A `linear-gradient` background on a repeating element is rendered to a bitmap
in every page of the PDF. One checkerboard motif took a 17-page book from
900 KB to 8.4 MB, and its squares came out soft at the edges. Draw the
pattern as one inline SVG path with a sub-path per square: it reaches the PDF
as shapes with hard edges, and costs a few hundred bytes. Watch the PDF's
size between builds: a jump means something started rasterising.

## A line-height that is not a whole pixel

```css
p { font-size:8pt; line-height:1.3; }     /* 13.87px a line */
```

Nothing looks wrong in the stylesheet or the inspector. In the PDF the
baselines have each been rounded to a pixel, and the gaps between lines are
14, 14, 13, 14. The same happens one level up: a block whose top or height
is a fraction of a pixel shifts every line inside it by a rounding, so two
strips that should match come out 24px and 25px tall.

Give every line-height, vertical margin, vertical padding and fixed height a
whole number of px. `lint.py` reports `off-grid`; `leading.py` measures the
gaps in the finished PDF.

## Chromium writes some fonts into the PDF as drawings

A static TrueType font is embedded as type. An OpenType/CFF font, a variable
font, a faked bold or italic, and anything with `-webkit-text-stroke` are
written as Type 3 fonts: every letter a drawn shape. The page looks the same
on screen and in most viewers. In others the edges are rough, and the person
looking at it says the fonts are glitchy.

`pdffonts book.pdf` shows it in one command. `reference/type.md` has the
ways out; `scripts/make_ttf.py` is the usual one.

## A second face on a line makes the line taller

Put a mono phone number or a borrowed arrow glyph inside a line of body
text and that line's box grows by a pixel or two, because the second face has
different vertical metrics. The paragraph now has one gap larger than the
rest. Give the inline span `line-height:0`: it takes no leading of its own
and sits on the line it is in.

## `align-items:baseline` trades one fault for another

It does put a label and its value on one baseline. It also makes the row's
height depend on which side has the taller metrics, so rows come out a pixel
different from each other. Top-align the row, give both sides one
line-height, and fix the baseline in the font metrics instead
(`fonts.aligned_face`).

## Tracking adds space after the last letter

Letter-spacing is added after every glyph, including the final one. Centred
tracked text sits half a step left of centre; right-aligned tracked text
stops one step short of the edge. Balance centred text with a `text-indent`
of one step, and pull right-aligned text back with a negative right margin
of one step. `lint.py` knows that this trailing space is not ink and does
not report it as overflow.

## Almost touching is worse than touching or clear

A ghost numeral whose top just reaches the edge of its panel, a tile whose
bottom is one pixel above a baseline, a rule four pixels above another rule.
Each looks like an accident because it is one. Either line the two things up
exactly, or separate them by enough that nobody wonders. Crop the page at
four times size and look at every place two edges come near each other;
no check here finds all of these yet.

## Element screenshots pick up a sliver of the next page

A sheet is a fractional number of pixels tall (210mm is 793.7px), so a
screenshot of one page element includes a line of its neighbour. Clip to
whole pixels inside the sheet.

## `pdftotext` is not a picture of the page

- Letter-spaced text extracts with spaces between its characters. Compare
  text with whitespace removed.
- Absolutely positioned text extracts out of reading order.
- Opacity applied to a group does not show up as a property of the shapes in
  it. If colours in a rebuild will not match, sample the rendered pixels.

## Escaping swallows your own markup

Escape the author's text, then build the markup around it. Never escape a
string you have already put tags or entities into, or `&middot;` arrives on
the page as eight characters.

## Measure in print mode, after the fonts land

Call `emulate_media(media="print")` before measuring or you are measuring the
screen stylesheet. Wait a few hundred milliseconds after load so local
`@font-face` files are in; before that you get fallback metrics.
