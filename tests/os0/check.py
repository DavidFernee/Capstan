#!/usr/bin/env python3
"""Regression checks for the OS0 attack-class study: class table, classifier precedence, reviewed
labels, and agreement between the committed data, summary and report."""
import collections
import csv
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "os0"))
import classes  # noqa: E402

DATA = ROOT / "tools" / "os0" / "data"
REPORT = ROOT / "docs" / "schooner" / "OS0-ATTACK-STUDY.md"
RFC = ROOT / "docs" / "schooner" / "RFC-schooner-attack-class-closure.md"
failures = []


def check(cond, message):
    if not cond:
        failures.append(message)


# Class table: unique ids, known kinds, every mechanism defined in the RFC.
ids = [c[0] for c in classes.CLASSES]
check(len(ids) == len(set(ids)), "duplicate class id")
rfc = RFC.read_text(encoding="utf-8")
for c in classes.CLASSES:
    check(c[2] in classes.KINDS, f"{c[0]}: unknown closure kind {c[2]}")
    if c[3] != "-":
        check(f"### {c[3]} " in rfc, f"{c[0]}: mechanism {c[3]} has no section in the RFC")

# Precedence: specific CWE beats generic; consequence beats cause; outcome words are not weaknesses.
cases = [
    (["CWE-20", "CWE-416"], "", "M1"),
    (["CWE-119"], "a use-after-free in the driver", "M1"),
    ([], "allows a local attacker to gain privileges via a crafted application", "U1"),
    ([], "could allow an unauthenticated, remote attacker to cause the device to reload", "D2"),
    (["CWE-400"], "", "D3"),
    ([], "improperly handles objects in memory", "M0"),
    (["CWE-1386"], "", "I3"),
    ([], "contains a security feature bypass of Mark of the Web", "A5"),
    (["CWE-78"], "", "I1"),
]
for cwes, text, want in cases:
    got, _ = classes.classify(cwes, text)
    check(got == want, f"classify({cwes}, {text!r}) = {got}, want {want}")

# Traceability: every class with a known closure names the documents that design it, and they exist.
trace = json.loads((ROOT / "tools" / "os0" / "traceability.json").read_text(encoding="utf-8"))
for c in classes.CLASSES:
    if c[0] == "U1":
        continue
    check(c[0] in trace and trace[c[0]], f"{c[0]}: no traceability entry")
    for ref in trace.get(c[0], []):
        path, _, section = ref.partition("#")
        f = ROOT / path
        check(f.exists(), f"{c[0]}: {path} does not exist")
        if f.exists() and section:
            check(section in f.read_text(encoding="utf-8"), f"{c[0]}: {path} has no section '{section}'")

# Reviewed labels name real classes and real exploited records.
kev = {r["cve"]: r for r in csv.DictReader(open(DATA / "kev-os.csv", encoding="utf-8"))}
for r in csv.DictReader(open(DATA / "reviewed-kev.csv", encoding="utf-8")):
    check(r["class"] in ids, f"{r['cve']}: reviewed class {r['class']} unknown")
    check(r["cve"] in kev, f"{r['cve']}: reviewed but not an operating-system KEV record")
    if r["cve"] in kev:
        check(kev[r["cve"]]["class"] == r["class"] and kev[r["cve"]]["basis"] == "reviewed",
              f"{r['cve']}: committed data does not carry the reviewed label")

# Summary agrees with the committed CSVs, and the report states the summary's totals.
summary = json.loads((DATA / "summary.json").read_text(encoding="utf-8"))
kinds = collections.Counter(classes.by_id(r["class"])[2] for r in kev.values())
check(summary["exploited"]["total"] == len(kev), "summary exploited total differs from kev-os.csv")
check(dict(kinds) == summary["exploited"]["by_kind"], "summary exploited kinds differ from kev-os.csv")
pub = list(csv.DictReader(open(DATA / "os-cves.csv", encoding="utf-8")))
check(summary["published"]["total"] == len(pub), "summary published total differs from os-cves.csv")
report = REPORT.read_text(encoding="utf-8")
known = len(kev) - kinds["unknown"]
check(f"**Total with a known weakness** | **{known}**" in report, "report total differs from data")

if failures:
    print("\n".join(failures))
    sys.exit(1)
print(f"OS0: {len(ids)} classes, {len(kev)} exploited and {len(pub)} published records consistent; "
      f"{len(cases)} precedence cases pass")
