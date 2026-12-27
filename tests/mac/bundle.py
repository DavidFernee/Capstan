#!/usr/bin/env python3
"""Pack what a Mac needs to check the native backend for Macs by itself: see on_a_mac.zsh, which the pack runs.

What each program must say is what it says on x86-64 here. The same sources make the same pack.

Usage: bundle.py ROOT CAPSTANC OUT.tar.gz SOURCE...    (the compiler's sources, as the Makefile's SRC)
"""
import gzip
import io
import os
import subprocess
import sys
import tarfile
import tempfile
from concurrent.futures import ThreadPoolExecutor


def run(*command, **more):
    done = subprocess.run(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=300, **more)
    return done.returncode, done.stdout


def main():
    root, capstanc, out, sources = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), os.path.abspath(sys.argv[3]), sys.argv[4:]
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
        for name, made in (("hello", [tmp + "/hello.cap"]), ("capstanc", sources)):
            status, said = run(capstanc, "native", "--macos", "-o", tmp + "/" + name, "--rt", runtime, *made)
            if status != 0:
                print(said.decode("utf-8", "replace"))
                return 1
            add_file(name, 0o755, tmp + "/" + name)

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
    for name in sources + [runtime, "lib/native/rt_mac.cap"] + ["lib/seachest/" + f for f in sorted(os.listdir("lib/seachest")) if f.endswith(".cap")]:
        add_file(name)
    for d in ("accept", "runtime"):              # what the tests import from beside them
        for at, _, names in os.walk("tests/" + d):
            for f in names:
                if at != "tests/" + d and f.endswith(".cap"):
                    add_file(os.path.join(at, f))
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
