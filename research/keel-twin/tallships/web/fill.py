#!/usr/bin/env python3
"""Put the ships' numbers (tallship_pack SHIP figures, one line each on standard input) into the page. Usage: fill.py PAGE < numbers > PAGE"""
import json, sys
ABOUT = (("duyfken", "Duyfken", "1999, after a Dutch ship of 1606"), ("endeavour", "Endeavour", "1993, after Cook's ship of 1768"),
         ("lady-nelson", "Lady Nelson", "1988, after a colonial brig of 1800"), ("notorious", "Notorious", "2011, a caravel of about 1500"),
         ("james-craig", "James Craig", "1874, an iron barque, restored"),
         ("soren-larsen", "Søren Larsen", "1949, a Danish trader, now a brigantine"), ("leeuwin", "Leeuwin II", "1986, a steel barquentine"))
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
