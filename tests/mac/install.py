#!/usr/bin/env python3
"""The Mac's install script and its `capstan` command (tools/mac/), without a Mac: the zsh scripts themselves, with
`uname` and `sw_vers` answering as a Mac does and programs built for this machine in place of the Mac's. That the Mac's
own programs work is for mac.py and on_a_mac.zsh to say.

Usage: install.py ROOT. Prints one line; exits with 0 if all is well, 1 if not, 3 if zsh is not installed.
"""
import os
import shutil
import stat
import subprocess
import sys
import tempfile

# Stands for the compiler, both where the pack is made and in the pack: it builds for this machine instead. build/capstanc
# opens the directories again, since what bin/capstan-launch.zsh passed is bound to the words it was given.
COMPILER = """#!/bin/sh
for word; do
  shift
  case $word in --macos) ;; --tests) tests=1 ;; *) set -- "$@" "$word" ;; esac
done
if [ "$tests" ]; then
  while [ "$1" != -o ]; do shift; done
  exec cp "%s" "$2"
fi
exec "%s" "$@"
"""
# Stands for a program made to run its tests (mac.py has a real one).
TESTS = """#!/bin/sh
case ${CAPSTAN_TEST-list} in list) printf 'one * two\\nthe -n second\\nlast\\n' ;; 0) echo hello ;; 1) echo why >&2; exit 101 ;; 2) ;; *) exit 9 ;; esac
"""


