#!/usr/bin/env python3
"""OS0: every operating-system vulnerability of 2025-2026, and every one exploited in the wild,
classified by attack class and mapped to the Schooner mechanism that closes it.

Usage:
    git clone --depth 1 https://github.com/CVEProject/cvelistV5.git CVELIST_DIR
    git clone --depth 1 https://github.com/cisagov/kev-data.git KEV_DIR
    python3 -I tools/os0/study.py CVELIST_DIR KEV_DIR [--since 2025-01-01]

Writes tools/os0/data/os-cves.csv, tools/os0/data/kev-os.csv, tools/os0/data/summary.json and
docs/schooner/OS0-ATTACK-STUDY.md. Re-run it whenever the class table (tools/os0/classes.py), the
reviewed labels (tools/os0/data/reviewed-kev.csv) or the closure RFC's mechanisms change.

Two populations:

  P (published)  every CVE published since --since whose record names an operating system:
                 Linux, Windows, Apple's operating systems, Android and the mobile chipset and GPU
                 vendors whose drivers ship in it, the BSDs, hypervisors, network-appliance
                 operating systems and processor/boot firmware. Classified mechanically.
  X (exploited)  every operating-system entry in CISA's Known Exploited Vulnerabilities catalogue,
                 all years: the attacks that are known to have succeeded. Classified mechanically,
                 then every record the rules could not place, or placed only from a generic CWE,
                 was read and labelled (reviewed-kev.csv).
"""

import argparse
import collections
import csv
import datetime
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "k0"))
import classes  # noqa: E402
import classify as k0  # noqa: E402

REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
DATA = os.path.join(HERE, "data")
REPORT = os.path.join(REPO, "docs", "schooner", "OS0-ATTACK-STUDY.md")

FAMILIES = [
    ("linux", "Linux kernel"),
    ("windows", "Windows"),
    ("apple", "macOS, iOS and Apple's other operating systems"),
    ("android", "Android, with its chipset and GPU drivers"),
    ("bsd", "FreeBSD, OpenBSD and NetBSD"),
    ("hypervisor", "Hypervisors"),
    ("appliance", "Network-appliance operating systems"),
    ("firmware", "Processor, boot and platform firmware"),
]
FAMILY_NAME = dict(FAMILIES)

APPLE_OS = re.compile(r"^(macos|ios|ipados|ios and ipados|watchos|tvos|visionos|apple tv software)\b", re.I)
APPLIANCE = re.compile(r"\b(ios xe|ios xr|nx-os|cisco ios|adaptive security appliance|firepower threat defense|"
                       r"junos|pan-os|fortios|fortiproxy|routeros|sonicos|big-ip|tmos|netscaler|arubaos|"
                       r"connect secure|policy secure|edgeos|vyos|zynos)\b", re.I)
BSD = re.compile(r"\b(freebsd|openbsd|netbsd|dragonfly ?bsd)\b", re.I)
HYPERVISOR = re.compile(r"\b(esxi|xen\b|hyper-v|virtualbox|qemu|kvm|bhyve|cloud hypervisor|firecracker)\b", re.I)
FIRMWARE = re.compile(r"\b(uefi|bios|firmware|bootloader|smm|system management mode|secure boot|"
                      r"processor|cpu|microcode|csme|management engine|sgx|tdx|sev(-snp)?|psp|amd secure|"
                      r"trusted execution|txt)\b", re.I)
ANDROID_ASSIGNERS = {"google_android", "Google_Devices", "SamsungMobile", "MediaTek", "qualcomm", "Arm", "Unisoc",
                     "imaginationtech"}
FIRMWARE_ASSIGNERS = {"AMD", "intel", "Insyde", "Phoenix", "binarly", "AMI", "Arm"}


