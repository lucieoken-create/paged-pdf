#!/usr/bin/env python3
"""A layout linter for paged HTML: the faults a reader sees and the DOM hides.

Every check here exists because a person pointed at a page and said something
was wrong. The point of writing them down as code is that the whole class of
fault stops being possible, rather than that one instance getting patched.

  collision      Two in-flow siblings overlap. Almost always an absolutely
                 positioned label inside a row: fine until the label wraps to
                 two lines, then it spills into the row below. The fix is
                 never a bigger min-height. It is to stop positioning the
                 label absolutely.
  overflow-x     A leaf text element is wider than the column it sits in.
                 In print this is a word hanging off the edge or clipped.
  outside-type-area
                 Something sits outside the type area that was not declared
                 as a bleed. A bleed is a decision; this finds the accidents.
  bleed-misaligned
                 A tinted or ruled box bleeds past the column, but its inner
                 text no longer starts on the column edge. The box must bleed
                 by exactly its own padding, so the text stays on the grid
                 while the tint runs wider.
  clipped        A box extends past an ancestor that clips (overflow hidden).
                 The classic: the type area clips, so every bleeding tint is
                 cut off flush against its own text. The box still measures
                 as bleeding, so nothing else here would notice.
  uneven-rows    Sibling rows with the same number of text lines are different
                 heights. Usually an inline badge or icon taller than the
                 line, inflating the rows it happens to sit in.
  off-centre     A single line of text in a filled box is not optically
                 centred: the space above the capitals differs from the space
                 below the baseline. Measured on the letters, not the line
                 box, because that is what the eye measures.
  off-grid       A line-height, or the top or height of a block, is not a
                 whole number of pixels. The renderer rounds every baseline
                 and box edge to a whole pixel on its own, so fractions come
                 out as line gaps of 13, 14, 13 and text a pixel high in its
                 box. scripts/leading.py reports the effect; this is the cause.
  double-rule    Two rules a few millimetres apart with nothing between them:
                 one block's bottom border and the next block's top border.
  svg-clipped    Text in a figure extends past the viewBox: cropped on paper.
  svg-collision  Two labels in a figure overlap.
  svg-crowded    Two labels on the same line of a figure are close enough to
                 read as one.

Usage:
    python3 lint.py book.html \
        --bleed '.callout, .panel' \
        --ignore '.cover, .cover *'
"""
import argparse
import pathlib
import sys

