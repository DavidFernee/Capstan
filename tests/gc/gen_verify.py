#!/usr/bin/env python3
"""Fault injection for generational collection (docs/architecture/GENERATIONAL-GC.md §5).

usage: gen_verify.py <capstanc> <runtime dir> <cc> [extra cflags...]

Builds tests/gc/generational.cap with the C backend. The unmodified build must print
tests/gc/generational.out under CAPSTAN_GC_GEN_VERIFY=1 at several CAPSTAN_GC_STRESS
values. Then, for each kind of barrier site, one barrier is removed (from the generated C
or from a copy of the runtime) and the build must stop with the verification mode's
CWE-416 report: a verification mode that passed a program with a missing barrier would
prove nothing. Each build is made at -O0 and at -O3 (with -flto where the compiler
accepts it), so a reordering of stores around the barrier or the allocator would show.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PROGRAM = os.path.join(ROOT, "tests", "gc", "generational.cap")
EXPECTED = open(os.path.join(ROOT, "tests", "gc", "generational.out"), "rb").read()


def one(text, old, new, what):
    """Replace exactly one occurrence, or fail the test: an injection that edits nothing
    would make a passing run meaningless."""
    if text.count(old) != 1:
        raise SystemExit(f"FAIL injection '{what}': expected exactly one '{old}', found {text.count(old)}")
    return text.replace(old, new)


def runtime_injection(old, new):
    def apply(rt_dir, c_text):
        path = os.path.join(rt_dir, "capstan_rt.h")
        text = open(path).read()
        open(path, "w").write(one(text, old, new, old))
        return c_text
    return apply


def statement_end(text, i):
    depth = 0
    while i < len(text):
        c = text[i]
        if c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
        elif c == ";" and depth == 0:
            return i + 1
        i += 1
    return i


def generated_field_store(field):
    """Remove the barrier after every generated store to one field (one kind at a time);
    field may be an alternation of fields stored together, such as a grant's two."""
    def apply(rt_dir, c_text):
        out = []
        pos = 0
        removed = 0
        # The emitter writes `o -> f` (C source built as CSource separates its tokens).
        for m in re.finditer(r"(\w+) ?-> ?(?:%s) = " % field, c_text):
            if m.start() < pos:
                continue
            end = statement_end(c_text, m.end())
            wb = " cap_gc_wb(%s); " % m.group(1)
            if c_text.startswith(wb, end):
                out.append(c_text[pos:end])
                pos = end + len(wb) - 1
                removed += 1
        if not removed:
            raise SystemExit(f"FAIL injection 'generated store to {field}': no barriered store found")
        out.append(c_text[pos:])
        return "".join(out)
    return apply


def literal_allocated_first(rt_dir, c_text):
    """Undo the literal ordering of codegen.cap for one struct literal (the Box literal whose
    name starts "lit"): allocate first, then evaluate the fields, then the plain fresh stores.
    The literal can then be promoted by a collection inside its own fields, and its stores are
    no longer fresh."""
    m = None
    for c in re.finditer(r"cv_St_Box \* (cv_t\d+) = \(cv_St_Box \*\)cap_alloc\(sizeof\(cv_St_Box\)\); ", c_text):
        if 'CAP_LIT("lit", 3)' in c_text[max(0, c.start() - 400):c.start()]:
            m = c
            break
    if not m:
        raise SystemExit("FAIL injection 'literal': the Box literal was not found")
    i = m.start()
    depth = 0
    j = i
    while j > 0:                            # back to the literal's opening "({ "
        if c_text.startswith("})", j):
            depth += 1
        elif c_text.startswith("({ ", j):
            if depth == 0:
                break
            depth -= 1
        j -= 1
    stmt = m.group(0)
    return c_text[:j + 3] + stmt + c_text[j + 3:i] + c_text[m.end():]


