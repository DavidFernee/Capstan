/* A board for Schooner on an Apple Silicon Mac: the smallest virtual machine that its ARM kernel runs in.
 *
 * It uses Apple's Hypervisor.framework, so the Mac's own processor runs the kernel. It shows the kernel one core with 2 GiB of
 * memory, or with -c several, each with 2 GiB and a kernel of its own, a serial port that only sends, the few registers of the interrupt controller that the kernel uses, and the
 * firmware's calls for switching off (PSCI) and for random numbers (ARM's DEN0098, from macOS's generator). There is no
 * network and no shared folder, a screen, keyboard and pointer only with -w (window.c), and storage only with -d, in the one
 * file that it names (flash.c): what is not here cannot be reached from inside. The places are those of QEMU's `virt` board, so one kernel starts on both. Anything else that the kernel tries ends the machine, or is
 * refused as a processor without it would.
 *
 * It is outside Schooner, and Schooner trusts it as it would trust firmware. build.sh makes it without Apple's tools, so the
 * declarations below are written from Apple's public documentation.
 *
 * Usage: board [-w] [-d STORAGE] [-c CORES] [-t SECONDS] KERNEL. What the kernel says goes to standard output. Ends with 0 when the kernel switched
 * the board off (it says its own number, as "Helm: off NNN"), 1 if the machine could not start or did something unknown.
 */
#include "board.h"

/* libSystem */
int open(const char *path, int flags, ...);
long read(int fd, void *to, usize n);
long write(int fd, const void *from, usize n);
long long lseek(int fd, long long at, int from);
void *mmap(void *at, usize n, int may, int flags, int fd, long long from);
unsigned alarm(unsigned seconds);
int getentropy(void *to, usize n);
void sys_dcache_flush(void *at, usize n);
void sys_icache_invalidate(void *at, usize n);
void _exit(int) __attribute__((noreturn));
int pthread_create(void **thread, void *how, void *(*run)(void *), void *with);
int pthread_set_qos_class_self_np(u32 kind, int below);
u64 mach_absolute_time(void);
int mach_wait_until(u64 when);

/* Hypervisor.framework */
typedef struct {
    u32 reason;
    struct { u64 syndrome, virtual_address, physical_address; } exception;
} hv_exit;
int hv_vm_create(void *config);
int hv_vm_map(void *at, u64 guest, usize n, u64 may);
int hv_vcpu_create(u64 *cpu, hv_exit **exit, void *config);
int hv_vcpu_run(u64 cpu);
int hv_vcpu_get_reg(u64 cpu, u32 reg, u64 *value);
int hv_vcpu_set_reg(u64 cpu, u32 reg, u64 value);
int hv_vcpu_get_sys_reg(u64 cpu, unsigned short reg, u64 *value);
int hv_vcpu_set_sys_reg(u64 cpu, unsigned short reg, u64 value);
int hv_vcpu_set_pending_interrupt(u64 cpu, u32 kind, _Bool on);
int hv_vcpu_set_vtimer_mask(u64 cpu, _Bool on);
int hv_vcpu_get_vtimer_offset(u64 cpu, u64 *offset);

enum { EXIT_EXCEPTION = 1, EXIT_TIMER = 2 };
enum { REG_PC = 31, REG_CPSR = 34 };
enum { SYS_SPSR_EL1 = 0xc200, SYS_ELR_EL1 = 0xc201, SYS_ESR_EL1 = 0xc290, SYS_VBAR_EL1 = 0xc600, SYS_MPIDR_EL1 = 0xc005, SYS_PMUSERENR_EL0 = 0xdcf0, SYS_CNTV_CTL_EL0 = 0xdf19, SYS_CNTV_CVAL_EL0 = 0xdf1a };

#define RAM 0x40000000ull
#define CORE_BYTES 0x80000000ull /* for each core, which has its own kernel in its own part (docs/schooner/RFC-schooner-cores.md) */
#define MOST_CORES 8u
#define FIRST_IMAGE 0x400000ull /* the board's description lies below this */
#define SERIAL 0x09000000ull
#define FLASH 0x04000000ull
#define DISTRIBUTOR 0x08000000ull
#define CONTROLLER 0x08010000ull
#define TIMER_NUMBER 27u

/* One processor core: macOS's number for it, what the interrupt controller holds for it, and the line that it is saying. Only the
 * thread that runs it uses it. */