JS = r"""
(cfg) => {
  const out = [];
  const T = 1.0;                       // px tolerance
  const matches = (el, sel) => sel ? el.matches(sel) : false;
  const inside  = (el, sel) => sel ? !!el.closest(sel) : false;
  const label = (el) => {
    const p = el.closest('[data-label], .page');
    const where = p ? (p.dataset.label || p.id || '?') : '?';
    const cls = ((el.getAttribute && el.getAttribute('class')) || '').trim().split(/\s+/)[0]
             || el.tagName.toLowerCase();
    const txt = (el.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 44);
    return {page: where, cls, txt};
  };
  const ownText = (el) => [...el.childNodes].some(
      n => n.nodeType === 3 && n.textContent.trim());

  const all = [...document.querySelectorAll('*')].filter(
      el => !inside(el, cfg.ignore) && !matches(el, cfg.ignore));

  // ---- collision -------------------------------------------------------
  // Compare every pair of text-bearing leaves on a page, not sibling boxes.
  // The fault this exists for is a label with `position:absolute` inside a
  // row: when the label wraps to two lines it hangs below the row and lands
  // on the one beneath, and the row's own box never grows, so nothing in the
  // parent/child geometry shows it. Only the painted rectangles do.
  const leaves = (page) => [...page.querySelectorAll('*')].filter(el => {
    if (inside(el, cfg.ignore) || matches(el, cfg.ignore)) return false;
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden') return false;
    if (!ownText(el)) return false;
    const r = el.getBoundingClientRect();
    return r.width > 1 && r.height > 1;
  });
  for (const page of document.querySelectorAll(cfg.page || '.page')) {
    const els = leaves(page);
    for (let i = 0; i < els.length; i++) {
      for (let j = i + 1; j < els.length; j++) {
        const A = els[i], B = els[j];
        if (A.contains(B) || B.contains(A)) continue;
        const a = A.getBoundingClientRect(), b = B.getBoundingClientRect();
        const oy = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
        const ox = Math.min(a.right, b.right) - Math.max(a.left, b.left);
        if (oy > T && ox > T) {
          out.push({kind: 'collision', by: Math.round(Math.min(ox, oy) * 10) / 10,
                    a: label(A), b: label(B)});
        }
      }
    }
  }

  // ---- escaped-box: an absolutely positioned child outside its container --
  for (const el of all) {
    const cs = getComputedStyle(el);
    if (cs.position !== 'absolute') continue;
    const host = el.offsetParent;
    if (!host || host === document.body) continue;
    if (matches(el, cfg.bleed) || inside(el, cfg.bleed)) continue;
    const hcs = getComputedStyle(host);
    const h = host.getBoundingClientRect();
    const r = el.getBoundingClientRect();
    const over = Math.max(
      r.bottom - (h.bottom - parseFloat(hcs.borderBottomWidth||0)),
      (h.top + parseFloat(hcs.borderTopWidth||0)) - r.top);
    if (over > T) {
      out.push({kind: 'escaped-box', by: Math.round(over*10)/10,
                a: label(el), b: label(host)});
    }
  }

  // ---- overflow-x: a leaf wider than its column ---------------------------
  for (const el of all) {
    if (!ownText(el)) continue;
    const host = el.parentElement &&
        el.parentElement.closest(':not(' + (cfg.bleed || '.__none') + ')');
    const box = el.getBoundingClientRect();
    let p = el.parentElement;
    while (p && (matches(p, cfg.bleed) || getComputedStyle(p).display === 'contents'))
      p = p.parentElement;
    if (!p) continue;
    const pcs = getComputedStyle(p);
    const pr = p.getBoundingClientRect();
    const innerR = pr.right - parseFloat(pcs.paddingRight||0) - parseFloat(pcs.borderRightWidth||0);
    const innerL = pr.left + parseFloat(pcs.paddingLeft||0) + parseFloat(pcs.borderLeftWidth||0);
    if (matches(el, cfg.bleed)) continue;
    // Tracking adds space after the last letter. A right-aligned label pulled
    // back by that much has its box past the edge and its ink exactly on it.
    const trail = Math.max(parseFloat(getComputedStyle(el).letterSpacing) || 0, 0);
    if (box.right - trail > innerR + T || box.left < innerL - T) {
      out.push({kind: 'overflow-x', by: Math.round(Math.max(box.right-innerR, innerL-box.left)*10)/10,
                a: label(el), b: label(p)});
    }
  }

  // ---- outside-type-area --------------------------------------------------
  for (const body of document.querySelectorAll(cfg.body)) {
    const cs = getComputedStyle(body);
    const r = body.getBoundingClientRect();
    const L = r.left + parseFloat(cs.paddingLeft||0);
    const R = r.right - parseFloat(cs.paddingRight||0);
    for (const el of body.querySelectorAll('*')) {
      if (inside(el, cfg.ignore) || matches(el, cfg.ignore)) continue;
      if (matches(el, cfg.bleed) || inside(el, cfg.bleed)) continue;
      const b = el.getBoundingClientRect();
      if (b.width === 0) continue;
      if (b.left < L - T || b.right > R + T) {
        out.push({kind: 'outside-type-area',
                  by: Math.round(Math.max(L-b.left, b.right-R)*10)/10,
                  a: label(el), b: null});
      }
    }
  }

  // ---- bleed-misaligned: the tint moved, the text should not have ---------
  if (cfg.bleed) {
    for (const el of document.querySelectorAll(cfg.bleed)) {
      if (inside(el, cfg.ignore)) continue;
      const body = el.closest(cfg.body);
      if (!body) continue;
      const bcs = getComputedStyle(body);
      const L = body.getBoundingClientRect().left + parseFloat(bcs.paddingLeft||0);
      // first descendant that carries its own text
      let first = null;
      for (const d of el.querySelectorAll('*')) {
        if ([...d.childNodes].some(n => n.nodeType===3 && n.textContent.trim())) { first = d; break; }
      }
      const probe = first || el;
      const pcs = getComputedStyle(probe);
      const x = probe.getBoundingClientRect().left
              + parseFloat(pcs.paddingLeft||0) + parseFloat(pcs.borderLeftWidth||0);
      if (Math.abs(x - L) > cfg.bleedTol) {
        out.push({kind: 'bleed-misaligned', by: Math.round((x-L)*10)/10,
                  a: label(el), b: null});
      }
    }
  }

  // ---- clipped: cut off by an ancestor that hides overflow ----------------
  const clips = (cs) => [cs.overflowX, cs.overflowY].some(v => v !== 'visible');
  const seenClip = new Set();
  for (const el of all) {
    if (el.closest('svg') && el.tagName.toLowerCase() !== 'svg') continue;
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) continue;
    for (let a = el.parentElement; a && a !== document.documentElement; a = a.parentElement) {
      const acs = getComputedStyle(a);
      if (!clips(acs)) continue;
      const ar = a.getBoundingClientRect();
      const L = ar.left + parseFloat(acs.borderLeftWidth||0), R = ar.right - parseFloat(acs.borderRightWidth||0);
      const Tp = ar.top + parseFloat(acs.borderTopWidth||0), B = ar.bottom - parseFloat(acs.borderBottomWidth||0);
      const by = Math.max(L - r.left, r.right - R, Tp - r.top, r.bottom - B);
      if (by > T + 0.5) {
        // report the outermost offender once, not each of its children
        let top = el;
        while (top.parentElement && top.parentElement !== a) {
          const pr = top.parentElement.getBoundingClientRect();
          if (Math.max(L - pr.left, pr.right - R, Tp - pr.top, pr.bottom - B) > T + 0.5) top = top.parentElement;
          else break;
        }
        if (!seenClip.has(top)) {
          seenClip.add(top);
          const tr = top.getBoundingClientRect();
          out.push({kind: 'clipped',
                    by: Math.round(Math.max(L - tr.left, tr.right - R, Tp - tr.top, tr.bottom - B) * 10) / 10,
                    a: label(top), b: label(a)});
        }
      }
      break;   // only the nearest clipping ancestor matters
    }
  }

  // ---- uneven-rows: same line count, different height ---------------------
  const lineCount = (cell) => {
    const tops = [];
    const w = document.createTreeWalker(cell, NodeFilter.SHOW_TEXT);
    for (let n = w.nextNode(); n; n = w.nextNode()) {
      if (!n.textContent.trim()) continue;
      const rg = document.createRange(); rg.selectNodeContents(n);
      for (const q of rg.getClientRects()) {
        if (q.width < 0.5) continue;
        const mid = (q.top + q.bottom) / 2;
        if (!tops.some(t => Math.abs(t - mid) < q.height * 0.6)) tops.push(mid);
      }
    }
    return tops.length;
  };
  for (const parent of document.querySelectorAll('*')) {
    if (inside(parent, cfg.ignore) || matches(parent, cfg.ignore)) continue;
    if (parent.closest('svg')) continue;
    const kids = [...parent.children].filter(k => (k.textContent || '').trim());
    if (kids.length < 3) continue;
    const key0 = (k) => k.tagName + '.' + (k.getAttribute('class') || '');
    if (!kids.every(k => key0(k) === key0(kids[0]))) continue;
    const groups = new Map();
    for (const k of kids) {
      const cells = k.children.length ? [...k.children] : [k];
      const sig = Math.max(...cells.map(lineCount));
      if (!sig) continue;
      if (!groups.has(sig)) groups.set(sig, []);
      groups.get(sig).push(k);
    }
    for (const [sig, g] of groups) {
      if (g.length < 2) continue;
      const hs = g.map(k => k.getBoundingClientRect().height);
      // the first row of a ruled list has no top border; allow that much
      const lo = Math.min(...hs), hi = Math.max(...hs);
      if (hi - lo > 1.6) {
        const tall = g[hs.indexOf(hi)], short = g[hs.indexOf(lo)];
        out.push({kind: 'uneven-rows', by: Math.round((hi - lo) * 10) / 10,
                  a: label(tall), b: label(short)});
      }
    }
  }

  // ---- off-centre: optical centring of one line in a filled box -----------
  const cv = document.createElement('canvas').getContext('2d');
  const firstText = (el) => {
    const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    for (let n = w.nextNode(); n; n = w.nextNode()) if (n.textContent.trim()) return n;
    return null;
  };
  const baselineAndCap = (el) => {
    const n = firstText(el); if (!n) return null;
    const cs = getComputedStyle(n.parentElement);
    cv.font = `${cs.fontStyle} ${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;
    const rg = document.createRange(); rg.selectNodeContents(n);
    const q = rg.getClientRects()[0]; if (!q) return null;
    const m = cv.measureText('H');
    // the inline box runs from ascent to descent whatever the line-height is
    return {baseline: q.top + m.fontBoundingBoxAscent, cap: m.actualBoundingBoxAscent};
  };
  for (const el of all) {
    const cs = getComputedStyle(el);
    const bg = cs.backgroundColor;
    if (!bg || bg === 'transparent' || /rgba\(.*, 0\)$/.test(bg)) continue;
    if (cs.display === 'inline') continue;
    if (lineCount(el) !== 1) continue;
    const r = el.getBoundingClientRect();
    if (r.height > 60) continue;
    const bc = baselineAndCap(el); if (!bc) continue;
    const above = (bc.baseline - bc.cap) - r.top, below = r.bottom - bc.baseline;
    if (Math.abs(above - below) > cfg.centreTol) {
      out.push({kind: 'off-centre', by: Math.round((above - below) * 10) / 10, a: label(el), b: null});
    }
  }

  // ---- off-grid: vertical measures that are not whole pixels --------------
  const frac = (v) => Math.abs(v - Math.round(v));
  const offgrid = new Map();
  const note = (key, el, by, what) => {
    const g = offgrid.get(key) || {el, by: 0, n: 0, what};
    g.n += 1; g.by = Math.max(g.by, by); offgrid.set(key, g);
  };
  for (const page of document.querySelectorAll(cfg.page || '.page')) {
    const top = page.getBoundingClientRect().top;
    for (const el of page.querySelectorAll('*')) {
      if (inside(el, cfg.ignore) || matches(el, cfg.ignore)) continue;
      if (el.closest('svg') && el.tagName.toLowerCase() !== 'svg') continue;
      const cs = getComputedStyle(el);
      if (cs.display === 'inline' || cs.display === 'none' || el.tagName === 'BR') continue;
      const cls = (el.getAttribute('class') || el.tagName.toLowerCase()).trim().split(/\s+/)[0];
      const lh = parseFloat(cs.lineHeight);
      if (ownText(el) && (cs.lineHeight === 'normal' || frac(lh) > 0.02)) {
        note('lh|' + cls, el, cs.lineHeight === 'normal' ? 0 : frac(lh), 'line-height ' + cs.lineHeight);
      }
      const r = el.getBoundingClientRect();
      if (r.height === 0) continue;
      const ft = frac(r.top - top), fh = frac(r.height);
      if (fh > 0.06) note('h|' + cls, el, fh, 'height ' + (Math.round(r.height * 100) / 100) + 'px');
      else if (ft > 0.06) note('t|' + cls, el, ft, 'starts ' + (Math.round((r.top - top) * 100) / 100) + 'px down the page');
    }
  }
  for (const g of offgrid.values()) {
    const a = label(g.el);
    a.txt = g.what + (g.n > 1 ? `, and ${g.n - 1} more like it` : '');
    out.push({kind: 'off-grid', by: Math.round(g.by * 100) / 100, a, b: null});
  }

  // ---- double-rule: two borders close together, nothing between -----------
  const px = (v) => parseFloat(v) || 0;
  for (const el of all) {
    const nx = el.nextElementSibling;
    if (!nx || inside(nx, cfg.ignore) || matches(nx, cfg.ignore)) continue;
    const a = getComputedStyle(el), b = getComputedStyle(nx);
    // a frame is not a rule: two boxes stacked with a gap are two boxes
    const framed = (c) => px(c.borderLeftWidth) > 0 && px(c.borderRightWidth) > 0;
    if (framed(a) || framed(b)) continue;
    if (px(a.borderBottomWidth) && a.borderBottomStyle !== 'none' &&
        px(b.borderTopWidth) && b.borderTopStyle !== 'none') {
      const gap = nx.getBoundingClientRect().top - el.getBoundingClientRect().bottom;
      if (gap >= 0 && gap < cfg.ruleGap) {
        out.push({kind: 'double-rule', by: Math.round(gap * 10) / 10, a: label(el), b: label(nx)});
      }
    }
  }

  // ---- svg checks ---------------------------------------------------------
  for (const svg of document.querySelectorAll('svg')) {
    if (cfg.ignoreSvg && (svg.matches(cfg.ignoreSvg) || svg.closest(cfg.ignoreSvg))) continue;
    const vb = svg.viewBox && svg.viewBox.baseVal;
    const texts = [...svg.querySelectorAll('text')];
    const boxes = [];
    for (const t of texts) {
      let bb; try { bb = t.getBBox(); } catch (e) { continue; }
      boxes.push({bb, t});
      if (vb && vb.width) {
        if (bb.x < vb.x - 0.5 || bb.y < vb.y - 0.5 ||
            bb.x + bb.width  > vb.x + vb.width  + 0.5 ||
            bb.y + bb.height > vb.y + vb.height + 0.5) {
          out.push({kind: 'svg-clipped', by: 0, a: label(t), b: null});
        }
      }
    }
    for (let i = 0; i < boxes.length; i++) {
      for (let j = i + 1; j < boxes.length; j++) {
        const a = boxes[i].bb, b = boxes[j].bb;
        const ox = Math.min(a.x+a.width, b.x+b.width) - Math.max(a.x, b.x);
        const oy = Math.min(a.y+a.height, b.y+b.height) - Math.max(a.y, b.y);
        if (ox > 0 && oy > 0) {
          out.push({kind: 'svg-collision', by: Math.round(Math.min(ox,oy)*10)/10,
                    a: label(boxes[i].t), b: label(boxes[j].t)});
        } else if (oy > 0 && ox > -cfg.crowd) {
          // same line, nearly touching. A caption stacked under its label is
          // ordinary line spacing and is not this.
          out.push({kind: 'svg-crowded',
                    by: Math.round(-ox*10)/10,
                    a: label(boxes[i].t), b: label(boxes[j].t)});
        }
      }
    }
  }
  return out;
}
"""

