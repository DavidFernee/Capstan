#!/usr/bin/env python3
"""Files and directories in the CCAM v0.2-M machine (amendment 1, G2-2 part b; migration plan step 2.10).

As tests/test_ccam_m_data.py: programs are run through tools/ccam_m_eval.cap and compared with a build of
the same program (the C backend and its runtime), here also in what they leave on the disk. The build works
on a real directory. The machine works on its own copy (verification/ccam_m_files.cap) and reports each
change, which this test then makes in a second directory, the same as the first. The two must end the same:
the same names, the same kinds of thing under them and the same bytes; and the programs must have the same
output and status, with every error number and every list of names in it.

1. PROGRAM, every operation on every kind of thing (a file, a directory, a link, a pipe, a file with two names,
   nothing), with what each does to directories that are open, run with several ways of naming the directories.
2. Generated programs (fixed seed, CCAM_M_FILES_SEED to change it): some forty operations each, over a few
   names, through the start directory, two arguments and directories within them, all open at once.
3. LIMITS: the run-time checks of the limits, and a program run with no directories.
4. Negative controls: deliberately wrong machines, each told apart from the build by parts 1 and 2.

Run: python3 -I tests/test_ccam_m_files.py (after make; CC as tests/run.sh sets it).
"""
import concurrent.futures
import importlib.util
import os
import random
import re
import shutil
import stat
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("ccam_m_strings", os.path.join(ROOT, "tests", "test_ccam_m_strings.py"))
S = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S)
WORKERS = max(2, min(4, os.cpu_count() or 2))
GENERATED = 40
MODEL = "ccam_m_files.cap"

PROGRAM = r"""void list(string label, Directory d) {
    if (let names = dir_list(d, 100)) {
        print(label + ":");
        for (int i = 0; i < names.len(); i += 1) { print(" " + escape_log(names[i])); }
        println(" (" + int_to_str(names.len()) + ")");
    } else { println(label + ": error " + int_to_str(dir_error(d))); }
}

void read(Directory d, RelPath p, int max) {
    if (let t = dir_read(d, p, max)) { println("read " + to_text(p) + ": " + escape_log(t)); }
    else { println("read " + to_text(p) + ": error " + int_to_str(dir_error(d))); }
}

Directory? under(Directory d, RelPath p) { return dir_sub(d, p, "read,list"); }

int main() {
    if (let d = host_arg_directory(0, "read,write,create,list")) {
        list("all", d);
        read(d, "a.txt", 100); read(d, "a.txt", 2); read(d, "none.txt", 9); read(d, "link", 9); read(d, "only", 9);
        read(d, "only/b.txt", 100); read(d, "a.txt/x", 9); read(d, "linkdir/b.txt", 9); read(d, "pipe", 9); read(d, "two", 9);
        read(d, "only/none/x", 9);
        println("write " + int_to_str(dir_write(d, "a.txt", "new")) + int_to_str(dir_write(d, "made.txt", "x")) + int_to_str(dir_write(d, "only", "x"))
            + int_to_str(dir_write(d, "link", "x")) + int_to_str(dir_write(d, "no/x", "x")) + int_to_str(dir_write(d, "two", "x")));
        println("create " + int_to_str(dir_create(d, "a.txt", "new")) + int_to_str(dir_create(d, "only/c.txt", "c")) + int_to_str(dir_create(d, "link", "x")));
        println("make " + int_to_str(dir_make(d, "only")) + int_to_str(dir_make(d, "deep")) + int_to_str(dir_make(d, "deep/er")) + int_to_str(dir_make(d, "x/y")));
        list("after", d);
        if (let s = under(d, "only")) {
            list("only", s); read(s, "b.txt", 10); read(s, "c.txt", 10);
            println("denied " + int_to_str(dir_write(s, "b.txt", "x")) + int_to_str(dir_error(s)) + int_to_str(dir_remove(s, "b.txt")) + int_to_str(dir_make(s, "q")) + int_to_str(dir_create(s, "q", "x")));
            if (let _w = dir_sub(s, "x", "read,write")) { println("no"); } else { println("sub " + int_to_str(dir_error(s))); }
            println("remove " + int_to_str(dir_remove_dir(d, "only")) + int_to_str(dir_remove(d, "only")) + int_to_str(dir_remove(d, "only/b.txt")) + int_to_str(dir_remove(d, "only/c.txt"))
                + int_to_str(dir_remove(d, "only/c.txt")) + int_to_str(dir_remove_dir(d, "a.txt")) + int_to_str(dir_remove(d, "link")) + int_to_str(dir_remove_dir(d, "only")));
            list("gone", s); read(s, "b.txt", 9);
            println("in gone " + int_to_str(dir_write(d, "only/x", "y")) + " again " + int_to_str(dir_make(d, "only")));
            list("still gone", s);
            host_close(s);
            println("closed " + int_to_str(dir_error(s)) + int_to_str(dir_write(s, "x", "y")));
        }
        println("html " + int_to_str(dir_write_html(d, "p.html", html"<!DOCTYPE html><html lang=\"en\"><head><meta charset=\"utf-8\"><title>t</title></head><body><p>x</p></body></html>")) + int_to_str(dir_write_log(d, "p.LOG", "log")) + int_to_str(dir_write_csv(d, "t.csv", "a,b")));
        if (let n = arg_name(1)) {
            println("name " + to_text(n) + int_to_str(dir_write_log(d, n, "to " + escape_log(to_text(n)))) + " " + int_to_str(dir_write_csv(d, n, "a")));
        } else { println("no name"); }
        if (let p = host_arg_parent(1, "read,list,write,create")) { list("parent", p); println(int_to_str(dir_write(p, "zz.txt", "zz"))); }
        else { println("no parent"); }
        list("end", d);
        if (let deep = dir_sub(d, "deep", "read,list")) {
            if (let er = dir_sub(deep, "er", "list")) { list("er", er); host_close(deep); list("er closed", er); }
        }
        if (let l = dir_list(d, "deep", 5)) { println("deep " + int_to_str(l.len())); }
        if (let _l = dir_list(d, 2)) { println("no"); } else { println("few " + int_to_str(dir_error(d))); }
        host_close(d);
    } else { println("no directory"); }
    if (let s = host_start_directory("list,read")) { if (let l = dir_list(s, "w", 100)) { println("start sees " + int_to_str(l.len())); } }
    if (let t = host_temp_directory()) {
        println(int_to_str(dir_write(t, "a", "b"))); list("temp", t); read(t, "a", 5); println(int_to_str(dir_remove(t, "a")));
        host_close(t);
    }
    if (let _x = host_arg_directory(7, "read")) { println("seven"); }
    if (let _x = host_arg_directory(-1, "read")) { println("minus"); }
    return 0;
}
"""

