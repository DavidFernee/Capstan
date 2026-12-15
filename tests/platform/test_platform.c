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
 *   - every refusal names the reason.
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

int main(void) {
    expect(true, "the process as it started", NULL);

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
