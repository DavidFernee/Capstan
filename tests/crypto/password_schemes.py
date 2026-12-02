#!/usr/bin/env python3
"""Hash and password scheme tables (docs/SPEC.md, "Hash and password schemes").

usage: password_schemes.py ROOT CAPSTANC CC WORKDIR [--native]

1. The production tables are identical in Seachest (lib/seachest/builtins.cap, which both
   backends compile the builtins to) and bootstrap/capstan0.py; every password entry
   costs at least the floor below and every hash entry names an algorithm Seachest
   computes. Verification still compares keys with the constant-time primitive.
2. Language-version upgrade, simulated by rewriting the password table in a copy of
   lib/seachest/ that the test program loads (small costs, so the test is quick):
     V1 = [current 1000]
     V2 = [current 2000, deprecated 1000]
     V3 = [current 2000, removed 1000]
   A V1 record verifies under V2 and needs rehash (it is re-hashed at the next
   sign-in); V2 makes 2000-cost records; V3 rejects the V1 record. Records move
   between the C and native builds. A table whose first entry is not current stops
   the program.
3. Downgrade and cost attacks: under V2, a record whose key is correctly derived at
   a cost not in the table (weaker or stronger), or with a non-canonical cost, never
   verifies.
"""
import hashlib
import os
import re
import subprocess
import sys

FLOOR = 600000      # PBKDF2-HMAC-SHA256 iterations: the weakest entry production may accept
HASH_ALGS = {"sha256"}
S_TABLE = 'List<string> sc_builtin_password_schemes() {\n    List<string> t = new List<string>();\n    t.push("current:pbkdf2-sha256$600000");\n    return t;'
SALT = bytes(range(16))


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=600, **kw)


def tables(root):
    nt = open(os.path.join(root, "lib/seachest/builtins.cap")).read()
    s0 = open(os.path.join(root, "bootstrap/capstan0.py")).read()

    def n_list(name):
        m = re.search(r"List<string> " + name + r"\(\) \{(.*?)\n\}", nt, re.S)
        return re.findall(r't\.push\("([^"]*)"\);', m.group(1)) if m else None

    def s0_list(name):
        m = re.search("^" + name + r" = (\[.*\])$", s0, re.M)
        return eval(m.group(1), {}) if m else None   # a literal list of strings

    return {
        "hash": (n_list("sc_builtin_hash_schemes"), s0_list("HASH_SCHEMES")),
        "password_hash": (n_list("sc_builtin_password_schemes"), s0_list("PASSWORD_SCHEMES")),
    }, nt


def check_tables(root, failures):
    t, nt = tables(root)
    for kind, (c, s0) in t.items():
        if not c or c != s0:
            failures.append(f"{kind} scheme tables differ: Seachest {c}, stage 0 {s0}")
    for kind, (c, _s0) in t.items():
        states = [e.partition(":")[0] for e in c or []]
        if not states or states[0] != "current" or "current" in states[1:] \
                or any(st not in ("current", "deprecated", "removed") for st in states):
            failures.append(f"{kind} scheme table must have exactly one current entry, first: {c}")
    for entry in t["hash"][0] or []:
        st, _, alg = entry.partition(":")
        if alg not in HASH_ALGS:
            failures.append(f"hash scheme {alg!r} names an algorithm the runtimes do not compute")
    for entry in t["password_hash"][0] or []:
        # Only salted, slow schemes: pbkdf2-sha256 at the floor or above, for every entry
        # that still verifies. An unsalted or fast hash (a hash-table entry such as sha256)
        # can never be a password scheme, in any state.
        st, _, e = entry.partition(":")
        m = re.fullmatch(r"pbkdf2-sha256\$([1-9][0-9]*)", e)
        if not m or (st != "removed" and int(m.group(1)) < FLOOR) or e.split("$")[0] in HASH_ALGS:
            failures.append(f"password scheme {e!r} is malformed, unsalted or weaker than {FLOOR} iterations")
    # The salt: 16 bytes, from a DRBG seeded from the OS for each record, never from the
    # caller; keys compared in constant time.
    for n in ["const int SC_BUILTIN_SALT_BYTES = 16;", "List<int> salt = sc_builtin_salt();",
              "string seachest_builtin_hash_password(string pw) {",
              "ScDrbg d = sc_seed_drbg(e, sc_noise_samples(1024),", "bool ok = sc_ct_equal(got, want);"]:
        if n not in nt:
            failures.append(f"Seachest builtins: salt or comparison invariant text missing: {n!r}")
    return nt


