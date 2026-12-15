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


def capstan(*args: str, timeout: float = 300) -> subprocess.CompletedProcess:
    return subprocess.run([CAPSTAN, *args], capture_output=True, text=True, timeout=timeout)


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

        # Real runs, where the debugger is installed.
        if platform.system() == "Linux" and shutil.which("gdb"):
            d = tmp / "d"
            d.mkdir()
            r = capstan("debug", "--batch", str(ROOT / "tests" / "tools" / "debug_target.cap"), "--", str(d), "a b'*")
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
            if Path("/proc/self/personality").exists() and shutil.which("cat"):
                r = capstan("debug", "--batch", shutil.which("cat"), "--", "/proc/self/personality")
                lines = [ln for ln in r.stdout.splitlines() if len(ln) == 8 and all(c in "0123456789abcdef" for c in ln)]
                if r.returncode != 0 or not lines or int(lines[0], 16) & 0x0040000:
                    failures.append(f"debug --batch: the inferior's personality is {lines} (status {r.returncode}); ADDR_NO_RANDOMIZE must be clear")
                else:
                    passed += 1
            cc = os.environ.get("CC", "cc")
            crash = tmp / "crash"
            (tmp / "crash.c").write_text("int main(void) { volatile int *p = 0; return *p; }\n")
            if subprocess.run(shlex.split(cc) + ["-g", str(tmp / "crash.c"), "-o", str(crash)]).returncode == 0:
                r = capstan("debug", "--batch", str(crash))
                if r.returncode != 139 or "#0" not in r.stdout + r.stderr:
                    failures.append(f"debug --batch on a crash: status {r.returncode}, expected 139 with a backtrace")
                else:
                    passed += 1
            else:
                notes.append(f"skip  crash backtrace: {cc} cannot build the stand-in")
        else:
            notes.append("skip  debug --batch under gdb: gdb is not installed (the command line is checked above)")
        if platform.system() == "Linux" and shutil.which("lldb") and Path("/proc/self/personality").exists():
            r = capstan("debug", "--batch", "--debugger", "lldb", shutil.which("cat"), "--", "/proc/self/personality")
            lines = [ln for ln in r.stdout.splitlines() if len(ln) == 8 and all(c in "0123456789abcdef" for c in ln)]
            if r.returncode != 0 or not lines or int(lines[0], 16) & 0x0040000:
                failures.append(f"debug --batch --debugger lldb: personality {lines} (status {r.returncode}); ADDR_NO_RANDOMIZE must be clear")
            else:
                passed += 1
        else:
            notes.append("skip  debug --batch under lldb: lldb is not installed here (the command line is checked above)")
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
