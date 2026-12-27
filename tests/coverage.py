#!/usr/bin/env python3
"""Line coverage of the compiler, the formatter and the runtime.

    coverage.py [--check]

Builds instrumented copies (gcc --coverage), runs the suite's workloads through
them and reads the results back with gcov. The generated C carries #line
directives, so coverage is reported against the Capstan source lines themselves.

  compiler   build/stage3.c, run on every test program, every example, its own sources,
             the native backend (test programs, tools and itself), the import-graph
             budgets, the CWE atlas and short differential and mutation fuzzing campaigns;
             plus the interval property tests' driver, which runs the range analysis
  formatter  build/fmt.c, run on the formatter tests and the repository's sources
  runtime    runtime/*.h, through the runtime unit tests, every program that runs, the
             library checkers (shroud, seachest, keel) and the native CLI's workspace loading

Writes docs/COVERAGE.md (per-file totals and the lines no test reaches). With
--check, fails if any file falls below its floor in tests/coverage_floors.txt.
"""
import glob, importlib.util, json, math, os, platform, re, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Decision 18: a program reaches the directories its command line names only through bin/capstan-launch.
LAUNCH = [sys.executable, "-I", "-S", os.path.join(ROOT, "bin", "capstan-launch")]
# Every instrumented program is linked as Capstan programs are, static-pie against musl
# (tests/coverage-cc, which runs COVERAGE_CC, default gcc, through tools/capstan-cc): a program
# linked any other way refuses to run (runtime/capstan_platform.h).
GCC = os.path.join(ROOT, "tests", "coverage-cc")
GCOV = os.environ.get("GCOV", "gcov")
RT = os.path.join(ROOT, "runtime")
FLAGS = ["-O0", "--coverage", "-std=gnu11", "-w", "-I" + RT]
# The compiler's own sources, in the Makefile's order (SRC). The compiler reaches Seachest's
# internals by its pinned text, with no option.
# tools/assurance/test_mutation_campaign.py fails if this list and the Makefile's differ.
SOURCES = ("compiler/ast.cap", "compiler/lexer.cap", "compiler/parser.cap", "compiler/checker.cap", "compiler/ranges.cap",
           "compiler/codegen.cap", "compiler/native.cap", "compiler/native_arm.cap", "compiler/native_schooner.cap",
           "compiler/native_schooner_arm.cap", "compiler/native_mac.cap", "compiler/seachest_embed.cap", "lib/seachest/sha256.cap",
           "compiler/seachest_pin.cap", "compiler/privileged_pin.cap", "build/privileged_table.cap",
           "compiler/authority_production.cap", "compiler/main.cap")
SRC = [os.path.join(ROOT, f) for f in SOURCES]
SELF = []
# The front end alone (everything before the native backend), as the language server is built,
# with Seachest's pins so that it tells which files are Seachest as the compiler does.
FRONT = SRC[:SOURCES.index("compiler/native.cap")]
LSP_FRONT = FRONT + [os.path.join(ROOT, f) for f in ("compiler/seachest_embed.cap", "lib/seachest/sha256.cap", "compiler/seachest_pin.cap", "compiler/privileged_pin.cap", "build/privileged_table.cap", "compiler/authority_production.cap")]

def launch_wrap(exe):
    """Decision 18: exe becomes exe + ".bin", and exe a script that runs it through
    bin/capstan-launch, as the Makefile's build/capstanc is, so that every caller (and every
    script given it as CAPSTANC) runs the program with the directories its arguments name
    already open."""
    os.replace(exe, exe + ".bin")
    launcher = os.path.join(ROOT, "bin", "capstan-launch")
    with open(exe, "w") as f:
        f.write('#!/bin/sh\nexec "%s" -I -S "%s" "%s.bin" "$@"\n' % (sys.executable, launcher, exe))
    os.chmod(exe, 0o700)
    return exe



def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, timeout=300, **kw)


# An exploratory coverage probe may intentionally be rejected; it is never
# credited as a successful positive test. Unexpected exits fail the campaign.
WORKLOADS = []


def checked_workload(label, cmd, *, allowed=(0,), expected_stderr=None, timeout=300, **kw):
    entry = {"label": label, "allowed_exit_codes": list(allowed), "status": "incomplete"}
    WORKLOADS.append(entry)
    try:
        result = subprocess.run(cmd, capture_output=True, timeout=timeout, **kw)
    except (OSError, subprocess.TimeoutExpired) as exc:
        entry["error"] = type(exc).__name__
        raise ValueError(f"{label}: {exc}") from exc
    entry["returncode"] = result.returncode
    if result.returncode not in allowed or (expected_stderr is not None and
            expected_stderr.encode() not in result.stderr):
        entry["status"] = "failed"
        raise ValueError(f"{label}: unexpected exit {result.returncode}: "
                         + result.stderr.decode(errors="replace")[:1000])
    entry["status"] = "completed"
    return result


def tests(*dirs):
    return sorted(p for d in dirs for p in glob.glob(os.path.join(ROOT, d, "*.cap")))


def branch_counts(report):
    """Count generated-code branch records without conflating separate C units."""
    total = hit = 0
    for line in report.splitlines():
        m = re.match(r"^\s*branch\s+\d+\s+(.*)$", line)
        if not m:
            continue
        value = m.group(1)
        # gcov may annotate either form, e.g. "never executed (fallthrough)" (GCC 13+).
        if re.fullmatch(r"never executed(?:\s+\([^)]*\))*", value):
            count = 0
        else:
            taken = re.fullmatch(r"taken\s+(\d+)(?:\s+\([^)]*\))*", value)
            if not taken:
                raise ValueError(f"unrecognised gcov branch record: {line}")
            count = int(taken.group(1))
        total += 1
        hit += count > 0
    return {"branches": total, "covered": hit}


def self_test():
    """Pin branch_counts to the gcov record forms seen in practice, before any long workload runs."""
    sample = "\n".join([
        "branch  0 taken 5", "branch  1 taken 0 (fallthrough)", "branch  2 never executed",
        "branch  3 never executed (fallthrough)", "branch  4 taken 2 (fallthrough) (throw)",
        "        1:   12:  int x = 0;", "call    0 returned 1"])
    got = branch_counts(sample)
    if got != {"branches": 5, "covered": 2}:
        raise AssertionError(f"branch_counts self-test: {got}")
    for bad in ("branch  0 taken", "branch  0 never executed sometimes", "branch  0 taken 3%"):
        try:
            branch_counts(bad)
        except ValueError:
            continue
        raise AssertionError(f"branch_counts self-test: accepted {bad!r}")