def build(root, capstanc, cc, work, tag, entries, nt, native):
    """crypto.cap built against a copy of Seachest whose password table is entries."""
    d = os.path.join(work, tag)
    sd = os.path.join(d, "lib", "seachest")
    os.makedirs(sd, exist_ok=True)
    for name in os.listdir(os.path.join(root, "lib/seachest")):
        if name.endswith(".cap"):
            with open(os.path.join(root, "lib/seachest", name)) as src, open(os.path.join(sd, name), "w") as f:
                f.write(src.read())
    table = ("List<string> sc_builtin_password_schemes() {\n    List<string> t = new List<string>();\n"
             + "".join(f'    t.push("{st}:pbkdf2-sha256${e}");\n' for st, e in entries) + "    return t;")
    with open(os.path.join(sd, "builtins.cap"), "w") as f:
        f.write(nt.replace(S_TABLE, table))
    builtins = os.path.join(sd, "api.cap")   # the compiler takes builtins.cap from beside it
    prog = os.path.join(root, "tests/native/crypto.cap")
    out = {}
    r = run([capstanc, "build", "-o", os.path.join(d, "crypto.c"), builtins, prog])
    if r.returncode == 0:
        r = run([cc, "-O2", "-std=gnu11", "-w", "-I", os.path.join(root, "runtime"), os.path.join(d, "crypto.c"), "-o", os.path.join(d, "crypto_c")])
    if r.returncode != 0:
        raise RuntimeError(f"{tag}: C build failed: {(r.stdout + r.stderr)[:400]}")
    out["C"] = os.path.join(d, "crypto_c")
    if native:
        r = run([capstanc, "native", "-o", os.path.join(d, "crypto_n"), "--rt", os.path.join(root, "lib/native/rt.cap"), builtins, prog])
        if r.returncode != 0:
            raise RuntimeError(f"{tag}: native build failed: {(r.stdout + r.stderr)[:400]}")
        os.chmod(os.path.join(d, "crypto_n"), 0o700)
        out["native"] = os.path.join(d, "crypto_n")
    return out


def call(exe, *args):
    r = run([exe, *args])
    return r.stdout.strip() if r.returncode == 0 else f"status {r.returncode}: {r.stderr.strip()[:200]}"


def forged(pw, cost, text_cost=None):
    """A record whose key is correctly derived from pw at this cost."""
    dk = hashlib.pbkdf2_hmac("sha256", pw.encode(), SALT, cost).hex()
    return f"cap1$pbkdf2-sha256${text_cost or cost}${SALT.hex()}${dk}"


