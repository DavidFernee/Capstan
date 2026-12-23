#!/usr/bin/env python3
"""`capstan debug` and `capstan profile` leave ASLR and DEP on and run through the launcher.

  python3 -I tests/tools/debug_profile.py ROOT

The exact command line each builds (--dry-run) is checked everywhere, with no debugger needed:
gdb with randomisation switched back on (before and after its init files) and bin/capstan-launch
as its exec-wrapper; lldb with target.disable-aslr false; perf record running the launcher. No
command line may contain anything that turns randomisation off. Where gdb is installed (Linux),
`capstan debug --batch` must also run tests/tools/debug_target.cap to completion: its arguments
unchanged, the directory its first argument names passed already open, its exit status returned,
and the inferior's personality without ADDR_NO_RANDOMIZE; a C program that crashes must give a
backtrace and status 128 + SIGSEGV. The same probe runs under lldb where it is installed. A
missing tool is printed as a skip with its reason. Lines starting `skip` are skips; the last line
sums up.
"""
from __future__ import annotations

import os
import platform
import plistlib
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[2]).resolve()
CAPSTAN = str(ROOT / "bin" / "capstan")
LAUNCH = str(ROOT / "bin" / "capstan-launch")
FORBIDDEN = ("disable-randomization on", "disable-aslr true", "setarch", "ADDR_NO_RANDOMIZE", "personality")


def capstan(*args: str, timeout: float = 300, env: dict | None = None, stdin: str | None = None) -> subprocess.CompletedProcess:
    return subprocess.run([CAPSTAN, *args], capture_output=True, text=True, timeout=timeout, env=env,
                          input=stdin, stdin=None if stdin is not None else subprocess.DEVNULL)


