#!/usr/bin/env python3
"""Checked memory in the native collector (lib/native/rt.cap, "checked memory").

usage: checked_collector.py ROOT CAPSTANC WORKDIR

1. Raw memory (rt_peek, rt_poke, rt_zero, rt_actor_copy) is used only by the functions the section
   names: every other function in rt.cap reaches memory through a checked accessor.
2. Fault injection: each mutation below plants one collector bug in a copy of rt.cap.
   The program built with it must stop with status 101 and the expected message,
   never run on with corrupted memory. The unmutated runtime must give the expected
   output, so a mutation that stops the program can only be the check firing.
"""
import os
import re
import subprocess
import sys

RAW_USERS = {
    # the intrinsics' own declarations
    "rt_peek", "rt_poke", "rt_zero", "rt_atomic_cas", "rt_atomic_add", "rt_atomic_swap", "rt_atomic_fence",
    # accessors, one region each
    "rt_word", "rt_set_word", "rt_in_heap", "rt_hword", "rt_set_hword", "rt_bitmap_at",
    "rt_mark_pop", "rt_mark_clear", "rt_table", "rt_stack_word", "rt_text_word",
    "rt_image_word",   # the executable's ELF and program headers, words 0..28 (ASLR and DEP start-up check)
    # hot paths, checked inline
    "rt_init_block", "rt_set_start", "rt_is_start", "rt_mark_word", "rt_trace",
    "rt_safepoint", "rt_sweep", "rt_clear_marks",
    # the actor runtime's own memory (concurrency step N2)
    "rt_area_word", "rt_actor_set", "rt_actor_start", "rt_actor_reserve", "rt_actor_wipe", "rt_actor_heap_end",
    # and a message on its way (step N3)
    "rt_actor_copy", "rt_actor_pack_set", "rt_actor_pack_word", "rt_actor_pack_ref", "rt_actor_pack_drop", "rt_actor_pack_copy", "rt_actor_unpack",
    # the lock on it, the claim on a heap, and a new thread's own words (step N4)
    "rt_world_lock", "rt_world_unlock", "rt_quota_more", "rt_actor_worker_new", "rt_actor_worker_start", "rt_actor_threads_end",
    # words that all threads share, in the first copy of the fixed words
    "rt_seachest_process_flags", "rt_seachest_jitter_steps", "rt_actor_stdin_left",
}

PROGRAM = """
struct Tree { int value; Tree? left; Tree? right; string tag; }

Tree build(int depth, int base) {
    string junk = "garbage " + int_to_str(base);
    if (depth == 0) { return new Tree{value: base, left: none, right: none, tag: junk}; }
    Tree l = build(depth - 1, base * 2);
    Tree r = build(depth - 1, base * 2 + 1);
    return new Tree{value: base, left: l, right: r, tag: junk + junk};
}

int sum(Tree? t) {
    if (let n = t) { return n.value + sum(n.left) + sum(n.right); }
    return 0;
}

int main() {
    int total = 0;
    for (int round = 0; round < 6; round += 1) {
        Tree t = build(8, 1);
        List<string> words = new List<string>();
        for (int i = 0; i < 300; i += 1) { words.push("w" + int_to_str(i * round)); }
        total += sum(t) + words.len();
    }
    println("total " + int_to_str(total));
    return 0;
}
"""
EXPECTED = "total 786696\n"

