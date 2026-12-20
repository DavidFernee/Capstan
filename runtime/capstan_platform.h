/*
 * Capstan runtime: ASLR and DEP are mandatory (decisions 4 and 5 of 15 December 2026,
 * docs/architecture/DECISIONS-2026-12-15.md).
 *
 *   "Capstan cannot run without ASLR or DEP, nor any compiled programs."
 *   "A library that has DEP disabled can never be called by a Capstan executable."
 *
 * Every Capstan program, the compiler and the rest of the toolchain included, checks its own
 * process before `main` (CAP_PROGRAM_ENTRY: a constructor, priority 101, that every C file the
 * compiler generates has, so before the collector, the program's constants and any code the
 * program wrote) and refuses to run, with a diagnostic that says how to fix it on standard error
 * and status 104, unless all of the following hold. When a fact cannot be established (a file
 * that cannot be opened or read, an answer that cannot be parsed, a platform the runtime does not
 * know) the program refuses as well: the check fails closed. Nothing turns it off.
 *
 * Linux
 *   - Static: the executable has no PT_INTERP and no DT_NEEDED (static-pie against musl, as
 *     tools/capstan-cc links every program), so no dynamic loader started it and no library, one
 *     named in LD_PRELOAD or LD_AUDIT included, ran before this check (decision 9; the ruling on
 *     P2 of 20 December 2026). Its relocation data (PT_GNU_RELRO), which musl's static start-up
 *     leaves writable, is made read-only first, and the maps check below refuses if it is not.
 *   - ASLR: the process's personality is the Linux domain with no flag but those that leave
 *     memory alone (an allow-list: ADDR_NO_RANDOMIZE from `setarch -R`, READ_IMPLIES_EXEC,
 *     ADDR_COMPAT_LAYOUT and every other flag are refused); /proc/sys/kernel/randomize_va_space
 *     is exactly 2 (decision 6: at 1 the heap that brk grows is not randomised apart from the
 *     image, so a leaked heap address gives the image's); and the executable is
 *     position-independent (its ELF type is ET_DYN, it was loaded at a nonzero bias, and its
 *     headers, found through __ehdr_start, are the ones AT_PHDR names), so its code and data
 *     move too.
 *   - DEP: no mapping in /proc/self/maps is both writable and executable, and the stack is
 *     not executable; no object that dl_iterate_phdr lists (in a static-pie program, the
 *     executable alone: musl does not list the vDSO, which the maps check covers) has a PT_LOAD
 *     both writable and executable, or a PT_GNU_STACK that asks for an executable stack, or
 *     none at all (which a loader reads as a request for one). Where the C library lists the
 *     vDSO (glibc: the unit tests), it is found through AT_SYSINFO_EHDR, carries no
 *     PT_GNU_STACK and is checked for writable and executable segments only. A library could
 *     only be loaded into a process that is not static, which is refused, so no library without
 *     DEP is ever called (decision 5).
 * macOS
 *   - The executable is signed with the hardened runtime (csops reports CS_RUNTIME), under
 *     which dyld ignores DYLD_INSERT_LIBRARIES, and every other loaded image is part of the
 *     system: in the dyld shared cache (MH_DYLIB_IN_CACHE), or dyld itself.
 *   - ASLR: the main image has MH_PIE and was slid (a nonzero slide: lldb and
 *     posix_spawn's _POSIX_SPAWN_DISABLE_ASLR leave it at 0).
 *   - DEP: no loaded image has MH_ALLOW_STACK_EXECUTION, or a segment whose initial or
 *     maximum protection is both writable and executable; no region of the address space is
 *     currently both writable and executable (mach_vm_region_recurse, submaps included).
 *     A segment's maximum protection is kept in the rule: an image whose segment may be made
 *     writable and executable later is a library without DEP (decision 5), and the macOS CI
 *     runs on Apple silicon pass it with every system library. Apple silicon enforces W^X in
 *     hardware as well; the check is the same on both architectures.
 * Any other system: refused, since nothing above can be established there.
 *
 * The runtime's own C unit tests (tests/unit/test_runtime.c, tests/platform/test_platform.c)
 * are not Capstan programs: they include this header without CAP_PROGRAM_ENTRY, may be built
 * dynamically and under ASan, and call the check functions directly.
 *
 * The check uses only system calls and the C library's loader interfaces: no allocation,
 * no collector, no stdio. cap_platform_check fills `why` and returns false on the first
 * failure; the unit tests call it directly (tests/platform/test_platform.c).
 */
#ifndef CAP_PLATFORM_H
#define CAP_PLATFORM_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
#include <errno.h>

#if defined(__linux__)
#include <link.h>
#include <elf.h>
#include <sys/auxv.h>
#include <sys/syscall.h>
#include <sys/mman.h>
#elif defined(__APPLE__)
#include <crt_externs.h>
#include <mach-o/dyld.h>
#include <mach-o/loader.h>
#include <mach/mach.h>
#include <mach/mach_vm.h>
#endif

#define CAP_PLATFORM_STATUS 104
#define CAP_PLATFORM_WHY 512

/* why := a, b, c, d, e (each may be NULL), truncated to n - 1 bytes. */
static void cap_platform_say5(char *why, size_t n, const char *a, const char *b, const char *c,
                              const char *d, const char *e) {
    size_t at = 0;
    const char *parts[5] = {a, b, c, d, e};
    if (!n) return;
    for (int i = 0; i < 5; i++) {
        const char *p = parts[i];
        while (p && *p && at + 1 < n) why[at++] = *p++;
    }
    why[at] = 0;
}

