#!/usr/bin/env python3
"""Option B (docs/proposals/CSOURCE-V0.2.md section 12): the production toolchain grants no test
authority, in any mode; the test toolchain does, for the compiler's own tests.

    production_authority.py ROOT

Production (negative):
  - the CLI as `capstan` refuses --privileged-tests and --seachest-tests (exit 2), with and
    without --release, for check, build and test;
  - the production language server (build/capstan-lsp) refuses initializationOptions
    {"privilegedTests": true}: it says so (window/logMessage) and a CSource program it opens is
    refused for the privilege (CWE-94) as without the option;
  - the released compiler's generated C (build/stage2.c, build/stage3.c, the reproducible release
    artefacts) is built from compiler/authority_production.cap and names no file of the test
    toolchain (compiler/authority_test.cap, build/privileged_table_test.cap).
Test (positive):
  - `capstan-test` accepts --privileged-tests, and the program builds and runs;
  - the test language server grants privilegedTests: the same program has no diagnostic.
"""
import os
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
ROOT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tests", "lsp"))
import sessions  # noqa: E402  (the LSP test client)

# Every Capstan program is linked as it ships, by tools/capstan-cc (static-pie against musl on
# Linux, the hardened runtime on macOS): one linked any other way refuses to run. CC, if set,
# names the C compiler under it.
# CAPSTAN_TEST_LINK (tests/coverage.py) names a linker that itself goes through tools/capstan-cc.
CAPSTAN_LINK = os.environ.get("CAPSTAN_TEST_LINK") or os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tools", "capstan-cc")

PROGRAM = r'''int main() {
    CSource c = "int " + c_ident("cv_x_", "y") + ";\n";
    List<CSource> parts = new List<CSource>();
    parts.push(c);
    return parts.len() - 1;
}
'''

failures = []


def fail(msg):
    failures.append(msg)


def run(argv, cwd=None):
    p = subprocess.run(argv, capture_output=True, text=True, cwd=cwd, timeout=600)
    return p.returncode, p.stdout + p.stderr


def lsp_diagnostics(exe, path, options):
    s, _ = sessions.session(exe, options)
    uri = sessions.uri_of(path)
    s.notify("textDocument/didOpen", {"textDocument": {"uri": uri, "languageId": "capstan", "version": 1,
                                                       "text": open(path).read()}})
    logs = []
    m, seen = s.recv_until(lambda m: m.get("method") == "textDocument/publishDiagnostics" and m["params"]["uri"] == uri)
    for x in seen:
        if x.get("method") == "window/logMessage":
            logs.append(x["params"]["message"])
    sessions.finish(s, "production authority")
    return m["params"]["diagnostics"], logs


