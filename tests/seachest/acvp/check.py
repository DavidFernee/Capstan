#!/usr/bin/env python3
"""Seachest answers ACVP vector sets correctly, in the C and the native build.

    check.py CAPSTANC CC [CFLAGS...]

Builds tests/seachest/acvp/runner.cap with lib/seachest/api.cap, and runs
tools/seachest/acvp/acvp.py check over the vector sets in vectors/:

- vectors/nist: a subset of NIST's ACVP sample vector sets (usnistgov/ACVP-Server), cut
  by tools/seachest/acvp/trim.py to what Seachest answers;
- vectors/local: AES-256-GCM, PBKDF2 and P-256/P-384 ECDH sets, which NIST's sample draw
  lacks, and CTR_DRBG at the module's own nonce and personalisation-string lengths, written
  by tools/seachest/acvp/local_vectors.py with answers from pyca/cryptography (and, for the
  DRBG, SP 800-90A written out in Python).

Before running anything, it checks that the limits the approved indicator and the DRBG use
(named constants in lib/seachest/) are the ones registration.json registers.

Every set must have no failing test, and at least one test passed or (random answers
without pyca/cryptography) reported unchecked. Answers that depend on the
module's own randomness (ECDSA keys and signatures, GCM's IV, KAS AFT, hedged ML-DSA without
a replayed rnd) are checked with pyca/cryptography where it is installed and are otherwise
reported as unchecked, never as passed. On Linux CI runners (which have the library) an unchecked
answer fails the test, so a missing library cannot silently thin the evidence. The native build (Linux
x86-64) is the build intended for validation (nothing is validated yet); elsewhere only the
C build runs, with a note.
"""
import json, os, platform, re, subprocess, sys, tempfile
import importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
ACVP = os.path.join(ROOT, "tools", "seachest", "acvp", "acvp.py")


def verdict_regressions():
    spec = importlib.util.spec_from_file_location("seachest_acvp", ACVP)
    acvp = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(acvp)

    class StubRunner:
        def __init__(self, response):
            self.response = response

        def ask(self, *_fields):
            return self.response

    def rejected(call, response):
        try:
            call(StubRunner(response))
        except RuntimeError:
            return
        raise AssertionError("malformed or operational runner response was accepted: %r" % (response,))

    invalid_mldsa = lambda runner: acvp.mldsa_group("sigVer", {
        "parameterSet": "ML-DSA-87",
        "tgId": 1,
        "tests": [{"tcId": 1, "message": "00", "signature": "00"}],
    }, runner, {})
    assert invalid_mldsa(StubRunner(["0"]))["tests"][0]["testPassed"] is False
    for response in (["FAIL", "self-test failed"], ["0", "self-test failed"], ["2"], []):
        rejected(invalid_mldsa, response)

    ecdsa_sigver = lambda runner: acvp.ecdsa_sigver_group({
        "curve": "P-256", "hashAlg": "SHA2-256", "tgId": 1,
        "tests": [{"tcId": 1, "qx": "00", "qy": "00", "message": "", "r": "00", "s": "00"}],
    }, runner)
    assert ecdsa_sigver(StubRunner(["0"]))["tests"][0]["testPassed"] is False
    rejected(ecdsa_sigver, ["FAIL", "service unavailable"])
    rejected(ecdsa_sigver, ["0", "service unavailable"])

    ecdsa_keyver = lambda runner: acvp.ecdsa_keyver_group({
        "curve": "P-256", "tgId": 1, "tests": [{"tcId": 1, "qx": "00", "qy": "00"}],
    }, runner)
    assert ecdsa_keyver(StubRunner(["0"]))["tests"][0]["testPassed"] is False
    rejected(ecdsa_keyver, ["FAIL", "service unavailable"])

    mlkem_key_check = lambda runner: acvp.mlkem_group({
        "parameterSet": "ML-KEM-512", "function": "encapsulationKeyCheck", "tgId": 1,
        "tests": [{"tcId": 1, "ek": "00"}],
    }, runner)
    assert mlkem_key_check(StubRunner(["0"]))["tests"][0]["testPassed"] is False
    rejected(mlkem_key_check, ["FAIL", "module error"])

    gcm_invalid = lambda runner: acvp.gcm_group({
        "keyLen": 256, "ivLen": 96, "tagLen": 128, "direction": "decrypt",
        "tgId": 1, "tests": [{"tcId": 1, "key": "00", "iv": "00", "aad": "", "ct": "", "tag": "00"}],
    }, runner)
    assert gcm_invalid(StubRunner(["0"]))["tests"][0]["testPassed"] is False
    rejected(gcm_invalid, ["FAIL", "module error"])
    rejected(gcm_invalid, ["0", "bad input"])

    kas_val = lambda runner: acvp.kas_group({
        "scheme": "ephemeralUnified", "domainParameterGenerationMode": "P-256",
        "hashFunctionZ": "none", "testType": "VAL", "tgId": 1,
        "tests": [{
            "tcId": 1, "ephemeralPublicServerX": "00", "ephemeralPublicServerY": "00",
            "ephemeralPrivateIut": "00", "z": "00",
        }],
    }, runner)
    assert kas_val(StubRunner(["01"]))["tests"][0]["testPassed"] is False
    rejected(kas_val, ["FAIL", "invalid private key"])
    rejected(kas_val, [""])