static void cap_platform_say(char *why, size_t n, const char *a, const char *b, const char *c) {
    cap_platform_say5(why, n, a, b, c, NULL, NULL);
}

/* Every refusal says how to fix the environment (decision 12 of 15 December 2026); nothing turns
   a check off. */
static void cap_platform_fix(char *why, size_t n, const char *hint) {
    size_t at = strlen(why);
    const char *parts[2] = {"; to fix it, ", hint};
    for (int i = 0; i < 2; i++)
        for (const char *p = parts[i]; *p && at + 1 < n; p++) why[at++] = *p;
    if (n) why[at < n ? at : n - 1] = 0;
}

#if defined(__linux__)

#define CAP_ADDR_NO_RANDOMIZE 0x0040000UL
#define CAP_READ_IMPLIES_EXEC 0x0400000UL

/* Read the whole of a small /proc file into buf (NUL-terminated); false if it cannot be
   opened or read, or does not fit. */
static bool cap_platform_read_small(const char *path, char *buf, size_t n) {
    int fd;
    do { fd = open(path, O_RDONLY | O_CLOEXEC | O_NOCTTY); } while (fd < 0 && errno == EINTR);
    if (fd < 0) return false;
    size_t got = 0;
    for (;;) {
        if (got + 1 >= n) { close(fd); return false; }
        ssize_t r = read(fd, buf + got, n - 1 - got);
        if (r < 0 && errno == EINTR) continue;
        if (r < 0) { close(fd); return false; }
        if (r == 0) break;
        got += (size_t)r;
    }
    close(fd);
    buf[got] = 0;
    return true;
}

/* The personality is an allow-list: the Linux execution domain (PER_LINUX, 0) with no flag but
   those that change nothing about memory (UNAME26, SHORT_INODE, WHOLE_SECONDS,
   STICKY_TIMEOUTS). ADDR_NO_RANDOMIZE (`setarch -R`) and READ_IMPLIES_EXEC are named in the
   refusal; any other flag or domain, such as ADDR_COMPAT_LAYOUT (`-L`), MMAP_PAGE_ZERO (`-Z`),
   ADDR_LIMIT_3GB (`-3`) or ADDR_LIMIT_32BIT (`-B`), or one unknown today, is refused too. */
#define CAP_PER_ALLOWED (0x0020000UL | 0x1000000UL | 0x2000000UL | 0x4000000UL)

static bool cap_platform_personality_ok(unsigned long p, char *why, size_t n) {
    if (p & CAP_ADDR_NO_RANDOMIZE) {
        cap_platform_say(why, n, "address-space layout randomisation is turned off for this process "
                         "(personality ADDR_NO_RANDOMIZE, as `setarch -R` sets)", NULL, NULL);
        cap_platform_fix(why, n, "run it without `setarch -R`; under gdb, `set disable-randomization off`");
        return false;
    }
    if (p & CAP_READ_IMPLIES_EXEC) {
        cap_platform_say(why, n, "the process's personality has READ_IMPLIES_EXEC, which makes every "
                         "readable mapping executable", NULL, NULL);
        cap_platform_fix(why, n, "run it without `setarch -X`");
        return false;
    }
    if (p & ~CAP_PER_ALLOWED) {
        cap_platform_say(why, n, "the process's personality has a flag or execution domain that is not "
                         "known to leave address-space layout randomisation and DEP intact "
                         "(such as `setarch -L`, `-Z`, `-3` or `-B`)", NULL, NULL);
        cap_platform_fix(why, n, "run it without the `setarch` option that set the flag");
        return false;
    }
    return true;
}

static bool cap_platform_personality(char *why, size_t n) {
    long p = syscall(SYS_personality, 0xffffffffUL);
    if (p == -1) {
        cap_platform_say(why, n, "the process's personality cannot be read, so ASLR cannot be established", NULL, NULL);
        cap_platform_fix(why, n, "allow the personality(2) system call where the program runs");
        return false;
    }
    return cap_platform_personality_ok((unsigned long)p, why, n);
}

/* The contents of /proc/sys/kernel/randomize_va_space (len bytes): exactly "2", with or without
   one final newline (full randomisation, decision 6 of 15 December 2026). Anything else,
   "1", "0", "22", "2 " or nothing, is refused. */
static bool cap_platform_va_space_ok(const char *buf, size_t len, char *why, size_t n) {
    if ((len == 1 || (len == 2 && buf[1] == '\n')) && buf[0] == '2') return true;
    char shown[24];
    size_t k = 0;
    for (; k < len && k < sizeof shown - 1 && buf[k] != '\n'; k++)
        shown[k] = (buf[k] >= 32 && buf[k] < 127) ? buf[k] : '?';
    shown[k] = 0;
    cap_platform_say5(why, n, "address-space layout randomisation is not complete: "
                      "/proc/sys/kernel/randomize_va_space is \"", shown, "\", not 2", NULL, NULL);
    cap_platform_fix(why, n, "set `kernel.randomize_va_space = 2` (`sysctl -w kernel.randomize_va_space=2`)");
    return false;
}

