#!/usr/bin/env python3
"""Pack what a Mac needs to check the native backend for Macs by itself: see on_a_mac.zsh, which the pack runs.

What each program must say is what it says on x86-64 here. The same sources make the same pack. The programs with actors
and a network connection are built here, as threads_and_network.py has them, and litmus.py's program for the order of
memory accesses, Shroud's window and window.py's writes to shared memory.

Usage: bundle.py ROOT CAPSTANC CAPSTANC-TEST OUT.tar.gz SOURCE...    (the compiler's sources, as the Makefile's SRC)
"""
import gzip
import io
import os
import subprocess
import sys
import tarfile
import tempfile
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import threads_and_network                                                              # noqa: E402
import window                                                                           # noqa: E402


def run(*command, **more):
    done = subprocess.run(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=300, **more)
    return done.returncode, done.stdout


def main():
    root, capstanc, tester, out = (os.path.abspath(a) for a in sys.argv[1:5])
    sources = sys.argv[5:]
    os.chdir(root)
    runtime = "lib/native/rt.cap"
    files = {}

    def add(name, text, mode=0o644):
        files[name] = (text, mode)

    def add_file(name, mode=0o644, at=None):
        with open(at or name, "rb") as f:
            add(name, f.read(), mode)

    with tempfile.TemporaryDirectory() as tmp:
        with open(tmp + "/hello.cap", "w") as f:
            f.write('int main() {\n    println("hello from Capstan");\n    return 7;\n}\n')
        add_file("tests/hello.cap", at=tmp + "/hello.cap")
        shared = []
        for offset in window.OFFSETS:
            shared.append(("shared%d" % offset, [tmp + "/shared%d.cap" % offset]))
            with open(shared[-1][1][0], "w") as f:
                f.write(window.SHARED.replace("OFFSET", str(offset)))
        shroud = ["lib/shroud/" + f for f in sorted(os.listdir("lib/shroud")) if f.endswith(".cap")] + ["examples/shroud/window.cap"]
        for name, made in [("hello", [tmp + "/hello.cap"]), ("capstanc", sources), ("window", shroud)] + shared:
            status, said = run(capstanc, "native", "--macos", "-o", tmp + "/" + name, "--rt", runtime, *made)
            if status != 0:
                print(said.decode("utf-8", "replace"))
                return 1
            add_file(name, 0o755, tmp + "/" + name)

        status, said = run(sys.executable, "-I", "tests/mac/litmus.py", root, capstanc, "--pack", tmp + "/litmus")
        if status != 0:
            print(said.decode("utf-8", "replace"))
            return 1
        add_file("litmus", 0o755, tmp + "/litmus")
        threads_and_network.make(tmp + "/more", capstanc, tester, True)
        for at, _, names in os.walk(tmp + "/more"):
            for f in names:
                path = os.path.join(at, f)
                add_file(os.path.relpath(path, tmp), 0o755 if at.endswith("/programs") else 0o644, path)
        add_file("more/run.pl", at="tests/mac/threads_and_network.pl")

        def expected(name):
            made = tmp + "/" + name.replace("/", "_")
            if run(capstanc, "native", "-o", made, "--rt", runtime, "tests/" + name)[0] != 0:
                return
            os.chmod(made, 0o755)
            env = dict(os.environ, LC_ALL="C")
            env.pop("CAPSTAN_MAX_HEAP", None)
            if name == "runtime/heap_limit.cap":
                env["CAPSTAN_MAX_HEAP"] = "64M"
            status, said = run(made, env=env)
            lines = subprocess.run(["sort"], input=said, stdout=subprocess.PIPE, env=env, check=True).stdout
            add("expected/" + name.replace("/", "_", 1), b"ended with %d\n" % status + lines)
            add_file("tests/" + name)
            os.remove(made)

        with ThreadPoolExecutor(4) as pool:
            list(pool.map(expected, ["mac/registers.cap", "mac/collected.cap"] + [d + "/" + f for d in ("runtime", "accept") for f in sorted(os.listdir("tests/" + d)) if f.endswith(".cap")]))
    add("sources", "\n".join(sources).encode() + b"\n")
    for name in sources + [runtime, "lib/native/rt_mac.cap", "lib/native/rt_mac_window.cap"] + ["lib/seachest/" + f for f in sorted(os.listdir("lib/seachest")) if f.endswith(".cap")]:
        add_file(name)
    for d in ("accept", "runtime"):              # what the tests import from beside them
        for at, _, names in os.walk("tests/" + d):
            for f in names:
                if at != "tests/" + d and f.endswith(".cap"):
                    add_file(os.path.join(at, f))
    for font in ("DejaVuSans-Latin.ttf", "DejaVuSans-Bold-Latin.ttf"):
        add_file("lib/shroud/fonts/" + font)
    add_file("bin/capstan-launch.zsh", 0o755)
    add_file("on_a_mac.zsh", 0o755, "tests/mac/on_a_mac.zsh")
    with open(out, "wb") as raw, gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as packed, tarfile.open(fileobj=packed, mode="w") as tar:
        for name in sorted(files):
            text, mode = files[name]
            info = tarfile.TarInfo("capstan-mac/" + name)
            info.size, info.mode = len(text), mode
            tar.addfile(info, io.BytesIO(text))
    print("%s: %d files, %d tests, %d bytes" % (out, len(files), sum(n.startswith("expected/") for n in files), os.path.getsize(out)))
    return 0


sys.exit(main())
