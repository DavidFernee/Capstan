/*
 * The program entry (CAP_PROGRAM_ENTRY, runtime/capstan_platform.h) in a program linked as every
 * Capstan program is (tools/capstan-cc), checked from inside:
 *   - its constructor runs before any other constructor: the one below, of default priority and
 *     defined before it, writes "constructor ran" first thing, so a program refused at start-up (run under
 *     `setarch -R` by tests/platform/aslr_dep.py) must not write it;
 *   - on Linux, the relocation data (PT_GNU_RELRO) is read-only once the program runs: an object
 *     there (a constant pointer, which -fPIE puts in .data.rel.ro) lies on a mapping that
 *     /proc/self/maps shows without 'w', and writing it would fault.
 * Prints "program entry ok" and exits 0, or names the failure and exits 1.
 */
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include "capstan_platform.h"

/* Defined before the program entry, so without its priority it would run first. */
__attribute__((constructor)) static void later(void) {
    static const char text[] = "constructor ran\n";
    (void)!write(1, text, sizeof text - 1);
}

CAP_PROGRAM_ENTRY

#if defined(__linux__)
static int target;
static int *const in_relro = &target;   /* a relocated constant: .data.rel.ro */

static int relro_read_only(void) {
    uintptr_t at = (uintptr_t)&in_relro;
    FILE *f = fopen("/proc/self/maps", "r");
    if (!f) return 0;
    char line[512];
    int found = 0, writable = 1;
    while (fgets(line, sizeof line, f)) {
        unsigned long lo, hi;
        char perms[8];
        if (sscanf(line, "%lx-%lx %7s", &lo, &hi, perms) == 3 && lo <= at && at < hi) {
            found = 1;
            writable = perms[1] == 'w';
        }
    }
    fclose(f);
    return found && !writable && in_relro == &target;
}
#endif

int main(void) {
#if defined(__linux__)
    if (!relro_read_only()) {
        fprintf(stderr, "FAIL the relocation data (.data.rel.ro) is writable after start-up\n");
        return 1;
    }
#endif
    printf("program entry ok\n");
    return 0;
}
