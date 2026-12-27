#!/usr/bin/env python3
"""Option A: the compiler's privileged modules are identified by content, never by path.

    privileged_modules.py ROOT PRODUCTION_COMPILER... --test TEST_COMPILER...

docs/proposals/CSOURCE-V0.2.md sections 11 and 12. Each compiler given (the C-built one, and the
native one where it exists; production and test, option B) must:

  1. refuse CSource, the C writers, json_text() and file_bytes() in a program's own file at
     proj/compiler/evil.cap (review rv22 B1: a path under a directory named compiler/ used to pass);
  2. accept the compiler's own sources copied to another directory, unchanged: their text is
     pinned, wherever they are;
  3. refuse the same copy with one byte of compiler/codegen.cap changed;
  4. (test compilers) refuse --privileged-tests together with --release;
  5. (test compilers) under --privileged-tests, grant the privileges to the files named on the
     command line and not to a file they import;
  6. (production compilers) refuse --privileged-tests and --seachest-tests in every mode: the
     production toolchain grants no test authority (option B).

It also checks the build's table (build/privileged_table.cap): it pins every module of the
Makefile's PRIV_COMPILER with every privilege, does not pin itself, and PRIV_COMPILER is exactly
the Makefile's SRC without the table.
"""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile

PRIV_ALL = 7
PRIV_SEACHEST_INTERNAL, PRIV_SEACHEST_TESTS = 8, 16
PRIV_NET_RECEIVE, PRIV_DEPENDENCY = 32, 64
PRIV_SEACHEST_TEST_SERVICES = 128
# The Aldis tests, their helper and the secret handles' own tests, which need Seachest's
# known-answer-test handle or secrets of chosen bytes (test services).
SEACHEST_SERVICE_TESTS = ["tests/aldis/p4_agree.cap", "tests/aldis/p4_handshake.cap", "tests/aldis/p4_kat.cap",
                   "tests/aldis/p5_kat.cap", "tests/aldis/p5_ratchet.cap", "tests/aldis/p8_call.cap", "tests/aldis/p8_kat.cap",
                   "tests/aldis/secrets_help.cap", "tests/seachest/secrets/secrets.cap"]


def fail(msg):
    print("privileged modules: " + msg)
    sys.exit(1)


def make_list(root, name):
    text = open(os.path.join(root, "Makefile")).read().replace("\\\n", " ")
    m = re.search(r"^%s\s*=\s*(.*)$" % re.escape(name), text, re.M)
    if not m:
        fail("the Makefile defines no " + name)
    return m.group(1).split()


def run(argv, cwd=None):
    p = subprocess.run(argv, capture_output=True, cwd=cwd, timeout=600)
    return p.returncode, p.stdout.decode("latin-1") + p.stderr.decode("latin-1")


EVIL = r'''int main() {
    CSource c = "int " + c_ident("cv_x_", "y") + ";\n";
    if (arg_write_c(1, c) != 0) { return 1; }
    if (let d = host_start_directory("write,create")) {
        if (dir_write_json(d, "x.json", json_text("{}")) != 0) { return 1; }
        if (dir_write_bin(d, "x.bin", file_bytes("<script>")) != 0) { return 1; }
    }
    return 0;
}
'''

NAMED = r'''import "helper.cap";
int main() {
    CSource c = "int " + c_ident("cv_x_", "y") + ";\n";
    if (arg_write_c(1, c) != 0) { return 1; }
    return helper();
}
'''

HELPER = r'''export int helper() {
    CSource c = c_digits(1);
    return 0;
}
'''


def table_rows(root, table):
    text = open(os.path.join(root, table)).read()
    return dict((d, int(p)) for d, p in re.findall(r'digest == "([0-9a-f]{64})"\) \{ return (\d+); \}', text))


def digest_of(root, f):
    return hashlib.sha256(open(os.path.join(root, f), "rb").read()).hexdigest()


