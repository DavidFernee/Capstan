#!/usr/bin/env python3
"""Download and trim the HMAC_DRBG known-answer vectors for stage L2 into
vectors/hmacdrbg.json, which check.py reads. Run by hand, with network:

    python3 -I tests/seachest/l2-drbg/gen_vectors.py [ACVP-SERVER-REF]

Source: NIST ACVP-Server gen-val/json-files/hmacDRBG-1.0/internalProjection.json (a U.S.
Government work) at the commit below. Kept: every test of the two SHA2-512 groups (no
derivation function; reseed; with and without prediction resistance), 15 each. Every
kept vector is first run through check.py's Python HMAC_DRBG (RefDrbg), so check.py's
generated sequences rest on a reference that reproduces NIST's answers. The
`cryptography` package has no HMAC_DRBG, so there is no third implementation to compare.
"""
import importlib.util, json, os, sys, urllib.request

REF = sys.argv[1] if len(sys.argv) > 1 else "c719d09ba78c58c8a2083f0967c23fafb2e088bc"
FETCHED = "2026-12-02"
URL = "https://raw.githubusercontent.com/usnistgov/ACVP-Server/" + REF + "/gen-val/json-files/hmacDRBG-1.0/internalProjection.json"
HERE = os.path.dirname(os.path.abspath(__file__))

spec = importlib.util.spec_from_file_location("l2check", os.path.join(HERE, "check.py"))
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def main():
    with urllib.request.urlopen(URL, timeout=120) as r:
        d = json.loads(r.read())
    doc = {"source": {"url": URL, "acvp_server_commit": REF, "fetched": FETCHED}, "cases": []}
    for g in d["testGroups"]:
        if g["mode"] != "SHA2-512":
            continue
        for t in g["tests"]:
            got = check.acvp_run(t, g["predResistance"])
            if got != t["returnedBits"].lower():
                raise SystemExit(f"RefDrbg disagrees with ACVP tc {t['tcId']}")
            doc["cases"].append({"pr": g["predResistance"], "test": t})
    os.makedirs(os.path.join(HERE, "vectors"), exist_ok=True)
    with open(os.path.join(HERE, "vectors", "hmacdrbg.json"), "w") as f:
        json.dump(doc, f, separators=(",", ":"))
        f.write("\n")
    print("hmacDRBG SHA2-512 cases:", len(doc["cases"]))


if __name__ == "__main__":
    main()
