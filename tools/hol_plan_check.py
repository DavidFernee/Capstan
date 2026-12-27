#!/usr/bin/env python3
"""Generate lib/hol/plan_check.cap: what `starts_safely` of kernel/helm/plan.cap requires of a system
before it starts, as HOL terms read from the source. lib/hol/plan_start.cap proves what follows, so
the requirement is not copied by hand.

Each function that starts_safely calls becomes a term that says "it answers true", for a state k of
the kernel as tools/hol_kernel_ops.py describes one: every number is stored one higher than the
kernel has it. The names a term may use are WORLD:
  - al, si, k, has: as in kernel_ops.cap;
  - inn g c n: n is a slot number of table c, by the test that `slot_in` makes; g is the pages field;
  - pg s: the page whose slot s is, s / OBJ_SLOTS;
  - ins, inp, ing: the places of k.slots, k.pages and p.programs;
  - ro i, th i: the role and the thread of program i; dr d, rg: the objects of door d and of the
    registers; ed, bal: the plan's edition and `balances`.

The tool also refuses a source in which a system could start in any other way: `plan_start` must hand
out a running system in one place, straight after starts_safely has passed it.

What must be trusted here is this reading: the few forms of statement below. Whatever they do not
cover is an error, never a guess. tests/helm/plan_check.py holds the terms against the running code.

usage: hol_plan_check.py ROOT            write the file
       hol_plan_check.py ROOT --check    exit 1 if the file is not what this would write
"""
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hol_kernel_ops import SOURCE as KERNEL, MODELLED, Reader, Refused, functions, quoted, tokens  # noqa: E402

SOURCE = "kernel/helm/plan.cap"
OUTPUT = "lib/hol/plan_check.cap"
ENTRY = "starts_safely"
WORLD = "al si inn pg ins inp ing ro th dr rg ed bal has k"
LAST = "            if (!starts_safely(s, p)) { return Start.Refused(\"the system did not come up as its plan says\"); }\n            return Start.Running(s);\n"
SLOT_IN = "{ if (slot < 0 || slot >= k.pages[cnode].pages * OBJ_SLOTS) { return OBJ_NONE; } return cnode * OBJ_SLOTS + slot; }"


class PlanReader(Reader):
    def statement(self):
        if self.peek() == "continue":
            self.take()
            self.take(";")
            return ("continue",)
        if self.peek() == "match":
            self.take()
            self.take("(")
            what = self.expr()
            self.take(")")
            self.take("{")
            cases = []
            while self.peek() != "}":
                self.take("case")
                cases.append((self.take(), self.block()))
            self.take("}")
            return ("match", what, cases)
        return super().statement()


def body(f):
    r = PlanReader(tokens(f.text))
    out = r.block()
    if r.peek():
        raise Refused(f"{f.name}: text after its end")
    return out


def both(a, b):
    if "F" in (a, b):
        return "F"
    return b if a == "T" else a if b == "T" else f"({a} /\\ {b})"


def either(a, b):
    if "T" in (a, b):
        return "T"
    return b if a == "F" else a if b == "F" else f"({a} \\/ {b})"


def is_name(e, *names):
    return e[0] == "name" and e[1] in names