def check_table(root):
    """The production table (PRIV_TABLE) and the test table (PRIV_TABLE_TEST, option B) pin exactly
    the Makefile's lists; only the test table pins Seachest's tests."""
    src = make_list(root, "SRC")
    table = make_list(root, "PRIV_TABLE")
    test_table = make_list(root, "PRIV_TABLE_TEST")
    if len(table) != 1 or table[0] not in src:
        fail("PRIV_TABLE is not one file of SRC")
    if len(test_table) != 1 or test_table[0] in src:
        fail("PRIV_TABLE_TEST is not one file outside SRC")
    compiler = make_list(root, "PRIV_COMPILER")
    if compiler != [f for f in src if f != table[0]]:
        fail("PRIV_COMPILER is not SRC without the table: %s" % sorted(set(compiler) ^ set(src)))
    if "compiler/authority_production.cap" not in src or "compiler/authority_test.cap" in src:
        fail("the production compiler (SRC) must be built with authority_production.cap and never authority_test.cap")
    compiler_test = make_list(root, "PRIV_COMPILER_TEST")
    if compiler_test != ["compiler/authority_test.cap"]:
        fail("PRIV_COMPILER_TEST must be compiler/authority_test.cap alone: %s" % compiler_test)
    sc_compiler = make_list(root, "PRIV_SEACHEST_COMPILER")
    sc_tests = make_list(root, "PRIV_SEACHEST_TESTS")
    if not set(sc_compiler) <= set(compiler):
        fail("PRIV_SEACHEST_COMPILER names a file that is not the compiler's: %s" % sorted(set(sc_compiler) - set(compiler)))
    if not sc_tests or any(not f.startswith("tests/seachest/") for f in sc_tests):
        fail("PRIV_SEACHEST_TESTS must name Seachest's own tests and only them: %s" % sc_tests)
    # The tests granted Seachest's test services alone: exactly SEACHEST_SERVICE_TESTS.
    sc_services = make_list(root, "PRIV_SEACHEST_TEST_SERVICES")
    if sorted(sc_services) != SEACHEST_SERVICE_TESTS:
        fail("PRIV_SEACHEST_TEST_SERVICES must be exactly %s: %s" % (SEACHEST_SERVICE_TESTS, sc_services))
    seachest_roles = PRIV_SEACHEST_INTERNAL | PRIV_SEACHEST_TESTS | PRIV_SEACHEST_TEST_SERVICES
    want = {}
    for f in compiler + compiler_test:
        want[digest_of(root, f)] = (f, PRIV_ALL | (PRIV_SEACHEST_INTERNAL if f in sc_compiler else 0))
    for group, bit in (("PRIV_FILE_BYTES", 2), ("PRIV_JSON_TEXT", 4)):
        for f in make_list(root, group):
            digest = digest_of(root, f)
            if digest in want:
                want[digest] = (want[digest][0], want[digest][1] | bit)
            else:
                want[digest] = (f, bit)
    for group, bit in (("PRIV_NET_RECEIVE", PRIV_NET_RECEIVE), ("PRIV_DEPENDENCIES", PRIV_DEPENDENCY)):
        for f in make_list(root, group):
            digest = digest_of(root, f)
            if digest in want:
                fail("%s is in %s and another list" % (f, group))
            want[digest] = (f, bit)
    want_test = dict(want)
    for f in sc_tests:
        digest = digest_of(root, f)
        if digest in want:
            fail("%s has the text of a module of another list" % f)
        want_test[digest] = (f, PRIV_SEACHEST_TESTS)
    for f in sc_services:
        digest = digest_of(root, f)
        if digest in want_test:
            fail("%s has the text of a module of another list" % f)
        want_test[digest] = (f, PRIV_SEACHEST_TEST_SERVICES)
    # What the Aldis known-answer tests run besides Seachest: dependencies with no privilege, in
    # the test table only, so that those tests keep their Seachest test role (closure rule).
    for f in make_list(root, "PRIV_SEACHEST_TEST_DEPENDENCIES"):
        if not (f.startswith("lib/aldis/") or f.startswith("tests/aldis/")):
            fail("PRIV_SEACHEST_TEST_DEPENDENCIES names %s, which is not Aldis's" % f)
        digest = digest_of(root, f)
        if digest in want_test:
            fail("%s has the text of a module of another list" % f)
        want_test[digest] = (f, PRIV_DEPENDENCY)
    # The network client tests (option B): a gated row of the test table only, PRIV_NET_RECEIVE in
    # the byte the test compiler reads only under --privileged-tests (privileged_gated).
    for f in make_list(root, "PRIV_NET_RECEIVE_TESTS"):
        if not f.startswith("tests/net/"):
            fail("PRIV_NET_RECEIVE_TESTS names %s, which is not a network test" % f)
        digest = digest_of(root, f)
        if digest in want_test:
            fail("%s has the text of a module of another list" % f)
        want_test[digest] = (f, PRIV_NET_RECEIVE << 8)
    # The fixed test modules (option B): exactly the programs whose `// flags:` line holds
    # --privileged-tests and the verification tests tests/run.sh builds with capstan-test
    # --privileged-tests, less those another list pins; in the test table only.
    listed = [l.strip() for l in open(os.path.join(root, "tests", "privileged-test-modules.txt")) if l.strip() and not l.startswith("#")]
    flagged = set()
    for dirpath, _dirs, names in os.walk(root):
        if "/.git" in dirpath or "/build" in dirpath:
            continue
        for n in names:
            if n.endswith(".cap"):
                f = os.path.relpath(os.path.join(dirpath, n), root)
                head = open(os.path.join(root, f), encoding="latin-1").read(4096)
                if re.search(r"^// flags:.*--privileged-tests", head, re.M):
                    flagged.add(f)
    runsh = open(os.path.join(root, "tests", "run.sh")).read()
    for cmd in re.findall(r'capstan-test" test --privileged-tests ([^>]*)', runsh):
        flagged |= set(re.findall(r'\$ROOT/([A-Za-z0-9_/.-]+\.cap)', cmd))
    others = set(f for (f, _p) in want.values())
    if sorted(flagged - others) != sorted(listed):
        fail("tests/privileged-test-modules.txt is not the fixed test modules: missing %s, extra %s"
             % (sorted(flagged - others - set(listed)), sorted(set(listed) - (flagged - others))))
    for f in listed:
        digest = digest_of(root, f)
        if digest not in want_test:
            want_test[digest] = (f, PRIV_ALL << 8)   # gated: only under --privileged-tests
    rows = 0
    for which, path, wanted in (("production", table[0], want), ("test", test_table[0], want_test)):
        pinned = table_rows(root, path)
        rows = max(rows, len(pinned))
        for digest, (f, privileges) in wanted.items():
            if pinned.get(digest) != privileges:
                fail("the %s table does not pin %s with exactly privileges %d (rebuild with make)" % (which, f, privileges))
        for digest, privileges in pinned.items():
            if digest not in wanted:
                fail("the %s table pins a text in none of its lists (%s, %d)" % (which, digest, privileges))
            if privileges & seachest_roles and wanted[digest][1] & seachest_roles != privileges & seachest_roles:
                fail("the %s table gives a Seachest role to %s that its list does not" % (which, wanted[digest][0]))
        if digest_of(root, path) in pinned:
            fail("the %s table pins itself" % which)
    # Option B: the production table pins no Seachest test, so no production build has its role.
    if any(p & (PRIV_SEACHEST_TESTS | PRIV_SEACHEST_TEST_SERVICES) for p in table_rows(root, table[0]).values()):
        fail("the production table pins a text with Seachest's test role or its test services")
    if any(p >> 8 for p in table_rows(root, table[0]).values()):
        fail("the production table has a gated row (a test-only privilege)")
    # No production list names a test file (review of #1074 and #1085: a test pinned in the
    # production table is one `export` away from a back door).
    for group in ("PRIV_COMPILER", "PRIV_FILE_BYTES", "PRIV_JSON_TEXT", "PRIV_DEPENDENCIES", "PRIV_NET_RECEIVE", "PRIV_SEACHEST_COMPILER"):
        for f in make_list(root, group):
            if f.startswith("tests/"):
                fail("%s, a production list, names the test file %s" % (group, f))
    return src, table[0], rows


