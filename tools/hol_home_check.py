#!/usr/bin/env python3
"""Generate lib/hol/home_check.cap: what `home_safe` of kernel/helm/home.cap requires of the kernel's own
memory map before a program starts, as HOL terms read from the source. lib/hol/home.cap proves what
follows, so the requirement is not copied by hand.

Each function that home_safe calls becomes a term that says "it answers true". The names a term may use are
WORLD:
  - en p e: entry e of the table in page p, where 0 leads nowhere; pg x: the page that entry x names;
  - ta t: the page of the kernel's table t; lt p: the entry that leads to the table in page p; lv t: how many
    tables the processor reads from table t on;
  - mk p u: the entry that gives page p for use u; md p: what is left of p when divided by the size of a large page;
  - nt, es, bl: HOME_TABLES, SPACE_ENTRIES and HOME_BLOCK; st, sh: the tables HOME_START and HOME_SHUT;
  - wl, wn: how many words the copy has, and should have;
  - cs ce ga cx sg ls ds: the pages HOME_CODE to HOME_DATA, counted from the first address, and de the page where what this
    kernel may use ends;
  - dv, ve: home_devices and home_devices_end;
  - bo: the page where this core's boxes are, HOME_BOXES; bx c: where those of core c are (home_boxes); nc: how many cores have boxes.

What an entry lets the kernel or a program do is worked out here from the constants of the source, for both
processors, and given to the theorems as HOME_WRITES and HOME_RUNS: the uses whose pages the kernel can write,
and those whose pages it can run. That the numbers above lie in the order that the theorems take for granted
(HOME_LAYOUT) is worked out here too.

The tool also refuses a source in which a program could start without the check, and one in which the compiler
puts the tables, or their copy, somewhere else than the check looks.

What must be trusted here is this reading, and what is said of the processors' bits. Whatever it does not
cover is an error, never a guess. tests/helm/home_check.py holds the terms against the running code.

usage: hol_home_check.py ROOT            write the file
       hol_home_check.py ROOT --check    exit 1 if the file is not what this would write
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hol_kernel_ops import Refused, functions, quoted  # noqa: E402
from hol_plan_check import body  # noqa: E402
from hol_space_check import Maps, bit, bits, without_strings  # noqa: E402

SOURCE = "kernel/helm/home.cap"
SPACE = "kernel/helm/space.cap"
START = "kernel/helm/start.cap"
COMPILER = "compiler/native_schooner.cap"
OUTPUT = "lib/hol/home_check.cap"
WORLD = "en pg mk lt ta lv md nt es bl st sh wl wn cs ce ga cx sg ls ds de dv ve bo bx nc"
PLACES = {"HOME_CODE": "cs", "HOME_CODE_END": "ce", "HOME_GATES": "ga", "HOME_CONTEXT": "cx", "HOME_SEGMENTS": "sg", "HOME_LAST_STACK": "ls",
          "HOME_DATA": "ds", "HOME_BOXES": "bo"}
NAMES = {"HOME_TABLES": "nt", "SPACE_ENTRIES": "es", "HOME_BLOCK": "bl", "HOME_START": "st"}
MEMORY = ("field", ("name", "home"), "memory")
MOST = ("field", ("name", "home"), "most")
GIB = 262144            # in pages
SHARES = (GIB, 8 * GIB)     # the least and the most that a kernel may use, in pages
ENTER = '    if (!home_safe(home_map(this_machine(1).processor))) { return Begun.Not("the kernel\'s own map is not as it should be"); }\n'


# What makes `memory` and `most` the bounds of this kernel's part of the memory, and of no other core's: where the compiler puts
# everything, where it lets the memory end, and what it tells the check.
SHARING = [
    ("home", "    int cores = machine_cores();\n    if (cores == 1) { cores = 0; }\n    Home home = new Home{processor: processor, memory: memory_first(), most: machine_share(), "
             "start: memory_first() - machine_core() * machine_share(), cores: cores, words: new List<int>()};\n"),
    ("home", "int home_boxes(Home home, int core) { return home.start + core * home.most + HOME_BOXES; }\n"),
    ("compiler", "    } else if (name == \"machine_core\") {\n        mov_ri(g, RAX, g.c.share.core);\n    } else if (name == \"machine_cores\") {\n        mov_ri(g, RAX, g.c.share.cores);\n"),
    ("compiler", "        mov_ri(g, RAX, ram(g) / 4096);\n    } else if (name == \"machine_share\") {\n        mov_ri(g, RAX, most_memory(g) / 4096);\n"),
    ("compiler", "    if (g.c.share.cores > 1) { return share_bytes(g); }\n    if (g.hosts) { return NK_MOST_MEMORY; }\n    return NK_MAPPED;\n"),
    ("arm", "    if (g.arm) { return NK_ARM_RAM + g.c.share.core * share_bytes(g); }\n    return 0;\n"),
    ("arm", "export int share_bytes(NGen g) { return g.c.share.gib * NK_MAPPED; }\n"),
]


def home_text(root):
    return open(os.path.join(root, SOURCE)).read()


def plus(a, b):
    return ("bin", "+", a, b)


def name(text):
    return ("name", text)


class Home(Maps):
    world = WORLD
    whole = ("Home",)
    owned = ("int",)
    kinds = "HomeUse"

    def __init__(self, src, space):
        outside = Maps(space)
        super().__init__(re.sub(r"^(?:export )?const .*", "", src, flags=re.M))
        self.consts = dict(outside.consts)
        for const, text in re.findall(r"^(?:export )?const int (\w+) = ([^;]*);", src, re.M):
            self.consts[const] = eval(text, {"__builtins__": {}}, dict(self.consts))
        if body(outside.fns["page_of"]) != [("return", ("bin", "/", ("bin", "&", name("entry"), ("num", 4096 * (bit(40) - 1))), name("SPACE_PAGE")))]:
            raise Refused("page_of has changed")
        if body(self.fns["home_gives"]) != [("return", ("bin", "==", name("entry"), plus(
                ("bin", "*", ("call", name("page_of"), [name("entry")]), name("SPACE_PAGE")),
                ("call", name("home_bits"), [("field", name("home"), "processor"), name("use")]))))]:
            raise Refused("home_gives has changed")
        if body(self.fns["home_word"]) != [("return", ("at", ("field", name("home"), "words"), plus(("bin", "*", name("table"), name("SPACE_ENTRIES")), name("index"))))]:
            raise Refused("home_word has changed")

    def table(self, e, env):
        if e == name("HOME_SHUT"):
            return "sh"
        return self.number(e, env)

    def value(self, e, env):
        if e == name("HOME_LAST") and self.consts["HOME_LAST"] == 1:
            return ("const", 1)
        if e == name("HOME_BEFORE_LAST") and self.consts["HOME_BEFORE_LAST"] == 2:
            return ("int", "(SUC (SUC 0))")
        if e[0] == "name" and e[1] in NAMES and e[1] not in env:
            return ("int", NAMES[e[1]])
        if e == ("bin", "*", name("HOME_TABLES"), name("SPACE_ENTRIES")):
            return ("int", "wn")
        if e == ("call", ("field", ("field", name("home"), "words"), "len"), []):
            return ("int", "wl")
        if e == ("field", name("home"), "cores"):
            return ("int", "nc")
        if e[0] == "bin" and e[1] == "%" and e[3] == name("HOME_BLOCK"):
            return ("int", f"(md {self.number(e[2], env)})")
        if e[0] == "bin" and e[1] == "+":
            if e[2] == MEMORY and e[3][0] == "name" and e[3][1] in PLACES:
                return ("int", PLACES[e[3][1]])
            if e == plus(MEMORY, MOST):
                return ("int", "de")
            if e[3] == name("ARM_LEADS") and e[2][0] == "bin" and e[2][1] == "*" and e[2][3] == name("SPACE_PAGE"):
                page = e[2][2]
                if page[:2] == ("bin", "+") and page[2] == plus(MEMORY, name("HOME_FIRST")):
                    return ("int", f"(lt (ta {self.table(page[3], env)}))")
            if e[2] != MEMORY:
                return ("int", f"({self.number(e[2], env)} + {self.number(e[3], env)})")
        if e[0] == "call" and e[1][0] == "name":
            called, args = e[1][1], e[2]
            if called == "page_of" and len(args) == 1:
                return ("int", f"(pg {self.number(args[0], env)})")
            if called == "home_level" and len(args) == 1:
                return ("int", f"(lv {self.number(args[0], env)})")
            if called == "home_word" and len(args) == 3 and args[0] == name("home"):
                return ("int", f"(en (ta {self.table(args[1], env)}) {self.number(args[2], env)})")
            if called == "home_boxes" and len(args) == 2 and args[0] == name("home"):
                return ("int", f"(bx {self.number(args[1], env)})")
            if called in ("home_devices", "home_devices_end") and args == [("field", name("home"), "processor")]:
                return ("int", "dv" if called == "home_devices" else "ve")
        if e[0] == "name" and (e[1] in env):
            return env[e[1]]
        if e[0] == "num":
            return ("const", e[1])
        raise Refused(f"cannot read the value {e}")

    def asked(self, e, env):
        if e[1] == name("home_gives") and len(e[2]) == 3 and e[2][0] == name("home"):
            _, entry, use = e[2]
            if use[0] == "field" and use[1] == name("HomeUse") and use[2] in self.uses:
                x = self.number(entry, env)
                return f"({x} = (mk (pg {x}) HOME_{use[2]}))"
        return super().asked(e, env)

    def level(self, table):
        """home_level of this table, by running it."""
        def number(e):
            if e[0] == "num":
                return e[1]
            if e[0] == "name":
                return table if e[1] == "table" else self.consts[e[1]]
            if e[0] == "bin" and e[1] == "%":
                return number(e[2]) % number(e[3])
            raise Refused(f"home_level: {e}")

        def true(e):
            if e[0] == "bin" and e[1] == "||":
                return true(e[2]) or true(e[3])
            if e[0] == "bin" and e[1] in ("==", "<"):
                return number(e[2]) == number(e[3]) if e[1] == "==" else number(e[2]) < number(e[3])
            raise Refused(f"home_level: {e}")
        for s in body(self.fns["home_level"]):
            if s[0] == "return":
                return number(s[1])
            if s[0] != "if" or s[3] or len(s[2]) != 1 or s[2][0][0] != "return":
                raise Refused("home_level has changed shape")
            if true(s[1]):
                return number(s[2][0][1])
        raise Refused("home_level gives no answer")


def meanings(home):
    """The uses whose pages the kernel can write, and run. What the manuals say:
      x86-64: bit 0 present, 1 may be written, 2 for programs, 7 a large page (bits 13 to 20 then must be 0), 63
        never run. The kernel keeps to bit 1 while CR0.WP is set, which its start sees to.
      ARM: bits 0 and 1 a table, or at the last level a page, and bit 0 alone a large page; 6 for programs, 7
        never written, 53 the kernel never runs it, 54 programs never run it.
    Bits 12 to 47 hold the page on both, and an entry that leads on is that and 3: it forbids nothing below it but, on
    x86-64, programs' use."""
    c = home.consts
    if c["SPACE_PAGE"] != 4096 or c["SPACE_ENTRIES"] != 512 or c["SPACE_LEVELS"] != 4 or c["HOME_BLOCK"] != 512 or c["ARM_LEADS"] != 3:
        raise Refused("a page or a table has changed")
    page_mask = 4096 * (bit(40) - 1)
    writes, runs = set(), set()
    for on in ("X86", "Arm"):
        for use in home.uses:
            b = bits(home, "home_bits", {"on": on, "use": use})
            large = use in ("Block", "Boxes", "Device")
            if b & page_mask or not b & 1:
                raise Refused(f"{on}, {use}: the bits reach into the page's number, or lead nowhere")
            if on == "X86":
                written, run, programs, is_large = b & bit(1), not b & bit(63), b & bit(2), bool(b & bit(7))
            else:
                written, run, programs, is_large = not b & bit(7), not b & bit(53), b & bit(6) or not b & bit(54), not b & 2
                if use == "Device" and b & (7 << 2) or use != "Device" and b & (7 << 2) != 4:
                    raise Refused(f"{on}, {use}: another kind of memory")
            if programs or is_large != large:
                raise Refused(f"{on}, {use}: open to programs, or not the size of page that the check takes it for")
            if written:
                writes.add(use)
            if run:
                runs.add(use)
    return [u for u in home.uses if u in writes], [u for u in home.uses if u in runs]


