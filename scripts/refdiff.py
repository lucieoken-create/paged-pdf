#!/usr/bin/env python3
"""Compare a build against a PDF somebody already approved.

Once a person has looked at a book and said yes, that PDF is the most valuable
test you own. Every later change, however local it looks, either leaves each
line of type where it was or it does not. This reports which.

It compares where text sits, not pixels: every run of text in the reference is
matched to the same words in the new build, and the script reports how far the
left edge, the baseline and the width have moved. That is steadier than an
image diff (one pixel of anti-aliasing is not a finding) and it says what
moved, in the units you would fix it in.

    python3 refdiff.py approved.pdf book.pdf
    python3 refdiff.py approved.pdf book.pdf --tol 1.0 --page 4

Needs PyMuPDF (pip install pymupdf).
"""
import argparse
import collections
import re
import sys


def lines(path):
    import pymupdf
    doc = pymupdf.open(path)
    pages = []
    for page in doc:
        spans = []
        for block in page.get_text("dict")["blocks"]:
            for ln in block.get("lines", []):
                for sp in ln["spans"]:
                    if sp["text"].strip():
                        spans.append([sp["bbox"][0], sp["origin"][1], sp["bbox"][2],
                                      round(sp["size"], 1), sp["text"]])
        spans.sort(key=lambda s: (round(s[1] / 1.5), s[0]))
        merged = []
        for s in spans:
            m = merged[-1] if merged else None
            if (m and abs(m[1] - s[1]) < 0.8 and abs(m[3] - s[3]) < 0.6
                    and -1 < s[0] - m[2] < s[3] * 2.2):
                m[2], m[4] = s[2], m[4] + s[4]
            else:
                merged.append(list(s))
        pages.append([(x0, y, x1, size, re.sub(r"\s+", "", t).casefold())
                      for x0, y, x1, size, t in merged])
    return pages


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("reference")
    ap.add_argument("build")
    ap.add_argument("--tol", type=float, default=1.0, help="points of drift allowed")
    ap.add_argument("--page", type=int, help="report one page only")
    ap.add_argument("--all", action="store_true", help="list every line, not only drift")
    ap.add_argument("--ignore", default="", help="regex of text to leave out")
    args = ap.parse_args()

    try:
        ref, new = lines(args.reference), lines(args.build)
    except ImportError:
        sys.exit("refdiff needs PyMuPDF: pip install pymupdf")

    if len(ref) != len(new):
        print(f"FAIL  page count differs: reference {len(ref)}, build {len(new)}")
        return 1

    skip = re.compile(args.ignore, re.I) if args.ignore else None
    bad = total = lost = 0
    for n, (R, N) in enumerate(zip(ref, new), 1):
        if args.page and n != args.page:
            continue
        pool = collections.defaultdict(list)
        for ln in N:
            pool[ln[4]].append(ln)
        rowsout, worst = [], 0.0
        for x0, y, x1, size, key in R:
            if skip and skip.search(key):
                continue
            total += 1
            cands = pool.get(key)
            if not cands:
                lost += 1
                rowsout.append(f"   MISSING  y={y:6.1f}  {key[:54]}")
                continue
            c = min(cands, key=lambda c: abs(c[1] - y) + abs(c[0] - x0))
            cands.remove(c)
            dx, dy, dw = c[0] - x0, c[1] - y, (c[2] - c[0]) - (x1 - x0)
            off = max(abs(dx), abs(dy), abs(dw))
            worst = max(worst, off)
            if off > args.tol:
                bad += 1
            if off > args.tol or args.all:
                rowsout.append(f"   y={y:6.1f}  dx={dx:+5.1f} dy={dy:+5.1f} dw={dw:+5.1f}"
                               f"  {size:4.1f}pt  {key[:44]}")
        extra = [k for k, v in pool.items() for _ in v
                 if not (skip and skip.search(k))]
        state = "ok  " if not rowsout or args.all and worst <= args.tol else "DIFF"
        print(f"p{n:02d} {state} {len(R):3d} lines, worst {worst:4.1f}pt"
              + (f", {len(extra)} only in build" if extra else ""))
        for r in rowsout:
            print(r)
        for k in extra[:6]:
            print(f"   ONLY IN BUILD  {k[:54]}")

    print()
    if bad or lost:
        print(f"FAIL  {bad} of {total} lines moved more than {args.tol}pt"
              + (f"; {lost} missing" if lost else "") + ".")
        return 1
    print(f"PASS  all {total} lines within {args.tol}pt of the reference.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
