#!/usr/bin/env python3
"""Made-up programs that must end the same on x86-64 and on a Mac: `capstanc native --macos`.

They are aimed at what is done only for a Mac (docs/NATIVE-MACOS.md, "Speed"): variables in registers, small functions put
in place of calls, and arithmetic with known numbers. So they have small functions within each other's arguments with
the same names inside, parameters that are changed or are the caller's own variable, returns from the middle, loops,
objects, lists, and numbers at the limits, where the checks must stop both. A quarter of the Mac's collect at every
allocation. The Mac's run in a stand-in (loader.c) on an emulated 64-bit ARM processor.

The language merge thread wrote the generator for its review of pull request #1446, and compared 736 programs with it.

Usage: made_up.py ROOT CAPSTANC [FIRST [COUNT]]. The same FIRST makes the same programs. Prints one line; exits with 0
if all is well, 1 if not (with the programs that differ), 3 if the emulator or the C compiler for it is not installed.
"""
import os
import random
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

GCC, QEMU = "aarch64-linux-gnu-gcc", "qemu-aarch64"
COUNT = 64
NUMBERS = [0, 1, 2, 3, 4, 7, 8, 16, 63, 64, 255, 1009, 4095, 4096, 65535, 65536, 1 << 20, (1 << 31) - 1, 1 << 31, 1 << 32,
           (1 << 40) - 1, 1 << 61, 1 << 62, (1 << 63) - 1]
EVERY_TIME = {"CAPSTAN_GC_STRESS": "1", "CAPSTAN_GC_VERIFY": "1"}


class Names:
    """The names in reach: numbers, those of them that may be changed, objects, lists, and all that are taken."""

    def __init__(self, ints=(), changed=(), objects=(), lists=(), taken=()):
        self.ints, self.changed, self.objects = list(ints), list(changed), list(objects)
        self.lists, self.taken = list(lists), list(taken)

    def copy(self):
        return Names(self.ints, self.changed, self.objects, self.lists, self.taken)


