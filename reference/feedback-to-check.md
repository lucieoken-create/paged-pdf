# Turning design feedback into a check

The method behind this repo. It is worth more than any one script.

## The move

When someone looks at a document and says something is wrong, there are two
things you can do.

The first is to fix what they pointed at. It is fast and feels responsive, and
it leaves the document as fragile as it was. The same fault turns up on a
different page next round, and the person giving feedback starts to feel that
they are the quality process.

The second is to ask what class of fault has just been described, and write
something that makes the whole class visible from now on. That is slower once
and free afterwards. It also changes what the feedback is for.

## Eleven cases

Each of these happened, and each produced something in `scripts/`. They are
in the order they came up, which is also roughly largest to smallest: the
first is millimetres, the last is half a pixel.

### "Some of the text is lining up in different spots"

One screenshot of one page. The class: components computing their own column
widths. Four of them were, by four routes: a flex basis, a table column, a
padding-based indent and a hard-coded millimetre value.

Became `audit.py`: measure the rendered x of every label and every value,
group them, fail on more than one position per axis. The fix was to collapse
the components into one shared row, so the grid has a single expression.

### "Do you have consistent font rules, for body, headers and so on?"

Not a bug report at all. The class: an unmanaged type scale. There were
eleven sizes within a point and a half of each other, produced by fractional
`em` multipliers and by density tiers that redefined font-size.

Became the type inventory in `audit.py`. The fix was to delete the
multipliers and make density tiers change vertical rhythm only.

### A screenshot of two labels sitting on top of each other

The class: absolutely positioned children escaping their parent's box. One
label had wrapped to two lines and landed on the row below.

Became `lint.py`, comparing every pair of painted text boxes on a page. The
fix was not to pad the row. It was to delete the component and move all
fifteen of its lists onto the shared row.

### "I want this crisp, polished, consistent between elements, headers, footers"

No specific fault named. The class: page furniture drifting. One page started
its first line seven pixels lower than the others, because a card's top
margin applied when it happened to be first on the page.

Became `consistency.py`.

### "Did we lose the outfit details though?"

The worst one, because the document had got better-looking at the moment it
got worse. A line about what to wear had been cut to make a page fit, which
disconnected an outfit from the place it was for.

Became `coverage.py`: every word in the source appears in the PDF, or is
listed and accounted for out loud.

### "I don't like what you rebuilt. It looks sloppy."

By this point there were six checks, and a new worked example was written
for this repo. It passed all six. It was presented as proven.

![The rejected draft beside the approved book](rejected-vs-approved.png)

The reply was that the alignment and spacing were off, which is to say the
things the checks existed for. And it was true:

| what was wrong | why nothing caught it | what it became |
|---|---|---|
| pages 30 to 50 percent full | slack was reported, never judged | `min_fill` in `consistency.py`, set from the approved books |
| every tint cut off against its text | the type area had `overflow:hidden`; boxes still measured as bleeding | `clipped` in `lint.py` |
| rows of three different heights | a badge inflated the lines it sat in | `uneven-rows` |
| band text against the top of its band | a reset rule had zeroed the padding | `off-centre` |
| pairs of rules a few millimetres apart | each was a legal border | `double-rule` |

The draft is kept, unfixed, in `fixtures/rejected-draft/`. `selftest.py`
asserts that it still passes the checks it passed that day and fails these
five.

Two things came out of that round beyond the checks.

A check suite describes the faults you have met. It says nothing about the
ones you have not, and a document can be faultless by every measure you own
and still be poor. Saying "all checks passed" as if it meant "this is good"
was the real error.

And the approved work is a better specification than any rule. The San Luis
book in this repo was rebuilt from the PDF that was signed off, and
`refdiff.py` exists to hold a build to an approved one, line by line.

### "Why do some of the tan boxes reach further left than the dividing lines?"

The rebuilt book, now faithful to the approved one, and so carrying its
faults. The class: a third edge. Callouts bled 5.1mm past the column, tinted
strips bled 3.5mm, and rules stopped at the column. Three left edges on one
page.

The answer to "is that a stylistic choice?" was that one of them was. The
callout runs wide because it says stop and read this. The strip ran wide
because nobody had decided it should not.

