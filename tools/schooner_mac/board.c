/* A board for Schooner on an Apple Silicon Mac: the smallest virtual machine that its ARM kernel runs in.
 *
 * It uses Apple's Hypervisor.framework, so the Mac's own processor runs the kernel. It shows the kernel one core, 2 GiB of
 * memory, a serial port that only sends, the few registers of the interrupt controller that the kernel uses, and the
 * firmware's calls for switching off (PSCI) and for random numbers (ARM's DEN0098, from macOS's generator). There is no
 * network and no shared folder, a screen, keyboard and pointer only with -w (window.c), and storage only with -d, in the one
 * file that it names (flash.c): what is not here cannot be reached from inside. The places are those of QEMU's `virt` board, so one kernel starts on both. Anything else that the kernel tries ends the machine, or is
 * refused as a processor without it would.
 *
 * It is outside Schooner, and Schooner trusts it as it would trust firmware. build.sh makes it without Apple's tools, so the
 * declarations below are written from Apple's public documentation.
 *
 * Usage: board [-w] [-d STORAGE] [-t SECONDS] KERNEL. What the kernel says goes to standard output. Ends with 0 when the kernel switched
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
enum { SYS_SPSR_EL1 = 0xc200, SYS_ELR_EL1 = 0xc201, SYS_ESR_EL1 = 0xc290, SYS_VBAR_EL1 = 0xc600, SYS_PMUSERENR_EL0 = 0xdcf0, SYS_CNTV_CTL_EL0 = 0xdf19, SYS_CNTV_CVAL_EL0 = 0xdf1a };

#define RAM 0x40000000ull
#define RAM_BYTES 0x80000000ull
#define FIRST_IMAGE 0x400000ull /* the board's description lies below this */
#define SERIAL 0x09000000ull
#define FLASH 0x04000000ull
#define DISTRIBUTOR 0x08000000ull
#define CONTROLLER 0x08010000ull
#define TIMER_NUMBER 27u

static u64 cpu;
static u8 *ram;
static u8 line[256];
static usize in_line;

static void send(int fd, const u8 *from, usize n) {
    while (n > 0) {
        long done = write(fd, from, n);
        if (done <= 0) { _exit(1); }
        from += done;
        n -= (usize)done;
    }
}

static void flush(void) {
    send(1, line, in_line);
    in_line = 0;
}

void stop(const char *why, u64 number) {
    static const char digits[] = "0123456789abcdef";
    u8 text[20] = " 0x";
    usize n = 0;
    flush();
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

static u64 reg(u32 r) {
    u64 v = 0;
    if (r != 31) { sure(hv_vcpu_get_reg(cpu, r, &v), "reading a register"); }
    return v;
}

static void set_reg(u32 r, u64 v) {
    if (r != 31) { sure(hv_vcpu_set_reg(cpu, r, v), "writing a register"); }
}

static u64 pc(void) {
    u64 v = 0;
    sure(hv_vcpu_get_reg(cpu, REG_PC, &v), "reading pc");
    return v;
}

static void set_pc(u64 v) { sure(hv_vcpu_set_reg(cpu, REG_PC, v), "writing pc"); }

static u64 sys(unsigned short r) {
    u64 v = 0;
    sure(hv_vcpu_get_sys_reg(cpu, r, &v), "reading a system register");
    return v;
}

static void set_sys(unsigned short r, u64 v) { sure(hv_vcpu_set_sys_reg(cpu, r, v), "writing a system register"); }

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
    at = big(big(big(big(at, 0), (u32)RAM), 0), (u32)RAM_BYTES);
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
        if (p.from > (u64)size || p.bytes > (u64)size - p.from || p.bytes > p.room || p.at < RAM + FIRST_IMAGE || p.at - RAM > RAM_BYTES || p.room > RAM_BYTES - (p.at - RAM)) {
            stop("a part of the kernel does not fit, at", p.at);
        }
        __builtin_memcpy(ram + (p.at - RAM), file + p.from, p.bytes);
        settle(ram + (p.at - RAM), p.bytes);
    }
    if (head.entry < RAM || head.entry >= RAM + RAM_BYTES || head.entry % 4 != 0) { stop("the kernel's start", head.entry); }
    return head.entry;
}

