#!/usr/bin/env python3
"""Locate font files on this machine and emit @font-face CSS.

Silent font fallback is the most expensive bug in this pipeline. The page
looks right on screen, and the PDF ships with Liberation or DejaVu standing
in for a face you never chose. Nobody notices until it is printed.

So nothing here falls back in silence. Ask for a face, and you either get it
or you get told. Same for glyphs: a face can be present and still lack the one
arrow or the one math symbol your layout leans on, and Chromium will fill
that single character from a different font without a word.

Usage in a build script:

    import fonts
    SPECS = {
        "Display": [("YoungSerif-Regular.ttf", 400, "normal")],
        "Text":    [("Lora-Regular.ttf", 400, "normal"),
                    ("Lora-Bold.ttf", 700, "normal"),
                    ("Lora-Italic.ttf", 400, "italic")],
    }
    css = fonts.require(SPECS)              # raises on anything missing
    fonts.require_glyphs(SPECS, "→≈–—·")    # raises on missing glyphs
"""
import os
import sys
from pathlib import Path

# Searched in order. Add your own directory at the front via PAGED_PDF_FONTS.
SEARCH_DIRS = [
    os.environ.get("PAGED_PDF_FONTS", ""),
    "./fonts",
    "../fonts",
    # Anthropic skill font libraries, when running inside a Claude session
    "/mnt/skills/examples/canvas-design/canvas-fonts",
    os.path.expanduser("~/.claude/skills"),
    # Common system locations
    "/usr/share/fonts/truetype/google-fonts",
    "/usr/share/fonts/truetype",
    "/usr/share/fonts/opentype",
    "/usr/share/fonts",
    "/usr/share/texmf/fonts/opentype/public/tex-gyre",
    "/usr/local/share/fonts",
    os.path.expanduser("~/.fonts"),
    os.path.expanduser("~/Library/Fonts"),
    "/Library/Fonts",
    "/System/Library/Fonts",
    "C:/Windows/Fonts",
]

_cache = {}


def find(filename):
    """Absolute path to a font file, searching recursively. None if absent."""
    if filename in _cache:
        return _cache[filename]
    for d in SEARCH_DIRS:
        if not d:
            continue
        base = Path(d)
        if not base.is_dir():
            continue
        direct = base / filename
        if direct.is_file():
            _cache[filename] = str(direct.resolve())
            return _cache[filename]
        try:
            for hit in base.rglob(filename):
                if hit.is_file():
                    _cache[filename] = str(hit.resolve())
                    return _cache[filename]
        except (PermissionError, OSError):
            continue
    _cache[filename] = None
    return None


def resolve(specs):
    """specs: {family: [(filename, weight, style), ...]}
    Returns (found, missing). found maps (family, weight, style) -> path."""
    found, missing = {}, []
    for family, faces in specs.items():
        for filename, weight, style in faces:
            path = find(filename)
            if path:
                found[(family, weight, style)] = path
            else:
                missing.append((family, filename))
    return found, missing


def face_css(specs, embed=False):
    """@font-face rules for every face that was found."""
    found, _ = resolve(specs)
    rules = []
    for (family, weight, style), path in sorted(found.items()):
        if embed:
            import base64
            mime = {"otf": "font/otf", "woff": "font/woff", "woff2": "font/woff2"}.get(
                path.lower().rsplit(".", 1)[-1], "font/ttf")
            with open(path, "rb") as fh:
                b64 = base64.b64encode(fh.read()).decode()
            src = f"url(data:{mime};base64,{b64})"
        else:
            src = f"url('file://{path}')"
        rules.append(
            f"@font-face{{font-family:'{family}';font-weight:{weight};"
            f"font-style:{style};src:{src};font-display:block;}}"
        )
    return "\n".join(rules)


def require(specs, embed=False):
    """face_css, but refuses to return anything if a face is missing."""
    _, missing = resolve(specs)
    if missing:
        lines = [f"  {fam}: {fn}" for fam, fn in missing]
        raise SystemExit(
            "Missing font files — the build is stopping rather than letting\n"
            "Chromium substitute a face you did not choose:\n"
            + "\n".join(lines)
            + "\n\nPut the files in ./fonts/ or set PAGED_PDF_FONTS to a directory\n"
              "that holds them, then build again."
        )
    return face_css(specs, embed=embed)


def has_glyph(path, ch):
    """Does this font file contain a glyph for this character?"""
    try:
        from fontTools.ttLib import TTFont
    except ImportError:
        return None  # unknown; install fonttools to check
    try:
        font = TTFont(path, fontNumber=0, lazy=True)
        for table in font["cmap"].tables:
            if ord(ch) in table.cmap:
                return True
        return False
    except Exception:
        return None


