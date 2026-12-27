#!/usr/bin/env python3
"""Differential test of lib/std/regex.cap against Python's re, on both backends, plus the
compile-time checks that make runtime patterns and trusted captures inexpressible.

Patterns are generated from a random syntax tree over the supported subset, restricted to the
backtracking-free-equivalent fragment where Python's backtracking matcher and a Pike VM agree by
construction: no quantified sub-pattern can match the empty string (Python and RE2-style engines
differ on empty iterations, REGEX-V0.1 §6; tests/std/regex_tests.cap pins Capstan's behaviour
there). Anchors appear inside patterns, at random and in a fixed list (FIXED). Inputs are short strings over a small alphabet that includes
multi-byte code points, half of them sampled from the pattern so that matches are frequent, and
some invalid UTF-8. The reference is re.fullmatch and re.search with re.ASCII (Capstan's \\d \\w
\\s are ASCII), with $ read as \\Z (Capstan's $ is the end of the input only). Spans are compared
as byte offsets, for group 0 and every capturing group.

Because regex_compile accepts only program text, the patterns are written into a generated
Capstan file (diff_pattern(i)) that is compiled with tests/std/regex_diff.cap.

Usage: python3 -I tests/std/regex_diff.py [ROOT] [--patterns N] [--inputs K] [--seed S] [--native]
"""
import os, random, re, signal, subprocess, sys, tempfile

# Every Capstan program is linked as it ships, by tools/capstan-cc (static-pie against musl on
# Linux, the hardened runtime on macOS): one linked any other way refuses to run. CC, if set,
# names the C compiler under it.
# CAPSTAN_TEST_LINK (tests/coverage.py) names a linker that itself goes through tools/capstan-cc.
CAPSTAN_LINK = os.environ.get("CAPSTAN_TEST_LINK") or os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tools", "capstan-cc")

ALPHA = ["a", "b", "c", "1", " ", "-", "é", "\U0001F600"]
INPUT_ALPHA = ALPHA + ["\n", "_", "Z"]
META = set(".^$*+?()[]{}|\\")


def lit(ch):
    return "\\" + ch if ch in META else ch


# A node is a tuple: ("lit", ch) ("any",) ("cls", neg, items) ("sh", letter) ("cat", [nodes])
# ("alt", [nodes]) ("grp", cap, node) ("rep", node, lo, hi, lazy). items: ("r", lo, hi) | ("sh", l)

def nullable(n):
    k = n[0]
    if k in ("lit", "any", "cls", "sh"):
        return False
    if k in ("bol", "eol"):
        return True
    if k == "cat":
        return all(nullable(c) for c in n[1])
    if k == "alt":
        return any(nullable(c) for c in n[1])
    if k == "grp":
        return nullable(n[2])
    if k == "rep":
        return n[2] == 0 or nullable(n[1])
    raise ValueError(k)


def gen(rnd, depth, groups):
    r = rnd.random()
    if depth <= 0 or r < 0.35:
        r2 = rnd.random()
        if r2 < 0.08:
            return ("bol",) if rnd.random() < 0.5 else ("eol",)
        if r2 < 0.55:
            return ("lit", rnd.choice(ALPHA))
        if r2 < 0.65:
            return ("any",)
        if r2 < 0.8:
            return ("sh", rnd.choice("dwsDWS"))
        items = []
        for _ in range(rnd.randrange(1, 4)):
            x = rnd.random()
            if x < 0.5:
                c = rnd.choice(ALPHA)
                items.append(("r", c, c))
            elif x < 0.8:
                a, b = sorted(rnd.sample(ALPHA, 2), key=ord)
                items.append(("r", a, b))
            else:
                items.append(("sh", rnd.choice("dws")))
        return ("cls", rnd.random() < 0.3, items)
    if r < 0.55:
        return ("cat", [gen(rnd, depth - 1, groups) for _ in range(rnd.randrange(2, 4))])
    if r < 0.7:
        return ("alt", [gen(rnd, depth - 1, groups) for _ in range(rnd.randrange(2, 4))])
    if r < 0.85:
        cap = groups[0] < 6 and rnd.random() < 0.7
        if cap:
            groups[0] += 1
        return ("grp", cap, gen(rnd, depth - 1, groups))
    body = gen(rnd, depth - 1, groups)
    if nullable(body):
        return body
    q = rnd.random()
    if q < 0.25:
        lo, hi = 0, None
    elif q < 0.5:
        lo, hi = 1, None
    elif q < 0.65:
        lo, hi = 0, 1
    elif q < 0.8:
        lo = rnd.randrange(0, 3); hi = lo
    elif q < 0.9:
        lo = rnd.randrange(0, 3); hi = None
    else:
        lo = rnd.randrange(0, 3); hi = lo + rnd.randrange(0, 3)
    if lo == 0 and hi == 0:
        lo, hi = 1, 1
    return ("rep", body, lo, hi, rnd.random() < 0.3)