def check_compiler(root, capstanc, src, work):
    name = os.path.basename(capstanc)
    # 1. A program's own file under a directory named compiler/.
    evil = os.path.join(work, "proj", "compiler", "evil.cap")
    os.makedirs(os.path.dirname(evil), exist_ok=True)
    open(evil, "w").write(EVIL)
    code, out = run([capstanc, "check", evil])
    want = ["error[CWE-94]: C source (CSource) is a privilege of the compiler's privileged modules",
            "error[CWE-434]: json_text(), the encoder of the format it makes, is a privilege",
            "error[CWE-434]: file_bytes(), the encoder of the format it makes, is a privilege"]
    if code != 1 or not all(w in out for w in want):
        fail("%s: proj/compiler/evil.cap was not refused for each privilege (exit %d): %s" % (name, code, out[:600]))
    # 2. The compiler's own sources, unchanged, in another directory (named compiler/: a path
    # grants nothing either way). The compiler's Seachest role needs no option.
    copy = os.path.join(work, "elsewhere", "compiler")
    os.makedirs(copy, exist_ok=True)
    files = []
    for f in src:
        dst = os.path.join(copy, os.path.basename(f))
        shutil.copyfile(os.path.join(root, f), dst)
        files.append(dst)
    code, out = run([capstanc, "check"] + files)
    if code != 0 or "privilege" in out:
        fail("%s: an unchanged copy of the compiler's sources is not privileged by its content (exit %d): %s" % (name, code, out[:600]))
    # 3. One byte changed in the code generator.
    codegen = os.path.join(copy, "codegen.cap")
    open(codegen, "a").write(" ")
    code, out = run([capstanc, "check"] + files)
    if code != 1 or not re.search(r"codegen\.cap:\d+:\d+: error\[CWE-94\]: C source .* is a privilege of the compiler's privileged modules", out):
        fail("%s: a copy of compiler/codegen.cap with one byte changed was not refused (exit %d): %s" % (name, code, out[:600]))



