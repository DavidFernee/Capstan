#!/usr/bin/env python3
"""Pack Capstan for a Mac with Apple's own processor, on any machine: the compiler, the formatter, the language server,
the standard library and the commands, with a script that installs them (install.zsh). The same sources make the same
pack.

Usage: pack.py ROOT CAPSTANC OUTDIR [--address URL] --lsp SOURCE... --compiler SOURCE...
Writes OUTDIR/capstan-macos-arm64.tar.gz and OUTDIR/install.zsh, which takes only that very pack. URL is where the pack
can be fetched from. The sources are the Makefile's LSP_SRC and SRC (`make mac-pack` passes them).
"""
import argparse
import gzip
import hashlib
import io
import os
import re
import subprocess
import sys
import tarfile
import tempfile

PACK = "capstan-macos-arm64.tar.gz"


def main():
    parser = argparse.ArgumentParser()
    for name in ("root", "capstanc", "outdir"):
        parser.add_argument(name, type=os.path.abspath)
    parser.add_argument("--address", default="")
    parser.add_argument("--lsp", nargs="+", required=True)
    parser.add_argument("--compiler", nargs="+", required=True)
    given = parser.parse_args()
    if given.address and not re.fullmatch(r"https://[A-Za-z0-9._~/%-]+", given.address):
        sys.exit("pack.py: the address must be a plain https address")
    os.chdir(given.root)
    os.makedirs(given.outdir, exist_ok=True)
    files = {}

    def add(name, at, mode=0o644):
        with open(at, "rb") as f:
            files[name] = (f.read(), mode)

    with tempfile.TemporaryDirectory() as tmp:
        for name, sources in (("capstanc", given.compiler), ("capstanfmt", ["tools/fmt.cap"]), ("capstan-lsp", given.lsp)):
            done = subprocess.run([given.capstanc, "native", "--macos", "-o", tmp + "/" + name, "--rt", "lib/native/rt.cap", *sources],
                                  stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            if done.returncode != 0:
                sys.exit("pack.py: %s was not built\n%s" % (name, done.stdout.decode("utf-8", "replace")))
            add("libexec/" + name, tmp + "/" + name, 0o755)
    add("bin/capstan", "tools/mac/capstan.zsh", 0o755)
    add("bin/capstan-launch", "bin/capstan-launch.zsh", 0o755)
    for name in ["lib/native/rt.cap", "lib/native/rt_mac.cap", "lib/native/rt_mac_window.cap", "LICENSE", "NOTICE"] + ["lib/std/" + f for f in sorted(os.listdir("lib/std")) if f.endswith(".cap")]:
        add(name, name)
    # what install.zsh knows an installed Capstan by
    files["capstan-pack"] = ("".join("%s  %s\n" % (hashlib.sha256(files[n][0]).hexdigest(), n) for n in sorted(files)).encode(), 0o644)

    raw = io.BytesIO()
    with gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as packed, tarfile.open(fileobj=packed, mode="w", format=tarfile.USTAR_FORMAT) as tar:
        for name in sorted(files):
            text, mode = files[name]
            info = tarfile.TarInfo("capstan/" + name)
            info.size, info.mode = len(text), mode
            tar.addfile(info, io.BytesIO(text))
    digest = hashlib.sha256(raw.getvalue()).hexdigest()
    with open(os.path.join(given.outdir, PACK), "wb") as f:
        f.write(raw.getvalue())
    with open("tools/mac/install.zsh", encoding="utf-8") as f:
        script = f.read()
    for mark, value in (("@SHA256@", digest), ("@ADDRESS@", given.address)):
        if script.count(mark) != 1:
            sys.exit("pack.py: install.zsh must have %s once" % mark)
        script = script.replace(mark, value)
    install = os.path.join(given.outdir, "install.zsh")
    with open(install, "w", encoding="utf-8") as f:
        f.write(script)
    os.chmod(install, 0o755)
    print("%s: %d files, %d bytes, SHA-256 %s" % (PACK, len(files), len(raw.getvalue()), digest))


main()
