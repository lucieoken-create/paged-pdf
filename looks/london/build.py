#!/usr/bin/env python3
"""London: four pages of a second look, on the same rules as looks/san-luis.

    python3 build.py                           # writes book.html
    python3 ../../scripts/check.py check.json  # renders book.pdf and checks it

A cover, the trip at a glance with its six tickets, one day, and the page that
follows it. Enough to show every signature piece of the look.
"""
import html
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "scripts"))
import fonts  # noqa: E402

fonts.SEARCH_DIRS.insert(0, str(HERE / "fonts"))

SPECS = {
    "Display": [("TGPagellaTT-Bold.ttf", 700, "normal"),
                ("TGPagellaTT-Italic.ttf", 400, "italic")],
    "Text":    [("IBMPlexSans-Regular.woff2", 400, "normal"),
                ("IBMPlexSans-SemiBold.woff2", 600, "normal")],
    "Sign":    [("TGHerosTT-Regular.ttf", 400, "normal"),
                ("TGHerosTT-Bold.ttf", 700, "normal")],
    "Data":    [("SpaceMono-Regular.woff2", 400, "normal"),
                ("SpaceMono-Bold.woff2", 700, "normal")],
}
GLYPHS = {"Text": "—’·", "Sign": "·’–", "Data": "–~",
          "Display": "’"}

PLACE = "London"
DATES = "4–7 September 2026"
TRAVELLER = "Mara Ellis"        # stand-in name


def esc(s):
    return html.escape(str(s), quote=False)


def rows(items, kind=""):
    """THE row. items: (label, value) or (label, value, row-class). A value may
    carry one <b>lead-in</b>, written as 'Lead-in.| rest'."""
    out = []
    for it in items:
        k, v, cls = (it + ("",))[:3]
        if "|" in v:
            lead, rest = v.split("|", 1)
            v = f"<b>{esc(lead)}</b>{esc(rest)}"
        else:
            v = esc(v)
        out.append(f'<div class="row {cls}"><div class="k">{esc(k)}</div>'
                   f'<div class="v">{v}</div></div>')
    return f'<div class="rows {kind}">{"".join(out)}</div>'


def sec(*parts):
    return f'<h3 class="sec">{" · ".join(esc(p) for p in parts)}</h3>'


def note(text, size=""):
    return f'<p class="note {size}">{esc(text)}</p>'


def panel(inner):
    return f'<div class="panel">{inner}</div>'


def box(title, inner):
    return f'<div class="box"><h4>{esc(title)}</h4>{inner}</div>'


def sched(items):
    """items: (time, plan, booked). The tag goes where |TAG| is, else at the end."""
    out = []
    for t, p, booked in items:
        tag = '<span class="tag">Booked</span>' if booked else ""
        cell = esc(p).replace("|TAG|", tag) if "|TAG|" in p else esc(p) + tag
        out.append(f'<div class="row{" booked" if booked else ""}"><div class="k">{esc(t)}</div>'
                   f'<div class="v">{cell}</div></div>')
    return ('<div class="sched"><div class="th"><span>Time</span><span>Plan</span></div>'
            f'<div class="rows">{"".join(out)}</div></div>')


def tickets(items):
    """items: (day, time, title, italic title, where...)."""
    out = []
    for day, time, title, ital, *where in items:
        name = esc(title) + (f"<em>{esc(ital)}</em>" if ital else "")
        out.append(f'<div class="ticket"><div class="stub"><div class="dow">{esc(day)}</div>'
                   f'<div class="time">{esc(time)}</div></div><div class="main"><h3>{name}</h3>'
                   f'<div class="where">{" · ".join(esc(w) for w in where)}</div></div></div>')
    return f'<div class="tickets">{"".join(out)}</div>'


def day(weekday, date, month, number, title, lead):
    return (f'<div class="day"><div class="mon">{esc(month)}</div><div class="num">{number}</div>'
            f'<div class="kick">{esc(weekday)} · {esc(date)}</div>'
            f'<h2>{esc(title)}</h2><p class="lead">{esc(lead)}</p></div>')