typedef struct {
    u64 cpu, entry, first;                                              /* it starts at entry, with first in x0 */
    int began;
    struct { u32 distributor, controller, priority, enabled, active, due, high; } irq;
    u8 line[256];
    usize in_line;
} core;

static core cores[MOST_CORES];
static u32 count_of_cores = 1;
static u64 ram_bytes = CORE_BYTES;
static u8 *ram;

static void send(int fd, const u8 *from, usize n) {
    while (n > 0) {
        long done = write(fd, from, n);
        if (done <= 0) { _exit(1); }
        from += done;
        n -= (usize)done;
    }
}

static void flush(core *c) {
    send(1, c->line, c->in_line);
    c->in_line = 0;
}

static void flush_all(void) {
    for (u32 i = 0; i < count_of_cores; i += 1) { flush(&cores[i]); }
}

void stop(const char *why, u64 number) {
    static const char digits[] = "0123456789abcdef";
    u8 text[20] = " 0x";
    usize n = 0;
    flush_all();
    while (why[n] != 0) { n += 1; }
    send(2, (const u8 *)"board: ", 7);
    send(2, (const u8 *)why, n);
    for (int i = 0; i < 16; i += 1) { text[3 + i] = (u8)digits[(number >> (60 - 4 * i)) & 15]; }
    text[19] = '\n';
    send(2, text, 20);
    _exit(1);
}

static void sure(int status, const char *what) {
    if (status != 0) { stop(what, (u32)status); }
}

static u64 reg(core *c, u32 r) {
    u64 v = 0;
    if (r != 31) { sure(hv_vcpu_get_reg(c->cpu, r, &v), "reading a register"); }
    return v;
}

static void set_reg(core *c, u32 r, u64 v) {
    if (r != 31) { sure(hv_vcpu_set_reg(c->cpu, r, v), "writing a register"); }
}

static u64 pc(core *c) {
    u64 v = 0;
    sure(hv_vcpu_get_reg(c->cpu, REG_PC, &v), "reading pc");
    return v;
}

static void set_pc(core *c, u64 v) { sure(hv_vcpu_set_reg(c->cpu, REG_PC, v), "writing pc"); }

static u64 sys(core *c, unsigned short r) {
    u64 v = 0;
    sure(hv_vcpu_get_sys_reg(c->cpu, r, &v), "reading a system register");
    return v;
}

static void set_sys(core *c, unsigned short r, u64 v) { sure(hv_vcpu_set_sys_reg(c->cpu, r, v), "writing a system register"); }

/* ---- what the machine starts with ---- */

static u8 *big(u8 *at, u32 v) {
    for (int i = 0; i < 4; i += 1) { at[i] = (u8)(v >> (24 - 8 * i)); }
    return at + 4;
}

static u8 *text(u8 *at, const char *s, usize n) {
    for (usize i = 0; i < n; i += 1) { at[i] = (u8)s[i]; }
    return at + n;
}

/* The kernel starts with its caches off, so what it is given must be in memory itself. */
static void settle(void *at, usize n) {
    sys_dcache_flush(at, n);
    sys_icache_invalidate(at, n);
}

/* The board's description of itself, a flattened device tree: how much memory there is, and nothing else. */
static void describe(void) {
    u8 *tree = ram + 56, *at = tree;
    at = big(big(at, 1), 0);                         /* the root, which has no name */
    at = text(big(at, 1), "memory@40000000", 16);
    at = big(big(big(at, 3), 16), 0);                /* `reg`, whose name is the first */
    at = big(big(big(big(at, 0), (u32)RAM), (u32)(ram_bytes >> 32)), (u32)ram_bytes);
    at = big(big(big(at, 2), 2), 9);
    u32 names = (u32)(at - ram), size = names + 4;
    text(at, "reg", 4);
    at = big(big(big(big(big(ram, 0xd00dfeed), size), 56), names), 40);
    big(big(big(big(big(at, 17), 16), 0), 4), names - 56);
    settle(ram, size);
}