def check_net_tests(root, capstanc, work, test):
    """A verbatim copy of each network client test: refused the raw receive by a production
    compiler, and by the test compiler without --privileged-tests; granted with it (option B)."""
    name = os.path.basename(capstanc)
    libs = [os.path.join(root, f) for f in ("lib/shroud/host_errors.cap", "lib/net/net_errors.cap")]
    for f in make_list(root, "PRIV_NET_RECEIVE_TESTS"):
        copy = os.path.join(work, "net-" + os.path.basename(f))
        shutil.copyfile(os.path.join(root, f), copy)
        extra = ["--net-ipv4"] if "4" in os.path.basename(f) else []
        if "aldis" in f:                       # the messenger's phone needs the messenger
            extra += [os.path.join(root, m) for m in ["lib/seachest/api.cap"] + make_list(root, "PRIV_SEACHEST_TEST_DEPENDENCIES")]
        code, out = run([capstanc, "check"] + extra + libs + [copy], work)
        if code != 1 or not re.search(r"error\[CWE-20\]: (?:(tcp|udp)_receive|net_bytes)\(\) gives raw network bytes", out):
            fail("%s: %s got the raw receive without --privileged-tests (exit %d): %s" % (name, f, code, out[:400]))
        if test:
            code, out = run([capstanc, "check", "--privileged-tests"] + extra + libs + [copy], work)
            if code != 0:
                fail("%s: --privileged-tests did not grant %s its raw receive (exit %d): %s" % (name, f, code, out[:400]))


def check_gated_modules(root, capstanc, work):
    """The test table's fixed test modules count only under --privileged-tests (review of #1085)."""
    name = os.path.basename(capstanc)
    module = os.path.join(root, "tests", "accept", "csource.cap")
    code, out = run([capstanc, "check", module], work)
    if code != 1 or "error[CWE-94]" not in out:
        fail("%s: a fixed test module was privileged without --privileged-tests (exit %d): %s" % (name, code, out[:300]))
    code, out = run([capstanc, "check", "--privileged-tests", module], work)
    if code != 0:
        fail("%s: --privileged-tests did not grant a fixed test module (exit %d): %s" % (name, code, out[:300]))


def check_production_refuses(capstanc, work):
    """Option B: the production compiler has no test option at all."""
    name = os.path.basename(capstanc)
    prog = os.path.join(work, "plain.cap")
    open(prog, "w").write("int main() { return 0; }\n")
    for option in ("--privileged-tests", "--seachest-tests"):
        for mode in (["check"], ["build", "-o", os.path.join(work, "plain.c")]):
            for release in ([], ["--release"]):
                code, out = run([capstanc] + mode[:1] + release + [option] + mode[1:] + [prog])
                if code != 2 or option + " exists only in the test toolchain" not in out:
                    fail("%s: the production compiler accepted %s (exit %d): %s" % (name, option, code, out[:300]))