def entries(items, start=1):
    return "".join(
        f'<div class="entry"><div class="n">{n:02d}</div><div><h3>{esc(t)}</h3>'
        f'<p>{esc(p)}</p></div></div>' for n, (t, p) in enumerate(items, start))


ORN = ('<div class="orn"><svg viewBox="0 0 48 8">'
       + "".join(f'<rect x="{i*4}" y="{0 if i % 2 == 0 else 4}" width="4" height="4"/>'
                 for i in range(12)) + "</svg></div>")


def cover():
    hatch = [(165.9, 202.2, 170.7, 239.1), (170.9, 184.9, 179.7, 253.3),
             (180.2, 170.8, 191.9, 262.8), (192.4, 161.6, 205.8, 266.2),
             (206.4, 158.4, 219.8, 263.2), (220.3, 161.6, 232.2, 254.3),
             (232.6, 170.8, 241.5, 240.3), (241.9, 184.9, 246.7, 223.2),
             (246.9, 202.2, 246.9, 222.4)]
    art = ('<svg class="art" viewBox="0 0 419.5 595.3" preserveAspectRatio="none" fill="none">'
           '<path d="M211.1 103C252.3 103 277.7 153.7 280.8 210.7C284 272.5 255.5 351.7 206.4 351.7'
           'C158.9 350.1 133.5 267.7 136.7 204.4C139.9 145.8 171.5 103 211.1 103Z" '
           'stroke="#e9c7a0" stroke-width="3.56" opacity=".9"/>'
           '<ellipse cx="206.4" cy="212.3" rx="41.2" ry="53.9" stroke="#e9c7a0" stroke-width="2.06" opacity=".45"/>'
           + "".join(f'<path d="M{a} {b}L{c} {d}" stroke="#93a9c4" stroke-width="1.03" opacity=".9"/>'
                     for a, b, c, d in hatch) + "</svg>")
    return f"""
<section class="page cover" data-label="Cover">
  {art}
  <div class="topline"><span>Admit one</span><span>London · 2026</span></div>
  <h1>{PLACE}</h1>
  <p class="sub">Four days of museums, friends and theatre</p>
  <div class="date">Friday 4 – Monday 7 September 2026</div>
  <div class="line"></div>
  <div class="stats"><div><span>Days</span><b>04</b></div><div><span>Fixed</span><b>06</b></div>
    <div><span>Galleries</span><b>04</b></div><div><span>Traveller</span><b>{esc(TRAVELLER)}</b></div></div>
</section>"""