static bool cap_platform_randomize_va_space(char *why, size_t n) {
    char buf[32];
    if (!cap_platform_read_small("/proc/sys/kernel/randomize_va_space", buf, sizeof buf)) {
        cap_platform_say(why, n, "/proc/sys/kernel/randomize_va_space cannot be read, so ASLR cannot be established", NULL, NULL);
        cap_platform_fix(why, n, "mount /proc and let the program read /proc/sys/kernel/randomize_va_space");
        return false;
    }
    return cap_platform_va_space_ok(buf, strlen(buf), why, n);
}

/* The executable's own ELF image, as loaded: its ELF header is found through __ehdr_start,
   which the linker defines in every executable whose headers are loaded (GNU ld and lld), so this
   needs no PT_PHDR (a static-pie executable has none). It is declared as bytes of unknown extent,
   and the headers are copied out of them: the program headers lie beyond the ELF header, so
   reaching them through a pointer to an Ehdr object would read outside that object (UBSan's
   object-size check). */
extern const unsigned char __ehdr_start[] __attribute__((weak, visibility("hidden")));

/* The image at base (its ELF header) is position-independent and loaded at a nonzero bias, and
   at_phdr, the kernel's AT_PHDR (0 if it gave none), names the same program headers. *bias_out
   receives the load bias. */
static bool cap_platform_pie_ok(const unsigned char *base, uintptr_t at_phdr, uintptr_t *bias_out,
                                char *why, size_t n) {
    ElfW(Ehdr) eh;
    if (!base) {
        cap_platform_say(why, n, "the executable's ELF header cannot be found, so position independence "
                         "cannot be established", NULL, NULL);
        cap_platform_fix(why, n, "build the program with `capstan build`");
        return false;
    }
    memcpy(&eh, base, sizeof eh);
    if (memcmp(eh.e_ident, ELFMAG, SELFMAG) != 0 || eh.e_phentsize != sizeof(ElfW(Phdr)) || eh.e_phnum == 0
        || eh.e_phnum > 64) {
        cap_platform_say(why, n, "the executable's ELF header cannot be found, so position independence "
                         "cannot be established", NULL, NULL);
        cap_platform_fix(why, n, "build the program with `capstan build`");
        return false;
    }
    uintptr_t bias = 0;
    bool loaded = false;
    for (size_t i = 0; i < eh.e_phnum; i++) {
        ElfW(Phdr) ph;
        memcpy(&ph, base + eh.e_phoff + i * sizeof ph, sizeof ph);
        if (ph.p_type == PT_LOAD && ph.p_offset == 0) {
            bias = (uintptr_t)base - ph.p_vaddr;
            loaded = true;
            break;
        }
    }
    if (eh.e_type != ET_DYN || !loaded || bias == 0) {
        cap_platform_say(why, n, "the executable is not position-independent (ELF type ",
                         eh.e_type == ET_EXEC ? "ET_EXEC" : eh.e_type == ET_DYN ? "ET_DYN loaded at its link address" : "unknown",
                         "), so its code and data are not randomised");
        cap_platform_fix(why, n, "build the program with `capstan build`, which links it static-pie");
        return false;
    }
    if (at_phdr && at_phdr != (uintptr_t)(base + eh.e_phoff)) {
        cap_platform_say(why, n, "the executable's program headers are not where its ELF header says, "
                         "so position independence cannot be established", NULL, NULL);
        cap_platform_fix(why, n, "build the program with `capstan build`");
        return false;
    }
    if (bias_out) *bias_out = bias;
    return true;
}

static bool cap_platform_main_pie(char *why, size_t n) {
    return cap_platform_pie_ok(__ehdr_start, getauxval(AT_PHDR), NULL, why, n);
}

/* A Capstan program is static (decision 9, and the ruling on P2 of 20 December 2026): the image
   at base, loaded at bias, has no PT_INTERP, so no dynamic loader started it, and its PT_DYNAMIC,
   if any (static-pie relocates itself through one), names no library (DT_NEEDED). Otherwise a
   library named in LD_PRELOAD or LD_AUDIT could have run before this check. */
static bool cap_platform_static_ok(const unsigned char *base, uintptr_t bias, char *why, size_t n) {
    ElfW(Ehdr) eh;
    memcpy(&eh, base, sizeof eh);
    for (size_t i = 0; i < eh.e_phnum; i++) {
        ElfW(Phdr) ph;
        memcpy(&ph, base + eh.e_phoff + i * sizeof ph, sizeof ph);
        if (ph.p_type == PT_INTERP) {
            cap_platform_say(why, n, "the executable was started by a dynamic loader (PT_INTERP), so a library "
                             "could have run before this check", NULL, NULL);
            cap_platform_fix(why, n, "build the program with `capstan build`, which links it static-pie");
            return false;
        }
        if (ph.p_type == PT_DYNAMIC) {
            const unsigned char *dyn = (const unsigned char *)(bias + ph.p_vaddr);
            size_t count = ph.p_memsz / sizeof(ElfW(Dyn));
            for (size_t k = 0; k < count && k < 4096; k++) {
                ElfW(Dyn) d;
                memcpy(&d, dyn + k * sizeof d, sizeof d);
                if (d.d_tag == DT_NULL) break;
                if (d.d_tag == DT_NEEDED) {
                    cap_platform_say(why, n, "the executable names a library (DT_NEEDED), so a library could have "
                                     "run before this check", NULL, NULL);
                    cap_platform_fix(why, n, "build the program with `capstan build`, which links it static-pie");
                    return false;
                }
            }
        }
    }
    return true;
}

