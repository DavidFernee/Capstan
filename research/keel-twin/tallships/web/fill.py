#!/usr/bin/env python3
"""Put the ships' numbers (tallship_pack SHIP figures, one line each on standard input) into the page. Usage: fill.py PAGE < numbers > PAGE"""
import json, sys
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
         ("solway-lass", "Solway Lass", "1902, a steel brigantine"))
HEAD, STEPS, HELM, HAUL = 8, 25, 1, 2
ships = []
for (key, name, about), line in zip(ABOUT, sys.stdin, strict=True):
    f = [int(x) for x in line.split(",")]; at = HEAD + STEPS; people = [f[at + 1 + i * 9: at + 1 + i * 9 + 9] for i in range(f[at])]
    # Where whoever steers stands; Duyfken's whipstaff is below her deck, so she is watched from beside her officer of the watch.
    helm = next((p for p in people if p[5] == HELM), people[0])
    haul = [next(p for p in people if p[5] == HAUL and (p[3] > 0) == lee) for lee in (False, True)]  # who is at the braces, to port and to starboard
    ships.append(dict(key=key, name=name, about=about, figures=f, long=f[4], beam=f[5], high=f[7], close=750 if f[0] > f[1] else 560, helm=[helm[1] / 1000, helm[2] / 1000, helm[3] / 1000], braces=[[p[1] / 1000, p[2] / 1000, p[3] / 1000] for p in haul]))
page = open(sys.argv[1], encoding="utf-8").read(); assert page.count("/*SHIPS*/[]") == 1
sys.stdout.write(page.replace("/*SHIPS*/[]", json.dumps(ships)))