static u64 load(const char *path) {
    struct { u64 magic[2]; unsigned short kind, machine; u32 version; u64 entry, parts, sections; u32 flags; unsigned short head, part, count, rest[3]; } head;
    int fd = open(path, 0);
    if (fd < 0) { stop("cannot open the kernel", 0); }
    long long size = lseek(fd, 0, 2);
    if (size < 64 || size > 256 << 20) { stop("the kernel's size", (u64)size); }
    u8 *file = mmap(0, (usize)size, 1, 2, fd, 0);
    if (file == (void *)-1) { stop("cannot read the kernel", 0); }
    __builtin_memcpy(&head, file, sizeof head);
    if (head.magic[0] != 0x00010102464c457full || head.machine != 183 || head.part != 56 || head.parts != 64 || 64 + 56ull * head.count > (u64)size) {
        stop("this is not a kernel for ARM", head.machine);
    }
    for (u32 i = 0; i < head.count; i += 1) {
        struct { u32 kind, flags; u64 from, virtual, at, bytes, room, align; } p;
        __builtin_memcpy(&p, file + 64 + 56 * i, sizeof p);
        if (p.kind != 1) { continue; }
        if (p.from > (u64)size || p.bytes > (u64)size - p.from || p.bytes > p.room || p.at < RAM + FIRST_IMAGE || p.at - RAM > ram_bytes || p.room > ram_bytes - (p.at - RAM)) {
            stop("a part of the kernel does not fit, at", p.at);
        }
        __builtin_memcpy(ram + (p.at - RAM), file + p.from, p.bytes);
        settle(ram + (p.at - RAM), p.bytes);
    }
    if (head.entry < RAM || head.entry >= RAM + ram_bytes || head.entry % 4 != 0) { stop("the kernel's start", head.entry); }
    return head.entry;
}

/* ---- what the machine does ---- */

/* The timer's line to the interrupt controller. macOS masks the timer when it is due, until it is let go here. */
static void timer_line(core *c) {
    c->irq.high = c->irq.due && (sys(c, SYS_CNTV_CTL_EL0) & 7) == 5;
    if (c->irq.due && !c->irq.high) {
        c->irq.due = 0;
        sure(hv_vcpu_set_vtimer_mask(c->cpu, 0), "the timer");
    }
    _Bool on = c->irq.high && c->irq.enabled && c->irq.distributor && c->irq.controller && c->irq.priority > 0 && !c->irq.active;
    sure(hv_vcpu_set_pending_interrupt(c->cpu, 0, on), "an interrupt");
}

static u64 device_read(core *c, u64 at) {
    if (at == SERIAL + 0x18) { return 0; }                              /* always room to send */
    if (at == CONTROLLER + 0x0c) {
        if (!c->irq.high || c->irq.active) { return 1023; }
        c->irq.active = 1;
        return TIMER_NUMBER;
    }
    if (at == CONTROLLER + 0x18) { return c->irq.high ? TIMER_NUMBER : 1023; }  /* what waits; that the kernel asks brings the line up to date */
    stop("the kernel read a device that is not there, at", at);
    return 0;
}

static void device_write(core *c, u64 at, u32 v) {
    if (at == SERIAL) {
        c->line[c->in_line] = (u8)v;
        c->in_line += 1;
        if (v == '\n' || c->in_line == sizeof c->line) { flush(c); }
    } else if (at == SERIAL + 0x2c || at == SERIAL + 0x30) {            /* how it sends: nothing to set */
    } else if (at == DISTRIBUTOR) {
        c->irq.distributor = v & 1;
    } else if (at == DISTRIBUTOR + 0x100) {
        c->irq.enabled |= v >> TIMER_NUMBER & 1;
    } else if (at == DISTRIBUTOR + 0x180) {
        c->irq.enabled &= ~(v >> TIMER_NUMBER & 1);
    } else if (at == CONTROLLER) {
        c->irq.controller = v & 1;
    } else if (at == CONTROLLER + 4) {
        c->irq.priority = v & 255;
    } else if (at == CONTROLLER + 0x10) {
        c->irq.active = 0;
    } else {
        stop("the kernel wrote to a device that is not there, at", at);
    }
}

static void device(core *c, u64 syndrome, u64 at) {
    u32 r = syndrome >> 16 & 31;
    if (!(syndrome >> 24 & 1)) { stop("an access that cannot be followed, at", at); }
    if (flash_there() && c == &cores[0] && at >= FLASH && at - FLASH < FLASH_BYTES) {     /* storage is on the first core */
        if ((syndrome >> 22 & 3) != 2 || at % 4 != 0) { stop("the flash chips take whole words, not", at); }
        if (syndrome >> 6 & 1) { flash_write((u32)(at - FLASH), (u32)reg(c, r)); } else { set_reg(c, r, flash_read((u32)(at - FLASH))); }
    } else if (syndrome >> 6 & 1) { device_write(c, at, (u32)reg(c, r)); } else { set_reg(c, r, device_read(c, at)); }
    set_pc(c, pc(c) + 4);
}

