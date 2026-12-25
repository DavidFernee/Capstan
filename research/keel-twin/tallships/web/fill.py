#!/usr/bin/env python3
"""Put the ships' numbers (tallship_pack SHIP figures, one line each on standard input) into the page.
Usage: fill.py PAGE [FROM TO TITLE [ADDRESS WORDS]...] < numbers > PAGE       only ships FROM up to TO, under that title, with a link to each other page"""
import html, json, sys
ABOUT = (("duyfken", "Duyfken", "1999, after a Dutch ship of 1606"), ("endeavour", "Endeavour", "1993, after Cook's ship of 1768"),
         ("lady-nelson", "Lady Nelson", "1988, after a colonial brig of 1800"), ("notorious", "Notorious", "2011, a caravel of about 1500"),
         ("james-craig", "James Craig", "1874, an iron barque, restored"),
         ("soren-larsen", "Søren Larsen", "1949, a Danish trader, now a brigantine"), ("leeuwin", "Leeuwin II", "1986, a steel barquentine"),
         ("one-and-all", "One and All", "1985, a brigantine of South Australia"), ("windeward-bound", "Windeward Bound", "1996, a brigantine of old Hobart timber"),
         ("young-endeavour", "Young Endeavour", "1987, a steel brigantine"), ("southern-swan", "Southern Swan", "1922, a Danish barquentine"), ("julie-burgess", "Julie Burgess", "1936, a Tasmanian fishing ketch"),
         ("rhona-h", "Rhona H", "1942, a Bass Strait trading ketch"), ("yukon", "Yukon", "1930, a Danish fishing ketch"),
         ("derwent-hunter", "Derwent Hunter", "1946, a Tasmanian schooner"), ("south-passage", "South Passage", "1993, an aluminium schooner"), ("coral-trekker", "Coral Trekker", "1949, a Norwegian square-rigged ketch"),
         ("norfolk", "Norfolk", "1998, the sloop that rounded Tasmania"), ("amity", "Amity", "1976, the brig ashore at Albany"),
         ("polly-woodside", "Polly Woodside", "1885, Melbourne's iron barque"), ("city-of-adelaide", "City of Adelaide", "1864, a clipper, as she sailed"),
         ("falie", "Falie", "1919, a South Australian ketch"), ("may-queen", "May Queen", "1867, a Tasmanian ketch"),
         ("solway-lass", "Solway Lass", "1902, a steel brigantine"),
         ("cutty-sark", "Cutty Sark", "1869, the tea clipper at Greenwich"), ("glenlee", "Glenlee", "1896, a steel barque of the Clyde"),
         ("discovery", "Discovery", "1901, Scott's ship, at Dundee"), ("gannet", "HMS Gannet", "1878, a sloop of sail and steam"),
         ("tenacious", "Tenacious", "2000, a barque for all abilities"), ("pelican", "Pelican of London", "1948, a trawler, now a barquentine"),
         ("golden-hinde", "Golden Hinde", "1973, after Drake's ship of 1577"), ("matthew", "Matthew", "1996, after Cabot's ship of 1497"),
         ("trincomalee", "HMS Trincomalee", "1817, a frigate of Bombay teak"), ("warrior", "HMS Warrior", "1860, an armoured iron frigate"))
HEAD, STEPS, HELM, HAUL = 8, 25, 1, 2
ships = []
for (key, name, about), line in zip(ABOUT, sys.stdin, strict=True):
    f = [int(x) for x in line.split(",")]; at = HEAD + STEPS; people = [f[at + 1 + i * 9: at + 1 + i * 9 + 9] for i in range(f[at])]
    # Where whoever steers stands; Duyfken's whipstaff is below her deck, so she is watched from beside her officer of the watch.
    helm = next((p for p in people if p[5] == HELM), people[0])
    haul = [next(p for p in people if p[5] == HAUL and (p[3] > 0) == lee) for lee in (False, True)]  # who is at the braces, to port and to starboard
    ships.append(dict(pack=len(ships), key=key, name=name, about=about, figures=f, long=f[4], beam=f[5], high=f[7], close=750 if f[0] > f[1] else 560, helm=[helm[1] / 1000, helm[2] / 1000, helm[3] / 1000], braces=[[p[1] / 1000, p[2] / 1000, p[3] / 1000] for p in haul]))
first, last, title = (int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]) if len(sys.argv) > 4 else (0, len(ships), "Tall Ships")
page = open(sys.argv[1], encoding="utf-8").read(); assert page.count("/*SHIPS*/[]") == 1 and page.count("<!--MORE-->") == 1 and page.count("SHIP-NAMES") == 1
more = "".join(f'<p><a href="{html.escape(a)}">{html.escape(w)}</a></p>' for a, w in zip(sys.argv[5::2], sys.argv[6::2], strict=True))
page = page.replace("<title>Tall Ships<", f"<title>{title}<").replace("<h1>Tall Ships<", f"<h1>{title}<").replace("<!--MORE-->", more)
page = page.replace("SHIP-NAMES", ", ".join(s["name"] for s in ships[first:last]))
sys.stdout.write(page.replace("/*SHIPS*/[]", json.dumps(ships[first:last])))