def check_production_test_handles(root, capstanc, work):
    """A production program cannot open Seachest's test handles: the known-answer-test handle
    (whose DRBG it would seed, making every key, nonce and IV its own choice) and the failure-test
    handle, in check, build and test, with --release or without (CWE-489)."""
    name = os.path.basename(capstanc)
    api = os.path.join(root, "lib", "seachest", "api.cap")
    for fn, call in (("seachest_open_known_answer_test", "seachest_open_known_answer_test(new List<int>(), new List<int>())"),
                     ("seachest_open_for_failure_test", "seachest_open_for_failure_test(0)")):
        prog = os.path.join(work, fn + ".cap")
        open(prog, "w").write("int main() { SeachestModule m = %s; println(seachest_status(m).name); return 0; }\n" % call)
        for mode in (["check"], ["build", "-o", os.path.join(work, "t.c")], ["test", "-o", os.path.join(work, "t.c")]):
            for release in ([], ["--release"]):
                code, out = run([capstanc] + mode[:1] + release + mode[1:] + [api, prog])
                if code != 1 or "error[CWE-489]: %s() is for Seachest's own tests" % fn not in out:
                    fail("%s: a production program reached %s (%s %s, exit %d): %s" % (name, fn, mode[0], " ".join(release), code, out[:400]))


def check_test_options(root, capstanc, work):
    """The test compiler's --privileged-tests (option B: only there)."""
    name = os.path.basename(capstanc)
    evil = os.path.join(work, "proj", "compiler", "evil.cap")
    os.makedirs(os.path.dirname(evil), exist_ok=True)
    open(evil, "w").write(EVIL)
    # 4. The test flag is refused in a release build.
    code, out = run([capstanc, "check", "--privileged-tests", "--release", evil])
    if code != 2 or "--privileged-tests is for the compiler's own tests and cannot be used with --release" not in out:
        fail("%s: --privileged-tests with --release was not refused (exit %d): %s" % (name, code, out[:300]))
    # 5. The test flag grants the named file its privileges, and not the file it imports.
    named = os.path.join(work, "named")
    os.makedirs(named, exist_ok=True)
    open(os.path.join(named, "main.cap"), "w").write(NAMED)
    open(os.path.join(named, "helper.cap"), "w").write(HELPER)
    code, out = run([capstanc, "check", "--privileged-tests", os.path.join(named, "main.cap")])
    bad = re.findall(r"^(\S+?\.cap):\d+:\d+: error\[CWE-94\]", out, re.M)
    if code != 1 or [os.path.basename(b) for b in bad] != ["helper.cap"]:
        fail("%s: --privileged-tests did not grant exactly the named file (exit %d): %s" % (name, code, out[:600]))
    code, out = run([capstanc, "check", "--privileged-tests", os.path.join(named, "main.cap"), os.path.join(named, "helper.cap")])
    if code != 0:
        fail("%s: --privileged-tests did not grant a file named on the command line (exit %d): %s" % (name, code, out[:600]))



