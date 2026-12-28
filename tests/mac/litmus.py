#!/usr/bin/env python3
"""The order of memory accesses that actors rely on, on an ARM processor (tests/native/litmus.py is x86-64's).

Threads run the runtime's own atomic steps, as `capstanc native --macos` writes them, many times over, and count the
outcomes that must never be:

  handed over   x = 1; swap y, 1     | swap y, or compare and swap; read x     y new and x old
  added         the same with rt_atomic_add on the side that reads
  fence         x = 1; fence; read y | y = 1; fence; read x                    both old
  read first    read x; swap y, 1    | swap y; if it was 1, x = 1              x new: a read after its release
  lock          take; n = n + 1; give up   | the same                          a sum that lost some
  add           rt_atomic_add        | the same                                a sum that lost some
  ended         x = 1; the thread ends | wait for its end; read x              x old
  asleep        rt_world_lock, n = n + 1, rt_world_unlock, by 16 threads       a sum that lost some

and those that an ARM processor allows and x86-64 does not, which show that the threads run against each other closely
enough for the others to mean something, and that the order comes from these instructions:

  plain         x = 1; y = 1         | read y; read x                          y new and x old
  plain lock    given up with a plain store                                    a sum that lost some

The emulator on an x86-64 machine has that machine's order, so there the last two may be 0. `--pack OUT` writes the program
for a real Mac, where they must not be: OUT exits with 0 if all is well.

Usage: litmus.py ROOT CAPSTANC [--pack OUT]. Prints one line; exits with 0 if all is well, 1 if not, 3 if the emulator
or the C compiler for it is not installed.
"""
import os
import shutil
import subprocess
import sys
import tempfile