def gcov_lines(objdir, counts, branches=None):
    """Merge gcov's per-line counts for every .gcda in objdir into counts[file][line]."""
    files = sorted(glob.glob(os.path.join(objdir, "*.gcda")))
    if not files:
        raise ValueError(f"no gcov data in {objdir}")
    for gcda in files:
        res = run([GCOV, "--stdout", "--branch-probabilities", "--branch-counts", "-o", objdir, gcda], cwd=ROOT)
        if res.returncode or not res.stdout:
            raise ValueError(f"gcov failed for {gcda}: {res.stderr.decode(errors='replace')}")
        report = res.stdout.decode(errors="replace")
        if branches is not None:
            branches[os.path.basename(gcda)] = branch_counts(report)
        src = None
        observed = 0
        for line in report.splitlines():
            m = re.match(r"\s*([^:]+):\s*(\d+):(.*)$", line)
            if not m:
                continue
            count, num = m.group(1).strip(), int(m.group(2))
            if num == 0:
                if m.group(3).startswith("Source:"):
                    src = os.path.relpath(os.path.join(ROOT, m.group(3)[7:].strip()), ROOT)
                continue
            if count == "-" or src is None:
                continue
            if count in ("#####", "====="):
                hit = False
            else:
                number = count.rstrip("*")
                if not number.isdecimal():
                    raise ValueError(f"unrecognised gcov line count: {count}")
                hit = int(number) > 0
            observed += 1
            per = counts.setdefault(src, {})
            per[num] = per.get(num, False) or hit
        # gcov's text report needs the source file: for one it cannot open it prints the header
        # and no line records. A checker's own helper program (the seccomp launcher the network
        # checkers build in a temporary directory, deleted before gcov runs) is such a unit. Its
        # line records are still in the .gcno, so read them from gcov's JSON report, which needs
        # no source, rather than mistake the unit for one with no code.
        missing = re.findall(r"^Cannot open source file (.+)$", res.stderr.decode(errors="replace"), re.M)
        if missing:
            observed += gcov_json_lines(objdir, gcda, {m.strip() for m in missing}, counts)
        if not observed:
            raise ValueError(f"no executable line records in {gcda}")
        os.remove(gcda)


def gcov_json_lines(objdir, gcda, sources, counts):
    """Merge the line records of the named sources from gcov's JSON report for gcda into
    counts, as gcov_lines does from the text report; return how many records there were."""
    res = run([GCOV, "--stdout", "--json-format", "-o", objdir, gcda], cwd=ROOT)
    if res.returncode or not res.stdout:
        raise ValueError(f"gcov --json-format failed for {gcda}: {res.stderr.decode(errors='replace')}")
    try:
        files = json.loads(res.stdout)["files"]
    except (ValueError, KeyError, TypeError) as exc:
        raise ValueError(f"unrecognised gcov JSON report for {gcda}: {exc}") from exc
    observed = 0
    found = {s: 0 for s in sources}
    for entry in files:
        if entry.get("file") not in sources:
            continue
        src = os.path.relpath(os.path.join(ROOT, entry["file"]), ROOT)
        per = counts.setdefault(src, {})
        for line in entry.get("lines", ()):
            num, count = line.get("line_number"), line.get("count")
            if type(num) is not int or type(count) is not int or num < 1 or count < 0:
                raise ValueError(f"unrecognised gcov JSON line record in {gcda}: {line}")
            per[num] = per.get(num, False) or count > 0
            observed += 1
            found[entry["file"]] += 1
    # Every source gcov could not open must be accounted for here, even when other sources of
    # the unit had text records: one with no JSON entry or no lines is an error, not a skip.
    empty = sorted(s for s, n in found.items() if n == 0)
    if empty:
        raise ValueError(f"no line records in gcov's JSON report for {gcda} for the unopened source(s) {empty}")
    return observed


def instrumenting(env, cc):
    """env for a workload that builds C programs of its own with cc, an instrumenting compiler.
    Scripts that link Capstan programs do it through tools/capstan-cc (CAPSTAN_LINK), with CC
    naming only the compiler under it; CAPSTAN_TEST_LINK makes them link with cc instead, which
    itself links through tools/capstan-cc (tests/coverage-cc), so their programs are measured."""
    return dict(env, CC=cc, CAPSTAN_TEST_LINK=cc)


def coverage_cc(d, exact=False):
    """A C compiler command that instruments what it builds, with its profile files in d
    under unique names, for workloads that build and run programs of their own. With exact, it
    also compiles at -O0 whatever optimisation the workload asks for: gcov attributes optimised
    code to source lines unreliably (a line that ran is reported as never run), so a workload
    that builds at -O2 and does not test optimisation itself is measured at -O0."""
    cc = os.path.join(d, "coverage-cc" + ("-exact" if exact else ""))
    tail = " + ['-O0']" if exact else ""
    with open(cc, "w") as stream:
        stream.write(f"#!{sys.executable} -I\nimport os, sys, uuid\n"
                     f"os.execvp({GCC!r}, [{GCC!r}, '--coverage', '-dumpdir', os.path.join({d!r}, 'k' + uuid.uuid4().hex + '-')] + sys.argv[1:]{tail})\n")
    os.chmod(cc, 0o700)   # owner only: the wrapper is run by this process alone
    return cc


