#!/usr/bin/env python3
"""Generate lib/hol/space_check.cap: what `spaces_safe` of kernel/helm/space.cap requires of the memory
maps before a program runs, as HOL terms read from the source. lib/hol/space.cap proves what follows, so
the requirement is not copied by hand.

Each function that spaces_safe calls becomes a term that says "it answers true" (for images_fault, that it
finds no fault). `table_safe` calls itself, so there is one term for each level of tables. Every number is
the kernel's own. The names a term may use are WORLD:
  - en t e: entry e of the table in page t, where 0 leads nowhere; pg x: the page that entry x leads to;
  - lt p: the entry that leads to the table in page p, and lk the one that leads to the kernel's table;
  - mk p u: the last entry, which gives a program page p for use u;
  - ni, np i: how many images there are, and parts in image i; us, fi, sz i n: that part's use, first page
    and pages;
  - nr, rt i: how many maps there are, and the page that map i starts from;
  - tf, tn, tk: the first page of the tables, how many pages they may fill, and how many they do;
  - kf ke ft tp pe me: the machine's kernel_first, kernel_end, first_table, table_pages, programs_end and
    memory_end; ms and mz: its machine_first and machine_end;
  - es, hf, mp, mq, mx: SPACE_ENTRIES, half of it, SPACE_MAX_PART, SPACE_MAX_PARTS and SPACE_MAX_PAGE.

What an entry lets a program do is worked out here from the constants of the source, for both processors
and every page that a part can have, and given to the theorems as WRITES and RUNS: the uses whose pages
can be written, and those whose pages a program can run, on either processor.

The tool also refuses a source in which maps could come about in any other way: spaces_build, and
spaces_again for a program that starts afresh, must hand them out in one place, straight after spaces_safe has
passed all of them together; start.cap writes what was handed out, before the program runs, from places drawn by
the processor's own random number generator, and nothing else changes the page that a program's map starts from.

What must be trusted here is this reading: the few forms of statement below, and what is said of the
processors' bits. Whatever they do not cover is an error, never a guess. tests/helm/space_check.py holds
the terms against the running code.

usage: hol_space_check.py ROOT            write the file
       hol_space_check.py ROOT --check    exit 1 if the file is not what this would write
"""
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hol_kernel_ops import Refused, functions, quoted  # noqa: E402
from hol_plan_check import body, both, either  # noqa: E402

SOURCE = "kernel/helm/space.cap"
START = "kernel/helm/start.cap"
OUTPUT = "lib/hol/space_check.cap"
WORLD = "en pg lt lk mk ni np us fi sz nr rt tf tn tk kf ke ft tp pe me ms mz es hf mp mq mx"
MACHINE = {"kernel_first": "kf", "kernel_end": "ke", "first_table": "ft", "table_pages": "tp", "programs_end": "pe", "memory_end": "me", "machine_first": "ms", "machine_end": "mz"}
TABLES = {"first": "tf", "pages": "tn", "taken": "tk"}
PART = {"first": "fi", "pages": "sz"}
LIMITS = {"SPACE_ENTRIES": "es", "SPACE_MAX_PART": "mp", "SPACE_MAX_PARTS": "mq", "SPACE_MAX_PAGE": "mx"}
FLIP = {"==": "!=", "!=": "==", "<": ">=", ">=": "<", ">": "<=", "<=": ">"}
# How start.cap tells one core's part of the memory from the others': theorem `between` is about two such parts, one behind the other.
PARTS = """    int begins = memory_first();
    int ends = begins + memory;
    if (machine_cores() > 1) {
        memory = machine_share();
        begins = all_memory_first();
        ends = begins + machine_cores() * memory;
    }
    return new Machine{
        processor: processor, kernel_first: memory_first(), kernel_end: after_kernel(), kernel_table: kernel_table(),
        first_table: first_tables(), table_pages: tables,
        programs_end: first_frame() + machine_frames(), memory_end: memory_first() + memory, machine_first: begins, machine_end: ends
    };
"""
SAFE = "    if (!spaces_safe(s, images, on)) { return Built.Refused(\"the maps did not come out as they should\"); }\n    return Built.Safe(s);\n}\n"


def without_strings(src):
    """images_fault answers with a text: "" is `fine`, and any other is a `fault`."""
    return re.sub(r'"[^"\n]+"', "fault", re.sub(r"//[^\n]*", "", src).replace('""', "fine"))