/* Relocation data read-only (RELRO): a static-pie musl executable relocates itself but never
   makes its PT_GNU_RELRO range read-only, so .init_array, .fini_array, .data.rel.ro and the GOT
   would stay writable. The program-entry check makes the whole pages of that range read-only
   (rounding as glibc's loader does) before anything else, and the maps check then refuses if any
   of it is still writable. Returns false, with why, if mprotect fails. */
static uintptr_t cap_platform_relro_lo, cap_platform_relro_hi;

static bool cap_platform_relro_range(const unsigned char *base, uintptr_t bias, uintptr_t *lo, uintptr_t *hi) {
    ElfW(Ehdr) eh;
    memcpy(&eh, base, sizeof eh);
    uintptr_t page = (uintptr_t)sysconf(_SC_PAGESIZE);
    if (!page || (page & (page - 1))) page = 4096;
    *lo = *hi = 0;
    for (size_t i = 0; i < eh.e_phnum; i++) {
        ElfW(Phdr) ph;
        memcpy(&ph, base + eh.e_phoff + i * sizeof ph, sizeof ph);
        if (ph.p_type == PT_GNU_RELRO) {
            *lo = (bias + ph.p_vaddr) & ~(page - 1);
            *hi = (bias + ph.p_vaddr + ph.p_memsz) & ~(page - 1);
            return *hi > *lo;
        }
    }
    return false;
}

static bool cap_platform_relro_protect(const unsigned char *base, uintptr_t bias, char *why, size_t n) {
    uintptr_t lo, hi;
    if (!cap_platform_relro_range(base, bias, &lo, &hi)) return true;    /* nothing to protect */
    if (mprotect((void *)lo, hi - lo, PROT_READ) != 0) {
        cap_platform_say(why, n, "the executable's relocation data (PT_GNU_RELRO) cannot be made read-only",
                         NULL, NULL);
        cap_platform_fix(why, n, "run it where mprotect(2) is allowed");
        return false;
    }
    cap_platform_relro_lo = lo;
    cap_platform_relro_hi = hi;
    return true;
}

/* /proc/self/maps, parsed a buffer at a time (cap_platform_maps_feed, then cap_platform_maps_end):
   no line may be both writable and executable, and the stack may not be executable. Only the
   address range and the permissions (the first two fields) and, for a refusal, the start of the
   path are kept; a line may continue in the next buffer. */
struct cap_platform_maps_state {
    char range[64], perms[8], path[256];
    size_t rlen, plen, pathlen;
    int field;               /* 0 range, 1 perms, 2 offset, 3 device, 4 inode, 5 path */
    bool in_field;
    unsigned long lines;
    uintptr_t relro_lo, relro_hi;   /* relocation data made read-only; 0, 0 if none */
};

/* The "lo-hi" address range of a maps line: false if it is not two hexadecimal numbers. */
static bool cap_platform_range(const char *r, uintptr_t *lo, uintptr_t *hi) {
    uintptr_t v[2] = {0, 0};
    int k = 0, digits = 0;
    for (; *r; r++) {
        int c = (unsigned char)*r, d;
        if (c == '-' && k == 0 && digits) { k = 1; digits = 0; continue; }
        if (c >= '0' && c <= '9') d = c - '0';
        else if (c >= 'a' && c <= 'f') d = c - 'a' + 10;
        else return false;
        if (++digits > 16) return false;
        v[k] = v[k] * 16 + (uintptr_t)d;
    }
    if (k != 1 || !digits || v[1] <= v[0]) return false;
    *lo = v[0];
    *hi = v[1];
    return true;
}

static bool cap_platform_maps_feed(struct cap_platform_maps_state *st, const char *buf, size_t len,
                                   char *why, size_t n) {
    for (size_t i = 0; i < len; i++) {
        char ch = buf[i];
        if (ch == '\n') {
            st->range[st->rlen < sizeof st->range ? st->rlen : sizeof st->range - 1] = 0;
            st->perms[st->plen < sizeof st->perms ? st->plen : sizeof st->perms - 1] = 0;
            st->path[st->pathlen < sizeof st->path ? st->pathlen : sizeof st->path - 1] = 0;
            if (st->plen != 4 || st->rlen == 0) {
                cap_platform_say(why, n, "/proc/self/maps has a line that cannot be parsed", NULL, NULL);
                cap_platform_fix(why, n, "run it on a Linux kernel whose /proc/self/maps has the usual format");
                return false;
            }
            st->lines++;
            bool w = st->perms[1] == 'w', x = st->perms[2] == 'x';
            uintptr_t lo, hi;
            if (st->relro_hi && !cap_platform_range(st->range, &lo, &hi)) {
                cap_platform_say(why, n, "/proc/self/maps has a line that cannot be parsed", NULL, NULL);
                cap_platform_fix(why, n, "run it on a Linux kernel whose /proc/self/maps has the usual format");
                return false;
            }
            if (st->relro_hi && w && lo < st->relro_hi && hi > st->relro_lo) {
                cap_platform_say(why, n, "the executable's relocation data (PT_GNU_RELRO) is still writable at ",
                                 st->range, NULL);
                cap_platform_fix(why, n, "build the program with `capstan build`");
                return false;
            }
            bool stack = strncmp(st->path, "[stack", 6) == 0;
            if (w && x) {
                cap_platform_say5(why, n, "memory is both writable and executable at ", st->range,
                                  st->pathlen ? " (" : "", st->pathlen ? st->path : "", st->pathlen ? ")" : "");
                cap_platform_fix(why, n, "run it without the tool or library that made that memory (a debugger's or profiler's code such as valgrind's, or a library in LD_PRELOAD or LD_AUDIT)");
                return false;
            }
            if (stack && x) {
                cap_platform_say(why, n, "the stack is executable at ", st->range, NULL);
                cap_platform_fix(why, n, "unset LD_PRELOAD and LD_AUDIT, or rebuild the library that asks for an executable stack with -Wl,-z,noexecstack");
                return false;
            }
            st->rlen = st->plen = st->pathlen = 0;
            st->field = 0;
            st->in_field = false;
            continue;
        }
        bool space = ch == ' ' || ch == '\t';
        if (st->field < 5) {
            if (space) {
                if (st->in_field) { st->field++; st->in_field = false; }
                continue;
            }
            st->in_field = true;
            if (st->field == 0 && st->rlen < sizeof st->range - 1) st->range[st->rlen++] = ch;
            if (st->field == 1) { if (st->plen < sizeof st->perms - 1) st->perms[st->plen] = ch; st->plen++; }
            continue;
        }
        /* field 5 begins after the inode's trailing spaces */
        if (!st->pathlen && space) continue;
        if (st->pathlen < sizeof st->path - 1) st->path[st->pathlen] = ch;
        st->pathlen++;
    }
    return true;
}