def main():
    root = os.path.abspath(sys.argv[1])
    if not shutil.which("zsh"):
        print("zsh is not installed")
        return 3
    wrong = []
    with tempfile.TemporaryDirectory() as tmp:
        tmp = os.path.realpath(tmp)

        def script(path, text):
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w") as f:
                f.write(text)
            os.chmod(path, 0o755)

        def mac(system="Darwin", machine="arm64", version="27.2.1"):
            script(tmp + "/fake/uname", '#!/bin/sh\ncase $1 in -s) echo %s ;; -m) echo %s ;; esac\n' % (system, machine))
            script(tmp + "/fake/sw_vers", "#!/bin/sh\necho %s\n" % version)

        env = dict(os.environ, HOME=tmp + "/home", PATH=tmp + "/fake:" + os.environ["PATH"], TMPDIR=tmp + "/tmp")
        env.pop("CAPSTAN_HOME", None)
        for d in ("home", "tmp", "work"):
            os.mkdir(tmp + "/" + d)

        def run(*command, **more):
            if "/" in command[0] and not os.path.exists(os.path.join(tmp + "/work", command[0])):
                return 127, command[0] + " is not there"
            done = subprocess.run(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=170,
                                  env=dict(env, **more), cwd=tmp + "/work")
            return done.returncode, done.stdout.decode("utf-8", "replace")

        def expect(what, got, status, *words):
            if got[0] != status or not all(w in got[1] for w in words):
                wrong.append("%s: ended with %d and said: %s" % (what, got[0], got[1][-400:]))

        def nothing_left(what):
            left = [n for n in os.listdir(tmp + "/home") if n.startswith(".capstan-new")] + os.listdir(tmp + "/tmp")
            if left:
                wrong.append("%s left %s behind" % (what, left))

        # The pack: pack.py asks the "compiler" for three programs; the compiler's is the stand-in, the others are real.
        script(tmp + "/stand-in", COMPILER % (tmp + "/tests", root + "/build/capstanc"))
        script(tmp + "/tests", TESTS)
        script(tmp + "/packer", """#!/bin/sh
case " $* " in
  *" -o "*"/capstanc "*) cp "%s/stand-in" "$4" ;;
  *) for word; do shift; case $word in --macos) ;; *) set -- "$@" "$word" ;; esac; done; exec "%s/build/capstanc" "$@" ;;
esac
""" % (tmp, root))
        out = tmp + "/out"
        done = run(sys.executable, "-I", root + "/tools/mac/pack.py", root, tmp + "/packer", out, "--lsp", "tests/runtime/heap_limit.cap", "--compiler", "none")
        if done[0] != 0:
            print("the pack was not made: " + done[1])
            return 1
        pack, install, home = out + "/capstan-macos-arm64.tar.gz", out + "/install.zsh", tmp + "/home/.capstan"

        # what is refused, before anything is written
        for system, machine, version, word in (("Linux", "arm64", "27.2.1", "Apple's own"), ("Darwin", "x86_64", "27.2.1", "Apple's own"), ("Darwin", "arm64", "12.7", "macOS 13")):
            mac(system, machine, version)
            expect("%s %s %s" % (system, machine, version), run(install, pack), 1, word)
        mac()
        expect("no pack and no address", run(install), 1, "name the pack")
        with open(pack, "rb") as f:
            changed = bytearray(f.read())
        changed[len(changed) // 2] ^= 1
        with open(tmp + "/changed", "wb") as f:
            f.write(changed)
        expect("a changed pack", run(install, tmp + "/changed"), 1, "not the one this script was made with")
        expect("a path that is not full", run(install, pack, CAPSTAN_HOME="here"), 1, "full path")
        os.mkdir(tmp + "/home/mine")
        expect("a folder that is not Capstan's", run(install, pack, CAPSTAN_HOME=tmp + "/home/mine"), 1, "already there")
        os.symlink(tmp + "/home/mine", tmp + "/home/link")
        expect("a link", run(install, pack, CAPSTAN_HOME=tmp + "/home/link"), 1, "already there")
        if os.path.exists(home):
            wrong.append("a refused install left something in place")
        with open(install) as f:
            half = f.read().split("  # It must work here")[0]
        script(tmp + "/half.zsh", half)
        if run(tmp + "/half.zsh", pack)[0] == 0 or os.path.exists(home):
            wrong.append("a script that was cut off did something")

        # an install, one over it, and one in a place with a space in its name
        expect("install", run(install, pack), 0, "is in " + home, "export PATH=")
        script(home + "/marker", "")
        expect("install again", run(install, pack, PATH=home + "/bin:" + env["PATH"]), 0, "is in " + home)
        if os.path.exists(home + "/marker"):
            wrong.append("the second install kept the first one's files")
        expect("a name with a space", run(install, pack, CAPSTAN_HOME=tmp + "/home/a place/capstan"), 0)
        nothing_left("the install")
        if wrong:                                    # nothing after this would mean anything
            print("the Mac's install script:\n  " + "\n  ".join(wrong))
            return 1

        # fetched: curl gives the pack only if it was asked over HTTPS alone
        with open(root + "/tools/mac/install.zsh") as f, open(install) as made:
            digest = next(line for line in made if line.startswith("SHA256="))
            script(tmp + "/fetch.zsh", f.read().replace("SHA256=@SHA256@\n", digest).replace("@ADDRESS@", "https://example.invalid/pack"))
        script(tmp + "/fake/curl", """#!/bin/sh
case " $* " in *" --proto =https --proto-redir =https "*" -- https://example.invalid/pack ") ;; *) exit 9 ;; esac
while [ "$1" != -o ]; do shift; done
cp "%s" "$2"
""" % pack)
        expect("fetched", run(tmp + "/fetch.zsh", CAPSTAN_HOME=tmp + "/home/fetched"), 0, "Fetching https://example.invalid/pack")

        # the commands
        capstan = tmp + "/home/a place/capstan/bin/capstan"
        with open(tmp + "/work/a file.cap", "w") as f:
            f.write('import std "num";\nint main() {\n    List<Tainted> a = args(16, 100, 1000);\n    println(int_to_str(a.len()));\n    return 7;\n}\n')
        with open(tmp + "/work/bad.cap", "w") as f:
            f.write("int main() { return  x; }\n")
        expect("run", run(capstan, "run", "a file.cap", "--", "-o", "two words"), 7, "2\n")
        expect("build", run(capstan, "build", tmp + "/work/a file.cap", "-o", "made here"), 0)
        expect("what was built", run("./made here"), 7, "0\n")
        if wrong:
            print("the Mac's command:\n  " + "\n  ".join(wrong))
            return 1
        if stat.S_IMODE(os.stat(tmp + "/work/made here").st_mode) != 0o755:
            wrong.append("what was built has other permissions")
        os.mkdir(tmp + "/work/other")
        shutil.copy(tmp + "/work/a file.cap", tmp + "/work/other")
        expect("build in place", run("sh", "-c", 'cd other && "$0" build ./"a file.cap" -o ../again', capstan), 0)
        with open(tmp + "/work/made here", "rb") as a, open(tmp + "/work/again", "rb") as b:
            if a.read() != b.read():
                wrong.append("the same source in two folders made two programs")
        expect("check", run(capstan, "check", "a file.cap"), 0)
        for command in (("check", "bad.cap"), ("run", "bad.cap"), ("build", "bad.cap", "-o", "bad")):
            expect(" ".join(command), run(capstan, *command), 1, "bad.cap")
        if os.path.exists(tmp + "/work/bad"):
            wrong.append("a program with an error in it was built")
        expect("fmt --check", run(capstan, "fmt", "--check", "bad.cap"), 1)
        expect("fmt", run(capstan, "fmt", "bad.cap"), 0)
        expect("fmt --check again", run(capstan, "fmt", "--check", "bad.cap"), 0)
        got = run(capstan, "test", "a file.cap", CAPSTAN_TEST="2")
        if got != (1, "hello\n  pass  one * two\nwhy\n  FAIL  the -n second\n  pass  last\n3 test(s), 1 failed\n"):
            wrong.append("test ended with %d and said: %s" % got)
        expect("version", run(capstan, "version"), 0, "Capstan ")
        for command in ((), ("debug", "a file.cap"), ("test", "a file.cap", "--", "x"), ("run",), ("build", "a file.cap"), ("run", "a file.cap", "-o", "x"), ("run", "--nothing", "a file.cap"), ("build", "/etc/passwd", "-o", "x")):
            expect("capstan " + " ".join(command), run(capstan, *command), 2, "capstan: ")
        nothing_left("a command")
    if wrong:
        print("the Mac's install script and command:\n  " + "\n  ".join(wrong))
        return 1
    print("the Mac's install script takes only its own pack, on a Mac, into a folder of its own, and all or nothing; run, build, test, check and fmt work from it")
    return 0


sys.exit(main())
