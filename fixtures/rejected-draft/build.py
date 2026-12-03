#!/usr/bin/env python3
"""The draft that passed six checks and was rejected on sight.

Kept as a fixture, deliberately unfixed. It has one x per axis, no overflow,
consistent furniture, the right fonts and every word of its source. It is also
half empty, its tints are clipped flush against their own text, its band text
sits against the top of the band, its rows are three different heights and its
rules double up. Five checks were written from that rejection, and this is the
page they are tested against. See reference/feedback-to-check.md.

    python3 build.py && python3 ../../scripts/check.py check.json   # must FAIL
"""
import html
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import fonts  # noqa: E402

fonts.SEARCH_DIRS.insert(0, str(ROOT / "looks" / "san-luis" / "fonts"))

HERE = pathlib.Path(__file__).resolve().parent

# ---------------------------------------------------------------------------
# Faces. Four, each with one job. Swap the filenames; keep the four roles.
# ---------------------------------------------------------------------------
SPECS = {
    "Display": [("YoungSerif-Regular.ttf", 400, "normal")],
    "Text":    [("WorkSans-Regular.ttf", 400, "normal")],
    "Sign":    [("NationalPark-Regular.ttf", 400, "normal"),
                ("NationalPark-Bold.ttf", 700, "normal")],
    "Note":    [("CrimsonPro-Italic.ttf", 400, "italic")],
}

# Every non-ASCII character used anywhere in the content below. Add to this
# list before you add a character to the copy, not after.
GLYPHS = "\u2013\u2014\u00b7\u2019\u201c\u201d\u00b0"   # must exist in every face

# ---------------------------------------------------------------------------
# Content
# ---------------------------------------------------------------------------
TITLE = "Two Days in Trieste"

DAY_ONE = [
    ("09:30", "Coffee at Caffè San Marco, then the long way to the waterfront.", False),
    ("11:00", "Castello di Miramare|TAG| — the garden first, the rooms after.", True),
    ("13:15", "Lunch at Al Bagatto. Book the early sitting.", True),
    ("15:30", "Back at the hotel. Time to change before dinner.", False),
    ("16:30", "Piazza Unità d'Italia at the hour the light turns.", False),
    ("20:00", "Dinner at Harry's Piccolo.", True),
]

DAY_TWO = [
    ("08:45", "Tram to Opicina. Sit on the right going up.", False),
    ("10:30", "Grotta Gigante|TAG| \u2014 cold inside, whatever it is outside.", True),
    ("13:00", "Lunch at an osmiza in the Carso. Cash only.", False),
    ("16:00", "Risiera di San Sabba. Allow an hour, and quiet after.", False),
    ("19:30", "Last night: Pepenero Pepebianco.", True),
]

FACTS = [
    ("Stay", "Hotel Duchi, Piazza Unità d'Italia 2"),
    ("Arrive", "Trieste Airport, 40 min by bus 51"),
    ("Cash", "Osmize and the Carso markets are cash only"),
    ("Weather", "Bora wind in spring: cold, dry, loud"),
]

WEAR = {
    "Miramare": "Flat shoes for the garden path. The rooms are warm; layers come off.",
    "Dinner": "You are back at the hotel at 15:30, so change then. Jacket for Harry's.",
    "Grotta": "11°C year round. Bring the coat you wore on the plane.",
}

# ---------------------------------------------------------------------------
# Components
# ---------------------------------------------------------------------------
TAG = '<span class="tag">booked</span>'


def esc(s):
    return html.escape(str(s), quote=False)


def band(left, right=""):
    return f'<div class="band"><span>{esc(left)}</span><span>{esc(right)}</span></div>'


def rows(items):
    """The one row component. Label at x=0, value at x=--val. Used by every
    label/value block in the book, so none of them can drift."""
    body = "".join(
        f'<div class="row"><div class="k">{esc(k)}</div>'
        f'<div class="v">{v}</div></div>' for k, v in items)
    return f'<div class="rows">{body}</div>'


def sched(items):
    """items: (time, plan, booked). A plan may place the tag with |TAG|;
    otherwise it is appended, which reads badly when the row carries a second
    sentence after the event name."""
    out = []
    for t, p, booked in items:
        if "|TAG|" in p:
            head, tail = p.split("|TAG|", 1)
            cell = esc(head) + (TAG if booked else "") + esc(tail)
        else:
            cell = esc(p) + (TAG if booked else "")
        out.append(f'<tr><td class="t">{esc(t)}</td><td class="p">{cell}</td></tr>')
    return ('<table class="sched"><colgroup><col class="t"><col></colgroup>'
            "<tbody>" + "".join(out) + "</tbody></table>")


