/*
 * Capstan runtime: ASLR and DEP are mandatory (decisions 4 and 5 of 15 December 2026,
 * docs/architecture/DECISIONS-2026-12-15.md).
 *
 *   "Capstan cannot run without ASLR or DEP, nor any compiled programs."
 *   "A library that has DEP disabled can never be called by a Capstan executable."
 *
 * Every program built with this runtime, the compiler and the rest of the toolchain included,
 * checks its own process before `main` (a constructor, so before the collector, the program's
 * constants and any code the program wrote) and refuses to run, with a diagnostic on standard
 * error and status 104, unless all of the following hold. When a fact cannot be established
 * (a file that cannot be opened or read, an answer that cannot be parsed, a platform the
 * runtime does not know) the program refuses as well: the check fails closed.
 *
 * Linux
 *   - ASLR: the process's personality is the Linux domain with no flag but those that leave
 *     memory alone (an allow-list: ADDR_NO_RANDOMIZE from `setarch -R`, READ_IMPLIES_EXEC,
 *     ADDR_COMPAT_LAYOUT and every other flag are refused); /proc/sys/kernel/randomize_va_space is exactly 2 (full
 *     randomisation, the kernel's default: at 1 the heap that brk grows is not randomised
 *     apart from the image, so a leaked heap address gives the image's); and the main
 *     executable is position-independent (its ELF type is ET_DYN and it was loaded at a
 *     nonzero bias), so its code and data move too.
 *   - DEP: no mapping in /proc/self/maps is both writable and executable, and the stack is
 *     not executable; no loaded object (dl_iterate_phdr: the executable, the dynamic loader
 *     and every library, LD_PRELOAD included) has a PT_LOAD both writable and executable, or
 *     a PT_GNU_STACK that asks for an executable stack, or no PT_GNU_STACK at all (which the
 *     loader reads as a request for one). The kernel's vDSO, which carries no PT_GNU_STACK,
 *     is checked for writable and executable segments only. This is how decision 5 applies
 *     to the libraries a program is linked against now (libc, libm, libpthread, ...): one
 *     without DEP stops the program before it runs.
 * macOS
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
#elif defined(__APPLE__)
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

/* The main executable is position-independent and was loaded at a nonzero bias. Its own ELF
   header is found through __ehdr_start, which the linker defines in every executable whose
   headers are loaded (GNU ld and lld), so this needs no PT_PHDR: a static-pie executable has
   none. Built by the driver, it is static-pie and has no PT_INTERP and no DT_NEEDED: no
   dynamic loader runs before this check, so no preloaded library can either. */
extern const unsigned char __ehdr_start[] __attribute__((weak, visibility("hidden")));

/* __ehdr_start is declared as bytes of unknown extent, and the header and program headers are
   copied out of them: the program headers lie beyond the ELF header, so reaching them through a
   pointer to an Ehdr object would read outside that object (UBSan's object-size check). */
static bool cap_platform_main_pie(char *why, size_t n) {
    const unsigned char *base = __ehdr_start;
    ElfW(Ehdr) eh;
    if (!base) {
        cap_platform_say(why, n, "the executable's ELF header cannot be found, so position independence "
                         "cannot be established", NULL, NULL);
        cap_platform_fix(why, n, "build the program with `capstan build`");
        return false;
    }
    memcpy(&eh, base, sizeof eh);
    if (memcmp(eh.e_ident, ELFMAG, SELFMAG) != 0 || eh.e_phentsize != sizeof(ElfW(Phdr)) || eh.e_phnum == 0) {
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
        cap_platform_fix(why, n, "build the program with `capstan build`, which links it position-independent");
        return false;
    }
    /* The kernel's view of the same headers, when it gives one, must agree. */
    unsigned long at_phdr = getauxval(AT_PHDR);
    if (at_phdr && at_phdr != (uintptr_t)(base + eh.e_phoff)) {
        cap_platform_say(why, n, "the executable's program headers are not where its ELF header says, "
                         "so position independence cannot be established", NULL, NULL);
        cap_platform_fix(why, n, "build the program with `capstan build`");
        return false;
    }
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
};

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
   appended to a library's refusal (decision 5). */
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

static bool cap_platform_image(uint32_t i, char *why, size_t n) {
    const struct mach_header *h = _dyld_get_image_header(i);
    const char *name = _dyld_get_image_name(i);
    if (!name) name = i == 0 ? "the executable" : "an unnamed image";
    if (!h) {
        cap_platform_say(why, n, "the header of ", name, " cannot be read");
        cap_platform_fix(s->why, s->n, "unset DYLD_INSERT_LIBRARIES");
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
    if (i == 0) {
        if (!(h->flags & MH_PIE)) {
            cap_platform_say(why, n, "the executable is not position-independent (no MH_PIE), so it is "
                             "not randomised", NULL, NULL);
            cap_platform_fix(why, n, "build the program with `capstan build`");
            return false;
        }
        if (_dyld_get_image_vmaddr_slide(0) == 0) {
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
    for (uint32_t i = 0; i < count; i++)
        if (!cap_platform_image(i, why, n)) return false;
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

/* Before main: refuse to run, on standard error with status 104, unless ASLR and DEP hold.
   There is no switch that leaves this out. Priority 101 puts it first among constructors. In the
   static-pie musl executables the driver builds on Linux, nothing of the program runs before it:
   there is no dynamic loader, musl runs no DT_PREINIT_ARRAY in a static executable and has no
   IFUNC, so only musl's own start-up precedes it. */
__attribute__((constructor(101))) static void cap_platform_start(void) {
    char why[CAP_PLATFORM_WHY];
    if (cap_platform_check(why, sizeof why)) return;
    static const char head[] = "capstan: refusing to run: ";
    static const char tail[] = " [ASLR and DEP are mandatory: decisions 4 and 5 of 15 December 2026]\n";
    ssize_t r;
    r = write(2, head, sizeof head - 1);
    r = write(2, why, strlen(why));
    r = write(2, tail, sizeof tail - 1);
    (void)r;
    _exit(CAP_PLATFORM_STATUS);
}

#endif