def compiler(work, counts, branches=None):
    d = os.path.join(work, "compiler")
    os.makedirs(d)
    # The test compiler (build/stage-test.c, option B): the production compiler's code and the test
    # authority module, so the test programs with --privileged-tests are measured as before.
    shutil.copy(os.path.join(ROOT, "build/stage-test.c"), d)
    exe = os.path.join(d, "capstanc")
    r = run([GCC] + FLAGS + [os.path.join(d, "stage-test.c"), "-o", exe])
    if r.returncode:
        sys.exit("instrumented compiler did not build:\n" + r.stderr.decode()[:2000])
    launch_wrap(exe)
    out = os.path.join(work, "out.c")
    jobs = []
    for f in tests("tests/accept", "tests/gc", "tests/runtime", "tests/reject", "tests/diagnostics", "examples", "bench", "tests/fmt", "tools"):
        flags = re.findall(r"^// flags: (.*)$", open(f, encoding="latin-1").read(), re.M)
        extra = flags[0].split() if flags else []
        jobs += [["build", "-o", out] + extra + [f], ["check", "--strict", "--release", f], ["test", "-o", out, f]]
    # The compiler on its own sources. These must succeed: a stale source list here once made
    # every one of them a rejected probe, which the mixed probes below would have accepted.
    self_jobs = [["build"] + SELF + ["-o", out] + SRC, ["check", "--strict", "--release"] + SELF + SRC,
                 ["build", "--keep-checks"] + SELF + ["-o", out] + SRC,
                 ["build"] + SELF + ["-o", out] + SRC[:-1] + [os.path.join(ROOT, "tests/unit/ranges_props.cap")]]
    jobs += self_jobs + [[], ["version"], ["bogus"], ["build"], ["build", "-o"], ["check", os.path.join(work, "missing.cap")]]
    # The native backend, as tests/run.sh drives it: test programs, the tools, the compiler itself.
    nrt = os.path.join(ROOT, "lib/native/rt.cap")
    native_jobs = []
    for f in tests("tests/native", "tests/accept", "tests/io", "examples"):
        flags = re.findall(r"^// flags: (.*)$", open(f, encoding="latin-1").read(), re.M)
        native_jobs.append(["native", "-o", out, "--rt", nrt] + (flags[0].split() if flags else []) + [f])
    self_native = [["native"] + SELF + ["-o", out, "--map", os.path.join(work, "out.sym"), "--rt", nrt] + SRC,
                   ["native"] + SELF + ["-o", out, "--rt", nrt] + LSP_FRONT + [os.path.join(ROOT, "tools/lsp.cap")],
                   ["native", "-o", out, "--rt", nrt, os.path.join(ROOT, "tools/fmt.cap")]]
    native_jobs += self_native
    self_jobs += self_native
    usage_jobs = [["native", "-o", out, os.path.join(ROOT, "tests/fixtures/native_return_42.cap")],
                  ["build", os.path.join(ROOT, "tests/fixtures/native_return_42.cap")]]
    jobs += native_jobs + usage_jobs
    # Suites that tests/run.sh drives from directories of their own. Their programs are compiled
    # here as the suites compile them, so the compiler code behind host directories, the network
    # clients, the kernel target, the std import root and the native path options is measured.
    r42 = os.path.join(ROOT, "tests/fixtures/native_return_42.cap")
    std, lib = os.path.join(ROOT, "tests/stdroot"), os.path.join(ROOT, "tests/stdroot/lib")
    uses_std = os.path.join(std, "uses_std.cap")
    for f in tests("tests/fs", "tests/net"):
        jobs += [["build", "--strict", "-o", out, f], ["build", "--strict", "--net-ipv4", "-o", out, f],
                 ["native", "--strict", "--rt", nrt, "-o", out, f], ["native", "--strict", "--net-ipv4", "--rt", nrt, "-o", out, f]]
    jobs += [["native", "--kernel", *arm, "-o", out, "--rt", nrt, f] for arm in ([], ["--arm64"]) for f in tests("tests/helm", "tests/runtime")]
    # Programs for a Mac, as tests/mac/mac.py builds them, with the two builtins that target refuses.
    jobs += [["native", "--macos", "-o", out, "--rt", nrt, f] for f in tests("tests/accept", "tests/runtime")]
    jobs += [["native", "--macos", "-o", out, "--rt", nrt, "--stdlib", STDLIB, f] for f in sorted(glob.glob(os.path.join(ROOT, "tests/actors/run_*.cap")))]
    lacks = []
    jobs += [["native", "--macos", "--tests", "--stdlib", STDLIB, "-o", out, "--rt", nrt] + files for files in LIBRARY_TESTS]
    for name, use in (("display", "host_display()"), ("shm", "host_shm(64)")):
        lacks.append(["native", "--macos", "-o", out, "--rt", nrt, os.path.join(work, "mac_%s.cap" % name)])
        with open(lacks[-1][-1], "w") as f:
            f.write("int main() { return %s; }\n" % use)
    must_pass = [["build", "--strict", "--stdlib", lib, "-o", out, uses_std], ["check", "--stdlib", lib + "/", uses_std],
                 ["native", "--stdlib", lib, "--rt", nrt, "-o", out, uses_std],
                 ["native", "--kernel", "-o", out, "--rt", nrt, os.path.join(ROOT, "tests/helm/spin.cap")],
                 ["native", "-o", out, "--rt", nrt, "--root", ROOT, os.path.relpath(r42, ROOT)],
                 ["native", "-o", out, "--rt", nrt, "--root", os.path.dirname(r42), os.path.basename(r42)]]
    # Schooner: programs built apart from their kernel, and the kernels that carry them.
    robot = [os.path.join(ROOT, "kernel", "robot_%s.cap" % n) for n in
             ("gate", "driver", "sensors", "reset", "lowerer", "controller", "planner", "network")]
    mine = [os.path.join(ROOT, "kernel", n + ".cap") for n in
            ("mine_gate", "mine_driver", "mine_sensors", "mine_person", "mine_controller", "robot_planner", "robot_network")]
    parts = {f: os.path.join(work, os.path.basename(f)) for f in robot + mine + [os.path.join(ROOT, "kernel", f) for f in ("honest_program.cap", "sealed_program.cap")]}
    for arm in ([], ["--arm64"]):
        must_pass += [["native", "--program", *arm, "-o", image, "--rt", nrt, f] for f, image in parts.items()]
        must_pass += [["native", "--program", *arm, "-o", os.path.join(work, "storage.cap"), "--rt", nrt, os.path.join(ROOT, "kernel", "storage_program.cap"),
                       os.path.join(ROOT, "lib", "seachest", "api.cap")]]
        must_pass += [["native", "--kernel", *arm, "-o", out, "--rt", nrt, os.path.join(ROOT, "kernel", "robot_image.cap")] + [parts[f] for f in robot]]
        must_pass += [["native", "--kernel", *arm, "-o", out, "--rt", nrt, os.path.join(ROOT, "kernel", "mine_image.cap")] + [parts[f] for f in mine]]
    must_reject = lacks + [["check", "--stdlib", lib, os.path.join(std, "bad_name.cap")], ["check", "--stdlib", lib, os.path.join(std, "bad_upper.cap")],
                   ["check", uses_std], ["check", "--stdlib", lib, os.path.join(std, "missing.cap")]]
    must_refuse = [["native", "--program", "--kernel", "-o", os.path.join(work, "both.cap"), "--rt", nrt, r42],
                   ["native", "--program", "-o", os.path.join(work, "Not-a-name.cap"), "--rt", nrt, r42],
                   ["native", "--arm64", "-o", out, "--rt", nrt, r42],
                   ["native", "--tests", "-o", out, "--rt", nrt, r42],
                   ["native", "--macos", "--kernel", "-o", out, "--rt", nrt, r42],
                   ["check", uses_std, "--stdlib"], ["check", "--stdlib", "", uses_std], ["build", "--kernel", "-o", out, r42],
                   ["native", "-o", out, "--rt", nrt, r42, "--root"], ["native", "-o", out, "--rt", nrt, "--root", "", r42],
                   ["native", "-o", out, "--rt", nrt, "--root", ROOT, r42],
                   ["native", "-o", out, "--rt", nrt, "--root", ROOT, "./" + os.path.relpath(r42, ROOT)],
                   ["check", "--root", os.path.join(ROOT, "tests"), "../" + os.path.relpath(r42, ROOT)],
                   ["check", "--root", os.path.join(ROOT, "no-such-directory"), os.path.basename(r42)]]
    # The standard library's, the chronometer's and the watch's own tests and scenarios, as
    # tests/run.sh drives them through bin/capstan (which adds --stdlib lib/std).
    must_pass += [["test", "--strict", "--stdlib", STDLIB, "-o", out] + files for files in LIBRARY_TESTS]
    must_pass += [["build", "--strict", "--stdlib", STDLIB, "-o", out] + files for files in LIBRARY_SCENARIOS]
    jobs += must_pass + must_reject + must_refuse
    for j in jobs:
        # These deliberately mixed check/build/test invocations include
        # incomplete modules and strict-mode probes. Only normal compiler
        # dispositions are permitted; explicit usage probes have exact exits.
        allowed = (0, 1)
        if j == ["version"]: allowed = (0,)
        elif j in ([], ["bogus"], ["build"], ["build", "-o"]): allowed = (2,)
        elif j == ["check", os.path.join(work, "missing.cap")]: allowed = (1,)
        elif j in usage_jobs: allowed = (2,)
        elif j in self_jobs or j in must_pass: allowed = (0,)
        elif j in must_reject: allowed = (1,)
        elif j in must_refuse: allowed = (2,)
        checked_workload("compiler probe: " + " ".join(j), [exe] + j,
                         allowed=allowed, cwd=ROOT)
    env = dict(os.environ, CAPSTANC=exe, FUZZ_FAILURES=os.path.join(work, "fuzz-failures"))
    deep = os.path.join(work, "deep.cap")
    open(deep, "w").write("int main() { return " + "(" * 2000 + "1" + ")" * 2000 + "; }\n")
    checked_workload("compiler nesting probe", [exe, "check", deep], allowed=(0, 1))
    # The interval property tests run the compiler's own range analysis as a program;
    # instrument that program too, so the analysis code they exercise is counted.
    props_env = instrumenting(env, coverage_cc(d))
    checked_workload("tests/unit/ranges_props.py (instrumented driver)",
                     [sys.executable, "-I", os.path.join(ROOT, "tests/unit/ranges_props.py")],
                     timeout=3000, env=props_env, cwd=ROOT)
    for script, args in (("tests/cwe/atlas.py", []), ("tests/fuzz/gen.py", ["40", "7"]), ("tests/fuzz/mutate.py", ["600", "7"]),
                         ("tests/unit/lint_table.py", []), ("tests/unit/ranges_props.py", []),
                         ("tests/unit/import_graph_budget.py", [exe])):
        checked_workload(script, [sys.executable, "-I", os.path.join(ROOT, script)] + args, timeout=3000, env=env, cwd=ROOT)
    # The library checkers again, this time for the compiler: each compiles its own programs
    # (several files, their own flags, programs that must be rejected) with the compiler it is given.
    for script in COMPILER_CHECKERS:
        checked_workload(script + " (instrumented compiler)",
                         [sys.executable, "-I", os.path.join(ROOT, script), exe, GCC, "-O0", "-std=gnu11", "-w", "-I" + RT],
                         timeout=3000, cwd=ROOT)
    capstanc = os.path.join(ROOT, "build/capstanc-test")   # some name --privileged-tests (option B)
    for i, files in enumerate(COMPILER_UNIT_TESTS):
        flags = [f for f in files if f.startswith("--")]
        srcs = [f for f in files if not f.startswith("--")]
        label = "unit tests " + os.path.relpath(srcs[-1], ROOT)
        c, uexe = os.path.join(d, f"unit{i}.c"), os.path.join(d, f"unit{i}")
        checked_workload(label + " (Capstan test build)", [capstanc, "test"] + flags + ["--stdlib", STDLIB, "-o", c] + srcs, cwd=ROOT)
        checked_workload(label + " (instrumented build)", [GCC] + FLAGS + [c, "-o", uexe], cwd=d)
        checked_workload(label, [uexe], timeout=1200, cwd=ROOT)   # as tests/run.sh: some write under build/
    # The specification's examples (each accepted one built and run, each rejected one refused
    # with its message) and the Sendable classification tables, with the compiler they are given.
    checked_workload("tests/spec/examples_test.py (instrumented compiler)",
                     [sys.executable, "-I", os.path.join(ROOT, "tests/spec/examples_test.py"), exe, GCC, RT], timeout=3000, cwd=ROOT)
    for args in SENDABLE_TABLES:
        checked_workload("tests/sendable/run.py " + args[0] + " (instrumented compiler)",
                         [sys.executable, "-I", os.path.join(ROOT, "tests/sendable/run.py"), exe]
                         + [p for a in args for p in (sorted(glob.glob(os.path.join(ROOT, a))) or [os.path.join(ROOT, a)])],
                         timeout=3000, cwd=ROOT)
    concurrency_queries(exe, work)
    # Each rule for actors (A8 to A11): the programs it accepts, built by both backends, and those it refuses.
    checked_workload("tests/actors/run.py (instrumented compiler)",
                     [sys.executable, "-I", os.path.join(ROOT, "tests/actors/run.py"), exe], timeout=3000, cwd=ROOT)
    # The policy analysis's budgets, per assertion and for the whole compilation (tests/run.sh
    # gives the compiler 10 s a case; the instrumented one is slower, so 300 s here).
    r = checked_workload("tests/unit/policy_budget.py (instrumented compiler)",
                         [sys.executable, "-I", os.path.join(ROOT, "tests/unit/policy_budget.py"), exe, os.path.join(work, "chain.cap"), "300"],
                         timeout=3000, cwd=ROOT)
    expect_output("tests/unit/policy_budget.py", r, ("pass  policy analysis budget",))
    # validate_name() and validate_path() in the compiler against the C runtime, stage 0 and the
    # rule as written, as tests/run.sh runs it (with the pinned UCD's Python where CI provides one).
    # Its C programs are built with the instrumenting C compiler, into the runtime group's shared
    # directory, so the runtime's fold keys and sole-spelling tests it drives count there too.
    ucd_py = os.environ.get("CAPSTAN_UCD_PY") or sys.executable
    r = checked_workload("tests/unit/path_names_agree.py (instrumented compiler)",
                         [ucd_py, "-I", os.path.join(ROOT, "tests/unit/path_names_agree.py"), ROOT, exe]
                         + (["--native"] if platform.system() == "Linux" and platform.machine() == "x86_64" else []),
                         timeout=3000, env=instrumenting(os.environ, coverage_cc(shared_runtime_dir(work), exact=True)), cwd=ROOT)
    expect_output("tests/unit/path_names_agree.py", r, ("literals in the compiler", "and the rule over unicodedata"))
    gcov_lines(d, counts, branches)
    production_compiler(work, counts, branches)