# The arguments PROGRAM is run with: its directory, and a file whose directory it opens too. (Two names of one
# directory that differ by a link, ".." or the start directory's own path are two directories to the machine,
# which is a limit of the driver's: tools/ccam_m_eval.cap, m_eval_place.)
RUNS = [("w", "w/new.log"), ("./w", "w/only/new.csv"), (".//w/./", "w/x.log"), ("w/", "w/a.php.log"), ("w", "w/"), ("w", "/"), ("nodir", "w/x"),
        ("none", "none/x.txt"), ("w/sub", "w/alone.log"), ("w/a.txt", "w/\udcff"), ("w", "w/only/con"), ()]

LIMITS = [
    ("a read of less than nothing", 'if (let t = dir_read(d, "w/a.txt", -1)) { println(escape_log(t)); }'),
    ("a read of more than there may be", 'if (let t = dir_read(d, "w/a.txt", 1073741825)) { println(escape_log(t)); }'),
    ("a list of nothing", 'if (let l = dir_list(d, 0)) { println(int_to_str(l.len())); }'),
    ("a list of more than there may be", 'if (let l = dir_list(d, "w", 1048577)) { println(int_to_str(l.len())); }'),
    ("the largest limits", 'if (let t = dir_read(d, "w/a.txt", 16777216)) { println(escape_log(t)); } if (let l = dir_list(d, "w", 1048576)) { println(int_to_str(l.len())); }'),
]