def check_seachest_tests(root, capstanc, work):
    """The test flag enables reviewed bytes, not a directory or an imported caller."""
    name = os.path.basename(capstanc)
    proj = os.path.join(work, "seachest-pin")
    os.makedirs(proj)
    real = os.path.join(root, "tests", "seachest", "timer", "timer.cap")
    original = open(real, "rb").read()
    # A comment-only, exactly one-byte replacement; the clock calls remain identical.
    if not original.startswith(b"// spec: builtins.crypto"):
        fail("timer fixture changed: review the one-byte mutation")
    changed = original.replace(b"// spec:", b"// Spec:", 1)
    if len(changed) != len(original) or sum(a != b for a, b in zip(original, changed)) != 1:
        fail("timer fixture mutation is not exactly one byte")
    for directory in ("tests/seachest", "compiler", "ordinary"):
        folder = os.path.join(proj, directory)
        os.makedirs(folder)
        forged = os.path.join(folder, "evil.cap")
        open(forged, "w").write(
            "int main() { return seachest_clock_ns() & 1; }\n")
        for given in (forged, os.path.relpath(forged, proj)):
            code, out = run([capstanc, "check", "--seachest-tests", given], proj)
            if code != 1 or "error[CWE-284]: seachest_clock_ns() is internal to Seachest" not in out:
                fail("%s: forged test %s not refused (exit %d): %s" % (name, given, code, out[:600]))
        # A genuine test is privileged by its bytes, even in an ordinary directory.
        genuine = os.path.join(folder, "timer.cap")
        open(genuine, "wb").write(original)
        for given in (genuine, os.path.relpath(genuine, proj)):
            code, out = run([capstanc, "check", "--seachest-tests", given], proj)
            if code != 0:
                fail("%s: unchanged test %s not accepted (exit %d): %s" % (name, given, code, out[:600]))
            code, out = run([capstanc, "check", given], proj)
            if code != 1 or "error[CWE-284]: seachest_clock_ns() is internal to Seachest" not in out:
                fail("%s: genuine test %s without the flag not refused (exit %d): %s" % (name, given, code, out[:600]))
        open(genuine, "wb").write(changed)
        for given in (genuine, os.path.relpath(genuine, proj)):
            code, out = run([capstanc, "check", "--seachest-tests", given], proj)
            if code != 1 or "error[CWE-284]: seachest_clock_ns() is internal to Seachest" not in out:
                fail("%s: one-byte-modified real test %s not refused (exit %d): %s" % (name, given, code, out[:600]))
    # The general internal-call gate and the two test-specific builtins must agree.
    evil = os.path.join(proj, "tests", "seachest", "evil.cap")
    open(evil, "w").write(
        "int main() { return sc_sha256(new List<int>()).len() + seachest_jitter_steps(0); }\n")
    sha = os.path.join(root, "lib", "seachest", "sha256.cap")
    code, out = run([capstanc, "check", "--seachest-tests", sha, evil], proj)
    if (code != 1
            or not re.search(r"error\[CWE-284\]: [^\n]*sc_sha256[^\n]* is internal to Seachest", out)
            or "error[CWE-284]: seachest_jitter_steps() is internal to Seachest" not in out):
        fail("%s: forged internal call/jitter probe not refused (exit %d): %s" % (name, code, out[:800]))
    open(evil, "w").write(
        "int main() { SeachestModule m = seachest_open_for_failure_test(0); return 0; }\n")
    api = os.path.join(root, "lib", "seachest", "api.cap")
    code, out = run([capstanc, "check", "--seachest-tests", api, evil], proj)
    if code != 1 or "error[CWE-489]: seachest_open_for_failure_test() is for Seachest's own tests" not in out:
        fail("%s: forged failure-test service not refused (exit %d): %s" % (name, code, out[:800]))
    # The known-answer-test handle is a test service too (its DRBG is seeded from the caller's
    # bytes): refused to an unpinned file with --seachest-tests, and with --privileged-tests.
    kat = os.path.join(proj, "tests", "seachest", "kat.cap")
    open(kat, "w").write(
        "int main() { SeachestModule m = seachest_open_known_answer_test(new List<int>(), new List<int>()); return 0; }\n")
    for extra in ([], ["--privileged-tests"]):
        code, out = run([capstanc, "check", "--seachest-tests"] + extra + [api, kat], proj)
        if code != 1 or "error[CWE-489]: seachest_open_known_answer_test() is for Seachest's own tests" not in out:
            fail("%s: forged known-answer-test handle not refused %s(exit %d): %s" % (name, " ".join(extra), code, out[:800]))
    # --privileged-tests is no Seachest test authority: not the failure-test service, not the clock.
    code, out = run([capstanc, "check", "--seachest-tests", "--privileged-tests", evil, api], proj)
    if code != 1 or "error[CWE-489]: seachest_open_for_failure_test() is for Seachest's own tests" not in out:
        fail("%s: --privileged-tests granted the failure-test service (exit %d): %s" % (name, code, out[:800]))
    clock = os.path.join(proj, "ordinary", "clock.cap")
    open(clock, "w").write("int main() { return seachest_clock_ns() & 1; }\n")
    code, out = run([capstanc, "check", "--seachest-tests", "--privileged-tests", clock], proj)
    if code != 1 or "error[CWE-284]: seachest_clock_ns() is internal to Seachest" not in out:
        fail("%s: --privileged-tests granted the clock (exit %d): %s" % (name, code, out[:800]))
    # seachest_darwin() selects the entropy credited per sample (2 bits on macOS, 3 elsewhere):
    # a forged test anywhere, with or without either test flag, is refused, and so is the
    # genuine platform test outside a --seachest-tests build.
    darwin_msg = "error[CWE-284]: seachest_darwin() is internal to Seachest"
    for directory in ("tests/seachest", "compiler", "ordinary"):
        forged = os.path.join(proj, directory, "darwin.cap")
        open(forged, "w").write("int main() { return seachest_darwin(); }\n")
        for flags in ([], ["--seachest-tests"], ["--seachest-tests", "--privileged-tests"]):
            code, out = run([capstanc, "check"] + flags + [forged], proj)
            if code != 1 or darwin_msg not in out:
                fail("%s: forged seachest_darwin() call in %s with %s not refused (exit %d): %s" % (name, directory, flags, code, out[:600]))
    platform_test = os.path.join(root, "tests", "seachest", "jitter", "platform.cap")
    code, out = run([capstanc, "check", api, platform_test], proj)
    if code != 1 or darwin_msg not in out:
        fail("%s: the platform test without --seachest-tests not refused (exit %d): %s" % (name, code, out[:600]))
    code, out = run([capstanc, "check", "--seachest-tests", api, platform_test], proj)
    if code != 0:
        fail("%s: the pinned platform test with --seachest-tests not accepted (exit %d): %s" % (name, code, out[:600]))
    # A release build is never a test build.
    genuine = os.path.join(proj, "ordinary", "timer.cap")
    open(genuine, "wb").write(original)
    for cmd in (["build", "-o", os.path.join(proj, "t.c")], ["test", "-o", os.path.join(proj, "t.c")]):
        code, out = run([capstanc] + cmd[:1] + ["--release", "--seachest-tests"] + cmd[1:] + [genuine], proj)
        if code != 2 or "--seachest-tests" not in out or os.path.exists(os.path.join(proj, "t.c")):
            fail("%s: %s --seachest-tests with --release not refused (exit %d): %s" % (name, cmd[0], code, out[:600]))