static int random_bytes(u64 *to, usize n) {
#ifdef TEST_NUMBERS_THAT_REPEAT
    /* For a test that must know where the kernel will be: the numbers of tests/helm/firmware_arm.S, MODE 9. No option turns
     * this on; it is another program, which says so. */
    static u64 state = 0x9e3779b97f4a7c15ull;
    u64 drawn[2];
    for (int i = 0; i < 2; i += 1) {
        state ^= state << 13;
        state ^= state >> 7;
        state ^= state << 17;
        drawn[i] = state;
    }
    to[0] = drawn[1];
    to[1] = drawn[0];
    return n == 0;
#else
    return getentropy(to, n);
#endif
}

static void *run(void *begin);

/* PSCI's CPU_ON: a kernel has another core start, once, and only at a place in the memory. */
static u64 start_core(u64 which, u64 entry, u64 first) {
    if (which >= count_of_cores) { return (u64)-2; }                    /* there is no such core */
    if (entry < RAM || entry >= RAM + ram_bytes || entry % 4 != 0) { return (u64)-9; }
    core *c = &cores[which];
    if (__atomic_exchange_n(&c->began, 1, __ATOMIC_SEQ_CST)) { return (u64)-4; }
    void *thread = 0;
    c->entry = entry;
    c->first = first;
    sure(pthread_create(&thread, 0, run, c), "no thread for another core");
    return 0;
}

/* The kernel's calls to the firmware. */
static void call(core *c) {
    u32 which = (u32)reg(c, 0);
    u64 bits = reg(c, 1), chance[3] = {0, 0, 0};
    if (which == 0x84000008) {                                          /* SYSTEM_OFF */
        flush_all();
        _exit(0);
    }
    if (which == 0x84000002) {                                          /* CPU_OFF: this core does nothing more */
        flush(c);
        for (;;) { mach_wait_until(~0ull); }
    }
    if (which == 0xc4000003) {                                          /* CPU_ON */
        set_reg(c, 0, start_core(reg(c, 1), reg(c, 2), reg(c, 3)));
        return;
    }
    if (which == 0x84000050) {                                          /* TRNG_VERSION: 1.0 */
        set_reg(c, 0, 0x10000);
    } else if (which == 0xc4000053 && bits >= 1 && bits <= 192) {       /* TRNG_RND64 */
        if (random_bytes(chance, sizeof chance) != 0) {
            set_reg(c, 0, (u64)-3);
            return;
        }
        for (u32 i = 0; i < 3; i += 1) {                                /* x3 has the lowest bits, and none beyond those asked for */
            u64 most = bits >= 64 * (i + 1) ? 64 : bits > 64 * i ? bits - 64 * i : 0;
            set_reg(c, 3 - i, most == 64 ? chance[i] : chance[i] & ((1ull << most) - 1));
        }
        set_reg(c, 0, 0);
    } else {
        set_reg(c, 0, (u64)-1);
    }
}

/* What a processor does with an instruction it does not have. */
static void undefined(core *c) {
    u64 state = 0;
    sure(hv_vcpu_get_reg(c->cpu, REG_CPSR, &state), "reading the state");
    set_sys(c, SYS_ELR_EL1, pc(c));
    set_sys(c, SYS_SPSR_EL1, state);
    set_sys(c, SYS_ESR_EL1, 1u << 25);
    set_pc(c, sys(c, SYS_VBAR_EL1) + ((state & 15) == 0 ? 0x400 : (state & 1) ? 0x200 : 0));
    sure(hv_vcpu_set_reg(c->cpu, REG_CPSR, 0x3c5), "writing the state");
}

static void system_register(core *c, u64 syndrome) {
    u32 r = syndrome >> 5 & 31;
    u32 which = (syndrome >> 20 & 3) << 14 | (syndrome >> 14 & 7) << 11 | (syndrome >> 10 & 15) << 7 | (syndrome >> 1 & 15) << 3 | (syndrome >> 17 & 7);
    if (which == SYS_PMUSERENR_EL0 && !(syndrome & 1) && reg(c, r) == 0) { /* programs get no counters: there are none */
        set_pc(c, pc(c) + 4);
        return;
    }
    undefined(c);
}

