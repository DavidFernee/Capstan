#!/usr/bin/env python3
"""The compiler's privileged modules, pinned by content (option A; docs/proposals/CSOURCE-V0.2.md,
section 11, and section 12 for how it is built).

    privileged_table.py OUT --compiler FILE... [--file-bytes FILE...] [--json-text FILE...]
                            [--seachest-compiler FILE...] [--seachest-tests FILE...]
                            [--net-receive FILE...] [--dependencies FILE...]

Writes OUT, a Capstan module that the build compiles into the compiler (the Makefile's SRC), with
two functions:

    privileged_length(n)       whether some pinned module is n bytes long (a cheap first test)
    privileged_pinned(digest)  the privileges pinned for a module whose text has this SHA-256
                               (lower-case hex), or 0

The lists come from the Makefile and nowhere else:

  --compiler    the compiler's own modules (SRC without this table, which cannot hold its own
                digest): every privilege, CSource included (PRIV_ALL);
  --file-bytes  the other modules section 5.5 of SINK-TYPES-PATHS-V0.1 lists for file_bytes()
                (PRIV_FILE_BYTES only);
  --json-text   the module it lists for json_text() (PRIV_JSON_TEXT only);
  --seachest-compiler  the compiler modules that call Seachest's internals in a build that
                passes --seachest-tests (PRIV_SEACHEST_INTERNAL only);
  --seachest-tests     Seachest's own tests: its internals, test services, clock and jitter
                controls in a build that passes --seachest-tests (PRIV_SEACHEST_TESTS only);
  --seachest-test-services  tests that need only Seachest's test services (its known-answer-test
                handle), not its internals, in a build that passes --seachest-tests
                (PRIV_SEACHEST_TEST_SERVICES only; the test table only);
  --net-receive        the network library and its tests: tcp_receive() and udp_receive()
                (PRIV_NET_RECEIVE only);
  --dependencies       the modules the --file-bytes and --json-text modules use: pinned so that
                those keep their privilege under the closure rule, with no privilege of their own
                (PRIV_DEPENDENCY);
  --test-modules       the fixed test modules of the compiler's own tests, for the test table only
                (option B, CSOURCE-V0.2 section 12): every option-A privilege (PRIV_ALL), gated:
                held only in a test build that passes --privileged-tests (the byte above the
                privileges a text always has; compiler/privileged_pin.cap, privileged_gated);
  --net-receive-tests  the network client tests, for the test table only: the raw receive
                (PRIV_NET_RECEIVE), gated in the same way.

With --ccam-out CCAM_OUT (and optionally --ccam-fragment-pins PINS, --ccam-program-pin FILE and
--ccam-test-toolchain, for the test table only), the same run also writes
CCAM_OUT, the CCAM v0.2-M validator's module pins (amendment 1, G2-4c; CCAM-V02-VALIDATOR.md
section 2b), so that the validator and the compiler read one source of truth:

    ccam_privileged_path(name)  whether name is the path of a module in any list above (a CCAM
                                module of that name is reserved: it must be pinned)
    ccam_fragment_pin(module)   the SHA-256 (lower-case hex) of the canonical CCAM fragment pinned
                                for that module, or "" (PINS: "module digest" lines; the lowering
                                of step 2.1 will produce it; until then there are none)
    ccam_program_pin()          the SHA-256 of the one CCAM document this validator pins whole
                                (amendment 1, G2-15; FILE holds it), or "" without FILE
    ccam_test_toolchain()       true only in the test toolchain's table
    ccam_seachest_test_module(name)  whether name is a module pinned as Seachest's tests or as a
                                user of its test services; only in the test toolchain's table

A module is privileged by its text, never by its path: the paths below are comments. The same
text pinned under two lists gets the union of their privileges. The output is deterministic
(rows sorted by digest), so the bootstrap's fixpoint holds.
"""
import hashlib
import os
import sys

