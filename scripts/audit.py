#!/usr/bin/env python3
"""Measure where text lands on the page, and how many type sizes are in use.

Two faults this catches, both of which a person notices immediately and
neither of which is visible in the source:

1. Axis drift. You declare one label column and one value column in CSS
   tokens, then four components each compute their own. On the page the
   eye reads a wobble it cannot name. The fix is one grid; this is how you
   prove you have one.

2. Type sprawl. Fractional multipliers (`font-size: .92em`) and density
   tiers that touch font-size breed a dozen sizes within a point of each
   other. Nothing looks wrong, nothing looks deliberate either. The list
   printed here is for reading: any size you do not recognise got in sideways.

3. A third edge. Rules sit on the column. One kind of box is allowed to run
   wider. Then a strip or a panel bleeds by some other amount, and now the
   page has three left edges where the eye expected two. --max-edges counts
   the distinct left and right edges of every full-width tint and rule.

An axis is a role, not a component: every element that should begin at the
same x belongs to the same axis, whatever component it sits in.

    python3 audit.py book.html \
        --axis 'label=.row .k, .sec, .callout h4' \
        --axis 'value=.row .v'

Measurement is the text edge — the border box plus its left border and left
padding — because a block indented by padding starts its text somewhere its
bounding box does not.
"""
import argparse
import collections
import pathlib
import sys

PROBE = """
(sel) => {
  const out = [];
  for (const el of document.querySelectorAll(sel)) {
    const r = el.getBoundingClientRect();
    if (r.width === 0 && r.height === 0) continue;
    const cs = getComputedStyle(el);
    const page = el.closest('[data-page], .page');
    out.push({
      x: Math.round((r.left + parseFloat(cs.borderLeftWidth || 0)
                           + parseFloat(cs.paddingLeft || 0)) * 10) / 10,
      right: Math.round((r.right - parseFloat(cs.borderRightWidth || 0)
                                 - parseFloat(cs.paddingRight || 0)) * 10) / 10,
      text: (el.textContent || '').trim().slice(0, 34),
      cls: el.className && el.className.toString().slice(0, 30),
      page: page ? (page.dataset.label || page.id || '?') : '?',
    });
  }
  return out;
}
"""

EDGES = """
(cfg) => {
  // every full-measure tint and rule in the type area: where does it start
  // and stop, relative to the column?
  const out = [];
  for (const body of document.querySelectorAll(cfg.body)) {
    const bcs = getComputedStyle(body), br = body.getBoundingClientRect();
    const L = br.left + parseFloat(bcs.paddingLeft || 0);
    const R = br.right - parseFloat(bcs.paddingRight || 0);
    const near = 45;   // px: only boxes that span roughly the whole measure
    const page = body.closest('[data-label], .page');
    for (const el of body.querySelectorAll('*')) {
      if (el.closest('svg')) continue;
      const cs = getComputedStyle(el);
      const bg = cs.backgroundColor;
      const tinted = bg && bg !== 'transparent' && !/rgba\\(.*, 0\\)$/.test(bg);
      const seen = (c) => c && c !== 'transparent' && !/rgba\\(.*, 0\\)$/.test(c);
      const ruled = ['Top', 'Bottom'].some(side =>
          parseFloat(cs['border' + side + 'Width']) > 0 && cs['border' + side + 'Style'] !== 'none'
          && seen(cs['border' + side + 'Color']));
      if (!tinted && !ruled) continue;
      // a rule inside a box belongs to the box: it is inset on purpose
      let boxed = false;
      for (let a = el.parentElement; a && a !== body; a = a.parentElement) {
        const as = getComputedStyle(a);
        const filled = seen(as.backgroundColor);
        const framed = parseFloat(as.borderLeftWidth) > 0 && parseFloat(as.borderRightWidth) > 0;
        if (filled || framed) { boxed = true; break; }
      }
      if (boxed) continue;
      const r = el.getBoundingClientRect();
      if (Math.abs(r.left - L) > near || Math.abs(r.right - R) > near) continue;
      out.push({l: Math.round((r.left - L) * 10) / 10, r: Math.round((r.right - R) * 10) / 10,
                cls: (el.getAttribute('class') || el.tagName.toLowerCase()).split(/\\s+/)[0],
                kind: tinted ? 'tint' : 'rule',
                page: page ? (page.dataset.label || '?') : '?'});
    }
  }
  return out;
}
"""