class Plan:
    def __init__(self, src, rights):
        self.fns = functions(src)
        self.rights = rights
        self.enums = {}
        for name, text in re.findall(r"^export enum (\w+) \{(.*?)\}", src, re.S | re.M):
            text = re.sub(r"//[^\n]*", "", text)
            self.enums[name] = [x.strip() for x in text.split(",")]
        self.doors = self.enums["Door"]
        self.consts = {n: int(v) for n, v in re.findall(r"^(?:export )?const int (\w+) = (-?\d+);", src, re.M)}
        self.done, self.out, self.fresh, self.bound = {}, [], 0, []
        self.numbering()

    # -- doors are numbered in the order of the enum, by door_at and door_number alike

    def numbering(self):
        if self.consts["PLAN_DOORS"] != len(self.doors):
            raise Refused("PLAN_DOORS is not the number of doors")
        want = [("if", ("bin", "==", ("name", "n"), ("num", i)), [("return", ("field", ("name", "Door"), d))], [])
                for i, d in enumerate(self.doors[:-1])] + [("return", ("field", ("name", "Door"), self.doors[-1]))]
        if body(self.fns["door_at"]) != want:
            raise Refused("door_at does not number the doors in order")
        cases = [(d, [("return", ("num", i))]) for i, d in enumerate(self.doors)]
        if body(self.fns["door_number"]) != [("match", ("name", "d"), cases)]:
            raise Refused("door_number does not number the doors in order")

    def table(self, name, params, ask):
        """A function that is one match on a door, as a list of what holds at each door."""
        f = self.fns[name]
        b = body(f)
        if f.params != params or len(b) != 1 or b[0][0] != "match" or b[0][1] != ("name", "d"):
            raise Refused(f"{name} has changed shape")
        if sorted(c for c, _ in b[0][2]) != sorted(self.doors):
            raise Refused(f"{name} does not answer for each door once")
        out = "F"
        for door, then in reversed(b[0][2]):
            if len(then) != 1 or then[0][0] != "return":
                raise Refused(f"{name}: case {door}")
            out = either(both(f"(d = DOOR_{door})", ask(then[0][1])), out)
        return out

    def serves(self):
        return "\\q d. " + self.table("server_of", [("Door", "d")], lambda e: f"(q = {self.enum(e)})")

    def may_use(self):
        env = {"role": ("Role", "q")}
        return "\\q d. " + self.table("may_use", [("Role", "role"), ("Door", "d")], lambda e: self.says(e, True, env))

    def enum(self, e):
        if e[0] == "field" and e[1][0] == "name" and e[2] in self.enums.get(e[1][1], []):
            return f"{e[1][1].upper()}_{e[2]}"
        raise Refused(f"not a named choice: {e}")

    # -- values: (type, text)

    def new(self, name):
        self.fresh += 1
        self.bound.append(f"{name[0]}{self.fresh}")
        return self.bound[-1]

    def value(self, e, env):
        if e[0] == "name":
            if e[1] in env:
                return env[e[1]]
            if e[1] == "OBJ_NONE":
                return ("int", "0")
            if e[1] in self.rights:
                return ("right", e[1])
        if e[0] == "at":
            kind, text = self.value(e[1], env)
            if (kind, e[2][0]) == ("doors", "call"):        # doors[door_number(d)]
                call = e[2]
                if call[1] != ("name", "door_number"):
                    raise Refused("which door")
                door = self.value(call[2][0], env)
                if door[0] != "Door":
                    raise Refused("which door")
                return ("int", f"(dr {door[1]})")
            index = self.value(e[2], env)
            if kind == "doors" and index[0] == "door number":
                return ("int", f"(dr {index[1]})")
            if index[0] == "int":
                if kind == "threads":
                    return ("int", f"(th {index[1]})")
                if kind == "programs":
                    return ("program", index[1])
                if kind in ("pages", "slots"):
                    return ({"pages": "Page", "slots": "Slot"}[kind], index[1])
        if e[0] == "field":
            if e[1][0] == "name" and e[1][1] in self.enums:
                return (e[1][1], self.enum(e))
            kind, text = self.value(e[1], env)
            if kind == "Started" and e[2] in ("threads", "doors"):
                return (e[2], "")
            known = {("Started", "kernel"): ("Kernel", "k"), ("Started", "registers"): ("int", "rg"),
                     ("Plan", "programs"): ("programs", ""), ("Plan", "edition"): ("Edition", "ed"), ("Plan", "balances"): ("bool", "bal"),
                     ("program", "role"): ("Role", f"(ro {text})"), ("Kernel", "pages"): ("pages", ""), ("Kernel", "slots"): ("slots", "")}
            if (kind, e[2]) in known:
                return known[(kind, e[2])]
            if kind in MODELLED and e[2] in MODELLED[kind] and e[2] not in ("used", "kind", "pages"):
                return ("rights" if e[2] == "rights" else "int", f"(k {kind}_{e[2]} {text})")
        if e[0] == "bin" and e[1] == "+" and e[3] == ("num", 1):
            kind, text = self.value(e[2], env)
            if kind == "int":
                return ("int", f"(SUC {text})")
        if e[0] == "bin" and e[1] == "/" and is_name(e[3], "OBJ_SLOTS"):
            kind, text = self.value(e[2], env)
            if kind == "int":
                return ("int", f"(pg {text})")
        if e[0] == "call" and e[1] == ("name", "door_at") and len(e[2]) == 1:
            kind, text = self.value(e[2][0], env)
            if kind == "door number":
                return ("Door", text)
        if e[0] == "call" and e[1] == ("name", "server_of") and len(e[2]) == 1:
            kind, text = self.value(e[2][0], env)
            if kind == "Door":
                return ("server", text)
        raise Refused(f"cannot read the value {e}")

    # -- conditions: the text of "e is `want`"

    def says(self, e, want, env):
        if e in (("name", "true"), ("name", "false")):
            return "T" if (e[1] == "true") == want else "F"
        if e[0] == "un" and e[1] == "!":
            return self.says(e[2], not want, env)
        if e[0] == "bin" and e[1] in ("&&", "||"):
            join = both if (e[1] == "&&") == want else either
            return join(self.says(e[2], want, env), self.says(e[3], want, env))
        if e[0] == "bin" and e[1] in ("==", "!="):
            return self.equal(e[2], e[3], want == (e[1] == "=="), env)
        if e[0] == "bin" and e[1] == ">":
            a, b = self.value(e[2], env), self.value(e[3], env)
            if a[0] == b[0] == "int":
                return self.yes(f"({a[1]} <= {b[1]})", not want)
        if e[0] == "name" and env.get(e[1], ("",))[0] == "condition":
            return self.says(env[e[1]][1], want, env[e[1]][2])
        if e[0] == "call":
            return self.asked(e, want, env)
        kind, text = self.value(e, env)
        if kind != "bool":
            raise Refused(f"cannot read the condition {e}")
        return self.yes(text, want)

    @staticmethod
    def yes(text, want):
        return text if want else f"(~{text})"

    def equal(self, a, b, want, env):
        if a[0] == "bin" and a[1] in "|&":
            return self.rights_test(a, b, want, env)
        x, y = self.value(a, env), self.value(b, env)
        if x[0] == "server" and y[0] == "Role":
            return self.yes(f"(SERVES {y[1]} {x[1]})", want)
        if x[0] != y[0] or x[0] not in ("int", "Role", "Door", "Edition", "door number"):
            raise Refused(f"cannot compare {a} with {b}")
        return self.yes(f"({x[1]} = {y[1]})", want)

    def rights_test(self, a, b, want, env):
        """(v | A) == A: v has no right outside A. (v & r) == r: v has the right r. A set of rights may
        hold bits without a name, so these are read only where the answer is yes."""
        if not want:
            raise Refused("a test that rights are missing")
        if a[1] == "&":
            held, right = self.value(a[2], env), self.value(a[3], env)
            if held[0] == "rights" and right[0] == "right" and self.value(b, env) == right:
                return f"(has {held[1]} {right[1]})"
        else:
            first, names = self.alternatives(a)
            rest, same = self.alternatives(b)
            held = self.value(first, env)
            if held[0] == "rights" and set(names) <= set(self.rights) and names and names == [rest[1]] + same and rest[0] == "name":
                r = self.new("r")
                return f"(!{r}. has {held[1]} {r} ==> " + " \\/ ".join(f"{r} = {n}" for n in names) + ")"
        raise Refused(f"cannot read the test of rights {a} == {b}")

    def alternatives(self, e):
        names = []
        while e[0] == "bin" and e[1] == "|":
            if e[3][0] != "name":
                raise Refused("rights are named one by one")
            names.insert(0, e[3][1])
            e = e[2]
        return e, names

    def asked(self, e, want, env):
        name = e[1][1] if e[1][0] == "name" else ""
        if name == "slot_works" and len(e[2]) == 2 and self.value(e[2][0], env) == ("Kernel", "k"):
            at = self.value(e[2][1], env)
            if at[0] == "int":
                return self.yes(f"(SLOT_WORKS al k {at[1]})", want)
        if name == "may_use":
            q, d = [self.value(a, env) for a in e[2]]
            if (q[0], d[0]) == ("Role", "Door"):
                return self.yes(f"(MAY_USE {q[1]} {d[1]})", want)
        if name not in self.fns or self.fns[name].result != "bool" or not want:
            raise Refused(f"cannot read the question {e}, answered {want}")
        f = self.fns[name]
        if len(f.params) != len(e[2]):
            raise Refused(f"{name}: wrong number of arguments")
        args = []
        for (kind, param), a in zip(f.params, e[2]):
            got = self.value(a, env)
            if kind in ("Started", "Plan"):
                if got[0] != kind:
                    raise Refused(f"{name}: another {kind}")
                continue
            if got[0] not in (kind, "right") or (got[0] == "right" and param != "right"):
                raise Refused(f"{name}: {a} is not a {kind}")
            args.append(got[1])
        self.define(name)
        return f"({' '.join([name.upper(), WORLD] + args)})"

    # -- functions

    def define(self, name):
        if name in self.done:
            if not self.done[name]:
                raise Refused(f"{name} calls itself")
            return
        self.done[name] = False
        f, env, params = self.fns[name], {}, []
        for i, (kind, param) in enumerate(f.params):
            if kind in ("Started", "Plan"):
                env[param] = (kind, "")
                continue
            if kind not in ("int", "Role", "Door"):
                raise Refused(f"{name}: a parameter of type {kind}")
            text = f"arg{i}"
            params.append(text)
            env[param] = ("right" if param == "right" else kind, text)
        text = self.answer(body(f), env, None)
        self.out.append((name.upper(), " ".join([WORLD] + params), text))
        self.done[name] = True

    def answer(self, stmts, env, loop):
        """The text of "these statements return true"; in a loop over all, "none of them returns false"."""
        if not stmts:
            if loop is None:
                raise Refused("a function ends without an answer")
            return "T" if loop == "all" else "F"
        s, rest = stmts[0], stmts[1:]
        if s[0] == "continue" and loop:
            return "T" if loop == "all" else "F"
        if s[0] == "return":
            if loop and s[1] != ("name", "false" if loop == "all" else "true"):
                raise Refused("a loop returns more than one answer")
            return self.says(s[1], True, env)
        if s[0] == "let":
            return self.let(s, rest, env, loop)
        if s[0] == "if" and not s[3] and len(s[2]) == 1 and s[2][0][0] in ("return", "continue"):
            then = self.answer(s[2], env, loop)
            if then == "T":
                return either(self.says(s[1], True, env), self.answer(rest, env, loop))
            if then == "F":
                return both(self.says(s[1], False, env), self.answer(rest, env, loop))
            return either(both(self.says(s[1], True, env), then), both(self.says(s[1], False, env), self.answer(rest, env, loop)))
        if s[0] == "loop":
            return self.loop(s, rest, env, loop)
        raise Refused(f"cannot read the statement {s}")

    def let(self, s, rest, env, loop):
        _, kind, name, e = s
        if name in env:
            raise Refused(f"{name} is given twice")
        if e[0] == "call" and e[1] == ("name", "own_slot") and kind == "int":
            k, me, slot = [self.value(a, env) for a in e[2]]
            if (k, me[0], slot[0]) != (("Kernel", "k"), "int", "int"):
                raise Refused(f"cannot read {e}")
            c = self.new("c")
            inner = self.answer(rest, {**env, name: ("int", c)}, loop)
            return f"(?{c}. OWN_SLOT al si k {me[1]} {slot[1]} {c} /\\ {inner})"
        if kind == "bool":
            got = ("condition", e, env)
        else:
            got = self.value(e, env)
            if got[0] != {"ObjSlot": "Slot", "ObjPage": "Page"}.get(kind, kind):
                raise Refused(f"{name} is not a {kind}")
        return self.answer(rest, {**env, name: got}, loop)

    def loop(self, s, rest, env, outer):
        _, first, cond, step, inside = s
        ok = len(first) == 1 and first[0][:2] == ("let", "int") and first[0][3] == ("num", 0) and first[0][2] not in env
        i = first[0][2] if ok else ""
        if not ok or step != [("set", ("name", i), "+=", ("num", 1))] or cond[:3] != ("bin", "<", ("name", i)):
            raise Refused("a loop that does not count up from 0")
        v, kind, end = self.new(i), "int", cond[3]
        if is_name(end, "PLAN_DOORS"):
            kind, within = "door number", f"IS_DOOR {v}"
        elif end[0] == "call" and end[1][0] == "field" and end[1][2] == "len" and not end[2]:
            of = self.value(end[1][1], env)[0]
            if of not in ("slots", "pages", "programs"):
                raise Refused(f"a loop over {of}")
            within = f"PLACE {({'slots': 'ins', 'pages': 'inp', 'programs': 'ing'})[of]} {v}"
        elif end[0] == "bin" and end[1] == "*" and is_name(end[3], "OBJ_SLOTS") and end[2][0] == "field" and end[2][2] == "pages":
            page = self.value(end[2][1], env)
            if page[0] != "Page":
                raise Refused("a loop over the slots of something else")
            within = f"PLACE (inn (k Page_pages) {page[1]}) {v}"
        else:
            raise Refused(f"a loop up to {end}")
        answers = set(re.findall(r"\('return', \('name', '(\w+)'\)\)", repr(inside)))
        if len(answers) != 1 or not answers <= {"true", "false"}:
            raise Refused("a loop must return one answer")
        how = "all" if answers == {"false"} else "some"
        if outer and outer != how:
            raise Refused("a loop inside a loop that returns the other answer")
        text = self.answer(inside, {**env, i: (kind, v)}, how)
        after = self.answer(rest, env, outer)
        if how == "all":
            return both(f"(!{v}. {within} ==> {text})", after)
        return either(f"(?{v}. {within} /\\ {text})", after)


