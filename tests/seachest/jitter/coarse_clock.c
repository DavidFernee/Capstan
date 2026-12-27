/* Test-only shim for tests/seachest/jitter/check.py: replaces clock_gettime() in a C build
   of a Seachest test program (linked into it with -Wl,--wrap=clock_gettime: a Capstan program
   is static, and a program started by a dynamic loader, as LD_PRELOAD needs, refuses to run,
   runtime/capstan_platform.h) so the CPU-jitter source's
   calibration can be tested against timers this machine does not have. It is never part
   of Seachest or any Capstan runtime: no product build can reach it.

   SEACHEST_TEST_CLOCK_QUANTUM=<ns>  CLOCK_MONOTONIC rounded down to a multiple of <ns>
                                     (100 mimics a Hyper-V reference clock)
   SEACHEST_TEST_CLOCK_QUANTUM=0     a frozen clock (it never moves) */
#include <stdint.h>
#include <stdlib.h>
#include <time.h>

int __real_clock_gettime(clockid_t id, struct timespec *ts);

int __wrap_clock_gettime(clockid_t id, struct timespec *ts) {
    int r = __real_clock_gettime(id, ts);
    const char *q = getenv("SEACHEST_TEST_CLOCK_QUANTUM");
    if (r != 0 || id != CLOCK_MONOTONIC || !q) return r;
    int64_t unit = strtoll(q, 0, 10);
    if (unit <= 0) {
        ts->tv_sec = 1;
        ts->tv_nsec = 0;
        return 0;
    }
    int64_t t = (int64_t)ts->tv_sec * 1000000000 + ts->tv_nsec;
    t -= t % unit;
    ts->tv_sec = t / 1000000000;
    ts->tv_nsec = t % 1000000000;
    return 0;
}
