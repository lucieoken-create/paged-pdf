# The rules

Eleven rules. None of them names a typeface or a colour. A look chooses
those; the rules are what the three looks in `looks/` have in common, and
they hold for any fonts you bring.

Each rule came from something a person said while looking at a page
(`feedback-to-check.md` has the sentences), and each has a check that
measures the rendered page or the finished PDF. A rule without a check is a
preference, and preferences do not survive the next edit.

All of the checks run from one config: `python3 scripts/check.py check.json`.

## Alignment

### 1. One grid

A label starts at one x. A value starts at another. Text inside a panel or a
frame steps in by one padding. Those are the only places a line of type may
start, on every page, in every component.

```css
--lbl:25mm; --gut:4mm; --val:29mm;   /* --val = --lbl + --gut */
--pad-box:5mm;                       /* the step-in, one value for every box */
```

Every label beside a value is the same `.row` component, so the grid is
written down once and cannot drift between components.

Check: `axes` in `check.json`. `audit.py` measures the rendered x of every
element on an axis and fails on more than one position.

### 2. Two edges

Rules, panels, frames, strips, tickets and cards start and end on the column.
One kind of box may run wider: the one that says "stop and read this". It
bleeds out by exactly what it pads back in, so its text does not move.

There is never a third edge. A panel that bleeds 3.5mm beside a callout that
bleeds 5mm is two decisions where the reader expected one.

```css
.callout{ margin-inline:calc(-1 * var(--inset));
          padding:11px var(--inset) 11px var(--bleed);
          border-left:var(--rulew) solid var(--gold); }   /* --inset = --rulew + --bleed */
```

Check: `max_edges` (2, or 1 for a look where nothing bleeds) counts the
distinct left and right edges of every full-width tint and rule.
`lint.py` adds `bleed-misaligned` (the tint ran wider and took the text with
it), `outside-type-area` (something bleeds that was never declared) and
`clipped` (a bleed cut off by a parent before it reaches the page).

## Rhythm

### 3. Whole pixels, down the page

Every line-height, vertical margin, vertical padding and fixed height is a
whole number of px. In print 1px is 0.75pt.

A size in points with a unitless line-height gives a line pitch that is a
fraction of a pixel: 13.71px, say. The renderer puts each baseline on a whole
pixel, so a paragraph comes out with gaps of 14, 13, 14, 14, 13. Half a
pixel, every other line.

```css
--lh-body:15px; --sp-row:5px; --sp-blk:11px;
```

Check: `off-grid` in `lint.py` finds the cause in the page. `leading.py`
reads the finished PDF and fails any column of text whose line gaps differ.

### 4. One line, one baseline

Text that reads as one line shares one baseline: a label and its value, a
time and its plan, the two ends of a running head, a title and the ghost
numeral behind it. Text on different lines is clearly apart. One or two
pixels out is neither, and it is what a label beside a value looks like when
each was positioned on its own.

Rows are top-aligned, both sides take the same line-height, and the label
face is given the text face's ascent and descent:

```python
fonts.aligned_face("Label", "YourSans-Bold.ttf", 700, 6.8,
                   like="YourText-Regular.ttf", like_pt=8)
```

Check: the near-miss test in `leading.py`. It lists every pair of
side-by-side text whose baselines are 1 or 2 pixels apart.

### 5. Centre on the letters

A line of text in a filled box is centred on its capitals: the space above
the cap height equals the space below the baseline. The line box is not what
the eye measures. Items along a strip are spaced evenly from edge to edge.
Rows with the same number of lines are the same height.

Check: `off-centre` and `uneven-rows` in `lint.py`.

### 6. Density changes rhythm, never size

A page that will not fit gets less air: a tier class that redefines
`--lh-body`, `--sp-row` and `--sp-blk`, in whole pixels, and nothing else. It
never touches a font size, and never the running head or foot.

Check: the type inventory in `audit.py` (a size nobody declared shows up
there), and `consistency.py` (a tier that moved the furniture shows up
there).

## The page

### 7. The same furniture on every page

The running head, the foot and the first block sit at the same height on
every page. The first block has no top margin. Margin only: zero its padding
too and every panel that opens a page loses its top inset.

Check: `consistency.py`.

### 8. One rule, not two; full, or empty on purpose

Two rules a few pixels apart with nothing between them read as a mistake,
even when each is a legal border. If an ornament needs a rule, put it on the
rule that is already there.

A page is at least 60 percent full unless somebody decided otherwise. A
closing block pinned to the bottom counts as a decision.

Check: `double-rule` in `lint.py`; `min_fill` in `check.json`.

## Type

### 9. Type stays type

Every font file is a static font with TrueType outlines, and every weight or
slant on the page has a file behind it. Anything else still renders, and goes
into the PDF as drawn shapes instead of type: most `.otf` files, every
variable font, a bold or italic the browser had to fake, and anything with
`-webkit-text-stroke`. Shapes are not hinted. They come out rough at the
edges in some viewers and on some printers, and nothing in the stylesheet
shows it.

`scripts/make_ttf.py` converts an OpenType/CFF or variable font. Read the
licence first.

Check: the fonts step of `check.py` fails on any Type 3 font and on any face
that is not in the expected list.

### 10. Every face has one job, every size has a name

Write the faces and their jobs at the top of the stylesheet. Declare every
font size and every tracking step once, as a token. No `em` multipliers on
font-size. List every non-ASCII character the copy uses against the face that
has to carry it, so a missing arrow stops the build instead of pulling in a
font nobody chose.

Check: the type inventory and `max_sizes` in `audit.py`;
`fonts.require_glyphs` at build time.

## Content

### 11. Nothing lost, nothing moved

Every word of the source is in the PDF. A page that overflows loses content
with no trace, so overflow is checked first and stops everything else. Once a
person has approved a build, every line of type stays where it was unless
somebody meant to move it.

Check: `render.py` (overflow), `coverage.py` (`source`), `refdiff.py`
(`reference`).

## What a look may change

Anything the rules do not name.

| a look chooses | the rules fix |
|---|---|
| the faces, and which job each one does | that each has one job and a real file per weight |
| palette, light and dark pages | nothing |
| sizes and tracking steps | that each is a token |
| `--val`, `--pad-box`, margins, the line pitch | that there is one of each, in whole pixels down the page |
| whether anything bleeds, and by how much | that only one kind of box does |
| its signature pieces: tickets, driver cards, a chapter panel | that they sit on the grid and the column like everything else |

## What passing means

That nothing these rules measure is wrong. Not that the page is good. A draft
can sit on one grid, overflow nowhere and embed the right fonts, and still be
flat and careless: `fixtures/rejected-draft/` did. The loop ends with a
person looking at the pages.