Became `--max-edges` in `audit.py`. Run against the three approved PDFs it
found the same thing in every one.

### "The fonts seem a bit glitchy. They look jagged on the edges."

Not reproducible on the machine that built the file, which is the worst kind
of report. The class, as far as it could be pinned down: type that is not
type. `pdffonts` showed the title face embedded as Type 3: drawn shapes,
because the stylesheet asked for a bold the font file did not have and the
browser faked one. In the other two books almost every face was Type 3,
because the files were OpenType/CFF or variable.

Became a failure in the fonts step of `check.py`, and `make_ttf.py` to
convert what cannot be replaced.

### "It seems like there's more space between that line and the next than between the first and second"

Two paragraphs named, half a pixel each. The class: a line pitch that is a
fraction of a pixel, rounded one baseline at a time. Measured in the PDF,
the gaps were a mix of 13 and 14 in one paragraph and 14, 15, 14 in the
other.

Became `leading.py`, which reads baselines out of the finished PDF, and
`off-grid` in `lint.py`, which finds the fractional measure that causes it.
The fix was not to the two paragraphs. It was to put every vertical measure
in the book on whole pixels.

### "Why are things not centred in the boxes? That one is a little too close to the top."

Two faults in one strip. Four items sat in equal columns, each left-aligned
in its column, so the space after a short item was wider than after a long
one and the row read as lopsided. And two strips that should have matched
were 24px and 25px tall, from the rounding in the case above, which put the
text a pixel high in one of them.

Held by `off-centre` in `lint.py`, which measures from the top of the
capitals to the baseline because a line box is not what anybody sees, and by
`off-grid`. The fix was to space the items evenly from edge to edge and give
the strip a height in whole pixels.

### A fault nobody had named yet

While measuring baselines for the leading check, the label and the value in
most rows turned out to sit one pixel apart. Nobody had reported it. "I still
see some uneven gaps" may have been this.

Became the near-miss test in `leading.py`: any two pieces of text side by
side whose baselines are one or two pixels apart. And `fonts.aligned_face`,
which gives the label face the text face's vertical metrics so the two
cannot disagree. The three approved PDFs had 11, 92 and 100 such pairs.

## Rebuilding a book somebody already approved

All three looks here were rebuilt from finished PDFs, not from their old
stylesheets. It is a good way to start from work you trust.

1. Read the PDF, do not eyeball it. With PyMuPDF, dump every span (face,
   size, colour, left edge, baseline) and every drawing (rectangles, rules,
   paths) for the pages you care about.
2. Work out what is not written down. Tracking is the measured width minus
   the font's natural width, divided by the number of letters. Opacity
   applied to a group does not show on the shapes inside it, so sample the
   rendered pixels for colours.
3. Convert points to pixels (divide by 0.75) and round. The numbers will
   mostly be whole, which tells you what the original author meant.
4. Build to those numbers, then compare with
   `python3 scripts/refdiff.py approved.pdf book.pdf`. Iterate until the
   lines sit within a point of where they sat.
5. Now run the full checks. They will find faults in the approved work.
   Fix them, on purpose, and tell the person which lines moved and why.

## How to run this with someone

1. Show the contact sheet, so they can see every page at once.
2. Ask for reactions, not diagnoses. "This feels off" is better input than
   "increase the margin": the diagnosis is yours to make and theirs to
   confirm.
3. Name the class before touching the page.
4. Ask whether a check you already have should have caught it. If so, that
   check is broken, and fixing it comes first.
5. Otherwise write the check and watch it fail on the current build.
6. Fix the cause, not the instance. If the fix is a special case, the cause
   is still there.
7. Re-run everything, then look again yourself before showing it again.
8. When they say yes, keep that PDF. It is now the reference.

## What this buys

The feedback changes. Read the eleven cases again in order: millimetres,
then a missing sentence, then pages that were half empty, then one pixel,
then half of one. Each round the checks held everything already won, so the
person's attention could go to the next smallest thing. That is what it
looks like when this works. It does not end with no feedback. It ends with
feedback about things nobody could have seen before.
