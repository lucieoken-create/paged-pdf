#!/usr/bin/env python3
"""San Luis: a compact guide. Content first, components second, pages last.

    python3 build.py                        # writes book.html
    python3 ../../scripts/check.py check.json  # renders book.pdf and checks it

Nothing in this file computes a column width or a font size. Every component
emits markup that rides the tokens at the top of style.css.
"""
import html
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "scripts"))
import fonts  # noqa: E402

fonts.SEARCH_DIRS.insert(0, str(HERE / "fonts"))

# Five faces, one job each. See the comment block at the top of style.css.
SPECS = {
    "Display": [("YoungSerif-Regular.ttf", 400, "normal")],
    "Text":    [("WorkSans-Regular.ttf", 400, "normal")],
    "Sign":    [("NationalPark-Regular.ttf", 400, "normal"),
                ("NationalPark-Bold.ttf", 700, "normal")],
    "Data":    [("GeistMono-Regular.ttf", 400, "normal"),
                ("GeistMono-Bold.ttf", 700, "normal")],
    "Note":    [("CrimsonPro-Italic.ttf", 400, "italic")],
}
# Every non-ASCII character the copy uses, by the face that has to carry it.
GLYPHS = {
    "Text": "—–’°²€öüé",
    "Sign": "’–·",
    "Data": "·−–",
    "Note": "—’",
    "Display": "·ö",
}

# ---------------------------------------------------------------------------
# Content
# ---------------------------------------------------------------------------
PLACE = "San Luis"
DATES = "6–10 September 2026"
GUESTS = "Mara & Theo"          # stand-in names

# chapter key -> (running-head label, contents title)
CHAPTERS = {
    "start":   ("Start here",     "Start here"),
    "hotel":   ("The hotel",      "The hotel"),
    "shapes":  ("Day shapes",     "Three flexible day shapes"),
    "walks":   ("Walks",          "Walks and hikes"),
    "merano":  ("Merano",         "Merano"),
    "around":  ("Getting around", "Getting around"),
    "pack":    ("Practical",      "Packing and practicals"),
    "contact": ("Contacts",       "Useful contacts"),
}


# ---------------------------------------------------------------------------
# Components
# ---------------------------------------------------------------------------
def esc(s):
    return html.escape(str(s), quote=False)


def rows(items, kind=""):
    """THE row. (label, value) pairs on the one grid. A value may be a list of
    lines; a line that starts with '+' is a phone number and is set in Data."""
    out = []
    for k, v in items:
        if isinstance(v, (list, tuple)):
            v = "<br>".join(
                f'<span class="num">{esc(x)}</span>' if x.startswith("+") else esc(x)
                for x in v)
        else:
            v = esc(v)
        out.append(f'<div class="row"><div class="k">{esc(k)}</div>'
                   f'<div class="v">{v}</div></div>')
    cls = f"rows {kind}".strip()
    return f'<div class="{cls}">{"".join(out)}</div>'


def chap(kicker, title, number, desc):
    title = "<br>".join(esc(t) for t in title.split("|"))
    return (f'<div class="chap"><div class="ghost">{number:02d}</div>'
            f'<div class="kick">{esc(kicker)}</div><h2>{title}</h2>'
            f'<p>{esc(desc)}</p></div>')


def sec(title):
    return f'<h3 class="sec">{esc(title)}</h3>'


def callout(title, text, kind=""):
    cls = f"callout {kind}".strip()
    return f'<div class="{cls}"><h4>{esc(title)}</h4><p>{esc(text)}</p></div>'


def para(text):
    return f'<p class="para">{esc(text)}</p>'


def panel(inner):
    return f'<div class="panel">{inner}</div>'


def shape(n, title, lead, items):
    return (f'<div class="shape"><h3>{n} · {esc(title)}</h3>'
            f'<p class="lead">{esc(lead)}</p>{rows(items)}</div>')


