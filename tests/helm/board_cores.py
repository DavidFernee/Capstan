#!/usr/bin/env python3
"""The processor cores of tools/schooner_mac/board.c, tried on Linux: python3 -I tests/helm/board_cores.py ROOT

A stand-in for macOS's Hypervisor.framework plays the kernels, so this shows what the board does with what they ask, and not
that a Mac runs them.

    - A core starts where the first one says, once: not twice, not beyond the last core, and not outside the memory.
    - Each core has an interrupt controller of its own: what one does to its timer does not reach another's.
    - What two cores say at the same time comes out in whole lines.
    - Only the first core reaches the storage.
    - A machine with one core has no other to start.
"""
import os
import subprocess
import sys
import tempfile

HARNESS = r'''
#define main board_main
#define mmap mmap_here
#include "board.c"
#undef main
#undef mmap
int printf(const char *, ...);
int usleep(unsigned);
void *aligned_alloc(usize, usize);
int strcmp(const char *, const char *);
#define FAIL(why) do { flush_all(); printf("wrong: %s\n", why); _exit(1); } while (0)

/* What macOS has and Linux has not. */
int pthread_set_qos_class_self_np(u32 kind, int below) { (void)kind; (void)below; return 0; }
u64 mach_absolute_time(void) { return 0; }
int mach_wait_until(u64 when) { usleep(when == ~0ull ? 1000000 : 1); return 0; }
void sys_dcache_flush(void *at, usize n) { (void)at; (void)n; }
void sys_icache_invalidate(void *at, usize n) { (void)at; (void)n; }
void *mmap_here(void *at, usize n, int may, int flags, int fd, long long from) { (void)at; (void)n; (void)may; (void)flags; (void)fd; (void)from; return (void *)-1; }
void show(u8 *at, u64 n) { (void)at; (void)n; }
int hv_vm_create(void *how) { (void)how; return 0; }
int hv_vm_map(void *at, u64 guest, usize n, u64 may) { (void)at; (void)guest; (void)n; (void)may; return 0; }

/* A stand-in for each processor: what it asked for in its last step, and what it then finds in its registers. */
typedef struct { hv_exit why; u64 regs[35], control; int step, pending, masked, core; } processor;
static processor made[MOST_CORES + 1];
static int made_count, ready, finished;
static int storage;

int hv_vcpu_create(u64 *n, hv_exit **why, void *how) { (void)how; int k = __atomic_fetch_add(&made_count, 1, __ATOMIC_SEQ_CST); if (k > (int)MOST_CORES) { FAIL("too many processors"); } *n = (u64)k; *why = &made[k].why; return 0; }
int hv_vcpu_get_reg(u64 n, u32 r, u64 *v) { *v = made[n].regs[r]; return 0; }
int hv_vcpu_set_reg(u64 n, u32 r, u64 v) { made[n].regs[r] = v; return 0; }
int hv_vcpu_get_sys_reg(u64 n, unsigned short r, u64 *v) { *v = r == SYS_CNTV_CTL_EL0 ? made[n].control : 0; return 0; }
int hv_vcpu_set_sys_reg(u64 n, unsigned short r, u64 v) { if (r == SYS_MPIDR_EL1) { made[n].core = (int)(v & 255); } return 0; }
int hv_vcpu_set_pending_interrupt(u64 n, u32 kind, _Bool on) { (void)kind; made[n].pending = on; return 0; }
int hv_vcpu_set_vtimer_mask(u64 n, _Bool on) { made[n].masked = on; return 0; }
int hv_vcpu_get_vtimer_offset(u64 n, u64 *v) { (void)n; *v = 0; return 0; }
int flash_there(void) { return storage; }
u32 flash_read(u32 at) { (void)at; return 77; }
void flash_write(u32 at, u32 v) { (void)at; (void)v; }
void flash_open(const char *path) { (void)path; }

static int asks(processor *p, u64 which, u64 a, u64 b, u64 c) { p->regs[0] = which; p->regs[1] = a; p->regs[2] = b; p->regs[3] = c; p->why.reason = EXIT_EXCEPTION; p->why.exception.syndrome = 0x16ull << 26; return 0; }
static int does(processor *p, u64 at, int write, u64 v) {
    p->regs[5] = v; p->why.reason = EXIT_EXCEPTION;
    p->why.exception.syndrome = 0x24ull << 26 | 1u << 24 | 2u << 22 | 5u << 16 | (u32)write << 6; p->why.exception.physical_address = at; return 0;
}
static int timer(processor *p) { p->control = 5; p->why.reason = EXIT_TIMER; return 0; }

static int first_core(processor *p, int step) {
    static const u64 due[] = {(u64)-2, (u64)-2, (u64)-9, (u64)-9, (u64)-9, 0, (u64)-4, (u64)-4};
    if (step >= 1 && step <= 8 && p->regs[0] != due[step - 1]) { FAIL("the answer to a request to start a core"); }
    switch (step) {
    case 0: return asks(p, 0xc4000003, 2, RAM + 4096, 0);                   /* there are two: 0 and 1 */
    case 1: return asks(p, 0xc4000003, ~0ull, RAM + 4096, 0);
    case 2: return asks(p, 0xc4000003, 1, RAM - 4, 0);
    case 3: return asks(p, 0xc4000003, 1, RAM + 2 * CORE_BYTES, 0);
    case 4: return asks(p, 0xc4000003, 1, RAM + 4098, 0);
    case 5: return asks(p, 0xc4000003, 1, RAM + CORE_BYTES + 4096, 42);
    case 6: return asks(p, 0xc4000003, 1, RAM + CORE_BYTES + 4096, 42);
    case 7: return asks(p, 0xc4000003, 0, RAM + 4096, 0);                   /* itself */
    case 8: while (!__atomic_load_n(&ready, __ATOMIC_SEQ_CST)) { usleep(10); } return timer(p);
    case 9: if (p->pending) { FAIL("another core's interrupt controller let this one's timer in"); } return does(p, FLASH, 0, 0);
    case 10: if (p->regs[5] != 77) { FAIL("the first core does not reach the storage"); }
    }
    if (step < 10 + 400) { return does(p, SERIAL, 1, step % 40 == 9 ? '\n' : 'a'); }
    while (!__atomic_load_n(&finished, __ATOMIC_SEQ_CST)) { usleep(10); }
    return asks(p, 0x84000008, 0, 0, 0);
}

static int other_core(processor *p, int step) {
    switch (step) {
    case 0: if (p->core != 1 || p->regs[REG_PC] != RAM + CORE_BYTES + 4096 || p->regs[0] != 42) { FAIL("where another core starts"); } return does(p, DISTRIBUTOR, 1, 1);
    case 1: return does(p, DISTRIBUTOR + 0x100, 1, 1u << TIMER_NUMBER);
    case 2: return does(p, CONTROLLER + 4, 1, 255);
    case 3: return does(p, CONTROLLER, 1, 1);
    case 4: return timer(p);
    case 5: if (!p->pending) { FAIL("a core's own timer does not reach it"); } __atomic_store_n(&ready, 1, __ATOMIC_SEQ_CST);
    }
    if (step < 5 + 400) { return does(p, SERIAL, 1, step % 40 == 4 ? '\n' : 'b'); }
    if (storage == 2) { return does(p, FLASH, 0, 0); }
    if (step == 405) { __atomic_store_n(&finished, 1, __ATOMIC_SEQ_CST); }
    return asks(p, 0x84000002, 0, 0, 0);
}

static int one_core(processor *p, int step) {
    if (step == 0) { return asks(p, 0xc4000003, 1, RAM + 4096, 0); }
    if (p->regs[0] != (u64)-2) { FAIL("a machine with one core started another"); }
    return asks(p, 0x84000008, 0, 0, 0);
}

int hv_vcpu_run(u64 n) {
    processor *p = &made[n];
    if (count_of_cores == 1) { return one_core(p, p->step++); }
    return p->core == 0 ? first_core(p, p->step++) : other_core(p, p->step++);
}

int main(int count, char **words) {
    (void)count;
    storage = strcmp(words[1], "steals") == 0 ? 2 : 1;
    if (strcmp(words[1], "one") != 0) { count_of_cores = 2; ram_bytes = 2 * CORE_BYTES; }
    cores[0].entry = RAM + 4096;
    cores[0].began = 1;
    run(&cores[0]);
}
'''