# (name, text in rt.cap, replacement, environment, expected message)
MUTATIONS = [
    ("full collection's mark-clearing walk reads a size that is not a whole number of words",
     "        int size = rt_peek(p + 8);\n        if (size < 16 || (size & 7) != 0 || size > hi - p) { rt_mem_fault(\"a corrupted block size\", \"CWE-787\"); }\n        if ((hdr & 1) == 1 && hdr != free)",
     "        int size = rt_peek(p + 8) + 4;\n        if (size < 16 || (size & 7) != 0 || size > hi - p) { rt_mem_fault(\"a corrupted block size\", \"CWE-787\"); }\n        if ((hdr & 1) == 1 && hdr != free)",
     {"CAPSTAN_GC_STRESS": "1"}, "a corrupted block size [CWE-787 prevented]"),
    ("block size corrupted by the allocator",
     "    rt_poke(block + 8, size);\n    rt_set_start(block, true);",
     "    rt_poke(block + 8, size + 1048576);\n    rt_set_start(block, true);",
     {"CAPSTAN_GC_STRESS": "1"}, "corrupted size"),
    ("free-list link written outside the heap",
     "    rt_set_hword(block + 16, rt_link(head));",
     "    rt_set_hword(block - 1073741824, rt_link(head));",
     {"CAPSTAN_GC_STRESS": "1"}, "a write outside the heap [CWE-787 prevented]"),
    ("fixed word written past the collector's words",
     "    if (run != 0) { rt_set_word(RT_D_HEAP, run); }\n    rt_set_word(RT_D_LIVE, live);",
     "    if (run != 0) { rt_set_word(RT_D_HEAP, run); }\n    rt_set_word(RT_D_LIVE + RT_D_FIXED_END, live);",
     {"CAPSTAN_GC_STRESS": "1"}, "outside the collector's fixed words [CWE-787 prevented]"),
    ("frame walk that does not climb the stack",
     "        top = f + 16;",
     "        top = f + 1048576;",
     {"CAPSTAN_GC_STRESS": "1"}, "a frame below the one it called [CWE-835 prevented]"),
    ("layout descriptor read outside the compiler's tables",
     "    int desc = hdr0 & ~RT_HDR_BITS;\n    int kind = rt_table(desc);",
     "    int desc = hdr0 & ~RT_HDR_BITS;\n    int kind = rt_table(desc - 268435456);",
     {"CAPSTAN_GC_STRESS": "1"}, "a read outside the compiler's tables [CWE-125 prevented]"),
    ("sweep bounds corrupted",
     "    rt_check_sweep(base, end);",
     "    end = end + 1073741824;\n    rt_check_sweep(base, end);",
     {"CAPSTAN_GC_STRESS": "1"}, "a sweep outside the heap [CWE-787 prevented]"),
    # rt_trace marks in one loop with the mark stack's push and pop written out in it, and
    # the sweep links short dead runs itself: each check those paths make has a fault of
    # its own below, because a fault planted in rt_mark_word, rt_mark_pop or rt_free_block
    # no longer reaches them. (The descriptor fault above reaches only the first block of
    # a collection, which is read before the loop.)
    ("trace given a stack that is not the mark stack",
     "    if (block != 0) { rt_trace(block, stack); }",
     "    if (block != 0) { rt_trace(block, stack + 8); }",
     {"CAPSTAN_GC_STRESS": "1"}, "not the mark stack [CWE-787 prevented]"),
    ("trace started at an address that is not a block",
     "    if (block != 0) { rt_trace(block, stack); }",
     "    if (block != 0) { rt_trace(block + 4, stack); }",
     {"CAPSTAN_GC_STRESS": "1"}, "tracing a block outside the heap [CWE-125 prevented]"),
    ("layout descriptor of a popped block read outside the compiler's tables",
     "            desc = hdrp & ~RT_HDR_BITS;\n            kind = rt_table(desc);",
     "            desc = hdrp & ~RT_HDR_BITS;\n            kind = rt_table(desc - 268435456);",
     {"CAPSTAN_GC_STRESS": "1"}, "a read outside the compiler's tables [CWE-125 prevented]"),
    ("size of a popped block corrupted",
     "            size = rt_peek(block + 8);",
     "            size = rt_peek(block + 8) + 1048576;",
     {"CAPSTAN_GC_STRESS": "1"}, "tracing a block of corrupted size [CWE-125 prevented]"),
    ("reference field offset past its block",
     "                off = 16 + 8 * rt_peek(desc + 16 + 8 * j);",
     "                off = 16 + 8 * rt_peek(desc + 16 + 8 * j) + 1048576;",
     {"CAPSTAN_GC_STRESS": "1"}, "a reference field outside its block [CWE-125 prevented]"),
    ("misaligned block pushed on the mark stack",
     "rt_poke(stack + 8 + 8 * depth, v - 16)",
     "rt_poke(stack + 8 + 8 * depth, v - 12)",
     {"CAPSTAN_GC_STRESS": "1"}, "tracing a block outside the heap [CWE-125 prevented]"),
    ("mark-stack depth corrupted before a push",
     "                        rt_poke(v - 16, hdr | 1);",
     "                        rt_poke(v - 16, hdr | 1);\n                        depth += 1048576;",
     {"CAPSTAN_GC_STRESS": "1"}, "mark stack overflow [CWE-787 prevented]"),
    # A depth corrupted by a push is caught by whichever check meets it first: the pop check
    # when the block being traced has no further unmarked reference, the next push's check
    # when it has one. Which that is depends on what is already marked, so each case is run
    # under a policy that makes it certain: with generations off every collection is full
    # and this program meets the pop check; with the default policy a minor collection meets
    # the push check. The fault before a pop below reaches the pop check alone.
    ("mark-stack depth corrupted by a push (every collection full)",
     "                        depth += 1;",
     "                        depth += 1048576;",
     {"CAPSTAN_GC_STRESS": "1", "CAPSTAN_GC_GEN": "0"}, "mark stack corrupted [CWE-125 prevented]"),
    ("mark-stack depth corrupted by a push (default policy)",
     "                        depth += 1;",
     "                        depth += 1048576;",
     {"CAPSTAN_GC_STRESS": "1"}, "mark stack overflow [CWE-787 prevented]"),
    ("mark-stack depth corrupted before a pop",
     "        if (depth != 0) {\n            if (depth < 0 || 16 * depth > top - base)",
     "        if (depth != 0) {\n            depth += 1048576;\n            if (depth < 0 || 16 * depth > top - base)",
     {"CAPSTAN_GC_STRESS": "1"}, "mark stack corrupted [CWE-125 prevented]"),
    ("sweep's linking of a dead run steps past a block",
     "                        q += s;",
     "                        q += s + 8;",
     {"CAPSTAN_GC_STRESS": "1"}, "a corrupted block size [CWE-787 prevented]"),
    ("sweep reads a block size that is not a whole number of words",
     "        int size = rt_peek(p + 8);\n        if (size < RT_MIN_BLOCK",
     "        int size = rt_peek(p + 8) + 4;\n        if (size < RT_MIN_BLOCK",
     {"CAPSTAN_GC_STRESS": "1"}, "a corrupted block size [CWE-787 prevented]"),
    ("sweep that stops short of the bump pointer",
     "    while (end - p >= 16) {",
     "    while (end - p >= 48) {",
     {"CAPSTAN_GC_STRESS": "1"}, "a corrupted block size [CWE-787 prevented]"),
    ("free descriptor that looks like a marked header",
     "    int free = rt_word(RT_D_FREE_DESC);\n    for (int h = 0;",
     "    int free = rt_word(RT_D_FREE_DESC) | 1;\n    for (int h = 0;",
     {"CAPSTAN_GC_STRESS": "1"}, "a corrupted free descriptor [CWE-787 prevented]"),
    ("group of small blocks cut larger than the block it comes from",
     "                int first = rt_hword(group + 8) - size * (count - 1);",
     "                int first = rt_hword(group + 8) - size * count;",
     {"CAPSTAN_GC_STRESS": "1"}, "a corrupted block size [CWE-787 prevented]"),
]