def render(n):
    k = n[0]
    if k == "lit":
        return lit(n[1])
    if k == "any":
        return "."
    if k == "bol":
        return "^"
    if k == "eol":
        return "$"
    if k == "sh":
        return "\\" + n[1]
    if k == "cls":
        out = "[" + ("^" if n[1] else "")
        for it in n[2]:
            if it[0] == "sh":
                out += "\\" + it[1]
            else:
                a = "\\" + it[1] if it[1] in META or it[1] == "-" else it[1]
                b = "\\" + it[2] if it[2] in META or it[2] == "-" else it[2]
                out += a if it[1] == it[2] else a + "-" + b
        return out + "]"
    if k == "cat":
        return "".join(wrap_cat(c) for c in n[1])
    if k == "alt":
        return "|".join(render(c) for c in n[1])
    if k == "grp":
        return ("(" if n[1] else "(?:") + render(n[2]) + ")"
    if k == "rep":
        body = n[1]
        s = render(body)
        if body[0] in ("cat", "alt", "rep") or (body[0] == "grp" and False):
            s = "(?:" + s + ")"
        lo, hi, lazy = n[2], n[3], n[4]
        if (lo, hi) == (0, None):
            q = "*"
        elif (lo, hi) == (1, None):
            q = "+"
        elif (lo, hi) == (0, 1):
            q = "?"
        elif hi is None:
            q = "{%d,}" % lo
        elif hi == lo:
            q = "{%d}" % lo
        else:
            q = "{%d,%d}" % (lo, hi)
        return s + q + ("?" if lazy else "")
    raise ValueError(k)


def wrap_cat(c):
    s = render(c)
    return "(?:" + s + ")" if c[0] == "alt" else s


SH = {"d": "0123456789"[:2] + "1", "w": "ab_1Z", "s": " \n"}


def sample(rnd, n):
    k = n[0]
    if k == "lit":
        return n[1]
    if k in ("bol", "eol"):
        return ""
    if k == "any":
        return rnd.choice([c for c in INPUT_ALPHA if c != "\n"])
    if k == "sh":
        l = n[1]
        if l.islower():
            return rnd.choice(SH[l])
        return rnd.choice([c for c in INPUT_ALPHA if c not in SH[l.lower()] and c not in "0123456789"])
    if k == "cls":
        if n[1]:
            return rnd.choice(INPUT_ALPHA)
        it = rnd.choice(n[2])
        if it[0] == "sh":
            return rnd.choice(SH[it[1]])
        lo, hi = ord(it[1]), ord(it[2])
        cands = [c for c in INPUT_ALPHA if lo <= ord(c) <= hi]
        return rnd.choice(cands) if cands else it[1]
    if k == "cat":
        return "".join(sample(rnd, c) for c in n[1])
    if k == "alt":
        return sample(rnd, rnd.choice(n[1]))
    if k == "grp":
        return sample(rnd, n[2])
    if k == "rep":
        hi = n[3] if n[3] is not None else n[2] + 3
        return "".join(sample(rnd, n[1]) for _ in range(rnd.randrange(n[2], hi + 1)))
    raise ValueError(k)


def cap_literal(s):
    out = []
    for ch in s:
        if ch == "\\":
            out.append("\\\\")
        elif ch == '"':
            out.append('\\"')
        elif ch == "\n":
            out.append("\\n")
        else:
            out.append(ch)
    return '"' + "".join(out) + '"'


def to_python(ours):
    """Our pattern in Python's syntax: $ is the end of the input only, which Python spells \\Z.
    ($ never appears inside a generated class.)"""
    out = []
    i = 0
    while i < len(ours):
        if ours[i] == "\\":
            out.append(ours[i:i + 2])
            i += 2
            continue
        out.append("\\Z" if ours[i] == "$" else ours[i])
        i += 1
    return "".join(out)


# Anchors inside patterns, not only at the ends.
FIXED = ["(?:^|a)b", "(^a|b)*c", "a(?:$|b)", "^(?:a|^b)+$", "(a|$)(b|^)", "(?:a$|b)+",
         "(^)a", "a($)", "(?:b|^a)(?:a|b$)*"]
FIXED_INPUTS = ["", "a", "b", "ab", "ba", "aab", "abc", "bc", "c", "abab", "bab", "aa", "bb"]