ADVICE = {
    "collision": "two painted text boxes overlap on the page",
    "escaped-box": "an absolutely positioned element hangs outside its row — the row's box never grew, so only the paint shows it. Stop positioning it absolutely; put it on the shared grid row instead",
    "overflow-x": "text is wider than its column — it will clip on paper",
    "outside-type-area": "outside the margins and not declared as a bleed",
    "bleed-misaligned": "the tint bleeds but the text came with it — bleed by "
                        "exactly the padding and keep the text on the grid",
    "clipped": "cut off by an ancestor that hides overflow — a bleed that "
               "never reaches the page",
    "uneven-rows": "rows with the same number of lines are different heights",
    "off-centre": "one line of text is not optically centred in its filled box",
    "off-grid": "a vertical measure is not a whole number of pixels, so "
                "baselines and edges round unevenly",
    "double-rule": "two rules close together with nothing between them",
    "svg-clipped": "figure text runs past the viewBox",
    "svg-collision": "two figure labels overlap",
    "svg-crowded": "two figure labels on one line nearly touch and read as one",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("html")
    ap.add_argument("--bleed", default="", help="selectors allowed to bleed")
    ap.add_argument("--ignore", default="", help="selectors to skip entirely")
    ap.add_argument("--body", default=".body", help="type-area selector")
    ap.add_argument("--page", default=".page", help="page selector")
    ap.add_argument("--bleed-tol", type=float, default=1.5)
    ap.add_argument("--ignore-svg", default="", help="figures to leave out of the svg checks")
    ap.add_argument("--rule-gap", type=float, default=15.0,
                    help="px: two rules closer than this, with nothing between, are flagged")
    ap.add_argument("--centre-tol", type=float, default=1.2,
                    help="px of difference allowed between the space above the "
                         "capitals and the space below the baseline")
    ap.add_argument("--crowd", type=float, default=5.0,
                    help="svg user units below which labels read as one")
    args = ap.parse_args()

    from playwright.sync_api import sync_playwright
    src = pathlib.Path(args.html).resolve()
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        page.goto(src.as_uri(), wait_until="load")
        page.emulate_media(media="print")
        page.wait_for_timeout(400)
        findings = page.evaluate(JS, {
            "bleed": args.bleed, "ignore": args.ignore, "body": args.body,
            "bleedTol": args.bleed_tol, "crowd": args.crowd,
            "page": args.page, "ignoreSvg": args.ignore_svg, "ruleGap": args.rule_gap, "centreTol": args.centre_tol,
        })
        browser.close()

    if not findings:
        print("PASS  no layout faults found.")
        return 0

    by_kind = {}
    for f in findings:
        by_kind.setdefault(f["kind"], []).append(f)

    for kind, items in by_kind.items():
        print(f"\n{kind}  ({len(items)})  — {ADVICE.get(kind, '')}")
        for f in items[:14]:
            a, b = f["a"], f.get("b")
            loc = f"p{a['page']}"
            line = f"  {loc:<6} .{a['cls']:<16} {a['txt']!r}"
            if b:
                line += f"\n         vs .{b['cls']:<16} {b['txt']!r}"
            if f.get("by"):
                line += f"   [{f['by']}px]"
            print(line)
        if len(items) > 14:
            print(f"  ... and {len(items)-14} more")

    print(f"\nFAIL  {len(findings)} layout fault(s) across "
          f"{len(by_kind)} categor(ies).")
    return 1


if __name__ == "__main__":
    sys.exit(main())
