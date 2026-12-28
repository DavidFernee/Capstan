/* The three things research/keel-live/capstan_rt.h asks of string.h, for a build with no C library. */
#ifndef BARE_STRING_H
#define BARE_STRING_H
#include <stddef.h>
#define memset __builtin_memset
#define memcpy __builtin_memcpy
#define memmove __builtin_memmove
static inline int bare_memcmp(const void *a, const void *b, size_t n) { const unsigned char *p = a, *q = b; for (; n; n--, p++, q++) if (*p != *q) return *p - *q; return 0; }
#define memcmp bare_memcmp
#endif
