#!/usr/bin/env python3
"""Turn a font Chromium would write as shapes into one it writes as type.

Chromium's PDF writer embeds one kind of font as real type: a static font
with TrueType outlines. Give it anything else and it still renders, and the
page still looks right on screen, but every letter goes into the PDF as a
drawn shape (a "Type 3" font). Shapes are not hinted. In some viewers and on
some printers they come out rough at the edges, and no stylesheet fixes it.

Two kinds of font trip this:

  OpenType/CFF   most .otf files. Cubic outlines.
  variable       one file that holds every weight. Often a .woff2 from a
                 website, where a 400 and a 700 are the same file twice.

This converts either into a static TrueType .ttf:

    python3 make_ttf.py in.otf out.ttf
    python3 make_ttf.py in-variable.ttf out.ttf --axis wght=400
    python3 make_ttf.py in.otf out.ttf --family "My Face TT"

Check the licence before you share the result. A conversion is a modified
font: some licences ask for a new name (use --family), and the SIL Open Font
License forbids reusing a Reserved Font Name on a modified version. If the
foundry publishes static .ttf files, use those instead.

Then confirm it worked: `pdffonts book.pdf` should list no "Type 3" fonts.
check.py fails the build if it does.
"""
import argparse
import sys


def to_truetype(font, max_err=1.0):
    from fontTools.pens.cu2quPen import Cu2QuPen
    from fontTools.pens.ttGlyphPen import TTGlyphPen
    from fontTools.ttLib import newTable

    order = font.getGlyphOrder()
    glyphset = font.getGlyphSet()
    quad = {}
    for name in order:
        pen = TTGlyphPen(glyphset)
        glyphset[name].draw(Cu2QuPen(pen, max_err, reverse_direction=True))
        quad[name] = pen.glyph()

    font["loca"] = newTable("loca")
    font["glyf"] = glyf = newTable("glyf")
    glyf.glyphOrder = order
    glyf.glyphs = quad
    del font["CFF "]
    if "VORG" in font:
        del font["VORG"]
    glyf.compile(font)
    hmtx = font["hmtx"]
    for name, g in glyf.glyphs.items():
        if hasattr(g, "xMin"):
            hmtx[name] = (hmtx[name][0], g.xMin)

    font["maxp"] = maxp = newTable("maxp")
    maxp.tableVersion = 0x00010000
    maxp.maxZones = 1
    for k in ("maxTwilightPoints", "maxStorage", "maxFunctionDefs", "maxInstructionDefs",
              "maxStackElements", "maxSizeOfInstructions"):
        setattr(maxp, k, 0)
    maxp.maxComponentElements = max(
        [len(g.components) for g in glyf.glyphs.values() if hasattr(g, "components")] or [0])
    maxp.compile(font)

    post = font["post"]
    post.formatType = 2.0
    post.extraNames = []
    post.mapping = {}
    post.glyphOrder = order
    font.sfntVersion = "\x00\x01\x00\x00"
    return font


def rename(font, family):
    style = font["name"].getDebugName(2) or "Regular"
    ps = family.replace(" ", "") + "-" + style.replace(" ", "")
    for rec in font["name"].names:
        if rec.nameID in (1, 16):
            rec.string = family
        elif rec.nameID == 4:
            rec.string = f"{family} {style}"
        elif rec.nameID == 6:
            rec.string = ps
        elif rec.nameID == 3:
            rec.string = ps + ";converted"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--axis", action="append", default=[], metavar="TAG=VALUE",
                    help="pin a variable-font axis, e.g. wght=400")
    ap.add_argument("--family", help="give the converted font a new family name")
    args = ap.parse_args()

    from fontTools.ttLib import TTFont
    font = TTFont(args.src)
    did = []
    if "fvar" in font:
        from fontTools.varLib import instancer
        pins = dict((a.split("=")[0], float(a.split("=")[1])) for a in args.axis)
        for ax in font["fvar"].axes:
            pins.setdefault(ax.axisTag, ax.defaultValue)
        font = instancer.instantiateVariableFont(font, pins)
        did.append("pinned " + ", ".join(f"{k}={v:g}" for k, v in pins.items()))
    if "CFF " in font:
        font = to_truetype(font)
        did.append("cubic outlines converted to TrueType")
    if "CFF2" in font:
        sys.exit("CFF2 outlines: pin the axes first, then convert the static result")
    if args.family:
        rename(font, args.family)
        did.append(f"renamed to {args.family!r}")
    font.flavor = None
    font.save(args.dst)
    print(f"{args.dst}: " + ("; ".join(did) if did else "already static TrueType, saved as .ttf"))


if __name__ == "__main__":
    main()
