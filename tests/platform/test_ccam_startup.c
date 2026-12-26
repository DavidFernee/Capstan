/*
 * The CCAM routes' ASLR and DEP start-up check (runtime/capstan_startup_x64.s), each check called
 * directly with values the system will not give here. Linked with the assembly source itself, so
 * tests/platform/mutate_ccam_startup.py can remove one check at a time from a copy of it and
 * require this test to fail. Every refusal must say how to fix it (decision 12).
 *
 * Prints "N checks" and exits 0, or names each failure and exits 1. Linux x86-64 only.
 */
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <elf.h>

const char *cap_chk_personality(long p);
const char *cap_chk_va(const char *buf, long len);
const char *cap_chk_phdrs(const Elf64_Phdr *ph, long n);
const char *cap_chk_maps_feed(uint64_t *state, const char *buf, long len);
const char *cap_chk_maps_end(uint64_t *state);

static int checks = 0, failures = 0;

static void want(const char *got, int refuse, const char *what, const char *needle) {
    checks++;
    if (!!got != refuse) {
        failures++;
        fprintf(stderr, "FAIL %s: %s%s\n", what, got ? "refused: " : "accepted", got ? got : "");
    } else if (got && needle && !strstr(got, needle)) {
        failures++;
        fprintf(stderr, "FAIL %s: the refusal does not say \"%s\": %s\n", what, needle, got);
    } else if (got && !strstr(got, "; to fix it, ")) {
        failures++;
        fprintf(stderr, "FAIL %s: the refusal does not say how to fix it: %s\n", what, got);
    }
}

static void va(const char *text, long len, int refuse, const char *what) {
    want(cap_chk_va(text, len), refuse, what, "randomize_va_space");
}

/* maps text fed in pieces of step bytes, then ended. */
static const char *maps_text(const char *text, long step) {
    uint64_t state[9];
    memset(state, 0, sizeof state);
    long len = (long)strlen(text);
    for (long at = 0; at < len; at += step) {
        long k = len - at < step ? len - at : step;
        const char *why = cap_chk_maps_feed(state, text + at, k);
        if (why) return why;
    }
    return cap_chk_maps_end(state);
}

static void maps(const char *text, int refuse, const char *what, const char *needle) {
    long steps[] = {1, 3, 7, 4096};
    for (unsigned i = 0; i < sizeof steps / sizeof steps[0]; i++)
        want(maps_text(text, steps[i]), refuse, what, needle);
}

static void phdrs(const Elf64_Phdr *ph, long n, int refuse, const char *what, const char *needle) {
    want(cap_chk_phdrs(ph, n), refuse, what, needle);
}

