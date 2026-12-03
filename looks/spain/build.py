#!/usr/bin/env python3
"""Spain: four pages of a third look, on the same rules as the other two.

    python3 build.py                           # writes book.html
    python3 ../../scripts/check.py check.json  # renders book.pdf and checks it

A cover, a chapter opener with its first day, a dark page, and a page of
cards. Enough to show every signature piece of the look. People's names and
phone numbers are stand-ins.
"""
import html
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "scripts"))
import fonts  # noqa: E402

fonts.SEARCH_DIRS.insert(0, str(HERE / "fonts"))

SPECS = {
    "Sign":    [("TGHerosCnTT-Regular.ttf", 400, "normal"),
                ("TGHerosCnTT-Bold.ttf", 700, "normal")],
    "Display": [("Lora-Medium.woff2", 500, "normal"),
                ("Lora-Italic.woff2", 400, "italic")],
    "Text":    [("IBMPlexSans-Regular.woff2", 400, "normal")],
    "Data":    [("SpaceMono-Regular.woff2", 400, "normal"),
                ("SpaceMono-Bold.woff2", 700, "normal")],
}
GLYPHS = {"Text": "—’·→à", "Sign": "·’–+&/", "Data": "–~+·", "Display": "–·"}

BOOK = "Spain at a glance"
ROUTE = "Madrid + Barcelona"
DATES = "September 10–20, 2026"
TRAVELLER = "Mara Ellis"         # stand-in name
HOST = "Paolo Ferri"             # stand-in name


def esc(s):
    return html.escape(str(s), quote=False)


def rich(s):
    """Escape, then mark the two things that need a second face on the line:
    [[a phone number]] and an arrow."""
    s = esc(s)
    s = re.sub(r"\[\[(.+?)\]\]", r'<span class="tel">\1</span>', s)
    return s.replace(" → ", ' <span class="arr">→</span> ').replace("\n", "<br>")


def rows(items, kind=""):
    """THE row. items: (label, value) or (label, value, row-class)."""
    out = []
    for it in items:
        k, v, cls = (it + ("",))[:3]
        out.append(f'<div class="row {cls}"><div class="k">{esc(k)}</div>'
                   f'<div class="v">{rich(v)}</div></div>')
    return f'<div class="rows {kind}">{"".join(out)}</div>'


def sched(items):
    body = "".join(f'<div class="row"><div class="k">{esc(t)}</div><div class="v">{esc(p)}</div></div>'
                   for t, p in items)
    return ('<div class="sched"><div class="th"><span>Time</span><span>Plan</span></div>'
            f'<div class="rows">{body}</div></div>')


def callout(title, text, kind=""):
    return f'<div class="callout {kind}"><h4>{esc(title)}</h4><p>{esc(text)}</p></div>'


def box(title, inner):
    return f'<div class="box"><h4>{esc(title)}</h4>{inner}</div>'


def panel(inner):
    return f'<div class="panel">{inner}</div>'


def checker(cols):
    """Two rows of squares, alternating, as one path in a 1-unit grid."""
    d = "".join(f"M{c} {c % 2}h1v1h-1z" for c in range(cols))
    return (f'<svg class="chk" viewBox="0 0 {cols} 2" preserveAspectRatio="none" '
            f'shape-rendering="crispEdges"><path d="{d}"/></svg>')


def band():
    return f'<div class="band">{checker(96)}</div>'


STOPS = 7   # legs of the trip, Madrid to Barcelona


def chapter(number, word, title, when, desc, leg):
    """leg: which of the STOPS this chapter is (1-based)."""
    segs = "".join('<i class="done"></i>' if i < leg else '<i class="now"></i>' if i == leg else "<i></i>"
                   for i in range(1, STOPS + 1))
    return (f'<div class="chap"><div class="ghost">{number:02d}</div>'
            f'<div class="kick">Chapter {esc(word)}</div><h2>{rich(title)}</h2>'
            f'<p class="when">{esc(when)}</p><p class="desc">{esc(desc)}</p>'
            f'<div class="prog"><span>Mad</span>{segs}<span>Bcn</span></div>{checker(96)}</div>')


def day(weekday, date, month, number, title, lead):
    return (f'<div class="day"><div class="mon">{esc(month)}</div><div class="num">{number}</div>'
            f'<div class="kick">{esc(weekday)} · {esc(date)}</div>'
            f'<h2>{esc(title)}</h2><p class="lead">{rich(lead)}</p></div>')