static bool cap_platform_maps_end(const struct cap_platform_maps_state *st, char *why, size_t n) {
    if (st->field != 0 || st->rlen || st->plen || st->in_field) {
        cap_platform_say(why, n, "/proc/self/maps ends in the middle of a line", NULL, NULL);
        cap_platform_fix(why, n, "mount /proc where the program runs");
        return false;
    }
    if (st->lines == 0) {
        cap_platform_say(why, n, "/proc/self/maps is empty", NULL, NULL);
        cap_platform_fix(why, n, "mount /proc where the program runs");
        return false;
    }
    return true;
}

static bool cap_platform_maps(char *why, size_t n) {
    int fd;
    do { fd = open("/proc/self/maps", O_RDONLY | O_CLOEXEC | O_NOCTTY); } while (fd < 0 && errno == EINTR);
    if (fd < 0) {
        cap_platform_say(why, n, "/proc/self/maps cannot be opened, so no mapping can be shown not to be "
                         "both writable and executable", NULL, NULL);
        cap_platform_fix(why, n, "mount /proc and let the program read /proc/self/maps");
        return false;
    }
    struct cap_platform_maps_state st;
    memset(&st, 0, sizeof st);
    st.relro_lo = cap_platform_relro_lo;
    st.relro_hi = cap_platform_relro_hi;
    char buf[4096];
    for (;;) {
        ssize_t r = read(fd, buf, sizeof buf);
        if (r < 0 && errno == EINTR) continue;
        if (r < 0) {
            close(fd);
            cap_platform_say(why, n, "/proc/self/maps cannot be read", NULL, NULL);
            cap_platform_fix(why, n, "mount /proc and let the program read /proc/self/maps");
            return false;
        }
        if (r == 0) break;
        if (!cap_platform_maps_feed(&st, buf, (size_t)r, why, n)) { close(fd); return false; }
    }
    close(fd);
    return cap_platform_maps_end(&st, why, n);
}

/* One loaded object's program headers: no PT_LOAD both writable and executable, and a
   PT_GNU_STACK without PF_X (none at all is refused, except for the kernel's vDSO). lib is
   appended to a library's refusal (decision 5).
   The vDSO: glibc's dl_iterate_phdr lists it (it is found by its address, AT_SYSINFO_EHDR, and
   has no PT_GNU_STACK). musl's, in a static program (every Capstan program on Linux), lists only
   the executable: the vDSO is not walked here, and the maps check below sees its mapping (the
   kernel maps it read and execute, never writable). The library cases are reached only in a
   process with a dynamic loader, which cap_platform_static_ok refuses first; the unit tests
   (tests/platform/test_platform.c, built dynamically) reach them directly. */
static bool cap_platform_phdrs_ok(const ElfW(Phdr) *ph, size_t phnum, bool vdso, const char *name,
                                  const char *lib, char *why, size_t n) {
    bool gnu_stack = false;
    for (size_t i = 0; i < phnum; i++) {
        const ElfW(Phdr) *p = &ph[i];
        if (p->p_type == PT_LOAD && (p->p_flags & PF_W) && (p->p_flags & PF_X)) {
            cap_platform_say(why, n, name, " has a segment that is both writable and executable", lib);
            cap_platform_fix(why, n, "unset LD_PRELOAD and LD_AUDIT, or rebuild that object without a writable and executable segment");
            return false;
        }
        if (p->p_type == PT_GNU_STACK) {
            gnu_stack = true;
            if (p->p_flags & PF_X) {
                cap_platform_say(why, n, name, " asks for an executable stack (PT_GNU_STACK with PF_X)", lib);
                cap_platform_fix(why, n, "unset LD_PRELOAD and LD_AUDIT, or rebuild that object with -Wl,-z,noexecstack");
                return false;
            }
        }
    }
    if (!gnu_stack && !vdso) {
        cap_platform_say(why, n, name, " has no PT_GNU_STACK, which the loader reads as a request for an "
                         "executable stack", lib);
        cap_platform_fix(why, n, "unset LD_PRELOAD and LD_AUDIT, or rebuild that object with -Wl,-z,noexecstack");
        return false;
    }
    return true;
}