FN = re.compile(r"^(?:export )?[A-Za-z][A-Za-z0-9_<>?]* +(rt_[a-z0-9_]+)\(")
RAW = re.compile(r"\b(rt_peek|rt_poke|rt_zero|rt_actor_copy|rt_atomic_\w+)\(")


def raw_users(text):
    users = {}
    current = None
    for no, line in enumerate(text.splitlines(), 1):
        m = FN.match(line)
        if m:
            current = m.group(1)
        code = line.split("//", 1)[0]
        if RAW.search(code):
            users.setdefault(current, []).append(no)
    return users


def build_and_run(capstanc, rt, src, out, env):
    b = subprocess.run([capstanc, "native", "-o", out, "--rt", rt, src],
                       capture_output=True, text=True)
    if b.returncode != 0:
        return None, "build failed: " + (b.stdout + b.stderr)[:400]
    os.chmod(out, 0o700)
    # Each fault names the check that must stop it, so the collector's other modes are set
    # by the fault's own environment only: a verification walk inherited from the caller
    # (CAPSTAN_GC_GEN_VERIFY, CAPSTAN_GC_VERIFY) would meet the corruption first.
    base = {k: v for k, v in os.environ.items()
            if k not in ("CAPSTAN_GC_GEN_VERIFY", "CAPSTAN_GC_VERIFY", "CAPSTAN_GC_GEN")}
    r = subprocess.run([out], capture_output=True, text=True, timeout=120,
                       env=dict(base, **env))
    return r, None


def main():
    root, capstanc, work = sys.argv[1], sys.argv[2], sys.argv[3]
    os.makedirs(work, exist_ok=True)
    with open(os.path.join(root, "lib/native/rt.cap")) as f:
        rt_text = f.read()
    failures = []

    users = raw_users(rt_text)
    for name, lines in sorted(users.items(), key=lambda kv: kv[1][0]):
        if name not in RAW_USERS:
            failures.append(f"{name} (lines {lines}) uses raw memory but is not a checked accessor")
    for name in sorted(RAW_USERS - set(users)):
        failures.append(f"{name} is listed as a raw-memory user but no longer is: update RAW_USERS")

    src = os.path.join(work, "prog.cap")
    with open(src, "w") as f:
        f.write(PROGRAM)
    rt_path = os.path.join(work, "rt.cap")
    with open(rt_path, "w") as f:
        f.write(rt_text)
    for env in ({}, {"CAPSTAN_GC_STRESS": "1"}):
        r, err = build_and_run(capstanc, rt_path, src, os.path.join(work, "prog"), env)
        if err or r.returncode != 0 or r.stdout != EXPECTED:
            failures.append(f"unmutated runtime {env}: {err or (r.returncode, r.stdout, r.stderr[:300])}")

    for i, (name, old, new, env, message) in enumerate(MUTATIONS):
        if rt_text.count(old) != 1:
            failures.append(f"mutation '{name}': its target occurs {rt_text.count(old)} times in rt.cap")
            continue
        path = os.path.join(work, f"rt_m{i}.cap")
        with open(path, "w") as f:
            f.write(rt_text.replace(old, new))
        r, err = build_and_run(capstanc, path, src, os.path.join(work, f"prog_m{i}"), env)
        if err:
            failures.append(f"mutation '{name}': {err}")
        elif r.returncode != 101 or message not in r.stderr:
            failures.append(f"mutation '{name}': expected status 101 and '{message}', "
                            f"got status {r.returncode}: {r.stderr.strip()[:300]!r}")

    if failures:
        print("\n".join(failures))
        return 1
    print(f"raw memory confined to {len(RAW_USERS)} checked functions; "
          f"{len(MUTATIONS)} injected collector faults each stopped with status 101")
    return 0


if __name__ == "__main__":
    sys.exit(main())