def drivers(items):
    """items: (number, name, team, team colour, standing, note)."""
    return '<div class="drivers">' + "".join(
        f'<div class="driver" style="--team:{colour}"><div class="tile">{n}</div><div class="who">'
        f'<div class="name">{esc(name)}</div><div class="team">{esc(team)}</div>'
        f'<div class="stand">{esc(stand)}</div><p>{esc(note)}</p></div></div>'
        for n, name, team, colour, stand, note in items) + "</div>"


CIRCUIT = ("M193.6 520.3L222 520.3C228.5 520.3 230.9 526.3 226.8 530.1C224.1 532.5 217.7 533.3 "
           "215.5 536C213.4 538.7 214.7 541.1 218.5 541.4C223.6 541.8 228.7 542.8 227.9 545.5"
           "C227.1 548.1 222 548.4 216.9 548.1L197.7 547.1C191.5 546.7 188.8 543.6 190.4 540.1"
           "L195.5 528.7C197.2 525.2 195.8 522.2 193.6 520.3Z")
ORN = ('<div class="orn"><svg viewBox="0 0 8 2" shape-rendering="crispEdges"><path d="'
       + "".join(f"M{c} {c % 2}h1v1h-1z" for c in range(8)) + '"/></svg></div>')
ORN_TRACK = ('<div class="orn track"><svg viewBox="187.4 518.9 44.9 30.9">'
             f'<path d="{CIRCUIT}"/></svg></div>')


def cover():
    art = ('<svg class="art" viewBox="0 0 419.53 595.28" preserveAspectRatio="none" fill="none">'
           '<path d="M125.5 138.9L273.1 138.9C306.8 138.9 319.5 169.8 298.4 189.5C284.4 202.2 250.6 206.4 '
           '239.4 220.5C228.1 234.5 235.2 247.2 254.8 248.6C281.5 250.7 308.3 255.6 304 269.7'
           'C299.8 283.7 273.1 285.1 246.4 283.7L146.6 278.1C114.3 276 100.2 259.8 108.6 241.5'
           'L135.4 182.5C143.8 164.2 136.8 148.8 125.5 138.9Z" stroke="#a35d21" stroke-width="5.62" '
           'stroke-linejoin="round"/>'
           '<path d="M135.4 138.9L263.3 138.9" stroke="#cca483" stroke-width="5.62"/>'
           '<rect x="167.7" y="131.2" width="3.2" height="15.5" fill="#f7edea"/>'
           '<rect x="170.9" y="131.2" width="3.1" height="15.5" fill="#c21f30"/>'
           '<rect x="174" y="131.2" width="3.2" height="15.5" fill="#f7edea"/></svg>')
    return f"""
<section class="page cover dark" data-label="Cover">
  {art}
  <div class="topline">Made for Spain <i>&amp;</i> Portugal</div>
  <div class="flag"></div>
  <div class="event"><b>Spanish Grand Prix</b>Madrid · September 11–13</div>
  <h1>Madrid<br><i>+</i> Barcelona</h1>
  <p class="sub">At a Glance</p>
  <div class="date">{esc(DATES)}</div>
  <div class="line"></div>
  <div class="route"><h4>The route</h4><p>{rich("Madrid arrival → three days of Formula 1 → the Prado and Toledo → high-speed train to Barcelona → Gaudí, art, Empordà and Penedès → fly home via Madrid.")}</p></div>
  <div class="who"><b>{esc(TRAVELLER)}</b>Traveler</div>
  <div class="stay"><span>Four Seasons Madrid</span><span>Mandarin Oriental Barcelona</span></div>
  {checker(112)}
</section>"""


