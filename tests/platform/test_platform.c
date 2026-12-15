/*
 * The runtime's ASLR and DEP check (runtime/capstan_platform.h), called directly.
 *
 * A Capstan program cannot make memory writable and executable, or change its own
 * personality, so this harness does what no program can and calls cap_platform_check after
 * each change. It first passes the check before main itself (the constructor), like every
 * program; then:
 *   - the process as it started passes;
 *   - an anonymous mapping that is readable, writable and executable is refused, and so is a
 *     writable mapping made executable with mprotect; once each is gone the process passes
 *     again;
 *   - on Linux, the personality flags ADDR_NO_RANDOMIZE and READ_IMPLIES_EXEC are each
 *     refused (the check reads the flag; the layout this process already has is unchanged);
 *   - every refusal names the reason;
 *   - on Linux, each parser is also called on its own with values the system will not give
 *     here: randomize_va_space "1", "0", "22", "2 " and "", malformed and W+X lines of
 *     /proc/self/maps (fed in pieces, as reads may split them), an empty maps, program headers
 *     with each fault, an empty object list, and every personality flag setarch can set.
 * A system that will not create a writable and executable mapping at all (Apple silicon
 * without MAP_JIT, a kernel or policy that enforces W^X) is reported as such, and that case
 * is skipped with its reason; the others still run.
 *
 * Prints "N checks" and exits 0, or names each failure and exits 1.
 */
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#if defined(__linux__)
#include <sys/syscall.h>
#endif
#include "capstan_platform.h"

static int checks = 0, failures = 0;

static void expect(bool want, const char *what, const char *needle) {
    char why[CAP_PLATFORM_WHY];
    why[0] = 0;
    bool got = cap_platform_check(why, sizeof why);
    checks++;
    if (got != want) {
        failures++;
        fprintf(stderr, "FAIL %s: the check %s (%s)\n", what, got ? "passed" : "refused", why);
        return;
    }
    if (!want && needle && !strstr(why, needle)) {
        failures++;
        fprintf(stderr, "FAIL %s: the refusal does not say \"%s\": %s\n", what, needle, why);
    }
}