INJECTIONS = [
    ("generated store to a string field", generated_field_store("cv_f_name"), "generational"),
    ("generated store to a struct field", generated_field_store("cv_f_next"), "generational"),
    ("generated store to an enum field", generated_field_store("cv_f_shape"), "generational"),
    ("generated store after unboxed optionals", generated_field_store("cv_f_owner"), "generational"),
    ("struct literal allocated before its fields", literal_allocated_first, "generational"),
    ("grant arguments (gen_authorize)", generated_field_store("recheck|args"), "grant_roots"),
    ("runtime list set", runtime_injection(
        "loc);\n    l->items[i] = v;\n    cap_gc_wb(l->items);\n}", "loc);\n    l->items[i] = v;\n}"), "generational"),
    ("runtime list push growth", runtime_injection(
        "        cap_gc_wb(l);\n    }\n    l->items[l->len++] = v;\n    cap_gc_wb(l->items);",
        "    }\n    l->items[l->len++] = v;\n    cap_gc_wb(l->items);"), "generational"),
    ("runtime map update of an existing key", runtime_injection(
        "if (pos >= 0) { m->vals[pos] = v; cap_gc_wb(m->vals); return; }",
        "if (pos >= 0) { m->vals[pos] = v; return; }"), "generational"),
    ("runtime map growth", runtime_injection(
        "        m->keys = nk; m->vals = nv; m->hashes = nh; m->cap = nc;\n        cap_gc_wb(m);",
        "        m->keys = nk; m->vals = nv; m->hashes = nh; m->cap = nc;"), "generational"),
]


def build(cc, flags, rt_dir, c_text, tmp, name):
    src = os.path.join(tmp, name + ".c")
    exe = os.path.join(tmp, name)
    open(src, "w").write(c_text)
    r = subprocess.run([cc] + flags + ["-std=gnu11", "-w", "-I" + rt_dir, src, "-o", exe],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"FAIL build {name}: {r.stderr[-2000:]}")
    return exe


def run(exe, stress):
    env = dict(os.environ, CAPSTAN_GC_STRESS=str(stress), CAPSTAN_GC_GEN_VERIFY="1")
    env.pop("CAPSTAN_GC_GEN", None)
    return subprocess.run([exe], capture_output=True, env=env, timeout=600)


PROGRAMS = ("generational", "grant_roots")


def main():
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    capstanc, runtime, cc = sys.argv[1], sys.argv[2], sys.argv[3]
    extra = sys.argv[4:]
    with tempfile.TemporaryDirectory() as tmp:
        c_texts = {}
        expected = {}
        for prog in PROGRAMS:
            c_path = os.path.join(tmp, prog + ".c")
            subprocess.run([capstanc, "build", "-o", c_path, os.path.join(ROOT, "tests", "gc", prog + ".cap")],
                           check=True, capture_output=True)
            c_texts[prog] = open(c_path).read()
            expected[prog] = open(os.path.join(ROOT, "tests", "gc", prog + ".out"), "rb").read()
        levels = [["-O0"], ["-O3"]]
        probe = subprocess.run([cc, "-O3", "-flto", "-x", "c", "-", "-o", os.path.join(tmp, "probe")],
                               input="int main(void){return 0;}", capture_output=True, text=True)
        if probe.returncode == 0:
            levels.append(["-O3", "-flto"])
        checks = 0
        for flags in levels:
            tag = "".join(flags)
            for prog in PROGRAMS:
                exe = build(cc, flags + extra, runtime, c_texts[prog], tmp, prog + "-clean" + tag)
                for stress in (1, 3, 50):
                    r = run(exe, stress)
                    if r.returncode != 0 or r.stdout != expected[prog]:
                        raise SystemExit(f"FAIL clean build of {prog} {tag} at CAPSTAN_GC_STRESS={stress}: status "
                                         f"{r.returncode}\n" + r.stderr.decode(errors="replace")[-1000:])
                    checks += 1
            for i, (what, inject, prog) in enumerate(INJECTIONS):
                rt_copy = os.path.join(tmp, f"rt{i}{tag}")
                shutil.copytree(runtime, rt_copy)
                exe = build(cc, flags + extra, rt_copy, inject(rt_copy, c_texts[prog]), tmp, f"inj{i}{tag}")
                r = run(exe, 1)
                err = r.stderr.decode(errors="replace")
                if r.returncode != 101 or "CWE-416" not in err or "CAPSTAN_GC_GEN_VERIFY" not in err:
                    raise SystemExit(f"FAIL injection '{what}' ({tag}): verification mode did not stop it "
                                     f"(status {r.returncode}): {err[-500:]}")
                checks += 1
        print(f"generational verification: clean runs pass and {len(INJECTIONS)} injected missing barriers "
              f"are stopped at {', '.join(''.join(f) for f in levels)} ({checks} runs)")


if __name__ == "__main__":
    main()
