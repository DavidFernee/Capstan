#!/usr/bin/env python3
"""Schooner's files by classification (lib/schooner/files.cap).

    files_check.py [CAPSTAN]    CAPSTAN defaults to bin/capstan

1. Runs files_test.cap: what a sign-in sees and changes, and 60 pairs of machines that differ only
   above a sign-in's level, which must tell it the same, word for word.
2. Checks that each program in files_reject/ does not compile, for the word its first line gives, with the
   error on a line of that program.
3. Plants each fault of FAULTS in a copy of the library and checks that files_test.cap fails.
"""
import concurrent.futures, glob, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
LIB = os.path.join(ROOT, "lib/schooner/files.cap")
TEST = os.path.join(HERE, "files_test.cap")
MIN_REJECTS = 5
UP_TO = "for (int i = 0; i <= who.level; i += 1) {\n        FlShelf"
FAULTS = [
    ("a search looks at every shelf", UP_TO, UP_TO.replace("i <= who.level", "i < FL_LEVELS"), 0),
    ("recent files are taken from every shelf", UP_TO, UP_TO.replace("i <= who.level", "i < FL_LEVELS"), 1),
    ("a folder is looked for on every shelf",
     "for (int i = 0; i <= who.level; i += 1) { at.push(FL_ROOT); }",
     "for (int i = 0; i < FL_LEVELS; i += 1) { at.push(FL_ROOT); }", 0),
    ("a name used on a higher shelf is taken",
     "    int parent = fl_own(f, now);\n",
     "    for (int up = 0; up < FL_LEVELS; up += 1) { if (fl_find(store.shelves[up], 0, name) >= 0) { return FilesChanged.Taken; } }\n"
     "    int parent = fl_own(f, now);\n", 0),
    ("removing a hidden file is refused in its own way",
     "    FileStore store = f.who.store;\n    FlShelf shelf = store.shelves[rank];\n    int i = fl_find(shelf, f.at[rank], name);\n",
     "    FileStore store = f.who.store;\n    FlShelf shelf = store.shelves[rank];\n    int i = fl_find(shelf, f.at[rank], name);\n"
     "    for (int up = f.who.level + 1; up < FL_LEVELS; up += 1) { if (fl_find(store.shelves[up], 0, name) >= 0) { return FilesChanged.Lower; } }\n", 0),
    ("a lower file can be written from above",
     "    if (file.level != file.who.level) { return FilesChanged.Lower; }\n", "", 0),
    ("a lower file can be removed from above", "    if (rank != f.who.level) { return FilesChanged.Lower; }\n", "", 0),
    ("clearance is not looked at", "rank > fl_rank(cleared) || ", "", 0),
    ("the machine's level is not looked at", " || rank > store.ceiling", "", 0),
    ("a program can be given more than the sign-in", "    if (rank > who.level) { rank = who.level; }\n", "", 0),
    ("a refusal for lack of space counts what every level holds",
     "    if (more > shelf.blocks - shelf.used) {",
     "    if (more > shelf.blocks - shelf.used - store.shelves[FL_S].used) {", 0),
    ("the space used is every level's", "used: own.used * FL_BLOCK", "used: (own.used + who.store.shelves[FL_S].used) * FL_BLOCK", 0),
    ("a file is still read after the sign-in ends", "    if (!file.who.login.open) { return FilesRead.Missing; }\n", "", 0),
]


def run(cmd):
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=600)
    return r.returncode, r.stdout


def passed(code, out):
    return code == 0 and ", 0 failed" in out


def refused(capstan, path):
    with open(path) as f:
        first = f.readline()
    if not first.startswith("// refused: "):
        return f"{path}: the first line does not say what is refused"
    word = first[len("// refused: "):].strip()
    code, out = run([capstan, "check", "--strict", LIB, path])
    errors = [l for l in out.splitlines() if ": error" in l]
    if code == 0:
        return f"{path}: compiled"
    if not errors or any(os.path.basename(path) not in l for l in errors) or not any(word in l for l in errors):
        return f"{path}: refused for another reason\n{out}"
    return ""


def planted(capstan, tmp, n, fault):
    name, old, new, which = fault
    with open(LIB) as f:
        parts = f.read().split(old)
    if len(parts) < which + 2:
        return f"fault not planted: {name}"
    text = old.join(parts[:which + 1]) + new + old.join(parts[which + 1:])
    copy = os.path.join(tmp, f"files{n}.cap")
    with open(copy, "w") as f:
        f.write(text)
    code, out = run([capstan, "test", "--strict", copy, TEST])
    if code == 0:
        return f"not noticed: {name}"
    if " error" in out:
        return f"does not compile: {name}\n{out}"
    return ""


def main():
    capstan = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "bin/capstan")
    code, out = run([capstan, "test", "--strict", LIB, TEST])
    if not passed(code, out):
        sys.exit(f"files_test.cap: status {code}\n{out}")
    rejects = sorted(glob.glob(os.path.join(HERE, "files_reject", "*.cap")))
    if len(rejects) < MIN_REJECTS:
        sys.exit(f"only {len(rejects)} programs in files_reject/")
    with tempfile.TemporaryDirectory() as tmp, concurrent.futures.ThreadPoolExecutor(4) as pool:
        jobs = [pool.submit(refused, capstan, p) for p in rejects]
        jobs += [pool.submit(planted, capstan, tmp, n, f) for n, f in enumerate(FAULTS)]
        bad = [j.result() for j in jobs if j.result()]
    if bad:
        sys.exit("\n".join(bad))
    print(f"files above a sign-in's level are hidden: {out.strip().splitlines()[-1]}, {len(rejects)} misuses do not compile, {len(FAULTS)} planted faults noticed")


main()