def family_of_cve(meta, cna):
    assigner = meta.get("assignerShortName") or ""
    products = " | ".join(f"{a.get('vendor', '')} {a.get('product', '')}" for a in cna.get("affected", []) or [])
    plist = [a.get("product", "") or "" for a in cna.get("affected", []) or []]
    if assigner == "Linux":
        return "linux"
    if assigner == "microsoft":
        if any(re.search(r"\bwindows\b", p, re.I) for p in plist):
            text = title_of(cna) + " " + desc_of(cna)
            return "hypervisor" if re.search(r"hyper-v", text, re.I) else "windows"
        return None
    if assigner == "apple":
        return "apple" if any(APPLE_OS.search(p.strip()) for p in plist) else None
    if assigner in ("google_android", "Google_Devices", "SamsungMobile", "MediaTek", "qualcomm", "Unisoc", "imaginationtech"):
        return "android"
    if assigner == "Arm":
        return "android" if re.search(r"mali|gpu", products, re.I) else ("firmware" if FIRMWARE.search(products) else None)
    if BSD.search(products) or assigner == "freebsd":
        return "bsd"
    if assigner == "XEN" or HYPERVISOR.search(products):
        return "hypervisor"
    if APPLIANCE.search(products):
        return "appliance"
    if assigner in FIRMWARE_ASSIGNERS and FIRMWARE.search(products + " " + desc_of(cna)):
        return "firmware"
    return None


def desc_of(cna):
    for d in cna.get("descriptions", []) or []:
        if (d.get("lang") or "").lower().startswith("en"):
            return d.get("value") or ""
    return ""


def cwes_of(containers):
    out = []
    for c in [containers.get("cna", {})] + list(containers.get("adp", []) or []):
        for pt in c.get("problemTypes", []) or []:
            for d in pt.get("descriptions", []) or []:
                w = d.get("cweId")
                if not w:
                    m = re.search(r"CWE-\d+", d.get("description") or "")
                    w = m.group(0) if m else None
                if w and w not in out:
                    out.append(w)
    return out


def title_of(cna):
    return cna.get("title") or ""


def classify_record(family, cwes, title, desc):
    if family == "linux" and not [w for w in cwes if w not in classes.GENERIC_CWES]:
        # The kernel CNA rarely assigns a CWE; reuse K0's fix-description rules, then map its CWE.
        cls, cwe, _ = k0.classify(title, desc)
        if cls != "unclassified":
            mapped, basis = classes.classify([cwe] if cwe else [], cls + " " + desc)
            return mapped, "k0:" + cls
    return classes.classify(cwes, title + " " + desc)


def load_published(cvelist, since):
    rows = []
    root = os.path.join(cvelist, "cves")
    first_year = int(since[:4]) - 3
    for year in sorted(os.listdir(root)):
        if not year.isdigit() or int(year) < first_year:
            continue
        for directory, _, files in os.walk(os.path.join(root, year)):
            for name in files:
                if not name.endswith(".json"):
                    continue
                with open(os.path.join(directory, name), encoding="utf-8") as f:
                    rec = json.load(f)
                meta = rec.get("cveMetadata", {})
                if meta.get("state") != "PUBLISHED":
                    continue
                published = (meta.get("datePublished") or "")[:10]
                if published < since:
                    continue
                cna = rec.get("containers", {}).get("cna", {})
                fam = family_of_cve(meta, cna)
                if not fam:
                    continue
                cwes = cwes_of(rec.get("containers", {}))
                desc = re.sub(r"\s+", " ", desc_of(cna))
                cid, basis = classify_record(fam, cwes, title_of(cna), desc)
                rows.append({"cve": meta["cveId"], "published": published, "family": fam,
                             "assigner": meta.get("assignerShortName", ""), "cwes": ";".join(cwes),
                             "class": cid, "basis": basis})
    rows.sort(key=lambda r: r["cve"])
    return rows


KEV_WINDOWS = re.compile(r"windows|win32k|csrss|directx|enhanced cryptographic provider|http protocol stack|http\.sys|"
                         r"input method editor|internet key exchange|kerberos|streaming service|winverifytrust|"
                         r"xml core services|update notification manager|malware protection engine|defender|"
                         r"common log file|print spooler|smb|ntfs|dwm|desktop window", re.I)