def main() -> int:
    failures: list[str] = []
    notes: list[str] = []
    passed = 0
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        prog = tmp / "prog"
        prog.write_text("#!/bin/sh\nexit 0\n")
        prog.chmod(0o755)
        args = ["dir/", "two words", "it's"]
        wrapper = f"set exec-wrapper 'python3' -I -S '{LAUNCH}'"
        expected = {
            "gdb": ["gdb", "-q", "-iex", "set disable-randomization off", "-iex", "set startup-with-shell on",
                    "-ex", "set disable-randomization off", "-ex", wrapper, "--args", str(prog), *args],
            "gdb --batch": None,   # checked below: the same, with -nx -batch -x FILE before --args
            "lldb": ["lldb", "-O", "settings set target.disable-aslr false", "--", str(prog), *args],
        }
        for name, want in expected.items():
            extra = ["--batch"] if "batch" in name else []
            dbg = ["--debugger", name.split()[0]]
            r = capstan("debug", "--dry-run", *extra, *dbg, str(prog), "--", *args)
            if r.returncode != 0:
                failures.append(f"debug --dry-run ({name}): status {r.returncode}: {r.stderr.strip()}")
                continue
            got = shlex.split(r.stdout)
            for word in FORBIDDEN:
                if any(word in w for w in got):
                    failures.append(f"debug ({name}) command line contains {word!r}: {r.stdout.strip()}")
            if want is None:
                i = got.index("--args") if "--args" in got else -1
                head = expected["gdb"][:expected["gdb"].index("--args")]
                if i < 0 or got[:len(head)] != head or got[len(head):len(head) + 3][:2] != ["-nx", "-batch"] \
                        or got[len(head) + 2] != "-x" or got[i:] != ["--args", str(prog), *args]:
                    failures.append(f"debug --batch (gdb) built {got}")
                else:
                    passed += 1
            elif got != want:
                failures.append(f"debug ({name}) built {got}, expected {want}")
            else:
                passed += 1
        data = tmp / "out.data"
        r = capstan("profile", "--dry-run", "-o", str(data), str(prog), "--", *args)
        want_lines = [["perf", "record", "-g", "-o", str(data), "--", "python3", "-I", "-S", LAUNCH, str(prog), *args],
                      ["perf", "report", "-i", str(data)]]
        if platform.system() != "Linux":
            if r.returncode != 2 or "not yet supported" not in r.stderr:
                failures.append(f"profile on {platform.system()}: expected a clear refusal, got {r.returncode}: {r.stderr.strip()}")
            else:
                passed += 1
        elif [shlex.split(line) for line in r.stdout.splitlines()] != want_lines or r.returncode != 0:
            failures.append(f"profile built {r.stdout.strip()!r} (status {r.returncode}), expected {want_lines}")
        else:
            passed += 1

        # Options in the wrong place are refused, not ignored.
        for argv, why in ((["run", "--batch", str(prog)], "--batch outside debug"),
                          (["build", "--dry-run", str(prog)], "--dry-run outside debug and profile"),
                          (["debug", "--debugger", "dbx", str(prog)], "an unknown debugger"),
                          (["debug", "-o", "x", str(prog)], "-o for debug"),
                          (["debug", str(tmp / "missing")], "a program that does not exist"),
                          (["debug"], "no program")):
            r = capstan(*argv)
            if r.returncode != 2:
                failures.append(f"{why}: status {r.returncode}, expected 2")
            else:
                passed += 1

        # --dry-run compiles nothing: a .cap file that does not even parse is not looked at.
        bad = tmp / "bad.cap"
        bad.write_text("int main( {\n")
        r = capstan("debug", "--dry-run", "--debugger", "gdb", str(bad), "--", "x")
        lines = [ln for ln in r.stdout.splitlines() if not ln.startswith("#")]
        if r.returncode != 0 or not r.stdout.startswith("# PROGRAM: built from") or \
                [shlex.split(ln) for ln in lines] != [expected["gdb"][:expected["gdb"].index("--args")] + ["--args", "PROGRAM", "x"]]:
            failures.append(f"debug --dry-run on a .cap file compiled it or printed {r.stdout!r} (status {r.returncode}): {r.stderr.strip()}")
        else:
            passed += 1
        # lldb --batch reads no init file (-x), as gdb's batch file runs with -nx.
        r = capstan("debug", "--dry-run", "--batch", "--debugger", "lldb", str(prog))
        got = shlex.split(r.stdout)
        if r.returncode != 0 or got[:4] != ["lldb", "-O", "settings set target.disable-aslr false", "-x"] or "--batch" not in got:
            failures.append(f"debug --batch (lldb) built {got}")
        else:
            passed += 1

        # Real runs, where the debugger is installed. In CI on Linux gdb must be there
        # (ci.yml installs it for this shard), so its absence fails instead of skipping.
        tools_dir = ROOT / "tests" / "tools"
        # A hostile home: init files that turn randomisation off. Batch runs read none of them.
        home = tmp / "home"
        home.mkdir()
        (home / ".gdbinit").write_text("set disable-randomization on\ndefine hook-run\nset disable-randomization on\nend\n")
        (home / ".lldbinit").write_text("settings set target.disable-aslr true\ncommand unalias run\n"
                                        "command alias run process launch --disable-aslr true --\n")
        hostile = dict(os.environ, HOME=str(home), XDG_CONFIG_HOME=str(home))
        if platform.system() == "Linux" and shutil.which("gdb"):
            d = tmp / "d"
            d.mkdir()
            r = capstan("debug", "--batch", str(tools_dir / "debug_target.cap"), "--", str(d), "a b'*")
            out = r.stdout + r.stderr
            written = d / "written.txt"
            if r.returncode != 3:
                failures.append(f"debug --batch: status {r.returncode}, expected the program's 3: {out[-600:]}")
            elif "second argument: 5 bytes" not in out or "directory: true" not in out or not written.is_file():
                failures.append(f"debug --batch: arguments or directory not passed: {out[-600:]}")
            elif "virtual address space is off" not in out:
                failures.append(f"debug --batch: gdb did not report randomisation on: {out[-600:]}")
            else:
                passed += 1
            # Randomisation is on in the program itself, also with a hostile home: the program
            # reads its own /proc/self/personality, beneath the directory the launcher passed.
            if Path("/proc/self/personality").exists():
                for label, env in (("", None), (" with a hostile home", hostile)):
                    r = capstan("debug", "--batch", str(tools_dir / "read_arg_file.cap"), "--", "/proc/self/personality", env=env)
                    words = [ln[:8] for ln in r.stdout.splitlines() if len(ln) >= 8 and all(c in "0123456789abcdef" for c in ln[:8])]
                    if r.returncode != 0 or not words or int(words[0], 16) & 0x0040000:
                        failures.append(f"debug --batch{label}: the program's personality is {words} (status {r.returncode}); ADDR_NO_RANDOMIZE must be clear: {(r.stdout + r.stderr)[-400:]}")
                    else:
                        passed += 1
            # A stop on a signal (runaway recursion reaching the stack guard) gives a backtrace
            # and 128 + SIGSEGV.
            r = capstan("debug", "--batch", str(tools_dir / "debug_crash.cap"))
            if r.returncode != 139 or "#0" not in r.stdout + r.stderr:
                failures.append(f"debug --batch on a crash: status {r.returncode}, expected 139 with a backtrace")
            else:
                passed += 1
        elif platform.system() == "Linux" and os.environ.get("CI"):
            failures.append("debug --batch under gdb: gdb is not installed, and CI is set (ci.yml installs it on Linux)")
        else:
            notes.append("skip  debug --batch under gdb: gdb is not installed (the command line is checked above)")
        if platform.system() == "Linux" and shutil.which("lldb"):
            # Under lldb no directory is passed (decision 14): the program gets none and says so.
            for label, env in (("", None), (" with a hostile home", hostile)):
                r = capstan("debug", "--batch", "--debugger", "lldb", str(tools_dir / "debug_target.cap"), "--", str(tmp), "x", env=env)
                out = r.stdout + r.stderr
                if r.returncode != 3 or "directory: none" not in out or "target.disable-aslr (boolean) = false" not in out:
                    failures.append(f"debug --batch --debugger lldb{label}: status {r.returncode}: {out[-600:]}")
                else:
                    passed += 1
        else:
            notes.append("skip  debug --batch under lldb: lldb is not installed here (the command line is checked above)")
        # Interactive use reads the init files. A hostile one can turn randomisation off again
        # (gdb: a hook-run; lldb: run aliased to launch with ASLR disabled), and then the
        # program's own start-up check is the backstop: it refuses to run, status 104.
        built = tmp / "built"
        if capstan("build", "-o", str(built), str(tools_dir / "debug_target.cap")).returncode != 0:
            failures.append("capstan build of debug_target.cap failed")
        else:
            if platform.system() == "Linux" and shutil.which("gdb"):
                r = capstan("debug", str(built), "--", str(tmp), "x", env=hostile, stdin="run\nprint $_exitcode\nquit\n")
                out = r.stdout + r.stderr
                if "= 104" not in out or "refusing to run" not in out:
                    failures.append(f"interactive gdb with a hostile ~/.gdbinit: the program was not refused (104): {out[-600:]}")
                else:
                    passed += 1
            if shutil.which("lldb") and platform.system() in ("Linux", "Darwin"):
                r = capstan("debug", "--debugger", "lldb", str(built), "--", str(tmp), "x", env=hostile,
                            stdin="script lldb.debugger.SetAsync(False)\nrun\nquit\n")
                out = r.stdout + r.stderr
                if "status = 104" not in out or "refusing to run" not in out:
                    failures.append(f"interactive lldb with a hostile ~/.lldbinit: the program was not refused (104): {out[-600:]}")
                else:
                    passed += 1
        # A ready-built ET_EXEC is checked as a native image only if it is one: a native
        # executable is started; a C program linked -static -no-pie is refused before it starts.
        if platform.system() == "Linux" and platform.machine() == "x86_64" and shutil.which("gdb"):
            nat = tmp / "nat"
            r = subprocess.run([CAPSTAN, "native", "--x64", "-o", str(nat), "tests/tools/read_arg_file.cap"], cwd=ROOT,
                               capture_output=True, text=True)
            if r.returncode != 0:
                failures.append(f"capstan native --x64 failed: {r.stderr.strip()[-300:]}")
            else:
                r = capstan("debug", "--batch", str(nat), "--", "/proc/self/personality")
                if r.returncode != 0 or not r.stdout.lstrip().startswith(("Disabling", "0")) or "00000000" not in r.stdout:
                    failures.append(f"debug --batch of a native executable: status {r.returncode}: {(r.stdout + r.stderr)[-400:]}")
                else:
                    passed += 1
            if shutil.which("musl-gcc"):
                (tmp / "nopie.c").write_text("int main(void) { return 0; }\n")
                nopie = tmp / "nopie"
                if subprocess.run(["musl-gcc", "-static", "-no-pie", str(tmp / "nopie.c"), "-o", str(nopie)]).returncode == 0:
                    r = capstan("debug", "--batch", str(nopie))
                    if r.returncode != 1 or "not started" not in r.stderr:
                        failures.append(f"debug of a -static -no-pie C program: status {r.returncode}, expected a refusal before it starts: {r.stderr[-300:]}")
                    else:
                        passed += 1
        # Decision 15: get-task-allow is for `capstan debug` builds on macOS only. The entitlements
        # file grants exactly that; bin/capstan names it once, in the debug and profile command;
        # and on macOS a `capstan build` output does not carry it while a debug build runs under lldb.
        ent = ROOT / "tools" / "debug-entitlements.plist"
        try:
            granted = plistlib.loads(ent.read_bytes())
        except (OSError, plistlib.InvalidFileException) as e:
            granted = f"unreadable: {e}"
        driver = (ROOT / "bin" / "capstan").read_text()
        case = driver[driver.index("  debug|profile)"):driver.index("  check)")]
        if granted != {"com.apple.security.get-task-allow": True}:
            failures.append(f"tools/debug-entitlements.plist grants {granted}, expected only get-task-allow")
        elif driver.count("debug-entitlements.plist") != 1 or "debug-entitlements.plist" not in case:
            failures.append("bin/capstan must name tools/debug-entitlements.plist once, in the debug command only")
        else:
            passed += 1
        if platform.system() == "Darwin" and shutil.which("codesign"):
            built = tmp / "built-mac"
            r = capstan("build", "-o", str(built), str(tools_dir / "debug_target.cap"))
            shown = subprocess.run(["codesign", "-d", "--entitlements", "-", str(built)], capture_output=True, text=True)
            if r.returncode != 0 or not built.exists():
                failures.append(f"capstan build on macOS failed: {r.stderr.strip()[-300:]}")
            elif "get-task-allow" in shown.stdout + shown.stderr:
                failures.append("a capstan build output carries get-task-allow; only capstan debug builds may")
            else:
                passed += 1
                # Signed by hand with entitlements: get-task-allow passes the check only as a debug
                # build; an entitlement that switches a protection off never does.
                check = ROOT / "tools" / "aslr_dep_check.py"
                bad_ent = tmp / "bad.plist"
                bad_ent.write_bytes(plistlib.dumps({"com.apple.security.get-task-allow": True,
                                                    "com.apple.security.cs.allow-unsigned-executable-memory": True}))
                for ents, flag, accept in ((ent, [], False), (ent, ["--debug-build"], True), (bad_ent, ["--debug-build"], False)):
                    signed = tmp / "signed"
                    signed.write_bytes(built.read_bytes())
                    signed.chmod(0o755)
                    sg = subprocess.run(["codesign", "-s", "-", "-o", "runtime", "--entitlements", str(ents), "-f", str(signed)],
                                        capture_output=True, text=True)
                    r = subprocess.run([sys.executable, "-I", "-S", str(check), *flag, str(signed)], capture_output=True, text=True)
                    if sg.returncode != 0 or (r.returncode == 0) != accept:
                        failures.append(f"aslr_dep_check {' '.join(flag)} on a build signed with {ents.name}: status {r.returncode} "
                                        f"(codesign {sg.returncode}): {(r.stderr + sg.stderr).strip()[-300:]}")
                    else:
                        passed += 1
            if shutil.which("lldb"):
                r = capstan("debug", "--batch", str(tools_dir / "debug_target.cap"), "--", str(tmp), "x")
                if r.returncode != 3 or "directory: none" not in r.stdout + r.stderr:
                    failures.append(f"capstan debug --batch under lldb on macOS: status {r.returncode}: {(r.stdout + r.stderr)[-600:]}")
                else:
                    passed += 1
        if not shutil.which("perf"):
            notes.append("skip  profile under perf: perf is not installed (the command line is checked above)")

    for n in notes:
        print(n)
    if failures:
        print("\n".join(failures))
        return 1
    print(f"capstan debug and profile: {passed} checks; randomisation left on, the launcher in between, statuses returned")
    return 0


if __name__ == "__main__":
    sys.exit(main())