def expect_output(label, result, markers):
    """A workload whose driver reports what it ran: each marker must be in its output, so a driver
    that quietly skipped part of its work fails here instead of reporting less coverage."""
    out = (result.stdout + result.stderr).decode(errors="replace")
    missing = [m for m in markers if m not in out]
    if missing:
        raise ValueError(f"{label}: expected {missing} in its output, so part of it did not run: {out[-1000:]}")


def shared_runtime_dir(work):
    """Where workloads of the compiler group put the profiles of the C programs they build, so
    that the runtime group reads them (runtime/*.h is measured there)."""
    p = os.path.join(work, "rt-shared")
    os.makedirs(p, exist_ok=True)
    return p


def concurrency_queries(exe, work):
    """The concurrency query flags (A4-A6, A9's entry points), as tests/run.sh drives them: the
    blocks and constants-confined tables, each rule applied to one function as an actor's behaviour
    or actor Main's constructor, and the flags' misuse. Each must give the result run.sh expects."""
    blocks, confined = os.path.join(ROOT, "tests/blocks"), os.path.join(ROOT, "tests/confined")
    table, ctable = os.path.join(blocks, "table.cap"), os.path.join(confined, "table.cap")
    checked_workload("tests/blocks/run.py (instrumented compiler)",
                     [sys.executable, "-I", os.path.join(blocks, "run.py"), exe, os.path.join(blocks, "builtins.txt"), table],
                     timeout=3000, cwd=ROOT)
    checked_workload("tests/confined/run.py (instrumented compiler)",
                     [sys.executable, "-I", os.path.join(confined, "run.py"), exe, ctable], timeout=3000, cwd=ROOT)
    out = os.path.join(work, "query.c")
    probes = [  # (arguments, exit code, text the output must hold; "" for no output at all)
        (["check", "--blocks-as-actor", "through", table], 1, "error[CWE-833]: function through (checked as the behaviour of an actor) may block"),
        (["check", "--blocks-as-main-new", "through", table], 0, ""),
        (["check", "--blocks-as-actor", "closure_free", table], 0, ""),
        (["check", "--blocks-as-main-new", "ctor_waits", os.path.join(blocks, "main_constructor.cap")], 0, ""),
        (["check", "--const-reads-as-actor", "hashes", ctable], 0, ""),
        (["check", "--const-reads-as-actor", "statics", ctable], 0, ""),
        (["check", "--const-reads-as-actor", "deeper", ctable], 1,
         "function deeper (checked as the behaviour of an actor other than actor Main) may read constant 'TABLE'"),
        (["build", "-o", out, "--blocks", table], 2, "--blocks applies to check only"),
        (["build", "-o", out, "--const-reads", ctable], 2, "--const-reads applies to check only"),
        (["build", "-o", out, "--sendable", os.path.join(ROOT, "tests/sendable/table.cap")], 2, "--sendable applies to check only"),
        (["check", "--blocks", "--sendable", table], 2, "only one query flag at a time"),
        (["check", "--const-reads", "--sendable", ctable], 2, "only one query flag at a time"),
        (["check", "--sendable", "--blocks-as-actor", "through", table], 2, "only one query flag at a time"),
        (["check", "--sendable", "--const-reads-as-actor", "deeper", ctable], 2, "only one query flag at a time"),
        (["check", "--blocks", "--const-reads", table], 2, "only one query flag at a time"),
        (["check", table, "--blocks-as-actor"], 2, "--blocks-as-actor needs a function name"),
        (["check", "--blocks-as-main-new", "", table], 2, "--blocks-as-main-new needs a function name"),
        (["check", "--blocks-as-actor", "not-a-name", table], 2, "--blocks-as-actor needs a function name"),
        (["check", ctable, "--const-reads-as-actor"], 2, "--const-reads-as-actor needs a function name"),
        (["check", "--const-reads-as-actor", "1x", ctable], 2, "--const-reads-as-actor needs a function name"),
    ]
    for f in ("escape_list", "escape_struct"):
        for how in ("actor", "main-new"):
            probes.append((["check", "--blocks-as-" + how, "behave", os.path.join(blocks, f + ".cap")], 1,
                           "may read a constant that can hold a function value"))
    # A chain of more than six calls is cut short, and a function the program lacks is reported.
    chains = os.path.join(blocks, "long_chains.cap")
    probes += [(["check", "--blocks-as-actor", "deep_wait", chains], 1, "which calls w7(), and so on; an actor must never wait"),
               (["check", "--blocks-as-actor", "deep_read", chains], 1, "which calls r7(), and so on); any code can store a closure into it"),
               (["check", "--blocks-as-actor", "reads_plain", chains], 0, ""),
               (["check", "--blocks-as-actor", "nosuch", table], 1, "--blocks-as-actor: the program has no function 'nosuch'"),
               (["check", "--blocks-as-main-new", "nosuch", table], 1, "--blocks-as-main-new: the program has no function 'nosuch'"),
               (["check", "--const-reads-as-actor", "nosuch", ctable], 1, "--const-reads-as-actor: the program has no function 'nosuch'")]
    for fn in ("ctor_keeps", "ctor_through"):
        probes.append((["check", "--blocks-as-main-new", fn, os.path.join(blocks, "main_constructor.cap")], 1,
                       f"error[CWE-833]: function {fn} (checked as actor Main's constructor) creates a closure at"))
    for args, code, text in probes:
        r = checked_workload("concurrency query: " + " ".join(os.path.relpath(a, ROOT) if a.startswith(ROOT) else a for a in args),
                             [exe] + args, allowed=(code,), cwd=ROOT)
        got = (r.stdout + r.stderr).decode(errors="replace")
        if (text == "" and got) or text not in got:
            raise ValueError(f"concurrency query {args}: expected {text!r}, got {got[:1000]!r}")


