"""Counts England's fires in buildings that were not homes, for lib/records.

  python3 -I england.py Datasheet.csv odd > england-odd.csv

Datasheet.csv is the sheet of that name in the government's Other_building_fires_dataset.ods (July 2026 edition), saved as CSV. It is 142 MB, so
only these counts are kept here. Sheds, garages and greenhouses are left out. `odd` takes the years that begin in an odd number (2011/12, 2013/14 ...):
the model may be set or mended by looking at those. `even` takes the others, which nobody looks at until a final score.
"""
import collections, csv, sys

FIELDS = ("IGNITION_TO_DISCOVERY", "FIRE_SIZE_ON_ARRIVAL", "SPREAD_OF_FIRE", "FIRE_DAMAGE_EXTENT", "RESPONSE_TIME", "VEHICLES", "TIME_AT_SCENE")
counts = {f: collections.Counter() for f in FIELDS}
both = collections.Counter()
out_already = collections.Counter()
want = 1 if sys.argv[2] == "odd" else 0
with open(sys.argv[1], newline="", encoding="utf-8") as sheet:
    for r in csv.DictReader(sheet):
        year = r["FINANCIAL_YEAR"][:4]
        if not year.isdigit() or int(year) % 2 != want or r["BUILDING_TYPE"].startswith("Shed"):
            continue
        for f in FIELDS:
            counts[f][r[f]] += 1
        if r["LATE_CALL"] == "yes":
            out_already[r["TIME_AT_SCENE"]] += 1
        both[r["SPREAD_OF_FIRE"], r["FIRE_DAMAGE_EXTENT"]] += 1
out = csv.writer(sys.stdout, lineterminator="\n")
out.writerow(("figure", "value", "fires"))
for f in FIELDS:
    for value, n in counts[f].most_common():
        out.writerow((f, value, n))
for (spread, area), n in both.most_common():
    out.writerow(("SPREAD_OF_FIRE / FIRE_DAMAGE_EXTENT", spread + " / " + area, n))
for value, n in out_already.most_common():
    out.writerow(("out before the call / TIME_AT_SCENE", value, n))