class Maps:
    world = WORLD
    whole = ("Machine", "Tables", "Spaces", "Processor", "List<Image>")     # what a term knows by WORLD alone
    owned = ("int", "Image")
    kinds = "Use"

    def __init__(self, src):
        self.fns = functions(src)
        self.consts = {}
        for name, text in re.findall(r"^(?:export )?const int (\w+) = ([^;]*);", src, re.M):
            self.consts[name] = eval(text, {"__builtins__": {}}, dict(self.consts))     # digits, + - * and names
        self.uses = [x.strip() for x in re.search(rf"^export enum {self.kinds} \{{(.*?)\}}", src, re.S | re.M).group(1).split(",")]
        self.done, self.out, self.bound = {}, [], []

    def new(self, name):
        self.bound.append(f"{name}{len(self.bound) + 1}")
        return self.bound[-1]

    # -- values: (type, text), where a constant's text is its number

    def value(self, e, env):
        if e[0] == "num":
            return ("const", e[1])
        if e[0] == "name":
            if e[1] in env:
                return env[e[1]]
            if e[1] == "SPACE_LEVELS":
                return ("const", self.consts[e[1]])
            if e[1] in LIMITS:
                return ("int", LIMITS[e[1]])
        if e[0] == "field":
            if e[1] == ("name", "Use") and e[2] in self.uses:
                return ("Use", f"USE_{e[2]}")
            kind, text = self.value(e[1], env)
            if kind == "Machine" and e[2] in MACHINE:
                return ("int", MACHINE[e[2]])
            if kind == "Tables" and e[2] in TABLES:
                return ("int", TABLES[e[2]])
            if kind == "Part" and e[2] in PART:
                return ("int", f"({PART[e[2]]} {text})")
            known = {("Machine", "processor"): ("Processor", ""), ("Spaces", "tables"): ("Tables", ""), ("Spaces", "roots"): ("roots", ""),
                     ("Image", "parts"): ("parts", text), ("Part", "use"): ("Use", f"(us {text})")}
            if (kind, e[2]) in known:
                return known[(kind, e[2])]
        if e[0] == "at":
            kind, text = self.value(e[1], env)
            index, at = self.value(e[2], env)
            if index == "int" and kind in ("images", "roots", "parts"):
                return {"images": ("Image", at), "roots": ("int", f"(rt {at})"), "parts": ("Part", f"{text} {at}")}[kind]
        if e[0] == "bin":
            if e == ("bin", "/", ("name", "SPACE_ENTRIES"), ("num", 2)):
                return ("int", "hf")
            if e[1] == "-":
                a, b = self.value(e[2], env), self.value(e[3], env)
                if a[0] == b[0] == "const":
                    return ("const", a[1] - b[1])
            if e[1] == "+" and e[2][0] == "bin" and e[2][1] == "*" and e[2][3] == ("name", "SPACE_PAGE"):
                page, last = self.value(e[2][2], env), e[3]
                if page[0] == "int" and last[0] == "call" and last[1] == ("name", "bits_of"):
                    on, use = [self.value(a, env) for a in last[2]]
                    if (on[0], use[0]) == ("Processor", "Use"):
                        return ("int", f"(mk {page[1]} {use[1]})")
            elif e[1] == "+":
                return ("int", f"({self.number(e[2], env)} + {self.number(e[3], env)})")
        if e[0] == "call" and e[1][0] == "field" and e[1][2] == "len" and not e[2]:
            kind, text = self.value(e[1][1], env)
            if kind in ("images", "roots", "parts"):
                return ("int", {"images": "ni", "roots": "nr", "parts": f"(np {text})"}[kind])
        if e == ("call", ("name", "leads_to_kernel"), [("field", ("name", "on"), "processor"), ("field", ("name", "on"), "kernel_table")]) and env.get("on") == ("Machine", ""):
            return ("int", "lk")
        if e[0] == "call" and e[1][0] == "name":
            name, args = e[1][1], [self.value(a, env) for a in e[2]]
            kinds = [a[0] for a in args]
            if name == "part_end" and kinds == ["Part"]:
                return self.value(self.only(name), {self.fns[name].params[0][1]: args[0]})
            if name == "entry_at" and kinds[:2] == ["Tables", "int"]:
                return ("int", f"(en {args[1][1]} {self.number(e[2][2], env)})")
            if name == "page_of" and kinds == ["int"]:
                return ("int", f"(pg {args[0][1]})")
            if name == "leads_to" and kinds == ["Processor", "int"]:
                return ("int", f"(lt {args[1][1]})")
        raise Refused(f"cannot read the value {e}")

    def only(self, name):
        b = body(self.fns[name])
        if len(b) != 1 or b[0][0] != "return":
            raise Refused(f"{name} has changed shape")
        return b[0][1]

    def number(self, e, env):
        kind, text = self.value(e, env)
        if kind == "const":
            if text not in (0, 1):
                raise Refused(f"the number {text}")
            return "0" if text == 0 else "(SUC 0)"
        if kind != "int":
            raise Refused(f"not a number: {e}")
        return text

    # -- conditions: the text of "e is `want`"

    def says(self, e, want, env):
        if e[0] == "un" and e[1] == "!":
            return self.says(e[2], not want, env)
        if e[0] == "bin" and e[1] in ("&&", "||"):
            join = both if (e[1] == "&&") == want else either
            return join(self.says(e[2], want, env), self.says(e[3], want, env))
        if e[0] == "bin" and e[1] == "!=" and e[3] == ("name", "fine") and not want:
            return self.asked(e[2], env)
        if e[0] == "bin" and e[1] in FLIP:
            return self.compared(e[1] if want else FLIP[e[1]], e[2], e[3], env)
        if e[0] == "call" and e[1] == ("name", "overlap") and len(e[2]) == 4:
            f = self.fns["overlap"]
            return self.says(self.only("overlap"), want, {n: self.value(a, env) for (_, n), a in zip(f.params, e[2])})
        if e[0] == "call" and want:
            return self.asked(e, env)
        raise Refused(f"cannot read the condition {e}, answered {want}")

    def compared(self, op, a, b, env):
        x, y = self.value(a, env), self.value(b, env)
        if x[0] == y[0] == "const":
            return "T" if {"==": x[1] == y[1], "!=": x[1] != y[1]}[op] else "F"
        if op in ("<", ">=") and y == ("const", 0):         # a page number is never negative, by this very test
            return "F" if op == "<" else "T"
        if x[0] == y[0] == "Use" and op in ("==", "!="):
            text = f"({x[1]} = {y[1]})"
            return text if op == "==" else f"(~{text})"
        s, t = self.number(a, env), self.number(b, env)
        return {"==": f"({s} = {t})", "!=": f"(~({s} = {t}))", "<": f"(SUC {s} <= {t})", "<=": f"({s} <= {t})", ">": f"(SUC {t} <= {s})", ">=": f"({t} <= {s})"}[op]

    def asked(self, e, env):
        name = e[1][1] if e[1][0] == "name" else ""
        if name not in self.fns or self.fns[name].result not in ("bool", "string"):
            raise Refused(f"cannot read the question {e}")
        f, args, level = self.fns[name], [], None
        if len(f.params) != len(e[2]):
            raise Refused(f"{name}: wrong number of arguments")
        for (kind, param), a in zip(f.params, e[2]):
            got = self.value(a, env)
            if param == "level" and got[0] == "const":
                level = got[1]
            elif kind in self.whole:
                if got[0] != {"List<Image>": "images"}.get(kind, kind):
                    raise Refused(f"{name}: another {kind}")
            elif got[0] == kind and kind in self.owned:
                args.append(got[1])
            else:
                raise Refused(f"{name}: {a} is not a {kind}")
        return "(" + " ".join([self.define(name, level), self.world] + args) + ")"

    # -- functions

    def define(self, name, level):
        called = name.upper() + ("" if level is None else f"_{level}")
        if called in self.done:
            if not self.done[called]:
                raise Refused(f"{called} calls itself")
            return called
        if level is not None and not 1 <= level <= self.consts["SPACE_LEVELS"]:
            raise Refused(f"{name} goes below the last table")
        self.done[called] = False
        env, params = {}, []
        for i, (kind, param) in enumerate(self.fns[name].params):
            if param == "level":
                env[param] = ("const", level)
            elif kind in self.owned:
                params.append(f"arg{i}")
                env[param] = (kind, f"arg{i}")
            else:
                env[param] = ({"List<Image>": "images"}.get(kind, kind), "")
        text = self.answer(body(self.fns[name]), env, None)
        self.out.append((called, " ".join([self.world] + params), text))
        self.done[called] = True
        return called

    def ends(self, stmts):
        return bool(stmts) and (stmts[-1][0] in ("return", "continue") or (stmts[-1][0] == "if" and self.ends(stmts[-1][2]) and self.ends(stmts[-1][3])))

    def answer(self, stmts, env, loop):
        """The text of "these statements return true". In a loop ("all" or "some") and in a branch that
        goes on afterwards ("on"): none of them returns the answer that ends it."""
        if not stmts:
            if loop is None:
                raise Refused("a function ends without an answer")
            return "F" if loop == "some" else "T"
        s, rest = stmts[0], stmts[1:]
        if s[0] == "continue" and loop in ("all", "some"):
            return "T" if loop == "all" else "F"
        if s[0] == "return":
            if s[1] in (("name", "true"), ("name", "fine"), ("name", "false"), ("name", "fault")):
                yes = s[1][1] in ("true", "fine")
                if yes and loop in ("all", "on"):
                    raise Refused("a loop or a branch returns more than one answer")
                return "T" if yes else "F"
            if loop in ("all", "on"):
                raise Refused("a loop or a branch returns more than one answer")
            return self.says(s[1], True, env)
        if s[0] == "let":
            _, kind, name, e = s
            got = self.value(e, env)
            if name in env or got[0] != kind:
                raise Refused(f"{name} is given twice, or is not a {kind}")
            return self.answer(rest, {**env, name: got}, loop)
        if s[0] == "if":
            no = self.says(s[1], False, env)
            if no in ("T", "F"):
                branch = s[2] if no == "F" else s[3]
                return self.answer(branch if self.ends(branch) else branch + rest, env, loop)
            if self.ends(s[2]) and not s[3]:
                then, other = self.answer(s[2], env, loop), self.answer(rest, env, loop)
                if then == "F":
                    return both(no, other)
                yes = self.says(s[1], True, env)
                if then == "T":
                    return either(yes, other)
                return either(both(yes, then), both(no, other))
            yes = self.says(s[1], True, env)
            then, other = self.answer(s[2], env, "on"), self.answer(s[3], env, "on")
            return both(both(either(no, then), either(yes, other)), self.answer(rest, env, loop))
        if s[0] == "loop":
            return self.loop(s, rest, env, loop)
        raise Refused(f"cannot read the statement {s}")

    def loop(self, s, rest, env, outer):
        _, first, cond, step, inside = s
        ok = len(first) == 1 and first[0][:2] == ("let", "int") and first[0][2] not in env
        i = first[0][2] if ok else ""
        if not ok or step != [("set", ("name", i), "+=", ("num", 1))] or cond[0] != "bin" or cond[1] not in ("<", "<=") or cond[2] != ("name", i):
            raise Refused("a loop that does not count up")
        v = self.new(i)
        here = {**env, i: ("int", v)}
        within = self.compared(cond[1], cond[2], cond[3], here)
        if first[0][3] != ("num", 0):
            within = f"({self.number(first[0][3], env)} <= {v}) /\\ {within}"
        # a loop that may return true is read as: some round does. That is no less than it accepts.
        text = repr(inside)
        how = "all" if len(re.findall(r"\('return', \('name', '(?:false|fault)'\)\)", text)) == text.count("('return', ") else "some"
        if outer and outer != how:
            raise Refused("a loop inside a loop or a branch that returns the other answer")
        after = self.answer(rest, env, outer)
        text = self.answer(inside, here, how)
        if how == "all":
            return both(f"(!{v}. {within} ==> {text})", after)
        return either(f"(?{v}. {within} /\\ {text})", after)