def layout(home):
    """HOME_LAYOUT, with the numbers in: what the theorems take for granted of where things are."""
    c = home.consts
    if home.level(c["HOME_START"]) != 4 or not 0 <= c["HOME_START"] < c["HOME_TABLES"] or not 0 <= c["HOME_SHUT"] < c["HOME_TABLES"]:
        raise Refused("the map does not start from the first of four tables")
    if any(home.level(t) not in (1, 2, 3, 4) for t in range(c["HOME_TABLES"])):
        raise Refused("a table at no level")
    # On ARM a kernel for a later core begins up to 7 parts of 8 GiB further on. Of these only `de`, `memory` and the boxes change.
    for on, begin, core, most in [("X86", 0, 0, m) for m in SHARES] + [("Arm", GIB, n, m) for n in range(8) for m in SHARES]:
        memory = begin + core * most
        at = {short: memory + c[long] for long, short in PLACES.items()}
        first, end = memory + c["HOME_FIRST"], memory + c["HOME_FIRST"] + c["HOME_TABLES"]
        dv, ve = (bits(home, f, {"on": on}) for f in ("home_devices", "home_devices_end"))
        order = [ve, at["bo"], at["bo"] + c["HOME_BLOCK"], at["cs"], at["ce"], at["ga"], at["ga"] + 1, at["cx"], at["cx"] + 1, at["sg"], at["sg"] + 1, at["ls"], at["ls"] + 1, first, end, at["ds"], memory + most]
        if order != sorted(order) or dv > ve or memory + most > bit(35):
            raise Refused(f"{on}: two parts of memory overlap")
        for other in range(8 if on == "Arm" else 0):
            boxes = begin + other * most + c["HOME_BOXES"]
            apart = boxes + c["HOME_BLOCK"] <= at["bo"] or memory + most <= boxes
            if not (ve <= boxes and boxes + c["HOME_BLOCK"] <= bit(35) and (boxes == at["bo"] if other == core else apart)):
                raise Refused(f"{on}: another core's boxes lie in this one's memory")


