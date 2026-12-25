/* Test-only: the glibc entry points that GCC's gcov runtime (libgcov.a, built against glibc with
   _FORTIFY_SOURCE) calls, for the coverage builds of tests/coverage.py, which are linked static
   against musl as every Capstan program is (tests/coverage-cc, tools/capstan-cc): a program linked
   any other way refuses to run. Compiled without instrumentation and linked into the instrumented
   programs only; never part of the runtime or of any program that ships. Each checking variant
   checks as glibc's does, and stops the program if the check fails. */
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

void *__memcpy_chk(void *dst, const void *src, size_t n, size_t dstlen) {
    if (n > dstlen) abort();
    return memcpy(dst, src, n);
}

int __vsprintf_chk(char *s, int flag, size_t slen, const char *fmt, va_list ap) {
    (void)flag;
    int r = vsnprintf(s, slen, fmt, ap);
    if (r < 0 || (size_t)r >= slen) abort();
    return r;
}

int __sprintf_chk(char *s, int flag, size_t slen, const char *fmt, ...) {
    va_list ap;
    va_start(ap, fmt);
    int r = __vsprintf_chk(s, flag, slen, fmt, ap);
    va_end(ap);
    return r;
}

int __vfprintf_chk(FILE *f, int flag, const char *fmt, va_list ap) {
    (void)flag;
    return vfprintf(f, fmt, ap);
}

int __fprintf_chk(FILE *f, int flag, const char *fmt, ...) {
    va_list ap;
    va_start(ap, fmt);
    int r = vfprintf(f, fmt, ap);
    va_end(ap);
    return r;
}

long __isoc23_strtol(const char *s, char **end, int base) {
    return strtol(s, end, base);
}
