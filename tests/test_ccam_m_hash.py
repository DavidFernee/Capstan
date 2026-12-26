#!/usr/bin/env python3
"""hash() and the password builtins in the CCAM v0.2-M lowering (migration plan, after step 2.12).

They are functions of Seachest, Capstan's cryptographic library, which the compiler adds to a program
that calls one. The driver (tools/ccam_m_eval.cap) adds the same files, so what runs is Seachest's own
source, lowered: no digest is the evaluator's. Each program is compared with a build of it, and a digest
with hashlib's too.

1. hash() of texts of every length around SHA-256's blocks, hash_verify() of records that are right, wrong
   and malformed, needs_rehash() and verify_password() of records that are refused without the work, the
   last three given a Secret, and a password that is too long, which stops the program with Seachest's own message.
2. tools/ccam-fragment-pins.txt pins each module of Seachest's that such a program holds, and each list
   type and function they use, with the digest that the lowering gives now, for two programs that differ in
   what else they do.
3. Negative controls: a lowering that takes one of Seachest's effects for another, and one whose function
   for a Secret forgets what the pin was made with, are refused, as the module is then not the pinned one.
4. With CCAM_M_HASH_ALL=1: hash_password() and verify_password() in full. Each does the work 600,000 times,
   which takes the evaluator most of an hour, so CI leaves them out; the self-tests of PBKDF2, HMAC and
   SHA-256 that Seachest runs first are the same code.

Run: python3 -I tests/test_ccam_m_hash.py (after make; it needs build/capstanc, build/ccam_pins.cap and
build/ccam_modules.cap).
"""
import concurrent.futures
import hashlib
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("ccam_m_strings", os.path.join(ROOT, "tests", "test_ccam_m_strings.py"))
S = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S)
PINS = os.path.join(ROOT, "tools", "ccam-fragment-pins.txt")

ABC = "cap1$sha256$" + hashlib.sha256(b"abc").hexdigest()
RECORD = "cap1$pbkdf2-sha256$600000$" + "0" * 32 + "$" + "1" * 64
LENGTHS = [0, 1, 3, 54, 55, 56, 57, 63, 64, 65, 111, 119, 120, 128, 200, 1000]

# name -> program, variables of its environment
PROGRAMS = {
    "lengths": ("""string of(int n) {
    List<string> l = new List<string>();
    for (int i = 0; i < n; i += 1) { l.push(char_str(97 + i %% 26)); }
    return join(l, "");
}
int main() {
    List<int> n = new List<int>();
    %s
    for (int i = 0; i < n.len(); i += 1) { println(hash(of(n[i]))); }
    return 0;
}
""" % " ".join("n.push(%d);" % n for n in LENGTHS), []),
    "verify": ("""int main() {
    List<string> l = new List<string>();
    l.push("%s"); l.push(hash("abd")); l.push(""); l.push("cap1$sha256$"); l.push("%s0"); l.push("%s");
    l.push("cap1$md5$900150983cd24fb0d6963f7d28e17f72"); l.push(hash("abc"));
    for (int i = 0; i < l.len(); i += 1) { println(to_text(hash_verify("abc", l[i]))); }
    return 0;
}
""" % (ABC, ABC, ABC.upper()), []),
    "refused records": ("""int main() {
    List<string> l = new List<string>();
    l.push(""); l.push("%s"); l.push("%s"); l.push("%s"); l.push("%s");
    for (int i = 0; i < l.len(); i += 1) {
        println(to_text(needs_rehash(l[i])));
        if (i != 1) { println(to_text(verify_password("abc", l[i]))); }
    }
    return 0;
}
""" % (RECORD, RECORD.replace("600000", "1"), RECORD[:-1] + "g", RECORD + "1"), []),
    "secrets": ("""int main() {
    if (let s = secret_env("KEY", 300)) {
        println(to_text(hash_verify(s, "%s")));
        println(to_text(hash_verify(s, hash("x"))));
        println(to_text(verify_password(s, "cap1$")));
    }
    return 0;
}
""" % ABC, ["KEY=abc"]),
    "a long password": ("""int main() {
    string s = "";
    for (int i = 0; i < 257; i += 1) { s += "a"; }
    println(to_text(verify_password(s, "%s")));
    println(to_text(hash_password(s).len()));
    return 0;
}
""" % RECORD, []),
}

FULL = """int main() {
    string h = hash_password("correct horse");
    println(to_text(h.len()));
    println(to_text(needs_rehash(h)));
    println(to_text(verify_password("correct horse", h)));
    println(to_text(verify_password("correct house", h)));
    return 0;
}
"""

MUTANTS = [
    ("one of Seachest's effects taken for another", 'if (name == "seachest_process_flags") { return "module_flags"; }',
     'if (name == "seachest_process_flags") { return "module_steps"; }'),
    ("no function for a Secret password to verify", 'names.push("hash_password"); names.push("verify_password");\n    for',
     'names.push("hash_password");\n    for'),
]


def fail(msg):
    print("FAIL " + msg)
    sys.exit(1)