int main(void) {
    want(cap_chk_personality(0), 0, "personality PER_LINUX", NULL);
    want(cap_chk_personality(0x0020000 | 0x1000000), 0, "personality UNAME26 and SHORT_INODE", NULL);
    want(cap_chk_personality(-1), 1, "personality unreadable", "cannot be read");
    want(cap_chk_personality(0x0040000), 1, "personality ADDR_NO_RANDOMIZE (setarch -R)", "ADDR_NO_RANDOMIZE");
    want(cap_chk_personality(0x0400000), 1, "personality READ_IMPLIES_EXEC (setarch -X)", "READ_IMPLIES_EXEC");
    want(cap_chk_personality(0x0200000), 1, "personality ADDR_COMPAT_LAYOUT (setarch -L)", "not known");
    want(cap_chk_personality(0x0100000), 1, "personality MMAP_PAGE_ZERO (setarch -Z)", "not known");
    want(cap_chk_personality(0x8000000), 1, "personality ADDR_LIMIT_3GB (setarch -3)", "not known");
    want(cap_chk_personality(0x0800000), 1, "personality ADDR_LIMIT_32BIT (setarch -B)", "not known");
    want(cap_chk_personality(0x8), 1, "personality PER_LINUX32", "not known");

    va("2\n", 2, 0, "randomize_va_space 2");
    va("2", 1, 0, "randomize_va_space 2 without a newline");
    va("1\n", 2, 1, "randomize_va_space 1");
    va("0\n", 2, 1, "randomize_va_space 0");
    va("22\n", 3, 1, "randomize_va_space 22");
    va("2 ", 2, 1, "randomize_va_space \"2 \"");
    va("", 0, 1, "randomize_va_space empty");
    va("3\n", 2, 1, "randomize_va_space 3");

    Elf64_Phdr good[3], ph[3];
    memset(good, 0, sizeof good);
    good[0].p_type = PT_LOAD; good[0].p_flags = PF_R | PF_X;
    good[1].p_type = PT_LOAD; good[1].p_flags = PF_R | PF_W;
    good[2].p_type = PT_GNU_STACK; good[2].p_flags = PF_R | PF_W;
    phdrs(good, 3, 0, "headers with DEP", NULL);
    memcpy(ph, good, sizeof ph); ph[0].p_flags |= PF_W;
    phdrs(ph, 3, 1, "a W+X PT_LOAD", "both writable and executable");
    memcpy(ph, good, sizeof ph); ph[1].p_type = PT_DYNAMIC;
    phdrs(ph, 3, 1, "PT_DYNAMIC", "would load libraries");
    memcpy(ph, good, sizeof ph); ph[1].p_type = PT_INTERP;
    phdrs(ph, 3, 1, "PT_INTERP", "would load libraries");
    memcpy(ph, good, sizeof ph); ph[2].p_flags |= PF_X;
    phdrs(ph, 3, 1, "an executable PT_GNU_STACK", "executable stack");
    phdrs(good, 2, 1, "no PT_GNU_STACK", "no PT_GNU_STACK");

    const char *ok =
        "00400000-00401000 r--p 00000000 08:01 12 /tmp/prog\n"
        "00401000-00402000 r-xp 00001000 08:01 12 /tmp/prog with spaces\n"
        "7ffd1e3a0000-7ffd1e3c1000 rw-p 00000000 00:00 0                          [stack]\n"
        "7ffd1e3fa000-7ffd1e3fc000 r-xp 00000000 00:00 0                          [vdso]\n"
        "7f00aa000000-7f00aa021000 rw-p 00000000 00:00 0\n";
    maps(ok, 0, "ordinary maps", NULL);
    maps("7f00aa000000-7f00aa021000 rwxp 00000000 00:00 0\n", 1, "maps: an anonymous W+X line", "both writable and executable");
    maps("00401000-00402000 rwxp 00001000 08:01 12 /tmp/prog\n", 1, "maps: a W+X file mapping", "both writable and executable");
    maps("7ffd1e3a0000-7ffd1e3c1000 r-xp 00000000 00:00 0 [stack]\n", 1, "maps: an executable stack", "the stack is executable");
    maps("7ffd1e3a0000-7ffd1e3c1000 rw-p 00000000 00:00 0 [stack:1234]\n", 0, "maps: a thread's stack, not executable", NULL);
    maps("7ffd1e3a0000-7ffd1e3c1000 r-xp 00000000 00:00 0 [stac]\n", 0, "maps: an executable mapping that is not the stack", NULL);
    maps("7ffd1e3a0000-7ffd1e3c1000 rwx 00000000 00:00 0\n", 1, "maps: permissions of three characters", "cannot be parsed");
    maps("7ffd1e3a0000-7ffd1e3c1000 rw-pp 00000000 00:00 0\n", 1, "maps: permissions of five characters", "cannot be parsed");
    maps(" rw-p 00000000 00:00 0\n", 1, "maps: a line without an address range", "cannot be parsed");
    maps("\n", 1, "maps: an empty line", "cannot be parsed");
    maps("", 1, "maps: no lines at all", "is empty");
    maps("7f00aa000000-7f00aa021000 rw-p 00000000 00:00 0", 1, "maps: no final newline", "middle of a line");

    if (failures) {
        fprintf(stderr, "%d of %d checks failed\n", failures, checks);
        return 1;
    }
    printf("%d checks\n", checks);
    return 0;
}