GCC, QEMU = "aarch64-linux-gnu-gcc", "qemu-aarch64"
START = "void rt_main_status(int code, int loc) {\n"
WORKER = "    rt_world_lock();\n    rt_actor_work(rt_actor_world());\n    rt_world_unlock();\n"
TESTS = r"""
// Each word has a cache line, and more, of its own.
int rt_lit_x(int m, int i) { return m + 4096 + 256 * i; }
int rt_lit_y(int m, int i) { return m + 4096 + 256 * (256 + 7 * i % 256); }

// Both threads leave here at about the same time.
void rt_lit_meet(int m, int me, int at) {
    if (me == 0) { while (rt_atomic_add(m + 256, 0) != at) { } }
    rt_atomic_swap(m + 256 * me, at);
    if (me == 1) { while (rt_atomic_add(m, 0) != at) { } }
}

// Whether this thread saw what it should not. r is the round's number, which no word had before.
int rt_lit_one(int m, int me, int shape, int i, int r) {
    int x = rt_lit_x(m, i);
    int y = rt_lit_y(m, i);
    if (shape == 4) {
        if (me == 0) { rt_poke(x, r); rt_atomic_fence(); return rt_peek(y); }
        rt_poke(y, r);
        rt_atomic_fence();
        return rt_peek(x);
    }
    if (me == 0) {
        if (shape == 5) {
            int before = rt_peek(x);
            rt_atomic_swap(y, r);
            if (before == r) { return 1; }
            return 0;
        }
        rt_poke(x, r);
        if (shape == 0) { rt_poke(y, r); } else { rt_atomic_swap(y, r); }
        return 0;
    }
    int v = 0;
    if (shape == 5) {
        if (rt_atomic_swap(y, r - 1) == r) { rt_poke(x, r); }
        return 0;
    }
    if (shape == 0) { v = rt_peek(y); }
    if (shape == 1) { v = rt_atomic_swap(y, r - 1); }
    if (shape == 2) { v = rt_atomic_cas(y, r, r); }
    if (shape == 3) { v = rt_atomic_add(y, 0); }
    if (v == r && rt_peek(x) != r) { return 1; }
    return 0;
}

// As rt_world_lock and rt_world_unlock, without the sleep.
void rt_lit_take(int lock) {
    if (rt_peek(lock) == 0 && rt_atomic_cas(lock, 0, 1) == 0) { return; }
    while (rt_atomic_swap(lock, 2) != 0) { while (rt_peek(lock) != 0) { } }
}

const int RT_LIT_ROUNDS = 4000;             // of 256 each

void rt_lit_run(int m, int me) {
    int at = 0;
    for (int shape = 0; shape < 6; shape += 1) {
        for (int n = 1; n <= RT_LIT_ROUNDS; n += 1) {
            int r = (shape * RT_LIT_ROUNDS + n) * 2;
            at += 1;
            rt_lit_meet(m, me, at);
            for (int i = 0; i < 256; i += 1) { rt_poke(m + 1048576 * (1 + me) + 8 * i, rt_lit_one(m, me, shape, i, r)); }
            at += 1;
            rt_lit_meet(m, me, at);
            if (me == 0) {
                int seen = 0;
                for (int i = 0; i < 256; i += 1) {
                    int a = rt_peek(m + 1048576 + 8 * i);
                    int b = rt_peek(m + 2097152 + 8 * i);
                    if (shape < 4) { seen += b; } else if (shape == 5) { seen += a; } else if (a != r && b != r) { seen += 1; }
                }
                rt_poke(m + 1024 + 8 * shape, rt_peek(m + 1024 + 8 * shape) + seen);
            }
            at += 1;
            rt_lit_meet(m, me, at);
        }
    }
    int sums = m + 3145728;
    for (int kind = 0; kind < 2; kind += 1) {
        at += 1;
        rt_lit_meet(m, me, at);
        for (int i = 0; i < 256 * RT_LIT_ROUNDS; i += 1) {
            rt_lit_take(sums + 1024 * kind);
            int sum = sums + 1024 * kind + 512;
            rt_poke(sum, rt_peek(sum) + 1);
            if (kind == 0) { rt_atomic_swap(sums, 0); } else { rt_poke(sums + 1024, 0); }
            if (kind == 0) { rt_atomic_add(sums + 4096, 1); }
        }
    }
}

const int RT_LIT_THREADS = 16;              // that share a lock which sleeps
const int RT_LIT_TURNS = 10000;             // of each

// What one thread does, by the word at m + 2048.
void rt_lit_thread(int m) {
    int what = rt_peek(m + 2048);
    if (what == 0) { rt_lit_run(m, 1); return; }
    if (what > 0) {
        for (int i = 0; i < 64; i += 1) { rt_poke(m + 3670016 + 256 * i, what); }
        return;
    }
    int sum = m + 3670016 + 32768;
    for (int i = 0; i < RT_LIT_TURNS; i += 1) {
        rt_world_lock();
        int n = rt_peek(sum);
        if (i % 64 == 0) { for (int k = 0; k < 2000; k += 1) { rt_peek(m); } }      // so long that the others go to sleep
        rt_poke(sum, n + 1);
        rt_world_unlock();
    }
}

// A thread on this stack, which is free.
int rt_lit_start(int m, int stack) {
    int words = stack + 1048576 - 8192;
    rt_actor_copy(rt_data_base(), words, RT_D_FIXED_END);
    rt_poke(words + RT_D_SELF, words);
    rt_poke(words + RT_D_WORKER, m);
    rt_poke(words + RT_D_STACK_LIMIT, stack + 65536);
    if (rt_actor_thread(words, words) < 0) { rt_exit(6, 0); }
    return words;
}

void rt_lit_wait(int words, bool sleep) {
    while (true) {
        int id = rt_atomic_add(words + RT_D_TID, 0) & 0xFFFFFFFF;
        if (id == 0) { return; }
        if (sleep) { rt_sys_futex(words + RT_D_TID, 0, id); }
    }
}

// How often a thread had ended and what it wrote was not there.
int rt_lit_ended(int m, int stack) {
    int bad = 0;
    for (int n = 1; n <= RT_LIT_ROUNDS; n += 1) {
        rt_poke(m + 2048, n);
        rt_lit_wait(rt_lit_start(m, stack), n % 2 == 0);
        for (int i = 0; i < 64; i += 1) { if (rt_peek(m + 3670016 + 256 * i) != n) { bad += 1; } }
    }
    return bad;
}

// How many turns the lock on the world lost.
int rt_lit_asleep(int m) {
    rt_poke(m + 2048, -1);
    if (rt_word(RT_D_ACTORS) == 0) { rt_actor_start(); }
    if (rt_world_mine()) { rt_world_unlock(); }
    int stacks = rt_actor_map(1048576 * RT_LIT_THREADS);
    if (stacks < 0) { rt_exit(5, 0); }
    for (int i = 0; i < RT_LIT_THREADS; i += 1) { rt_lit_start(m, stacks + 1048576 * i); }
    for (int i = 0; i < RT_LIT_THREADS; i += 1) { rt_lit_wait(stacks + 1048576 * (i + 1) - 8192, true); }
    return RT_LIT_THREADS * RT_LIT_TURNS - rt_peek(m + 3670016 + 32768);
}

int rt_lit_say(string name, int n, bool never) {
    rt_sys_write_err(name + " " + int_to_str(n) + "\n");
    if (never && n != 0) { return 1; }
    return 0;
}

void rt_actor_check() {
    int m = rt_actor_map(4194304);
    int stack = rt_actor_map(1048576);
    if (m < 0 || stack < 0) { rt_exit(5, 0); }
    int words = rt_lit_start(m, stack);
    rt_lit_run(m, 0);
    rt_lit_wait(words, true);
    int all = 512 * RT_LIT_ROUNDS;
    int bad = rt_lit_say("handed-over-swap", rt_peek(m + 1032), true) + rt_lit_say("handed-over-cas", rt_peek(m + 1040), true)
        + rt_lit_say("added", rt_peek(m + 1048), true) + rt_lit_say("fence", rt_peek(m + 1056), true)
        + rt_lit_say("read-first", rt_peek(m + 1064), true) + rt_lit_say("ended", rt_lit_ended(m, stack), true)
        + rt_lit_say("asleep", rt_lit_asleep(m), true) + rt_lit_say("lock", all - rt_peek(m + 3145728 + 512), true) + rt_lit_say("add", all - rt_peek(m + 3145728 + 4096), true);
    if (rt_lit_say("plain", rt_peek(m + 1024), false) + rt_lit_say("plain-lock", all - rt_peek(m + 3145728 + 1536), false) != 0) { bad += 1; }
    if (bad > 0) { rt_exit(1, 0); }
    if (rt_peek(m + 1024) == 0 || rt_peek(m + 3145728 + 1536) == all) { rt_exit(4, 0); }
    rt_exit(0, 0);
}
"""