# ---- What the bits of an entry mean ----

def bits(maps, name, env):
    """The number that a function of a processor, and a use or a page, returns."""
    def number(e, env):
        if e[0] == "num":
            return e[1]
        if e[0] == "name":
            return env[e[1]] if e[1] in env else maps.consts[e[1]]
        if e[0] == "bin" and e[1] in ("|", "+", "*"):
            a, b = number(e[2], env), number(e[3], env)
            if e[1] == "+" and a & b:
                raise Refused(f"{name}: bits that carry")
            return a | b if e[1] == "|" else a + b if e[1] == "+" else a * b
        if e[0] == "call" and e[1][0] == "name":
            return bits(maps, e[1][1], {p: number(a, env) for (_, p), a in zip(maps.fns[e[1][1]].params, e[2])})
        raise Refused(f"cannot work out {e}")
    b = body(maps.fns[name])
    if len(b) == 1 and b[0][0] == "match" and b[0][1][0] == "name":
        choice = [then for c, then in b[0][2] if c == env[b[0][1][1]]]
        if len(choice) == 1 and len(choice[0]) == 1 and choice[0][0][0] == "return":
            return number(choice[0][0][1], env) % 2 ** 64
    raise Refused(f"{name} has changed shape")


def bit(n):
    return 1 << n


