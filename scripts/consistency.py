#!/usr/bin/env python3
"""Check that every page's furniture sits at the same height.

A reader flipping pages does not measure anything. They feel it: one page
where the first line starts seven pixels lower than the rest reads as a
mistake without ever being identified as one. The usual cause is innocent —
a card with `margin-top` that also applies when it happens to be the first
thing on a page, or a density tier redefining the spacing token the first
block uses.

Checks, per page:
  head      y of the running head
  foot      y of the running foot
  first     y of the top of the first content block in the type area
  slack     unused vertical space left at the bottom of the type area

head, foot and first must be identical across every page. Slack will not be,
and should not be forced: but a page that is mostly empty reads as unfinished.
Pass --min-fill to fail any page whose type area is less full than that. Set
it from books you were happy with; the three this came from never drop below
0.6.

    python3 consistency.py book.html --head '.rh' --foot '.rf'
"""
import argparse
import collections
import pathlib
import sys

JS = """
(cfg) => {
  const rows = [];
  for (const p of document.querySelectorAll(cfg.page)) {
    const pr = p.getBoundingClientRect();
    const y = (el) => el ? Math.round((el.getBoundingClientRect().top - pr.top) * 10) / 10 : null;
    const body = cfg.body ? p.querySelector(cfg.body) : null;
    let first = null, slack = null;
    if (body) {
      const kid = [...body.children].find(k => {
        const cs = getComputedStyle(k);
        const r = k.getBoundingClientRect();
        return cs.display !== 'none' && r.height > 0;
      });
      first = y(kid);
      const bcs = getComputedStyle(body);
      const br = body.getBoundingClientRect();
      const floor = br.bottom - parseFloat(bcs.paddingBottom || 0);
      let last = null;
      for (const k of body.children) {
        const r = k.getBoundingClientRect();
        if (r.height > 0 && getComputedStyle(k).display !== 'none') last = r;
      }
      if (last) slack = Math.round((floor - last.bottom) * 10) / 10;
    }
    rows.push({
      label: p.dataset.label || p.id || '',
      head: (() => { const h = p.querySelector(cfg.head);
        return h ? Math.round((h.getBoundingClientRect().bottom - pr.top) * 10) / 10 : null; })(),
      bodyH: body ? body.clientHeight : null,
      foot: y(p.querySelector(cfg.foot)),
      first: first,
      slack: slack,
      density: [...p.classList].filter(c => cfg.tiers.includes(c)).join(' ') || '-',
    });
  }
  return rows;
}
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("html")
    ap.add_argument("--page", default=".page")
    ap.add_argument("--body", default=".body")
    ap.add_argument("--head", default=".rh")
    ap.add_argument("--foot", default=".rf")
    ap.add_argument("--tiers", default="tight,tighter,tightest",
                    help="density-tier class names, for the report")
    ap.add_argument("--tol", type=float, default=1.0)
    ap.add_argument("--min-fill", type=float, default=0.0,
                    help="fail a page whose type area is less than this full (0-1)")
    ap.add_argument("--skip-first", action="store_true",
                    help="exclude page 1 (a cover has its own furniture)")
    args = ap.parse_args()

    from playwright.sync_api import sync_playwright
    src = pathlib.Path(args.html).resolve()
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        page.goto(src.as_uri(), wait_until="load")
        page.emulate_media(media="print")
        page.wait_for_timeout(400)
        rows = page.evaluate(JS, {"page": args.page, "body": args.body,
                                  "head": args.head, "foot": args.foot,
                                  "tiers": args.tiers.split(",")})
        browser.close()

    if args.skip_first:
        rows = rows[1:]

    print(f"{'pg':>3} {'label':<24} {'head':>7} {'foot':>7} {'first':>7} "
          f"{'slack':>7}  density")
    for i, r in enumerate(rows, 1 + (1 if args.skip_first else 0)):
        f = lambda v: "   -   " if v is None else f"{v:7.1f}"
        print(f"{i:3d} {r['label'][:24]:<24} {f(r['head'])} {f(r['foot'])} "
              f"{f(r['first'])} {f(r['slack'])}  {r['density']}")

    fail = 0
    for field in ("head", "foot", "first"):
        vals = [r[field] for r in rows if r[field] is not None]
        if len(vals) < 2:
            continue
        clusters = collections.defaultdict(list)
        for r in rows:
            if r[field] is None:
                continue
            key = next((k for k in clusters if abs(k - r[field]) <= args.tol),
                       r[field])
            clusters[key].append(r["label"] or "?")
        if len(clusters) > 1:
            fail = 1
            ranked = sorted(clusters.items(), key=lambda kv: -len(kv[1]))
            norm = ranked[0][0]
            print(f"\nFAIL  {field} is not consistent. "
                  f"{len(ranked[0][1])} page(s) at y={norm:.1f}, and:")
            for y, labels in ranked[1:]:
                print(f"        y={y:7.1f}  ({y-norm:+.1f}px)  "
                      f"{', '.join(labels[:6])}")

    fills = [(r["label"], 1 - r["slack"] / r["bodyH"]) for r in rows
             if r["slack"] is not None and r.get("bodyH")]
    if fills:
        lo, hi = min(f for _, f in fills), max(f for _, f in fills)
        print(f"\nfill: {lo:.0%} to {hi:.0%} of the type area")
        thin = [(lab, f) for lab, f in fills if f < args.min_fill]
        if thin:
            fail = 1
            print(f"\nFAIL  {len(thin)} page(s) under {args.min_fill:.0%} full: "
                  + ", ".join(f"{lab} ({f:.0%})" for lab, f in thin[:8]))
            print("      A page that is mostly empty reads as unfinished, however\n"
                  "      tidy the top of it is. Merge it into a neighbour or give\n"
                  "      it the content it was waiting for.")

    print("\n" + ("FAIL  pages are not consistent with each other."
                  if fail else "PASS  furniture sits at the same height on every page."))
    return fail


if __name__ == "__main__":
    sys.exit(main())
