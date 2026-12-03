#!/usr/bin/env python3
"""Render paged HTML to PDF and per-page PNGs, and report overflow.

Overflow is checked in the browser, before the PDF exists, because once
Chromium has written the PDF the evidence is gone: a line that ran past the
bottom of the sheet is simply absent, and nothing in the file says it was ever
there. This is the check that catches content you lost without noticing.

Two measurements matter, and the second is the one people forget:

  .page  the fixed-size sheet. Overflows when content is taller than the paper.
  .body  the type area inside it. Usually `flex:1` with the running foot below
         it, so content can run out of it, over the footer, without the sheet
         growing at all. Measuring only .page misses every one of these.

Also reports slack: the unused space at the bottom of each type area.

Usage:
    python3 render.py book.html --pdf book.pdf --png out/pages
    python3 render.py book.html --pdf book.pdf --contact out/contact.png
"""
import argparse
import json
import pathlib
import sys

MEASURE = """
(sel) => {
  const pages = [...document.querySelectorAll(sel.page)];
  return pages.map((p, i) => {
    const body = sel.body ? p.querySelector(sel.body) : null;
    let over = p.scrollHeight - p.clientHeight;
    let slack = null;
    if (body) {
      over = Math.max(over, body.scrollHeight - body.clientHeight);
      // slack cannot come from scrollHeight, which never reads less than
      // clientHeight. Measure the real gap, from the last block's bottom edge.
      const bcs = getComputedStyle(body);
      const br = body.getBoundingClientRect();
      const floor = br.bottom - parseFloat(bcs.paddingBottom || 0);
      let last = null;
      for (const k of body.children) {
        const r = k.getBoundingClientRect();
        if (r.height > 0 && getComputedStyle(k).display !== 'none') last = r;
      }
      if (last) slack = floor - last.bottom;
    }
    return {
      index: i + 1,
      label: p.dataset.label || p.id || '',
      over: Math.round(over * 10) / 10,
      slack: slack === null ? null : Math.round(slack * 10) / 10,
      w: Math.round(p.getBoundingClientRect().width * 10) / 10,
      h: Math.round(p.getBoundingClientRect().height * 10) / 10,
    };
  });
}
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("html")
    ap.add_argument("--pdf")
    ap.add_argument("--png", help="directory for per-page PNGs")
    ap.add_argument("--contact", help="write a contact sheet to this path")
    ap.add_argument("--page-selector", default=".page")
    ap.add_argument("--body-selector", default=".body")
    ap.add_argument("--scale", type=int, default=2, help="PNG device scale")
    ap.add_argument("--json", help="write measurements here")
    args = ap.parse_args()

    from playwright.sync_api import sync_playwright

    src = pathlib.Path(args.html).resolve()
    if not src.is_file():
        sys.exit(f"no such file: {src}")

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(device_scale_factor=args.scale)
        page.goto(src.as_uri(), wait_until="load")
        page.emulate_media(media="print")
        page.wait_for_timeout(400)  # let webfonts settle before measuring

        sel = {"page": args.page_selector, "body": args.body_selector}
        rows = page.evaluate(MEASURE, sel)

        if args.pdf:
            page.pdf(path=args.pdf, prefer_css_page_size=True,
                     print_background=True, margin={"top": "0", "right": "0",
                                                    "bottom": "0", "left": "0"})

        shots = []
        if args.png or args.contact:
            outdir = pathlib.Path(args.png or args.contact).parent if not args.png \
                else pathlib.Path(args.png)
            outdir.mkdir(parents=True, exist_ok=True)
            import math
            handles = page.query_selector_all(args.page_selector)
            for i, h in enumerate(handles, 1):
                p = outdir / f"p{i:02d}.png"
                # A sheet is a fractional number of pixels tall, so an element
                # screenshot picks up a sliver of the page above it. Clip to
                # whole pixels inside the sheet instead.
                box = h.bounding_box()
                y0, y1 = math.ceil(box["y"]), math.floor(box["y"] + box["height"])
                x0, x1 = math.ceil(box["x"]), math.floor(box["x"] + box["width"])
                page.screenshot(path=str(p), full_page=True,
                                clip={"x": x0, "y": y0, "width": x1 - x0, "height": y1 - y0})
                shots.append(p)

        browser.close()

    if args.contact and shots:
        contact_sheet(shots, args.contact)

    if args.json:
        pathlib.Path(args.json).write_text(json.dumps(rows, indent=1))

    # Report
    bad = [r for r in rows if r["over"] > 1]
    sizes = {(r["w"], r["h"]) for r in rows}
    print(f"{len(rows)} pages rendered", end="")
    if args.pdf:
        kb = pathlib.Path(args.pdf).stat().st_size / 1024
        print(f" -> {args.pdf} ({kb:,.0f} KB)", end="")
    print()

    if len(sizes) > 1:
        print(f"  WARN  pages are not all the same size: {sorted(sizes)}")

    for r in rows:
        tag = "OVER" if r["over"] > 1 else "    "
        slack = "" if r["slack"] is None else f"  slack {r['slack']:>6.1f}px"
        over = f"  over {r['over']:>6.1f}px" if r["over"] > 1 else ""
        print(f"  {tag} p{r['index']:02d} {r['label'][:28]:<28}{over}{slack}")

    if bad:
        print(f"\nFAIL  {len(bad)} page(s) overflow. Content on them is being\n"
              f"      clipped out of the PDF. Cut copy or move a block to the\n"
              f"      next page — do not shrink the type to make it fit.")
        return 1
    print("\nPASS  no page overflows.")
    return 0


def contact_sheet(paths, out, cols=4, pad=18, bg=(244, 243, 240)):
    try:
        from PIL import Image
    except ImportError:
        print("  (skipping contact sheet: Pillow not installed)")
        return
    ims = [Image.open(p) for p in paths]
    w = max(i.width for i in ims)
    h = max(i.height for i in ims)
    thumb = 420
    sw, sh = thumb, int(thumb * h / w)
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * sw + pad * (cols + 1),
                             rows * sh + pad * (rows + 1)), bg)
    for n, im in enumerate(ims):
        im = im.convert("RGB").resize((sw, sh), Image.LANCZOS)
        c, r = n % cols, n // cols
        sheet.paste(im, (pad + c * (sw + pad), pad + r * (sh + pad)))
    sheet.save(out)
    print(f"  contact sheet -> {out}")


if __name__ == "__main__":
    sys.exit(main())
