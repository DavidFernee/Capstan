#!/usr/bin/env python3
"""Hash and password scheme tables (docs/SPEC.md, "Hash and password schemes").

usage: password_schemes.py ROOT CAPSTANC CC WORKDIR [--native]

1. The production tables are identical in runtime/capstan_rt.h, lib/native/rt.cap and
   bootstrap/capstan0.py; every password entry costs at least the floor below and
   every hash entry names an algorithm the runtimes compute. Verification still
   compares keys with the constant-time primitive.
2. Language-version upgrade, simulated by rewriting the password table in copies of
   the runtimes (small costs, so the test is quick):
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
C_TABLE = 'static const char *const cap_password_schemes[] = { "current:pbkdf2-sha256$600000" };'
N_TABLE = '    t.push("current:pbkdf2-sha256$600000");\n    return t;'
SALT = bytes(range(16))


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=600, **kw)


def tables(root):
    rt = open(os.path.join(root, "runtime/capstan_rt.h")).read()
    nt = open(os.path.join(root, "lib/native/rt.cap")).read()
    s0 = open(os.path.join(root, "bootstrap/capstan0.py")).read()

    def c_list(name):
        m = re.search(r"static const char \*const " + name + r"\[\] = \{([^}]*)\};", rt)
        return re.findall(r'"([^"]*)"', m.group(1)) if m else None

    def n_list(name):
        m = re.search(r"List<string> " + name + r"\(\) \{(.*?)\n\}", nt, re.S)
        return re.findall(r't\.push\("([^"]*)"\);', m.group(1)) if m else None

    def s0_list(name):
        m = re.search("^" + name + r" = (\[.*\])$", s0, re.M)
        return eval(m.group(1), {}) if m else None   # a literal list of strings

    return {
        "hash": (c_list("cap_hash_schemes"), n_list("rt_hash_schemes"), s0_list("HASH_SCHEMES")),
        "password_hash": (c_list("cap_password_schemes"), n_list("rt_password_schemes"), s0_list("PASSWORD_SCHEMES")),
    }, rt, nt


def check_tables(root, failures):
    t, rt, nt = tables(root)
    for kind, (c, n, s0) in t.items():
        if not c or c != n or c != s0:
            failures.append(f"{kind} scheme tables differ: C {c}, native {n}, stage 0 {s0}")
    for kind, (c, _n, _s0) in t.items():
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
    # The salt: 16 bytes, fresh from the OS for each record, never from the caller.
    for what, text, needles in (
            ("C", rt, ["#define CAP_PASSWORD_SALT_BYTES 16", 'fopen("/dev/urandom", "rb")',
                       "fread(salt, 1, CAP_PASSWORD_SALT_BYTES, r) != CAP_PASSWORD_SALT_BYTES",
                       "static CapStr *cap_hash_password(CapStr *pw) {"]),
            ("native", nt, ["const int RT_PASSWORD_SALT_BYTES = 16;",
                            "List<int> salt = rt_c_bytes_of(rt_random16());",
                            "string rt_hash_password(string pw) {"])):
        for n in needles:
            if n not in text:
                failures.append(f"{what} runtime: salt invariant text missing: {n!r}")
    if "cap_ct_eq((const char *)got, 32, (const char *)want, 32)" not in rt:
        failures.append("C verify_password no longer compares keys with cap_ct_eq")
    if "for (int j = 0; j < 32; j += 1) { d = d | (got[j] ^ rec[17 + j]); }" not in nt:
        failures.append("native verify_password no longer compares keys without early exit")
    return rt, nt


def build(root, capstanc, cc, work, tag, entries, rt, nt, native):
    """crypto.cap built against runtimes whose password table is entries."""
    d = os.path.join(work, tag)
    os.makedirs(d, exist_ok=True)
    c_rt = rt.replace(C_TABLE, "static const char *const cap_password_schemes[] = { "
                      + ", ".join(f'"{st}:pbkdf2-sha256${e}"' for st, e in entries) + " };")
    n_rt = nt.replace(N_TABLE, "".join(f'    t.push("{st}:pbkdf2-sha256${e}");\n' for st, e in entries) + "    return t;")
    with open(os.path.join(d, "capstan_rt.h"), "w") as f:
        f.write(c_rt)
    with open(os.path.join(root, "runtime/capstan_gc.h")) as src, open(os.path.join(d, "capstan_gc.h"), "w") as f:
        f.write(src.read())
    with open(os.path.join(d, "rt.cap"), "w") as f:
        f.write(n_rt)
    prog = os.path.join(root, "tests/native/crypto.cap")
    out = {}
    r = run([capstanc, "build", "-o", os.path.join(d, "crypto.c"), prog])
    if r.returncode == 0:
        r = run([cc, "-O2", "-std=gnu11", "-w", "-I", d, os.path.join(d, "crypto.c"), "-o", os.path.join(d, "crypto_c")])
    if r.returncode != 0:
        raise RuntimeError(f"{tag}: C build failed: {(r.stdout + r.stderr)[:400]}")
    out["C"] = os.path.join(d, "crypto_c")
    if native:
        r = run([capstanc, "native", "-o", os.path.join(d, "crypto_n"), "--rt", os.path.join(d, "rt.cap"), prog])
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
    rt, nt = check_tables(root, failures)
    for name, text in (("C", rt), ("native", nt)):
        if text.count(C_TABLE if name == "C" else N_TABLE) != 1:
            failures.append(f"{name} password table not found in the expected form")
    if failures:
        print("\n".join(failures))
        return 1

    v = {tag: build(root, capstanc, cc, work, tag, entries, rt, nt, native)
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
    print(f"scheme tables identical in three runtimes, one current entry, floor {FLOOR}; upgrade V1->V2 (deprecated)->V3 (removed), fresh 16-byte salts (missing, short, long rejected) and "
          f"downgrade/cost forgeries checked in {' and '.join(v['v1'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