/* After the walk: a walk that listed nothing cannot show anything has DEP. */
static bool cap_platform_objects_listed(int count, char *why, size_t n) {
    if (count == 0) {
        cap_platform_say(why, n, "the loaded objects cannot be listed, so none can be shown to have DEP", NULL, NULL);
        cap_platform_fix(why, n, "build the program with `capstan build`");
        return false;
    }
    return true;
}

struct cap_platform_objects { char *why; size_t n; bool ok; uintptr_t vdso; int count; };

static int cap_platform_object(struct dl_phdr_info *info, size_t size, void *data) {
    struct cap_platform_objects *s = (struct cap_platform_objects *)data;
    (void)size;
    s->count++;
    const char *name = info->dlpi_name && info->dlpi_name[0] ? info->dlpi_name : (s->count == 1 ? "the executable" : "an unnamed object");
    /* For a library, why it is refused: decision 5. */
    const char *lib = s->count == 1 ? "" : " (a library without DEP is never loaded)";
    bool vdso = false;
    for (int i = 0; i < info->dlpi_phnum; i++) {
        const ElfW(Phdr) *p = &info->dlpi_phdr[i];
        if (p->p_type == PT_LOAD && p->p_offset == 0 && s->vdso && info->dlpi_addr + p->p_vaddr == s->vdso) vdso = true;
    }
    if (!cap_platform_phdrs_ok(info->dlpi_phdr, info->dlpi_phnum, vdso, name, lib, s->why, s->n)) {
        s->ok = false;
        return 1;
    }
    return 0;
}

/* Every object dl_iterate_phdr lists: in a static musl program, the executable alone. */
static bool cap_platform_objects(char *why, size_t n) {
    struct cap_platform_objects s = {why, n, true, (uintptr_t)getauxval(AT_SYSINFO_EHDR), 0};
    dl_iterate_phdr(cap_platform_object, &s);
    if (!s.ok) return false;
    return cap_platform_objects_listed(s.count, why, n);
}

static bool cap_platform_check(char *why, size_t n) {
    return cap_platform_personality(why, n)
        && cap_platform_randomize_va_space(why, n)
        && cap_platform_main_pie(why, n)
        && cap_platform_objects(why, n)
        && cap_platform_maps(why, n);
}

#elif defined(__APPLE__)

/* The index of the executable among the loaded images: the image whose header is the one the
   C library names as the executable's (_NSGetMachExecuteHeader). It is image 0 in an ordinary
   process, but a library in DYLD_INSERT_LIBRARIES may be listed before it, so no index is
   assumed. */
static bool cap_platform_main_image(uint32_t count, uint32_t *index, char *why, size_t n) {
    const struct mach_header *main_header = (const struct mach_header *)_NSGetMachExecuteHeader();
    for (uint32_t i = 0; main_header && i < count; i++) {
        if (_dyld_get_image_header(i) == main_header) {
            *index = i;
            return true;
        }
    }
    cap_platform_say(why, n, "the executable cannot be found among the loaded images", NULL, NULL);
    cap_platform_fix(why, n, "unset DYLD_INSERT_LIBRARIES");
    return false;
}

static bool cap_platform_image(uint32_t i, bool is_main, char *why, size_t n) {
    const struct mach_header *h = _dyld_get_image_header(i);
    const char *name = _dyld_get_image_name(i);
    if (!name) name = is_main ? "the executable" : "an unnamed image";
    if (!h) {
        cap_platform_say(why, n, "the header of ", name, " cannot be read");
        cap_platform_fix(why, n, "unset DYLD_INSERT_LIBRARIES");
        return false;
    }
    if (h->magic != MH_MAGIC_64) {
        cap_platform_say(why, n, name, " is not a 64-bit Mach-O image", NULL);
        cap_platform_fix(why, n, "unset DYLD_INSERT_LIBRARIES");
        return false;
    }
    if (h->flags & MH_ALLOW_STACK_EXECUTION) {
        cap_platform_say(why, n, name, " asks for an executable stack (MH_ALLOW_STACK_EXECUTION; "
                         "a library without DEP is never loaded)", NULL);
        cap_platform_fix(why, n, "unset DYLD_INSERT_LIBRARIES, or rebuild that image without -allow_stack_execute");
        return false;
    }
    if (is_main) {
        if (!(h->flags & MH_PIE)) {
            cap_platform_say(why, n, "the executable is not position-independent (no MH_PIE), so it is "
                             "not randomised", NULL, NULL);
            cap_platform_fix(why, n, "build the program with `capstan build`");
            return false;
        }
        if (_dyld_get_image_vmaddr_slide(i) == 0) {
            cap_platform_say(why, n, "address-space layout randomisation is turned off for this process "
                             "(the executable was not slid, as a debugger or _POSIX_SPAWN_DISABLE_ASLR "
                             "arranges)", NULL, NULL);
            cap_platform_fix(why, n, "run it without disabling ASLR; under lldb, `settings set target.disable-aslr false`");
            return false;
        }
    }
    const struct mach_header_64 *h64 = (const struct mach_header_64 *)h;
    const uint8_t *lc = (const uint8_t *)(h64 + 1);
    for (uint32_t k = 0; k < h64->ncmds; k++) {
        const struct load_command *c = (const struct load_command *)lc;
        if (c->cmdsize < sizeof *c) {
            cap_platform_say(why, n, "a load command of ", name, " cannot be parsed");
            cap_platform_fix(why, n, "unset DYLD_INSERT_LIBRARIES");
            return false;
        }
        if (c->cmd == LC_SEGMENT_64) {
            const struct segment_command_64 *seg = (const struct segment_command_64 *)c;
            vm_prot_t wx = VM_PROT_WRITE | VM_PROT_EXECUTE;
            if ((seg->initprot & wx) == wx || (seg->maxprot & wx) == wx) {
                cap_platform_say(why, n, name, " has a segment that may be both writable and executable "
                                 "(a library without DEP is never loaded)", NULL);
                cap_platform_fix(why, n, "unset DYLD_INSERT_LIBRARIES, or rebuild that image without a writable and executable segment");
                return false;
            }
        }
        lc += c->cmdsize;
    }
    return true;
}

