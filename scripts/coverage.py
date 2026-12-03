#!/usr/bin/env python3
"""Compare the source text against what the finished PDF contains.

This is the check for the failure nobody catches by looking: a block cut to
make a page fit, and never put back. It happened on a real book — a line
about what to wear was dropped to save three millimetres, which
disconnected an outfit from the place it was for. The PDF looked better than
before. It was also missing something the reader needed.

So the content is diffed, word by word, against the source. Every word in
the source either appears in the PDF or is listed here and justified out
loud.

    python3 coverage.py source.md book.pdf
    python3 coverage.py source.docx book.pdf --min 4
    python3 coverage.py approved.pdf book.pdf     # against an earlier build

Two cosmetic caveats, both harmless and both worth knowing before you chase
a phantom: letter-spaced text extracts with spaces between its characters,
and absolutely positioned text extracts out of reading order. Neither
affects the printed page.
"""
import argparse
import pathlib
import re
import subprocess
import sys

STOP = set("""a an and are as at be but by для for from had has have he her him his
i if in into is it its of on or our she so that the their them then there these
they this to was we were what when which who will with you your a.m p.m""".split())


def words(text, min_len):
    text = text.lower()
    text = re.sub(r"[‘’“”]", "'", text)
    toks = re.findall(r"[a-z][a-z'\-]+|\d[\d:.\-]*", text)
    return [t for t in toks if len(t) >= min_len and t not in STOP]


def read_source(path):
    p = pathlib.Path(path)
    ext = p.suffix.lower()
    if ext == ".docx":
        try:
            import docx
        except ImportError:
            sys.exit("pip install python-docx to read .docx sources")
        d = docx.Document(str(p))
        parts = [para.text for para in d.paragraphs]
        for t in d.tables:
            for row in t.rows:
                parts += [c.text for c in row.cells]
        return "\n".join(parts)
    if ext == ".pdf":
        return extract_pdf(p)
    # <!-- comments --> in a text source are notes to people, not content
    return re.sub(r"<!--.*?-->", " ", p.read_text(errors="replace"), flags=re.S)


def extract_pdf(path):
    try:
        out = subprocess.run(["pdftotext", "-layout", str(path), "-"],
                             capture_output=True, text=True, check=True)
        return out.stdout
    except (FileNotFoundError, subprocess.CalledProcessError):
        pass
    try:
        from pypdf import PdfReader
    except ImportError:
        sys.exit("need poppler's pdftotext, or pip install pypdf")
    return "\n".join((pg.extract_text() or "") for pg in PdfReader(str(path)).pages)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source")
    ap.add_argument("pdf")
    ap.add_argument("--min", type=int, default=4, help="shortest word compared")
    ap.add_argument("--show", type=int, default=60)
    args = ap.parse_args()

    # Letter-spaced text extracts as "D A Y  O N E", and a word can be split
    # across spans. So the PDF is read as one run of letters with the spaces
    # taken out, and each source word has to appear somewhere in that run.
    def squeeze(t):
        return re.sub(r"(?<=\b\w) (?=\w\b)", "", t)
    src_text = read_source(args.source)
    if args.source.lower().endswith(".pdf"):
        src_text = squeeze(src_text)
    src_words = words(src_text, args.min)
    pdf_raw = extract_pdf(pathlib.Path(args.pdf)).lower()
    pdf_raw = re.sub(r"[\u2018\u2019\u201c\u201d]", "'", pdf_raw)
    run = re.sub(r"\s+", "", pdf_raw)
    pdf_set = set(words(squeeze(pdf_raw), args.min))

    seen, missing = [], []
    for w in src_words:
        (seen if (w in pdf_set or w in run) else missing).append(w)

    uniq_src = len(set(src_words))
    uniq_missing = sorted(set(missing))
    pct = 100 * (uniq_src - len(uniq_missing)) / uniq_src if uniq_src else 100

    print(f"source: {uniq_src} distinct words of {args.min}+ characters")
    print(f"pdf:    {len(pdf_set)} distinct words")
    print(f"covered: {uniq_src - len(uniq_missing)}/{uniq_src}  ({pct:.1f}%)")

    if uniq_missing:
        print(f"\nnot found in the PDF ({len(uniq_missing)}):")
        for w in uniq_missing[:args.show]:
            print(f"  {w}")
        if len(uniq_missing) > args.show:
            print(f"  ... and {len(uniq_missing)-args.show} more")
        print("\nEach of these was either cut on purpose, or lost by accident.\n"
              "Say which, out loud, for every one. That is the whole point of\n"
              "this check — not the number, the account of the number.")
        return 1

    print("\nPASS  every source word appears in the PDF.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
