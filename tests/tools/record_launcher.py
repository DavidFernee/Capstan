#!/usr/bin/env python3
"""Tests bin/capstan-record, the launcher of images that report a record on descriptor 3 (I03).

    record_launcher.py ROOT [CAPSTAN-TEST]

Small C programs play the image: each writes one record, right or wrong, and ends in its own way.
With CAPSTAN-TEST (bin/capstan-test) images built by the native backend's direct profile are run too.
It also checks that bin/capstan-launch keeps descriptor 3 free of directories.
"""
import hashlib
import json
import os
import struct
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

NONE = 0xFFFFFFFF
HEADER = struct.Struct("<8sHHIqQIIII")
TABLE = [(5, b"main"), (9, "é".encode())]


def record(kind=0, code=0, value=0, steps=2, function=NONE, pc=NONE, name=b"", detail=b"", magic=b"CCAMRES\0", version=1):
    return HEADER.pack(magic, version, kind, code, value, steps, function, pc, len(name), len(detail)) + name + detail


def trap(code, name=b"main", detail=b"", **more):
    return record(2, code, **{"function": 0, "pc": 4, "name": name, "detail": detail, **more})


WRITE = "write(3, R, sizeof R);"
CLEAN = """
    struct stat st; char *none = 0;
    if (argc != 1 || environ[0] != none) return 9;
    for (int fd = 4; fd < 4096; fd++) if (fcntl(fd, F_GETFD) != -1) return 10;
    if (fstat(3, &st) || !S_ISREG(st.st_mode) || st.st_size || lseek(3, 0, SEEK_CUR)) return 11;
    if (fcntl(3, F_GETFL) & O_APPEND) return 12;
    if (isatty(0) || isatty(1) || read(0, &st, 1) != 0) return 13;
"""
GOOD = record(value=42)


def c_source(data, body):
    return ("#define _GNU_SOURCE\n#include <fcntl.h>\n#include <signal.h>\n#include <sys/mman.h>\n#include <sys/stat.h>\n"
            "#include <unistd.h>\nextern char **environ;\nstatic unsigned char R[] = {%s};\n"
            "int main(int argc, char **argv) { (void)argc; (void)argv; (void)R; %s return 0; }\n"
            % (",".join(map(str, data)) or "0", body))


def no(category):
    return {"no_result": category}