def meanings(maps):
    """The uses whose pages can be written, and those whose pages a program can run. What the manuals say:
      x86-64: bit 0 present, 1 may be written, 2 for programs, 7 a large page, 63 never run. A bit that
        allows must be set at every level, and one that forbids counts at any.
      ARM: bits 0 and 1 a table, or at the last level a page; 6 for programs, 7 never written, 53 the kernel
        never runs it, 54 programs never run it. In a table's entry, bits 59 to 63 forbid what follows: 60
        programs to run it, 61 programs to read or write it.
    Bits 12 to 47 hold the page on both."""
    page_mask = maps.consts["SPACE_PAGE"] * (bit(40) - 1)
    e = maps.only("page_of")
    if maps.consts["SPACE_PAGE"] != 4096 or maps.consts["SPACE_ENTRIES"] != 512 or maps.consts["SPACE_LEVELS"] != 4 or e != \
            ("bin", "/", ("bin", "&", ("name", "entry"), ("num", page_mask)), ("name", "SPACE_PAGE")):
        raise Refused("a page, a table or page_of has changed")
    if maps.consts["SPACE_MAX_PAGE"] + maps.consts["SPACE_MAX_PART"] > bit(35):
        raise Refused("a page beyond what an entry can name")
    writes, runs = set(), set()
    for on in ("X86", "Arm"):
        for use in maps.uses:
            b = bits(maps, "bits_of", {"on": on, "use": use})
            if b & page_mask or b & 3 == 0 or not b & 1:
                raise Refused(f"{on}, {use}: the bits reach into the page's number, or lead nowhere")
            if on == "X86":
                written, run = b & bit(1), not b & bit(63)
                if b & bit(7) or not b & bit(2):
                    raise Refused(f"{on}, {use}: a large page, or not for programs")
            else:
                written, run = not b & bit(7), not b & bit(54)
                if b & 3 != 3 or not b & bit(6) or not b & bit(53):
                    raise Refused(f"{on}, {use}: not a page for programs, or the kernel may run it")
            if written:
                writes.add(use)
            if run:
                runs.add(use)
        for name in ("leads_to", "leads_to_kernel"):
            b = bits(maps, name, {"on": on, "page": 0})
            if bits(maps, name, {"on": on, "page": 5}) != b + 5 * 4096 or b & page_mask:
                raise Refused(f"{on}: {name} does not lead to its page")
            closed = b == 3 if on == "X86" else b == 3 | bit(60) | bit(61)
            opened = b == 7 if on == "X86" else b == 3
            if not (closed if name == "leads_to_kernel" else opened):
                raise Refused(f"{on}: {name} opens or closes something else")
    return [u for u in maps.uses if u in writes], [u for u in maps.uses if u in runs]


