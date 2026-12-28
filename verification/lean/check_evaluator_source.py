#!/usr/bin/env python3
"""Check that the Lean theorems about the CCAM evaluator are about its Capstan source as it is now.

    check_evaluator_source.py
    check_evaluator_source.py --write
    check_evaluator_source.py --lean [--count N] [--seed S]

The theorems in CapstanVerification/Source are about the syntax trees in
CapstanVerification/Source/EvaluatorSource.lean. `source_export.cap` writes those trees from the
evaluator's source with the compiler's own lexer and parser. Without an option, this script

* runs the exporter again and fails if the committed trees differ, or if they were written from
  another version of the files that hold the evaluator (by git blob id), so that a change to the
  evaluator cannot leave the theorems about older code;
* changes a copy of the source in several places and fails if the exporter does not notice.

`--write` renews the file. `lake build` then says which proofs the change affects.

`--lean` tests what the theorems take for granted: the meaning that Lang.lean gives the trees, and the
first heap in Layout.lean. For the fixed programs and N random ones it compares both with what Capstan
does, and for 4 N programs with a fault it compares what the validator says. `verification/ccam_lean_evaluator_tests.cap` is a small committed set, which `tests/run.sh` runs
without Lean; `--lean --write` renews it. Run `lake build CapstanVerification` first.

Needs `bin/capstan`; only `--lean` needs Lean.
"""
import argparse
import hashlib
import os
import pathlib
import subprocess
import sys
import tempfile

LEAN = pathlib.Path(__file__).resolve().parent
ROOT = LEAN.parent.parent
COMMITTED = LEAN / "CapstanVerification/Source/EvaluatorSource.lean"
TOOL = ["compiler/ast.cap", "compiler/lexer.cap", "compiler/parser.cap",
        "verification/lean/source_export.cap"]
SOURCES = ["verification/ccam_core.cap", "verification/ccam_calls.cap",
           "verification/ccam_memory_unwind_model.cap", "verification/ccam_memory_store_model.cap",
           "verification/ccam_memory_reservation.cap", "verification/ccam_native_x64.cap",
           "verification/ccam_direct_elf.cap", "verification/native_elf64.cap",
           "verification/native_link_model.cap", "verification/native_rel32.cap",
           "verification/native_binary_fields.cap", "verification/native_alu_encoding.cap"]

# The files that hold the evaluator and the emitters; the others hold only the memory manager's unwinding.
PINNED = [SOURCES[0], SOURCES[1], *SOURCES[5:]]
TESTS = ROOT / "verification/ccam_lean_evaluator_tests.cap"
TESTS_ARGS = (3, 1)
BATCH = 20
FRONT = ["compiler/ast.cap", "compiler/lexer.cap", "compiler/parser.cap", "compiler/checker.cap"]

# (file, text, replacement): each changes what the evaluator does.
MUTATIONS = [
    ("verification/ccam_calls.cap", "if (machine.steps >= machine.max_steps) {",
     "if (machine.steps > machine.max_steps) {"),
    ("verification/ccam_calls.cap", "pc: 0,\n            registers: new_registers,",
     "pc: 1,\n            registers: new_registers,"),
    ("verification/ccam_core.cap", "if (!reg.initialized) {", "if (reg.initialized) {"),
    ("verification/ccam_calls.cap", "if (seen[site.instruction_index]) {",
     "if (!seen[site.instruction_index]) {"),
    ("verification/ccam_native_x64.cap", "    jo .Lcap_trap_overflow", "    jc .Lcap_trap_overflow"),
    ("verification/ccam_native_x64.cap", "(register_count + register_index + 1) * 8", "(register_count + register_index) * 8"),
    # The direct backend, its checks, its linker and its header.
    ("verification/ccam_direct_elf.cap", "code.push(132 + reg * 8);", "code.push(68 + reg * 8);"),
    ("verification/ccam_direct_elf.cap", "int fuel = overflow + 2;", "int fuel = overflow + 3;"),
    ("verification/ccam_direct_elf.cap", "ccam_direct_visit(work, seen, ins.next_first);", "ccam_direct_visit(work, seen, 0);"),
    ("verification/ccam_direct_elf.cap", "const int CCAM_DIRECT_CALL_REGISTERS = 15;", "const int CCAM_DIRECT_CALL_REGISTERS = 16;"),
    ("verification/native_link_model.cap", "native_rel32_encode(field + 4, target)", "native_rel32_encode(field, target)"),
    ("verification/native_elf64.cap", "native_elf_field(output, 2, 2);", "native_elf_field(output, 3, 2);"),
]