ICONS = {
    "time": '<circle cx="12" cy="12" r="7.9"/><path d="M12 7.5V12l3.1 1.9"/>',
    "climb": '<path d="M3.4 18 9.8 8.5l3.7 5 2.3-3.2 5 7.7Z"/>',
    "lift": '<path d="M1.6 5.9 19.9 9.4M10.3 7.8V11"/>'
            '<rect x="6.6" y="11" width="7.6" height="5.9" rx="1.1"/>',
    "sky": '<circle cx="8.1" cy="9.5" r="3.1"/>'
           '<path d="M8.1 4v1.3M8.1 13.8V15M3 9.5h1.3M12 9.5h1.3M4.5 5.9l.9.9M10.9 12.3l.9.9"/>'
           '<path d="M10.5 18h6.1a2.65 2.65 0 0 0 0-5.3c-.2-.8-.6-1.5-1.2-2'
           '-.6-.5-1.3-.8-2.1-.9-.8 0-1.5.2-2.2.6-.7.4-1.2 1-1.5 1.7"/>',
}


def hike(kicker, rating, title, alt, stats, items):
    alt = f' <span>/ {esc(alt)}</span>' if alt else ""
    cells = "".join(
        f'<div><svg viewBox="0 0 24 24">{ICONS[i]}</svg>{esc(t)}</div>'
        for i, t in zip(("time", "climb", "lift", "sky"), stats))
    return (f'<div class="hike"><div class="top"><span class="kick">{esc(kicker)}</span>'
            f'<span class="rate">Official rating · {esc(rating)}</span></div>'
            f'<h3>{esc(title)}{alt}</h3><div class="stats">{cells}</div>'
            f'{rows(items, "dotted")}</div>')


def elevation():
    """Where each place sits. The picture answers one question: how high, and
    how far apart. Each marker is named for what it is, underneath it."""
    P = [(98, 186, "Merano", "the valley town"),
         (190, 101.5, PLACE, "the hotel"),
         (258, 84, "Falzeben", "gondola base"),
         (344, 54, "Merano 2000", "above 2,000 m")]
    line = "56,202 70,194 " + " ".join(f"{x},{y}" for x, y, *_ in P) + " 392,46"
    hops = [(114, 174, "15 min by car"), (206, 242, "10 min by car"),
            (274, 328, "By gondola")]
    o = ['<svg viewBox="0 0.8 400 267.5" xmlns="http://www.w3.org/2000/svg">',
         f'<polygon points="{line} 392,202" fill="#e7efea"/>',
         '<path d="M56 40V202" stroke="#d8d0bf" stroke-width="1"/>']
    for y, label in ((58.4, "2,000 m"), (101.5, "1,400 m")):
        o.append(f'<path d="M52 {y}H392" stroke="#d8d0bf" stroke-width="1" '
                 f'stroke-dasharray="3 3"/>')
        o.append(f'<text x="50" y="{y-3}" text-anchor="end" font-size="9.5" '
                 f'fill="#6e6a60" style="font-family:Data">{label}</text>')
    o.append(f'<polyline points="{line}" fill="none" stroke="#a9c4ba" stroke-width="2"/>')
    for x, y, name, what in P:
        o.append(f'<circle cx="{x}" cy="{y}" r="4.8" fill="#f7f3ea" stroke="#2f6e70" '
                 f'stroke-width="2.4"/>')
        o.append(f'<text x="{x}" y="222" text-anchor="middle" font-size="11" '
                 f'font-weight="700" letter-spacing="1.2" fill="#1d4438">'
                 f'{esc(name.upper())}</text>')
        o.append(f'<text x="{x}" y="234" text-anchor="middle" font-size="8.5" '
                 f'fill="#6e6a60" style="font-family:Text">{esc(what)}</text>')
    for a, b, label in hops:
        m = (a + b) / 2
        o.append(f'<text x="{m}" y="252" text-anchor="middle" font-size="8" '
                 f'font-weight="700" letter-spacing="1" fill="#a9793c">'
                 f'{esc(label.upper())}</text>')
        o.append(f'<path d="M{a} 260H{b}M{a+5} 256.56 {a} 260l5 3.44M{b-5} 256.56 '
                 f'{b} 260l-5 3.44" fill="none" stroke="#a9793c" stroke-width="1"/>')
    o.append("</svg>")
    return f'<div class="fig">{"".join(o)}</div>'