# Deliberately wrong machines: (name, text in the model, replacement).
MUTANTS = [
    ("a link followed", "if (code == CCAM_M_FS_LINK) { return CCAM_M_FS_DENIED; }", "if (code == CCAM_M_FS_LINK) { return 0; }"),
    ("a directory with more rights than the one it came from", "if ((rights & ~d.rights) != 0)", "if (rights == 0)"),
    ("a directory still open when the one it came from is closed", "        at = s.opened[at].from;\n", "        at = -1;\n"),
    ("a write without the right to", "if ((d.rights & CCAM_M_FS_WRITE) == 0) { code = CCAM_M_FS_DENIED; }", ""),
    ("a full directory removed", "if (ccam_m_fs_present(s, t.node).len() > 0) { return ccam_m_fs_end(s, h, CCAM_M_FS_EXISTS); }", ""),
    ("a removed directory that is still there", "        n.gone = true;\n", ""),
    ("names in the order they were met", "r.names = ccam_m_fs_sorted(present);", "r.names = present;"),
    ("a file of any format under any name", "            if (dot >= 0) { return false; }\n", ""),
    ("an error forgotten", "if (code <= 0) { s.opened[h].error = code; }", "s.opened[h].error = 0;"),
]


def fail(msg):
    print("FAIL " + msg)
    sys.exit(1)


def world(at):
    """The directory a program is run in."""
    w = os.path.join(at, "w")
    os.makedirs(os.path.join(w, "sub", "deep"))
    os.makedirs(os.path.join(w, "only"))
    for name, text in (("a.txt", "hello"), ("sub/b.txt", "bee"), ("only/b.txt", "bee"), ("sub/deep/c.log", "c\n"), ("two", "two"), ("B.csv", "1,2")):
        with open(os.path.join(w, name), "w", encoding="utf-8") as f:
            f.write(text)
    with open(os.path.join(w, "sub", "bytes"), "wb") as f:
        f.write(bytes(range(256)))
    os.symlink("a.txt", os.path.join(w, "link"))
    os.symlink("sub", os.path.join(w, "linkdir"))
    os.mkfifo(os.path.join(w, "pipe"))
    os.link(os.path.join(w, "two"), os.path.join(w, "two2"))


def state(at):
    """Every name under `at`, with the kind of thing there and a file's bytes."""
    out = []
    for d, names, files in os.walk(at):
        for name in names + files:
            p = os.path.join(d, name)
            mode = os.lstat(p).st_mode
            data = b""
            if stat.S_ISREG(mode):
                with open(p, "rb") as f:
                    data = f.read()
            out.append((os.path.relpath(p, at), stat.S_IFMT(mode), data))
    return sorted(out)


def place(name, at, args):
    """The path that a place in the driver's report names, or None in a directory that is gone."""
    root, _, rest = name.partition("/")
    kind, _, position = root.partition(" ")
    if kind == "temporary":
        return None
    if kind == "start":
        return os.path.join(at, rest)
    arg = args[int(position)]
    if kind == "parent":
        arg = arg[:arg.rfind("/") + 1]
    return os.path.join(at, arg, rest)


def run_driver(driver, program, args, work):
    """The program's output, status and files under the driver, whose report of changes is carried out."""
    at = tempfile.mkdtemp(dir=work)
    world(at)
    shutil.copy(program, os.path.join(at, "program.cap"))
    given = ["--"] + list(args) if args else []
    r = subprocess.run(S.LAUNCH + [driver, "program.cap"] + given, cwd=at, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                       check=False, timeout=600)
    lines = r.stdout.decode("latin-1").split("\n")
    # The program's output is the first line: the driver encodes the line feeds in it.
    kept, i = [], 0
    while i < len(lines):
        m = re.fullmatch(r"@@ccam-file (\S+) (.*)", lines[i])
        if not m:
            kept.append(lines[i])
            i += 1
            continue
        did, p = m.group(1), place(m.group(2).encode("latin-1").decode("utf-8"), at, args)
        i += 1
        if did == "wrote":
            data = S.plain(lines[i]).encode("latin-1")
            i += 1
            if p is not None:
                with open(p, "wb") as f:
                    f.write(data)
        elif p is not None:
            {"removed": os.unlink, "made": os.mkdir, "removed-directory": os.rmdir}[did](p)
    out = (r.returncode, S.plain("\n".join(kept)), r.stderr.decode("latin-1"))
    files = state(at)
    shutil.rmtree(at, ignore_errors=True)
    return out, files


def build(program, prog):
    r = subprocess.run([S.CAPSTAN, "build", os.path.basename(program), "-o", prog], cwd=os.path.dirname(program), stdin=subprocess.DEVNULL,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False, timeout=600)
    return "" if r.returncode == 0 else r.stdout.decode("latin-1")