def main():
    root, capstanc, cc, work = sys.argv[1:5]
    native = "--native" in sys.argv[5:]
    os.makedirs(work, exist_ok=True)
    failures = []
    nt = check_tables(root, failures)
    if nt.count(S_TABLE) != 1:
        failures.append("Seachest password table not found in the expected form")
    if failures:
        print("\n".join(failures))
        return 1

    v = {tag: build(root, capstanc, cc, work, tag, entries, nt, native)
         for tag, entries in (("v1", [("current", 1000)]),
                              ("v2", [("current", 2000), ("deprecated", 1000)]),
                              ("v3", [("current", 2000), ("removed", 1000)]),
                              ("bad", [("deprecated", 1000)]))}
    pw = "correct horse"

    def expect(what, got, want):
        if got != want:
            failures.append(f"{what}: got {got!r}, want {want!r}")

    for be in v["v1"]:
        r1 = call(v["v1"][be], "make", pw)
        expect(f"{be} V1 record", r1.startswith("cap1$pbkdf2-sha256$1000$") and len(r1) == 5 + 18 + 98, True)
        r2 = call(v["v2"][be], "make", pw)
        expect(f"{be} V2 record", r2.startswith("cap1$pbkdf2-sha256$2000$") and len(r2) == 5 + 18 + 98, True)
        for be2 in v["v1"]:   # records move between backends
            expect(f"{be}->{be2} V1 verifies its own record", call(v["v1"][be2], "verify", pw, r1), "true false")
            expect(f"{be}->{be2} V2 accepts the V1 record, needs rehash", call(v["v2"][be2], "verify", pw, r1), "true true")
            expect(f"{be}->{be2} V2 wrong password", call(v["v2"][be2], "verify", "Correct horse", r1), "false true")
            expect(f"{be}->{be2} V2 verifies its own record", call(v["v2"][be2], "verify", pw, r2), "true false")
            expect(f"{be}->{be2} V3 rejects the V1 record (scheme removed)", call(v["v3"][be2], "verify", pw, r1), "false true")
            expect(f"{be}->{be2} V3 verifies the V2 record", call(v["v3"][be2], "verify", pw, r2), "true false")
            expect(f"{be}->{be2} V1 rejects a cost not in its table", call(v["v1"][be2], "verify", pw, r2), "false true")
        # Correct keys at costs the V2 table does not list: weaker, between, stronger.
        for cost in (1, 999, 1500, 4000):
            expect(f"{be} V2 rejects a correct key at cost {cost}", call(v["v2"][be], "verify", pw, forged(pw, cost)), "false true")
        expect(f"{be} V2 accepts the same forgery at a deprecated cost, needing rehash", call(v["v2"][be], "verify", pw, forged(pw, 1000)), "true true")
        expect(f"{be} V3 rejects the same forgery at a removed cost", call(v["v3"][be], "verify", pw, forged(pw, 1000)), "false true")
        expect(f"{be} a table whose first entry is not current stops the program",
               call(v["bad"][be], "make", pw).startswith("status 101"), True)
        expect(f"{be} V2 rejects a non-canonical cost", call(v["v2"][be], "verify", pw, forged(pw, 2000, "02000")), "false true")
        expect(f"{be} V2 rejects upper-case hex", call(v["v2"][be], "verify", pw, forged(pw, 2000).upper().replace("CAP1$PBKDF2-SHA256$", "cap1$pbkdf2-sha256$")), "false true")
        # Salt: two records of one password differ; missing, short or long salts never verify.
        r2b = call(v["v2"][be], "make", pw)
        expect(f"{be} two hashes of one password differ (fresh salt)", r2b != r2 and r2b[:24] == r2[:24] and r2b[24:56] != r2[24:56], True)
        # Each with its key correctly derived from that salt, so only the salt is wrong.
        head = "cap1$pbkdf2-sha256$2000$"

        def keyed(salt):
            return hashlib.pbkdf2_hmac("sha256", pw.encode(), salt, 2000).hex()
        for name, rec in (("empty salt", head + "$" + keyed(b"")),
                          ("no salt field", head + keyed(b"")),
                          ("15-byte salt", head + SALT[:15].hex() + "$" + keyed(SALT[:15])),
                          ("17-byte salt", head + (SALT + b"\0").hex() + "$" + keyed(SALT + b"\0"))):
            expect(f"{be} V2 rejects a record with {name}", call(v["v2"][be], "verify", pw, rec), "false true")
        expect(f"{be} V2 rejects an unknown algorithm", call(v["v2"][be], "verify", pw, forged(pw, 2000).replace("pbkdf2-sha256", "pbkdf2-sha1")), "false true")

    if failures:
        print("\n".join(failures))
        return 1
    print(f"scheme tables identical in Seachest and stage 0, one current entry, floor {FLOOR}; upgrade V1->V2 (deprecated)->V3 (removed), fresh 16-byte salts (missing, short, long rejected) and "
          f"downgrade/cost forgeries checked in {' and '.join(v['v1'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