def cover():
    def poly(pts, fill, mirror=False):
        pts = [(x, 514.2 - y) if mirror else (x, y) for x, y in pts]
        d = " ".join(f"{x},{y:.1f}" for x, y in pts)
        return f'<polygon points="{d}" fill="{fill}"/>'
    far = [(0, 206.7), (39.9, 187.9), (65, 198.3), (100.7, 164.8), (130.1, 183.7),
           (163.6, 156.4), (197.2, 179.5), (224.4, 169), (260.1, 192.1), (300, 171.1),
           (333.5, 190), (369.2, 175.3), (419.5, 198.3), (419.5, 257.1), (0, 257.1)]
    mid = [(0, 225.6), (31.5, 213), (60.8, 223.5), (92.3, 200.4), (123.8, 219.3),
           (157.3, 196.3), (184.6, 210.9), (216.1, 202.5), (251.7, 219.3), (285.3, 204.6),
           (320.9, 221.4), (356.6, 210.9), (419.5, 225.6), (419.5, 257.1), (0, 257.1)]
    near = [(0, 242.4), (46.1, 231.9), (77.6, 240.3), (115.4, 223.5), (148.9, 238.2),
            (186.7, 225.6), (218.2, 236.1), (255.9, 227.7), (293.7, 240.3), (327.2, 231.9),
            (365, 242.4), (419.5, 234), (419.5, 257.1), (0, 257.1)]
    ripples = [(263.4, 1.5), (269.7, 1.0), (277.0, 1.7), (285.4, 1.2), (294.8, 1.9),
               (305.3, 1.4), (316.9, 2.1), (329.4, 1.6), (343.1, 2.5), (357.8, 2.1)]
    art = ['<svg class="art" viewBox="0 0 419.5 595.3" preserveAspectRatio="none" '
           'xmlns="http://www.w3.org/2000/svg">']
    for pts, fill in ((far, "#8fb0bc"), (mid, "#4e8a88"), (near, "#2a5a50")):
        art.append(poly(pts, fill))
    # the reflection: the same three ridges, mirrored and mostly sunk
    for pts, fill, op in ((far, "#8fb0bc", .28), (mid, "#4e8a88", .29), (near, "#2a5a50", .42)):
        art.append(poly(pts, fill, mirror=True).replace("/>", f' opacity="{op}"/>'))
    for y, h in ripples:
        art.append(f'<rect x="0" y="{y}" width="419.5" height="{h}" fill="#0f2a24" opacity=".6"/>')
    art.append('<rect x="0" y="256.5" width="419.5" height="1.3" fill="#d6a96a"/></svg>')
    return f"""
<section class="page cover" data-label="Cover">
  {''.join(art)}
  <div class="topline"><span>First anniversary retreat</span><span>South Tyrol</span></div>
  <h1>{esc(PLACE)}</h1>
  <p class="sub">A compact guide to the hotel, the plateau and Merano</p>
  <div class="line"></div>
  <div class="for">For</div>
  <div class="who">{esc(GUESTS)}</div>
  <div class="when">Sunday 6 – Thursday 10<br>September 2026</div>
</section>"""


def closing():
    return (f'<div class="close"><svg width="76px" height="15px" viewBox="0 0 57 11.25">'
            f'<path d="M1 9.7 12.3 1l7.4 5.6L26 2.9l10 6.8ZM33.5 9.7l9.9-7.4 12.5 7.4Z"/></svg>'
            f'<p>{esc(PLACE)} · {DATES}</p></div>')