def no_other_way(root, home):
    start = open(os.path.join(root, START)).read()
    if start.count("export Begun start_with_windows(List<string> images, List<Room> rooms, Windows elsewhere) {\n" + ENTER) != 1:
        raise Refused(f"{START}: programs must start only after the check of the kernel's own map")
    pages = {const: int(value) for const, value in re.findall(r"^(?:export )?const int (\w+) = (\d+);", start, re.M)}
    if (start.count("int sound_page() { return first_frame() + REGISTER_PAGES + HOME_TABLES; }") != 1
            or start.count("int after_kernel() { return sound_page() + 1; }") != 1 or start.count("kernel_end: after_kernel(),") != 1
            or start.count("kernel_end") != 1 or pages["REGISTER_PAGES"] != home.consts["HOME_COPY"]):
        raise Refused(f"{START}: no program may be given the pages with the copy of the kernel's own map, which tells where the kernel is")
    sound = {}
    for name in ("compiler/native_schooner.cap", "compiler/native_schooner_arm.cap", "kernel/helm/program.cap"):
        sound.update(re.findall(r"^(?:export )?const int ((?:NK_)?SOUND_\w+) = (\d+);", open(os.path.join(root, name)).read(), re.M))
    if int(sound["NK_SOUND_AT"]) != pages["REGISTER_PAGES"] + home.consts["HOME_TABLES"] or int(sound["NK_SOUND_PAGES"]) != int(sound["SOUND_PAGES"]) + 1:
        raise Refused(f"{START}: the sound chip was told of other pages than are set aside for it")
    machine, c = open(os.path.join(root, "kernel/helm/machine.cap")).read(), home.consts
    compiler = open(os.path.join(root, COMPILER)).read()
    native = open(os.path.join(root, "compiler/native.cap")).read()
    numbers = {}
    for text in (machine, compiler, native):
        for const, value in re.findall(r"^(?:export )?const int (\w+) = (\d+);", text, re.M):
            numbers[const] = int(value)
    if numbers["NK_SHUT"] != c["HOME_FIRST"] * 4096 or numbers["NK_HOME"] != (c["HOME_FIRST"] + c["HOME_START"]) * 4096 or numbers["NK_OWN_TABLES"] != c["HOME_TABLES"]:
        raise Refused(f"{COMPILER} makes the tables somewhere else")
    after = numbers["NK_PARTS"] + 8192 * numbers["NK_PROGRAMS_PART"]
    if after != (c["HOME_FIRST"] + c["HOME_PROGRAMS"]) * 4096 or after + 4096 * (1 + numbers["NK_WINDOW_TABLES"]) != (c["HOME_FIRST"] + c["HOME_TABLES"]) * 4096:
        raise Refused(f"{COMPILER} makes more tables, or fewer")
    if numbers["NK_FIRST_FRAME"] != numbers["MACHINE_FIRST_FRAME"] or numbers["NK_FIRST_FRAME"] * 4096 != numbers["NK_REGION"] or numbers["NK_LOWER"] != c["HOME_DATA"] * 4096 or \
            numbers["NK_MOST_MEMORY"] != SHARES[1] * 4096 or numbers["NK_MAPPED"] != SHARES[0] * 4096 or numbers["NK_COPY_AT"] != c["HOME_COPY"]:
        raise Refused(f"{COMPILER} sets other pages aside for programs")
    if numbers["NK_LOWER"] + numbers["NK_LOWER_PAGES"] * 4096 > numbers["NX_DATA_BASE"] or numbers["NK_REGION"] < numbers["NK_STACK_TOP"]:
        raise Refused(f"{COMPILER}: the kernel's heap or the pages for programs reach into the kernel's own data or stack")
    arm = open(os.path.join(root, "compiler/native_schooner_arm.cap")).read()
    if int(re.search(r"^const int NK_BOXES = (\d+);", arm, re.M).group(1)) != c["HOME_BOXES"] * 4096:
        raise Refused(f"{COMPILER} puts the cores' boxes somewhere else")
    for where, text in SHARING:
        if {"home": home_text(root), "compiler": compiler, "arm": arm}[where].count(text) != 1:
            raise Refused("a kernel's part of the memory is worked out in another way than was read: " + text.strip().split("\n")[0])
    copy = """    mov_ri(g, RSI, ram(g) + NK_SHUT);
    mov_ri(g, RDI, ram(g) + frames_at(g) + NK_COPY_AT * 4096);
    mov_ri(g, RCX, NK_OWN_TABLES * 4096);
    rep_movsb(g);"""
    at = compiler.find(copy)
    if compiler.count(copy) != 1 or re.search(r"\btable_word\(|\btable_fill\(|\bprivate_place\(|\bshared_place\(", compiler[at:compiler.index("arm_go_there(g);", at)]):
        raise Refused(f"{COMPILER} does not copy the tables once, when they are finished")