/* Every region of the address space, submaps included (mach_vm_region_recurse descends into
   a submap, such as the dyld shared cache's, instead of reporting it as one region): none may
   currently be both writable and executable. A region's maximum protection is not used:
   ordinary anonymous memory has VM_PROT_ALL as its maximum. */
static bool cap_platform_regions(char *why, size_t n) {
    mach_vm_address_t addr = 0;
    natural_t depth = 0;
    int regions = 0;
    for (;;) {
        mach_vm_size_t size = 0;
        vm_region_submap_info_data_64_t info;
        mach_msg_type_number_t count = VM_REGION_SUBMAP_INFO_COUNT_64;
        kern_return_t kr = mach_vm_region_recurse(mach_task_self(), &addr, &size, &depth,
                                                  (vm_region_recurse_info_t)&info, &count);
        if (kr == KERN_INVALID_ADDRESS) break;        /* past the last region */
        if (kr != KERN_SUCCESS) {
            cap_platform_say(why, n, "the address space cannot be listed (mach_vm_region_recurse), so no "
                             "region can be shown not to be both writable and executable", NULL, NULL);
            cap_platform_fix(why, n, "run it where the task may inspect its own address space");
            return false;
        }
        if (info.is_submap) {
            if (depth >= 64) {
                cap_platform_say(why, n, "the address space's submaps nest too deeply to be listed", NULL, NULL);
                cap_platform_fix(why, n, "run it where the task may inspect its own address space");
                return false;
            }
            depth++;
            continue;                                  /* the same address, one level down */
        }
        regions++;
        if ((info.protection & (VM_PROT_WRITE | VM_PROT_EXECUTE)) == (VM_PROT_WRITE | VM_PROT_EXECUTE)) {
            cap_platform_say(why, n, "memory is both writable and executable in this process", NULL, NULL);
            cap_platform_fix(why, n, "run it without the tool or library that made that memory (a debugger's or profiler's code, or a library in DYLD_INSERT_LIBRARIES)");
            return false;
        }
        if (addr + size <= addr) break;
        addr += size;
    }
    if (!regions) {
        cap_platform_say(why, n, "the address space cannot be listed (no regions)", NULL, NULL);
        cap_platform_fix(why, n, "run it where the task may inspect its own address space");
        return false;
    }
    return true;
}

static bool cap_platform_check(char *why, size_t n) {
    uint32_t count = _dyld_image_count();
    if (count == 0) {
        cap_platform_say(why, n, "the loaded images cannot be listed, so none can be shown to have DEP", NULL, NULL);
        cap_platform_fix(why, n, "build the program with `capstan build`");
        return false;
    }
    uint32_t main_index = 0;
    if (!cap_platform_main_image(count, &main_index, why, n)) return false;
    for (uint32_t i = 0; i < count; i++)
        if (!cap_platform_image(i, i == main_index, why, n)) return false;
    return cap_platform_regions(why, n);
}

#else

static bool cap_platform_check(char *why, size_t n) {
    cap_platform_say(why, n, "this system is not one on which the runtime can establish ASLR and DEP "
                     "(Linux and macOS only)", NULL, NULL);
    cap_platform_fix(why, n, "run it on Linux or macOS");
    return false;
}

#endif

/* The checks a Capstan program makes about itself, beyond cap_platform_check: those that only a
   program the driver built can pass, so the runtime's own C unit tests, which are not Capstan
   programs and may run under ASan, do not make them (they call the check functions directly).
   - Linux: the executable is static-pie with no PT_INTERP and no DT_NEEDED, so no dynamic loader
     and no library ran before this check (decision 9; the ruling on P2), and its relocation data
     is made read-only first (PT_GNU_RELRO, which musl's static start-up leaves writable).
   - macOS: the executable is signed with the hardened runtime (csops reports CS_RUNTIME), under
     which dyld ignores DYLD_INSERT_LIBRARIES, and every other loaded image is part of the system,
     in the dyld shared cache (MH_DYLIB_IN_CACHE), or dyld itself. */
#if defined(__linux__)
__attribute__((unused)) static bool cap_platform_program_check(char *why, size_t n) {
    uintptr_t bias = 0;
    if (!cap_platform_pie_ok(__ehdr_start, getauxval(AT_PHDR), &bias, why, n)) return false;
    if (!cap_platform_static_ok(__ehdr_start, bias, why, n)) return false;
    if (!cap_platform_relro_protect(__ehdr_start, bias, why, n)) return false;
    return cap_platform_check(why, n);
}
#elif defined(__APPLE__)
extern int csops(pid_t pid, unsigned int ops, void *useraddr, size_t usersize);
#define CAP_CS_OPS_STATUS 0
#define CAP_CS_RUNTIME 0x10000u
#define CAP_MH_DYLIB_IN_CACHE 0x80000000u