def make_cases(npat, ninp, seed):
    rnd = random.Random(seed)
    pats = []
    for ours in FIXED:
        inputs = [x.encode() for x in FIXED_INPUTS]
        inputs += ["".join(rnd.choice("abc") for _ in range(rnd.randrange(0, 8))).encode() for _ in range(ninp)]
        pats.append((ours, re.compile(to_python(ours), re.ASCII), inputs))
    while len(pats) < npat:
        groups = [0]
        node = gen(rnd, 4, groups)
        ours = render(node)
        if rnd.random() < 0.15:
            ours = "^" + ours if ours else "^"
        if rnd.random() < 0.15:
            ours = "(?:" + ours + ")$"
        py = to_python(ours)
        if len(ours.encode()) > 200:
            continue
        try:
            rx = re.compile(py, re.ASCII)
        except re.error:
            continue
        inputs = []
        for j in range(ninp):
            x = rnd.random()
            if x < 0.45:
                s = sample(rnd, node)
                if rnd.random() < 0.3:
                    s = "".join(rnd.choice(INPUT_ALPHA) for _ in range(rnd.randrange(0, 3))) + s
                if rnd.random() < 0.3:
                    s = s + "".join(rnd.choice(INPUT_ALPHA) for _ in range(rnd.randrange(0, 3)))
                b = s.encode()
            elif x < 0.95:
                b = "".join(rnd.choice(INPUT_ALPHA) for _ in range(rnd.randrange(0, 12))).encode()
            else:
                b = bytes(rnd.choice([0x61, 0x80, 0xC3, 0xE0, 0xED, 0xF4, 0xFF]) for _ in range(rnd.randrange(1, 6)))
            # Short inputs only: Python's backtracking matcher is exponential on some of these
            # patterns (the reason this module exists), so long inputs would stall the reference.
            if len(b) <= 40:
                inputs.append(b)
        pats.append((ours, rx, inputs))
    return pats


def spans(m, b, groups):
    if m is None:
        return ""
    s = b.decode()
    off = lambda i: len(s[:i].encode()) if i >= 0 else -1
    return " " + " ".join("%d,%d" % (off(m.span(k)[0]), off(m.span(k)[1])) for k in range(groups + 1))


def expected(rx, b):
    try:
        s = b.decode("utf-8", "strict")
    except UnicodeDecodeError:
        return "3 | 3"
    f = rx.fullmatch(s)
    m = rx.search(s)
    return "%d%s | %d%s" % (int(f is not None), spans(f, b, rx.groups), int(m is not None), spans(m, b, rx.groups))


class PythonTimeout(Exception):
    pass


def on_alarm(signum, frame):
    raise PythonTimeout()


def reference(rx, b):
    """expected(rx, b), or None if Python's backtracking matcher takes more than two seconds: it
    is exponential on some generated patterns, such as (?:(?:1+)+)+$ on 30 ones and a mismatch."""
    signal.signal(signal.SIGALRM, on_alarm)
    signal.alarm(2)
    try:
        return expected(rx, b)
    except PythonTimeout:
        return None
    finally:
        signal.alarm(0)


def compile_rejects(capstanc, root, tmp):
    """Programs that must not compile: a pattern made at run time, and a capture used as trusted
    text. Returns a list of failure messages."""
    lib = os.path.join(root, "lib", "std", "regex.cap")
    cases = [
        ("runtime pattern (CAP-CONST)", "CAP-CONST",
         'int main() {\n    string p = "a+";\n    if (let re = regex_compile(p)) { println("compiled"); }\n    return 0;\n}\n'),
        ("pattern from input (CAP-CONST)", "CAP-CONST",
         'int main() {\n    List<string> a = args(1, 64, 64);\n    if (a.len() == 1) { println(int_to_str(regex_error(a[0]))); }\n    return 0;\n}\n'),
        ("joined pattern (CAP-CONST)", "CAP-CONST",
         'string suffix() { return "+"; }\nint main() {\n    if (let re = regex_compile("a" + suffix())) { println("compiled"); }\n    return 0;\n}\n'),
        ("capture as trusted text (CWE-20)", "error[CWE-20]",
         'string first(Regex re) {\n    RegexMatch m = regex_search(re, taint("ab"), 100);\n    if (let g = m.group(0)) { return g; }\n    return "";\n}\nint main() { return 0; }\n'),
        ("forged Regex (opaque)", "may be constructed only within its defining module",
         'int main() {\n    Regex r = new Regex{op: new List<int>(), x: new List<int>(), y: new List<int>(), cls_first: new List<int>(), cls_count: new List<int>(), cls_neg: new List<int>(), lo: new List<int>(), hi: new List<int>(), ngroups: 0, work: 0};\n    println(int_to_str(r.groups()));\n    return 0;\n}\n'),
    ]
    fails = []
    for i, (name, want, src) in enumerate(cases):
        path = os.path.join(tmp, "reject%d.cap" % i)
        with open(path, "w") as f:
            f.write(src)
        r = subprocess.run([capstanc, "build", "--strict", "-o", os.path.join(tmp, "reject.c"), lib, path],
                           capture_output=True, text=True)
        text = r.stdout + r.stderr
        if r.returncode == 0 or want not in text:
            fails.append("FAIL compile-time reject %s: exit %d\n%s" % (name, r.returncode, text[-1500:]))
        else:
            print("pass  regex compile-time reject: %s" % name)
    return fails