def generate(root):
    src = open(os.path.join(root, SOURCE)).read()
    home = Home(without_strings(src), without_strings(open(os.path.join(root, SPACE)).read()))
    no_other_way(root, home)
    layout(home)
    home.define("home_safe", None)
    writes, runs = meanings(home)
    out = [f"// Generated by tools/hol_home_check.py from {SOURCE}: do not edit.", "//",
           "// What the kernel's own memory map must satisfy before a program starts, as HOL terms. The tool's first",
           "// lines say how the source is read and what each name stands for; lib/hol/home.cap uses the terms.",
           'import "space_check.cap";', "",
           "// The names every check may use, and the numbers they speak of.", f'export const string HOME_WORLD = "{WORLD}";',
           f'export const string HOME_NUMBERS = "{" ".join([f"arg{i}" for i in range(4)] + home.bound)}";', "",
           "// What a page may be used for, in order.", "export List<string> home_uses() {", "    List<string> out = new List<string>();"]
    out += [f'    out.push("HOME_{u}");' for u in home.uses]
    out += ["    return out;", "}", "", "// The uses whose pages the kernel can write, and those whose pages it can run, on either processor."]
    for what, uses in (("writes", writes), ("runs", runs)):
        says = " \\/ ".join(f"u = HOME_{u}" for u in uses) or "F"
        out += [f'export string home_{what}() {{ return {quoted(f"{chr(92)}u. " + says)}; }}', ""]
    out += ["// The functions, each after those it calls: each term says that the function answers true.",
            "export List<SpaceCheck> home_checks() {", "    List<SpaceCheck> out = new List<SpaceCheck>();"]
    for called, params, text in home.out:
        out.append(f'    out.push(new SpaceCheck{{name: "{called}", params: "{params}", says: {quoted(text)}}});')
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
            print(f"{OUTPUT} is out of date: run python3 tools/hol_home_check.py .")
            return 1
        print(f"{OUTPUT} is what {SOURCE} says")
        return 0
    open(path, "w").write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