# ---------------------------------------------------------------------------
# Pages: (chapter, density, [blocks]). "TOC" is filled in once page order is known.
# ---------------------------------------------------------------------------
PAGES = [
 ("start", "tighter", [
    chap("Start here", "The setting", 1,
         "San Luis is a private alpine retreat on the Avelengo / Hafling plateau above "
         "Merano, at roughly 1,400 metres around a 5,800 m² natural lake and 40 hectares "
         "of larch and spruce forest. Though often grouped with Dolomite hotels, it sits "
         "west of the pale-rock massifs: the landscape here is softer and more forested, "
         "with views toward the Texel Group, the Ortler Alps and, from higher ground, the "
         "Dolomites to the east."),
    rows([("Hotel", "San Luis Retreat Hotel & Lodges"),
          ("Location", "Via Verano 5, 39010 Avelengo / Hafling, South Tyrol, Italy"),
          ("Access", "15 minutes by car from Merano; 10 from Falzeben / Merano 2000."),
          ("Stay", "Four nights — three full days plus arrival and departure.")]),
    callout("The shape of the trip",
            "Four nights and three full days — one for the hotel, one for the mountains, "
            "one for Merano, in whatever order the weather suggests. Don’t fill all three "
            "with excursions: guests consistently say the lake, the spa and the unhurried "
            "breakfast are the reason to come."),
    sec("What’s in here"),
    "TOC",
 ]),
 ("start", "tight", [
    sec("A sensible trip rhythm"),
    rows([("Arrival", "Settle in, learn the property, swim or sauna, then dinner."),
          ("Three full days", "Choose one hotel day, one mountain day and one Merano or "
                              "culture day according to the forecast."),
          ("Departure", "Late breakfast and one final pool session — ask whether the "
                        "changing rooms can be used after checkout.")]),
    callout("Recent guest consensus",
            "Linger over breakfast. Alternate sauna heat with the lake. Keep at least one "
            "day almost empty. Don’t treat the property as a base for constant "
            "sightseeing.", "quote"),
    sec("Where you’ll be"),
    elevation(),
 ]),
 ("hotel", "tighter", [
    chap("The hotel", "Food and drink", 2,
         "All meals are included; drinks are extra. Confirm the times on arrival."),
    rows([("Breakfast", "Private, delivered to the chalet or treehouse at a requested time, "
                        "available until 11:00. Ordered in advance; eggs may arrive uncooked "
                        "to prepare in the kitchenette."),
          ("Lunch", "Soups, salads, antipasti and breads in the Clubhouse. Currently "
                    "12:30–14:00."),
          ("Afternoon", "Cakes, strudel, fruit, house-made ice cream and sorbet. Currently "
                        "15:00–17:00."),
          ("Dinner", "A multi-course menu — salad and antipasti buffet, pasta or Tyrolean "
                     "starters, meat, fish and vegetarian mains, dessert and cheese. "
                     "Currently 19:00–20:30."),
          ("Drinks", "Bar drinks and wine are extra. Gluten-free and lactose-free meals on "
                     "request.")]),
    callout("A quieter night in",
            "Traditional alpine dishes can be delivered to the chalet if ordered before "
            "18:00; the 2026 guide lists a €15 service charge. This is the natural "
            "anniversary-dinner option to ask about."),
    callout("Eating away from San Luis",
            "Most guests take dinner at the hotel, where all meals are included and the "
            "evening menu is part of the experience. If you give a day to Merano, that is "
            "the meal worth eating out — suggestions are with the Merano day.", "cool"),
    sec("Quiet extras"),
    rows([("Cinema", "A small cinema, large screen, popcorn."),
          ("Indoors", "Library, board and card games, a fitness room, fireside lounges, a "
                      "wine and cheese cellar, bar, terrace, chapel and a small shop."),
          ("Morning post", "A daily sheet of walking, cultural and wellness suggestions; "
                           "reception can print trail maps.")]),
 ]),
 ("hotel", "tight", [
    sec("Lake, pools and spa"),
    rows([("Indoor pool", "Heated, with a fireplace, connected to a 33°C outdoor pool."),
          ("Lake jacuzzi", "36°C, on a platform in the middle of the lake."),
          ("The lake", "Natural swimming lake with a bathing jetty; recent summer guests "
                       "also report paddleboarding."),
          ("Saunas", "Finnish sauna, organic hay sauna, steam bath and several relaxation "
                     "rooms."),
          ("Hours", "Pools currently 08:00–22:00; communal saunas 14:00–19:00."),
          ("In the chalet", "Many chalet categories have a private sauna and outdoor hot "
                            "tub; exact features vary by room.")]),
    callout("Sauna note",
            "The pool area requires swimwear. South Tyrolean sauna culture is often "
            "textile-free or towel-only, and a recent guest reported that expectation here. "
            "Ask reception for the current rule rather than assuming pool etiquette applies "
            "inside the saunas.", "cool"),
    sec("Treatments worth considering"),
    para("The current menu includes full-body, warm aroma, hot-stone, sports and "
         "herbal-stamp massages, plus facials and body treatments. The most sensible "
         "choices here are a 50-minute warm aroma or full-body massage after arrival, or a "
         "sports massage after the mountain day."),
    panel(rows([("Spa reception", "08:00–19:00"), ("Cancellation", "24 hours"),
                ("Arrive", "15 minutes early")], "small")),
    callout("Book this first",
            "The hotel recommends booking treatments well ahead. Contact them now and take "
            "the best time available — the exact treatment can be chosen later."),
 ]),
 ("shapes", "tighter", [
    chap("Choose by weather", "Three flexible|day shapes", 3,
         "Pick these on the morning, not now. The only rule is that one of the three days "
         "stays almost empty."),
    shape(1, "The full retreat day",
          "Best for a cloudy day, the day after a longer transfer, or simply when the hotel "
          "feels too good to leave.",
          [("Morning", "Late private breakfast, then a short forest walk or the Knottnkino "
                       "viewpoint."),
           ("Midday", "Return for lunch; book a mid-afternoon massage or facial."),
           ("Afternoon", "Pool, sauna and lake circuit, followed by cake and a fireside "
                         "drink."),
           ("Evening", "Dinner in the restaurant, or the chalet dinner arranged in "
                       "advance.")]),
    shape(2, "The mountain morning",
          "Best on the clearest morning. An early start means you can walk at Merano 2000 "
          "and still be back for the included lunch or afternoon cake.",
          [("Getting up", "Ask the hotel for a transfer to the Falzeben gondola, about 10 "
                          "minutes away."),
           ("The walk", "Ride to Piffing and follow the 7.1 km mountain-hut circuit "
                        "described later in this guide."),
           ("Then", "Either eat at a hut and stay longer, or return to San Luis for lunch "
                    "and a slow spa afternoon."),
           ("Caution", "Don’t rely on a particular hut without checking its opening day "
                       "with reception.")]),
 ]),
 ("shapes", "tighter", [
    shape(3, "Merano and the gardens",
          "Best when the valley is warm and clear but the higher ridges are clouded in — "
          "or when you simply want a change of scene.",
          [("Start", "The Gardens of Trauttmansdorff Castle; allow at least two to three "
                     "hours. Schlossgarten Restaurant for lunch, or Palm Café by the "
                     "water-lily pond for coffee, cake or something light."),
           ("Then", "Merano’s old town — the arcaded Via dei Portici / Laubengasse, "
                    "the Passer riverfront and an aperitivo. Trattoria Flora sits under the "
                    "old arcades in a former 15th-century courthouse, serving homemade "
                    "pasta, Italian dishes and Venetian-style cicchetti; Signorvino is the "
                    "easy choice for a casual aperitivo."),
           ("Add", "Part of the Tappeiner Promenade, an easy elevated walk with Alpine and "
                   "Mediterranean planting."),
           ("Home", "Back to San Luis for dinner, unless you take the concert option "
                    "below.")]),
    callout("Wednesday 9 September",
            "The Südtirol Festival Merano presents the O/Modernt Chamber Orchestra "
            "Stockholm with the VOCES8 Scholars Ensemble at 20:30 in the Kursaal. If that "
            "appeals, have an early aperitivo or light meal in Merano and arrange a "
            "round-trip transfer before buying tickets."),
    sec("Book or ask now"),
    rows([("Spa", "A treatment time, even if the exact treatment is chosen later."),
          ("Anniversary", "Recognition of the occasion — a bottle, flowers, cake, a "
                          "chalet dinner or an especially good table."),
          ("Transfers", "Arrival and departure, once travel details are known."),
          ("What’s on", "Whether any hotel-led walk, tasting, yoga session or local "
                            "weekly activity runs during 6–10 September."),
          ("Conditions", "Current trail closures, and which Merano 2000 huts will be open "
                         "on the chosen hiking day.")]),
 ]),
 ("walks", "tightest", [
    chap("Walks and hikes", "The best|leisure-first options", 4,
         "Distances and elevation come from the official tourism routes; times are walking "
         "estimates, not total outing time. Conditions change quickly — reception should "
         "confirm on the day."),
    hike("Best short walk from San Luis", "Easy", "Knottnkino", "Cinema on the Rocks",
         ("2.1 km · 45 min", "+190 m", "Walk from hotel", "Needs clear skies"),
         [("Why", "A high-impact viewpoint without committing the day. Thirty outdoor "
                  "cinema seats face the Adige Valley and the Texel mountains."),
          ("Route", "The mapped short route begins above Eggerhof on trails 14A and 14. A "
                    "2026 guest walked it from San Luis in roughly 40 minutes out and 30 "
                    "back, which suggests a hotel-access route."),
          ("Access", "Ask reception for its exact route and printed map rather than "
                     "navigating to the public Eggerhof trailhead."),
          ("Check first", "The official tourism site rates the short public route easy, "
                          "but the hotel approach may differ. Best in clear visibility.")]),
    hike("Easiest scenic loop", "Easy", "Sulfner Pond and St. Kathrein", None,
         ("3.1 km · 50 min", "+79 / −79 m", "Short transfer", "Fine most days"),
         [("Why", "A gentle walk through Hafling: water lilies, the Haflinger horse "
                  "landscape and a small Romanesque church above Merano."),
          ("Route", "From the Nusser parking area, trail 11 to Sulfner Weiher, past the "
                    "riding stable, on to St. Kathrein and back. The church dates to the "
                    "13th century and keeps 14th-century frescoes."),
          ("Access", "A short transfer from the hotel, and a pickup arranged for the way "
                     "back."),
          ("Check first", "The pond is loveliest in summer; September flowers vary. The "
                          "riding stable closes Sundays and prefers advance booking.")]),
 ]),
 ("walks", "tightest", [
    hike("Best half-day mountain outing", "Medium", "Merano 2000 mountain-hut circuit", None,
         ("7.1 km · 2 hr", "+221 / −226 m", "Gondola, Falzeben", "Clearest morning"),
         [("Why", "The best balance of open mountain views, manageable effort and the "
                  "option of lunch or a drink at an alpine hut."),
          ("Route", "Take the Falzeben gondola or the Merano 2000 ropeway to Piffing. The "
                    "route passes Piffinger Köpfl, Waidmann Alm, Kirchsteiger Alm or "
                    "Meraner Hütte, then Rotwand; either return to Piffing or descend "
                    "via Chalet Zügg toward Falzeben."),
          ("Access", "Falzeben is roughly 10 minutes from San Luis by car or hotel "
                     "transfer. Between 6 and 10 September the Falzeben gondola is "
                     "scheduled 08:30–17:30 and the main Merano 2000 ropeway "
                     "08:30–18:00."),
          ("Check first", "Hut rest days and temporary closures. The official route page "
                          "notes occasional construction traffic on trail 14. Ask for the "
                          "best open variation that morning.")]),
    hike("Best easy point-to-point", "Easy", "Vöran to Hafling via Bruggen Pond", None,
         ("6.2 km · 1 hr 44", "+149 / −196 m", "Transfer both ends", "Sheltered route"),
         [("Why", "A broad, uncomplicated forest route with terrace stops rather than a "
                  "strenuous mountain objective."),
          ("Route", "Start at Sportplatz Vöran, follow trail 16 toward Bruggen pond, "
                    "then continue gently down to Hafling. Leadner Alm and Gasthof "
                    "Waldbichl are the suggested refreshment stops."),
          ("Access", "Needs a transfer to Vöran and a pickup in Hafling — easiest "
                     "if the hotel sets up the drop-off and explains the return."),
          ("Check first", "Confirm which refreshment stop is open. Less panoramic than "
                          "Merano 2000, but easier and more sheltered.")]),
    callout("Not the leisure-first choice",
            "The full Three Mountain Huts loop is 13.7 km with 649 m of ascent; "
            "Kratzbergersee is 14.8 km with more than 500 m. Both are reasonable for "
            "comfortable hikers, but they would dominate a short retreat.", "cool"),
 ]),
 ("merano", "tighter", [
    chap("Beyond the hotel", "Merano in a|half or full day", 5,
         "A historic spa town where Central European architecture, Italian café "
         "culture, palm trees and alpine slopes overlap. German and Italian are both in "
         "use, and most place names appear in both."),
    sec("Priorities"),
    rows([("Gardens", "Trauttmansdorff Castle — more than 80 garden landscapes on the "
                      "hillside above town, with the Touriseum museum inside the castle. "
                      "Open daily 09:00–19:00 during the stay; last entry 17:30. Allow "
                      "two to four hours."),
          ("Promenade", "The Tappeiner Promenade, an easy elevated path above the old "
                        "town, known for valley views and a surprising mix of cypress, "
                        "palms, agaves, olives and alpine planting."),
          ("Old town", "Via dei Portici / Laubengasse, Piazza Duomo, the riverfront "
                       "promenades and the Art Nouveau Kurhaus."),
          ("If curious", "The Touriseum tells the story of tourism in the Alps; the small "
                         "Prince’s Castle is a compact medieval interior in the old "
                         "town.")]),
    sec("Other nearby possibilities"),
    rows([("Horses", "Sulfner riding stable offers lessons, excursions and carriage rides. "
                     "Advance booking strongly recommended; closed Sundays."),
          ("E-bike", "The regional weekly programme lists a guided Hafling–Vöran "
                     "e-bike tour on Monday 7 September, roughly 09:30–13:30. Ask the "
                     "hotel to confirm registration, equipment and final schedule."),
          ("Music", "Merano Music Festival concerts run through the stay; the 9 September "
                    "Kursaal programme is the most convenient special evening."),
          ("Rain plan", "Hotel cinema, a spa treatment, a long lunch, the private sauna, "
                        "library and games. For lighter rain, Merano’s arcades and the "
                        "Touriseum work well.")]),
 ]),
 ("around", "tight", [
    sec("Getting around"),
    callout("Without a car",
            "A four-night stay is entirely workable without one. You can do short walks "
            "directly from the hotel and take one hotel-arranged transfer to Falzeben and "
            "one to Merano. From a property this secluded, letting reception handle the "
            "driving is far simpler than piecing journeys together yourself.", "cool"),
    rows([("Transfers", "Ask San Luis to arrange station or airport pickup once arrival "
                        "details are known."),
          ("Day trips", "Book outward and return times for Merano or Falzeben, or ask "
                        "reception to call the return taxi."),
          ("With a car", "Underground hotel parking makes local outings easy. A car is "
                         "useful for flexibility, not necessary for enjoying San Luis.")]),
    sec("Arrival and departure"),
    rows([("Times", "Rooms are generally available around 16:00; checkout is 11:00."),
          ("Either side", "The Clubhouse has changing rooms for guests who arrive early or "
                          "depart late, which buys extra pool or spa time around travel."),
          ("Roads", "Mountain roads are paved but winding. Leave extra time for transfers, "
                    "and avoid stacking a fixed appointment straight after arrival.")]),
 ]),
 ("pack", "tight", [
    chap("Practical notes", "Packing for|two elevations", 6,
         "Merano sits low in the valley, San Luis at roughly 1,400 metres and Merano 2000 "
         "above 2,000. A warm afternoon in town can coexist with a cool, windy morning on "
         "the plateau."),
    rows([("Shoes", "Walking shoes with reliable grip. Hiking boots are unnecessary for "
                    "the recommended routes in dry conditions."),
          ("Layers", "A light waterproof shell, a warm layer and breathable walking "
                     "clothes."),
          ("Daytime", "Swimwear, sunglasses, sunscreen and a small daypack with water."),
          ("Cash", "A little euro cash for alpine huts, even though cards are increasingly "
                   "common."),
          ("Evening", "One relaxed but polished dinner outfit — the setting is alpine "
                      "luxury rather than formal city dining.")]),
    callout("Final 48-hour check",
            "Choose the mountain day from the clearest forecast rather than assigning it "
            "now. Ask reception about trail closures and open huts before leaving. Confirm "
            "the final Merano 2000 lift times and the last gondola down. Download or "
            "photograph the trail map. Carry water and a warm layer even for a short walk, "
            "and confirm any return taxi before setting out from a secluded trailhead."),
 ]),
 ("contact", "tight", [
    sec("Useful contacts"),
    rows([("San Luis", ["+39 0473 279570", "info@sanluis-hotel.com"]),
          ("Address", "Via Verano 5, 39010 Avelengo (BZ), Italy"),
          ("Tourist office", ["+39 0473 279457", "info@hafling.com"]),
          ("Merano 2000 lifts", ["+39 0473 234821", "info@meran2000.com"]),
          ("Sulfner stable", ["+39 366 6514449", "reitstall@sulfner.com"])]),
    callout("One last thing",
            "The lake, the spa and the long unhurried breakfast are the reason to come. "
            "Everything else in this guide is optional.", "quote"),
    ('<div class="sources"><h5>Checked 31 August 2026</h5><p>Compiled from the San Luis '
     'official site and its 2026 spring–summer–autumn guide and spa menu; the '
     'official Hafling–Vöran–Merano 2000 hiking directory; Merano 2000; the '
     'Gardens of Trauttmansdorff Castle; the Südtirol Festival Merano; and recent '
     'detailed guest reports. Operational details change — hotel and lift staff are '
     'authoritative on the day.</p></div>'),
    closing(),
 ]),
]