TYPE = """
() => {
  const seen = new Map();
  const SKIP = new Set(['SCRIPT','STYLE','NOSCRIPT','TEMPLATE','TITLE']);
  for (const el of document.body.querySelectorAll('*')) {
    if (SKIP.has(el.tagName)) continue;
    // only elements with their own text, so a wrapper is not counted
    const own = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
    if (!own) continue;
    const cs = getComputedStyle(el);
    const fam = cs.fontFamily.split(',')[0].replace(/["']/g, '');
    const key = fam + '|' + cs.fontWeight + '|' + cs.fontStyle + '|'
              + (Math.round(parseFloat(cs.fontSize) * 100) / 100);
    seen.set(key, (seen.get(key) || 0) + 1);
  }
  return [...seen.entries()];
}
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("html")
    ap.add_argument("--axis", action="append", default=[],
                    metavar="NAME=SEL,SEL",
                    help="a role and the selectors that must share its x")
    ap.add_argument("--tol", type=float, default=1.5,
                    help="px of drift tolerated within one axis (default 1.5)")
    ap.add_argument("--max-edges", type=int, default=0,
                    help="fail if full-width tints and rules have more than N "
                         "distinct left (or right) edges")
    ap.add_argument("--body", default=".body", help="type-area selector")
    ap.add_argument("--max-sizes", type=int, default=0,
                    help="fail if more than N distinct type sizes are in use")
    args = ap.parse_args()

    from playwright.sync_api import sync_playwright
    src = pathlib.Path(args.html).resolve()

    axes, type_rows = {}, []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        page.goto(src.as_uri(), wait_until="load")
        page.emulate_media(media="print")
        page.wait_for_timeout(400)
        for spec in args.axis:
            if "=" not in spec:
                sys.exit(f"--axis needs NAME=SELECTOR, got {spec!r}")
            name, sels = spec.split("=", 1)
            axes.setdefault(name.strip(), []).extend(
                page.evaluate(PROBE, sels.strip()))
        type_rows = page.evaluate(TYPE)
        edge_rows = page.evaluate(EDGES, {"body": args.body})
        browser.close()

    fail = 0

    for name, items in axes.items():
        if not items:
            print(f"axis {name!r}: no elements matched — check the selector")
            fail = 1
            continue
        clusters = collections.defaultdict(list)
        for it in items:
            key = next((k for k in clusters if abs(k - it["x"]) <= args.tol), it["x"])
            clusters[key].append(it)
        print(f"axis {name!r}: {len(items)} elements, "
              f"{len(clusters)} distinct x position(s)")
        ranked = sorted(clusters.items(), key=lambda kv: -len(kv[1]))
        for x, group in ranked:
            mark = "  " if group is ranked[0][1] else "<-"
            print(f"   {mark} x={x:8.1f}  {len(group):4d} element(s)")
        if len(clusters) > 1:
            fail = 1
            print(f"      FAIL  this axis is not one column. Offenders:")
            for x, group in ranked[1:]:
                for it in group[:6]:
                    print(f"        x={x:7.1f}  p{it['page']}  "
                          f".{it['cls']}  {it['text']!r}")
                if len(group) > 6:
                    print(f"        ... and {len(group) - 6} more at x={x:.1f}")
        print()

    if edge_rows:
        for side, key in (("left", "l"), ("right", "r")):
            groups = collections.defaultdict(list)
            for e in edge_rows:
                k = next((g for g in groups if abs(g - e[key]) <= args.tol), e[key])
                groups[k].append(e)
            ranked = sorted(groups.items(), key=lambda kv: -len(kv[1]))
            print(f"edges, {side}: {len(ranked)} distinct position(s) across "
                  f"{len(edge_rows)} full-width tints and rules")
            for x, g in ranked:
                kinds = collections.Counter(e["cls"] for e in g)
                names = ", ".join(f".{c} x{n}" for c, n in kinds.most_common(4))
                print(f"      {x:+7.1f}px from the column   {len(g):4d}   {names}")
            if args.max_edges and len(ranked) > args.max_edges:
                fail = 1
                print(f"      FAIL  more than {args.max_edges} {side} edges. Decide which boxes"
                      f" may leave the column,\n            and put every other tint and"
                      f" rule on the column itself.")
        print()

    sizes = sorted(type_rows, key=lambda kv: -kv[1])
    fams = collections.Counter()
    for key, n in sizes:
        fams[key.split("|")[0]] += n
    print(f"type: {len(sizes)} distinct face/weight/style/size combinations, "
          f"{len(fams)} families")
    for key, n in sizes:
        fam, weight, style, px = key.split("|")
        sty = "" if style == "normal" else f" {style}"
        print(f"   {float(px):6.2f}px  {fam} {weight}{sty}   ({n} elements)")
    print("\nfamilies: " + ", ".join(f"{f} ({n})" for f, n in fams.most_common()))

    if args.max_sizes and len(sizes) > args.max_sizes:
        print(f"\nFAIL  {len(sizes)} type combinations exceeds the "
              f"{args.max_sizes} you allowed.\n"
              f"      Sizes within a point of each other are sprawl, not"
              f" hierarchy.\n"
              f"      Remove fractional multipliers and make density tiers"
              f" change\n      vertical rhythm only, never font-size.")
        fail = 1

    print("\n" + ("FAIL  grid or type audit found problems." if fail
                  else "PASS  one x per axis; type inventory above."))
    return fail


if __name__ == "__main__":
    sys.exit(main())