def callout(title, *paras):
    ps = "".join(f"<p>{p}</p>" for p in paras)
    return f'<div class="callout"><h3>{esc(title)}</h3>{ps}</div>'


def panel(inner):
    return f'<div class="panel">{inner}</div>'


def wear(pairs):
    """A heading, then one labelled row per place. The heading is not
    decoration: the source document called this section "what to wear", and
    coverage.py counts that word."""
    return '<h3>What to wear</h3>' + "".join(
        f'<div class="wear"><div class="lab">{esc(k)}</div>'
        f'<div class="txt">{esc(v)}</div></div>' for k, v in pairs.items())


def page(label, head_l, head_r, inner, foot_l="", density="tight"):
    return f"""
<section class="page {density}" data-label="{esc(label)}">
  <header class="rh"><span>{esc(head_l)}</span><span>{esc(head_r)}</span></header>
  <div class="body">{inner}</div>
  <footer class="rf"><span>{esc(foot_l or TITLE)}</span><span class="pn"></span></footer>
</section>"""


def cover():
    return f"""
<section class="page cover" data-label="Cover">
  <div>
    <div class="kicker">A short book</div>
    <div class="rule-x"></div>
  </div>
  <div>
    <h1>Two Days<br>in Trieste</h1>
    <div class="rule-x"></div>
    <p class="sub">Miramare, the Carso, and the square that opens onto the sea.</p>
  </div>
  <div class="foot"><span>April</span><span>Hotel Duchi</span></div>
</section>"""


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------
def main():
    face_css = fonts.require(SPECS)
    fonts.require_glyphs(SPECS, GLYPHS)
    fonts.require_glyphs(SPECS, "\u2192", only="Sign")  # arrows ride .arw alone

    pages = [cover()]

    pages.append(page(
        "Before you go", "Trieste", "Before you go",
        band("Before you go", "practical")
        + '<p class="lead">Four things that change what you pack and how you '
          'get anywhere. Everything else can be decided on the day.</p>'
        + rows(FACTS)
        + callout("The bora",
                  "A dry north-easterly that arrives without much warning and "
                  "makes the waterfront unpleasant rather than dangerous. It "
                  "passes in a day. The cafés are the plan when it comes."),
        density="tight"))

    pages.append(page(
        "Day one", "Trieste", "Day one · Miramare",
        band("Day one", "Miramare and the square")
        + '<h2>The castle, then the water</h2>'
        + '<p class="lead">One thing in the morning, one in the evening, and a '
          'long gap in the middle that is the point of the day.</p>'
        + sched(DAY_ONE)
        + wear({k: WEAR[k] for k in ("Miramare", "Dinner")}),
        density="tight"))

    pages.append(page(
        "Day two", "Trieste", "Day two · the Carso",
        band("Day two", "up the hill")
        + '<h2>Opicina and the Carso</h2>'
        + '<p class="lead">Up on the tram, across the plateau on foot, and back '
          'down for the last dinner.</p>'
        + sched(DAY_TWO)
        + wear({"Grotta": WEAR["Grotta"]})
        + panel(rows([
            ("Tram", "Runs every 20 min from Piazza Oberdan → Opicina"),
            ("Osmize", "Open by rotation; the list changes weekly"),
        ])),
        density="tighter"))

    pages.append(page(
        "Notes", "Trieste", "Notes",
        band("Notes", "")
        + rows([("Bus 51", "Airport to Piazza Oberdan, buy at the machine"),
                ("Harry's", "Jacket, no tie"),
                ("Risiera", "Free entry, closed Mondays")])
        + callout("If a day falls apart",
                  "The Caffè degli Specchi is open late and faces the water. "
                  "Two days is enough for one plan to fail without the trip "
                  "failing with it.")
        + '<div class="orn">· · ·</div>',
        density="tight"))

    doc = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>{esc(TITLE)}</title>
<style>
{face_css}
</style>
<link rel="stylesheet" href="style.css">
</head><body>
{''.join(pages)}
</body></html>"""

    # Every arrow in the book comes from the one face that has the glyph.
    arrow = '<span class="arw">&#8594;</span>'
    for form in ("→", "&rarr;", "&#8594;"):
        doc = doc.replace(form, arrow)
    doc = doc.replace(f'class="arw">{arrow}<', 'class="arw">&#8594;<')

    out = HERE / "book.html"
    out.write_text(doc)
    print(f"{len(pages)} pages -> {out}")


if __name__ == "__main__":
    main()