def actor_programs(d, capstanc, cc):
    """The programs with actors that tests/actors/running.py and tests/net/actors.py run: each ends as
    its own comments say, on one worker and on four."""
    spec = importlib.util.spec_from_file_location("actor_running", os.path.join(ROOT, "tests/actors/running.py"))
    running = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(running)
    for f in sorted(glob.glob(os.path.join(ROOT, "tests/actors/run_*.cap"))):
        label, name = os.path.relpath(f, ROOT), os.path.basename(f)[:-4]
        c, exe = os.path.join(d, f"actor-{name}.c"), os.path.join(d, f"actor-{name}")
        checked_workload(label + " Capstan build", [capstanc, "build", "--stdlib", STDLIB, "-o", c, f])
        checked_workload(label + " host build", [GCC] + FLAGS + [c, "-o", exe], cwd=d)
        want, words = running.expected(f)
        given = running.standard_input(f)
        ways = [{"CAPSTAN_WORKERS": "1", "CAPSTAN_SCHED_VERIFY": "1"}]
        if given is not running.OPEN:     # a seeded run would wait for input that never comes
            ways[0]["CAPSTAN_SCHED_SEED"] = "1"
        # A failed check, a limit that is passed or a request left unanswered ends the program while other
        # threads work. What they were counting is then half done, and gcov works out negative counts from it.
        # So here, and only here, those programs run on one worker: tests/actors/running.py and stress.py run
        # them on up to 16 and 8. An actor cannot call exit() (tests/actors/exit_in_behaviour.cap).
        if name not in running.ORDERED and want < 100:
            ways.append({"CAPSTAN_WORKERS": "4"})
        for way in ways:
            status, text, left = running.run_with([exe], way, given)
            WORKLOADS.append({"label": f"{label} execution with {way}", "status": "passed", "exit_code": status})
            if status != want or words not in text or left != running.leaves(f):
                raise ValueError(f"{label} with {way}: status {status}, expected {want}, and leaves {left}: {text[-1000:]}")
    if platform.system() == "Linux":
        checked_workload("tests/net/actors.py --once (instrumenting C compiler)",
                         [sys.executable, "-I", os.path.join(ROOT, "tests/net/actors.py"), "--once", capstanc, capstanc, cc] + FLAGS,
                         timeout=3000, cwd=ROOT)
    else:
        WORKLOADS.append({"label": "tests/net/actors.py", "status": "excluded", "reason": "Linux only"})


def production_compiler(work, counts, branches=None):
    """The production compiler (build/stage3.c, built with compiler/authority_production.cap), which
    the release ships: everything above runs the test toolchain (option B), which grants the test
    options. Here the production compiler must refuse them in every mode, as
    tests/unit/production_authority.py requires, and it builds a program and the compiler itself.
    Its counts are merged into the compiler group, line by line, with the test toolchain's."""
    d = os.path.join(work, "compiler-production")
    os.makedirs(d)
    shutil.copy(os.path.join(ROOT, "build/stage3.c"), d)
    exe = os.path.join(d, "capstanc")
    r = run([GCC] + FLAGS + [os.path.join(d, "stage3.c"), "-o", exe])
    if r.returncode:
        sys.exit("instrumented production compiler did not build:\n" + r.stderr.decode()[:2000])
    launch_wrap(exe)
    out = os.path.join(work, "production.c")
    plain = os.path.join(ROOT, "tests/fixtures/native_return_42.cap")
    for option in ("--privileged-tests", "--seachest-tests"):
        for cmd in (["check"], ["build", "-o", out], ["test", "-o", out]):
            for release in ([], ["--release"]):
                r = checked_workload("production compiler refuses " + " ".join(cmd[:1] + release + [option]),
                                     [exe] + cmd[:1] + release + [option] + cmd[1:] + [plain], allowed=(2,), cwd=ROOT)
                expect_output("production compiler " + option, r, (option + " exists only in the test toolchain",))
    checked_workload("production compiler builds a program", [exe, "build", "-o", out, plain], cwd=ROOT)
    checked_workload("production compiler builds itself", [exe, "build", "-o", out] + SRC, cwd=ROOT)
    gcov_lines(d, counts, branches)