# Decision 18: a program reaches the file its command line names only through the directory
# bin/capstan-launch opens and passes.
LAUNCH = [sys.executable, "-I", "-S", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "bin", "capstan-launch")]


def main():
    argv = sys.argv[1:]
    root = os.path.abspath(argv[0]) if argv and not argv[0].startswith("--") else \
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    npat = int(argv[argv.index("--patterns") + 1]) if "--patterns" in argv else 400
    ninp = int(argv[argv.index("--inputs") + 1]) if "--inputs" in argv else 25
    seed = int(argv[argv.index("--seed") + 1]) if "--seed" in argv else 20261211
    capstanc = os.path.join(root, "build", "capstanc")
    cases = make_cases(npat, ninp, seed)
    with tempfile.TemporaryDirectory() as tmp:
        failed = False
        for msg in compile_rejects(capstanc, root, tmp):
            print(msg)
            failed = True
        gen_path = os.path.join(tmp, "patterns.cap")
        with open(gen_path, "w", encoding="utf-8") as f:
            f.write("// Generated by tests/std/regex_diff.py.\n")
            f.write("export int diff_pattern_count() { return %d; }\n" % len(cases))
            f.write("export Regex? diff_pattern(int i) {\n")
            for i, (ours, _, _) in enumerate(cases):
                f.write("    if (i == %d) { return regex_compile(%s); }\n" % (i, cap_literal(ours)))
            f.write("    return none;\n}\n")
        srcs = [os.path.join(root, "lib", "std", "regex.cap"), os.path.join(root, "lib", "std", "text.cap"),
                os.path.join(root, "lib", "std", "encoding.cap"), os.path.join(root, "tests", "std", "regex_diff.cap"), gen_path]
        data = os.path.join(tmp, "in")
        os.mkdir(data)
        recs = []
        slow = []
        for pi, (ours, rx, inputs) in enumerate(cases):
            with open(os.path.join(data, "p" + str(pi)), "wb") as f:
                for b in inputs:
                    want = reference(rx, b)
                    if want is None:
                        slow.append((ours, b))
                        continue
                    f.write((b.hex() + "\n").encode())
                    recs.append((ours, b, want))
        for pat, b in slow:
            print("note  Python's re took over 2 s (backtracking) on %r with %r; record skipped" % (pat, b))
        builds = []
        c = os.path.join(tmp, "d.c"); exe = os.path.join(tmp, "d")
        subprocess.run([capstanc, "build", "--strict", "-o", c] + srcs, check=True)
        subprocess.run([CAPSTAN_LINK, "-O2", "-std=gnu11", "-w",
                        "-I" + os.path.join(root, "runtime"), c, "-o", exe], check=True)
        builds.append(("C backend", exe))
        if "--native" in argv:
            nexe = os.path.join(tmp, "dn")
            subprocess.run([capstanc, "native", "--strict", "-o", nexe, "--rt",
                            os.path.join(root, "lib", "native", "rt.cap")] + srcs, check=True)
            os.chmod(nexe, 0o700)
            builds.append(("native backend", nexe))
        matched = sum(1 for r in recs if r[2].startswith("1"))
        for name, prog in builds:
            got = subprocess.run(LAUNCH + [prog, data], capture_output=True, text=True, timeout=600)
            lines = got.stdout.splitlines()
            if got.returncode != 0 or len(lines) != len(recs):
                print("FAIL %s: exit %d, %d lines for %d records\n%s%s" % (name, got.returncode,
                      len(lines), len(recs), got.stdout[-500:], got.stderr[-2000:]))
                failed = True
                continue
            bad = [(r, g) for r, g in zip(recs, lines) if r[2] != g]
            if bad:
                failed = True
                for (pat, b, w), g in bad[:10]:
                    print("FAIL %s: pattern %r input %r\n  python  %s\n  capstan %s" % (name, pat, b, w, g))
                print("%s: %d of %d records differ" % (name, len(bad), len(recs)))
            else:
                print("pass  regex differential (%s): %d patterns, %d records (%d full matches) agree with Python's re" % (
                    name, len(cases), len(recs), matched))
        sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
