#!/usr/bin/env python3
"""Is the space between lines the same all the way down a paragraph?

It should be impossible for it not to be. It happens all the time. A font
size in points and a unitless line-height give a line pitch that is a
fraction of a pixel: 9.87px type at 1.39 is 13.71px a line. The renderer
puts each baseline on a whole pixel, so the gaps come out 14, 13, 14, 14,
13. Half a pixel, every other line. Most people never see it. The ones who
do cannot stop seeing it.

This reads the finished PDF, because that is where the rounding has already
happened. On each page it takes every column of text in one face, size and
left edge, measures the distance between consecutive baselines inside each
paragraph, and fails the column if those distances are not all the same.

    python3 leading.py book.pdf
    python3 leading.py book.pdf --page 5 --all

It also looks for near-miss baselines: two pieces of text side by side whose
baselines are a pixel or two apart. Text on one line shares one baseline; text
on different lines is clearly apart. One pixel out is neither, and it is what
a label beside a value looks like when each was positioned on its own.

One kind of text is left out of that comparison: a line that sits alone in its
own filled box, like a number reversed out of a coloured tile. It answers to
its box, where lint.py's `off-centre` check holds it to the middle, and it
cannot be centred there and sit on a neighbour's baseline as well.

The cure is in the stylesheet, not the paragraph: give every line-height,
and every vertical margin and padding, a whole number of pixels (1px = 0.75pt
in print). lint.py reports the cause as `off-grid`; this reports the effect.

Needs PyMuPDF (pip install pymupdf).
"""
import argparse
import sys


def columns(page):
    """Every run of lines that share a face, a size and a left edge, with the
    gaps between consecutive lines of the same paragraph. A gap wider than a
    line and three-quarters is a break between paragraphs or rows, not leading."""
    spans = []
    for block in page.get_text("dict")["blocks"]:
        for ln in block.get("lines", []):
            for sp in ln["spans"]:
                if sp["text"].strip():
                    spans.append((round(sp["bbox"][0], 1), sp["origin"][1], sp["font"],
                                  round(sp["size"], 1), sp["text"].strip()))
    lines = {}
    for x, y, font, size, text in spans:
        key = (round(y, 1), font, size)
        if key not in lines or x < lines[key][0]:
            lines[key] = (x, y, font, size, text)
    cols = {}
    for r in lines.values():
        cols.setdefault((r[2], r[3], round(r[0])), []).append(r)
    out = []
    for (font, size, x), rows in cols.items():
        rows.sort(key=lambda r: r[1])
        gaps, first = [], None
        for a, b in zip(rows, rows[1:]):
            g = b[1] - a[1]
            if 0 < g < size * 1.75:
                gaps.append(round(g, 2))
                first = first or a
        if len(gaps) >= 2:
            out.append((first, gaps))
    return sorted(out, key=lambda c: c[0][1])


def lone_boxes(page, spans):
    """Filled boxes that hold exactly one line of text. Returns the set of
    (x0, baseline) of the text inside them."""
    area = page.rect.width * page.rect.height
    boxes = []
    for d in page.get_drawings():
        r = d["rect"]
        if d.get("fill") is None or r.width < 8 or r.height < 8:
            continue
        if r.width * r.height > 0.25 * area:
            continue                      # a page or panel background, not a tile
        boxes.append(r)
    held = {}
    for x0, x1, y, t in spans:
        cx = (x0 + x1) / 2
        inside = [b for b in boxes if b.x0 <= cx <= b.x1 and b.y0 <= y <= b.y1 + 1]
        if inside:
            b = min(inside, key=lambda b: b.width * b.height)
            held.setdefault((round(b.x0, 1), round(b.y0, 1), round(b.x1, 1), round(b.y1, 1)),
                            set()).add(round(y, 2))
    lone = set()
    for (bx0, by0, bx1, by1), ys in held.items():
        if len(ys) == 1:
            y = next(iter(ys))
            lone |= {(round(x0, 1), y) for x0, x1, yy, t in spans
                     if round(yy, 2) == y and bx0 <= (x0 + x1) / 2 <= bx1}
    return lone


def near_misses(page, lo=0.3, hi=1.6):
    """Pairs of side-by-side text whose baselines differ by a pixel or two."""
    spans = []
    for block in page.get_text("dict")["blocks"]:
        for ln in block.get("lines", []):
            for sp in ln["spans"]:
                if sp["text"].strip():
                    spans.append((sp["bbox"][0], sp["bbox"][2], sp["origin"][1], sp["text"].strip()))
    lone = lone_boxes(page, spans)
    spans = [s for s in spans if (round(s[0], 1), round(s[2], 2)) not in lone]
    # merge fragments that sit on exactly one baseline into runs
    runs = {}
    for x0, x1, y, t in spans:
        r = runs.setdefault(round(y, 2), [])
        r.append((x0, x1, t))
    ys = sorted(runs)
    out = []
    for i, a in enumerate(ys):
        for b in ys[i + 1:]:
            if b - a > hi:
                break
            if b - a < lo:
                continue
            for ax0, ax1, at in runs[a]:
                for bx0, bx1, bt in runs[b]:
                    gap = max(bx0 - ax1, ax0 - bx1)
                    if 0 < gap < 260:           # side by side, not stacked
                        out.append((a, b, at, bt))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("--tol", type=float, default=0.2, help="points of variation allowed")
    ap.add_argument("--page", type=int)
    ap.add_argument("--all", action="store_true", help="list even paragraphs too")
    ap.add_argument("--skip", default="", help="pages to leave out of the baseline test, e.g. 1,3")
    args = ap.parse_args()
    try:
        import pymupdf
    except ImportError:
        sys.exit("leading.py needs PyMuPDF: pip install pymupdf")

    doc = pymupdf.open(args.pdf)
    bad = total = 0
    for n, page in enumerate(doc, 1):
        if args.page and n != args.page:
            continue
        for first, gaps in columns(page):
            total += 1
            uneven = max(gaps) - min(gaps) > args.tol
            bad += uneven
            if uneven or args.all:
                px = " ".join(f"{g / 0.75:.0f}" for g in gaps[:14]) + (" ..." if len(gaps) > 14 else "")
                print(f"{'UNEVEN' if uneven else 'even  '} p{n:02d}  {first[3]:4.1f}pt  "
                      f"line gaps in px: {px}   \"{first[4][:34]}\"")
    skip = {int(x) for x in args.skip.split(",") if x.strip()}
    misses = 0
    for n, page in enumerate(doc, 1):
        if (args.page and n != args.page) or n in skip:
            continue
        seen = set()
        for a, b, at, bt in near_misses(page):
            key = (round(a, 1), round(b, 1))
            if key in seen:
                continue
            seen.add(key)
            misses += 1
            print(f"NEAR-MISS p{n:02d}  baselines {(b - a) / 0.75:.0f}px apart:  "
                  f"\"{at[:26]}\"  and  \"{bt[:26]}\"")
    print()
    if misses:
        print(f"FAIL  {misses} pair(s) of side-by-side text sit a pixel or two apart.\n"
              "      Put them on one baseline, or clearly on separate lines.")
    if bad:
        print(f"FAIL  {bad} of {total} text columns have uneven line spacing.\n"
              "      The line-height is a fraction of a pixel and the baselines are\n"
              "      being rounded one at a time. Set it to a whole number of pixels.")
        return 1
    if misses:
        return 1
    print(f"PASS  line spacing is even in all {total} text columns, and no baselines nearly meet.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
