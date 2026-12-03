#!/usr/bin/env python3
"""Run every check in order. Stop early only for overflow.

Reads check.json beside the build (or a path given as the first argument):

    {
      "html": "book.html",
      "pdf":  "book.pdf",
      "source": "source.md",            what the book must contain (md, docx or pdf)
      "reference": "approved.pdf",      a build somebody already said yes to
      "png": "out/pages",
      "contact": "out/contact.png",

      "page": ".page", "body": ".body", "head": ".rh", "foot": ".rf",
      "skip_first": true,               the cover has its own furniture
      "bleed": ".callout, .panel",      boxes allowed to run past the column
      "ignore": ".cover, .cover *",     left out of the layout lint

      "axes": {"label": ".row .k", "value": ".row .v"},
      "max_sizes": 24,
      "max_edges": 2,                   the column, plus one kind of box allowed past it
      "min_fill": 0.6,
      "fonts": ["YoungSerif", "WorkSans"],
      "allow_type3": false              true only if type drawn as shapes is a choice
    }

Order is deliberate. Overflow first, because a page that overflows has already
lost content and every later measurement is of the wrong layout. The two
checks that need the finished PDF come last.
"""
import json
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
N = 0


def banner(title):
    global N
    N += 1
    print("\n" + "=" * 70 + f"\n  {N}. {title}\n" + "=" * 70)


def run(script, argv, title):
    banner(title)
    return subprocess.run([sys.executable, str(HERE / script)] + argv).returncode


def embedded_fonts(pdf, expected, allow_type3=False):
    """Fail if the PDF embeds a face nobody chose, or holds type as drawn shapes.

    The last line of defence against silent substitution. One missing arrow
    glyph pulls in a whole extra font, and this is the only place it shows.
    """
    banner("embedded fonts: did Chromium substitute anything, or draw type as shapes?")
    try:
        out = subprocess.run(["pdffonts", str(pdf)], capture_output=True,
                             text=True, check=True).stdout
    except (FileNotFoundError, subprocess.CalledProcessError):
        print("  (pdffonts not available: install poppler-utils to check)")
        return 0
    names, type3 = set(), 0
    for line in out.splitlines()[2:]:
        if not line.strip():
            continue
        raw = line.split()[0]
        if " Type 3 " in line or raw.startswith("["):
            type3 += 1
            if raw.startswith("["):
                continue
        names.add(re.sub(r"^[A-Z]{6}\+", "", raw).split("-")[0].split(",")[0])
    print("  embedded: " + ", ".join(sorted(names)))
    if type3:
        print(f"\n{'note' if allow_type3 else 'FAIL'}  {type3} Type 3 font(s): type written into the PDF as drawn shapes.\n"
              "      Chromium does this for a weight or slant it had to fake\n"
              "      (font-weight:700 on a one-weight face), for -webkit-text-stroke,\n"
              "      and for any font file that is not a static TrueType font: most\n"
              "      .otf files and every variable font. Shapes are not hinted and\n"
              "      come out rough in some viewers. Ask only for weights you have\n"
              "      files for, and convert the rest with scripts/make_ttf.py.")
        if not allow_type3:
            return 1
    if not expected:
        print("\n  no expected-font list configured; nothing enforced")
        return 0
    stray = sorted(n for n in names
                   if not any(e.lower() in n.lower() for e in expected))
    if stray:
        print(f"\nFAIL  unexpected fonts embedded: {', '.join(stray)}\n"
              "      A face you did not choose is in the PDF. Usually one\n"
              "      character (an arrow, a dash, a degree sign) that your\n"
              "      faces have no glyph for. Find it and bind it to one that does.")
        return 1
    print("\nPASS  only the faces you chose are embedded.")
    return 0


def main():
    cfg_path = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "check.json")
    if not cfg_path.is_file():
        sys.exit(f"no config at {cfg_path}: see the docstring in {__file__}")
    cfg = json.loads(cfg_path.read_text())
    base = cfg_path.resolve().parent
    html = str(base / cfg["html"])
    pdf = str(base / cfg["pdf"]) if cfg.get("pdf") else None
    page, body = cfg.get("page", ".page"), cfg.get("body", ".body")
    failures = []

    argv = [html, "--page-selector", page, "--body-selector", body]
    if pdf:
        argv += ["--pdf", pdf]
    if cfg.get("png"):
        argv += ["--png", str(base / cfg["png"])]
    if cfg.get("contact"):
        argv += ["--contact", str(base / cfg["contact"])]
    if run("render.py", argv, "render + overflow: is any content being clipped away?"):
        print("\nStopping here. Fix overflow before measuring anything else:\n"
              "every position below is a measurement of the wrong layout.")
        return finish(["overflow"])

    if cfg.get("axes") or cfg.get("max_sizes") or cfg.get("max_edges"):
        argv = [html]
        for name, sel in (cfg.get("axes") or {}).items():
            argv += ["--axis", f"{name}={sel}"]
        if cfg.get("max_sizes"):
            argv += ["--max-sizes", str(cfg["max_sizes"])]
        if cfg.get("max_edges"):
            argv += ["--max-edges", str(cfg["max_edges"]), "--body", body]
        if run("audit.py", argv, "grid + type: one x per axis, two edges, and which sizes are in use?"):
            failures.append("grid/type")

    argv = [html, "--page", page, "--body", body, "--bleed", cfg.get("bleed", ""),
            "--ignore", cfg.get("ignore", "")]
    if cfg.get("ignore_svg"):
        argv += ["--ignore-svg", cfg["ignore_svg"]]
    if run("lint.py", argv, "layout lint: what a reader sees and the DOM hides"):
        failures.append("layout")

    argv = [html, "--page", page, "--body", body, "--head", cfg.get("head", ".rh"),
            "--foot", cfg.get("foot", ".rf")]
    if cfg.get("skip_first"):
        argv += ["--skip-first"]
    if cfg.get("min_fill"):
        argv += ["--min-fill", str(cfg["min_fill"])]
    if run("consistency.py", argv, "consistency: the same furniture, and no empty pages"):
        failures.append("consistency")

    if pdf and embedded_fonts(pdf, cfg.get("fonts") or [], cfg.get("allow_type3", False)):
        failures.append("fonts")

    if pdf:
        try:
            import pymupdf  # noqa: F401
            if run("leading.py", [pdf], "leading: is the gap between lines the same all the way down?"):
                failures.append("leading")
        except ImportError:
            print("\n  (skipping the leading check: pip install pymupdf)")

    if pdf and cfg.get("source"):
        if run("coverage.py", [str(base / cfg["source"]), pdf],
               "coverage: is every word of the source still in the book?"):
            failures.append("coverage")

    if pdf and cfg.get("reference") and (base / cfg["reference"]).is_file():
        if run("refdiff.py", [str(base / cfg["reference"]), pdf],
               "reference: has anything moved since the approved build?"):
            failures.append("reference")

    return finish(failures)


def finish(failures):
    print("\n" + "=" * 70)
    if failures:
        print(f"  FAILED: {', '.join(failures)}\n" + "=" * 70)
        print("\n  Do not ship, and do not describe the book as checked.")
        return 1
    print("  ALL CHECKS PASSED\n" + "=" * 70)
    print("\n  Passing means nothing here is measurably wrong. It does not mean\n"
          "  the book is good. Put the contact sheet in front of a person.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