PAGES = [
 ("Madrid", "", [
    chapter(1, "one", "Madrid", "September 10–13",
            "Arrival, then three days at the first Spanish Grand Prix held on Madrid’s new circuit.", 2),
    day("Thursday", "September 10", "Sept", 10, "Arrive in Madrid",
        "Amsterdam → Madrid · settle into the Four Seasons"),
    sched([("1:50 PM", "KLM 1505 departs Amsterdam Schiphol."),
           ("4:25 PM", "Arrive Madrid. Meet the private driver in the Arrivals Hall; look for a "
                       "sign with your name."),
           ("Evening", "Check in at Four Seasons Madrid. Evening at leisure.")]),
    box("What to wear", rows([
        ("Travel", "Elevated travel casual; blue Adidas or comfortable flat sandals.", "a"),
        ("Change", "Check-in, then the evening is at leisure — the first chance to change.", "b")],
        "plain")),
    rows([("Transfer", "Private sedan from Madrid airport to Four Seasons Madrid."),
          ("Keep handy", "Passport, phone and hotel confirmation.")], "dotted"),
    panel(rows([("Four Seasons", "C. de Sevilla 3 · [[+34 910 883 333]]\n"
                                 "Grand Premier room · breakfast included")])),
 ]),
 ("Race day", "dark", [
    band(),
    day("Sunday", "September 13", "Sept", 13, "Spanish Grand Prix",
        "The main event: strategy, pit stops and championship points."),
    sched([("10:00 AM", f"Meet {HOST.split()[0]} and the driver in the Four Seasons lobby."),
           ("1:00–1:30", "Drivers’ Parade — see the full grid before the race."),
           ("3:00–~5:00", "Spanish Grand Prix.")]),
    callout("What today means",
            "This is the race that counts. The top 10 finishers earn championship points; the "
            "winner earns 25. Watch the start, pit-stop timing, tire strategy and any safety-car "
            "restart."),
    callout("F1 tip",
            "Be in position before the parade and race start. Follow four drivers from the "
            "spotter’s guide instead of trying to track all 22 cars.", "gold"),
    box("What to wear", rows([
        ("At the circuit", "Your strongest F1 dress with sunglasses, a small bag and secure "
                           "comfortable flats or sandals.", "a"),
        ("One look", "10:00 AM lobby meet through the finish, around 5:00 PM.", "b")], "plain")),
    rows([("Keep handy", "Photo ID and F1 credential / lanyard.")]),
    panel(rows([("F1 host", f"{HOST} · [[+34 600 555 010]] · transport [[+34 600 555 011]]")])),
 ]),
 ("Spotter’s guide", "", [
    chapter(6, "six", "F1 spotter’s\nguide", "Who to watch",
            "Standings as of August 31, 2026 — before Monza and Madrid.", 7),
    drivers([
        (12, "Kimi Antonelli", "Mercedes", "#00a19c", "Championship leader · 242 points",
         "The young Italian has five wins and is the center of the 2026 title fight."),
        (63, "George Russell", "Mercedes", "#00a19c", "Second · 183 points",
         "Antonelli’s teammate. Comparing the two identical cars makes their rivalry easy to "
         "follow."),
        (44, "Lewis Hamilton", "Ferrari", "#c21f30", "Tied second · 183 points",
         "Seven-time champion, global superstar and winner of the earlier 2026 "
         "Barcelona-Catalunya race."),
        (1, "Lando Norris", "McLaren", "#ff8000", "Fourth · 159 points",
         "Reigning champion with momentum after consecutive wins in Hungary and the "
         "Netherlands."),
    ]),
 ]),
]


def page(n, label, cls, blocks):
    orn = ORN_TRACK if "dark" in cls else ORN
    return f"""
<section class="page {cls}" data-label="{n:02d} {esc(label)}">
  <header class="rh"><span><b>{esc(BOOK)}</b><i>/</i>{esc(ROUTE)}</span><span>{esc(label)}</span></header>
  <div class="body">{''.join(blocks)}</div>
  <footer class="rf">{orn}<span>{esc(TRAVELLER)} · {esc(DATES)}</span><span class="pn">{n:02d}</span></footer>
</section>"""


def main():
    face_css = fonts.require(SPECS)
    # A row's label and its time sit beside body text: give both the text
    # face's ascent and descent, so all three land on one baseline.
    face_css += "\n" + fonts.aligned_face("Label", "TGHerosCnTT-Bold.ttf", 700, 6.8,
                                          like="IBMPlexSans-Regular.woff2", like_pt=8)
    face_css += "\n" + fonts.aligned_face("Time", "SpaceMono-Bold.woff2", 700, 7,
                                          like="IBMPlexSans-Regular.woff2", like_pt=8)
    for family, chars in GLYPHS.items():
        fonts.require_glyphs(SPECS, chars, only=family)
    out = [cover()] + [page(n, *p) for n, p in enumerate(PAGES, 1)]
    doc = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>{esc(BOOK)}</title>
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
