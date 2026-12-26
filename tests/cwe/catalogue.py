#!/usr/bin/env python3
"""
Capstan CWE catalogue: every weakness in CWE 5.0, accounted for.

The atlas (tests/cwe/atlas.py) holds executable attempts. This file covers the whole MITRE list:
each of the 956 weaknesses in CWE 5.0's complete hierarchy (view CWE-1000) is either tested by
the atlas or has a row in tests/cwe/catalogue.csv saying where it stands and what Capstan could
do about it. Running this script checks that nothing is missing, duplicated or inconsistent, and
with --write-doc regenerates docs/CWE-CATALOGUE.md.

Inputs
  tests/cwe/cwe-5.0.csv     the CWE 5.0 weakness list (ID, name, abstraction, views 1000/1194/699),
                            derived from MITRE's CWE 5.0 release (2026-10-28). (c) The MITRE
                            Corporation; see tests/cwe/CWE-TERMS-OF-USE.txt.
  tests/cwe/catalogue.csv   one row per weakness the atlas does not test:
                            cwe, status, lever, parent, assessment

Statuses (catalogue rows)
  inherits     a variant whose tested parent's mechanism applies; `parent` names that atlas entry.
               A variant-specific attempt has not been written yet.
  absent       the construct or platform it needs does not exist in Capstan (Java EE, PHP,
               ActiveX, locks, ...); not yet written as an atlas attempt
  addressable  can be written today, or will be once a planned facility exists; the assessment
               names the measure that would prevent or reduce it, and `lever` where it belongs
  logic        a logic, design or policy decision no language can tell from intent; `lever` may
               name something that reduces it
  hardware     silicon, RTL or physical; `lever` names any software contribution
  umbrella     a pillar whose standing is the sum of its children

Levers (where the measure belongs)
  language compiler stdlib runtime framework ide toolchain keel firmware (or empty: none)

usage: catalogue.py [--write-doc]
"""
import csv, importlib.util, os, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
STATUSES = ["inherits", "absent", "addressable", "logic", "hardware", "umbrella"]
LEVERS = ["language", "compiler", "stdlib", "runtime", "framework", "ide", "toolchain", "keel", "firmware", ""]
PREVENTED = ("reject", "runtime", "neutral", "absent", "assumed")
ATLAS_ORDER = ["gap", "logic", "audited", "na", "assumed", "neutral", "runtime", "reject", "absent"]