class Maker:
    def __init__(self, seed):
        self.r = random.Random(seed)
        self.functions = []                     # (name, parameter types)

    def number(self):
        n = self.r.choice(NUMBERS) if self.r.random() < .5 else self.r.randrange(1, 40)
        return f"(-{n})" if self.r.random() < .25 and n else str(n)

    def leaf(self, names):
        x = self.r.random()
        if x < .62:
            return self.r.choice(names.ints)
        if x < .85:
            return self.number()
        if x < .93 and names.objects:
            return self.r.choice(names.objects) + self.r.choice([".a", ".b"])
        if names.lists:
            return f"{self.r.choice(names.lists)}[({self.r.choice(names.ints)}) & 3]"
        return self.r.choice(names.ints)

    def truth(self, names, depth):
        if depth <= 0 or self.r.random() < .6:
            return f"({self.value(names, depth - 1)} {self.r.choice(['<', '<=', '>', '>=', '==', '!='])} {self.value(names, depth - 1)})"
        if self.r.random() < .3:
            return f"(!{self.truth(names, depth - 1)})"
        return f"({self.truth(names, depth - 1)} {self.r.choice(['&&', '||'])} {self.truth(names, depth - 1)})"

    def value(self, names, depth):
        r = self.r
        if depth <= 0 or r.random() < .15:
            return self.leaf(names)

        def part():
            return self.value(names, depth - 1)
        x = r.random()
        if x < .35 and self.functions:
            f = r.choice(self.functions)
            return self.leaf(names) if "List<int>" in f[1] and not names.lists else self.call(f, names, depth - 1)
        if x < .62:                             # kept small, so that most programs go on to their end
            return f"(({part()}) % 1009 {r.choice('+-*')} (({part()}) % 1009))"
        if x < .72:
            by = self.number()
            return f"(({part()}) {r.choice('/%')} {'5' if by == '0' else by})"
        if x < .75:
            return f"(({part()}) {r.choice('/%')} ((({part()}) & 7) + 1))"
        if x < .83:
            return f"(({part()}) {r.choice(['>>', '>>>'])} {r.randrange(0, 64)})"
        if x < .86:
            return f"(({part()}) {r.choice(['>>', '>>>'])} (({part()}) & 63))"
        if x < .95:
            return f"(({part()}) {r.choice('&|^')} ({part()}))"
        if x < .97:
            return f"(~({part()}))"
        return f"({part()} {r.choice('+-')} {self.number()})"      # may not fit: then both must stop

    def call(self, function, names, depth):
        arguments = []
        for kind in function[1]:
            if kind == "int":
                arguments.append(self.r.choice(names.ints) if self.r.random() < .5 else self.value(names, depth))
            elif kind == "P":
                kept = names.objects and self.r.random() < .7
                arguments.append(self.r.choice(names.objects) if kept else f"new P{{a: {self.value(names, 0)}, b: {self.value(names, 0)}}}")
            else:
                arguments.append(self.r.choice(names.lists))
        return f"{function[0]}({', '.join(arguments)})"

    def new_name(self, letters, names):
        free = [n for n in letters if n not in names.taken]
        if not free:
            return ""
        name = self.r.choice(free)
        names.taken.append(name)
        return name

    def statements(self, names, depth, indent, in_loop, count):
        r, out, names, pad = self.r, [], names.copy(), "    " * indent
        for _ in range(count):
            x = r.random()
            if x < .25:
                value = self.value(names, depth)
                if name := self.new_name("tuwxyz", names):
                    out.append(f"{pad}int {name} = {value};")
                    names.ints.append(name)
                    names.changed.append(name)
            elif x < .33:
                a, b = self.value(names, depth), self.value(names, depth)
                if name := self.new_name("pq", names):
                    out.append(f"{pad}P {name} = new P{{a: {a}, b: {b}}};")
                    names.objects.append(name)
            elif x < .55:
                out.append(f"{pad}{r.choice(names.changed)} = {self.value(names, depth)};")
            elif x < .65:
                name = r.choice(names.changed)
                by = f"({self.value(names, depth)}) % 1009" if r.random() < .7 else r.randrange(0, 5000)
                out.append(f"{pad}{name} = {name} % 100003; {name} {r.choice(['+=', '-='])} {by};")
            elif x < .72 and names.objects:
                out.append(f"{pad}{r.choice(names.objects)}{r.choice(['.a', '.b'])} = {self.value(names, depth)};")
            elif x < .77 and names.lists:
                out.append(f"{pad}{r.choice(names.lists)}[({self.value(names, 1)}) & 3] = {self.value(names, depth)};")
            elif x < .90 and indent < 4:
                inside = self.statements(names, depth - 1, indent + 1, in_loop, r.randrange(1, 3))
                if r.random() < .5:
                    inside.append(f"{pad}    return {self.value(names, 1)};")
                elif in_loop and r.random() < .5:
                    inside.append(f"{pad}    {r.choice(['break;', 'continue;'])}")
                out += [f"{pad}if ({self.truth(names, depth)}) {{", *inside, f"{pad}}}"]
            elif indent < 3:
                inner = names.copy()
                if name := self.new_name("ijk", inner):
                    inner.ints.append(name)
                    out += [f"{pad}for (int {name} = 0; {name} < {r.randrange(1, 6)}; {name} += 1) {{",
                            *self.statements(inner, depth - 1, indent + 1, True, r.randrange(1, 4)), f"{pad}}}"]
        return out

    def function(self, small):
        kinds = [self.r.choice(["int", "int", "int", "P", "List<int>"]) for _ in range(self.r.randrange(1, 4))]
        if "int" not in kinds:
            kinds[0] = "int"
        parameters = list(zip(kinds, "abc"))
        ints = [n for kind, n in parameters if kind == "int"]
        names = Names(ints, ints, [n for kind, n in parameters if kind == "P"],
                      [n for kind, n in parameters if kind == "List<int>"], [n for _, n in parameters])
        count = self.r.randrange(0, 3) if small else self.r.randrange(4, 9)
        body = self.statements(names, 1 if small else 2, 1, False, count)
        name = f"f{len(self.functions) + 1}"
        text = [f"int {name}({', '.join(kind + ' ' + n for kind, n in parameters)}) {{", *body,
                f"    return {self.value(names, 1 if small else 3)};", "}", ""]
        self.functions.append((name, kinds))
        return text

    def program(self):
        out = ["struct P { int a; int b; }", ""]
        for i in range(11):
            out += self.function(i < 7)
        out += ["int main() {", "    List<int> l = new List<int>();", "    l.push(3); l.push(-7); l.push(100); l.push(5000);",
                "    int h = 7;", "    for (int n = -6; n < 9; n += 1) {", "        P p = new P{a: n, b: n * 1000003};"]
        names = Names(["n", "h"], ["h"], ["p"], ["l"])
        for f in self.functions:
            out += [f"        h = ((h % 1000003) * 31) ^ {self.call(f, names, 1)};", "        println(int_to_str(h));"]
        return "\n".join([*out, "    }", "    return 0;", "}", ""])