def glyph_report(specs, chars, only=None):
    """[(family, filename, char)] for every face/char pair that is missing.

    only: restrict the check to one family. Use it for a character you have
    deliberately bound to a single face in CSS, which is the right answer for
    arrows and other symbols the text faces do not carry.
    """
    found, _ = resolve(specs)
    gaps = []
    for (family, weight, style), path in sorted(found.items()):
        if only and family != only:
            continue
        for ch in chars:
            if has_glyph(path, ch) is False:
                gaps.append((family, os.path.basename(path), ch))
    return gaps


def require_glyphs(specs, chars, only=None):
    """Refuse to continue if a face lacks a character the layout uses.

    Pass every non-ASCII character in your content: dashes, middots, curly
    quotes, degree signs, arrows. One of them is always missing from one of
    the faces, and Chromium fills the gap from an unrelated font without
    saying so, which nobody sees until it is printed.

        fonts.require_glyphs(SPECS, "–—·’°")           # in every face
        fonts.require_glyphs(SPECS, "→", only="Sign")  # bound to one face

    The second form is the pattern: when a character is missing from your text
    faces, do not change the text faces. Wrap it in a span bound to the one
    face that has it, and assert that here.
    """
    gaps = glyph_report(specs, chars, only=only)
    if gaps:
        lines = [f"  {fam} ({fn}) has no glyph for {ch!r} (U+{ord(ch):04X})"
                 for fam, fn, ch in gaps]
        where = f" in family {only!r}" if only else ""
        raise SystemExit(
            f"Missing glyphs{where}. Chromium will fill these from an unrelated\n"
            "font and the substitution is invisible on screen:\n"
            + "\n".join(lines)
            + "\n\nEither bind those characters to a face that has the glyph with\n"
              "  fonts.require_glyphs(SPECS, \"...\", only=\"Sign\")\n"
              "and a span in the CSS, or drop them from the content."
        )


def metrics(path):
    """(ascent, descent) as fractions of the em, the pair a browser lays out with."""
    from fontTools.ttLib import TTFont
    f = TTFont(path, lazy=True)
    upm, os2, hhea = f["head"].unitsPerEm, f["OS/2"], f["hhea"]
    if os2.fsSelection & (1 << 7):                      # USE_TYPO_METRICS
        return os2.sTypoAscender / upm, -os2.sTypoDescender / upm
    return hhea.ascent / upm, -hhea.descent / upm


def aligned_face(family, filename, weight, size_pt, like, like_pt, style="normal"):
    """An @font-face for a label face that will sit beside a text face.

    Two faces side by side, top-aligned on the same line-height, only share a
    baseline if they have the same ascent and descent in pixels. They never do
    by themselves, so a label lands a pixel above or below its value, on every
    row, and it reads as a wobble. This declares the label face again under a
    new family name with ascent-override and descent-override set so that, at
    `size_pt`, it measures exactly what the `like` face measures at `like_pt`.
    The letters do not change. Only where the line box thinks they are.

        css += fonts.aligned_face("Label", "MySans-Bold.ttf", 700, 6.8,
                                  like="MyText-Regular.ttf", like_pt=8)
    """
    path, ref = find(filename), find(like)
    if not path or not ref:
        raise SystemExit(f"aligned_face: cannot find {filename if not path else like}")
    asc, desc = metrics(ref)
    px = lambda pt: pt * 96 / 72
    a = round(asc * px(like_pt)) / px(size_pt)          # browsers round metrics to whole px
    d = round(desc * px(like_pt)) / px(size_pt)
    return (f"@font-face{{font-family:'{family}';font-weight:{weight};font-style:{style};"
            f"src:url('file://{path}');font-display:block;"
            f"ascent-override:{a * 100:.3f}%;descent-override:{d * 100:.3f}%;line-gap-override:0%;}}")


if __name__ == "__main__":
    # Report which of the searched directories exist on this machine.
    print("Font directories found:")
    for d in SEARCH_DIRS:
        if d and Path(d).is_dir():
            n = sum(1 for _ in Path(d).rglob("*.ttf")) + sum(1 for _ in Path(d).rglob("*.otf"))
            print(f"  {d}  ({n} files)")
    if len(sys.argv) > 1:
        print()
        for name in sys.argv[1:]:
            print(f"{name}: {find(name) or 'NOT FOUND'}")
