"""Works out scenarios/places/*.csv and places-odd.csv from England's fires, one kind of building at a time.

  python3 -I places.py Datasheet.csv ../scenarios/places places-odd.csv

Datasheet.csv is as in england.py. Only the years that begin in an odd number are read: the even ones stay unseen until a final score.
What is taken from the fires: how soon they are found, how long the first truck takes, how many never leave the first thing alight or the first room,
and what those burn. places-odd.csv has how much floor all of them burnt, in 1,000, which is what the model is then set beside.
Floors come from Non-Domestic Building Stock in England and Wales (2023), table 4, table 26 and page 44, and Rutstein's powers (1979).
"""
import collections, csv, math, os, sys

USES = {
    "shop": ("Retail",),
    "office": ("Offices and call centres",),
    "eating": ("Restaurant / Cafe", "Pub / Wine bar / Bar", "Takeaway / Fast food"),
    "factory": ("Factory", "Industrial Manufacturing (not including Factory)", "Industrial Processing (not including Recycling Centre)"),
    "warehouse": ("Warehouses and bulk storage",),
    "farm": ("Permanent Agricultural",),
}
AREAS = (("0", "Up to 5"), ("6 to 10",), ("11 to 20",), ("21 to 50",), ("51 to 100",), ("101 to 200",), ("201 to 500",), ("501 to 1,000",), ("Over 1,000",))
MINUTES = ("1 to 2", "2 to 3", "3 to 4", "4 to 5", "5 to 6", "6 to 7", "7 to 8", "8 to 9", "9 to 10", "10 to 15", "15 to 20", "20 to 60")
STOCK = "Non-Domestic Building Stock 2023 and Rutstein 1979"
# middle m2, and the spread of its logarithm squared, of the premises there are; Rutstein's power
FLOORS = {
    "shop": (86, 2 * math.log(122.6e6 / 524034 / 86), 1.0),
    "office": (63, 2 * math.log(100.0e6 / 445680 / 63), 0.9),
    "eating": (157, 0.84 ** 2, 1.0),     # its average leaves out many with no floor given, so from the tenth of premises that have a third of the floor
    "factory": (164, 2 * math.log(167.14e6 / 276465 / 164), 0.53),
    "warehouse": (169, 2 * math.log(157.3e6 / 225049 / 169), 0.5),
}
# rows that no fire record gives
OTHER = {
    "shop": ["fuel,MJ/m2,300,600,1000,published,EN 1991-1-2 shopping centre: four in five under 730 which makes the mean about 600; the ends are guesses",
             "cell,m2,3,28,1700,published,168 shops in Canada were 3 to 1707 m2 and 102 on average (Zalok and Hadjisophocleous 2008); these give half under 50 as a spread like theirs does"],
    "office": ["fuel,MJ/m2,200,420,800,published,EN 1991-1-2 office: four in five under 511 which makes the mean about 420; the ends are guesses"],
    "eating": ["fuel,MJ/m2,150,350,700,guess,between a hotel's 310 and an office's 420 in EN 1991-1-2"],
    "factory": [], "warehouse": ["cell,m2,15,150,4900,guess,much of a warehouse is one hall"],
    "farm": ["floor,m2,50,500,3500,guess,no record found of how large farm buildings are",
             "cell,m2,30,300,3500,guess,most farm buildings are one room"],
}


def share(a, m, b, v):
    """The share of draws up to v, as lib/scenario draws by ratio."""
    a, m, b, v = (math.log(x + 1) for x in (a, m, b, v))
    if v <= a:
        return 0.0
    if v >= b:
        return 1.0
    return (v - a) ** 2 / ((b - a) * (m - a)) if v < m else 1 - (b - v) ** 2 / ((b - a) * (b - m))


def ladder(low, high, by=1.04):
    n = low
    while n <= high:
        yield int(n)
        n = max(n * by, n + 1)