USER_PIXMAP = r'''export struct Pixmap { int width; int height; List<int> pixels; }
int main() { return 0; }
'''

NET_RECEIVE = r'''int main() {
    if (let clock = host_clock()) {
        if (let auth = host_tcp(net_address("[::1]:8080"), 65536, 1, "loopback")) {
            TcpStream s = tcp_connect(auth, net_deadline_after(clock, 1000));
            if (let _got = tcp_receive(s, 4096, net_deadline_after(clock, 1000))) { return 1; }
        }
    }
    return 0;
}
'''


def check_closure(root, capstanc, src, table, work):
    """A pinned module keeps its privilege only while everything it runs is pinned too (rv37)."""
    name = os.path.basename(capstanc)
    proj = os.path.join(work, "closure")
    os.makedirs(proj)
    # 1. An unchanged copy of tools/native_driver.cap, built as bin/capstan builds it, beside the
    #    program's own CCAM backend: here verification/ copied with ccam_native_x64.cap (which
    #    declares ccam_x64_emit_linux_elf and CCAMNativeResult) changed. rv37 B1.
    ver = os.path.join(proj, "verification")
    shutil.copytree(os.path.join(root, "verification"), ver, ignore=shutil.ignore_patterns("artifacts", "lean", "*.py", "*.json"))
    driver = os.path.join(ver, "native_driver.cap")
    shutil.copy(os.path.join(root, "tools", "native_driver.cap"), driver)
    front = [os.path.join(root, f) for f in ("compiler/ast.cap", "compiler/lexer.cap", "compiler/parser.cap", "compiler/checker.cap",
                                             "compiler/seachest_embed.cap", "lib/seachest/sha256.cap", "compiler/seachest_pin.cap",
                                             "compiler/privileged_pin.cap", table)]
    backend = [os.path.join(ver, f) for f in ("ccam_core.cap", "ccam_calls.cap", "ccam_lowering.cap", "ccam_native_x64.cap", "ccam_direct_elf.cap",
                                              "ccam_binding.cap")]
    code, out = run([capstanc, "check"] + front + backend + [driver], proj)
    if code != 0:
        fail("%s: the unchanged native driver and its backend, copied elsewhere, lost a privilege (exit %d): %s" % (name, code, out[:900]))
    x64 = os.path.join(ver, "ccam_native_x64.cap")
    text = open(x64).read()
    marker = "export CCAMNativeResult ccam_x64_emit_linux_elf("
    if marker not in text:
        fail("verification/ccam_native_x64.cap no longer declares ccam_x64_emit_linux_elf: review this test")
    open(x64, "w").write(text.replace(marker, "// the program's own backend\n" + marker, 1))
    code, out = run([capstanc, "check"] + front + backend + [driver], proj)
    if (code != 1 or not re.search(r"native_driver\.cap:\d+:\d+: error\[CWE-434\]: file_bytes\(\)", out)
            or "ccam_native_x64.cap, whose text is not pinned" not in out):
        fail("%s: a native_driver.cap copy beside a changed CCAM backend kept file_bytes() (exit %d): %s" % (name, code, out[:900]))
    # 2. An unchanged copy of Shroud's PNG encoder beside the program's own Pixmap.
    png = os.path.join(proj, "png.cap")
    shutil.copy(os.path.join(root, "lib", "shroud", "png.cap"), png)
    pix = os.path.join(proj, "pixmap.cap")
    open(pix, "w").write(USER_PIXMAP)
    code, out = run([capstanc, "check", png, pix], proj)
    if code != 1 or "error[CWE-434]: file_bytes()" not in out or "uses 'Pixmap' of" not in out:
        fail("%s: a png.cap copy beside a program's own Pixmap kept file_bytes() (exit %d): %s" % (name, code, out[:900]))
    # 3. The pinned compiler modules beside a changed (so unpinned) compiler/ranges.cap.
    tree = os.path.join(proj, "tree")
    sources = []
    for f in src:
        if f == table:
            sources.append(os.path.join(root, f))
            continue
        dest = os.path.join(tree, f)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        data = open(os.path.join(root, f), "rb").read()
        if f == "compiler/ranges.cap":
            data = data + b"// changed\n"
        open(dest, "wb").write(data)
        sources.append(dest)
    code, out = run([capstanc, "check"] + sources, proj)
    if code != 1 or "error[CWE-94]" not in out or "ranges.cap, whose text is not pinned" not in out:
        fail("%s: the compiler beside a changed ranges.cap kept its C source privilege (exit %d): %s" % (name, code, out[:900]))
    # ... and unchanged, in another directory, the same files keep it.
    unchanged = os.path.join(tree, "compiler", "ranges.cap")
    shutil.copy(os.path.join(root, "compiler", "ranges.cap"), unchanged)
    code, out = run([capstanc, "check"] + sources, proj)
    if code != 0:
        fail("%s: the unchanged compiler, copied elsewhere, lost a privilege (exit %d): %s" % (name, code, out[:900]))
    # 4. (rv37 B2) The raw network receive is the network library's by content, not by a lib/net/ path.
    fake = os.path.join(proj, "lib", "net", "x.cap")
    os.makedirs(os.path.dirname(fake))
    open(fake, "w").write(NET_RECEIVE)
    for given in (fake, os.path.relpath(fake, proj)):
        code, out = run([capstanc, "check", given], proj)
        if code != 1 or "error[CWE-20]: tcp_receive() gives raw network bytes" not in out:
            fail("%s: %s reached tcp_receive() by its path (exit %d): %s" % (name, given, code, out[:600]))


