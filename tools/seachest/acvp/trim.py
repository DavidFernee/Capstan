#!/usr/bin/env python3
"""Cut NIST's ACVP sample vector sets down to what Seachest answers, for the repository.

    trim.py ACVP_SERVER_JSON_FILES OUT_DIR [TESTS_PER_GROUP]

ACVP_SERVER_JSON_FILES is gen-val/json-files from a checkout of usnistgov/ACVP-Server
(NIST's work, not subject to copyright in the United States). For each sample set named
below, this keeps up to 6 of the groups acvp.py answers (the registered parameter sets
first) (decided by acvp.py's own rules, so the two cannot disagree) and at most TESTS_PER_GROUP tests of each (default 3; one Monte Carlo
test), with the matching expected results and internal projection. The full sets stay
outside the repository: acvp.py check runs them in a few minutes.
"""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import acvp  # noqa: E402

SETS = ["SHA2-256-1.0", "SHA2-384-1.0", "SHA2-512-1.0", "SHA3-256-2.0", "SHA3-512-2.0",
        "HMAC-SHA2-256-1.0", "HMAC-SHA2-384-1.0", "HMAC-SHA2-512-1.0", "hmacDRBG-SP800-90Ar1",
        "ECDSA-KeyGen-FIPS186-5", "ECDSA-KeyVer-FIPS186-5", "ECDSA-SigGen-FIPS186-5", "ECDSA-SigVer-FIPS186-5",
        "KDA-HKDF-Sp800-56Cr2", "ML-KEM-keyGen-FIPS203", "ML-KEM-encapDecap-FIPS203",
        "ML-DSA-keyGen-FIPS204", "ML-DSA-sigGen-FIPS204", "ML-DSA-sigVer-FIPS204"]


MAX_GROUPS = 6


class Probe(Exception):
    pass


class FakeRun:
    """Stands in for the runner: the first request means the group would be answered."""

    def ask(self, *fields):
        raise Probe()


def answered(prompt, g):
    try:
        acvp.answer_group(prompt, g, FakeRun(), {})
    except Probe:
        return True
    except acvp.Skip:
        return False
    return True


def keep_tests(g, n):
    tests = [t for t in g["tests"] if not ("len" in t and int(t["len"]) % 8)]
    if g.get("testType") == "MCT":
        n = 1
    if "parameterSet" in g and g["parameterSet"] in ("ML-DSA-87", "ML-KEM-1024"):
        n = max(n, 2)  # the registered parameter sets get one more
    return tests[:n]


def trim(src, out, n):
    total = 0
    for name in SETS:
        d = os.path.join(src, name)
        prompt = acvp.load(os.path.join(d, "prompt.json"))
        expected = acvp.load(os.path.join(d, "expectedResults.json"))
        ip = acvp.load(os.path.join(d, "internalProjection.json"))
        pg, eg, ig = [], [], []
        # The registered parameter sets first, then at most MAX_GROUPS groups per set.
        order = sorted(prompt["testGroups"], key=lambda g: g.get("parameterSet") not in ("ML-DSA-87", "ML-KEM-1024"))
        for g in order:
            if len(pg) >= MAX_GROUPS:
                break
            if not answered(prompt, g):
                continue
            tests = keep_tests(g, n)
            if not tests:
                continue
            ids = {t["tcId"] for t in tests}
            pg.append(dict(g, tests=tests))
            for src_groups, dst in ((expected["testGroups"], eg), (ip["testGroups"], ig)):
                for x in src_groups:
                    if x["tgId"] == g["tgId"]:
                        dst.append(dict(x, tests=[t for t in x["tests"] if t["tcId"] in ids]))
            total += len(tests)
        if not pg:
            continue
        od = os.path.join(out, name)
        os.makedirs(od, exist_ok=True)
        for fname, base, groups in (("prompt.json", prompt, pg), ("expectedResults.json", expected, eg),
                                    ("internalProjection.json", ip, ig)):
            with open(os.path.join(od, fname), "w") as f:
                json.dump([{"acvVersion": "1.0"}, dict(base, testGroups=groups)], f, separators=(",", ":"))
    return total


def main(argv):
    if len(argv) not in (3, 4):
        print(__doc__)
        return 2
    n = trim(argv[1], argv[2], int(argv[3]) if len(argv) == 4 else 3)
    print("kept %d tests" % n)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