def compare(driver, path, env=()):
    """'' if the driver's run ends as the build's does, with Seachest's files named as CCAM names them; and the output."""
    ms, mo, _ = S.run_driver(driver, path, env=env)
    bs, bo, be = S.run_build(path, env=env)
    be = be.replace("<seachest>/lib/seachest/", "seachest:")
    line = S.outcome_line(mo)
    if line == "@@ccam trap module_stopped" and ms == bs == 101 and be and mo == bo + "\n" + be + line + "\n":
        return "", bo
    return S.compare((ms, mo, ""), (bs, bo, be)), bo


def modules(driver, path):
    r = subprocess.run(S.LAUNCH + [driver, "--describe", path], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True, check=False, timeout=600)
    return dict(x.split()[1:] for x in r.stdout.splitlines() if x.startswith("@@ccam-module "))


def main():
    top = tempfile.mkdtemp(prefix="ccam-m-hash-")
    S.BIN_DIR[0] = top
    try:
        paths = {}
        for name, (text, _) in PROGRAMS.items():
            paths[name] = os.path.join(top, name.replace(" ", "-") + ".cap")
            with open(paths[name], "w", encoding="utf-8") as f:
                f.write(text)
        text = open(S.LOWER, encoding="utf-8").read()
        lowerings = [("m", S.LOWER)]
        for k, (name, old, new) in enumerate(MUTANTS):
            if text.count(old) != 1:
                fail("negative control '%s': its text is not in the lowering exactly once" % name)
            vdir = os.path.join(top, "mutant%d" % k, "verification")
            shutil.copytree(os.path.join(ROOT, "verification"), vdir)
            with open(os.path.join(vdir, "ccam_lowering_m.cap"), "w", encoding="utf-8") as f:
                f.write(text.replace(old, new))
            lowerings.append(("mutant%d" % k, os.path.join(vdir, "ccam_lowering_m.cap")))
        with concurrent.futures.ThreadPoolExecutor(max_workers=min(4, os.cpu_count() or 1)) as ex:
            built = list(ex.map(lambda x: S.build_driver(os.path.join(top, x[0] + "-driver"), x[1]), lowerings))
            for (name, _), problem in zip(lowerings, built):
                if problem:
                    fail("building the %s driver: %s" % (name, problem))
            driver = os.path.join(top, "m-driver")
            ends = dict(zip(PROGRAMS, ex.map(lambda n: compare(driver, paths[n], PROGRAMS[n][1]), PROGRAMS)))
        for name, (difference, _) in ends.items():
            if difference:
                fail("%s: %s" % (name, difference))
        want = "".join("cap1$sha256$%s\n" % hashlib.sha256(bytes(97 + i % 26 for i in range(n))).hexdigest() for n in LENGTHS)
        if ends["lengths"][1] != want:
            fail("hash() is not SHA-256: %r" % ends["lengths"][1])
        if ends["verify"][1].split() != ["true"] + ["false"] * 6 + ["true"]:
            fail("hash_verify(): %r" % ends["verify"][1])
        print("pass  v0.2-M hash() and the password builtins: %d programs end as their builds do, and hash() is hashlib's SHA-256 "
              "at %d lengths" % (len(PROGRAMS), len(LENGTHS)))

        pins = dict(x.split() for x in open(PINS, encoding="utf-8") if x.strip() and not x.startswith("#"))
        ours = {m: d for m, d in pins.items() if m.startswith(("seachest:", "core:list/"))}
        for name in ("lengths", "secrets"):
            held = modules(driver, paths[name])
            wrong = sorted(m for m in ours if held.get(m) != ours[m]) + sorted(m for m in held if m.startswith("seachest:") and m not in ours)
            if wrong:
                fail("%s: the pins of %s are not what the lowering gives; review the change to each module, then put the digests "
                     "that `ccam_m_eval --describe` prints in tools/ccam-fragment-pins.txt" % (name, ", ".join(wrong)))
        print("pass  v0.2-M Seachest's modules: %d pinned digests are what the lowering gives, whatever else the program does" % len(ours))

        for k, (name, _, _) in enumerate(MUTANTS):
            ms, mo, _ = S.run_driver(os.path.join(top, "mutant%d-driver" % k), paths["lengths"])
            if ms != 3 or "validation: module_pin_mismatch" not in mo:
                fail("negative control '%s' was not refused: %r" % (name, mo[-300:]))
        print("pass  v0.2-M hash() negative controls: %d wrong lowerings of Seachest are refused" % len(MUTANTS))

        if os.environ.get("CCAM_M_HASH_ALL") == "1":
            path = os.path.join(top, "full.cap")
            with open(path, "w", encoding="utf-8") as f:
                f.write(FULL)
            r = subprocess.run(S.LAUNCH + [driver, path], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, text=True, check=False)
            if S.plain(r.stdout) != "123\nfalse\ntrue\nfalse\n\n@@ccam exit 0\n":
                fail("hash_password() in full: %r" % r.stdout)
            print("pass  v0.2-M hash_password() and verify_password() in full")
    finally:
        shutil.rmtree(top, ignore_errors=True)


if __name__ == "__main__":
    main()