def main():
    # privileged_modules.py ROOT PRODUCTION_COMPILER... --test TEST_COMPILER...
    if len(sys.argv) < 3 or "--test" not in sys.argv:
        sys.exit(__doc__)
    root = os.path.abspath(sys.argv[1])
    at = sys.argv.index("--test")
    production, test = sys.argv[2:at], sys.argv[at + 1:]
    if not production or not test:
        sys.exit(__doc__)
    src, table, rows = check_table(root)
    for capstanc in production + test:
        with tempfile.TemporaryDirectory() as work:
            check_compiler(root, os.path.abspath(capstanc), src, work)
            check_closure(root, os.path.abspath(capstanc), src, table, work)
    for capstanc in production:
        with tempfile.TemporaryDirectory() as work:
            check_production_refuses(os.path.abspath(capstanc), work)
            check_production_test_handles(root, os.path.abspath(capstanc), work)
            check_net_tests(root, os.path.abspath(capstanc), work, False)
    for capstanc in test:
        with tempfile.TemporaryDirectory() as work:
            check_net_tests(root, os.path.abspath(capstanc), work, True)
            check_gated_modules(root, os.path.abspath(capstanc), work)
            check_test_options(root, os.path.abspath(capstanc), work)
            check_seachest_tests(root, os.path.abspath(capstanc), work)
    print("privileged modules: %d pinned texts; %d production and %d test compiler(s) refuse proj/compiler/evil.cap and "
          "a one-byte change to codegen.cap, accept the unchanged sources anywhere; a pinned module loses its privilege "
          "beside an unpinned module it uses (driver, PNG encoder, compiler); lib/net/x.cap gets no raw receive by its path; "
          "the production compilers refuse --privileged-tests and --seachest-tests (option B) and Seachest's test handles (CWE-489); the test compilers refuse "
          "them with --release, grant --privileged-tests to named files only, and give Seachest test authority only to "
          "unchanged pinned bytes with the flag" % (rows, len(production), len(test)))


if __name__ == "__main__":
    main()