def sets():
    out = []
    for kind in ("nist", "local"):
        d = os.path.join(HERE, "vectors", kind)
        out += [os.path.join(d, n) for n in sorted(os.listdir(d))]
    return out


def run_check(label, exe):
    r = subprocess.run([sys.executable, "-I", ACVP, "check", exe] + sets(), capture_output=True, text=True, timeout=1800)
    lines = [l for l in r.stdout.splitlines() if not l.startswith("    ")]
    total = 0
    for l in lines:
        m = re.match(r"(\S+)\s+(\d+) passed, (\d+) failed", l)
        if not m:
            continue
        passed, failed = int(m.group(2)), int(m.group(3))
        u = re.search(r"(\d+) random answer\(s\) not checked", l)
        if failed or passed + (int(u.group(1)) if u else 0) == 0:
            print(f"FAIL {label}: {l}\n" + r.stdout[-3000:] + r.stderr[-2000:])
            return None
        total += passed
    if r.returncode != 0 or total == 0:
        print(f"FAIL {label}: acvp.py exit {r.returncode}\n" + r.stdout[-3000:] + r.stderr[-2000:])
        return None
    unchecked = sum(int(n) for n in re.findall(r"(\d+) random answer\(s\) not checked", r.stdout))
    return total, unchecked


def const(path, name):
    m = re.search(r"^const int %s = (\d+);" % name, open(os.path.join(ROOT, "lib", "seachest", path)).read(), re.M)
    if not m:
        raise SystemExit("FAIL %s not found in lib/seachest/%s" % (name, path))
    return int(m.group(1))


def domain_max(dom):
    return max(d["max"] if isinstance(d, dict) else d for d in dom)


def domain_has(dom, v):
    return any((d["min"] <= v <= d["max"] and (v - d["min"]) % d["increment"] == 0) if isinstance(d, dict) else d == v for d in dom)


def registration_problems():
    """Where the limits the approved indicator and the DRBG use differ from what
    tools/seachest/acvp/registration.json registers for CAVP testing (third audit, M-2;
    the DRBG instantiation). Each limit is a named constant in lib/seachest/."""
    reg = json.load(open(os.path.join(ROOT, "tools", "seachest", "acvp", "registration.json")))
    algs = reg if isinstance(reg, list) else reg.get("algorithms", [])
    by = {}
    for a in algs:
        by.setdefault(a["algorithm"], []).append(a)
    bad = []

    def want(cond, what):
        if not cond:
            bad.append(what)

    want("hmacDRBG" not in by, "hmacDRBG is registered, but the module's DRBG is CTR_DRBG")
    drbg = by["ctrDRBG"][0]["capabilities"][0]
    want(drbg["mode"] == "AES-256" and drbg["derFuncEnabled"], "ctrDRBG must be AES-256 with the derivation function")
    want(domain_has(drbg["entropyInputLen"], 512), "ctrDRBG entropyInputLen must include 512 (the module's entropy input)")
    want(domain_has(drbg["nonceLen"], 512), "ctrDRBG nonceLen must include 512 (the module's nonce)")
    want(domain_max(drbg["persoStringLen"]) == 8 * const("selftest.cap", "SC_DRBG_MAX_PERSO"),
         "ctrDRBG persoStringLen must reach exactly SC_DRBG_MAX_PERSO bits")
    want(all(domain_has(drbg["persoStringLen"], b) for b in range(0, 8 * const("selftest.cap", "SC_DRBG_MAX_PERSO") + 1, 8)),
         "ctrDRBG persoStringLen must cover every byte length up to SC_DRBG_MAX_PERSO")
    kdas = {a["mode"]: a for a in by["KDA"]}
    want("OneStep" in kdas, "KDA OneStep (seachest_kdf, and key establishment) must be registered")
    if "OneStep" in kdas:
        want([f["auxFunctionName"] for f in kdas["OneStep"]["auxFunctions"]] == ["SHA2-384"],
             "KDA OneStep's only auxiliary function must be SHA2-384 (seachest_kdf's hash)")
    for mode, kda in sorted(kdas.items()):
        want(min(d["min"] for d in kda["z"]) == 8 * const("api.cap", "SEACHEST_MIN_APPROVED_KDF_INPUT"), "KDA %s z min must be SEACHEST_MIN_APPROVED_KDF_INPUT bits" % mode)
        want(domain_max(kda["z"]) == 8 * const("api.cap", "SEACHEST_MAX_APPROVED_KDF_INPUT"), "KDA %s z max must be SEACHEST_MAX_APPROVED_KDF_INPUT bits" % mode)
        want(kda["l"] == 8 * const("api.cap", "SEACHEST_MAX_APPROVED_KDF_OUTPUT"), "KDA %s l must be SEACHEST_MAX_APPROVED_KDF_OUTPUT bits" % mode)
    kw = by["ACVP-AES-KW"][0]
    want(min(d["min"] for d in kw["payloadLen"]) == 8 * const("kw.cap", "SC_KW_MIN_PAYLOAD"), "ACVP-AES-KW payloadLen min must be SC_KW_MIN_PAYLOAD bits")
    want(domain_max(kw["payloadLen"]) == 8 * const("kw.cap", "SC_KW_MAX_PAYLOAD"), "ACVP-AES-KW payloadLen max must be SC_KW_MAX_PAYLOAD bits")
    want(domain_has(kw["payloadLen"], 8 * (const("api.cap", "SEACHEST_WRAPPED_KEY_BYTES") - 8)),
         "ACVP-AES-KW payloadLen must include the services' payload (SEACHEST_WRAPPED_KEY_BYTES less one semiblock)")
    caps = sorted(by["PBKDF"][0]["capabilities"], key=lambda c: domain_max(c["keyLen"]))
    want(len(caps) == 2, "PBKDF must have two capabilities (short and long outputs)")
    if len(caps) == 2:
        short, long_ = caps
        want(domain_max(short["keyLen"]) == 8 * const("api.cap", "SEACHEST_PBKDF2_REG_SHORT_OUTPUT"), "PBKDF short keyLen max must be SEACHEST_PBKDF2_REG_SHORT_OUTPUT bits")
        want(domain_max(short["iterationCount"]) == const("api.cap", "SEACHEST_PBKDF2_REG_SHORT_ITERATIONS"), "PBKDF short iterationCount max must be SEACHEST_PBKDF2_REG_SHORT_ITERATIONS")
        want(domain_max(long_["keyLen"]) == 8 * const("api.cap", "SEACHEST_PBKDF2_REG_MAX_OUTPUT"), "PBKDF long keyLen max must be SEACHEST_PBKDF2_REG_MAX_OUTPUT bits")
        want(domain_max(long_["iterationCount"]) == const("api.cap", "SEACHEST_PBKDF2_REG_LONG_ITERATIONS"), "PBKDF long iterationCount max must be SEACHEST_PBKDF2_REG_LONG_ITERATIONS")
        want(min(d["min"] for d in long_["keyLen"]) == domain_max(short["keyLen"]) + 8, "PBKDF long keyLen must start where the short one ends")
    return bad