def run_build(prog, args, work):
    at = tempfile.mkdtemp(dir=work)
    world(at)
    # The driver reads the program from the directory it runs in, where the program can see it.
    shutil.copy(os.path.join(os.path.dirname(prog), "program.cap"), at)
    r = subprocess.run(S.LAUNCH + [prog] + list(args), cwd=at, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False, timeout=600)
    files = state(at)
    shutil.rmtree(at, ignore_errors=True)
    return (r.returncode, r.stdout.decode("latin-1"), r.stderr.decode("latin-1")), files


def difference(m, b):
    try:
        d = S.compare(m[0], b[0])
    except ValueError as e:
        return str(e)
    if d == "" and m[1] != b[1]:
        return "the files left: %r, the build's: %r" % ([x for x in m[1] if x not in b[1]], [x for x in b[1] if x not in m[1]])
    return d


def generated(rng):
    """Operations on a few names through directories that lie in each other. The names' paths differ with the
    directory, so that one thing is reached in several ways."""
    names = ["a.txt", "sub", "sub/b.txt", "sub/deep", "sub/deep/c.log", "link", "linkdir", "linkdir/b.txt", "pipe", "new", "new/x.txt", "new/in", "B.csv", "b.csv", "sub/n.html"]
    # d is w; s is the start directory; p is w/sub; one and two are opened and closed as the program goes.
    under = {"d": names, "s": ["w/" + n for n in names] + ["w"], "p": ["b.txt", "deep", "deep/c.log", "bytes", "new", "n.html"]}
    under["one"] = under["two"] = ["b.txt", "deep", "deep/c.log", "x.txt", "in", "a.txt"]
    rights = ["read", "write", "create", "list", "read,list", "list,write,read", "read,write,create,list"]

    def on(d, body):
        if d in ("one", "two"):
            return "if (let h = %s) { %s }" % (d, body.replace("$", "h"))
        return body.replace("$", d)

    def operation():
        d = rng.choice(["d", "d", "s", "p", "one", "two", "one"])
        n = rng.choice(under[d])
        k = rng.randrange(13)
        said = " println(\"  \" + int_to_str(dir_error($)));"
        if k < 2:
            return on(d, 'if (let t = dir_read($, "%s", %d)) { println("read " + escape_log(t)); }%s' % (n, rng.choice([0, 3, 300]), said))
        if k < 4:
            what = rng.choice(['"%s", ' % n, "", ""])
            return on(d, 'if (let l = dir_list($, %s%d)) { println("list " + escape_log(join(l, " "))); }%s' % (what, rng.choice([1, 5, 50]), said))
        if k < 7:
            v = rng.choice(["one", "two"])
            to = rng.choice(["d", "d", "s", "p"])
            return '%s = dir_sub(%s, "%s", "%s"); println("sub " + int_to_str(dir_error(%s)));' % (
                v, to, rng.choice(["sub", "new", "sub/deep"] if to == "d" else ["w/sub", "w", "w/new"] if to == "s" else ["deep", "new"]), rng.choice(rights), to)
        if k == 7 and d in ("one", "two") and rng.random() < 0.5:
            return on(d, "host_close($);")
        op = rng.choice(["dir_make", "dir_make", "dir_remove", "dir_remove", "dir_remove_dir", "dir_write", "dir_write", "dir_create", "dir_write_log", "dir_write_csv"])
        if op.startswith("dir_write") or op == "dir_create":
            # A fixed name of another format is refused when the program is compiled.
            if op == "dir_write_log":
                n = rng.choice([x for x in under[d] if x.endswith((".txt", ".log"))])
            if op == "dir_write_csv":
                op, n = "dir_write_log", rng.choice([x for x in under[d] if x.endswith((".txt", ".log"))])
            return on(d, 'println("%s " + int_to_str(%s($, "%s", "%d"))); %s' % (op, op, n, rng.randrange(1000), said))
        if n.endswith("pipe") and op == "dir_remove":
            # The machine does not say what removing it does: a pipe and a second name are one kind of thing to it.
            op = "dir_remove_dir"
        return on(d, 'println("%s " + int_to_str(%s($, "%s"))); %s' % (op, op, n, said))

    return """int main() {
    Directory? one = none; Directory? two = none;
    if (let d = host_arg_directory(0, "read,write,create,list")) { if (let p = host_arg_parent(1, "read,write,create,list")) {
        if (let s = host_start_directory("read,write,create,list")) {
        %s
        }
    } }
    return 0;
}
""" % "\n        ".join(operation() for _ in range(40))