def main():
    folder = os.path.join(sys.argv[1], "tools", "schooner_mac")
    with tempfile.TemporaryDirectory() as tmp:
        source, program = os.path.join(tmp, "harness.c"), os.path.join(tmp, "harness")
        with open(source, "w", encoding="utf-8") as f:
            f.write(HARNESS)
        built = subprocess.run(["cc", "-std=gnu11", "-O2", "-w", "-fno-builtin", "-pthread", "-I", folder, "-o", program, source], capture_output=True, text=True)
        if built.returncode != 0:
            print("building: " + built.stderr[-3000:])
            return 1

        def tries(how):
            done = subprocess.run([program, how], capture_output=True, text=True, timeout=60)
            return done.returncode, done.stdout.splitlines(), done.stderr
        for _ in range(20):
            status, lines, said = tries("two")
            if status != 0 or sorted(set(lines)) != ["a" * 39, "b" * 39] or len(lines) != 20:
                print("two cores ended with %d, and said %s %s" % (status, sorted(set(lines))[:6], said))
                return 1
        status, lines, said = tries("one")
        if status != 0 or lines:
            print("one core ended with %d: %s %s" % (status, lines, said))
            return 1
        status, lines, said = tries("steals")
        if status != 1 or "a device that is not there" not in said:
            print("another core reached the storage: %d %s" % (status, said))
            return 1
    print("the Mac's board starts another core once, where it may, with its own timer and whole lines, and only the first reaches the storage")
    return 0


if __name__ == "__main__":
    sys.exit(main())