def formatter(work, counts, branches=None):
    d = os.path.join(work, "fmt")
    os.makedirs(d)
    if not os.path.exists(os.path.join(ROOT, "build/fmt.c")):
        checked_workload("formatter build prerequisite", ["make", "-s", "-C", ROOT, "fmt"])
    shutil.copy(os.path.join(ROOT, "build/fmt.c"), d)
    exe = os.path.join(d, "capstanfmt")
    if run([GCC] + FLAGS + [os.path.join(d, "fmt.c"), "-o", exe]).returncode or not launch_wrap(exe):
        sys.exit("instrumented formatter did not build")
    scratch = os.path.join(work, "fmt-inputs")
    os.makedirs(scratch)
    files = tests("tests/fmt", "tests/accept", "tests/reject", "tests/diagnostics", "compiler", "tools")
    for i, f in enumerate(files):
        shutil.copy(f, os.path.join(scratch, f"{i}.cap"))
    copies = sorted(glob.glob(os.path.join(scratch, "*.cap")))
    checked_workload("formatter check probe", [exe, "--check"] + copies, allowed=(0, 1, 2))
    checked_workload("formatter rewrite probe", [exe] + copies, allowed=(0, 1, 2))
    for j in ([], ["--help"], [os.path.join(work, "missing.cap")]):
        checked_workload("formatter argument probe: " + " ".join(j), [exe] + j, allowed=(0, 1, 2))
    checked_workload("formatter whitespace fuzz", [sys.executable, "-I", os.path.join(ROOT, "tests/fmt/perturb.py"), exe, "2", "1"] + tests("compiler"), cwd=ROOT)
    checked_workload("formatter corruption fuzz", [sys.executable, "-I", os.path.join(ROOT, "tests/fmt/perturb.py"), "--corrupt", exe, "3", "1"] + tests("tests/accept"), cwd=ROOT)
    gcov_lines(d, counts, branches)


STDLIB = os.path.join(ROOT, "lib/std")
# Library tests and scenarios that tests/run.sh runs (`capstan test --strict ...`, `capstanc build
# --strict ...`): the files of each, relative to the repository.
LIBRARY_TESTS = tuple([os.path.join(ROOT, f) for f in files] for files in (
    ("lib/std/utf8.cap", "tests/std/utf8_tests.cap"), ("lib/std/num.cap", "tests/std/num_tests.cap"),
    ("lib/std/text.cap", "tests/std/text_tests.cap"), ("lib/std/encoding.cap", "tests/std/encoding_tests.cap"),
    ("lib/std/regex.cap", "tests/std/regex_tests.cap"), ("tests/chronometer/chronometer_tests.cap",),
    ("lib/std/chronometer.cap", "lib/watch/watch.cap", "tests/watch/watch_tests.cap")))
LIBRARY_SCENARIOS = tuple([os.path.join(ROOT, f) for f in files] for files in (
    ("tests/actors/run_pool.cap",), ("tests/chronometer/scenario.cap",), ("lib/std/chronometer.cap", "lib/watch/watch.cap", "tests/watch/scenario.cap")))
# Unit tests that tests/run.sh runs against the compiler's own sources (`capstan test
# compiler/... verification/...`): built with the C backend and instrumented, so the compiler code
# they drive counts, through the generated C's #line mapping, towards the compiler's files.
_FRONT = ("compiler/ast.cap", "compiler/lexer.cap", "compiler/parser.cap", "compiler/checker.cap")
COMPILER_UNIT_TESTS = tuple([f if f.startswith("--") else os.path.join(ROOT, f) for f in files] for files in (
    ("compiler/ast.cap", "tests/unit/ast_diagnostics.cap"),
    _FRONT + ("tests/unit/sendable_fail_closed.cap",),
    ("--privileged-tests",) + _FRONT + ("verification/ccam_aggregate_native_record_lowering_tests.cap",),   # as tests/run.sh
    _FRONT + ("verification/ccam_aggregate_checked_source_tests.cap",),
    _FRONT + ("verification/ccam_lowering.cap",),
    _FRONT + ("verification/ccam_native_x64.cap",),
    SOURCES[:-1] + ("tests/native/rel32_fixups.cap",),
    SOURCES + ("verification/native_backend_fixup.cap",)))
# tests/sendable/run.py's tables: the program, then the libraries it is checked with (globs).
SENDABLE_TABLES = (("tests/sendable/table.cap",), ("tests/sendable/seachest/probe.cap", "lib/seachest/*.cap"))

# Checkers that tests/run.sh runs as `checker.py CAPSTANC CC CFLAGS...`.
# tests/seachest/check.py took the place of tests/crypto/check.py when the hash and password
# builtins moved from the C runtime to Seachest (2 December 2026).
RUNTIME_CHECKERS = ("tests/shroud/check.py", "tests/shroud/wayland_host.py", "tests/shroud/inbound_fd.py", "tests/seachest/check.py",
                    "tests/keel/check.py", "tests/keel/mesh_check.py",
                    "tests/net/tcp_client.py", "tests/net/udp_client.py", "tests/net/sealed.py",
                    "tests/shackle/check_cbor.py", "tests/shackle/check_sh2.py", "tests/shackle/check_verify.py",
                    "tests/net/address.py", "tests/unit/stdio_interactive.py", "tests/unit/read_file_bounds.py",
                    "tests/unit/read_line_eof.py", "tests/unit/input_api_bounds.py", "tests/unit/seachest_builtins_integrity.py")
# The same form, run with the instrumented compiler for the compiler's own coverage.
COMPILER_CHECKERS = ("tests/shroud/wayland_host.py", "tests/shroud/inbound_fd.py", "tests/seachest/check.py",
                     "tests/net/tcp_client.py", "tests/net/udp_client.py", "tests/net/sealed.py",
                     "tests/shackle/check_cbor.py", "tests/shackle/check_sh2.py", "tests/shackle/check_verify.py",
                     "tests/net/address.py")
# Checkers that tests/run.sh runs as `checker.py ROOT [option]` and that take the C compiler from CC.
# Each with text its output must hold, so a run that skipped part of its work fails.
ROOT_CHECKERS = (("tests/fs/fs_ops.py", (), ()), ("tests/fs/fs_ops.py", ("--big",), ()), ("tests/env/env_ops.py", (), ()),
                 # As on a file system with no rename that never replaces: a new file is placed by
                 # the hard-link fallback (cap_fs_place_new), and a write without create is refused.
                 ("tests/fs/fs_ops.py", ("--walk", "--no-rename2"), ("component-wise resolution",)),
                 # The exact-name rule: the C runtime's lookups folding as Linux's casefolding and as
                 # search-only Unicode and ASCII folding directories do (CAP_FS_TEST_FOLD). Those
                 # simulations need a volume that compares bytes; where the volume folds names itself
                 # fs_names.py skips them and says so, which must fail here.
                 ("tests/fs/fs_names.py", (), ("C backend, search-only folding keeping ignorables", "C backend, as 4 with a failing probe")))