def main():
    seed = int(os.environ.get("CCAM_M_FILES_SEED", "20261226"))
    top = tempfile.mkdtemp(prefix="ccam-m-files-")
    ex = concurrent.futures.ThreadPoolExecutor(max_workers=WORKERS)
    try:
        cases = [("every operation, given %r" % (a,), "program", a) for a in RUNS]
        texts = {"program": PROGRAM}
        for k in range(GENERATED):
            texts["g%02d" % k] = generated(random.Random(seed * 1000 + k))
            cases.append(("generated %d (seed %d)" % (k, seed), "g%02d" % k, ("w", "w/sub/name")))
        controls = len(cases)
        for k, (name, body) in enumerate(LIMITS):
            texts["l%d" % k] = 'int main() { if (let d = host_start_directory("read,list")) { %s } println("end"); return 0; }\n' % body
            cases.append((name, "l%d" % k, ()))
        for name, text in texts.items():
            os.makedirs(os.path.join(top, name))
            with open(os.path.join(top, name, "program.cap"), "w", encoding="utf-8") as f:
                f.write(text)
        model = open(os.path.join(ROOT, "verification", MODEL), encoding="utf-8").read()
        lowerings = [("m", S.LOWER)]
        for k, (name, old, new) in enumerate(MUTANTS):
            if model.count(old) != 1:
                fail("negative control '%s': its text is not in the model exactly once" % name)
            vdir = os.path.join(top, "mutant%d" % k, "verification")
            shutil.copytree(os.path.join(ROOT, "verification"), vdir)
            with open(os.path.join(vdir, MODEL), "w", encoding="utf-8") as f:
                f.write(model.replace(old, new))
            lowerings.append(("mutant%d" % k, os.path.join(vdir, "ccam_lowering_m.cap")))
        source = lambda n: os.path.join(top, n, "program.cap")
        drivers = [ex.submit(S.build_driver, os.path.join(top, n + "-driver"), low) for n, low in lowerings]
        builds = [(n, ex.submit(build, source(n), os.path.join(top, n, "prog"))) for n in texts]
        for (name, _), done in zip(lowerings, drivers):
            if done.result():
                fail("building the %s driver: %s" % (name, done.result()))
        for name, done in builds:
            if done.result():
                fail("%s does not compile: %s" % (name, done.result()[-1500:]))
        built = list(ex.map(lambda c: run_build(os.path.join(top, c[1], "prog"), c[2], top), cases))
        ran = list(ex.map(lambda c: run_driver(os.path.join(top, "m-driver"), source(c[1]), c[2], top), cases))
        for (name, prog, _), m, b in zip(cases, ran, built):
            d = difference(m, b)
            if d:
                fail("%s: %s\n%s" % (name, d, texts[prog] if prog != "program" else ""))
        errors = sorted({int(x) for m, _ in ran for x in re.findall(r"^  (-?\d+)$", m[1], re.M)})
        if not {0, -2, -20, -21, -22, -23} <= set(errors):
            fail("the generated programs do not meet every error: %r (seed %d)" % (errors, seed))
        print("pass  v0.2-M files (step 2.10): %d runs of every operation, %d generated programs (seed %d; errors met %s) and %d of the limits end as their build does, with the same files left"
              % (len(RUNS), GENERATED, seed, ", ".join(map(str, errors)), len(LIMITS)))
        caught = []
        for k, (name, _, _) in enumerate(MUTANTS):
            mdriver = os.path.join(top, "mutant%d-driver" % k)

            def tell(c, md=mdriver):
                try:
                    return run_driver(md, source(c[1]), c[2], top)
                except OSError as e:
                    return (0, "", str(e)), []
            told = sum(1 for m, b in zip(ex.map(tell, cases[:controls]), built) if difference(m, b))
            if told == 0:
                fail("negative control '%s' is not told apart from the build on any program" % name)
            caught.append("%s (%d)" % (name, told))
        print("pass  v0.2-M files: the comparison tells apart " + ", ".join(caught))
    finally:
        ex.shutdown(wait=True)
        shutil.rmtree(top, ignore_errors=True)


if __name__ == "__main__":
    main()