def family_of_kev(x):
    vp, p = x["vendorProject"], x["product"]
    s = f"{vp} {p}"
    if vp == "Microsoft":
        if re.search(r"internet explorer|edge|office|word|excel|outlook|powerpoint|exchange|sharepoint|"
                     r"\.net|visual|sql server|skype|silverlight|publisher|project|iis|internet information|"
                     r"azure|partner center|power pages|forefront|configuration manager|mscomctl|vba|"
                     r"open management", p, re.I):
            return None
        return "hypervisor" if re.search(r"hyper-v", p, re.I) else ("windows" if KEV_WINDOWS.search(p) or p == "Microsoft" else None)
    if vp == "Apple":
        return None if re.search(r"safari|itunes|icloud|quicktime|webkit$", p, re.I) else "apple"
    if vp == "Linux":
        return "linux"
    if vp in ("Android", "Samsung", "Qualcomm", "MediaTek", "Unisoc", "Imagination Technologies") or \
            (vp == "Arm" and re.search(r"mali|gpu", p, re.I)) or (vp == "Google" and re.search(r"android|pixel", p, re.I)):
        return "android"
    if BSD.search(s):
        return "bsd"
    if HYPERVISOR.search(s):
        return "hypervisor"
    if APPLIANCE.search(s) or re.search(r"\b(asa|sma\s?\d*|firewall|gateway|router)\b", s, re.I) and \
            vp in ("Cisco", "SonicWall", "Zyxel", "Fortinet", "Juniper", "Palo Alto Networks", "MikroTik", "DrayTek",
                   "Citrix", "Ivanti", "F5", "Netgear", "D-Link", "TP-Link", "Sophos", "Check Point", "Array Networks"):
        return "appliance"
    if re.search(r"uefi|bios|firmware|secure boot", s, re.I) or vp in ("Intel", "AMD"):
        return "firmware"
    return None


def load_reviewed():
    path = os.path.join(DATA, "reviewed-kev.csv")
    out = {}
    if os.path.exists(path):
        with open(path, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                out[r["cve"]] = r
    return out


def load_kev(kev_dir):
    with open(os.path.join(kev_dir, "known_exploited_vulnerabilities.json"), encoding="utf-8") as f:
        kev = json.load(f)
    reviewed = load_reviewed()
    rows = []
    for x in kev["vulnerabilities"]:
        fam = family_of_kev(x)
        if not fam:
            continue
        text = f"{x['vulnerabilityName']} {x['shortDescription']}"
        if x["cveID"] in reviewed:
            cid, basis = reviewed[x["cveID"]]["class"], "reviewed"
        else:
            cid, basis = classes.classify(x.get("cwes") or [], text)
        rows.append({"cve": x["cveID"], "added": x["dateAdded"], "family": fam, "vendor": x["vendorProject"],
                     "product": x["product"], "cwes": ";".join(x.get("cwes") or []), "class": cid, "basis": basis,
                     "ransomware": x.get("knownRansomwareCampaignUse", ""), "name": x["vulnerabilityName"]})
    rows.sort(key=lambda r: r["cve"])
    return kev.get("catalogVersion", ""), rows


def snapshot(path):
    try:
        return subprocess.run(["git", "-C", path, "rev-parse", "HEAD"], capture_output=True, text=True,
                              check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def write_csv(path, rows, fields):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: r[k] for k in fields})


def tally(rows):
    by_class = collections.Counter(r["class"] for r in rows)
    by_kind = collections.Counter(classes.by_id(r["class"])[2] for r in rows)
    by_family = collections.defaultdict(collections.Counter)
    for r in rows:
        by_family[r["family"]][classes.by_id(r["class"])[2]] += 1
    return by_class, by_kind, by_family


def pct(n, d):
    return f"{100.0 * n / d:.1f}%" if d else "–"