# label, record, what the program does, the answer
CASES = [
    ("return", GOOD, CLEAN + WRITE, {"result": "return", "value": 42, "steps": 2}),
    ("least value", record(value=-(1 << 63)), WRITE, {"result": "return", "value": -(1 << 63), "steps": 2}),
    ("void return", record(1), WRITE, {"result": "return_void", "steps": 2}),
    ("division trap", trap(2), WRITE,
     {"result": "trap", "code": "division_by_zero", "function": 0, "pc": 4, "detail": "", "steps": 2}),
    ("explicit trap", trap(8, "é".encode(), b"a" * 64, function=1, pc=8), WRITE,
     {"result": "trap", "code": "explicit_trap", "function": 1, "pc": 8, "detail": "a" * 64, "steps": 2}),
    ("steps used up is a result", trap(6, steps=100), WRITE,
     {"result": "trap", "code": "step_limit_exceeded", "function": 0, "pc": 4, "detail": "", "steps": 100}),
    ("record in two writes", GOOD, "write(3, R, 7); write(3, R + 7, sizeof R - 7);",
     {"result": "return", "value": 42, "steps": 2}),
    ("a record and status 76", GOOD, WRITE + "return 76;", no("abnormal_termination")),
    ("a record and status 104", GOOD, WRITE + "return 104;", no("abnormal_termination")),
    ("a record and a signal", GOOD, WRITE + "raise(SIGKILL);", no("abnormal_termination")),
    ("a record, then past the deadline", GOOD, WRITE + "for (;;) pause();", no("abnormal_termination")),
    ("a record, then a loop", GOOD, WRITE + "for (;;) {}", no("abnormal_termination")),
    ("a record, then stopped", GOOD, WRITE + "raise(SIGSTOP);", no("abnormal_termination")),
    ("one byte too many", GOOD, "for (int i = 0; i < 1137; i++) write(3, R, 1);", no("abnormal_termination")),
    ("the kernel's limit, signal ignored", GOOD,
     "signal(SIGXFSZ, SIG_IGN); for (int i = 0; i < 2000; i++) write(3, R, 1);", no("record_framing")),
    ("a writable mapping left in a child", GOOD, WRITE +
     "char *m = mmap(0, 48, 3, MAP_SHARED, 3, 0); int p[2]; pipe(p); if (m != MAP_FAILED && !fork()) { write(p[1], R, 1); pause(); }"
     "read(p[0], R, 1);", no("abnormal_termination")),
    ("nothing written", GOOD, "", no("record_size")),
    ("47 bytes", GOOD[:47], WRITE, no("record_size")),
    ("a byte after the record", GOOD + b"\0", WRITE, no("record_framing")),
    ("a second record after the first", GOOD + GOOD, WRITE, no("record_framing")),
    ("wrong magic", record(magic=b"CCAMRES1"), WRITE, no("record_framing")),
    ("wrong version", record(version=2), WRITE, no("record_framing")),
    ("name of 1,025 bytes", trap(2, b"m" * 1025), WRITE, no("record_framing")),
    ("detail of 65 bytes", trap(8, detail=b"m" * 65), WRITE, no("record_framing")),
    ("unknown kind", record(3), WRITE, no("unsupported_kind")),
    ("void with a value", record(1, value=1), WRITE, no("return_fields")),
    ("return with a code", record(code=1), WRITE, no("return_fields")),
    ("return with a function", record(function=0), WRITE, no("return_fields")),
    ("a code not admitted", trap(3), WRITE, no("trap_fields")),
    ("trap with a value", trap(2, value=1), WRITE, no("trap_fields")),
    ("a detail on division", trap(2, detail=b"x"), WRITE, no("trap_fields")),
    ("trap without a name", trap(2, b""), WRITE, no("trap_fields")),
    ("another function's name", trap(2, "é".encode()), WRITE, no("trap_binding")),
    ("function past the table", trap(2, function=2), WRITE, no("trap_binding")),
    ("counter past the function", trap(2, pc=5), WRITE, no("trap_binding")),
    ("explicit trap without a reason", trap(8), WRITE, no("trap_binding")),
    ("reason outside the grammar", trap(8, detail=b"Bad"), WRITE, no("trap_binding")),
    ("reason with a newline", trap(8, detail=b"bad\n"), WRITE, no("trap_binding")),
    ("no steps for a return", record(steps=0), WRITE, no("step_count")),
    ("more steps than the limit", record(steps=101), WRITE, no("step_count")),
    ("a trap past the limit", trap(2, steps=1 << 63), WRITE, no("step_count")),
]