/* ---- what the machine does ---- */

static struct { u32 distributor, controller, priority, enabled, active, due, high; } irq;

/* The timer's line to the interrupt controller. macOS masks the timer when it is due, until it is let go here. */
static void timer_line(void) {
    irq.high = irq.due && (sys(SYS_CNTV_CTL_EL0) & 7) == 5;
    if (irq.due && !irq.high) {
        irq.due = 0;
        sure(hv_vcpu_set_vtimer_mask(cpu, 0), "the timer");
    }
    _Bool on = irq.high && irq.enabled && irq.distributor && irq.controller && irq.priority > 0 && !irq.active;
    sure(hv_vcpu_set_pending_interrupt(cpu, 0, on), "an interrupt");
}

static u64 device_read(u64 at) {
    if (at == SERIAL + 0x18) { return 0; }                              /* always room to send */
    if (at == CONTROLLER + 0x0c) {
        if (!irq.high || irq.active) { return 1023; }
        irq.active = 1;
        return TIMER_NUMBER;
    }
    if (at == CONTROLLER + 0x18) { return irq.high ? TIMER_NUMBER : 1023; }  /* what waits; that the kernel asks brings the line up to date */
    stop("the kernel read a device that is not there, at", at);
    return 0;
}

static void device_write(u64 at, u32 v) {
    if (at == SERIAL) {
        line[in_line] = (u8)v;
        in_line += 1;
        if (v == '\n' || in_line == sizeof line) { flush(); }
    } else if (at == SERIAL + 0x2c || at == SERIAL + 0x30) {            /* how it sends: nothing to set */
    } else if (at == DISTRIBUTOR) {
        irq.distributor = v & 1;
    } else if (at == DISTRIBUTOR + 0x100) {
        irq.enabled |= v >> TIMER_NUMBER & 1;
    } else if (at == DISTRIBUTOR + 0x180) {
        irq.enabled &= ~(v >> TIMER_NUMBER & 1);
    } else if (at == CONTROLLER) {
        irq.controller = v & 1;
    } else if (at == CONTROLLER + 4) {
        irq.priority = v & 255;
    } else if (at == CONTROLLER + 0x10) {
        irq.active = 0;
    } else {
        stop("the kernel wrote to a device that is not there, at", at);
    }
}

