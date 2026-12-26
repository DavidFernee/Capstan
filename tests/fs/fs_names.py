"""Root issuers and the exact-name rule (SINK-TYPES-PATHS-V0.1 section 2, C16, D8).

tests/fs/fs_names.cap on every backend (the C runtime, the native backend on Linux x86-64, stage 0):

  fold   every operation by a spelling that differs from the stored name only in case. On a
         case-sensitive volume each simply finds nothing (or creates a new name). With the C
         runtime built with -DCAP_FS_TEST_FOLD=1, whose lookups then fold names as Linux's utf8
         casefolding does on a directory that can be listed, each must fail with NAME_COLLISION
         (-24) and change nothing.
  unicode
         reads of "1;2", "1`2", "123", "abc" and "café" where the directory holds "1" U+037E "2",
         "1" U+1FEF "2" (which fold to ';' and '`'), "123", "abc" and "cafe" U+0301: on every
         runtime with real lookups, and with the C runtime's simulated lookups (CAP_FS_TEST_FOLD)
         of a listable Unicode-folding directory (1), a search-only one on a kernel that drops
         ignorable code points, as every kernel does (2), xfs ascii-ci, search-only (3), and a
         search-only Unicode-folding directory that keeps ignorables (4). A name reached under
         another spelling is refused; a name is accepted in a search-only directory only where a
         probe proves it exact (UNICODE below).
  roots  host_arg_directory, host_arg_parent and arg_name by argument position, the start
         directory, and a temporary directory, which must be gone after host_close; a file
         argument that is a symlink is never followed (-20).

Usage: python3 -I tests/fs/fs_names.py ROOT
"""
import os, subprocess, sys, tempfile

# Every Capstan program is linked as it ships, by tools/capstan-cc (static-pie against musl on
# Linux, the hardened runtime on macOS): one linked any other way refuses to run. CC, if set,
# names the C compiler under it.
# CAPSTAN_TEST_LINK (tests/coverage.py) names a linker that itself goes through tools/capstan-cc.
CAPSTAN_LINK = os.environ.get("CAPSTAN_TEST_LINK") or os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tools", "capstan-cc")

FOLD_NONE = ["read-exact ok S", "read-other-case none -21", "read-through-dir none -21", "read-dir-exact ok I",
             "write-other-case 0", "read-plain ok P", "create-other-case 0", "make-other-case 0",
             "remove-other-case none", "list-other-case none -21", "sub-other-case none -21",
             "write-new 0", "read-new ok fresh", "remove-exact 0"]
FOLD = ["read-exact ok S", "read-other-case none -24", "read-through-dir none -24", "read-dir-exact ok I",
        "write-other-case -24", "read-plain ok P", "create-other-case -24", "make-other-case -24",
        "remove-other-case -24", "list-other-case none -24", "sub-other-case none -24",
        "write-new 0", "read-new ok fresh", "remove-exact 0"]
FOLD_NONE[8] = "remove-other-case -21"
FORMATS = ["f-html-html 0", "f-html-upper 0", "f-csv-html -25", "f-log-log 0", "f-log-csv -25", "f-log-noext -25",
           "f-log-double -25", "f-html-two-dots -25", "f-csv-lookalike -25", "f-html-fullwidth -25", "f-read-evil none -21"]
UNICODE = {
    0: ["u-semicolon none -21", "u-grave none -21", "u-digits ok D", "u-letters ok A", "u-nfd none -21"],
    1: ["u-semicolon none -24", "u-grave none -24", "u-digits ok D", "u-letters ok A", "u-nfd none -24"],
    # A kernel that drops ignorables folds every name together with the same name holding U+00AD,
    # so no name is provably the stored spelling where the directory cannot be listed.
    2: ["u-semicolon none -24", "u-grave none -24", "u-digits none -24", "u-letters none -24", "u-nfd none -24"],
    3: ["u-semicolon none -21", "u-grave none -21", "u-digits ok D", "u-letters none -24", "u-nfd none -21"],
    # "123" is the sole spelling of its key when ignorables are kept.
    4: ["u-semicolon none -24", "u-grave none -24", "u-digits ok D", "u-letters none -24", "u-nfd none -24"],
    # The same, with the U+00AD probe failing as an I/O error would: a lookup that cannot say is
    # never a miss (rv22 L2), so "123" is refused.
    5: ["u-semicolon none -24", "u-grave none -24", "u-digits none -24", "u-letters none -24", "u-nfd none -24"],
    # The native runtime and stage 0 built with their test switch on (RT_FS_TEST_PROBE_FAIL,
    # _FS_TEST_PROBE_FAIL): every directory search-only and possibly folding, real lookups, and the
    # U+00AD probe failing. "123" has no other probe and is refused; "abc" is proved exact by its
    # case-swapped probe, which finds nothing.
    6: ["u-semicolon none -21", "u-grave none -21", "u-digits none -24", "u-letters ok A", "u-nfd none -21"],
}
ROOTS = ["arg-directory ok I", "arg-directory-of-file none", "arg-directory-out-of-range none",
         "arg-name file.txt", "arg-parent ok F", "arg-name-of-directory d", "start ok T",
         "temp-create 0", "temp-read ok temp", "temp-rmdir-file -23", "temp-remove 0", "temp-mkdir 0", "temp-file-in-sub 0",
         "temp-rmdir-full -22", "temp-rm-f 0", "temp-rmdir 0", "temp closed"]