def main():
    try:
        verdict_regressions()
    except (AssertionError, RuntimeError) as e:
        print("FAIL ACVP verdict regressions: %s" % e)
        return 1
    capstanc, cc, flags = sys.argv[1], sys.argv[2], sys.argv[3:]
    problems = registration_problems()
    if problems:
        print("FAIL the approved indicator's limits and registration.json disagree:\n  " + "\n  ".join(problems))
        return 1
    api = os.path.join(ROOT, "lib", "seachest", "api.cap")
    prog = os.path.join(HERE, "runner.cap")
    utf8 = os.path.join(ROOT, "lib", "std", "utf8.cap")
    with tempfile.TemporaryDirectory() as d:
        c = os.path.join(d, "runner.c")
        r = subprocess.run([capstanc, "build", "--strict", "--seachest-tests", "-o", c, api, utf8, prog], capture_output=True, text=True)
        if r.returncode != 0:
            print("FAIL runner does not compile:\n" + (r.stdout + r.stderr)[-2000:])
            return 1
        exe = os.path.join(d, "runner")
        subprocess.run([cc] + flags + [c, "-o", exe, "-lm"], check=True)
        results = {"C": run_check("C build", exe)}
        if results["C"] is None:
            return 1
        native = platform.system() == "Linux" and platform.machine() in ("x86_64", "AMD64")
        if native:
            nexe = os.path.join(d, "runner-native")
            r = subprocess.run([capstanc, "native", "--seachest-tests", "-o", nexe, "--rt", os.path.join(ROOT, "lib", "native", "rt.cap"), api, utf8, prog],
                               capture_output=True, text=True)
            if r.returncode != 0:
                print("FAIL native runner does not build:\n" + (r.stdout + r.stderr)[-2000:])
                return 1
            os.chmod(nexe, 0o700)
            results["native"] = run_check("native build", nexe)
            if results["native"] is None:
                return 1
    n = len(sets())
    if os.environ.get("GITHUB_ACTIONS") and platform.system() == "Linux" and any(v[1] for v in results.values()):
        print("FAIL random answers went unchecked in CI: install pyca/cryptography so that they are checked")
        return 1
    parts = ["%s %d passed%s" % (k, v[0], " (%d random answers unchecked: no pyca/cryptography)" % v[1] if v[1] else "")
             for k, v in results.items()]
    note = "" if native else "; native build not run (not Linux x86-64)"
    print("seachest ACVP: %d vector sets (NIST samples and local cross-checks), none failing: %s%s" % (n, ", ".join(parts), note))
    return 0


if __name__ == "__main__":
    sys.exit(main())
