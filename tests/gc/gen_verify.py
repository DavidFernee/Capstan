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


def generated_field_store(rt_dir, c_text):
    # Every emit_heap_store barrier on a field store of the generated program.
    n = len(re.findall(r"->f_\w+ = [^;]+; cap_gc_wb\(\w+\); ", c_text))
    if n == 0:
        raise SystemExit("FAIL injection 'generated field store': no barriered field store found")
    return re.sub(r"(->f_\w+ = [^;]+; )cap_gc_wb\(\w+\); ", r"\1", c_text)


INJECTIONS = [
    ("generated field store", generated_field_store),
    ("runtime list set", runtime_injection(
        "loc);\n    l->items[i] = v;\n    cap_gc_wb(l->items);\n}", "loc);\n    l->items[i] = v;\n}")),
    ("runtime list push growth", runtime_injection(
        "        cap_gc_wb(l);\n    }\n    l->items[l->len++] = v;\n    cap_gc_wb(l->items);",
        "    }\n    l->items[l->len++] = v;\n    cap_gc_wb(l->items);")),
    ("runtime map update of an existing key", runtime_injection(
        "if (pos >= 0) { m->vals[pos] = v; cap_gc_wb(m->vals); return; }",
        "if (pos >= 0) { m->vals[pos] = v; return; }")),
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


def main():
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    capstanc, runtime, cc = sys.argv[1], sys.argv[2], sys.argv[3]
    extra = sys.argv[4:]
    with tempfile.TemporaryDirectory() as tmp:
        c_path = os.path.join(tmp, "gen.c")
        subprocess.run([capstanc, "build", "-o", c_path, PROGRAM], check=True, capture_output=True)
        c_text = open(c_path).read()
        levels = [["-O0"], ["-O3"]]
        probe = subprocess.run([cc, "-O3", "-flto", "-x", "c", "-", "-o", os.path.join(tmp, "probe")],
                               input="int main(void){return 0;}", capture_output=True, text=True)
        if probe.returncode == 0:
            levels.append(["-O3", "-flto"])
        checks = 0
        for flags in levels:
            tag = "".join(flags)
            exe = build(cc, flags + extra, runtime, c_text, tmp, "clean" + tag)
            for stress in (1, 3, 50):
                r = run(exe, stress)
                if r.returncode != 0 or r.stdout != EXPECTED:
                    raise SystemExit(f"FAIL clean build {tag} at CAPSTAN_GC_STRESS={stress}: status {r.returncode}\n"
                                     + r.stderr.decode(errors="replace")[-1000:])
                checks += 1
            for i, (what, inject) in enumerate(INJECTIONS):
                rt_copy = os.path.join(tmp, f"rt{i}{tag}")
                shutil.copytree(runtime, rt_copy)
                exe = build(cc, flags + extra, rt_copy, inject(rt_copy, c_text), tmp, f"inj{i}{tag}")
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