/* The code-signing status (csops CS_OPS_STATUS) has the hardened-runtime flag. */
static bool cap_platform_hardened_ok(int got, uint32_t flags, char *why, size_t n) {
    if (got != 0) {
        cap_platform_say(why, n, "the executable's code-signing status cannot be read, so it cannot be shown "
                         "that dyld ignores DYLD_INSERT_LIBRARIES", NULL, NULL);
        cap_platform_fix(why, n, "build the program with `capstan build`, which signs it");
        return false;
    }
    if (!(flags & CAP_CS_RUNTIME)) {
        cap_platform_say(why, n, "the executable is not signed with the hardened runtime, so dyld would load a "
                         "library named in DYLD_INSERT_LIBRARIES", NULL, NULL);
        cap_platform_fix(why, n, "build the program with `capstan build`, which signs it with "
                         "`codesign -s - -o runtime`");
        return false;
    }
    return true;
}

/* A loaded image other than the executable is part of the system: in the dyld shared cache, or
   dyld itself. */
static bool cap_platform_system_image_ok(uint32_t header_flags, const char *name, char *why, size_t n) {
    if ((header_flags & CAP_MH_DYLIB_IN_CACHE) || (name && strcmp(name, "/usr/lib/dyld") == 0)) return true;
    cap_platform_say(why, n, name ? name : "an unnamed image",
                     " is loaded but is not part of the system (not in the dyld shared cache)", NULL);
    cap_platform_fix(why, n, "unset DYLD_INSERT_LIBRARIES and DYLD_LIBRARY_PATH");
    return false;
}

/* The executable has a __RESTRICT segment (tools/capstan-cc links one in), under which dyld
   ignores DYLD_* variables whatever else holds. */
static bool cap_platform_restricted_ok(const struct mach_header *h, char *why, size_t n) {
    if (h && h->magic == MH_MAGIC_64) {
        const struct mach_header_64 *h64 = (const struct mach_header_64 *)h;
        const uint8_t *lc = (const uint8_t *)(h64 + 1);
        for (uint32_t k = 0; k < h64->ncmds; k++) {
            const struct load_command *c = (const struct load_command *)lc;
            if (c->cmdsize < sizeof *c) break;
            if (c->cmd == LC_SEGMENT_64 &&
                strncmp(((const struct segment_command_64 *)c)->segname, "__RESTRICT", 16) == 0) return true;
            lc += c->cmdsize;
        }
    }
    cap_platform_say(why, n, "the executable has no __RESTRICT segment, so dyld could load a library named in "
                     "DYLD_INSERT_LIBRARIES", NULL, NULL);
    cap_platform_fix(why, n, "build the program with `capstan build`");
    return false;
}

__attribute__((unused)) static bool cap_platform_program_check(char *why, size_t n) {
    uint32_t flags = 0;
    int got = csops(getpid(), CAP_CS_OPS_STATUS, &flags, sizeof flags);
    if (!cap_platform_hardened_ok(got, flags, why, n)) return false;
    if (!cap_platform_restricted_ok((const struct mach_header *)_NSGetMachExecuteHeader(), why, n)) return false;
    uint32_t count = _dyld_image_count();
    uint32_t main_index = 0;
    if (!cap_platform_main_image(count, &main_index, why, n)) return false;
    for (uint32_t i = 0; i < count; i++) {
        if (i == main_index) continue;
        const struct mach_header *h = _dyld_get_image_header(i);
        if (!h || !cap_platform_system_image_ok(h->flags, _dyld_get_image_name(i), why, n)) {
            if (!h) {
                cap_platform_say(why, n, "a loaded image's header cannot be read", NULL, NULL);
                cap_platform_fix(why, n, "unset DYLD_INSERT_LIBRARIES");
            }
            return false;
        }
    }
    return cap_platform_check(why, n);
}
#else
__attribute__((unused)) static bool cap_platform_program_check(char *why, size_t n) {
    return cap_platform_check(why, n);
}
#endif

/* Refuse to run: the reason on standard error, then status 104. */
__attribute__((unused, noreturn)) static void cap_platform_refuse(const char *why) {
    static const char head[] = "capstan: refusing to run: ";
    static const char tail[] = " [ASLR and DEP are mandatory: decisions 4 and 5 of 15 December 2026]\n";
    ssize_t r;
    r = write(2, head, sizeof head - 1);
    r = write(2, why, strlen(why));
    r = write(2, tail, sizeof tail - 1);
    (void)r;
    _exit(CAP_PLATFORM_STATUS);
}

/* The program entry: every C file the compiler generates says CAP_PROGRAM_ENTRY once, after the
   runtime's header, and so gets this constructor. Before main, it refuses to run, with status
   104, unless ASLR and DEP hold. There is no switch that leaves it out. Priority 101 puts it first
   among constructors. In the static-pie musl executables the driver builds on Linux, nothing of
   the program runs before it: there is no dynamic loader, musl runs no DT_PREINIT_ARRAY in a
   static executable and has no IFUNC, so only musl's own start-up precedes it. */
__attribute__((unused)) static void cap_platform_program_start(void) {
    char why[CAP_PLATFORM_WHY];
    if (!cap_platform_program_check(why, sizeof why)) cap_platform_refuse(why);
}
#define CAP_PROGRAM_ENTRY \
    __attribute__((constructor(101))) static void cap_platform_start(void) { cap_platform_program_start(); }

#endif