PRIV_CSOURCE, PRIV_FILE_BYTES, PRIV_JSON_TEXT = 1, 2, 4
PRIV_ALL = PRIV_CSOURCE | PRIV_FILE_BYTES | PRIV_JSON_TEXT
PRIV_SEACHEST_INTERNAL, PRIV_SEACHEST_TESTS = 8, 16     # compiler/checker.cap, seachest_internals_granted
PRIV_NET_RECEIVE, PRIV_DEPENDENCY = 32, 64           # raw network receive; a pinned dependency, no privilege
PRIV_SEACHEST_TEST_SERVICES = 128                    # Seachest's test services alone, not its internals
GROUPS = {"--compiler": PRIV_ALL, "--file-bytes": PRIV_FILE_BYTES, "--json-text": PRIV_JSON_TEXT,
          "--seachest-compiler": PRIV_SEACHEST_INTERNAL, "--seachest-tests": PRIV_SEACHEST_TESTS,
          "--net-receive": PRIV_NET_RECEIVE, "--dependencies": PRIV_DEPENDENCY,
          "--seachest-test-services": PRIV_SEACHEST_TEST_SERVICES,
          "--test-modules": PRIV_ALL << 8, "--net-receive-tests": PRIV_NET_RECEIVE << 8}


# The repository root: CCAM module names are paths relative to it, however the tool was called.
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def ccam_module(path):
    return os.path.relpath(os.path.abspath(path), ROOT).replace(os.sep, "/")


def program_pin(pin_file):
    """The digest of the one program the CCAM validator pins whole, or "" (the usual validator pins none)."""
    if not pin_file:
        return ""
    digest = open(pin_file, encoding="utf-8").read().strip()
    if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
        sys.exit("privileged_table.py: bad CCAM program pin in " + pin_file)
    return digest


def ccam_text(paths, pins_file, test_toolchain=False, seachest_tests=(), pin_file=None):
    pins = {}
    if pins_file:
        for raw in open(pins_file, encoding="utf-8"):
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            module, digest = line.split()
            if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest) or module in pins:
                sys.exit("privileged_table.py: bad CCAM fragment pin: " + line)
            pins[module] = digest
    lines = [
        "// Generated by tools/privileged_table.py in the same run, from the same lists, as",
        "// build/privileged_table.cap; do not edit, and do not commit. The CCAM v0.2-M validator's",
        "// module pins (amendment 1, G2-4c; docs/architecture/CCAM-V02-VALIDATOR.md section 2b).",
        "",
        "// Whether name is the path of a module the compiler pins: a CCAM module of that name is",
        "// reserved, and valid only if its fragment is pinned.",
        "export bool ccam_privileged_path(string name) {",
    ]
    for path in sorted({ccam_module(p) for p in paths}):
        lines.append('    if (name == "%s") { return true; }' % path)
    lines += ["    return false;", "}", "",
              "// The SHA-256 of the canonical CCAM fragment pinned for module, or \"\" if none is.",
              "export string ccam_fragment_pin(string module) {"]
    for module in sorted(pins):
        lines.append('    if (module == "%s") { return "%s"; }' % (module, pins[module]))
    lines += ['    return "";', "}", "",
              "// The digest of the program this validator pins whole (amendment 1, G2-15): the compiler's own, lowered",
              "// from the sources it was built from, or \"\" in a validator that pins none.",
              "export string ccam_program_pin() { return \"%s\"; }" % program_pin(pin_file), "",
              "// Whether this validator is built for the test toolchain (option B, #1085): only then are",
              "// test functions admitted (review of #1132, B3).",
              "export bool ccam_test_toolchain() { return %s; }" % ("true" if test_toolchain else "false"), "",
              "// Second re-review of the CCAM stack: the modules pinned as Seachest's tests or as users of",
              "// its test services (--seachest-tests, --seachest-test-services), which alone may call",
              "// Seachest's test services, and only in the test toolchain's table; none in production, as",
              "// the source admits them only in a build that passes --seachest-tests.",
              "export bool ccam_seachest_test_module(string name) {"]
    if test_toolchain:
        for path in sorted({ccam_module(p) for p in seachest_tests}):
            lines.append('    if (name == "%s") { return true; }' % path)
    lines += ["    return false;", "}", ""]
    return "\n".join(lines)