def runtime(work, counts, branches=None):
    d = os.path.join(work, "rt")
    os.makedirs(d)
    capstanc = os.path.join(ROOT, "build/capstanc-test")   # programs with test options too (option B)
    progs = [(f, "build") for f in tests("tests/accept", "tests/gc", "tests/runtime", "tests/io")] + [(f, "test") for f in tests("examples")]
    built = {}
    for i, (f, mode) in enumerate(progs):
        c = os.path.join(d, f"p{i}.c")
        label = os.path.relpath(f, ROOT)
        source = open(f, encoding="latin-1").read()
        flags = re.findall(r"^// flags: (.*)$", source, re.M)
        extra = flags[0].split() if flags else []
        checked_workload(label + " Capstan build", [capstanc, mode, "-o", c] + extra + [f])
        exe = os.path.join(d, f"p{i}")
        checked_workload(label + " host build", [GCC] + FLAGS + [c, "-o", exe], cwd=d)
        built[label] = exe
        env = dict(os.environ, CAPSTAN_GC_STATS="1")
        for kv in re.findall(r"^// env: (.*)$", open(f, encoding="latin-1").read(), re.M):
            for pair in kv.split():
                k, _, v = pair.partition("=")
                env[k] = v
        stdin = open(f[:-4] + ".in", "rb").read() if os.path.exists(f[:-4] + ".in") else b"line one\nline two\n"
        args = [tempfile.mkdtemp(dir=d)] if "/tests/io/" in f else []
        if i == 0:
            env["CAPSTAN_MAX_HEAP"] = "1G"
        expected = re.findall(r"^// expect-runtime: (.*)$", source, re.M)
        is_negative = label.startswith("tests/runtime/")
        if is_negative and not expected:
            raise ValueError(f"{label}: runtime rejection fixture lacks expected diagnostic")
        allowed = (101,) if is_negative else (0,)
        marker = expected[0] if is_negative else None
        checked_workload(label + " execution", LAUNCH + [exe] + args, timeout=120,
                         env=env, input=stdin, allowed=allowed, expected_stderr=marker)
        if "tests/gc/" not in f and "// env:" not in source:
            # Preserve the same input and arguments in the stress workload.
            stress_args = [tempfile.mkdtemp(dir=d)] if args else []
            checked_workload(label + " GC stress", LAUNCH + [exe] + stress_args,
                             timeout=120, env=dict(env, CAPSTAN_GC_STRESS="7"),
                             input=stdin, allowed=allowed, expected_stderr=marker)
        else:
            WORKLOADS.append({"label": label + " GC stress",
                              "status": "excluded", "reason": "GC-specific workload or explicit environment"})
    # Generational collection's verification mode, as tests/run.sh runs it: each GC program with a
    # collection every 1, 3 and 50 allocations, every minor collection checked against a full one,
    # and its output unchanged.
    for name in ("generational", "integrity", "grant_roots"):
        label = f"tests/gc/{name}.cap"
        if label not in built:
            raise ValueError(f"{label}: not built, so its verification-mode runs cannot run")
        want = open(os.path.join(ROOT, "tests/gc", name + ".out"), "rb").read()
        for stress in ("1", "3", "50"):
            r = checked_workload(f"{label} GC stress {stress}, generational verification", [built[label]], timeout=300,
                                 env=dict(os.environ, CAPSTAN_GC_STRESS=stress, CAPSTAN_GC_GEN_VERIFY="1"), cwd=d)
            if r.stdout != want:
                raise ValueError(f"{label}: output differs from {name}.out under CAPSTAN_GC_STRESS={stress} CAPSTAN_GC_GEN_VERIFY=1")
    # The library tests and scenarios, built and run as tests/run.sh runs them.
    for i, files in enumerate([("test", f) for f in LIBRARY_TESTS] + [("build", f) for f in LIBRARY_SCENARIOS]):
        mode, srcs = files
        label = " ".join(os.path.relpath(f, ROOT) for f in srcs)
        c, exe = os.path.join(d, f"lib{i}.c"), os.path.join(d, f"lib{i}")
        checked_workload(label + " Capstan " + mode, [capstanc, mode, "--strict", "--stdlib", STDLIB, "-o", c] + srcs)
        checked_workload(label + " host build", [GCC] + FLAGS + [c, "-o", exe], cwd=d)
        checked_workload(label + " execution", [exe], timeout=300, cwd=d)
    unit = os.path.join(d, "unit")
    checked_workload("runtime unit build", [GCC] + FLAGS + [os.path.join(ROOT, "tests/unit/test_runtime.c"), "-o", unit], cwd=d)
    checked_workload("runtime unit execution", [unit], cwd=d)
    # The suite's library checkers build and run their own programs.
    cc = coverage_cc(d)
    cc_exact = coverage_cc(d, exact=True)   # for the host-directory checkers, which build at -O2
    for script in RUNTIME_CHECKERS:
        checked_workload(script, [sys.executable, "-I", os.path.join(ROOT, script), capstanc, cc] + FLAGS,
                         timeout=3000, cwd=ROOT)
    actor_programs(d, capstanc, cc)
    for script, options, markers in ROOT_CHECKERS:
        if platform.system() != "Linux":     # as tests/run.sh: host directories exist on Linux only
            WORKLOADS.append({"label": " ".join((script,) + options), "status": "excluded", "reason": "Linux only"})
            continue
        r = checked_workload(" ".join((script,) + options), [sys.executable, "-I", os.path.join(ROOT, script), ROOT] + list(options),
                             timeout=3000, env=instrumenting(os.environ, cc_exact), cwd=ROOT)
        expect_output(script, r, markers)
        if b"this volume folds names itself" in r.stdout:
            raise ValueError(f"{script}: the volume folds names, so the simulated folding lookups did not run")
    # tests/run.sh's checkers that take the C compiler from CC and build programs of their own:
    # CSource written out with arg_write_c() under every C dialect found, and Seachest's password
    # scheme tables, whose removed schemes stop the program through seachest_fail_closed().
    tw = tempfile.mkdtemp(dir=d)
    for label, args, marker in (
            ("tests/unit/csource_tokens.py", [capstanc, "300", "1"], "compile as one token each under"),
            ("tests/crypto/password_schemes.py", [ROOT, capstanc, cc, os.path.join(tw, "pw")], "scheme tables identical in Seachest and stage 0")):
        r = checked_workload(label + " (instrumenting C compiler)", [sys.executable, "-I", os.path.join(ROOT, label)] + args,
                             timeout=3000, env=instrumenting(os.environ, cc), cwd=ROOT)
        expect_output(label, r, (marker,))
    # The compiler's witnesses of refusal against the built tests (tests/run.sh, "policy
    # witnesses"): where the compiler finds an assert_denied granted, the test built from the file,
    # its policies rewritten as functions, must fail when run.
    for i, f in enumerate(sorted(glob.glob(os.path.join(ROOT, "tests/reject/witness_granted_*.cap")))):
        label = os.path.relpath(f, ROOT)
        wcap, wc, wexe = os.path.join(d, f"wg{i}.cap"), os.path.join(d, f"wg{i}.c"), os.path.join(d, f"wg{i}")
        checked_workload(label + " as functions", [sys.executable, "-I", os.path.join(ROOT, "tests/fuzz/policy_functions.py"), f, wcap], cwd=ROOT)
        checked_workload(label + " Capstan test build", [capstanc, "test", "-o", wc, wcap])
        checked_workload(label + " host build", [GCC] + FLAGS + [wc, "-o", wexe], cwd=d)
        r = checked_workload(label + " test run", [wexe], allowed=(1,), cwd=d)
        if b"FAIL  denied" not in r.stdout:
            raise ValueError(f"{label}: the built test did not fail its denial: {r.stdout[-500:]!r}")
    # Faults made from outside the program: stdout on /dev/full, system calls failing under a
    # seccomp filter, /dev/urandom missing in a mount namespace (as tests/run.sh, Linux only).
    if platform.system() == "Linux":
        # Its seccomp launcher is a C harness, not a Capstan program: it needs the kernel's headers,
        # which musl's include path (and so coverage-cc's link) lacks, so it is built with the host
        # compiler, as tests/run.sh builds it (CAPSTAN_HOST_CC, else COVERAGE_CC, else gcc).
        host_cc = os.environ.get("CAPSTAN_HOST_CC") or os.environ.get("COVERAGE_CC") or "gcc"
        r = checked_workload("tests/unit/runtime_faults.py (instrumenting C compiler)",
                             [sys.executable, "-I", os.path.join(ROOT, "tests/unit/runtime_faults.py"), ROOT, capstanc, cc] + FLAGS,
                             timeout=3000, env=dict(os.environ, CAPSTAN_HOST_CC=host_cc), cwd=ROOT)
        expect_output("tests/unit/runtime_faults.py", r, ("pass  runtime faults",))
    else:
        WORKLOADS.append({"label": "tests/unit/runtime_faults.py", "status": "excluded", "reason": "Linux only"})
    checked_workload("tests/spec/examples_test.py (instrumenting C compiler)",
                     [sys.executable, "-I", os.path.join(ROOT, "tests/spec/examples_test.py"), capstanc, cc, RT], timeout=3000, cwd=ROOT)
    native_workspace(work, cc)
    gcov_lines(d, counts, branches)
    # The C programs the compiler group's workloads built with the instrumenting C compiler.
    gcov_lines(shared_runtime_dir(work), counts, branches)


