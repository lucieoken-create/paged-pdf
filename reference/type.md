# Type: faces, sizes, rhythm, baselines, files

Nothing here depends on which typefaces you use. The three looks use eleven
between them.

## Each face has one job

From `looks/spain/style.css`:

```
Sign      TG Heros Condensed   labels, headings, running head and foot,
                               chapter and cover titles. Caps.
Display   Lora                 day titles (medium) and one aside voice (italic)
Text      IBM Plex Sans        every sentence in the book
Data      Space Mono           times, phone numbers, standings, page numbers
```

Write this block at the top of the stylesheet and keep it true. The roles
are the stable part: Display, Text, Sign, Data, and sometimes a Note voice.
Which family fills each role is the look. If you cannot say in a short
phrase what a face is for, it should not be there.

## Sizes and tracking are tokens

Every size in the book is declared once and referred to by name.

```css
--fs-micro:6.3;  --fs-label:6.8;  --fs-data:7;  --fs-small:7.4;  --fs-body:8;
```

The rule is not "use few sizes". A book with a cover, chapter openers, cards
and a chart needs more than a handful, and each look here has sixteen or
seventeen. The rule is that each one is written down where it can
be seen and argued with.

What breaks this is the fractional multiplier: `font-size:.92em` on one span
and `.94em` on another, until there are eleven sizes between 8 and 10 points
and none of them was chosen. `audit.py` prints every face, weight and size in
use on the rendered page. Read the list. Anything you do not recognise is a
size that got in sideways.

Tracking works the same way: six steps, `--tr-1` to `--tr-6`, and no one-off
`letter-spacing` values on labels.

## Rhythm is in whole pixels

Sizes are in points because that is how type is specified. Everything that
stacks is in pixels, and whole ones.

```css
--lh-body:15px; --sp-row:5px; --sp-blk:11px;
```

8pt type is 10.67px. A unitless line-height of 1.3 makes the pitch 13.87px.
The renderer rounds every baseline to a pixel on its own, so the gaps in a
four-line paragraph come out 14, 14, 13, 14. A reader who is sensitive to
this will tell you there is "more space after the second line", and they
will be right by half a pixel.

The same goes for every margin, padding and fixed height down the page: a
block that starts at 412.4px shifts everything inside it by a rounding. Keep
millimetres for the horizontal grid, where nothing accumulates.

`lint.py` reports `off-grid` for any fractional line-height, block top or
block height. `leading.py` measures the result in the PDF.

## Density tiers change rhythm only

```css
.tight   { --sp-row:5px; --sp-blk:11px; --lh-body:14px; }
.tighter { --sp-row:4px; --sp-blk:8px;  --lh-body:13px; }
.tightest{ --sp-row:3px; --sp-blk:7px;  --lh-body:13px; }
```

1. A tier never touches font-size. A page that will not fit gets less air or
   less copy. Shrinking the type is the move that compounds: the next page
   does it too.
2. A tier never touches page furniture. If the running head's bottom margin
   is `var(--sp-blk)`, a tighter page starts its first line higher than its
   neighbours. Furniture gets its own token.
3. The first block on a page has no top margin, declared last so it beats
   everything: `.body > :first-child{ margin-top:0; }`. Zero the margin only.
   Zero the padding as well and every panel that opens a page loses its top
   inset.

`consistency.py` finds all three.

## A label and its value share a baseline

A label is usually a different face, at a different size, from the value
beside it. Give both the same line-height and top-align the row, and they
still land a pixel apart, because each face has its own ascent and descent
and the browser rounds each to whole pixels before it places the line.

Two things fix it for good.

```css
.row{ display:flex; align-items:flex-start; }
.row .k{ line-height:var(--lh-body); font-family:'Label','Sign',sans-serif; }
```

```python
# the label face again, under a second name, with the text face's
# vertical metrics as the browser will round them
face_css += fonts.aligned_face("Label", "YourSans-Bold.ttf", 700, 6.8,
                               like="YourText-Regular.ttf", like_pt=8)
```

Now a row is a whole number of lines tall whichever side wraps, and the
first line of each side sits on the same pixel. Do the same for any other
face that sits beside body text: the Spain look does it for the mono times
in a schedule.

Why not `align-items:baseline`? It aligns the first baselines and lets the
row's height depend on which side is taller, so rows with the same number of
lines come out different heights.

A second face inside a line is a different problem. A phone number in a mono
face or an arrow from a face that has one will make that one line taller.
Give the span `line-height:0` and it rides on the line it is in.

One exception to shared baselines: a single line alone in its own filled
box, like a number in a coloured tile, is centred in the box on its
capitals. It cannot do that and sit on a neighbour's baseline as well, and
the box wins.

## Fonts come from files, and the files must be the right kind

A webfont that fails to load does not announce itself: the browser
substitutes and the page still renders. So faces are loaded from local files
and the build refuses to run when one is missing.

```python
SPECS = {
  "Display": [("Lora-Medium.woff2", 500, "normal"),
              ("Lora-Italic.woff2", 400, "italic")],
  "Sign":    [("TGHerosCnTT-Regular.ttf", 400, "normal"),
              ("TGHerosCnTT-Bold.ttf", 700, "normal")],
}
css = fonts.require(SPECS)      # stops the build if a file is missing
```

Keep the files beside the book with their licences and a note of where each
came from, as each look's `fonts/` folder does.

### Static TrueType, or it is not type any more

Chromium's PDF writer embeds one kind of font as real type: a static font
with TrueType outlines. Give it anything else and the page looks right on
screen, and every letter goes into the PDF as a drawn shape (a Type 3 font).
Shapes are not hinted. Some viewers and printers render them rough at the
edges, and it reads as "the fonts look jagged".

What trips it:

- an OpenType/CFF font, which is most `.otf` files
- a variable font, where one file holds every weight (many webfont `.woff2`
  files are this: the 400 and the 700 are the same file twice)
- a weight or slant with no file behind it: `font-weight:700` on a one-weight
  face, or italic without an italic file
- `-webkit-text-stroke`, used to thicken a face

What to do:

- use the foundry's static `.ttf` files, or static `.woff2` instances, when
  they exist
- otherwise convert: `python3 scripts/make_ttf.py in.otf out.ttf --family "New Name"`,
  or `--axis wght=500` to pin a variable font. Read the licence first. A
  conversion is a modified font, and some licences ask for a new name.
- ask only for weights you have. If a title wants to be heavier than the
  one weight a face has, that is a different face, not a setting.

`pdffonts book.pdf` lists what is embedded. `check.py` fails on any Type 3
font unless `check.json` says `"allow_type3": true`.

### Glyph coverage

A face can be present and still lack one character. The right arrow (U+2192)
is missing from Young Serif, Crimson Pro, Lora and Space Mono. The browser
fills the gap from an unrelated font and it is invisible on screen.

List every non-ASCII character the copy uses, by the face that has to carry
it:

```python
GLYPHS = {"Text": "—’·→à", "Sign": "·’–+&/", "Data": "–~+·", "Display": "–·"}
for family, chars in GLYPHS.items():
    fonts.require_glyphs(SPECS, chars, only=family)
```

When a character is missing from a face you want to keep, wrap it in a span
bound to a face that has it, at the size it inherits (not `.94em`: that is a
new size), and with `line-height:0`. The fonts step of `check.py` fails on
any face outside the expected list, which is the last place a substitution
can hide.