def main():
    capstan, capstan_test = os.path.join(ROOT, "bin", "capstan"), os.path.join(ROOT, "bin", "capstan-test")
    with tempfile.TemporaryDirectory() as work:
        prog = os.path.join(work, "csource.cap")
        open(prog, "w").write(PROGRAM)
        for option in ("--privileged-tests", "--seachest-tests"):
            for cmd in (["check"], ["build", "-o", os.path.join(work, "p")], ["test"]):
                for release in ([], ["--release"]):
                    code, out = run([capstan] + cmd + release + [option, prog])
                    if code != 2 or "exists only in the test toolchain" not in out:
                        fail("capstan %s %s %s: not refused (exit %d): %s" % (cmd[0], " ".join(release), option, code, out[:300]))
        code, out = run([capstan_test, "run", "--privileged-tests", prog])
        if code != 0:
            fail("capstan-test run --privileged-tests: exit %d: %s" % (code, out[:300]))
        code, out = run([capstan, "run", prog])
        if code == 0 or "CWE-94" not in out:
            fail("capstan run of a CSource program was not refused (exit %d)" % code)
        lsp, lsp_test = os.path.join(ROOT, "build", "capstan-lsp"), os.path.join(ROOT, "build", "capstan-lsp-test")
        diags, logs = lsp_diagnostics(lsp, prog, {"privilegedTests": True})
        if not any("CWE-94" == d.get("code") or "CWE-94" in d.get("message", "") for d in diags):
            fail("the production language server granted privilegedTests: %r" % diags[:2])
        if not any("privilegedTests exists only in the test language server" in l for l in logs):
            fail("the production language server did not say it refuses privilegedTests: %r" % logs)
        diags, _ = lsp_diagnostics(lsp_test, prog, {"privilegedTests": True})
        if any(d.get("severity") == 1 for d in diags):
            fail("the test language server did not grant privilegedTests: %r" % diags[:2])
    # The production compiler itself, not only through bin/capstan.
    with tempfile.TemporaryDirectory() as work:
        prog = os.path.join(work, "plain.cap")
        open(prog, "w").write("int main() { return 0; }\n")
        capstanc = os.path.join(ROOT, "build", "capstanc")
        for option in ("--privileged-tests", "--seachest-tests"):
            for cmd in (["check"], ["build", "-o", os.path.join(work, "p.c")], ["test", "-o", os.path.join(work, "p.c")]):
                for release in ([], ["--release"]):
                    code, out = run([capstanc] + cmd[:1] + release + [option] + cmd[1:] + [prog])
                    if code != 2 or "exists only in the test toolchain" not in out:
                        fail("build/capstanc %s %s %s: not refused (exit %d): %s" % (cmd[0], " ".join(release), option, code, out[:300]))
        # The native drivers, built as bin/capstan builds them, called directly.
        common = ["compiler/ast.cap", "compiler/lexer.cap", "compiler/parser.cap", "compiler/checker.cap",
                  "compiler/seachest_embed.cap", "lib/seachest/sha256.cap", "compiler/seachest_pin.cap",
                  "compiler/privileged_pin.cap", "build/privileged_table.cap"]
        drivers = {
            "native_driver": common + ["verification/ccam_core.cap", "verification/ccam_calls.cap", "verification/ccam_lowering.cap",
                                       "verification/ccam_native_x64.cap", "verification/ccam_direct_elf.cap", "verification/ccam_binding.cap",
                                       "tools/native_driver.cap"],
            "native_aggregate_driver": common + ["verification/ccam_aggregate_native_checked_entry.cap", "tools/native_aggregate_driver.cap"],
        }
        cc = CAPSTAN_LINK
        for name, srcs in drivers.items():
            c, exe = os.path.join(work, name + ".c"), os.path.join(work, name)
            code, out = run([capstanc, "build", "-o", c] + [os.path.join(ROOT, f) for f in srcs])
            if code != 0:
                fail("%s did not build with the production compiler (exit %d): %s" % (name, code, out[:300]))
                continue
            code, out = run([cc, "-O1", "-std=gnu11", "-w", "-I" + os.path.join(ROOT, "runtime"), c, "-o", exe])
            if code != 0:
                fail("%s: the C compiler failed: %s" % (name, out[:300]))
                continue
            for option in ("--privileged-tests", "--seachest-tests"):
                code, out = run([exe, "--root", work, "-o", os.path.join(work, "out.s"), option, "plain.cap"], cwd=work)
                if code != 2 or "exists only in the test toolchain" not in out:
                    fail("%s %s: not refused (exit %d): %s" % (name, option, code, out[:300]))
    for f in ("build/stage2.c", "build/stage3.c"):
        text = open(os.path.join(ROOT, f), encoding="latin-1").read()
        if "authority_test.cap" in text or "privileged_table_test.cap" in text or "authority_production.cap" not in text:
            fail("%s is not built from the production authority module alone" % f)
    failures.extend(sessions.failures)
    if failures:
        for f in failures:
            print("FAIL " + f)
        sys.exit(1)
    print("production authority: build/capstanc and the native drivers, called directly, and capstan refuse --privileged-tests and --seachest-tests in check, build and test, with "
          "and without --release; the production language server refuses privilegedTests; stage2.c and stage3.c are "
          "built from the production authority module alone; capstan-test and the test language server grant them (option B)")


if __name__ == "__main__":
    main()
