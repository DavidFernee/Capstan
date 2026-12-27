#!/usr/bin/env python3
"""bin/capstan-launch.zsh gives a program what bin/capstan-launch gives it: the same arguments, the same variable
CAPSTAN_PREOPENS (but for the process and the numbers of the descriptors), and descriptors open on the same
directories. The argument lists below are followed by random ones of any bytes.

Usage: launch.py ROOT. Exits with 0 if all is well, 1 if not, 3 if zsh is not installed.
"""
import os
import random
import shutil
import subprocess
import sys
import tempfile

SHOW = r'''
import os, sys
value = os.environb.get(b"CAPSTAN_PREOPENS")
print([os.fsencode(a) for a in sys.argv[1:]])
if value is None:
    print(None)
else:
    head, rest = value.split(b";")
    pid, digest = head.split(b":")
    entries = [e.split(b":") for e in rest.split(b",")]
    known = {}
    print(int(pid) == os.getpid(), digest, [(i, k, known.setdefault(f, len(known)), os.fstat(int(f))[:3]) for i, k, f in entries], min(int(e[2]) for e in entries) > 2)
'''


def main():
    root = os.path.abspath(sys.argv[1])
    if not shutil.which("zsh"):
        print("zsh is not installed")
        return 3
    rng = random.Random(1)
    with tempfile.TemporaryDirectory() as tmp:
        show = os.path.join(tmp, "show.py")
        with open(show, "w") as f:
            f.write(SHOW)
        os.makedirs(os.path.join(tmp, "a dir", "-x", "*"))
        os.makedirs(os.path.join(tmp, "caf\u00e9"))
        os.makedirs(os.path.join(os.fsencode(tmp), b"by\xff\xfete"))
        os.mkfifo(os.path.join(tmp, "pipe"))
        os.symlink("a dir", os.path.join(tmp, "link"))
        open(os.path.join(tmp, "file"), "w").close()
        lists = [[], [b""], [b"file"], [b"./file"], [b"a dir"], [b"a dir/"], [b"a dir/-x/*"], [b"/"], [b"//"], [b"."], [b".."], [b"link"], [b"link/-x"],
                 [b"pipe"], [b"missing/file"], [b"caf\xc3\xa9/x"], [b"by\xff\xfete/y", b"by\xff\xfete"], [b"-n", b"--", b"-"], [b"~", b"$HOME", b"`x`", b"=ls"],
                 [b"x" * 4096], [b"x" * 4097], [b"/tmp/" + b"y" * 300, b"/tmp/z", b"/tmp"], [b"a\nb", b"\t", b" "], [b"--command-words", b"3"], [b"a" * n for n in range(20)]]
        for _ in range(40):
            lists.append([bytes(rng.choice(b"/.a d\xff\x80\x01~*%\\'\"") if rng.random() < 0.7 else rng.randrange(1, 256) for _ in range(rng.randrange(12)))
                          for _ in range(rng.randrange(1, 6))])
        python = [sys.executable, "-I", "-S", os.path.join(root, "bin", "capstan-launch")]
        zsh = ["zsh", "-f", os.path.join(root, "bin", "capstan-launch.zsh")]
        env = dict(os.environ, CAPSTAN_PREOPENS="left over")
        for args in lists:
            said = []
            for launcher in (python, zsh):
                done = subprocess.run(launcher + ["--command-words", "3", sys.executable, "-I", show] + args, cwd=tmp, env=env,
                                      stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60)
                said.append((done.returncode, done.stdout))
            if said[0] != said[1]:
                print("%r:\n%r\n%r" % (args, said[0], said[1]))
                return 1
        for wrong in ([], ["--command-words"], ["--command-words", "0"], ["--command-words", "17", "x"], ["--command-words", "2", "x"], ["/no/such/program"]):
            codes = [subprocess.run(launcher + wrong, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60).returncode
                     for launcher in (python, zsh)]
            if codes != [126, 126]:
                print("%r: %r" % (wrong, codes))
                return 1
    print("the launcher in zsh passes what the one in Python does, for %d command lines" % len(lists))
    return 0


sys.exit(main())