def write(out, text):
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    if not os.path.exists(out) or open(out).read() != text:
        with open(out, "w") as f:
            f.write(text)


def main(argv):
    ccam_out, ccam_pins, ccam_pin, ccam_test = None, None, None, False
    rest = []
    i = 0
    while i < len(argv):
        if argv[i] == "--ccam-test-toolchain":
            ccam_test = True
            i += 1
            continue
        if argv[i] in ("--ccam-out", "--ccam-fragment-pins", "--ccam-program-pin") and i + 1 < len(argv):
            if argv[i] == "--ccam-out":
                ccam_out = argv[i + 1]
            elif argv[i] == "--ccam-program-pin":
                ccam_pin = argv[i + 1]
            else:
                ccam_pins = argv[i + 1]
            i += 2
            continue
        rest.append(argv[i])
        i += 1
    argv = rest
    if len(argv) < 3 or argv[1] not in GROUPS:
        sys.exit("usage: privileged_table.py OUT --compiler FILE... [--file-bytes FILE...] [--json-text FILE...] "
                 "[--seachest-compiler FILE...] [--seachest-tests FILE...] [--net-receive FILE...] [--dependencies FILE...] "
                 "[--net-receive-tests FILE...] [--test-modules FILE...]")
    out = argv[0]
    rows = {}        # digest -> [privileges, length, names]
    paths = []
    seachest_tests = []
    group = None
    for arg in argv[1:]:
        if arg in GROUPS:
            group = GROUPS[arg]
            continue
        if os.path.abspath(arg) == os.path.abspath(out):
            sys.exit("privileged_table.py: the table cannot pin itself (" + arg + ")")
        data = open(arg, "rb").read()
        digest = hashlib.sha256(data).hexdigest()
        row = rows.setdefault(digest, [0, len(data), []])
        row[0] |= group
        row[2].append(arg)
        paths.append(arg)
        if group in (PRIV_SEACHEST_TESTS, PRIV_SEACHEST_TEST_SERVICES):
            seachest_tests.append(arg)
    if not any(r[0] & PRIV_CSOURCE for r in rows.values()):
        sys.exit("privileged_table.py: no --compiler modules")
    lengths = sorted({r[1] for r in rows.values()})
    lines = [
        "// Generated by tools/privileged_table.py from the Makefile's lists; do not edit, and do not",
        "// commit: every build writes it again from the sources it builds (docs/proposals/CSOURCE-V0.2.md,",
        "// sections 11 and 12). A module is privileged when its text is one of these, wherever it is.",
        "",
        "// Whether a pinned module is n bytes long: only a file of one of these lengths is hashed.",
        "export bool privileged_length(int n) {",
    ]
    # One statement per length, not one `||` chain: the test table has hundreds of lengths, and a
    # chain that long is an expression as deep as it is long (the C backend bounds the brackets
    # it generates for a chain, but a table of statements does not depend on that).
    lines += ["    if (n == %d) { return true; }" % n for n in lengths]
    lines += [
        "    return false;",
        "}",
        "",
        "// The privileges (compiler/privileged_pin.cap, PRIV_*) pinned for a module whose text has the",
        "// SHA-256 digest, in lower-case hex; 0 for any other text.",
        "export int privileged_pinned(string digest) {",
    ]
    for digest in sorted(rows):
        privileges, _length, names = rows[digest]
        lines.append('    if (digest == "%s") { return %d; }   // %s' % (digest, privileges, ", ".join(sorted(names))))
    lines += ["    return 0;", "}", ""]
    write(out, "\n".join(lines))
    if ccam_out:
        write(ccam_out, ccam_text(paths, ccam_pins, ccam_test, seachest_tests, ccam_pin))


if __name__ == "__main__":
    main(sys.argv[1:])