def toc():
    """Built from the page list, so a page number here can never be stale."""
    first = {}
    for n, (chapter, _, _) in enumerate(PAGES, 1):
        first.setdefault(chapter, n)
    return '<div class="toc">' + "".join(
        f'<div class="row"><span class="t">{esc(CHAPTERS[c][1])}</span>'
        f'<span class="d"></span><span class="n">{n:02d}</span></div>'
        for c, n in first.items()) + "</div>"


def page(n, chapter, density, blocks):
    inner = "".join(toc() if b == "TOC" else b for b in blocks)
    label = f"{n:02d} {CHAPTERS[chapter][0]}"
    return f"""
<section class="page {density}" data-label="{esc(label)}">
  <header class="rh"><span><b>{esc(PLACE)}</b><i>/</i>{DATES}</span><span>{esc(CHAPTERS[chapter][0])}</span></header>
  <div class="body">{inner}</div>
  <footer class="rf"><span>{esc(GUESTS)}</span><span class="pn">{n:02d}</span></footer>
</section>"""


def main():
    face_css = fonts.require(SPECS)
    # row labels sit beside body text: give them the text face's ascent and descent
    face_css += "\n" + fonts.aligned_face("Label", "NationalPark-Bold.ttf", 700, 6.8,
                                          like="WorkSans-Regular.ttf", like_pt=8)
    for family, chars in GLYPHS.items():
        fonts.require_glyphs(SPECS, chars, only=family)

    out = [cover()] + [page(n, c, d, b) for n, (c, d, b) in enumerate(PAGES, 1)]
    doc = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>{esc(PLACE)}: a compact guide</title>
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