def native_workspace(work, cc):
    """The native CLI's workspace-confined source loading, as tests/run.sh drives it."""
    if platform.system() != "Linux" or platform.machine() != "x86_64":
        WORKLOADS.append({"label": "native CLI workspace", "status": "excluded", "reason": "Linux x86-64 only"})
        return
    capstan = os.path.join(ROOT, "bin/capstan")
    env = instrumenting(os.environ, cc)
    ws, outside = os.path.join(work, "native-workspace"), os.path.join(work, "native-outside")
    os.makedirs(ws)
    os.makedirs(outside)
    with open(os.path.join(outside, "secret.cap"), "w") as f:
        f.write("fn secret() -> int { return 42; }\n")
    with open(os.path.join(ws, "main.cap"), "w") as f:
        f.write('import "linked/secret.cap";\nfn main() -> int { return 0; }\n')
    with open(os.path.join(ws, "main-file-link.cap"), "w") as f:
        f.write('import "file-link.cap";\nfn main() -> int { return 0; }\n')
    os.symlink(outside, os.path.join(ws, "linked"))
    os.symlink(os.path.join(outside, "secret.cap"), os.path.join(ws, "file-link.cap"))
    exe = os.path.join(work, "native-42")
    checked_workload("native CLI build", [capstan, "native", "--root", ROOT,
                     os.path.join(ROOT, "tests/fixtures/native_return_42.cap"), "-o", exe], env=env, cwd=ROOT)
    checked_workload("native CLI execution", [exe], allowed=(42,))
    for label, root, src, marker in (
            ("parent-directory import", ROOT, os.path.join(ROOT, "tests/fixtures/native_reject_parent_import.cap"),
             "relative .cap path without absolute or dot-segment traversal"),
            ("symlinked import directory", ws, "main.cap", "cannot read imported file"),
            ("symlinked import file", ws, "main-file-link.cap", "cannot read imported file")):
        r = checked_workload("native CLI rejects " + label, [capstan, "native", "--root", root, src, "-o", os.path.join(work, "rejected")],
                             allowed=(1, 2), env=env, cwd=ROOT)
        if marker.encode() not in r.stdout + r.stderr:
            raise ValueError(f"native CLI rejects {label}: expected {marker!r}")
    checked_workload("native import-graph budget", [sys.executable, "-I", os.path.join(ROOT, "tests/unit/native_import_graph_budget.py"), capstan],
                     timeout=3000, env=env, cwd=ROOT)


def ranges_of(nums):
    out, start, prev = [], None, None
    for n in nums:
        if start is None:
            start = prev = n
        elif n == prev + 1:
            prev = n
        else:
            out.append(f"{start}" if start == prev else f"{start}–{prev}")
            start = prev = n
    if start is not None:
        out.append(f"{start}" if start == prev else f"{start}–{prev}")
    return out


def parse_floors(lines):
    """Reject malformed, duplicate, nonfinite or empty coverage policy."""
    floors = {}
    for number, raw in enumerate(lines, 1):
        fields = raw.split("#", 1)[0].split()
        if not fields:
            continue
        if len(fields) != 2:
            raise ValueError(f"coverage floor line {number}: expected path and percentage")
        path, value = fields
        pct = float(value)
        if path in floors or not math.isfinite(pct) or not 0 < pct <= 100:
            raise ValueError(f"coverage floor line {number}: duplicate or invalid floor")
        floors[path] = pct
    if not floors:
        raise ValueError("coverage floor policy is empty")
    return floors


def main():
    self_test()
    WORKLOADS.clear()
    check = "--check" in sys.argv
    report_path = os.path.join(ROOT, "build", "coverage-evidence.json")
    if os.path.exists(report_path):
        os.remove(report_path)
    work = tempfile.mkdtemp()
    groups = {}
    branch_groups = {}
    for name, fn in (("compiler", compiler), ("formatter", formatter), ("runtime", runtime)):
        counts = {}
        branch_groups[name] = {}
        fn(work, counts, branch_groups[name])
        groups[name] = counts
    want = {"compiler": "compiler/", "formatter": "tools/", "runtime": "runtime/"}
    lines = ["# Coverage", "", "Generated by `tests/coverage.py`: line coverage of the compiler, the formatter and the",
             "runtime under the test suite's workloads (see [TESTING.md](TESTING.md)). Lines are Capstan source",
             "lines for the compiler and formatter, through the generated C's `#line` mapping.", "",
             "| File | Lines | Covered | Coverage |", "|---|---|---|---|"]
    detail, summary = [], {}
    for name, counts in groups.items():
        for src in sorted(counts):
            if not src.startswith(want[name]):
                continue
            per = counts[src]
            total, hit = len(per), sum(per.values())
            pct = 100.0 * hit / total if total else 100.0
            summary[src] = pct
            lines.append(f"| `{src}` | {total} | {hit} | {pct:.1f}% |")
            missed = ranges_of(sorted(n for n, h in per.items() if not h))
            if missed:
                detail.append(f"- `{src}`: " + ", ".join(missed))
    lines += ["", "## Lines no test reaches", ""] + detail
    open(os.path.join(ROOT, "docs/COVERAGE.md"), "w").write("\n".join(lines) + "\n")
    shutil.rmtree(work, ignore_errors=True)
    for src, pct in summary.items():
        print(f"  {src:28s} {pct:5.1f}%")
    if check:
        try:
            with open(os.path.join(ROOT, "tests/coverage_floors.txt")) as policy:
                floors = parse_floors(policy)
        except (OSError, ValueError) as exc:
            print(f"invalid coverage policy: {exc}", file=sys.stderr)
            return 2
        low = [f"{s} {summary.get(s, 0):.1f}% < floor {f}%" for s, f in floors.items() if summary.get(s, 0) < f]
        if low:
            print("coverage below floor: " + "; ".join(low))
            return 1
    total = len(summary)
    if not total:
        print("no coverage evidence", file=sys.stderr)
        return 2
    print(f"coverage: {total} files measured; report in docs/COVERAGE.md")
    # Separate evidence: these branches describe instrumented C units, including
    # runtime headers, not unique source-language decisions or MC/DC.
    print("generated-C branch coverage (per instrumented compilation unit):")
    print(json.dumps(branch_groups, sort_keys=True))
    for group, units in branch_groups.items():
        if not any(unit["branches"] for unit in units.values()):
            print(f"no branch evidence for {group}", file=sys.stderr)
            return 2
    report = {
        "schema": 2,
        "workloads": WORKLOADS,
        "revision": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "gcc": subprocess.check_output([GCC, "--version"], text=True).splitlines()[0],
        "gcov": subprocess.check_output([GCOV, "--version"], text=True).splitlines()[0],
        "scope": "generated C compilation units; not Capstan source MC/DC",
        "line_percent_by_file": summary,
        "branch_groups": branch_groups,
    }
    path = os.path.join(ROOT, "build", "coverage-evidence.json")
    with open(path, "w") as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
        stream.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