def folds(top):
    """Whether the volume holding top finds a name under another case or another canonically
    equivalent spelling (U+037E for ';'): probed with two files of its own, then removed."""
    probe = os.path.join(top, "fold-probe")
    os.makedirs(probe)
    try:
        open(os.path.join(probe, "Case"), "w").close()
        open(os.path.join(probe, "1\u037e2").encode("utf-8"), "w").close()
        return os.path.exists(os.path.join(probe, "CASE")) or os.path.exists(os.path.join(probe, "1;2"))
    finally:
        for n in os.listdir(probe.encode()):
            os.remove(os.path.join(probe.encode(), n))
        os.rmdir(probe)


def tree(top):
    os.makedirs(os.path.join(top, "fr", "sub"))
    for rel, text in (("fr/secret.key", "S"), ("fr/sub/inner.txt", "I"), ("fr/plain.txt", "P")):
        with open(os.path.join(top, rel), "w") as f: f.write(text)
    os.makedirs(os.path.join(top, "rr", "d"))
    for rel, text in (("rr/d/inner.txt", "I"), ("rr/d/file.txt", "F"), ("rr/start.txt", "T")):
        with open(os.path.join(top, rel), "w") as f: f.write(text)
    os.symlink("file.txt", os.path.join(top, "rr", "d", "link.txt"))
    os.makedirs(os.path.join(top, "ur"))
    for name, text in (("1\u037e2", "G"), ("1\u1fef2", "H"), ("123", "D"), ("abc", "A"), ("cafe\u0301", "N")):
        with open(os.path.join(top, "ur", name).encode("utf-8"), "w") as f: f.write(text)


def launched(root, cmd):
    """cmd run through bin/capstan-launch (decision 18), which opens the directories its
    arguments name and passes them already open: the program itself opens no path."""
    return [sys.executable, "-I", "-S", os.path.join(root, "bin", "capstan-launch"), "--command-words", str(len(cmd))] + cmd