def one_way(root, src):
    """A system runs only if plan_start hands it out, and that happens in one place."""
    if src.count(LAST) != 1 or src.count("Start.Running(") != 1:
        raise Refused("a running system must be handed out once, straight after starts_safely")
    start = src[src.index("export Start plan_start(Plan p, int core) {"):]
    if start.index(LAST) > start.index("\n}\n") or not re.search(r"\bStarted s = new Started\{", start) or re.search(r"\bp(\.\w+)* = ", start):
        raise Refused("plan_start has changed shape")
    for path in sorted(glob.glob(os.path.join(root, "kernel", "**", "*.cap"), recursive=True)):
        rel = os.path.relpath(path, root)
        if path.endswith("_tests.cap") or rel in (SOURCE, "kernel/helm/objects_trace.cap"):
            continue
        text = re.sub(r"//[^\n]*", "", open(path).read())
        if "Start.Running(" in text or "new Started" in text or (rel != KERNEL and re.search(r"\bkernel_new\(|\bnew Kernel\b", text)):
            raise Refused(f"{rel} may start a system without a plan")


def generate(root):
    src = open(os.path.join(root, SOURCE)).read()
    kernel = open(os.path.join(root, KERNEL)).read()
    rights = re.findall(r"^export const int (MAY_\w+) = ", kernel, re.M)
    slot_in = functions(kernel)["slot_in"]
    if [n for _, n in slot_in.params] != ["k", "cnode", "slot"] or tokens(slot_in.text) != tokens(SLOT_IN):
        raise Refused("slot_in has changed")
    one_way(root, src)
    plan = Plan(src, rights)
    plan.define(ENTRY)
    out = [f"// Generated by tools/hol_plan_check.py from {SOURCE}: do not edit.", "//",
           "// What a system must satisfy to start, as HOL terms. The tool's first lines say how the source is",
           "// read and what each name stands for; lib/hol/plan_start.cap uses the terms.", "",
           "// The names every check may use, and the numbers they speak of.", f'export const string PLAN_WORLD = "{WORLD}";',
           f'export const string PLAN_NUMBERS = "{" ".join([f"arg{i}" for i in range(5)] + plan.bound)}";', "",
           "// server_of: role q serves door d.", f"export string plan_serves() {{ return {quoted(plan.serves())}; }}", "",
           "// may_use: role q may use door d.", f"export string plan_may_use() {{ return {quoted(plan.may_use())}; }}", "",
           "// The choices of an enum, in order. The doors are numbered from 1, as stored numbers.",
           "export List<string> plan_choices(string of) {", "    List<string> out = new List<string>();"]
    for name in ("Edition", "Role", "Door"):
        out.append(f'    if (of == "{name}") {{')
        out += [f'        out.push("{name.upper()}_{c}");' for c in plan.enums[name]]
        out.append("    }")
    out += ["    return out;", "}", "", "export struct PlanCheck { string name; string params; string says; }", "",
            "// The functions, each after those it calls: each term says that the function answers true.",
            "export List<PlanCheck> plan_checks() {", "    List<PlanCheck> out = new List<PlanCheck>();"]
    for name, params, text in plan.out:
        out.append(f'    out.push(new PlanCheck{{name: "{name}", params: "{params}", says: {quoted(text)}}});')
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
            print(f"{OUTPUT} is out of date: run python3 tools/hol_plan_check.py .")
            return 1
        print(f"{OUTPUT} is what {SOURCE} says")
        return 0
    open(path, "w").write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