static void device(u64 syndrome, u64 at) {
    u32 r = syndrome >> 16 & 31;
    if (!(syndrome >> 24 & 1)) { stop("an access that cannot be followed, at", at); }
    if (flash_there() && at >= FLASH && at - FLASH < FLASH_BYTES) {
        if ((syndrome >> 22 & 3) != 2 || at % 4 != 0) { stop("the flash chips take whole words, not", at); }
        if (syndrome >> 6 & 1) { flash_write((u32)(at - FLASH), (u32)reg(r)); } else { set_reg(r, flash_read((u32)(at - FLASH))); }
    } else if (syndrome >> 6 & 1) { device_write(at, (u32)reg(r)); } else { set_reg(r, device_read(at)); }
    set_pc(pc() + 4);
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

/* The kernel's calls to the firmware. */
static void call(void) {
    u32 which = (u32)reg(0);
    u64 bits = reg(1), chance[3] = {0, 0, 0};
    if (which == 0x84000008) {                                          /* SYSTEM_OFF */
        flush();
        _exit(0);
    }
    if (which == 0x84000050) {                                          /* TRNG_VERSION: 1.0 */
        set_reg(0, 0x10000);
    } else if (which == 0xc4000053 && bits >= 1 && bits <= 192) {       /* TRNG_RND64 */
        if (random_bytes(chance, sizeof chance) != 0) {
            set_reg(0, (u64)-3);
            return;
        }
        for (u32 i = 0; i < 3; i += 1) {                                /* x3 has the lowest bits, and none beyond those asked for */
            u64 most = bits >= 64 * (i + 1) ? 64 : bits > 64 * i ? bits - 64 * i : 0;
            set_reg(3 - i, most == 64 ? chance[i] : chance[i] & ((1ull << most) - 1));
        }
        set_reg(0, 0);
    } else {
        set_reg(0, (u64)-1);
    }
}

/* What a processor does with an instruction it does not have. */
static void undefined(void) {
    u64 state = 0;
    sure(hv_vcpu_get_reg(cpu, REG_CPSR, &state), "reading the state");
    set_sys(SYS_ELR_EL1, pc());
    set_sys(SYS_SPSR_EL1, state);
    set_sys(SYS_ESR_EL1, 1u << 25);
    set_pc(sys(SYS_VBAR_EL1) + ((state & 15) == 0 ? 0x400 : (state & 1) ? 0x200 : 0));
    sure(hv_vcpu_set_reg(cpu, REG_CPSR, 0x3c5), "writing the state");
}

static void system_register(u64 syndrome) {
    u32 r = syndrome >> 5 & 31;
    u32 which = (syndrome >> 20 & 3) << 14 | (syndrome >> 14 & 7) << 11 | (syndrome >> 10 & 15) << 7 | (syndrome >> 1 & 15) << 3 | (syndrome >> 17 & 7);
    if (which == SYS_PMUSERENR_EL0 && !(syndrome & 1) && reg(r) == 0) { /* programs get no counters: there are none */
        set_pc(pc() + 4);
        return;
    }
    undefined();
}

/* The kernel rests until its timer is due, and so does this. Nothing else could wake it. */
static void rest(void) {
    if ((sys(SYS_CNTV_CTL_EL0) & 3) != 1) { stop("the kernel waits for ever, at", pc()); }
    u64 offset = 0, most = mach_absolute_time() + 2400000;              /* 100 ms, whatever the timer says */
    sure(hv_vcpu_get_vtimer_offset(cpu, &offset), "the timer's start");
    u64 due = sys(SYS_CNTV_CVAL_EL0) + offset;
    mach_wait_until(due < most ? due : most);
    set_pc(pc() + 4);
}

static void *run(void *entry) {
    hv_exit *why = 0;
    sure(pthread_set_qos_class_self_np(0x21, 0), "macOS's promptest kind of work");     /* what a person is waiting for */
    sure(hv_vcpu_create(&cpu, &why, 0), "the machine's processor");
    set_pc((u64)entry);
    sure(hv_vcpu_set_reg(cpu, REG_CPSR, 0x3c5), "writing the state");
    for (;;) {
        timer_line();
        sure(hv_vcpu_run(cpu), "running");
        if (why->reason == EXIT_TIMER) {
            irq.due = 1;
            continue;
        }
        if (why->reason != EXIT_EXCEPTION) { stop("the processor stopped, for reason", why->reason); }
        u64 syndrome = why->exception.syndrome;
        switch (syndrome >> 26 & 63) {
        case 0x01: rest(); break;
        case 0x16: call(); break;
        case 0x18: system_register(syndrome); break;
        case 0x24: device(syndrome, why->exception.physical_address); break;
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
    if (count == 4 && words[1][0] == '-' && words[1][1] == 't' && words[1][2] == 0) {
        unsigned seconds = 0;
        for (const char *d = words[2]; *d >= '0' && *d <= '9' && seconds < 100000; d += 1) { seconds = 10 * seconds + (unsigned)(*d - '0'); }
        alarm(seconds);
        at = 3;
    }
    if (count != at + 1) {
        send(2, (const u8 *)"usage: board [-w] [-d STORAGE] [-t SECONDS] KERNEL\n", 51);
        return 1;
    }
#ifdef TEST_NUMBERS_THAT_REPEAT
    send(2, (const u8 *)"board: for tests only, its random numbers repeat\n", 49);
#endif
    ram = mmap(0, RAM_BYTES, 3, 0x1002, -1, 0);
    if (ram == (void *)-1) { stop("no memory", 0); }
    describe();
    u64 entry = load(words[at]);
    sure(hv_vm_create(0), "macOS gives no virtual machine:");
    sure(hv_vm_map(ram, RAM, RAM_BYTES, 7), "the machine's memory");
    if (!window) { run((void *)entry); }
    void *machine = 0;
    sure(pthread_create(&machine, 0, run, (void *)entry), "no second thread");
    show(ram, RAM_BYTES);
    flush();
    return 0;
}