PAGES = [
 ("At a glance", "tighter", [
    sec("The trip at a glance"),
    rows([("Friday", "Solo museums + Soho restaurant roulette."),
          ("Saturday", "Friends + neighborhoods + contemporary art + poetry + Hackney."),
          ("Sunday", "London outdoors + quintessential roast + Shakespeare."),
          ("Monday", "Thames + contemporary art + museum lunch + train.")]),
    panel(rows([("Base", "The Soho Hotel · Soho")])),
    sec("Six fixed points"),
    note("Five are booked. The Cecily Brown show is free and you walk in."),
    tickets([("Fri 4", "6:45 PM", "Hepworth in Colour", "", "Courtauld Gallery", "Somerset House"),
             ("Sat 5", "~11:45", "Cecily Brown: ", "Picture Making", "Serpentine South", "Free, walk in"),
             ("Sat 5", "4:00 PM", "Poetry Reading", "", "Serpentine Pavilion", "Optional"),
             ("Sun 6", "3:00 PM", "Sunday roast", "", "The Devonshire"),
             ("Sun 6", "6:30 PM", "", "Love’s Labour’s Lost", "Shakespeare’s Globe", "Bankside"),
             ("Mon 7", "10:15 AM", "Frida: ", "The Making of an Icon", "Tate Modern", "Bankside")]),
 ]),
 ("Friday", "tighter", [
    day("Friday", "September 4", "Sept", 4, "Arrival + British Museum + Courtauld + Soho",
        "Museums between the train and a Soho dinner."),
    sched([("1:57 PM", "Eurostar arrives London St Pancras.", False),
           ("~2:30–3:15", "Travel to The Soho Hotel; check in and drop bags.", False),
           ("3:45–5:45", "British Museum — highlights: Egypt and the Rosetta Stone, Assyrian "
                              "reliefs, the Parthenon galleries, Sutton Hoo and the Lewis Chessmen.", False),
           ("5:45–6:30", "Walk south through Bloomsbury and Holborn toward Somerset House.", False),
           ("6:45 PM", "Hepworth in Colour — Courtauld Gallery.", True),
           ("~8:00 PM", "Walk back toward Soho for dinner.", False),
           ("Evening", "Soho drinks or a wander, if desired.", False)]),
    box("What to wear", rows([
        ("All day", "Polished walking look — trousers, skirt or a casual dress with lace-up "
                    "Adidas flats. Light layer; compact umbrella if Friday stays showery.", "red"),
        ("Change", "Check-in at 2:30 is the hotel window. The plan goes straight from the "
                   "Courtauld to dinner, so one look carries the whole day.", "ochre")], "plain")),
    rows([("Keep handy", "Courtauld ticket, umbrella, charger.")]),
 ]),
 ("Friday", "tightest", [
    sec("Dinner", "Walk-in plan"),
    note("Nothing is booked tonight. Work down the list from the Courtauld.", "body-size"),
    rows([("1 · Impala", "First choice.| Head there directly from the Courtauld and try for the "
                              "bar or kitchen counter. Reservation alerts on."),
          ("2 · Kiln", "Excellent fallback; particularly good for a solo counter dinner and "
                            "built for walk-ins."),
          ("3 · The Palomar", "Try the bar or counter. Lively open-kitchen atmosphere."),
          ("4 · Koya Soho", "Easy, casual fallback for udon at the counter if you don’t "
                                 "want to wait anywhere."),
          ("Wildcard Noble Rot Soho", "If a Friday reservation opens and you want to lock "
                                      "something in, this is the best reservation alternative.")],
         "dotted"),
    sec("What you’re seeing", "Friday"),
    entries([
        ("British Museum", "Founded in 1753, it was the first national public museum in the "
                           "world. Its collection is vast and global, with particular strengths in "
                           "ancient Egypt, Greece, Assyria, and early medieval Britain."),
        ("Somerset House", "A grand neoclassical complex on the Strand with a long history tied "
                           "to government, learned societies, and the arts. Today it’s a major "
                           "cultural venue and home to the Courtauld Gallery."),
        ("The Courtauld Gallery", "A small but exceptional collection housed at Somerset House, "
                                  "especially strong in Impressionist and Post-Impressionist "
                                  "painting. It’s one of those museums where the scale is "
                                  "manageable but the quality is unusually high."),
        ("Hepworth in Colour", "Barbara Hepworth is best known for modernist sculpture, but this "
                               "exhibition focuses on her use of color across sculpture, painting, "
                               "and studio practice. It’s a useful way to see a more "
                               "experimental side of an artist often reduced to clean white forms."),
    ]),
 ]),
]


def page(n, label, density, blocks):
    return f"""
<section class="page {density}" data-label="{n:02d} {esc(label)}">
  <header class="rh"><span><b>{PLACE}</b><i>/</i>{DATES}</span><span>{esc(label)}</span></header>
  <div class="body">{''.join(blocks)}</div>
  <footer class="rf">{ORN}<span>{esc(TRAVELLER)}</span><span class="pn">{n:02d}</span></footer>
</section>"""


def main():
    face_css = fonts.require(SPECS)
    # row labels sit beside body text: give them the text face's ascent and descent
    face_css += "\n" + fonts.aligned_face("Label", "TGHerosTT-Bold.ttf", 700, 6.8,
                                          like="IBMPlexSans-Regular.woff2", like_pt=8)
    for family, chars in GLYPHS.items():
        fonts.require_glyphs(SPECS, chars, only=family)
    out = [cover()] + [page(n, *p) for n, p in enumerate(PAGES, 1)]
    doc = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>{PLACE}</title>
<style>
{face_css}
</style>
<link rel="stylesheet" href="style.css">
</head><body>{''.join(out)}
</body></html>"""
    (HERE / "book.html").write_text(doc)
    print(f"{len(out)} pages -> {HERE / 'book.html'}")


if __name__ == "__main__":
    main()