def blob_id(path):
    data = path.read_bytes()
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def export(sources):
    """The Lean module for these files, or None after printing why there is none."""
    run = subprocess.run([ROOT / "bin/capstan", "run", *TOOL, "--", *sources], cwd=ROOT,
                         capture_output=True, text=True)
    if run.returncode != 0:
        print((run.stdout + run.stderr)[-2000:])
        return None
    # println doubles every backslash of text made at run time.
    return run.stdout.replace("\\\\", "\\")


def with_ids(module):
    ids = "".join(f"-- {name} is git blob {blob_id(ROOT / name)}\n" for name in PINNED)
    return ids + module


def check_mutations(module):
    ok = True
    for name, old, new in MUTATIONS:
        text = (ROOT / name).read_text()
        if old not in text:
            print(f"{name} no longer has the text {old!r}: choose another change to test")
            ok = False
            continue
        with tempfile.TemporaryDirectory() as tmp:
            changed = pathlib.Path(tmp) / "changed.cap"
            changed.write_text(text.replace(old, new, 1))
            got = export([str(changed) if s == name else s for s in SOURCES])
        if got is None or got == module:
            print(f"a change to {name} was not noticed: {old!r} to {new!r}")
            ok = False
    if ok:
        print(f"{len(MUTATIONS)} changes to the evaluator were each noticed")
    return ok


def generate(count, seed):
    return subprocess.run(["lake", "env", "lean", "--run", "CompilerOutputCheck.lean", "evaluator",
                           str(count), str(seed)], cwd=LEAN, check=True, capture_output=True,
                          text=True).stdout


def compare(count, seed):
    """Run one generated test; return how many programs of each kind agree, or None."""
    # Beside the evaluator, because the test imports it by a relative name.
    fd, name = tempfile.mkstemp(suffix=".cap", prefix="lean_evaluator_", dir=ROOT / "verification")
    try:
        with os.fdopen(fd, "w") as f:
            f.write(generate(count, seed))
        run = subprocess.run([ROOT / "bin/capstan", "test", *FRONT, name], cwd=ROOT,
                             capture_output=True, text=True)
    finally:
        os.unlink(name)
    lines = (run.stdout + run.stderr).splitlines()
    runs, faults = (sum(f"pass  Lean reading of the {what}" in line for line in lines)
                    for what in ("evaluator", "validator"))
    if run.returncode != 0 or runs == 0 or (faults == 0 and count > 0):
        print("\n".join(line for line in lines if "  pass  " not in line)[-3000:])
        return None
    return runs, faults


def check_lean(count, seed):
    same = TESTS.read_text() == generate(*TESTS_ARGS)
    print(f"{TESTS.name} is " + ("up to date" if same else "out of date: run with --lean --write"))
    # In batches, because the compiler limits the size of one program.
    runs = faults = 0
    for batch, start in enumerate(range(0, max(count, 1), BATCH)):
        got = compare(min(BATCH, count - start), seed + batch)
        if got is None:
            return False
        runs, faults = runs + got[0], faults + got[1]
    print(f"evaluator: Lean and Capstan agree on {runs} programs")
    print(f"validator: Lean and Capstan give the same answer for {faults} programs with a fault")
    return same


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--write", action="store_true")
    p.add_argument("--lean", action="store_true")
    p.add_argument("--count", type=int, default=100)
    p.add_argument("--seed", type=int, default=1)
    a = p.parse_args()
    if a.lean:
        if a.write:
            TESTS.write_text(generate(*TESTS_ARGS))
            return 0
        return 0 if check_lean(a.count, a.seed) else 1
    module = export(SOURCES)
    if module is None:
        return 1
    if a.write:
        COMMITTED.write_text(with_ids(module))
        return 0
    same = COMMITTED.exists() and COMMITTED.read_text() == with_ids(module)
    print(f"{COMMITTED.name} is " + ("up to date" if same else
          "out of date: run check_evaluator_source.py --write, then lake build"))
    return 0 if check_mutations(module) and same else 1


if __name__ == "__main__":
    sys.exit(main())