# ---- No other way ----

def one_way(root, src):
    """Maps are handed out in one place, after spaces_safe has passed them, and written before their program runs."""
    plain = re.sub(r"//[^\n]*", "", src)
    if src.count(SAFE) != 1 or src.count("Built.Safe(") != 1 or not src.index("export Built spaces_build(") < src.index("export Built spaces_again(") < src.index("Built handed_out(") < src.index(SAFE) < src.index("// ---- Checking")\
            or src.count("    return handed_out(s, images, on);\n") != 2 or src.count("handed_out(") != 3:
        raise Refused("maps must be handed out in one place, straight after spaces_safe")
    fns = functions(without_strings(src))
    writers = sorted(n for n, f in fns.items() if n != "set_entry" and re.search(r"\bset_entry\(|\.words\b[^;]*[^=!<>]=[^=]", f.text))
    if writers != ["place_image", "place_part", "spaces_again"] or len(re.findall(r"\bwords\[[^;]*\] = ", plain)) != 1:
        raise Refused(f"entries are written by {', '.join(writers)}")
    texts = {}
    for path in sorted(glob.glob(os.path.join(root, "kernel", "**", "*.cap"), recursive=True)):
        rel = os.path.relpath(path, root)
        if not path.endswith("_tests.cap") and rel != SOURCE and not rel.endswith("_trace.cap"):
            texts[rel] = re.sub(r"//[^\n]*", "", open(path).read())
    start = texts.pop(START)
    if start.count(PARTS) != 1 or start.count("int all_memory_first() { return memory_first() - machine_core() * machine_share(); }") != 1 or start.count("new Machine{") != 1:
        raise Refused(f"{START}: the parts of the memory that the cores have are worked out in another way")
    for text, times in (("match (spaces_build(", 1), ("case Safe(s) { return put_in_place(s, loaded); }", 1), ("put_in_place(", 2),
                        ("write_tables(", 3), ("write_tables(s.tables, 0);", 1), ("maps: s, number: i,", 1), ("match (spaces_again(r.maps, parts, this_machine(r.maps.tables.pages), again, chance)) {", 1),
                        ("parts.push(program_parts(all[i].loaded));", 1), ("case Safe(s) {\n            write_tables(s.tables, s.settled);\n", 1), ("r.root = s.roots[again];", 1),
                        ("r.root = ", 1), ("chance.push(", 2), ("chance.push(machine_random());", 2), ("new Running", 1), ("root: s.roots[i]", 1), ("if (is_filled(r.filling)) { why = machine_enter(r.root, r.registers, microseconds); }", 1), ("machine_enter(", 1)):
        if start.count(text) != times:
            raise Refused(f"{START}: {text!r} stands there {start.count(text)} times, not {times}")
    for rel, text in list(texts.items()) + [(START, start)]:
        if rel != START and "Running" in text and re.search(r"\.(?:root|maps|number) [-+]?= ", text):
            raise Refused(f"{rel} may give a program another map")
        if re.search(r"\bnew Tables\b|\bnew Spaces\b|\bBuilt\.Safe\(", text) or (re.search(r"\bTables\b|\.tables\b", text) and re.search(r"\.words\[[^;]*\] [-+]?= ", text)):
            raise Refused(f"{rel} may change a map")
        if rel != START and re.search(r"\bnew Running\b|\bput_in_place\(|\bwrite_tables\(|\bspaces_again\(", text):
            raise Refused(f"{rel} may start a program without a map that was checked")
        if rel not in (START, "kernel/helm/machine.cap") and "machine_enter(" in text:
            raise Refused(f"{rel} may enter a program without a map that was checked")