static void *map_rwx(void) {
    void *p = mmap(NULL, 4096, PROT_READ | PROT_WRITE | PROT_EXEC, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
#if defined(__APPLE__) && defined(MAP_JIT)
    if (p == MAP_FAILED)
        p = mmap(NULL, 4096, PROT_READ | PROT_WRITE | PROT_EXEC, MAP_PRIVATE | MAP_ANONYMOUS | MAP_JIT, -1, 0);
#endif
    return p;
}

#if defined(__linux__)
/* A refusal: the function returned false and said needle. */
static void want(bool got, bool expected, const char *why, const char *what, const char *needle) {
    checks++;
    if (got != expected) {
        failures++;
        fprintf(stderr, "FAIL %s: %s (%s)\n", what, got ? "accepted" : "refused", why);
    } else if (!expected && needle && !strstr(why, needle)) {
        failures++;
        fprintf(stderr, "FAIL %s: the refusal does not say \"%s\": %s\n", what, needle, why);
    } else if (!expected && !strstr(why, "; to fix it, ")) {
        failures++;   /* decision 12: every refusal says how to fix the environment */
        fprintf(stderr, "FAIL %s: the refusal does not say how to fix it: %s\n", what, why);
    }
}

static void va_space(const char *text, size_t len, bool expected, const char *what) {
    char why[CAP_PLATFORM_WHY] = "";
    want(cap_platform_va_space_ok(text, len, why, sizeof why), expected, why, what, "randomize_va_space");
}

/* maps text fed in pieces of size step, then ended. */
static bool maps_text(const char *text, size_t step, char *why, size_t n) {
    struct cap_platform_maps_state st;
    memset(&st, 0, sizeof st);
    size_t len = strlen(text);
    for (size_t at = 0; at < len; at += step) {
        size_t k = len - at < step ? len - at : step;
        if (!cap_platform_maps_feed(&st, text + at, k, why, n)) return false;
    }
    return cap_platform_maps_end(&st, why, n);
}

static void maps(const char *text, bool expected, const char *what, const char *needle) {
    size_t steps[] = {1, 3, 7, 4096};
    for (size_t i = 0; i < sizeof steps / sizeof steps[0]; i++) {
        char why[CAP_PLATFORM_WHY] = "";
        want(maps_text(text, steps[i], why, sizeof why), expected, why, what, needle);
    }
}

static void phdrs(const ElfW(Phdr) *ph, size_t n, bool vdso, bool expected, const char *what, const char *needle) {
    char why[CAP_PLATFORM_WHY] = "";
    want(cap_platform_phdrs_ok(ph, n, vdso, "obj", "", why, sizeof why), expected, why, what, needle);
}

static void personality_value(unsigned long p, bool expected, const char *what, const char *needle) {
    char why[CAP_PLATFORM_WHY] = "";
    want(cap_platform_personality_ok(p, why, sizeof why), expected, why, what, needle);
}

/* Each parser on its own, on values the system will not produce here (decision 6 and the rest). */
static void parsers(void) {
    va_space("2\n", 2, true, "randomize_va_space 2");
    va_space("2", 1, true, "randomize_va_space 2 without a newline");
    va_space("1\n", 2, false, "randomize_va_space 1");
    va_space("0\n", 2, false, "randomize_va_space 0");
    va_space("22\n", 3, false, "randomize_va_space 22");
    va_space("2 \n", 3, false, "randomize_va_space \"2 \"");
    va_space("2\n\n", 3, false, "randomize_va_space with two newlines");
    va_space("", 0, false, "randomize_va_space empty");
    va_space("3\n", 2, false, "randomize_va_space 3");

    const char *ok =
        "55d0c0a00000-55d0c0a01000 r--p 00000000 08:01 123 /usr/bin/prog\n"
        "55d0c0a01000-55d0c0a02000 r-xp 00001000 08:01 123 /usr/bin/prog with spaces\n"
        "7ffd1e3a0000-7ffd1e3c1000 rw-p 00000000 00:00 0                          [stack]\n"
        "7ffd1e3fa000-7ffd1e3fc000 r-xp 00000000 00:00 0                          [vdso]\n"
        "7f00aa000000-7f00aa021000 rw-p 00000000 00:00 0\n";
    maps(ok, true, "ordinary maps", NULL);
    maps("7f00aa000000-7f00aa021000 rwxp 00000000 00:00 0\n", false, "maps: an anonymous W+X line",
         "both writable and executable at 7f00aa000000-7f00aa021000");
    maps("55d0c0a01000-55d0c0a02000 rwxp 00001000 08:01 123 /lib/libwx.so\n", false, "maps: a W+X file mapping",
         "(/lib/libwx.so)");
    maps("7ffd1e3a0000-7ffd1e3c1000 r-xp 00000000 00:00 0 [stack]\n", false, "maps: an executable stack",
         "the stack is executable");
    maps("7ffd1e3a0000-7ffd1e3c1000 rw-p 00000000 00:00 0 [stack:1234]\n", true, "maps: a thread's stack, not executable", NULL);
    maps("7ffd1e3a0000-7ffd1e3c1000 rwx 00000000 00:00 0\n", false, "maps: permissions of three characters", "cannot be parsed");
    maps("7ffd1e3a0000-7ffd1e3c1000 rw-pp 00000000 00:00 0\n", false, "maps: permissions of five characters", "cannot be parsed");
    maps("7ffd1e3a0000-7ffd1e3c1000\n", false, "maps: a line without permissions", "cannot be parsed");
    maps("\n", false, "maps: an empty line", "cannot be parsed");
    maps("", false, "maps: no lines at all", "is empty");
    maps("7f00aa000000-7f00aa021000 rw-p 00000000 00:00 0", false, "maps: no final newline", "middle of a line");

    ElfW(Phdr) good[3], ph[3];
    memset(good, 0, sizeof good);
    good[0].p_type = PT_LOAD; good[0].p_flags = PF_R | PF_X;
    good[1].p_type = PT_LOAD; good[1].p_flags = PF_R | PF_W;
    good[2].p_type = PT_GNU_STACK; good[2].p_flags = PF_R | PF_W;
    phdrs(good, 3, false, true, "headers with DEP", NULL);
    memcpy(ph, good, sizeof ph); ph[0].p_flags |= PF_W;
    phdrs(ph, 3, false, false, "a W+X PT_LOAD", "both writable and executable");
    phdrs(ph, 3, true, false, "a W+X PT_LOAD in the vDSO", "both writable and executable");
    memcpy(ph, good, sizeof ph); ph[2].p_flags |= PF_X;
    phdrs(ph, 3, false, false, "an executable PT_GNU_STACK", "executable stack");
    phdrs(good, 2, false, false, "no PT_GNU_STACK", "no PT_GNU_STACK");
    phdrs(good, 2, true, true, "the vDSO without PT_GNU_STACK", NULL);

    char why[CAP_PLATFORM_WHY] = "";
    want(cap_platform_objects_listed(0, why, sizeof why), false, why, "no loaded object listed", "cannot be listed");
    want(cap_platform_objects_listed(3, why, sizeof why), true, why, "three loaded objects listed", NULL);

    personality_value(0, true, "personality PER_LINUX", NULL);
    personality_value(0x0020000UL | 0x1000000UL, true, "personality UNAME26 and SHORT_INODE", NULL);
    personality_value(0x0040000UL, false, "personality ADDR_NO_RANDOMIZE (setarch -R)", "ADDR_NO_RANDOMIZE");
    personality_value(0x0400000UL, false, "personality READ_IMPLIES_EXEC (setarch -X)", "READ_IMPLIES_EXEC");
    personality_value(0x0200000UL, false, "personality ADDR_COMPAT_LAYOUT (setarch -L)", "not known");
    personality_value(0x0100000UL, false, "personality MMAP_PAGE_ZERO (setarch -Z)", "not known");
    personality_value(0x8000000UL, false, "personality ADDR_LIMIT_3GB (setarch -3)", "not known");
    personality_value(0x0800000UL, false, "personality ADDR_LIMIT_32BIT (setarch -B)", "not known");
    personality_value(0x0008UL, false, "personality PER_LINUX32", "not known");
    personality_value(0x10000000UL, false, "an unknown personality flag", "not known");
}
#endif

int main(void) {
    expect(true, "the process as it started", NULL);
#if defined(__linux__)
    parsers();
#endif

    void *p = map_rwx();
    if (p == MAP_FAILED) {
        printf("skip: this system refuses a writable and executable mapping (W^X enforced below the runtime)\n");
    } else {
        expect(false, "a writable and executable anonymous mapping", "writable and executable");
        munmap(p, 4096);
        expect(true, "after the writable and executable mapping is gone", NULL);
    }

    void *q = mmap(NULL, 4096, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (q == MAP_FAILED) {
        failures++;
        fprintf(stderr, "FAIL an ordinary writable mapping could not be made\n");
    } else {
        expect(true, "an ordinary writable mapping", NULL);
        if (mprotect(q, 4096, PROT_READ | PROT_WRITE | PROT_EXEC) != 0) {
            printf("skip: this system refuses to make a writable mapping executable (W^X enforced below the runtime)\n");
        } else {
            expect(false, "a writable mapping made executable with mprotect", "writable and executable");
        }
        munmap(q, 4096);
        expect(true, "after that mapping is gone", NULL);
    }

#if defined(__linux__)
    long was = syscall(SYS_personality, 0xffffffffUL);
    if (was == -1) {
        failures++;
        fprintf(stderr, "FAIL the personality could not be read\n");
    } else {
        if (syscall(SYS_personality, (unsigned long)was | CAP_ADDR_NO_RANDOMIZE) == -1) {
            printf("skip: the personality cannot be changed here\n");
        } else {
            expect(false, "personality ADDR_NO_RANDOMIZE", "ADDR_NO_RANDOMIZE");
            syscall(SYS_personality, (unsigned long)was);
            expect(true, "personality restored", NULL);
            syscall(SYS_personality, (unsigned long)was | CAP_READ_IMPLIES_EXEC);
            expect(false, "personality READ_IMPLIES_EXEC", "READ_IMPLIES_EXEC");
            syscall(SYS_personality, (unsigned long)was);
            expect(true, "personality restored again", NULL);
        }
    }
#endif

    if (failures) {
        fprintf(stderr, "%d of %d checks failed\n", failures, checks);
        return 1;
    }
    printf("%d checks\n", checks);
    return 0;
}