def main() -> int:
    root = Path(sys.argv[1]).resolve()
    launcher = [sys.executable, "-I", "-S", str(root / "bin/capstan-record")]
    fails = []
    with tempfile.TemporaryDirectory(prefix="capstan-record-") as tmp:
        tmp = Path(tmp)
        table = tmp / "table"
        table.write_text("".join("%d %s\n" % (n, name.hex()) for n, name in TABLE))

        def launch(image, functions=table, steps="100", deadline=()):
            return subprocess.run(launcher + ["--functions", str(functions), "--max-steps", steps, *deadline, str(image)],
                                  capture_output=True, text=True, timeout=60)

        def expect(label, got, image, want):
            code = 1 if "no_result" in want else 0
            want = {**want, "image_sha256": hashlib.sha256(image.read_bytes()).hexdigest()}
            if got.returncode != code or got.stderr or got.stdout.count("\n") != 1 or json.loads(got.stdout) != want:
                fails.append("%s: want %d %r, got %d %r %r" % (label, code, want, got.returncode, got.stdout[:400], got.stderr[-400:]))

        def case(number):
            label, data, body, want = CASES[number]
            image = tmp / ("image%d" % number)
            source = tmp / ("image%d.c" % number)
            source.write_text(c_source(data, body))
            subprocess.run(["cc", "-static", "-w", "-o", str(image), str(source)], check=True, timeout=120)
            late = want == no("abnormal_termination") and ("for (;;)" in body or "SIGSTOP" in body)
            began = time.monotonic()
            expect(label, launch(image, deadline=("--deadline", "300") if late else ("--deadline", "20000")), image, want)
            if late and not 0.3 <= time.monotonic() - began < 10:
                fails.append("%s: the deadline of 0.3 s took %.1f s" % (label, time.monotonic() - began))

        with ThreadPoolExecutor(os.cpu_count() or 2) as pool:
            list(pool.map(case, range(len(CASES))))

        good = tmp / "image0"
        text = tmp / "text"
        text.write_text("not a program\n")
        bad_table = tmp / "bad"
        bad_table.write_text("5 6d61696\n")
        for label, got in (("not a program", launch(text)), ("no image", launch(tmp / "missing")),
                           ("malformed table", launch(good, bad_table)), ("no table", launch(good, tmp / "missing")),
                           ("steps over the limit", launch(good, steps="10000001")), ("no deadline", launch(good, deadline=("--deadline", "0")))):
            if got.returncode != 2 or got.stdout or not got.stderr.startswith("capstan-record: "):
                fails.append("%s: want status 2 and a reason, got %d %r %r" % (label, got.returncode, got.stdout, got.stderr[-300:]))

        # bin/capstan-launch: with descriptor 3 closed or given, no directory is ever there.
        show = ("import os\nprint(os.environ['CAPSTAN_PREOPENS'].split(';')[1])\n"
                "try: print(os.fstat(3).st_ino)\nexcept OSError: print('closed')")
        command = [sys.executable, "-I", "-S", str(root / "bin/capstan-launch"), "--command-words", "3", sys.executable, "-c", show, "."]
        spare = os.open(table, os.O_RDONLY)
        try:
            for label, redirect, want in (("closed", "3>&-", "closed"), ("given", "3<&%d" % spare, str(os.fstat(spare).st_ino))):
                got = subprocess.run(["bash", "-c", 'exec "$@" ' + redirect, "launch", *command], capture_output=True, text=True,
                                     pass_fds=(spare,), cwd=tmp, timeout=60)
                lines = got.stdout.splitlines()
                numbers = [int(entry.split(":")[2]) for entry in lines[0].split(",")] if len(lines) == 2 else [0]
                if min(numbers) < 4 or lines[1] != want:
                    fails.append("capstan-launch with descriptor 3 %s: %r %r" % (label, got.stdout, got.stderr[-300:]))
        finally:
            os.close(spare)

        built = 0
        if len(sys.argv) > 2:
            whole = tmp / "whole"
            whole.write_text("252 %s\n" % b"main".hex())
            programs = (
                ("built: return", "int main() { return 42; }\n", 2, {"result": "return", "value": 42, "steps": 2}),
                ("built: out of steps", "int main() { int n = 0; while (n < 1000) { n += 1; } return n; }\n", 50, {"result": "trap", "code": "step_limit_exceeded"}),
                ("built: division", "int main() { int z = 0; return 1 / z; }\n", 50, {"result": "trap", "code": "division_by_zero"}))

            def build(number):
                label, source, steps, want = programs[number]
                name = "built%d" % number
                (tmp / (name + ".cap")).write_text(source)
                made = subprocess.run([str(Path(sys.argv[2]).resolve()), "native", "--direct", "--strict", "--root", str(tmp), "--direct-record",
                                       "--direct-steps", str(steps), name + ".cap", "-o", str(tmp / name)],
                                      cwd=tmp, capture_output=True, text=True, timeout=300)
                if made.returncode != 0:
                    fails.append("%s: not built: %s" % (label, (made.stdout + made.stderr)[-400:]))
                    return
                got = launch(tmp / name, whole, str(steps))
                answer = json.loads(got.stdout or "{}")
                if got.returncode != 0 or any(answer.get(k) != v for k, v in want.items()):
                    fails.append("%s: want %r, got %d %r %r" % (label, want, got.returncode, got.stdout, got.stderr[-300:]))

            with ThreadPoolExecutor(os.cpu_count() or 2) as pool:
                list(pool.map(build, range(len(programs))))
            built = len(programs)
    if fails:
        print("\n".join(fails[:20]))
        return 1
    print("capstan-record: %d records and endings, %d built images, 6 launcher refusals; capstan-launch keeps descriptor 3 free of directories"
          % (len(CASES), built))
    return 0


if __name__ == "__main__":
    sys.exit(main())