def load_atlas():
    spec = importlib.util.spec_from_file_location("capstan_cwe_atlas", os.path.join(HERE, "atlas.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # defines the entries; main() only runs as a script
    worst = {}
    for e in mod.E:
        c, v = e["cwe"], e["verdict"]
        if c not in worst or ATLAS_ORDER.index(v) < ATLAS_ORDER.index(worst[c]):
            worst[c] = v
    return mod, worst


def load_csv(name):
    with open(os.path.join(HERE, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def check():
    errors = []
    mitre = {int(r["cwe"]): r for r in load_csv("cwe-5.0.csv")}
    if len(mitre) != 956:
        errors.append(f"cwe-5.0.csv has {len(mitre)} weaknesses; CWE 5.0 has 956")
    atlas, worst = load_atlas()
    rows = {}
    for r in load_csv("catalogue.csv"):
        c = int(r["cwe"])
        where = f"catalogue.csv CWE-{c}"
        if c in rows:
            errors.append(f"{where}: listed twice")
        rows[c] = r
        if c not in mitre:
            errors.append(f"{where}: not a weakness in CWE 5.0")
        if c in worst:
            errors.append(f"{where}: already tested by the atlas ({worst[c]}); remove the row")
        if r["status"] not in STATUSES:
            errors.append(f"{where}: unknown status {r['status']!r}")
        if r["lever"] not in LEVERS:
            errors.append(f"{where}: unknown lever {r['lever']!r}")
        if not r["assessment"].strip():
            errors.append(f"{where}: no assessment")
        if r["status"] == "inherits":
            p = int(r["parent"]) if r["parent"].isdigit() else None
            if p not in worst:
                errors.append(f"{where}: inherits from CWE-{r['parent']}, which the atlas does not test")
            elif worst[p] not in PREVENTED + ("audited", "gap"):
                errors.append(f"{where}: inherits from CWE-{p}, whose atlas verdict ({worst[p]}) prevents nothing")
        elif r["parent"]:
            errors.append(f"{where}: only 'inherits' rows name a parent")
        if r["status"] == "hardware" and c in mitre and "1194" not in mitre[c]["views"].split():
            errors.append(f"{where}: classed as hardware but not in the Hardware Design view (CWE-1194)")
        if r["status"] == "addressable" and not r["lever"]:
            errors.append(f"{where}: addressable, but no lever says where the measure belongs")
    missing = sorted(c for c in mitre if c not in worst and c not in rows)
    for c in missing:
        errors.append(f"CWE-{c} ({mitre[c]['name']}) is neither tested by the atlas nor in catalogue.csv")
    retired = sorted(c for c in worst if c not in mitre)
    return errors, mitre, atlas, worst, rows, retired


def link(c):
    return f"[{c}](https://cwe.mitre.org/data/definitions/{c}.html)"


def esc(s):
    return s.replace("|", "\\|")


def write_doc(mitre, atlas, worst, rows, retired):
    tested = {c: v for c, v in worst.items() if c in mitre}
    st = Counter(r["status"] for r in rows.values())
    tv = Counter(tested.values())
    prevented = sum(tv[v] for v in PREVENTED)
    L = [
        "# CWE catalogue: every CWE 5.0 weakness, accounted for",
        "",
        "Generated by `tests/cwe/catalogue.py --write-doc`; do not edit by hand. Edit",
        "`tests/cwe/catalogue.csv` (assessments) or `tests/cwe/atlas.py` (executable attempts).",
        "",
        f"MITRE's CWE 5.0 (released 28 October 2026) lists **{len(mitre)} weaknesses** in its complete",
        "hierarchy (view CWE-1000). This catalogue asks of each one: can it be written in Capstan, and if",
        "it can, could something be done about it? The [CWE atlas](CWE-ATLAS.md) answers with an executable",
        "attempt where one can be written; every other weakness has a recorded assessment here. The test",
        "suite fails if any CWE 5.0 weakness is missing.",
        "",
        "Not every weakness can be made inexpressible. Many describe hardware, development process,",
        "or design and policy choices that a program can express exactly as intended. Those are",
        "classified honestly rather than counted as prevented, so the numbers below can be quoted.",
        "",
        "## Where every weakness stands",
        "",
        "| Standing | Weaknesses |",
        "|---|---|",
        f"| **Tested by the atlas** (an executable attempt, re-checked on every run) | **{len(tested)}** |",
        f"| &nbsp;&nbsp;prevented: rejected, stopped, neutralised or inexpressible | {prevented} |",
        f"| &nbsp;&nbsp;possible only through an audited escape hatch | {tv['audited']} |",
        f"| &nbsp;&nbsp;**gap: can still be written** | **{tv['gap']}** |",
        f"| &nbsp;&nbsp;logic or design: beyond any language | {tv['logic']} |",
        f"| &nbsp;&nbsp;facility not present yet (atlas `na`) | {tv['na']} |",
        f"| Variant of a tested weakness; the parent's mechanism applies, variant attempt not yet written | {st['inherits']} |",
        f"| Construct or platform absent from Capstan; attempt not yet written | {st['absent']} |",
        f"| **Addressable**: a specific measure is proposed (below) | **{st['addressable']}** |",
        f"| Logic, design or policy: beyond any language | {st['logic']} |",
        f"| Hardware or physical | {st['hardware']} |",
        f"| Pillar summarising its children | {st['umbrella']} |",
        f"| **Total** | **{len(tested) + len(rows)}** |",
        "",
    ]
    if retired:
        L += [f"The atlas also tests {len(retired)} entries that are not current weaknesses in CWE 5.0 "
              "(deprecated or removed): " + ", ".join(f"CWE-{c}" for c in retired) + ". They are kept as tests.", ""]
    lev = Counter(r["lever"] for r in rows.values() if r["lever"])
    names = {
        "language": "Language (type system, syntax)", "compiler": "Compiler checks and warnings",
        "stdlib": "Standard library APIs", "runtime": "Runtime", "framework": "Web/app framework (v0.9) and Shroud",
        "ide": "Anchor IDE and Capstan Review", "toolchain": "Build, packages and supply chain",
        "keel": "Keel (kernel)", "firmware": "Firmware written in Capstan",
    }
    L += ["## What could be done, by where it belongs", "",
          "Catalogue entries with a lever: the part of the Capstan project where a measure would prevent or",
          "reduce the weakness (for logic and hardware entries, only reduce).", "",
          "| Lever | Entries | of which addressable |", "|---|---|---|"]
    for k in LEVERS[:-1]:
        if lev[k]:
            a = sum(1 for r in rows.values() if r["lever"] == k and r["status"] == "addressable")
            L.append(f"| {names[k]} | {lev[k]} | {a} |")
    L += [""]

    gaps = [e for e in atlas.E if e["verdict"] == "gap"]
    L += ["## Open gaps found by executable attempts", "",
          "| CWE | Weakness | Plan |", "|---|---|---|"]
    for e in sorted(gaps, key=lambda e: e["cwe"]):
        L.append(f"| {link(e['cwe'])} | {esc(e['name'])} | {esc(e['note'])} |")
    L += [""]

    sections = [
        ("addressable", "Addressable: what could be done", "Each of these can be written in Capstan today, or will be once the facility it needs exists. The assessment names the measure."),
        ("inherits", "Variants of tested weaknesses", "The parent's mechanism applies; writing a variant-specific attempt in the atlas would turn each into a test."),
        ("absent", "Constructs and platforms Capstan does not have", "Inexpressible today because the construct or platform does not exist. Each can be written as an atlas attempt; the assessment says what must stay true when related facilities arrive."),
        ("logic", "Beyond any language: logic, design and policy", "Code expresses these exactly as intended. Where a lever is named, Capstan can reduce the risk without preventing it."),
        ("umbrella", "Pillars", ""),
        ("hardware", "Hardware and physical", "Outside what program code can express. Where a lever is named, software written in Capstan can contribute."),
    ]
    for status, title, intro in sections:
        sel = sorted((c for c, r in rows.items() if r["status"] == status))
        L += [f"## {title} ({len(sel)})", ""]
        if intro:
            L += [intro, ""]
        if status == "inherits":
            L += ["| CWE | Weakness | Parent (atlas verdict) | Assessment |", "|---|---|---|---|"]
            for c in sel:
                p = int(rows[c]["parent"])
                L.append(f"| {link(c)} | {esc(mitre[c]['name'])} | {link(p)} ({worst[p]}) | {esc(rows[c]['assessment'])} |")
        else:
            L += ["| CWE | Weakness | Lever | Assessment |", "|---|---|---|---|"]
            for c in sel:
                L.append(f"| {link(c)} | {esc(mitre[c]['name'])} | {rows[c]['lever'] or '—'} | {esc(rows[c]['assessment'])} |")
        L += [""]
    L += ["## Tested by the atlas", "",
          "| CWE | Weakness | Weakest atlas verdict |", "|---|---|---|"]
    for c in sorted(tested):
        L.append(f"| {link(c)} | {esc(mitre[c]['name'])} | {atlas.LABEL[tested[c]]} |")
    L += ["", "---", "",
          "CWE weakness names are from CWE 5.0, © The MITRE Corporation, reproduced under the",
          "[CWE Terms of Use](../tests/cwe/CWE-TERMS-OF-USE.txt). CWE is a trademark of The MITRE",
          "Corporation. Assessments are Capstan's own and are not an official MITRE mapping.", ""]
    with open(os.path.join(ROOT, "docs/CWE-CATALOGUE.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L))


def main():
    errors, mitre, atlas, worst, rows, retired = check()
    for e in errors:
        print("  FAIL ", e)
    if "--write-doc" in sys.argv and not errors:
        write_doc(mitre, atlas, worst, rows, retired)
    tested = sum(1 for c in worst if c in mitre)
    st = Counter(r["status"] for r in rows.values())
    print(f"CWE catalogue: {len(mitre)} CWE 5.0 weaknesses, {tested} tested by the atlas, "
          f"{len(rows)} assessed ({st['addressable']} addressable, {st['logic']} logic, "
          f"{st['hardware']} hardware); {len(errors)} problem(s)")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