/* The kernel rests until its timer is due, and so does this. Nothing else could wake it. */
static void rest(core *c) {
    if ((sys(c, SYS_CNTV_CTL_EL0) & 3) != 1) { stop("the kernel waits for ever, at", pc(c)); }
    u64 offset = 0, most = mach_absolute_time() + 2400000;              /* 100 ms, whatever the timer says */
    sure(hv_vcpu_get_vtimer_offset(c->cpu, &offset), "the timer's start");
    u64 due = sys(c, SYS_CNTV_CVAL_EL0) + offset;
    mach_wait_until(due < most ? due : most);
    set_pc(c, pc(c) + 4);
}

static void *run(void *begin) {
    core *c = begin;
    hv_exit *why = 0;
    sure(pthread_set_qos_class_self_np(0x21, 0), "macOS's promptest kind of work");     /* what a person is waiting for */
    sure(hv_vcpu_create(&c->cpu, &why, 0), "one of the machine's processors");
    set_sys(c, SYS_MPIDR_EL1, 1u << 31 | (u64)(c - cores));             /* which core it is */
    set_reg(c, 0, c->first);
    set_pc(c, c->entry);
    sure(hv_vcpu_set_reg(c->cpu, REG_CPSR, 0x3c5), "writing the state");
    for (;;) {
        timer_line(c);
        sure(hv_vcpu_run(c->cpu), "running");
        if (why->reason == EXIT_TIMER) {
            c->irq.due = 1;
            continue;
        }
        if (why->reason != EXIT_EXCEPTION) { stop("the processor stopped, for reason", why->reason); }
        u64 syndrome = why->exception.syndrome;
        switch (syndrome >> 26 & 63) {
        case 0x01: rest(c); break;
        case 0x16: call(c); break;
        case 0x18: system_register(c, syndrome); break;
        case 0x24: device(c, syndrome, why->exception.physical_address); break;
        default: stop("something this board does not know, with syndrome", syndrome);
        }
    }
}

int main(int count, char **words) {
    int at = 1, window = 0;
    if (count > 1 && words[1][0] == '-' && words[1][1] == 'w' && words[1][2] == 0) {
        window = 1;
        words += 1;
        count -= 1;
    }
    if (count > 2 && words[1][0] == '-' && words[1][1] == 'd' && words[1][2] == 0) {
        flash_open(words[2]);
        words += 2;
        count -= 2;
    }
    if (count > 2 && words[1][0] == '-' && words[1][1] == 'c' && words[1][2] == 0 && words[2][0] >= '1' && words[2][0] <= '0' + (int)MOST_CORES && words[2][1] == 0) {
        count_of_cores = (u32)(words[2][0] - '0');
        ram_bytes = count_of_cores * CORE_BYTES;
        words += 2;
        count -= 2;
    }
    if (count == 4 && words[1][0] == '-' && words[1][1] == 't' && words[1][2] == 0) {
        unsigned seconds = 0;
        for (const char *d = words[2]; *d >= '0' && *d <= '9' && seconds < 100000; d += 1) { seconds = 10 * seconds + (unsigned)(*d - '0'); }
        alarm(seconds);
        at = 3;
    }
    if (count != at + 1) {
        send(2, (const u8 *)"usage: board [-w] [-d STORAGE] [-c CORES] [-t SECONDS] KERNEL\n", 62);
        return 1;
    }
#ifdef TEST_NUMBERS_THAT_REPEAT
    send(2, (const u8 *)"board: for tests only, its random numbers repeat\n", 49);
#endif
    ram = mmap(0, ram_bytes, 3, 0x1002, -1, 0);
    if (ram == (void *)-1) { stop("no memory", 0); }
    describe();
    cores[0].entry = load(words[at]);
    cores[0].began = 1;
    sure(hv_vm_create(0), "macOS gives no virtual machine:");
    sure(hv_vm_map(ram, RAM, ram_bytes, 7), "the machine's memory");
    if (!window) { run(&cores[0]); }
    void *machine = 0;
    sure(pthread_create(&machine, 0, run, &cores[0]), "no second thread");
    show(ram, ram_bytes);
    flush_all();
    return 0;
}