def main():
    want = {u: n for n, us in USES.items() for u in us}
    fires = collections.defaultdict(list)
    with open(sys.argv[1], newline="", encoding="utf-8") as sheet:
        for r in csv.DictReader(sheet):
            year = r["FINANCIAL_YEAR"][:4]
            if year.isdigit() and int(year) % 2 == 1 and r["BUILDING_TYPE"] in want:
                fires[want[r["BUILDING_TYPE"]]].append(r)
    with open(sys.argv[3], "w", encoding="utf-8") as real:
        real.write("place,fires,to_5,to_10,to_20,to_50,to_100,to_200,to_500,to_1000,over_1000\n")
        for place, l in fires.items():
            n = len(l)
            areas = collections.Counter(r["FIRE_DAMAGE_EXTENT"] for r in l)
            real.write(",".join([place, str(n)] + [str(round(1000 * sum(areas[x] for x in b) / n)) for b in AREAS]) + "\n")
            source = f"England: {n} fires in such buildings in the odd years (records/places.py)"
            rows = []
            if place in FLOORS:
                middle, spread, power = FLOORS[place]
                at = round(middle * math.exp(power * spread), -1)
                rows.append(f"floor,m2,{at / 50:.0f},{at:.0f},{at * 7:.0f},published,{STOCK}: the middle one is {middle} m2 and fires go as floor to the power {power}; the ends are guesses in proportion to any_building's")
            seen = collections.Counter(r["IGNITION_TO_DISCOVERY"] for r in l)
            soon, later, known = seen["Immediately"] + seen["Under 5 minutes"], seen["5 to 30 minutes"], sum(v for k, v in seen.items() if k != "Not known")
            five, thirty = soon / known, (soon + later) / known
            m, b = min(((m, b) for m in ladder(3, 1800) for b in ladder(1900, 40000)), key=lambda x: (share(2, *x, 300) - five) ** 2 + (share(2, *x, 1800) - thirty) ** 2)
            rows.append(f"found,s,2,{m},{b},published,{source}: {100 * five:.0f} in 100 found within 5 min and {100 * thirty:.0f} within 30")
            took = collections.Counter(r["RESPONSE_TIME"] for r in l)
            total, run, ends = sum(took[x] for x in MINUTES), 0, []
            for x in MINUTES:
                lo, hi = (int(y) for y in x.split(" to "))
                for q in (0.1, 0.5, 0.9)[len(ends):]:
                    if run + took[x] >= q * total:
                        ends.append(60 * (lo + (hi - lo) * (q * total - run) / took[x]))
                run += took[x]
            p10, p50, p90 = (e - 60 for e in ends)
            rows.append(f"travel,s,{max(p10 * 0.7, 60):.0f},{(p10 + p50) / 2:.0f},{p90 * 1.25:.0f},published,{source}: half were reached within {ends[1] / 60:.1f} min of the call and nine in ten within {ends[2] / 60:.1f}; one minute is taken off for taking the call and the shape is a guess")
            kinds = collections.Counter(r["SPREAD_OF_FIRE"] for r in l)
            stays = 1000 * (kinds["No fire damage"] + kinds["Limited to item 1st ignited"]) / n
            piles = 1000 * kinds["Limited to room of origin"] / n
            rows.append(f"stays,1/1000,{stays:.0f},{stays:.0f},{stays:.0f},published,{source}")
            rows.append(f"piles,1/1000,{piles:.0f},{piles:.0f},{piles:.0f},published,{source}")
            pile = collections.Counter(r["FIRE_DAMAGE_EXTENT"] for r in l if r["SPREAD_OF_FIRE"] == "Limited to room of origin")
            small = [sum(pile[x] for b in AREAS[:k] for x in b) / sum(pile.values()) for k in (1, 3)]
            high = min(ladder(6, 3000), key=lambda b: (share(1, 1.0001, b, 5.5) - small[0]) ** 2 + (share(1, 1.0001, b, 20.5) - small[1]) ** 2)
            rows.append(f"pile,m2,1,1,{high},published,{source}: of those that stayed in the room {100 * small[0]:.0f} in 100 burnt 5 m2 or less and {100 * small[1]:.0f} in 100 up to 20")
            with open(os.path.join(sys.argv[2], place + ".csv"), "w", encoding="utf-8") as out:
                out.write("key,unit,low,value,high,kind,source\n" + "\n".join(rows + OTHER[place]) + "\n")


main()