def main():
    root, compiler = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    pack = os.path.abspath(sys.argv[4]) if sys.argv[3:4] == ["--pack"] else ""
    with tempfile.TemporaryDirectory() as tmp:
        with open(os.path.join(root, "lib", "native", "rt.cap"), encoding="utf-8") as f:
            whole = f.read()
        if whole.count(WORKER) != 1 or whole.count(START) != 1:
            print("the start of a worker, or the end of main(), is not in the runtime as it was")
            return 1
        runtime, source, made = (os.path.join(tmp, n) for n in ("rt.cap", "plain.cap", "litmus"))
        with open(runtime, "w", encoding="utf-8") as f:
            f.write(whole.replace(WORKER, "    rt_lit_thread(rt_word(RT_D_WORKER));\n").replace(START, START + "    rt_actor_check();\n") + TESTS)
        shutil.copy(os.path.join(root, "lib", "native", "rt_mac.cap"), tmp)
        shutil.copy(os.path.join(root, "lib", "native", "rt_mac_window.cap"), tmp)
        with open(source, "w", encoding="utf-8") as f:
            f.write("int main() { return 0; }\n")
        done = subprocess.run([compiler, "native", "--macos", "-o", made, "--rt", runtime, source], capture_output=True, text=True)
        if done.returncode != 0:
            print("not built: " + done.stdout + done.stderr)
            return 1
        if pack:
            os.chmod(made, 0o755)
            shutil.copy(made, pack)
            print(f"{pack}: for a Mac")
            return 0
        if not shutil.which(GCC) or not shutil.which(QEMU):
            print(f"{GCC} or {QEMU} is not installed")
            return 3
        subprocess.run([GCC, "-O1", "-static", "-pthread", "-o", tmp + "/loader", os.path.join(root, "tests/mac/loader.c")], check=True)
        done = subprocess.run([QEMU, tmp + "/loader", made], capture_output=True, text=True, timeout=300)
    seen = dict(line.split() for line in done.stderr.splitlines() if line.count(" ") == 1)
    if done.returncode not in (0, 4) or len(seen) != 11:
        print(f"memory order: ended with {done.returncode}\n{done.stdout}{done.stderr}")
        return 1
    print("memory order for actors on ARM: 9 tests, up to 1,024,000 rounds each, never what they forbid; without the order, "
          + ", ".join(f"{k} shows it {seen[k]} times" for k in ("plain", "plain-lock")) + " (in an emulator)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