def run(*command, env=None):
    done = subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60, env=env)
    return done.returncode, done.stdout, done.stderr


def compare(root, capstanc, folder, seed):
    """(what is wrong or "", the exit status, the lines printed)"""
    source, here, mac = (os.path.join(folder, f"{seed}{end}") for end in (".cap", ".x86", ".mac"))
    with open(source, "w", encoding="utf-8") as f:
        f.write(Maker(seed).program())
    for out, *flags in ((here,), (mac, "--macos")):
        status, said, more = run(capstanc, "native", *flags, "-o", out, "--rt", os.path.join(root, "lib/native/rt.cap"), source)
        if status != 0:
            return f"program {seed} is not built {flags}: {(said + more)[-400:]}", 0, 0
        os.chmod(out, 0o700)
    try:
        want = run(here)
        got = run(QEMU, os.path.join(folder, "loader"), mac, env={**os.environ, **EVERY_TIME} if seed % 4 == 0 else None)
    except subprocess.TimeoutExpired:
        return f"program {seed} is still running after 60 s", 0, 0
    if got != want:
        return f"program {seed} differs: x86-64 {want[0]} {want[2][-200:]!r}, a Mac {got[0]} {got[2][-200:]!r}", 0, 0
    return "", want[0], want[1].count("\n")


def main():
    root, capstanc = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    first = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    count = int(sys.argv[4]) if len(sys.argv) > 4 else COUNT
    if not shutil.which(GCC) or not shutil.which(QEMU):
        print(f"{GCC} or {QEMU} is not installed")
        return 3
    with tempfile.TemporaryDirectory() as folder:
        subprocess.run([GCC, "-O1", "-static", "-o", os.path.join(folder, "loader"), os.path.join(root, "tests/mac/loader.c")], check=True)
        with ThreadPoolExecutor(os.cpu_count()) as pool:
            done = list(pool.map(lambda seed: compare(root, capstanc, folder, seed), range(first, first + count)))
    wrong = [d[0] for d in done if d[0]]
    stopped = sum(1 for d in done if d[1] != 0)
    # Programs that all stop at once, or never do, would test little.
    if not wrong and count >= COUNT and (stopped == 0 or stopped > count // 2):
        wrong.append(f"{stopped} of {count} programs stopped on a check")
    if wrong:
        print("\n".join(wrong) + "\nmade_up.py ROOT CAPSTANC NUMBER 1 runs one of them again")
        return 1
    print(f"made-up programs: {count} end the same for a Mac as on x86-64, {stopped} of them stopped by a check, "
          f"with {sum(d[2] for d in done)} lines printed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