def main():
    root = os.path.abspath(sys.argv[1])
    src = os.path.join(root, "tests", "fs", "fs_names.cap")
    cc = CAPSTAN_LINK
    capstanc = os.path.join(root, "build", "capstanc")
    fails, runs = [], 0
    with tempfile.TemporaryDirectory() as tmp:
        tmp = os.path.realpath(tmp)
        c = os.path.join(tmp, "n.c")
        subprocess.run([capstanc, "build", "--strict", "-o", c, src], check=True)
        builds = []
        modes = (("C backend", 0), ("C backend, folding lookups", 1), ("C backend, search-only folding", 2),
                 ("C backend, search-only ascii-ci", 3), ("C backend, search-only folding keeping ignorables", 4),
                 ("C backend, as 4 with a failing probe", 5))
        for label, mode in modes:
            exe = os.path.join(tmp, "n%d" % len(builds))
            extra = ["-DCAP_FS_TEST_FOLD=%d" % min(mode, 4)] if mode else []
            extra += ["-DCAP_FS_TEST_PROBE_FAIL"] if mode == 5 else []
            subprocess.run([cc, "-O2", "-std=gnu11", "-w"] + extra + ["-I" + os.path.join(root, "runtime"), c, "-o", exe], check=True)
            builds.append((label, [exe], mode))
        if sys.platform.startswith("linux") and os.uname().machine == "x86_64":
            nexe = os.path.join(tmp, "n-native")
            subprocess.run([capstanc, "native", "--strict", "--rt", os.path.join(root, "lib", "native", "rt.cap"), "-o", nexe, src], check=True)
            os.chmod(nexe, 0o700)
            builds.append(("native backend", [nexe], 0))
            rt = open(os.path.join(root, "lib", "native", "rt.cap")).read()
            assert rt.count("const bool RT_FS_TEST_PROBE_FAIL = false;") == 1
            frt = os.path.join(tmp, "rt-probe-fail.cap")
            open(frt, "w").write(rt.replace("const bool RT_FS_TEST_PROBE_FAIL = false;", "const bool RT_FS_TEST_PROBE_FAIL = true;"))
            fexe = os.path.join(tmp, "n-native-probe-fail")
            subprocess.run([capstanc, "native", "--strict", "--rt", frt, "-o", fexe, src], check=True)
            os.chmod(fexe, 0o700)
            builds.append(("native backend, failing probe", [fexe], 6))
        s0 = os.path.join(tmp, "n0.py")
        subprocess.run([sys.executable, "-I", os.path.join(root, "bootstrap", "capstan0.py"), s0, src], check=True)
        builds.append(("stage 0", [sys.executable, "-I", s0], 0))
        s0_src = open(s0).read()
        assert s0_src.count("_FS_TEST_PROBE_FAIL = False") == 1
        fs0 = os.path.join(tmp, "n0-probe-fail.py")
        open(fs0, "w").write(s0_src.replace("_FS_TEST_PROBE_FAIL = False", "_FS_TEST_PROBE_FAIL = True"))
        builds.append(("stage 0, failing probe", [sys.executable, "-I", fs0], 6))
        # Whether the volume under the test's directory folds names itself, as macOS's APFS and
        # HFS+ do by default (case, and canonically equivalent Unicode such as U+037E for ';').
        # There the real rule applies to every lookup: the expected results are those of a folding
        # directory that can be listed (FOLD, UNICODE[1]). The simulated search-only Linux kernels
        # (2 to 6) model folding on top of a volume that compares bytes, so they run only there.
        volume_folds = folds(tmp)
        simulated_skipped = []
        for k, (label, cmd, mode) in enumerate(builds):
            folding = mode
            if volume_folds:
                if mode >= 2:
                    simulated_skipped.append(label)
                    continue
                folding = 1
            work = os.path.join(tmp, "w%d" % k)
            tree(work)
            before = sorted(os.listdir(os.path.join(work, "fr")))
            checks = [("unicode", ["unicode", "ur"], UNICODE[folding])]
            if mode == 0:
                os.makedirs(os.path.join(work, "fm"))
                checks.append(("formats", ["formats", "fm"], FORMATS))
            if folding in (0, 1):
                checks += [("fold", ["fold", "fr"], FOLD if folding else FOLD_NONE),
                           ("roots", ["roots", "d", "d/file.txt"], ROOTS),
                           ("roots, link", ["roots", "d", "d/link.txt"],
                            ROOTS[:3] + ["arg-name link.txt", "arg-parent none -20"] + ROOTS[5:])]
            for what, argv, want in checks:
                temps = set(n for n in os.listdir("/tmp") if n.startswith("capstan-") and len(n) == 32)
                cwd = os.path.join(work, "rr" if what.startswith("roots") else "")
                got = subprocess.run(launched(root, cmd) + argv, capture_output=True, text=True, timeout=120, cwd=cwd)
                runs += 1
                lines = got.stdout.splitlines()
                if got.returncode != 0: fails.append("%s %s: exit %d %s" % (label, what, got.returncode, got.stderr[-200:]))
                if lines != want:
                    for i, w in enumerate(want):
                        g = lines[i] if i < len(lines) else "<missing>"
                        if g != w: fails.append("%s %s: want %r, got %r" % (label, what, w, g))
                left = set(n for n in os.listdir("/tmp") if n.startswith("capstan-") and len(n) == 32) - temps
                if left: fails.append("%s %s: temporary directory left behind: %s" % (label, what, sorted(left)))
            after = sorted(os.listdir(os.path.join(work, "fr")))
            if folding and after != before: fails.append("%s: the folding run changed the directory: %s" % (label, after))
    if fails:
        for f in fails[:20]: print("FAIL  " + f)
        sys.exit(1)
    print("pass  root issuers and the exact-name rule: %d runs on %s; every other spelling refused (-24) on folding lookups, U+037E and U+1FEF for ';' and '`' included, and in a search-only folding directory every name not provably exact; typed writes refused (-25) under a name of another format; no temporary directory left"
          % (runs, ", ".join(b[0] for b in builds if b[0] not in simulated_skipped)))
    if simulated_skipped:
        print("      this volume folds names itself, so the real rule was tested on it (every other spelling refused, -24); "
              "the simulated search-only Linux kernels run where the volume compares bytes: %s" % ", ".join(simulated_skipped))


if __name__ == "__main__":
    main()