def generate(root):
    src = open(os.path.join(root, SOURCE)).read()
    one_way(root, src)
    maps = Maps(without_strings(src))
    maps.define("spaces_safe", None)
    writes, runs = meanings(maps)
    out = [f"// Generated by tools/hol_space_check.py from {SOURCE}: do not edit.", "//",
           "// What memory maps must satisfy before a program runs, as HOL terms. The tool's first lines say how the",
           "// source is read and what each name stands for; lib/hol/space.cap uses the terms.", "",
           "// The names every check may use, and the numbers they speak of.", f'export const string SPACE_WORLD = "{WORLD}";',
           f'export const string SPACE_NUMBERS = "{" ".join([f"arg{i}" for i in range(6)] + maps.bound)}";', "",
           "// What a page may be used for, in order.", "export List<string> space_uses() {", "    List<string> out = new List<string>();"]
    out += [f'    out.push("USE_{u}");' for u in maps.uses]
    out += ["    return out;", "}", "", "// The uses whose pages can be written, and those whose pages a program can run, on either processor."]
    for name, uses in (("writes", writes), ("runs", runs)):
        says = " \\/ ".join(f"u = USE_{u}" for u in uses) or "F"
        out.append(f'export string space_{name}() {{ return {quoted(f"{chr(92)}u. " + says)}; }}')
        out.append("")
    out += ["export struct SpaceCheck { string name; string params; string says; }", "",
            "// The functions, each after those it calls: each term says that the function answers true.",
            "export List<SpaceCheck> space_checks() {", "    List<SpaceCheck> out = new List<SpaceCheck>();"]
    for name, params, text in maps.out:
        out.append(f'    out.push(new SpaceCheck{{name: "{name}", params: "{params}", says: {quoted(text)}}});')
    out += ["    return out;", "}"]
    return "\n".join(out) + "\n"


def main():
    root = sys.argv[1]
    path = os.path.join(root, OUTPUT)
    try:
        text = generate(root)
    except Refused as why:
        print(f"{SOURCE}: {why}")
        return 1
    if "--check" in sys.argv:
        if not os.path.exists(path) or open(path).read() != text:
            print(f"{OUTPUT} is out of date: run python3 tools/hol_space_check.py .")
            return 1
        print(f"{OUTPUT} is what {SOURCE} says")
        return 0
    open(path, "w").write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