KIND_LABEL = {
    "construction": "Closed by construction",
    "proof": "Closed by proof against a specification",
    "contained": "Contained: stopped safely, cannot cross a boundary",
    "hardware": "Narrowed, but rests on hardware",
    "human": "An authorised person does it",
    "unknown": "Vendor gave no detail",
}


def report(pub, kev, since, cvelist_sha, kev_ver, kev_sha):
    out = []
    p = out.append
    pc, pk, pf = tally(pub)
    kc, kk, kf = tally(kev)
    known_p = len(pub) - pk["unknown"]
    known_k = len(kev) - kk["unknown"]
    p("# OS0: attacks on operating systems, and how Schooner closes each class")
    p("")
    p("Generated by `tools/os0/study.py`; do not edit by hand. Re-run it when the class table, the reviewed labels "
      "or the closure RFC change. The mechanisms named here are specified in "
      "[RFC-schooner-attack-class-closure.md](RFC-schooner-attack-class-closure.md).")
    p("")
    p(f"**Sources.** CVE List V5 at `{cvelist_sha[:12]}`; CISA Known Exploited Vulnerabilities catalogue version "
      f"{kev_ver} (`{kev_sha[:12]}`).")
    p("")
    p("**What the closure column means.** It says which Schooner mechanism removes the attack class and how strong "
      "that removal is. It is a design claim about Schooner as specified, not a measurement of running code: no "
      "Schooner kernel exists yet. Each claim becomes evidence only when the mechanism is built and its proof "
      "obligation (RFC, section 5) is discharged.")
    p("")
    p("## Result")
    p("")
    p("| Closure | Exploited in the wild (X) | Share | Published since " + since + " (P) | Share |")
    p("|---|---|---|---|---|")
    for kind in classes.KINDS:
        if kind == "unknown":
            continue
        p(f"| {KIND_LABEL[kind]} | {kk[kind]} | {pct(kk[kind], known_k)} | {pk[kind]} | {pct(pk[kind], known_p)} |")
    p(f"| **Total with a known weakness** | **{known_k}** | | **{known_p}** | |")
    p(f"| {KIND_LABEL['unknown']} (excluded from shares) | {kk['unknown']} | | {pk['unknown']} | |")
    p("")
    closed_k = kk["construction"] + kk["proof"]
    closed_p = pk["construction"] + pk["proof"]
    p(f"- **{pct(closed_k, known_k)} of the operating-system attacks known to have succeeded** "
      f"({closed_k} of {known_k}) fall in classes Schooner's design closes by construction or by proof.")
    p(f"- The same holds for **{pct(closed_p, known_p)}** of the {known_p} operating-system CVEs published since "
      f"{since} whose weakness is known.")
    p(f"- **Contained** classes ({kk['contained']} exploited) are denial of service: Schooner's resource "
      "budgets stop them crossing a domain, but a component can still be made to fail.")
    p(f"- **Hardware** classes ({kk['hardware']} exploited) depend on the processor, memory and devices. Schooner "
      "narrows them through certified hardware, isolation policy and predictor flushing; it cannot remove a fault "
      "in the silicon.")
    p("")
    p("## Exploited in the wild, by attack class (X)")
    p("")
    p("| Class | Attack | Exploited | Share | Closure | Mechanism |")
    p("|---|---|---|---|---|---|")
    for c in classes.CLASSES:
        n = kc[c[0]]
        if not n:
            continue
        p(f"| {c[0]} | {c[1]} | {n} | {pct(n, len(kev))} | {KIND_LABEL[c[2]]} | {c[3]} |")
    p("")
    p("## Exploited in the wild, by operating system (X)")
    p("")
    head = "| Operating system | Total | " + " | ".join(KIND_LABEL[k].split(":")[0] for k in classes.KINDS) + " |"
    p(head)
    p("|---|---|" + "---|" * len(classes.KINDS))
    for fam, name in FAMILIES:
        tot = sum(kf[fam].values())
        if tot:
            p(f"| {name} | {tot} | " + " | ".join(str(kf[fam][k]) for k in classes.KINDS) + " |")
    p("")
    p("## Published since " + since + ", by attack class (P)")
    p("")
    p("| Class | Attack | CVEs | Share | Closure |")
    p("|---|---|---|---|---|")
    for c in classes.CLASSES:
        n = pc[c[0]]
        if n:
            p(f"| {c[0]} | {c[1]} | {n} | {pct(n, len(pub))} | {KIND_LABEL[c[2]]} |")
    p("")
    p("## Published since " + since + ", by operating system (P)")
    p("")
    p(head)
    p("|---|---|" + "---|" * len(classes.KINDS))
    for fam, name in FAMILIES:
        tot = sum(pf[fam].values())
        if tot:
            p(f"| {name} | {tot} | " + " | ".join(str(pf[fam][k]) for k in classes.KINDS) + " |")
    p("")
    p("## Method and limits")
    p("")
    p("1. **Scope.** An operating system here is the kernel and the privileged system components shipped with it, "
      "plus the layers directly below (hypervisor, firmware) and network-appliance operating systems. Browsers, "
      "office suites and server applications are excluded even when they run on the OS; a browser exploit chain "
      "appears only through the OS bug it uses to escape its sandbox.")
    p("2. **Families** are assigned from the record's numbering authority and affected products "
      "(`family_of_cve`, `family_of_kev`). The rules are published with the tool and can be checked.")
    p("3. **Classes** come from the CWEs the record carries (the numbering authority's, then CISA's enrichment); "
      "a generic CWE (for example CWE-20) gives way to a more specific description. Linux kernel records, which "
      "rarely carry a CWE, use K0's fix-description rules. The first matching class wins, consequences before causes.")
    p("4. **Reviewed labels.** Every exploited record the rules could not place, or placed only from a generic CWE, "
      "was read and labelled in `tools/os0/data/reviewed-kev.csv`. These labels were made by the AI assistant that "
      "wrote the classifier, not by independent reviewers; an independent relabelling is an open work item.")
    p("5. **Published population P is classified mechanically only.** Its figures are indicative; vendor CWEs are "
      "often coarse and some vendors (Apple, for example) publish little detail.")
    p("6. **A closure claim is per class, not per CVE.** It says that the class cannot arise in Schooner as "
      "specified. Logic errors are counted as closed by proof only where the component has a specification; the "
      "proof is only as good as that specification.")
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cvelist")
    ap.add_argument("kev")
    ap.add_argument("--since", default="2025-01-01")
    a = ap.parse_args()
    datetime.date.fromisoformat(a.since)
    pub = load_published(a.cvelist, a.since)
    kev_ver, kev = load_kev(a.kev)
    os.makedirs(DATA, exist_ok=True)
    write_csv(os.path.join(DATA, "os-cves.csv"), pub, ["cve", "published", "family", "assigner", "cwes", "class", "basis"])
    write_csv(os.path.join(DATA, "kev-os.csv"), kev,
              ["cve", "added", "family", "vendor", "product", "cwes", "class", "basis", "ransomware", "name"])
    pc, pk, pf = tally(pub)
    kc, kk, kf = tally(kev)
    summary = {"since": a.since, "cvelist": snapshot(a.cvelist), "kev_catalog": kev_ver, "kev": snapshot(a.kev),
               "published": {"total": len(pub), "by_kind": dict(pk), "by_class": dict(pc),
                             "by_family": {k: dict(v) for k, v in pf.items()}},
               "exploited": {"total": len(kev), "by_kind": dict(kk), "by_class": dict(kc),
                             "by_family": {k: dict(v) for k, v in kf.items()}}}
    with open(os.path.join(DATA, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, sort_keys=True)
        f.write("\n")
    with open(REPORT, "w", encoding="utf-8") as f:
        f.write(report(pub, kev, a.since, summary["cvelist"], kev_ver, summary["kev"]))
    print(f"P={len(pub)} X={len(kev)}")
    print("X kinds", dict(kk))
    print("P kinds", dict(pk))


if __name__ == "__main__":
    main()
