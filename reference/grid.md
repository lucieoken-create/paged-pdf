# The grid, the two edges, and the arithmetic of a bleed

## One grid

A book has one label column and one value axis. Every component that shows a
label beside a value uses them.

```css
--lbl:25mm;   /* width of the label text */
--gut:4mm;    /* gutter */
--val:29mm;   /* the value axis. Must equal --lbl + --gut. */
```

The failure is not dramatic. Four components each pick something sensible
(24mm here, 27mm plus padding there, a flex basis somewhere else) and the
page reads as slightly unresolved. Nobody can point at it. Everybody can see
it.

### Where the gutter lives decides where the value starts

```css
/* wrong: the gutter is taken out of the label box, so the value starts
   at --lbl, 4mm left of where a table column would put it */
.row .k { flex:0 0 var(--lbl); padding-right:var(--gut); }

/* right: the box is --val wide with the gutter as padding inside it,
   so the text gets --lbl and the value starts on --val */
.row .k { flex:0 0 var(--val); padding-right:var(--gut); }
```

Both read as correct in the stylesheet. This is why the check measures the
rendered page.

### One component, not several aligned ones

In `looks/san-luis`, facts, contacts, day plans, the rows inside a hike card
and the rows inside a tinted panel are all the same `.row`. A schedule is the
row with a time for a label. Across the looks, variants change the rule
style or the label's colour and nothing else:

```css
.rows.dotted .row + .row{ border-top-style:dotted; }
.rows.plain  .row + .row{ border-top-color:transparent; }   /* same rhythm, no line */
```

The grid cannot drift between components when there is one component.

### The third place a line may start

Text inside a panel or a frame cannot start on the column edge: it would
touch the box. It steps in by `--pad-box`, one value for every box in the
book. The values inside the box do not step in. They stay on the value axis,
so the label column is narrower inside a box and the value column lines up
with every row above and below it.

```css
.panel{ padding:8px var(--pad-box); }
.panel .row .k{ flex-basis:calc(var(--val) - var(--pad-box)); }
```

### Prove it

In `check.json`:

```json
"axes": {
  "label": ".row .k:not(.panel .k):not(.box .k), .callout h4, .day .kick, .day h2",
  "inset": ".chap h2, .chap .desc, .panel .k, .box .k, .box h4",
  "value": ".row .v, .driver .name, .driver p"
}
```

An axis is a role, not a component. Everything that should begin at the same
x belongs to the same axis: row labels, callout titles, day titles. In the
San Luis book that is 120 elements on the label axis and 81 on the value
axis, each at one position.

## Two edges

Look at any page and find every horizontal rule and every tinted or framed
box. Their left ends should make one vertical line, and their right ends
another: the column. One kind of box may run wider, and then there are two
lines each side. Never three.

The original of every book here had three. A callout bled 5mm, a tinted strip
bled 3.5mm, and the rules stopped at the column. Each was reasonable alone.
Together the tan boxes "reach further over than the dividing lines", which is
how it was reported.

So choose which box is allowed out. In two of the looks it is the callout,
because a callout says "stop and read this" and a wider box says the same
thing. In the London look nothing bleeds at all.

```json
"bleed": ".callout",
"max_edges": 2
```

`audit.py` counts the distinct left and right edges of every full-width tint
and rule on the page. A rule nested inside a framed box is not counted: it
answers to its frame.

### The right edge has a trap of its own

Tracking adds space after every letter, including the last. A right-aligned
label in tracked capitals therefore stops short of the edge by one tracking
step: about a pixel, which is enough. Pull it back by that much.

```css
.rh span:last-child{ margin-right:calc(-1 * var(--tr-1)); }
```

## The arithmetic of a bleed

The text inside a bleeding box must still begin on the column edge. So the
box bleeds out by exactly as much as it pads back in.

### A box with a bar down its left side

```css
--bleed:14px;   /* how far the tint runs past the column */
--rulew:6px;    /* the accent bar */
--inset:20px;   /* = --rulew + --bleed */

.callout{
  margin-inline: calc(-1 * var(--inset));
  padding-left:  var(--bleed);
  padding-right: var(--inset);
  border-left:   var(--rulew) solid var(--gold);
}
```

Walk the left edge: the box starts at -20px, the bar takes 6px and ends at
-14px, the padding takes 14px and ends at 0. The text starts on the column
edge and the tint runs 20px wider. On the right there is no bar, so the
padding is the whole inset.

### A box with no bar and no border

Nothing to subtract: `margin-inline: calc(-1 * var(--bleed))` and
`padding-inline: var(--bleed)`.

### A box with a hairline all the way round

Subtract the border as well: bleed by `--bleed + --bw`, pad by `--bleed`.
The same goes for a frame that stays on the column: its padding is
`--pad-box - --bw`, or its text sits one hairline off the inner axis, which a
person will not consciously see and `audit.py` will.

### The parent must not clip

A bleed only works if nothing between the box and the sheet has
`overflow:hidden`. Put that on the type area and every tint is cut off flush
against its own text, exactly as if it had never bled. The box still measures
as bleeding, so a check that looks at geometry alone passes. `lint.py` reports
this as `clipped`.

### Prove it

`bleed-misaligned` fires when a declared bleed's first text no longer starts
on the column edge. `outside-type-area` fires when something bleeds that was
never declared. `clipped` fires when a bleed never reaches the page.
