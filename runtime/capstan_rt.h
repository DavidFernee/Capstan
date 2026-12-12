/*
 * Capstan runtime, v0.1
 *
 * Every program the Capstan compiler produces is C code that calls into this
 * header. The compiler's type checker rules out most weakness classes before a
 * program ever runs; the checks here catch the ones that can only be decided at
 * run time (an index computed from input, an overflowing sum), and stop the
 * program safely instead of letting it continue in a corrupted state.
 *
 * Each check names the CWE weakness it prevents.
 *
 * Memory model: values are allocated by the garbage collector in
 * capstan_gc.h and freed automatically. Programs never free memory
 * themselves, so use-after-free and double-free cannot occur.
 */
#ifndef CAPSTAN_RT_H
#define CAPSTAN_RT_H

#if defined(__linux__) && !defined(_GNU_SOURCE)
#define _GNU_SOURCE   /* pthread_getattr_np, used to find the stack bounds */
#endif

#include <stdint.h>
#include <stdbool.h>
#include <errno.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <setjmp.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <dirent.h>
#include <unistd.h>
#include <time.h>
#include <poll.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <netinet/in.h>
#if defined(__linux__)
#include <sys/syscall.h>
#include <sys/auxv.h>
/* openat2's stable 24-byte userspace ABI; avoid requiring recent kernel headers. */
struct cap_open_how { uint64_t flags; uint64_t mode; uint64_t resolve; };
#ifndef SYS_openat2
#if defined(__x86_64__)
#define SYS_openat2 437
#endif
#endif
#define CAP_RESOLVE_NO_XDEV       0x01
#define CAP_RESOLVE_NO_MAGICLINKS 0x02
#define CAP_RESOLVE_NO_SYMLINKS   0x04
#define CAP_RESOLVE_BENEATH       0x08
#endif
#include "capstan_gc.h"

/* ------------------------------------------------------------------ */
/* Locations and panics                                               */
/* ------------------------------------------------------------------ */

static const char **cap_files = NULL;   /* set by generated code */
static int cap_test_mode = 0;
static jmp_buf cap_test_jmp;
static int cap_argc = 0;
static char **cap_argv = NULL;

#define CAP_UNLIKELY(x) __builtin_expect(!!(x), 0)
#define CAP_LIKELY(x) __builtin_expect(!!(x), 1)
/* Slow paths split from an inline fast path (list push): kept out of line and out of the
   hot code. */
#define CAP_NOINLINE_COLD __attribute__((noinline, cold))
#define CAP_LOC_FILE(loc) ((int)((loc) / 1000000))
#define CAP_LOC_LINE(loc) ((long long)((loc) % 1000000))

__attribute__((noreturn, cold, noinline)) static void cap_panic(const char *what, const char *cwe, int64_t loc) {
    const char *file = cap_files ? cap_files[CAP_LOC_FILE(loc)] : "?";
    fprintf(stderr, "%s:%lld: runtime check failed: %s [%s prevented]\n",
            file, CAP_LOC_LINE(loc), what, cwe);
    if (cap_test_mode) longjmp(cap_test_jmp, 1);
    exit(101);
}

/* Memory that may contain pointers (structs, lists, maps, grants). */
__attribute__((noreturn, cold)) static void cap_unreachable(int64_t loc) {
    cap_panic("match reached an impossible value (internal error)", "CWE-617", loc);
}

static void *cap_alloc(size_t n) { return cap_gc_alloc(n, 0); }
/* Memory that never contains pointers (string bytes, boxed integers). */
static void *cap_alloc_atomic(size_t n) { return cap_gc_alloc(n, 1); }
/* Memory for secrets: pointer-free, and zeroed when collected. */
static void *cap_alloc_secret(size_t n) { return cap_gc_alloc(n, 2); }

/* assert(), assert_denied and assert_granted: a reachable assertion that fails (CWE-617, the
   identifier the compiler's warning for assert() outside a test cites). */
static void cap_assert(bool ok, int64_t loc) {
    if (!ok) cap_panic("assertion failed", "CWE-617", loc);
}

/* ------------------------------------------------------------------ */
/* Checked integer arithmetic (CWE-190, CWE-191, CWE-369)             */
/* ------------------------------------------------------------------ */

static inline int64_t cap_add(int64_t a, int64_t b, int64_t loc) {
    int64_t r;
    if (CAP_UNLIKELY(__builtin_add_overflow(a, b, &r))) cap_panic("integer overflow in +", "CWE-190", loc);
    return r;
}
static inline int64_t cap_sub(int64_t a, int64_t b, int64_t loc) {
    int64_t r;
    if (CAP_UNLIKELY(__builtin_sub_overflow(a, b, &r))) cap_panic("integer overflow in -", "CWE-191", loc);
    return r;
}
static inline int64_t cap_mul(int64_t a, int64_t b, int64_t loc) {
    int64_t r;
    if (CAP_UNLIKELY(__builtin_mul_overflow(a, b, &r))) cap_panic("integer overflow in *", "CWE-190", loc);
    return r;
}
static inline int64_t cap_div(int64_t a, int64_t b, int64_t loc) {
    if (b == 0) cap_panic("division by zero", "CWE-369", loc);
    if (a == INT64_MIN && b == -1) cap_panic("integer overflow in /", "CWE-190", loc);
    return a / b;
}
static inline int64_t cap_mod(int64_t a, int64_t b, int64_t loc) {
    if (b == 0) cap_panic("division by zero", "CWE-369", loc);
    if (a == INT64_MIN && b == -1) return 0;
    return a % b;
}
static inline int64_t cap_neg(int64_t a, int64_t loc) {
    if (a == INT64_MIN) cap_panic("integer overflow in unary -", "CWE-190", loc);
    return -a;
}

/* Bitwise shifts (CWE-1335): the count must be 0..63. << is checked like
   multiplication (no bit may be lost, CWE-190); >> keeps the sign, >>> fills with
   zeros. Written so that every case is defined behaviour in C. */
static inline int64_t cap_shift_count(int64_t n, int64_t loc) {
    if (CAP_UNLIKELY(n < 0 || n > 63)) cap_panic("shift count outside 0..63", "CWE-1335", loc);
    return n;
}
/* uint64_t to int64_t without relying on implementation-defined conversion. */
static inline int64_t cap_as_signed(uint64_t u) {
    return u <= (uint64_t)INT64_MAX ? (int64_t)u : -(int64_t)(~u) - 1;
}
static inline int64_t cap_shl(int64_t a, int64_t n, int64_t loc) {
    cap_shift_count(n, loc);
    int64_t r = cap_as_signed((uint64_t)a << n);
    int64_t back = r < 0 ? ~(int64_t)((uint64_t)~r >> n) : (int64_t)((uint64_t)r >> n);
    if (CAP_UNLIKELY(back != a)) cap_panic("integer overflow in <<", "CWE-190", loc);
    return r;
}
static inline int64_t cap_sar(int64_t a, int64_t n, int64_t loc) {
    cap_shift_count(n, loc);
    return a < 0 ? ~(int64_t)((uint64_t)~a >> n) : (int64_t)((uint64_t)a >> n);
}
static inline int64_t cap_shr(int64_t a, int64_t n, int64_t loc) {
    cap_shift_count(n, loc);
    return cap_as_signed((uint64_t)a >> n);
}
/* Explicit modular arithmetic, for hashing and cryptography. */
static inline int64_t cap_wrapping_add(int64_t a, int64_t b) { return cap_as_signed((uint64_t)a + (uint64_t)b); }
static inline int64_t cap_wrapping_sub(int64_t a, int64_t b) { return cap_as_signed((uint64_t)a - (uint64_t)b); }
static inline int64_t cap_wrapping_mul(int64_t a, int64_t b) { return cap_as_signed((uint64_t)a * (uint64_t)b); }
static inline int64_t cap_wrapping_shl(int64_t a, int64_t n, int64_t loc) {
    cap_shift_count(n, loc);
    return cap_as_signed((uint64_t)a << n);
}

/* Proved forms: used only where the compiler's range analysis has proved that the
   check cannot fail (compiler/ranges.cap), so the check is done at compile time
   instead of at run time. Same arguments, so evaluation is unchanged. */
static inline int64_t cap_add_proved(int64_t a, int64_t b, int64_t loc) { (void)loc; return a + b; }
static inline int64_t cap_sub_proved(int64_t a, int64_t b, int64_t loc) { (void)loc; return a - b; }
static inline int64_t cap_mul_proved(int64_t a, int64_t b, int64_t loc) { (void)loc; return a * b; }
static inline int64_t cap_div_proved(int64_t a, int64_t b, int64_t loc) { (void)loc; return a / b; }
static inline int64_t cap_mod_proved(int64_t a, int64_t b, int64_t loc) { (void)loc; return a % b; }
static inline int64_t cap_neg_proved(int64_t a, int64_t loc) { (void)loc; return -a; }
static inline int64_t cap_shl_proved(int64_t a, int64_t n, int64_t loc) { (void)loc; return cap_as_signed((uint64_t)a << n); }
static inline int64_t cap_sar_proved(int64_t a, int64_t n, int64_t loc) { (void)loc; return a < 0 ? ~(int64_t)((uint64_t)~a >> n) : (int64_t)((uint64_t)a >> n); }
static inline int64_t cap_shr_proved(int64_t a, int64_t n, int64_t loc) { (void)loc; return cap_as_signed((uint64_t)a >> n); }

/* Boxed int/bool: the form some runtime routines still return an optional in
   (cap_validate_int, cap_map_get_i); none is NULL. */
static int64_t *cap_box_int(int64_t v) {
    int64_t *p = (int64_t *)cap_alloc_atomic(sizeof(int64_t));
    *p = v;
    return p;
}

/* Optional int and bool (int?, bool?) are unboxed: a value and a presence flag, held in
   variables, fields, arguments and results like any scalar, with no allocation. `none`
   is has == false, and its value is always 0. A bool? keeps 0 or 1 in v. The only way to
   reach v is `if (let x = ...)`, which the compiler emits as a test of has. */
typedef struct CapOptI { int64_t v; bool has; } CapOptI;
#define CAP_OPT_NONE ((CapOptI){0, false})
static inline CapOptI cap_opt_some(int64_t v) { CapOptI o; o.v = v; o.has = true; return o; }
/* A boxed optional (NULL for none) read at once into the unboxed form. */
static inline CapOptI cap_opt_unbox(const int64_t *p) { return p ? cap_opt_some(*p) : CAP_OPT_NONE; }

/* ------------------------------------------------------------------ */
/* Strings: immutable, length-prefixed, always bounds-checked          */
/* ------------------------------------------------------------------ */

typedef struct CapStr { int64_t len; char data[]; } CapStr;

/* All string allocation sizes are checked before converting a signed length
   to size_t or multiplying for an escaping expansion. */
static size_t cap_rt_checked_string_bytes(int64_t len, size_t expansion,
                                          size_t extra, int64_t loc) {
    if (len < 0 || !expansion || extra > CAP_MAX_LEN ||
        sizeof(CapStr) > CAP_MAX_LEN - extra ||
        sizeof(CapStr) > SIZE_MAX - extra)
        cap_panic("invalid string allocation length", "CWE-682", loc);
    size_t available = CAP_MAX_LEN - sizeof(CapStr) - extra;
    size_t size_available = SIZE_MAX - sizeof(CapStr) - extra;
    if ((uint64_t)len > available / expansion ||
        (uint64_t)len > size_available / expansion)
        cap_panic("string allocation exceeds runtime limit", "CWE-789", loc);
    return sizeof(CapStr) + (size_t)len * expansion + extra;
}

static CapStr *cap_str_new(const char *s, int64_t n) {
    if (n > 0 && !s)
        cap_panic("null source for non-empty string", "CWE-476", 0);
    CapStr *r = (CapStr *)cap_alloc_atomic(cap_rt_checked_string_bytes(n, 1, 1, 0));
    r->len = n;
    if (n > 0) memcpy(r->data, s, (size_t)n);
    r->data[n] = 0;
    return r;
}

/* String literals are allocated once per site, outside the collected heap. */
static CapStr *cap_str_perm(const char *s, int64_t n) {
    if (n > 0 && !s)
        cap_panic("null source for non-empty permanent string", "CWE-476", 0);
    CapStr *r = (CapStr *)malloc(cap_rt_checked_string_bytes(n, 1, 1, 0));
    if (!r) cap_gc_oom();
    r->len = n;
    if (n > 0) memcpy(r->data, s, (size_t)n);
    r->data[n] = 0;
    return r;
}
#define CAP_LIT(s, n) ({ static CapStr *_cap_lit = NULL; \
    if (!_cap_lit) { _cap_lit = cap_str_perm((s), (n)); } _cap_lit; })

static CapStr *cap_str_concat(CapStr *a, CapStr *b, int64_t loc) {
    if (!a || !b || a->len < 0 || b->len < 0)
        cap_panic("invalid string operand", "CWE-682", loc);
    int64_t n = cap_add(a->len, b->len, loc);
    CapStr *r = (CapStr *)cap_alloc_atomic(cap_rt_checked_string_bytes(n, 1, 1, loc));
    r->len = n;
    memcpy(r->data, a->data, (size_t)a->len);
    memcpy(r->data + a->len, b->data, (size_t)b->len);
    r->data[n] = 0;
    return r;
}

static bool cap_str_eq(CapStr *a, CapStr *b) {
    return a->len == b->len && memcmp(a->data, b->data, (size_t)a->len) == 0;
}

static inline int64_t cap_str_at(CapStr *s, int64_t i, int64_t loc) {
    if (CAP_UNLIKELY((uint64_t)i >= (uint64_t)s->len)) cap_panic("string index out of bounds", "CWE-125", loc);
    return (int64_t)(unsigned char)s->data[i];
}
static inline int64_t cap_str_at_proved(CapStr *s, int64_t i, int64_t loc) { (void)loc; return (int64_t)(unsigned char)s->data[i]; }

static CapStr *cap_str_slice(CapStr *s, int64_t a, int64_t b, int64_t loc) {
    if (a < 0 || b < a || b > s->len) cap_panic("string slice out of bounds", "CWE-125", loc);
    return cap_str_new(s->data + a, b - a);
}

/* Decimal text of v, written right to left: no printf machinery (part of T4's aim of
   leaving libc's formatting functions out of the trusted base). The magnitude is taken
   in unsigned arithmetic, so INT64_MIN needs no special case. */
static CapStr *cap_int_to_str(int64_t v) {
    char buf[24];
    int i = (int)sizeof buf;
    uint64_t u = v < 0 ? (uint64_t)0 - (uint64_t)v : (uint64_t)v;
    do {
        buf[--i] = (char)('0' + (int)(u % 10));
        u /= 10;
    } while (u != 0);
    if (v < 0) buf[--i] = '-';
    return cap_str_new(buf + i, (int64_t)sizeof buf - i);
}

/* `a + int_to_str(v)` in one allocation: the C backend emits this for that exact shape, so
   the decimal text is never a separate string (bench/strings.cap's key building). Same
   checks and result as cap_str_concat(a, cap_int_to_str(v), loc). */
static CapStr *cap_str_concat_int(CapStr *a, int64_t v, int64_t loc) {
    if (!a || a->len < 0) cap_panic("invalid string operand", "CWE-682", loc);
    char buf[24];
    int i = (int)sizeof buf;
    uint64_t u = v < 0 ? (uint64_t)0 - (uint64_t)v : (uint64_t)v;
    do {
        buf[--i] = (char)('0' + (int)(u % 10));
        u /= 10;
    } while (u != 0);
    if (v < 0) buf[--i] = '-';
    int64_t m = (int64_t)sizeof buf - i;
    int64_t n = cap_add(a->len, m, loc);
    CapStr *r = (CapStr *)cap_alloc_atomic(cap_rt_checked_string_bytes(n, 1, 1, loc));
    r->len = n;
    memcpy(r->data, a->data, (size_t)a->len);
    memcpy(r->data + a->len, buf + i, (size_t)m);
    r->data[n] = 0;
    return r;
}

static CapStr *cap_char_str(int64_t c, int64_t loc) {
    if (c < 0 || c > 255) cap_panic("char_str value outside 0..255", "CWE-704", loc);
    char ch = (char)c;
    return cap_str_new(&ch, 1);
}

/* ------------------------------------------------------------------ */
/* Lists: growable, bounds-checked                                     */
/* ------------------------------------------------------------------ */

/* Checked container/buffer sizing. The collector caps individual managed
   allocations at CAP_MAX_LEN; include the object header when sizing payloads. */
static size_t cap_rt_max_count(size_t element_size, size_t overhead, int64_t loc) {
    if (!element_size || overhead > CAP_MAX_LEN)
        cap_panic("invalid allocation element size", "CWE-190", loc);
    size_t max_bytes = CAP_MAX_LEN - overhead;
    size_t count = max_bytes / element_size;
    return count > (size_t)INT64_MAX ? (size_t)INT64_MAX : count;
}

static int64_t cap_rt_growth_capacity(int64_t current, int64_t required,
                                      int64_t initial, size_t element_size,
                                      size_t overhead, int64_t loc) {
    size_t max_count = cap_rt_max_count(element_size, overhead, loc);
    if (current < 0 || required < 0 || initial <= 0 ||
        (uint64_t)current > max_count || (uint64_t)required > max_count)
        cap_panic("container capacity exceeds allocation limit", "CWE-789", loc);
    size_t cap = current ? (size_t)current : (size_t)initial;
    if (cap > max_count)
        cap_panic("initial container capacity exceeds allocation limit", "CWE-789", loc);
    while (cap < (size_t)required) {
        if (cap > max_count / 2) cap = max_count;
        else cap *= 2;
        if (cap == 0)
            cap_panic("container capacity growth overflow", "CWE-190", loc);
    }
    return (int64_t)cap;
}

static size_t cap_rt_checked_bytes(size_t count, size_t element_size,
                                   size_t overhead, int64_t loc) {
    if (!element_size || overhead > CAP_MAX_LEN ||
        count > (CAP_MAX_LEN - overhead) / element_size ||
        count > (SIZE_MAX - overhead) / element_size)
        cap_panic("allocation size exceeds runtime limit", "CWE-789", loc);
    return overhead + count * element_size;
}

typedef union CapVal { int64_t i; void *p; } CapVal;
static inline CapVal cap_vi(int64_t i) { CapVal v; v.i = i; return v; }
static inline CapVal cap_vp(void *p) { CapVal v; v.p = p; return v; }

typedef struct CapList { int64_t len, cap; CapVal *items; } CapList;

static CapList *cap_list_new(void) {
    return (CapList *)cap_alloc(sizeof(CapList));
}

/* Append; `plain` (a constant at every call) says the list is a List<int>, whose storage
   is pointer-free.
   The fast path stores when the list is present, 0 <= len < cap and the storage is present,
   which is exactly what the store needs (len < cap with len >= 0 implies cap > 0, and the
   storage holds cap elements). Anything else, the full check and growth included, is the
   slow path, out of line: it checks every invariant the push checked before, so a corrupt
   header still stops the program rather than being written through
   (docs/architecture/RUNTIME-PERFORMANCE-V04.md, section 4). */
static CAP_NOINLINE_COLD void cap_list_append_slow(CapList *l, CapVal v, int plain) {
    if (CAP_UNLIKELY(!l || l->len < 0 || l->cap < 0 || l->len > l->cap ||
                     (l->cap > 0 && !l->items)))
        cap_panic("invalid list length/capacity", "CWE-682", 0);
    if (l->len == l->cap) {
        if (l->len == INT64_MAX)
            cap_panic("list length exceeds allocation limit", "CWE-789", 0);
        int64_t nc = cap_rt_growth_capacity(l->cap, l->len + 1, 8, sizeof(CapVal), 0, 0);
        size_t bytes = cap_rt_checked_bytes((size_t)nc, sizeof(CapVal), 0, 0);
        CapVal *ni = (CapVal *)(plain ? cap_alloc_atomic(bytes) : cap_alloc(bytes));
        if (l->len) {
            size_t used = cap_rt_checked_bytes((size_t)l->len, sizeof(CapVal), 0, 0);
            memcpy(ni, l->items, used);
            /* The old storage is garbage now; clear it at once rather than at the next
               collection, so a list holding a key leaves no stale copy behind. */
            cap_gc_clear(l->items, used);
        }
        l->items = ni;
        l->cap = nc;
        cap_gc_wb(l);
    }
    l->items[l->len++] = v;
    cap_gc_wb(l->items);
}

static inline void cap_list_append(CapList *l, CapVal v, int plain) {
    if (CAP_LIKELY(l && l->len >= 0 && l->len < l->cap && l->items)) {
        l->items[l->len++] = v;
        cap_gc_wb(l->items);
        return;
    }
    cap_list_append_slow(l, v, plain);
}

static inline void cap_list_push(CapList *l, CapVal v) { cap_list_append(l, v, 0); }

/* Packed List<int>: the elements are the same unboxed, contiguous int64 words as in any
   list (CapVal), and the storage is allocated pointer-free, so the collector never scans
   it, like the native runtime's integer arrays (compiler/native.cap, "Lists"). The
   compiler uses these for every List<int> (generic code is monomorphised first, so an
   instance at int uses them too); every other operation, and every check, is the one all
   lists share. Storage from cap_list_push is scanned, which is always safe, so a runtime
   routine that builds a List<int> some other way is merely slower. */
static inline void cap_ilist_push(CapList *l, int64_t v) { cap_list_append(l, cap_vi(v), 1); }

/* new List<T>(n, v): a list of n elements, each v, allocated at its final size (the
   collector's storage comes zeroed, so a zero v needs no stores). A negative n, or one
   above CAP_LIST_FILL_MAX, stops the program with CWE-789 before anything is allocated; a
   size within it that the heap cannot hold stops with CWE-400, as any allocation does.
   `plain`: a List<int>, whose storage is pointer-free (as cap_ilist_push makes it). */
/* The limit on n in new List<T>(n, v), for every element type: 2^44, the native runtime's
   limit on one list (lib/native/rt.cap, rt_list_new_filled) and stage 0's, so that the
   three stop alike (tests/runtime/list_filled_limit_*.cap). */
#define CAP_LIST_FILL_MAX ((int64_t)1 << 44)
static CapList *cap_list_new_filled_k(int64_t n, CapVal v, int plain, int64_t loc) {
    if (CAP_UNLIKELY(n < 0 || n > CAP_LIST_FILL_MAX))
        cap_panic("list size in new List<T>(n, v) is negative or exceeds the limit on one list", "CWE-789", loc);
    CapList *l = cap_list_new();
    if (n > 0) {
        size_t bytes = cap_rt_checked_bytes((size_t)n, sizeof(CapVal), 0, loc);
        CapVal *items = (CapVal *)(plain ? cap_alloc_atomic(bytes) : cap_alloc(bytes));
        if (v.i != 0) for (int64_t i = 0; i < n; i++) items[i] = v;
        l->items = items;
        cap_gc_wb(l);       /* the storage's allocation may have collected and made l old */
        l->cap = n;
        l->len = n;
    }
    return l;
}
static CapList *cap_list_new_filled(int64_t n, CapVal v, int64_t loc) { return cap_list_new_filled_k(n, v, 0, loc); }
static CapList *cap_ilist_new_filled(int64_t n, int64_t v, int64_t loc) { return cap_list_new_filled_k(n, cap_vi(v), 1, loc); }

static inline CapVal cap_list_get(CapList *l, int64_t i, int64_t loc) {
    if (CAP_UNLIKELY((uint64_t)i >= (uint64_t)l->len)) cap_panic("list index out of bounds", "CWE-125", loc);
    return l->items[i];
}

static inline void cap_list_set(CapList *l, int64_t i, CapVal v, int64_t loc) {
    if (CAP_UNLIKELY((uint64_t)i >= (uint64_t)l->len)) cap_panic("list index out of bounds", "CWE-787", loc);
    l->items[i] = v;
    cap_gc_wb(l->items);
}
static inline CapVal cap_list_get_proved(CapList *l, int64_t i, int64_t loc) { (void)loc; return l->items[i]; }
static inline void cap_list_set_proved(CapList *l, int64_t i, CapVal v, int64_t loc) { (void)loc; l->items[i] = v; cap_gc_wb(l->items); }

static void *cap_list_pop_p(CapList *l) {
    if (l->len == 0) return NULL;
    int64_t last = --l->len;
    void *value = l->items[last].p;
    l->items[last] = cap_vp(NULL);
    return value;
}

static int64_t *cap_list_pop_i(CapList *l) {
    if (l->len == 0) return NULL;
    int64_t last = --l->len;
    int64_t value = l->items[last].i;
    l->items[last] = cap_vi(0);
    return cap_box_int(value);
}

/* xs.pop() on a List<int>: the element, unboxed; the slot is cleared as in cap_list_pop_i. */
static CapOptI cap_list_pop_oi(CapList *l) {
    if (l->len == 0) return CAP_OPT_NONE;
    int64_t last = --l->len;
    int64_t value = l->items[last].i;
    l->items[last] = cap_vi(0);
    return cap_opt_some(value);
}

/* Unboxed form for `if (let v = xs.pop())`, read immediately (see cap_map_peek_i). */
static int64_t *cap_list_pop_peek_i(CapList *l) {
    if (l->len == 0) return NULL;
    return &l->items[--l->len].i;
}

static void cap_list_clear(CapList *l) {
    if (l->len > 0) memset(l->items, 0, (size_t)l->len * sizeof(CapVal));
    l->len = 0;
}

static CapVal cap_list_remove(CapList *l, int64_t i, int64_t loc) {
    if (CAP_UNLIKELY((uint64_t)i >= (uint64_t)l->len)) cap_panic("list index out of bounds", "CWE-125", loc);
    CapVal v = l->items[i];
    memmove(l->items + i, l->items + i + 1, sizeof(CapVal) * (size_t)(l->len - i - 1));
    l->len--;
    l->items[l->len] = cap_vp(NULL);
    cap_gc_wb(l->items);
    return v;
}

static inline void cap_list_insert_at(CapList *l, int64_t i, CapVal v, int64_t loc, int plain) {
    if (CAP_UNLIKELY((uint64_t)i > (uint64_t)l->len)) cap_panic("list insert position out of bounds", "CWE-787", loc);
    cap_list_append(l, v, plain);
    memmove(l->items + i + 1, l->items + i, sizeof(CapVal) * (size_t)(l->len - 1 - i));
    l->items[i] = v;
    cap_gc_wb(l->items);
}
static void cap_list_insert(CapList *l, int64_t i, CapVal v, int64_t loc) { cap_list_insert_at(l, i, v, loc, 0); }
static void cap_ilist_insert(CapList *l, int64_t i, int64_t v, int64_t loc) { cap_list_insert_at(l, i, cap_vi(v), loc, 1); }

/* Stable merge sort, so equal elements keep their order on every platform. */
static int cap_cmp_i(CapVal a, CapVal b) { return a.i < b.i ? -1 : a.i > b.i; }
static int cap_cmp_s(CapVal a, CapVal b) {
    CapStr *x = (CapStr *)a.p, *y = (CapStr *)b.p;
    int64_t n = x->len < y->len ? x->len : y->len;
    int c = memcmp(x->data, y->data, (size_t)n);
    if (c) return c;
    return x->len < y->len ? -1 : x->len > y->len;
}

static void cap_merge_sort(CapVal *a, CapVal *tmp, int64_t n, int (*cmp)(CapVal, CapVal)) {
    if (n < 2) return;
    int64_t h = n / 2;
    cap_merge_sort(a, tmp, h, cmp);
    cap_merge_sort(a + h, tmp, n - h, cmp);
    int64_t i = 0, j = h, k = 0;
    while (i < h && j < n) tmp[k++] = cmp(a[j], a[i]) < 0 ? a[j++] : a[i++];
    while (i < h) tmp[k++] = a[i++];
    while (j < n) tmp[k++] = a[j++];
    memcpy(a, tmp, sizeof(CapVal) * (size_t)n);
}

static void cap_list_sort_i(CapList *l) {
    CapVal *tmp = (CapVal *)cap_alloc_atomic(sizeof(CapVal) * (size_t)(l->len ? l->len : 1));
    cap_merge_sort(l->items, tmp, l->len, cap_cmp_i);
    cap_gc_wb(l->items);
}

static void cap_list_sort_s(CapList *l) {
    CapVal *tmp = (CapVal *)cap_alloc(sizeof(CapVal) * (size_t)(l->len ? l->len : 1));
    cap_merge_sort(l->items, tmp, l->len, cap_cmp_s);
    cap_gc_wb(l->items);
}

/* Packed List<bool>: one byte per element instead of eight. */
/* Elements are stored as bool, not uint8_t: a store through a character type may
   alias anything, which forced the C compiler to reload len and items after every
   write in a loop; bool stores cannot alias the int64_t fields. */
typedef struct CapBList { int64_t len, cap; bool *items; } CapBList;

static CapBList *cap_blist_new(void) { return (CapBList *)cap_alloc(sizeof(CapBList)); }

/* As cap_list_push: four tests on the fast path, the full check with growth out of line. */
static CAP_NOINLINE_COLD void cap_blist_push_slow(CapBList *l, bool v) {
    if (CAP_UNLIKELY(!l || l->len < 0 || l->cap < 0 || l->len > l->cap ||
                     (l->cap > 0 && !l->items)))
        cap_panic("invalid boolean-list length/capacity", "CWE-682", 0);
    if (l->len == l->cap) {
        if (l->len == INT64_MAX)
            cap_panic("boolean-list length exceeds allocation limit", "CWE-789", 0);
        int64_t nc = cap_rt_growth_capacity(l->cap, l->len + 1, 16, sizeof(bool), 0, 0);
        size_t bytes = cap_rt_checked_bytes((size_t)nc, sizeof(bool), 0, 0);
        bool *ni = (bool *)cap_alloc_atomic(bytes);
        if (l->len) memcpy(ni, l->items, cap_rt_checked_bytes((size_t)l->len, sizeof(bool), 0, 0));
        l->items = ni;
        l->cap = nc;
        cap_gc_wb(l);                /* the items are pointer-free and need none */
    }
    l->items[l->len++] = v;
}

static inline void cap_blist_push(CapBList *l, bool v) {
    if (CAP_LIKELY(l && l->len >= 0 && l->len < l->cap && l->items)) {
        l->items[l->len++] = v;
        return;
    }
    cap_blist_push_slow(l, v);
}

/* new List<bool>(n, v), as cap_list_new_filled. */
static CapBList *cap_blist_new_filled(int64_t n, bool v, int64_t loc) {
    if (CAP_UNLIKELY(n < 0 || n > CAP_LIST_FILL_MAX))
        cap_panic("list size in new List<T>(n, v) is negative or exceeds the limit on one list", "CWE-789", loc);
    CapBList *l = cap_blist_new();
    if (n > 0) {
        bool *items = (bool *)cap_alloc_atomic(cap_rt_checked_bytes((size_t)n, sizeof(bool), 0, loc));
        if (v) memset(items, 1, (size_t)n);
        l->items = items;
        cap_gc_wb(l);       /* the storage's allocation may have collected and made l old */
        l->cap = n;
        l->len = n;
    }
    return l;
}

static inline bool cap_blist_get(CapBList *l, int64_t i, int64_t loc) {
    if (CAP_UNLIKELY((uint64_t)i >= (uint64_t)l->len)) cap_panic("list index out of bounds", "CWE-125", loc);
    return l->items[i];
}

static inline void cap_blist_set(CapBList *l, int64_t i, bool v, int64_t loc) {
    if (CAP_UNLIKELY((uint64_t)i >= (uint64_t)l->len)) cap_panic("list index out of bounds", "CWE-787", loc);
    l->items[i] = v;
}
static inline bool cap_blist_get_proved(CapBList *l, int64_t i, int64_t loc) { (void)loc; return l->items[i]; }
static inline void cap_blist_set_proved(CapBList *l, int64_t i, bool v, int64_t loc) { (void)loc; l->items[i] = v; }

static int64_t *cap_blist_pop(CapBList *l) {
    if (l->len == 0) return NULL;
    return cap_box_int(l->items[--l->len]);
}

static CapOptI cap_blist_pop_o(CapBList *l) {
    if (l->len == 0) return CAP_OPT_NONE;
    return cap_opt_some(l->items[--l->len]);
}

static void cap_blist_clear(CapBList *l) { l->len = 0; }

static bool cap_blist_remove(CapBList *l, int64_t i, int64_t loc) {
    if (CAP_UNLIKELY((uint64_t)i >= (uint64_t)l->len)) cap_panic("list index out of bounds", "CWE-125", loc);
    bool v = l->items[i];
    memmove(l->items + i, l->items + i + 1, (size_t)(l->len - i - 1) * sizeof(bool));
    l->len--;
    return v;
}

static void cap_blist_insert(CapBList *l, int64_t i, bool v, int64_t loc) {
    if (CAP_UNLIKELY((uint64_t)i > (uint64_t)l->len)) cap_panic("list insert position out of bounds", "CWE-787", loc);
    cap_blist_push(l, v);
    memmove(l->items + i + 1, l->items + i, (size_t)(l->len - 1 - i) * sizeof(bool));
    l->items[i] = v;
}

static CapStr *cap_join(CapList *parts, CapStr *sep, int64_t loc) {
    if (!parts || !sep || parts->len < 0 || parts->cap < 0 ||
        parts->len > parts->cap || sep->len < 0 ||
        (parts->cap > 0 && !parts->items))
        cap_panic("invalid string join operands", "CWE-682", loc);
    int64_t total = 0;
    for (int64_t i = 0; i < parts->len; i++) {
        CapStr *part = (CapStr *)parts->items[i].p;
        if (!part || part->len < 0)
            cap_panic("invalid string in join parts", "CWE-682", loc);
        total = cap_add(total, part->len, loc);
        if (i > 0) total = cap_add(total, sep->len, loc);
    }
    CapStr *r = (CapStr *)cap_alloc_atomic(cap_rt_checked_string_bytes(total, 1, 1, loc));
    r->len = total;
    char *w = r->data;
    for (int64_t i = 0; i < parts->len; i++) {
        if (i > 0) { memcpy(w, sep->data, (size_t)sep->len); w += sep->len; }
        CapStr *p = (CapStr *)parts->items[i].p;
        memcpy(w, p->data, (size_t)p->len);
        w += p->len;
    }
    *w = 0;
    return r;
}

/* ------------------------------------------------------------------ */
/* Maps: string keys, insertion-ordered (deterministic iteration)      */
/* ------------------------------------------------------------------ */

/* Entries are kept in insertion order: entry i is keys[i], vals[i], hashes[i], for
   i < used. Removing a key takes constant time: the entry is left where it is as a dead
   entry (its key NULL) and its index slot becomes -1, so that probes for other keys pass
   over it. When half the entries are dead, the live ones are moved down in order and the
   index is rebuilt (cap_map_compact), which costs no more than the removals that led to
   it. Removal was linear in the size of the map (a memmove and a full rehash), so
   emptying a map key by key, as a session table does, was quadratic (CWE-407). Each key's
   hash is computed once and kept: growing or rebuilding the index hashes nothing, and a
   probe compares hashes before it compares strings. keys() lists the live entries, so
   insertion order is exactly as before. */
typedef struct CapMap {
    int64_t len, cap;   /* live entries; capacity of the entry arrays */
    CapStr **keys;
    CapVal *vals;
    int64_t *index;     /* open addressing: slot -> position+1, 0 = empty, -1 = removed */
    int64_t index_cap;
    int64_t used;       /* entries in use, live and dead: len <= used <= cap */
    uint64_t *hashes;   /* SipHash of each entry's key */
    uint64_t version;   /* changed by every insertion, removal, compaction and re-indexing
                           (anything that moves an entry or an index slot); a value update
                           leaves it. A probe (CapMapProbe) is reused only while it holds. */
} CapMap;

/* One lookup's result, kept by the generated code for `if (let c = m.get(k))` so that a
   later m.set(k, v) in either branch needs no second hash or probe (section 2 of
   docs/architecture/RUNTIME-PERFORMANCE-V04.md). cap_map_set_probe uses it only if it
   is for the same map object and the same key object and the map's version has not
   changed since; otherwise it is an ordinary cap_map_set. */
typedef struct CapMapProbe {
    CapMap *map;
    CapStr *key;
    uint64_t version;
    uint64_t hash;
    int64_t pos;        /* the entry, or -1 */
    int64_t slot;       /* if pos < 0: the empty index slot the probe ended at, or -1 */
} CapMapProbe;

/* Map keys are hashed with SipHash-1-3 under a random key chosen once per process
   (as Rust and Python do), so an attacker who chooses the keys cannot make them
   collide and turn every lookup into a scan of the table (hash flooding, CWE-407).
   cap_siphash is the generic SipHash-c-d; tests check it against the published
   SipHash-2-4 vectors and an independent implementation. */
/* Defined below with the runtime's volatile byte-store implementation. */
static void cap_wipe(void *p, size_t n);

#ifdef CAP_SIPHASH_TEST_HOOK
static void (*cap_siphash_test_wipe_hook)(const void *, size_t) = NULL;
#endif
#define CAP_ROTL64(x, b) (uint64_t)(((x) << (b)) | ((x) >> (64 - (b))))
#define CAP_SIPROUND do { \
    v0 += v1; v1 = CAP_ROTL64(v1, 13); v1 ^= v0; v0 = CAP_ROTL64(v0, 32); \
    v2 += v3; v3 = CAP_ROTL64(v3, 16); v3 ^= v2; \
    v0 += v3; v3 = CAP_ROTL64(v3, 21); v3 ^= v0; \
    v2 += v1; v1 = CAP_ROTL64(v1, 17); v1 ^= v2; v2 = CAP_ROTL64(v2, 32); } while (0)

/* Clearing the key-derived state (David's decision of 10 December 2026, recorded in
   docs/architecture/RUNTIME-PERFORMANCE-V04.md, section 1). The state words v0..v3 and the key words are
   key-derived even though the final hash is public. Until then each of the six was
   wiped by cap_wipe on its own; taking their addresses kept the whole state in memory
   for every round (a third of the strings benchmark) and still left copies in
   registers, which tests/unit/test_runtime.c (test_siphash_residue) found at every
   optimisation level. Now the hash runs in cap_siphash_core, which takes no address
   and so keeps the state in registers, and cap_siphash_clear runs straight after it
   at the same stack depth: it zeroes the registers a callee may leave values in, then
   overwrites a stack area (CAP_SIPHASH_SCRUB bytes) twice as large as the core's
   largest measured frame (128 bytes, GCC 13 with ASan; 8 to 48 bytes otherwise, GCC
   13 and Clang 18 at -O0 to -O3).
   cap_siphash is a macro rather than a function so that no frame between the caller
   and the two holds a copy of the key: an inline function's parameters are stack
   slots at -O0. Both are noinline so that the clearing frame lies over the hashing
   one; the asm with a memory clobber keeps the stores from being removed, and the
   clearing function is not instrumented by ASan, whose redzones would leave bytes of
   its frame unwritten. The residue test fails if any key or state word is found
   afterwards on the stack or in the registers. */
#define CAP_SIPHASH_SCRUB 256
#if defined(__clang__)
#define CAP_SIPHASH_NOINLINE __attribute__((noinline))
#else
#define CAP_SIPHASH_NOINLINE __attribute__((noinline, noclone))
#endif
#if defined(__has_feature)
#if __has_feature(address_sanitizer)
#define CAP_SIPHASH_ASAN 1
#endif
#endif
#if defined(__SANITIZE_ADDRESS__) || defined(CAP_SIPHASH_ASAN)
#define CAP_SIPHASH_NO_ASAN __attribute__((no_sanitize_address))
#else
#define CAP_SIPHASH_NO_ASAN
#endif

static CAP_SIPHASH_NOINLINE uint64_t cap_siphash_core(const unsigned char *in, size_t len, uint64_t k0, uint64_t k1, int c, int d) {
    uint64_t v0 = 0x736f6d6570736575ULL ^ k0, v1 = 0x646f72616e646f6dULL ^ k1;
    uint64_t v2 = 0x6c7967656e657261ULL ^ k0, v3 = 0x7465646279746573ULL ^ k1;
    size_t full = len - len % 8;
    for (size_t i = 0; i < full; i += 8) {
        uint64_t m = 0;
        for (int j = 7; j >= 0; j--) m = (m << 8) | in[i + (size_t)j];
        v3 ^= m;
        for (int r = 0; r < c; r++) CAP_SIPROUND;
        v0 ^= m;
    }
    uint64_t b = (uint64_t)len << 56;
    for (size_t j = 0; j < len % 8; j++) b |= (uint64_t)in[full + j] << (8 * j);
    v3 ^= b;
    for (int r = 0; r < c; r++) CAP_SIPROUND;
    v0 ^= b;
    v2 ^= 0xff;
    for (int r = 0; r < d; r++) CAP_SIPROUND;
    return v0 ^ v1 ^ v2 ^ v3;
}

/* Returns h unchanged, after clearing the stack below the caller to CAP_SIPHASH_SCRUB
   bytes and the caller-saved registers. Callee-saved registers need nothing: the core
   restores the caller's values into them before it returns. */
static CAP_SIPHASH_NOINLINE CAP_SIPHASH_NO_ASAN uint64_t cap_siphash_clear(uint64_t h) {
    /* The registers are cleared before anything is called: a first call through the
       PLT goes to the dynamic linker's resolver, which saves the whole register file
       on the stack (the residue test found state words there, 1,200 bytes below the
       caller, under ASan, until this came first). The area is then written from the
       zeroed vector register in the same asm, which the compiler can neither remove
       nor reorder; elsewhere a memset that the empty asm's memory clobber keeps. */
    uint64_t area[CAP_SIPHASH_SCRUB / 8];
#if defined(__x86_64__)
    /* h is the only value carried; every other caller-saved register is cleared. */
    __asm__ __volatile__(
        "xorl %%eax, %%eax\n\txorl %%ecx, %%ecx\n\txorl %%edx, %%edx\n\txorl %%esi, %%esi\n\txorl %%edi, %%edi\n\t"
        "xorl %%r8d, %%r8d\n\txorl %%r9d, %%r9d\n\txorl %%r10d, %%r10d\n\txorl %%r11d, %%r11d\n\t"
        "pxor %%xmm0, %%xmm0\n\tpxor %%xmm1, %%xmm1\n\tpxor %%xmm2, %%xmm2\n\tpxor %%xmm3, %%xmm3\n\t"
        "pxor %%xmm4, %%xmm4\n\tpxor %%xmm5, %%xmm5\n\tpxor %%xmm6, %%xmm6\n\tpxor %%xmm7, %%xmm7\n\t"
        "pxor %%xmm8, %%xmm8\n\tpxor %%xmm9, %%xmm9\n\tpxor %%xmm10, %%xmm10\n\tpxor %%xmm11, %%xmm11\n\t"
        "pxor %%xmm12, %%xmm12\n\tpxor %%xmm13, %%xmm13\n\tpxor %%xmm14, %%xmm14\n\tpxor %%xmm15, %%xmm15\n\t"
        "movups %%xmm0, 0(%0)\n\t" "movups %%xmm0, 16(%0)\n\t" "movups %%xmm0, 32(%0)\n\t" "movups %%xmm0, 48(%0)\n\t"
        "movups %%xmm0, 64(%0)\n\t" "movups %%xmm0, 80(%0)\n\t" "movups %%xmm0, 96(%0)\n\t" "movups %%xmm0, 112(%0)\n\t"
        "movups %%xmm0, 128(%0)\n\t" "movups %%xmm0, 144(%0)\n\t" "movups %%xmm0, 160(%0)\n\t" "movups %%xmm0, 176(%0)\n\t"
        "movups %%xmm0, 192(%0)\n\t" "movups %%xmm0, 208(%0)\n\t" "movups %%xmm0, 224(%0)\n\t" "movups %%xmm0, 240(%0)\n\t"
        : : "r"(area) : "rax", "rcx", "rdx", "rsi", "rdi", "r8", "r9", "r10", "r11",
              "xmm0", "xmm1", "xmm2", "xmm3", "xmm4", "xmm5", "xmm6", "xmm7",
              "xmm8", "xmm9", "xmm10", "xmm11", "xmm12", "xmm13", "xmm14", "xmm15", "memory");
#elif defined(__aarch64__)
    /* x0..x17 and all the vector registers are cleared: v8..v15 are callee-saved only
       in their low halves, so the compiler saves and restores those around this and
       the high halves are cleared. x18 is the platform register. */
    __asm__ __volatile__(
        "mov x0, xzr\n\tmov x1, xzr\n\tmov x2, xzr\n\tmov x3, xzr\n\tmov x4, xzr\n\tmov x5, xzr\n\tmov x6, xzr\n\t"
        "mov x7, xzr\n\tmov x8, xzr\n\tmov x9, xzr\n\tmov x10, xzr\n\tmov x11, xzr\n\tmov x12, xzr\n\t"
        "mov x13, xzr\n\tmov x14, xzr\n\tmov x15, xzr\n\tmov x16, xzr\n\tmov x17, xzr\n\t"
        "movi v0.2d, #0\n\tmovi v1.2d, #0\n\tmovi v2.2d, #0\n\tmovi v3.2d, #0\n\t"
        "movi v4.2d, #0\n\tmovi v5.2d, #0\n\tmovi v6.2d, #0\n\tmovi v7.2d, #0\n\t"
        "movi v8.2d, #0\n\tmovi v9.2d, #0\n\tmovi v10.2d, #0\n\tmovi v11.2d, #0\n\t"
        "movi v12.2d, #0\n\tmovi v13.2d, #0\n\tmovi v14.2d, #0\n\tmovi v15.2d, #0\n\t"
        "movi v16.2d, #0\n\tmovi v17.2d, #0\n\tmovi v18.2d, #0\n\tmovi v19.2d, #0\n\t"
        "movi v20.2d, #0\n\tmovi v21.2d, #0\n\tmovi v22.2d, #0\n\tmovi v23.2d, #0\n\t"
        "movi v24.2d, #0\n\tmovi v25.2d, #0\n\tmovi v26.2d, #0\n\tmovi v27.2d, #0\n\t"
        "movi v28.2d, #0\n\tmovi v29.2d, #0\n\tmovi v30.2d, #0\n\tmovi v31.2d, #0\n\t"
        "stp q0, q0, [%0, #0]\n\t" "stp q0, q0, [%0, #32]\n\t" "stp q0, q0, [%0, #64]\n\t" "stp q0, q0, [%0, #96]\n\t"
        "stp q0, q0, [%0, #128]\n\t" "stp q0, q0, [%0, #160]\n\t" "stp q0, q0, [%0, #192]\n\t" "stp q0, q0, [%0, #224]\n\t"
        : : "r"(area) : "x0", "x1", "x2", "x3", "x4", "x5", "x6", "x7", "x8", "x9", "x10", "x11", "x12",
              "x13", "x14", "x15", "x16", "x17",
              "v0", "v1", "v2", "v3", "v4", "v5", "v6", "v7",
              "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19",
              "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "memory");
#else
    /* Elsewhere only the stack is cleared (the conservative fallback); the residue
       test checks registers only on x86-64 and AArch64 Linux. */
    memset(area, 0, sizeof area);
    __asm__ __volatile__("" : : "r"(area) : "memory");
#endif
#ifdef CAP_SIPHASH_TEST_HOOK
    if (cap_siphash_test_wipe_hook) cap_siphash_test_wipe_hook(area, sizeof area);
#endif
    return h;
}
_Static_assert(CAP_SIPHASH_SCRUB == 256, "the clearing asm writes exactly 256 bytes");

/* SipHash-c-d of in[0..len) under (k0, k1). A macro, so that no frame between the
   caller and the two functions holds the key (see above). */
#define cap_siphash(in, len, k0, k1, c, d) cap_siphash_clear(cap_siphash_core((in), (len), (k0), (k1), (c), (d)))

static uint64_t cap_map_k0, cap_map_k1;
static bool cap_map_keyed;

/* The SipHash key remains process-global; clear its temporary stack copy. */
static void cap_wipe(void *p, size_t n);

static void cap_map_key_init(void) {
    unsigned char k[16] = {0};
    FILE *r = fopen("/dev/urandom", "rb");
    if (r) setvbuf(r, NULL, _IONBF, 0);   /* no stdio buffer holding a copy of the key */
    if (!r) {
        cap_wipe(k, sizeof k);
        fprintf(stderr, "capstan: no secure randomness available\n");
        exit(103);
    }
    size_t got = fread(k, 1, sizeof k, r);
    fclose(r);
    if (got != sizeof k) {
        cap_wipe(k, sizeof k);
        fprintf(stderr, "capstan: no secure randomness available\n");
        exit(103);
    }
    cap_map_k0 = cap_map_k1 = 0;
    for (int i = 7; i >= 0; i--) { cap_map_k0 = (cap_map_k0 << 8) | k[i]; cap_map_k1 = (cap_map_k1 << 8) | k[8 + i]; }
    cap_wipe(k, sizeof k);
    cap_map_keyed = true;
}

/* os_random_bytes(n): n (1..256) bytes from the operating system, for Seachest's DRBG
   only (the checker refuses other callers). The list's storage is the secret
   allocation kind, which the collector wipes when it is freed; the stack copy is
   wiped here. Without secure randomness the program stops with status 103. */
static CapList *cap_os_random_bytes(int64_t n, int64_t loc) {
    if (CAP_UNLIKELY(n < 1 || n > 256)) cap_panic("os_random_bytes() count outside 1..256", "CWE-789", loc);
    unsigned char buf[256];
    FILE *r = fopen("/dev/urandom", "rb");
    /* Unbuffered: stdio would otherwise read ahead into a buffer of its own, which the
       C library frees without wiping. */
    if (r) setvbuf(r, NULL, _IONBF, 0);
    size_t got = r ? fread(buf, 1, (size_t)n, r) : 0;
    if (r) fclose(r);
    if (got != (size_t)n) {
        cap_wipe(buf, sizeof buf);
        fprintf(stderr, "capstan: no secure randomness available\n");
        exit(103);
    }
    CapList *l = cap_list_new();
    l->items = (CapVal *)cap_alloc_secret(cap_rt_checked_bytes((size_t)n, sizeof(CapVal), 0, loc));
    cap_gc_wb(l);    /* the allocation above may have collected and made l old */
    l->cap = n;
    for (int64_t i = 0; i < n; i++) l->items[i] = cap_vi(buf[i]);
    l->len = n;
    cap_wipe(buf, sizeof buf);
    return l;
}

/* seachest_process_flags(set): Seachest's process-wide state. Bits (0..7) are only ever
   set, never cleared; bit 0 means the module is in the error state, so a failure in one
   handle fails the module for the whole process. Returns the bits after setting. */
static int64_t cap_seachest_flags;
static int64_t cap_seachest_process_flags(int64_t set, int64_t loc) {
    if (CAP_UNLIKELY(set < 0 || set > 7)) cap_panic("seachest_process_flags() bits outside 0..7", "CWE-682", loc);
    cap_seachest_flags |= set;
    return cap_seachest_flags;
}

/* seachest_jitter_steps(steps): the noise source's calibration, kept for the process.
   Written once, by the first source to calibrate (a power of two from 1,024 to 65,536); 0
   reads it, and 0 back means none has calibrated yet. */
static int64_t cap_seachest_jitter;
static int64_t cap_seachest_jitter_steps(int64_t steps, int64_t loc) {
    if (CAP_UNLIKELY(steps != 0 && (steps < 1024 || steps > 65536 || (steps & (steps - 1)) != 0)))
        cap_panic("seachest_jitter_steps() is not a power of two from 1024 to 65536", "CWE-682", loc);
    if (cap_seachest_jitter == 0) cap_seachest_jitter = steps;
    return cap_seachest_jitter;
}

/* seachest_clock_ns(): a monotonic clock in nanoseconds, for Seachest and its tests only
   (the checker enforces that); 0 if the clock cannot be read. On macOS, CLOCK_MONOTONIC
   counts in whole microseconds, too coarse for the CPU-jitter noise source (NIST's tool gave
   it under 0.4 bits per sample on GitHub's Apple-silicon runners), so the raw uptime clock is
   read there instead: nanoseconds, in the hardware counter's ticks (about 41.7 ns on Apple
   silicon). Elsewhere CLOCK_MONOTONIC. */
static int64_t cap_seachest_clock_ns(void) {
#if defined(__APPLE__)
    uint64_t t = clock_gettime_nsec_np(CLOCK_UPTIME_RAW);
    if (t == 0 || t > (uint64_t)INT64_MAX) return 0;
    return (int64_t)t;
#else
    struct timespec ts;
    if (clock_gettime(CLOCK_MONOTONIC, &ts) != 0 || ts.tv_sec < 0) return 0;
    return (int64_t)ts.tv_sec * 1000000000 + (int64_t)ts.tv_nsec;
#endif
}

/* seachest_code_block() and seachest_code_digest(): a C build carries no sealed Seachest
   code block (only the native backend's executable is the validated module), so both are
   empty and Seachest reports its integrity test as not applicable. */
static CapList *cap_seachest_unsealed(void) {
    return cap_list_new();
}

/* seachest_fail_closed(what, cwe): Seachest stops the program after a self-test,
   entropy-source or scheme-table failure (only lib/seachest/ may call it). */
__attribute__((noreturn)) static void cap_seachest_fail_closed(CapStr *what, CapStr *cwe, int64_t loc) {
    char w[512], c[64];
    size_t wn = what && what->len > 0 ? (size_t)what->len : 0, cn = cwe && cwe->len > 0 ? (size_t)cwe->len : 0;
    if (wn > sizeof w - 1) wn = sizeof w - 1;
    if (cn > sizeof c - 1) cn = sizeof c - 1;
    if (wn) memcpy(w, what->data, wn);
    if (cn) memcpy(c, cwe->data, cn);
    w[wn] = 0;
    c[cn] = 0;
    cap_panic(w, c, loc);
}

static uint64_t cap_hash_str(CapStr *s) {
    return cap_siphash((const unsigned char *)s->data, (size_t)s->len, cap_map_k0, cap_map_k1, 1, 3);
}

static CapMap *cap_map_new(void) {
    if (!cap_map_keyed) cap_map_key_init();
    return (CapMap *)cap_alloc(sizeof(CapMap));
}

/* Map invariants, checked once at the start of every map operation (cap_map_find_h, which
   every lookup, update, insertion and removal goes through), never per probe:
     0 <= len <= used <= cap: unsigned comparisons, where a negative len or used is huge,
       and cap >= 0;
     the entry arrays are present when cap > 0;
     index_cap is 0 or a power of two, and its array is present when it is not 0;
     used <= index_cap / 2, so that an empty index has no entries in use and a probe always
       reaches an empty slot.
   Short-circuit evaluation is cheaper here than evaluating every condition without
   branches: in the strings benchmark a lookup costs 95 instructions this way, 107 the
   other (and 99 before the conditions were merged).
   Building with CAP_MAP_VERIFY also repeats the checks that the start of the operation
   has already made (in cap_map_set after its lookup, and a null-key check at every probe
   rather than only before a key is compared); the unit tests run that build too. */
static inline bool cap_map_invariants_hold(const CapMap *m) {
    uint64_t ic = (uint64_t)m->index_cap;
    if ((uint64_t)m->len > (uint64_t)m->used || (uint64_t)m->used > (uint64_t)m->cap || m->cap < 0) return false;
    if (m->cap > 0 && (!m->keys || !m->vals || !m->hashes)) return false;
    if (m->index_cap < 0 || (ic & (ic - 1)) != 0) return false;
    if (ic > 0 && !m->index) return false;
    return (uint64_t)m->used <= ic / 2;
}

/* The position of k, or -1; h is k's hash. Through slot: the index slot that points to k
   if it was found, else the empty slot the probe ended at (-1 if the index is empty). */
static int64_t cap_map_find_h(CapMap *m, CapStr *k, uint64_t h, int64_t *slot) {
    /* Validate the complete probe invariant before deriving an index or
       dereferencing any backing array. A corrupt index entry must not turn a
       lookup into an out-of-bounds read. */
    if (CAP_UNLIKELY(!m || !k || !cap_map_invariants_hold(m)))
        cap_panic("invalid map lookup invariants", "CWE-682", 0);
    if (m->index_cap == 0) { if (slot) *slot = -1; return -1; }
    uint64_t mask = (uint64_t)m->index_cap - 1;
    uint64_t used = (uint64_t)m->used;
    uint64_t s = h & mask;
    for (int64_t probes = 0; probes < m->index_cap; probes++) {
        int64_t entry = m->index[s];
        if (entry == 0) {
            /* Not found: report where the probe ended, which is where an insertion goes. */
            if (slot) *slot = (int64_t)s;
            return -1;
        }
        if (entry != -1) {
            /* 1 <= entry <= used, in one comparison: below 1 wraps to huge. */
            if (CAP_UNLIKELY((uint64_t)entry - 1 >= used))
                cap_panic("map index entry outside live range", "CWE-125", 0);
            int64_t pos = entry - 1;
#ifdef CAP_MAP_VERIFY
            if (!m->keys[pos])
                cap_panic("null key in live map entry", "CWE-476", 0);
#endif
            if (m->hashes[pos] == h) {
                /* Checked before the key is dereferenced, at every comparison. */
                if (CAP_UNLIKELY(!m->keys[pos]))
                    cap_panic("null key in live map entry", "CWE-476", 0);
                if (cap_str_eq(m->keys[pos], k)) {
                    if (slot) *slot = (int64_t)s;
                    return pos;
                }
            }
        }
        s = (s + 1) & mask;
    }
    cap_panic("map index has no empty slot", "CWE-400", 0);
}

static int64_t cap_map_find(CapMap *m, CapStr *k) {
    if (!k) cap_panic("invalid map lookup invariants", "CWE-682", 0);
    return cap_map_find_h(m, k, cap_hash_str(k), NULL);
}

/* Point a cleared index at every live entry, from the kept hashes. */
static void cap_map_fill_index(CapMap *m) {
    uint64_t mask = (uint64_t)m->index_cap - 1;
    for (int64_t pos = 0; pos < m->used; pos++) {
        if (!m->keys[pos]) continue;
        uint64_t s = m->hashes[pos] & mask;
        while (m->index[s]) s = (s + 1) & mask;
        m->index[s] = pos + 1;
    }
}

static void cap_map_reindex(CapMap *m, int64_t newcap) {
    if (newcap <= 0 || (newcap & (newcap - 1)) != 0)
        cap_panic("invalid map index capacity", "CWE-682", 0);
    size_t bytes = cap_rt_checked_bytes((size_t)newcap, sizeof(int64_t), 0, 0);
    int64_t *new_index = (int64_t *)cap_alloc_atomic(bytes);
    m->index = new_index;
    cap_gc_wb(m);
    m->index_cap = newcap;
    m->version++;
    cap_map_fill_index(m);
}

/* Squeeze out the dead entries, keeping the live ones in order, and rebuild the index in
   place. Allocates nothing. */
static void cap_map_compact(CapMap *m) {
    m->version++;
    int64_t w = 0;
    for (int64_t r = 0; r < m->used; r++) {
        if (!m->keys[r]) continue;
        if (w != r) { m->keys[w] = m->keys[r]; m->vals[w] = m->vals[r]; m->hashes[w] = m->hashes[r]; }
        w++;
    }
    /* Clear the vacated traced slots. */
    for (int64_t t = w; t < m->used; t++) { m->keys[t] = NULL; m->vals[t] = cap_vp(NULL); m->hashes[t] = 0; }
    m->used = w;
    cap_gc_wb(m->keys);
    cap_gc_wb(m->vals);
    if (m->index_cap > 0) {
        /* A map that has shrunk far below its peak uses a prefix of its index: clearing
           and probing an index sized for the peak made every later compaction, and so
           every later removal from a nearly empty map, linear in that peak (CWE-407).
           The capacity is halved while fewer than an eighth of the slots would be used
           (never below 16), which leaves the index under a quarter full: it grows again
           only when the entries double (cap_map_set, at half full), so a map near a
           boundary does not resize at every step. Nothing is allocated. */
        while (m->index_cap > 16 && w < m->index_cap / 8) m->index_cap /= 2;
        memset(m->index, 0, sizeof(int64_t) * (size_t)m->index_cap);
        cap_map_fill_index(m);
    }
}

/* Insert k (not in the map; h is its hash) with value v. slot is the empty index slot a
   lookup just ended at under the map's current version, or -1 to search for one. */
static void cap_map_insert_h(CapMap *m, CapStr *k, CapVal v, uint64_t h, int64_t slot) {
#ifdef CAP_MAP_VERIFY
    /* The operation's lookup checked all of this (and more) at its start, and nothing
       has changed the map since. */
    if (CAP_UNLIKELY(m->len < 0 || m->cap < 0 || m->len > m->used || m->used > m->cap ||
                     m->index_cap < 0 ||
                     (m->index_cap != 0 && (m->index_cap & (m->index_cap - 1)) != 0)))
        cap_panic("invalid map length/capacity", "CWE-682", 0);
#endif
    m->version++;
    if (m->used == m->cap) {
        if (m->used == INT64_MAX)
            cap_panic("map length exceeds allocation limit", "CWE-789", 0);
        int64_t nc = cap_rt_growth_capacity(m->cap, m->used + 1, 8,
                                            sizeof(CapVal) > sizeof(CapStr *) ? sizeof(CapVal) : sizeof(CapStr *),
                                            0, 0);
        CapStr **nk = (CapStr **)cap_alloc(cap_rt_checked_bytes((size_t)nc, sizeof(CapStr *), 0, 0));
        CapVal *nv = (CapVal *)cap_alloc(cap_rt_checked_bytes((size_t)nc, sizeof(CapVal), 0, 0));
        uint64_t *nh = (uint64_t *)cap_alloc_atomic(cap_rt_checked_bytes((size_t)nc, sizeof(uint64_t), 0, 0));
        if (m->used) {
            size_t key_bytes = cap_rt_checked_bytes((size_t)m->used, sizeof(CapStr *), 0, 0);
            size_t val_bytes = cap_rt_checked_bytes((size_t)m->used, sizeof(CapVal), 0, 0);
            memcpy(nk, m->keys, key_bytes);
            cap_gc_wb(nk);    /* nv's and nh's allocations may have collected and made nk old */
            memcpy(nv, m->vals, val_bytes);
            cap_gc_wb(nv);
            memcpy(nh, m->hashes, cap_rt_checked_bytes((size_t)m->used, sizeof(uint64_t), 0, 0));
        }
        m->keys = nk; m->vals = nv; m->hashes = nh; m->cap = nc;
        cap_gc_wb(m);
    }
    if (m->used == INT64_MAX)
        cap_panic("map length exceeds allocation limit", "CWE-789", 0);
    int64_t new_used = m->used + 1;
    /* The index has a slot for every entry in use, live or dead, and stays at most half
       full, so a probe always ends at an empty slot. */
    if (m->index_cap == 0 || new_used > m->index_cap / 2) {
        if (new_used > INT64_MAX / 2)
            cap_panic("map index capacity overflow", "CWE-190", 0);
        int64_t required = new_used * 2;
        int64_t newcap = cap_rt_growth_capacity(m->index_cap, required, 16,
                                                sizeof(int64_t), 0, 0);
        /* Publish the entry before allocation: a collection during index
           growth must see the new key/value through the map's traced arrays. */
        m->keys[m->used] = k;
        m->vals[m->used] = v;
        m->hashes[m->used] = h;
        m->used = new_used;
        m->len++;
        cap_gc_wb(m->keys);       /* before the index's allocation, which may collect */
        cap_gc_wb(m->vals);
        cap_map_reindex(m, newcap);
    } else {
        m->keys[m->used] = k;
        m->vals[m->used] = v;
        m->hashes[m->used] = h;
        m->used = new_used;
        m->len++;
        cap_gc_wb(m->keys);
        cap_gc_wb(m->vals);
        uint64_t mask = (uint64_t)m->index_cap - 1;
        /* The slot the lookup ended at is used only if it is in range and still empty;
           otherwise the search is made again from the hash. */
        uint64_t s = (slot >= 0 && slot < m->index_cap && m->index[slot] == 0) ? (uint64_t)slot : h & mask;
        while (m->index[s]) s = (s + 1) & mask;
        m->index[s] = m->used;
    }
}

static void cap_map_set(CapMap *m, CapStr *k, CapVal v) {
    if (!k) cap_panic("invalid map lookup invariants", "CWE-682", 0);
    uint64_t h = cap_hash_str(k);
    int64_t slot = -1;
    int64_t pos = cap_map_find_h(m, k, h, &slot);
    if (pos >= 0) { m->vals[pos] = v; cap_gc_wb(m->vals); return; }
    cap_map_insert_h(m, k, v, h, slot);
}

/* m.set(k, v) after the lookup recorded in p. The probe is used only for the same map
   object, the same key object (strings are immutable, so the same object has the same
   hash) and an unchanged version: no insertion, removal, compaction or re-indexing since,
   so the entry is where it was and the slot is still the empty one the probe ended at.
   The map's invariants are checked as at the start of any operation. Anything else is an
   ordinary set. */
static void cap_map_set_probe(CapMap *m, CapStr *k, CapVal v, CapMapProbe *p) {
    if (!p || !m || !k || p->map != m || p->key != k || p->version != m->version) {
        cap_map_set(m, k, v);
        return;
    }
    if (CAP_UNLIKELY(!cap_map_invariants_hold(m)))
        cap_panic("invalid map lookup invariants", "CWE-682", 0);
    if (p->pos >= 0) {
        if (CAP_UNLIKELY((uint64_t)p->pos >= (uint64_t)m->used))
            cap_panic("map probe entry outside live range", "CWE-125", 0);
        m->vals[p->pos] = v;
        cap_gc_wb(m->vals);
        return;
    }
    cap_map_insert_h(m, k, v, p->hash, p->slot);
}

static bool cap_map_has(CapMap *m, CapStr *k) { return cap_map_find(m, k) >= 0; }

static void *cap_map_get_p(CapMap *m, CapStr *k) {
    int64_t pos = cap_map_find(m, k);
    return pos < 0 ? NULL : m->vals[pos].p;
}

static int64_t *cap_map_get_i(CapMap *m, CapStr *k) {
    int64_t pos = cap_map_find(m, k);
    return pos < 0 ? NULL : cap_box_int(m->vals[pos].i);
}

/* m.get(k) on a Map<int> or Map<bool>: the value, unboxed. */
static CapOptI cap_map_get_oi(CapMap *m, CapStr *k) {
    int64_t pos = cap_map_find(m, k);
    return pos < 0 ? CAP_OPT_NONE : cap_opt_some(m->vals[pos].i);
}

/* Unboxed form for `if (let v = m.get(k))`: a pointer into the entry itself, valid
   until the map next changes. The generated code reads it immediately. */
static int64_t *cap_map_peek_i(CapMap *m, CapStr *k) {
    int64_t pos = cap_map_find(m, k);
    return pos < 0 ? NULL : &m->vals[pos].i;
}

/* cap_map_peek_i, recording the lookup in p for cap_map_set_probe. */
static int64_t *cap_map_peek_i_probe(CapMap *m, CapStr *k, CapMapProbe *p) {
    if (!k) cap_panic("invalid map lookup invariants", "CWE-682", 0);
    uint64_t h = cap_hash_str(k);
    int64_t slot = -1;
    int64_t pos = cap_map_find_h(m, k, h, &slot);
    p->map = m;
    p->key = k;
    p->version = m->version;
    p->hash = h;
    p->pos = pos;
    p->slot = slot;
    return pos < 0 ? NULL : &m->vals[pos].i;
}

/* Remove a key, keeping the remaining keys in insertion order. Constant time, apart
   from the compaction that half the entries being dead brings on. */
static bool cap_map_remove(CapMap *m, CapStr *k) {
    if (!k) cap_panic("invalid map lookup invariants", "CWE-682", 0);
    int64_t slot = -1;
    int64_t pos = cap_map_find_h(m, k, cap_hash_str(k), &slot);
    if (pos < 0) return false;
    m->version++;
    m->index[slot] = -1;
    /* Clear the traced slots: the key and value can be collected. */
    m->keys[pos] = NULL;
    m->vals[pos] = cap_vp(NULL);
    m->hashes[pos] = 0;
    m->len--;
    if ((m->used - m->len) * 2 >= m->used) cap_map_compact(m);
    return true;
}

static CapList *cap_map_keys(CapMap *m) {
    CapList *l = cap_list_new();
    for (int64_t i = 0; i < m->used; i++)
        if (m->keys[i]) cap_list_push(l, cap_vp(m->keys[i]));
    return l;
}

/* ------------------------------------------------------------------ */
/* Authorisation grants (CWE-862, CWE-639)                             */
/* ------------------------------------------------------------------ */

#define CAP_GRANT_MAX 8
/* A grant also keeps the policy's arguments and a function that evaluates the policy on them
   again, so a protected call fails if what the policy checked has changed since (CWE-367). */
typedef struct CapGrant {
    int64_t policy; int64_t n; void *bound[CAP_GRANT_MAX];
    bool (*recheck)(void *args); void *args;
} CapGrant;

static CapGrant *cap_grant_new(int64_t policy) {
    CapGrant *g = (CapGrant *)cap_alloc(sizeof(CapGrant));
    g->policy = policy;
    return g;
}

static CapGrant *cap_grant_bind(CapGrant *g, void *obj) {
    if (g->n < CAP_GRANT_MAX) g->bound[g->n++] = obj;
    cap_gc_wb(g);
    return g;
}

static void cap_grant_recheck(CapGrant *g, int64_t loc) {
    if (g->recheck && !g->recheck(g->args))
        cap_panic("the policy no longer allows this: what it checked has changed since the grant was issued", "CWE-367", loc);
}

/* Check the policy identity even when a policy has no struct arguments. */
static void cap_grant_policy_check(CapGrant *g, int64_t policy, int64_t loc) {
    if (g->policy != policy) cap_panic("grant issued by a different policy", "CWE-863", loc);
}

/* A grant is only valid for the exact objects and values in their policy-argument roles. */
static void cap_grant_check(CapGrant *g, int64_t policy, int64_t slot, void *obj, int64_t loc) {
    if (g->policy != policy) cap_panic("grant issued by a different policy", "CWE-863", loc);
    if (slot < 0 || slot >= g->n || g->bound[slot] != obj)
        cap_panic("grant used on an object in the wrong policy-argument role", "CWE-639", loc);
}

/* ------------------------------------------------------------------ */
/* I/O                                                                 */
/* ------------------------------------------------------------------ */

/* Standard output goes through the runtime's own buffer (capstan_gc.h), which every
   path that ends the program writes out. */
static void cap_print(CapStr *s) { cap_out_write(s->data, (size_t)s->len); }
static void cap_println(CapStr *s) { cap_print(s); cap_out_write("\n", 1); }
static void cap_out_text(const char *s) { cap_out_write(s, strlen(s)); }
static void cap_out_int(long long v) {
    char b[24];
    int n = snprintf(b, sizeof b, "%lld", v);
    if (n > 0) cap_out_write(b, (size_t)n);
}

__attribute__((noreturn)) static void cap_exit(int64_t code) { exit((int)code); }

#define CAP_ARGS_MAX_COUNT 4096
#define CAP_ARGS_MAX_ARG_BYTES ((int64_t)1 << 20)
#define CAP_ARGS_MAX_TOTAL_BYTES ((int64_t)1 << 24)
static CapList *cap_args_bounded(int64_t max_count, int64_t max_arg_bytes,
                                 int64_t max_total_bytes, int64_t loc) {
    if (CAP_UNLIKELY(max_count < 0 || max_count > CAP_ARGS_MAX_COUNT ||
                     max_arg_bytes < 0 || max_arg_bytes > CAP_ARGS_MAX_ARG_BYTES ||
                     max_total_bytes < 0 || max_total_bytes > CAP_ARGS_MAX_TOTAL_BYTES))
        cap_panic("args() bounds outside supported limits", "CWE-789", loc);
    int64_t count = cap_argc > 0 ? (int64_t)cap_argc - 1 : 0;
    if (CAP_UNLIKELY(count > max_count))
        cap_panic("command-line argument count exceeds explicit bound", "CWE-789", loc);
    /* Preflight every host-provided argument before allocating the result
       list or any managed strings. */
    int64_t total = 0;
    for (int i = 1; i < cap_argc; i++) {
        int64_t remaining = max_total_bytes - total;
        int64_t per_limit = max_arg_bytes < remaining ? max_arg_bytes : remaining;
        size_t n = strnlen(cap_argv[i], (size_t)per_limit + 1);
        if (CAP_UNLIKELY(n > (size_t)per_limit))
            cap_panic("command-line argument bytes exceed explicit bound", "CWE-789", loc);
        total += (int64_t)n;
    }
    CapList *l = cap_list_new();
    for (int i = 1; i < cap_argc; i++) {
        size_t n = strnlen(cap_argv[i], (size_t)max_arg_bytes + 1);
        cap_list_push(l, cap_vp(cap_str_new(cap_argv[i], (int64_t)n)));
    }
    return l;
}

/* A path is passed to the C library as a NUL-terminated string, so a path that
   contains a NUL byte would silently name a different file (CWE-158). */
static bool cap_path_ok(CapStr *path) {
    return path->len > 0 && memchr(path->data, 0, (size_t)path->len) == NULL;
}

/* A growable byte buffer on the collected heap, so the heap limit applies to input
   of any size. */
typedef struct CapBuf { CapStr *s; int64_t cap; } CapBuf;

static void cap_buf_put(CapBuf *b, const char *p, int64_t n) {
    if (!b || !b->s || n < 0 || b->s->len < 0 || b->cap < 1 ||
        b->s->len >= b->cap || (n > 0 && !p))
        cap_panic("invalid byte-buffer state or append length", "CWE-682", 0);
    if (n > INT64_MAX - b->s->len - 1)
        cap_panic("byte-buffer length overflow", "CWE-190", 0);
    int64_t required = b->s->len + n + 1;
    if (required > (int64_t)(CAP_MAX_LEN - sizeof(CapStr)))
        cap_panic("byte-buffer exceeds allocation limit", "CWE-789", 0);
    if (required > b->cap) {
        int64_t nc = cap_rt_growth_capacity(b->cap, required, 64, 1,
                                            sizeof(CapStr), 0);
        size_t bytes = cap_rt_checked_bytes((size_t)nc, 1, sizeof(CapStr), 0);
        CapStr *ns = (CapStr *)cap_alloc_atomic(bytes);
        ns->len = b->s->len;
        memcpy(ns->data, b->s->data, (size_t)b->s->len);
        b->s = ns;
        b->cap = nc;
    }
    if (n) memcpy(b->s->data + b->s->len, p, (size_t)n);
    b->s->len = required - 1;
    b->s->data[b->s->len] = 0;
}

static CapBuf cap_buf_new(int64_t cap) {
    CapBuf b;
    if (cap < 0)
        cap_panic("negative byte-buffer initial capacity", "CWE-682", 0);
    int64_t requested = cap < 64 ? 64 : cap;
    b.cap = cap_rt_growth_capacity(0, requested, 64, 1, sizeof(CapStr), 0);
    size_t bytes = cap_rt_checked_bytes((size_t)b.cap, 1, sizeof(CapStr), 0);
    b.s = (CapStr *)cap_alloc_atomic(bytes);
    b.s->len = 0;
    b.s->data[0] = 0;
    return b;
}

/* File contents are untrusted input: returned as Tainted. Reads regular files
   (including procfs entries exposed as regular files) to EOF, without trusting
   the reported size. Non-regular sources such as FIFOs, devices and sockets are
   rejected before any read: a finite byte ceiling does not prevent an idle
   stream from blocking forever (CWE-400; issue #473). This removes attacker-controlled
   FIFO/device reads, but does not provide a deadline for slow or stalled host filesystems.
   Gives none for a directory, non-regular source, unreadable file, or file longer than
   the caller-supplied max (hard ceiling 2^30). */
#define CAP_READ_FILE_MAX_BYTES ((int64_t)1 << 30)
static CapStr *cap_read_file_max(CapStr *path, int64_t max, int64_t loc) {
    if (CAP_UNLIKELY(max < 0 || max > CAP_READ_FILE_MAX_BYTES)) cap_panic("read_file() limit outside 0..2^30", "CWE-789", loc);
    if (!cap_path_ok(path)) return NULL;
    int fd = open(path->data, O_RDONLY | O_NONBLOCK | O_NOCTTY | O_CLOEXEC);
    if (fd < 0) return NULL;
    struct stat st;
    if (fstat(fd, &st) != 0 || !S_ISREG(st.st_mode)) { close(fd); return NULL; }
    FILE *f = fdopen(fd, "rb");
    if (!f) { close(fd); return NULL; }
    int64_t hint = st.st_size > 0 && st.st_size <= max ? (int64_t)st.st_size + 1 : 4096;
    CapBuf b = cap_buf_new(hint);
    char chunk[65536];
    size_t got;
    int64_t total = 0;
    bool too_long = false;
    while (total <= max) {
        int64_t remaining = max - total;
        size_t want = sizeof chunk;
        if (remaining < (int64_t)want) want = (size_t)remaining + 1;
        got = fread(chunk, 1, want, f);
        if (got == 0) break;
        if ((int64_t)got > remaining) { too_long = true; break; }
        cap_buf_put(&b, chunk, (int64_t)got);
        total += (int64_t)got;
    }
    int failed = ferror(f);
    fclose(f);
    return failed || too_long ? NULL : b.s;
}
/* Native unit-test compatibility wrapper; source programs must pass a bound. */
static CapStr *cap_read_file(CapStr *path) {
    return cap_read_file_max(path, CAP_READ_FILE_MAX_BYTES, 0);
}

/*
 * Workspace-scoped source loading for the experimental native compiler.
 * The root is opened once; all child files are resolved relative to that
 * descriptor. Kernels without openat2 fail closed rather than using a
 * check-then-open fallback.
 */
static bool cap_workspace_components_ok(CapStr *path, bool absolute) {
    if (!cap_path_ok(path)) return false;
    if (absolute) {
        if (path->data[0] != '/') return false;
        if (path->len == 1) return true;
    } else if (path->data[0] == '/') {
        return false;
    }
    int64_t start = absolute ? 1 : 0;
    for (int64_t i = start; i <= path->len; i++) {
        if (i == path->len || path->data[i] == '/') {
            int64_t n = i - start;
            if (n == 0 || (n == 1 && path->data[start] == '.') ||
                (n == 2 && path->data[start] == '.' && path->data[start + 1] == '.')) {
                return false;
            }
            start = i + 1;
        }
    }
    return true;
}

static int cap_openat2_checked(int dirfd, const char *path, uint64_t flags, uint64_t resolve) {
#if defined(__linux__) && defined(SYS_openat2)
    struct cap_open_how how = {0};
    how.flags = flags;
    how.resolve = resolve;
    return (int)syscall(SYS_openat2, dirfd, path, &how, sizeof how);
#else
    (void)dirfd; (void)path; (void)flags; (void)resolve;
    errno = ENOSYS;
    return -1;
#endif
}

/* Returns an O_PATH directory descriptor, or -1. The root path itself must
   be absolute and contain no symlink, magic-link or dot component. */
static int64_t cap_workspace_open(CapStr *root) {
#if defined(__linux__) && defined(O_PATH) && defined(CAP_RESOLVE_BENEATH) && defined(CAP_RESOLVE_NO_SYMLINKS)
    if (!cap_workspace_components_ok(root, true)) return -1;
    int slash = open("/", O_PATH | O_DIRECTORY | O_CLOEXEC);
    if (slash < 0) return -1;
    if (root->len == 1) return slash;
    int fd = cap_openat2_checked(slash, root->data + 1,
        O_PATH | O_DIRECTORY | O_CLOEXEC,
        CAP_RESOLVE_BENEATH | CAP_RESOLVE_NO_SYMLINKS | CAP_RESOLVE_NO_MAGICLINKS);
    close(slash);
    return fd < 0 ? -1 : (int64_t)fd;
#else
    (void)root;
    return -1;
#endif
}

/* Nanosecond modification and status-change times: POSIX.1-2008 names on Linux,
   the BSD names on macOS. */
#if defined(__APPLE__)
#define CAP_ST_MTIM st_mtimespec
#define CAP_ST_CTIM st_ctimespec
#else
#define CAP_ST_MTIM st_mtim
#define CAP_ST_CTIM st_ctim
#endif

/* The bytes of the open descriptor fd, which is closed on every path: none unless
   it is a regular file with one link and at most max bytes, and the inode it pins
   did not change while it was read. */
static CapStr *cap_read_pinned_fd(int fd, int64_t max) {
    struct stat before;
    if (fstat(fd, &before) != 0 || !S_ISREG(before.st_mode) ||
        before.st_nlink != 1 || before.st_size < 0 || before.st_size > max) {
        close(fd);
        return NULL;
    }
    int64_t hint = before.st_size > 0 ? (int64_t)before.st_size + 1 : 4096;
    CapBuf b = cap_buf_new(hint);
    char chunk[65536];
    int64_t total = 0;
    bool failed = false;
    bool too_long = false;
    for (;;) {
        ssize_t got = read(fd, chunk, sizeof chunk);
        if (got < 0 && errno == EINTR) continue;
        if (got < 0) { failed = true; break; }
        if (got == 0) break;
        if ((int64_t)got > max - total) { too_long = true; break; }
        cap_buf_put(&b, chunk, (int64_t)got);
        total += (int64_t)got;
    }
    struct stat after;
    if (fstat(fd, &after) != 0) {
        failed = true;
    } else if (before.st_dev != after.st_dev || before.st_ino != after.st_ino ||
        before.st_nlink != after.st_nlink || before.st_size != after.st_size ||
        before.CAP_ST_MTIM.tv_sec != after.CAP_ST_MTIM.tv_sec ||
        before.CAP_ST_MTIM.tv_nsec != after.CAP_ST_MTIM.tv_nsec ||
        before.CAP_ST_CTIM.tv_sec != after.CAP_ST_CTIM.tv_sec ||
        before.CAP_ST_CTIM.tv_nsec != after.CAP_ST_CTIM.tv_nsec) {
        failed = true;
    }
    close(fd);
    return failed || too_long ? NULL : b.s;
}

/* Reads only regular files beneath a previously opened workspace root.
   Relative components are validated lexically and resolved atomically by the
   kernel; symlinks, magic links, mount crossings and path replacement races
   are rejected. The opened descriptor pins the selected inode for the read. */
static CapStr *cap_workspace_read_file(int64_t root_fd, CapStr *relative, int64_t max, int64_t loc) {
    if (CAP_UNLIKELY(max < 0 || max > CAP_READ_FILE_MAX_BYTES))
        cap_panic("workspace_read_file() limit outside 0..2^30", "CWE-789", loc);
#if defined(__linux__) && defined(CAP_RESOLVE_BENEATH) && defined(CAP_RESOLVE_NO_SYMLINKS) && defined(CAP_RESOLVE_NO_XDEV)
    if (root_fd < 0 || root_fd > INT_MAX || !cap_workspace_components_ok(relative, false)) return NULL;
    struct stat root_st;
    if (fstat((int)root_fd, &root_st) != 0 || !S_ISDIR(root_st.st_mode)) return NULL;
    int fd = cap_openat2_checked((int)root_fd, relative->data,
        O_RDONLY | O_NONBLOCK | O_NOCTTY | O_CLOEXEC | O_NOFOLLOW,
        CAP_RESOLVE_BENEATH | CAP_RESOLVE_NO_SYMLINKS | CAP_RESOLVE_NO_MAGICLINKS | CAP_RESOLVE_NO_XDEV);
    if (fd < 0) return NULL;
    return cap_read_pinned_fd(fd, max);
#else
    (void)root_fd; (void)relative;
    return NULL;
#endif
}

static void cap_workspace_close(int64_t root_fd) {
    if (root_fd >= 0 && root_fd <= INT_MAX) (void)close((int)root_fd);
}

/* One line of standard input without its newline, or none at end of input.
   The caller supplies the payload limit; the implementation ceiling is explicit. */
#define CAP_READ_LINE_MAX ((int64_t)1 << 20)
static CapStr *cap_read_line_max(int64_t max, int64_t loc) {
    if (CAP_UNLIKELY(max < 0 || max > CAP_READ_LINE_MAX))
        cap_panic("read_line() limit outside 0..1 MiB", "CWE-789", loc);
    CapBuf b = cap_buf_new(128);
    int c, got = 0;
    cap_out_before_input();
    while ((c = getc(stdin)) != EOF) {
        got = 1;
        if (c == '\n') break;
        if (b.s->len >= max)
            cap_panic("read_line() input exceeds explicit byte limit", "CWE-789", loc);
        char ch = (char)c;
        cap_buf_put(&b, &ch, 1);
    }
    if (!got) return NULL;
    return b.s;
}
/* Native unit-test compatibility wrapper; source programs must pass a bound. */
static CapStr *cap_read_line(void) {
    return cap_read_line_max(CAP_READ_LINE_MAX, 0);
}

/* Up to n bytes of standard input: exactly n unless the input ends first, or none
   at end of input. Each byte is kept. n must be 0..2^30 (CWE-789); memory grows
   with the bytes actually read, not with n. */
#define CAP_READ_BYTES_MAX ((int64_t)1 << 30)
static CapStr *cap_read_bytes(int64_t n, int64_t loc) {
    if (CAP_UNLIKELY(n < 0 || n > CAP_READ_BYTES_MAX)) cap_panic("read_bytes() count outside 0..2^30", "CWE-789", loc);
    CapBuf b = cap_buf_new(n < 65536 ? n + 1 : 65536);
    char chunk[65536];
    int64_t left = n;
    bool any = n == 0;
    cap_out_before_input();
    while (left > 0) {
        size_t want = left < (int64_t)sizeof chunk ? (size_t)left : sizeof chunk;
        size_t got = fread(chunk, 1, want, stdin);
        if (got == 0) break;
        any = true;
        cap_buf_put(&b, chunk, (int64_t)got);
        left -= (int64_t)got;
    }
    if (!any) return NULL;
    return b.s;
}

/* Everything printed so far is written out now (for programs that talk to
   another process through a pipe). */
static void cap_flush(void) { cap_out_drain(); }

static bool cap_write_file(CapStr *path, CapStr *data) {
    if (!cap_path_ok(path)) return false;
    FILE *f = fopen(path->data, "wb");
    if (!f) return false;
    size_t w = fwrite(data->data, 1, (size_t)data->len, f);
    return fclose(f) == 0 && w == (size_t)data->len;
}

/* ------------------------------------------------------------------ */
/* Validators: the only ways out of Tainted (CWE-20)                   */
/* ------------------------------------------------------------------ */

static CapStr *cap_validate_ident(CapStr *t) {
    if (t->len == 0 || t->len > 255) return NULL;
    for (int64_t i = 0; i < t->len; i++) {
        unsigned char c = (unsigned char)t->data[i];
        int alpha = (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || c == '_';
        int digit = c >= '0' && c <= '9';
        if (!(alpha || (digit && i > 0))) return NULL;
    }
    return cap_str_new(t->data, t->len);
}

/* url(): a relative URL, or an http, https or mailto URL, in printable ASCII with no quotes,
   angle brackets, backslash or backtick; NULL otherwise (javascript:, data: and every other
   scheme, and text a browser would strip or reinterpret). */
static CapStr *cap_url(CapStr *t) {
    if (t->len == 0 || t->len > 2048) return NULL;
    int64_t colon = -1;
    for (int64_t i = 0; i < t->len; i++) {
        unsigned char c = (unsigned char)t->data[i];
        if (c <= 32 || c >= 127 || c == '"' || c == '\'' || c == '<' || c == '>' || c == '\\' || c == '`') return NULL;
        if (colon < 0 && (c == '/' || c == '?' || c == '#')) colon = -2;
        if (colon == -1 && c == ':') colon = i;
    }
    if (colon >= 0) {
        char s[8];
        if (colon > 6) return NULL;
        for (int64_t i = 0; i < colon; i++) {
            char c = t->data[i];
            s[i] = (char)((c >= 'A' && c <= 'Z') ? c + 32 : c);
        }
        s[colon] = 0;
        if (strcmp(s, "http") != 0 && strcmp(s, "https") != 0 && strcmp(s, "mailto") != 0) return NULL;
    }
    return cap_str_new(t->data, t->len);
}

static int64_t *cap_validate_int(CapStr *t) {
    int64_t i = 0, v = 0;
    int neg = 0;
    if (t->len == 0) return NULL;
    if (t->data[0] == '-') { neg = 1; i = 1; if (t->len == 1) return NULL; }
    /* canonical decimal only: no leading zeros and no "-0", so a component that reads "010" as
       octal cannot see a different number from the one Capstan checked (CWE-1389) */
    if (t->data[i] == '0' && (neg || t->len > i + 1)) return NULL;
    for (; i < t->len; i++) {
        unsigned char c = (unsigned char)t->data[i];
        if (c < '0' || c > '9') return NULL;
        if (__builtin_mul_overflow(v, 10, &v)) return NULL;
        if (neg ? __builtin_sub_overflow(v, c - '0', &v) : __builtin_add_overflow(v, c - '0', &v)) return NULL;
    }
    return cap_box_int(v);
}

/* Escape arbitrary bytes into the body of a C string literal. */
static CapStr *cap_escape_c(CapStr *t) {
    if (!t) cap_panic("null string passed to cap_escape_c", "CWE-476", 0);
    CapStr *r = (CapStr *)cap_alloc_atomic(cap_rt_checked_string_bytes(t->len, 4, 1, 0));
    char *w = r->data;
    for (int64_t i = 0; i < t->len; i++) {
        unsigned char c = (unsigned char)t->data[i];
        if (c == '\\') { *w++ = '\\'; *w++ = '\\'; }
        else if (c == '"') { *w++ = '\\'; *w++ = '"'; }
        else if (c == '?') { *w++ = '\\'; *w++ = '?'; }
        else if (c >= 32 && c < 127) *w++ = (char)c;
        else { w += sprintf(w, "\\%03o", c); }
    }
    *w = 0;
    r->len = (int64_t)(w - r->data);
    return r;
}

static CapStr *cap_escape_html(CapStr *t) {
    if (!t) cap_panic("null string passed to cap_escape_html", "CWE-476", 0);
    CapStr *r = (CapStr *)cap_alloc_atomic(cap_rt_checked_string_bytes(t->len, 6, 1, 0));
    char *w = r->data;
    for (int64_t i = 0; i < t->len; i++) {
        char c = t->data[i];
        switch (c) {
            case '&': memcpy(w, "&amp;", 5); w += 5; break;
            case '<': memcpy(w, "&lt;", 4); w += 4; break;
            case '>': memcpy(w, "&gt;", 4); w += 4; break;
            case '"': memcpy(w, "&quot;", 6); w += 6; break;
            case '\'': memcpy(w, "&#39;", 5); w += 5; break;
            default:
                /* Controls other than tab, LF, FF and CR are not conforming text, and ESC switches
                   ISO-2022-JP decoding (CWE-79): each becomes U+FFFD. */
                if (((unsigned char)c < 32 && c != 9 && c != 10 && c != 12 && c != 13) || c == 127) {
                    memcpy(w, "\xEF\xBF\xBD", 3); w += 3;
                } else {
                    *w++ = c;
                }
        }
    }
    *w = 0;
    r->len = (int64_t)(w - r->data);
    return r;
}

static int cap_upper_ascii(unsigned char c) { return (c >= 'a' && c <= 'z') ? c - 32 : c; }

/* One segment of a validated path names exactly the file it spells on every target:
   - never "." or "..", nor any name beginning "..", such as "...", which some Windows and FTP layers
     collapse into "..\..", or "..namedfork", which macOS resolves to a file's resource fork
     (CWE-32, CWE-33, CWE-72);
   - not "._" followed by anything: macOS keeps a file's resource fork and extended attributes in
     the AppleDouble file "._name" on volumes without native forks (SMB, FAT, exFAT), so writing it
     changes another file (CWE-72);
   - no trailing '.', which Windows strips, so that "file." would alias "file" (CWE-42, CWE-43);
   - not a Windows device name (CON, PRN, AUX, NUL, COM0-9, LPT0-9, with or without an extension,
     in any case), which opens the device rather than a file (CWE-66, CWE-67);
   - at most 255 bytes, the longest component any supported filesystem stores. */
static bool cap_path_segment_ok(const char *s, int64_t n) {
    if (n == 0 || n > 255) return false;
    if (s[0] == '.' && (n == 1 || s[1] == '.' || s[1] == '_')) return false;
    if (s[n - 1] == '.') return false;
    int64_t stem = 0;
    while (stem < n && s[stem] != '.') stem++;
    unsigned char a = (unsigned char)(stem > 0 ? cap_upper_ascii((unsigned char)s[0]) : 0);
    unsigned char b = (unsigned char)(stem > 1 ? cap_upper_ascii((unsigned char)s[1]) : 0);
    unsigned char c = (unsigned char)(stem > 2 ? cap_upper_ascii((unsigned char)s[2]) : 0);
    if (stem == 3 && ((a == 'C' && b == 'O' && c == 'N') || (a == 'P' && b == 'R' && c == 'N') ||
                      (a == 'A' && b == 'U' && c == 'X') || (a == 'N' && b == 'U' && c == 'L'))) return false;
    if (stem == 4 && s[3] >= '0' && s[3] <= '9' &&
        ((a == 'C' && b == 'O' && c == 'M') || (a == 'L' && b == 'P' && c == 'T'))) return false;
    return true;
}

/* A relative path inside the current directory tree: segments of letters, digits,
   '_', '-' and '.', each naming one ordinary file on every target (cap_path_segment_ok),
   never absolute (CWE-22). */
static CapStr *cap_validate_path(CapStr *t) {
    /* A leading '-' would be read as an option by most programs (CWE-88). */
    if (t->len == 0 || t->len > 4096 || t->data[0] == '/' || t->data[0] == '-') return NULL;
    int64_t seg = 0;
    for (int64_t i = 0; i <= t->len; i++) {
        if (i == t->len || t->data[i] == '/') {
            if (!cap_path_segment_ok(t->data + seg, i - seg)) return NULL;
            seg = i + 1;
        } else {
            unsigned char c = (unsigned char)t->data[i];
            int ok = (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '_' || c == '-' || c == '.';
            if (!ok) return NULL;
        }
    }
    return cap_str_new(t->data, t->len);
}

static int64_t *cap_validate_range(CapStr *t, int64_t lo, int64_t hi) {
    int64_t *v = cap_validate_int(t);
    if (!v || *v < lo || *v > hi) return NULL;
    return v;
}

/* Detect spreadsheet formula leaders after optional leading ASCII spaces. */
static bool cap_csv_formula_prefix(const unsigned char *data, int64_t len) {
    if (len <= 0) return false;
    int64_t i = 0;
    while (i < len && data[i] == ' ') i++;
    if (i >= len) return false;
    unsigned char c = data[i];
    if (c == '=' || c == '+' || c == '-' || c == '@' ||
        c == '\t' || c == '\r' || c == '\n' || c == '\v' || c == '\f') return true;
    /* Full-width equals, plus, minus and at-sign used by some spreadsheet locales. */
    return len - i >= 3 && data[i] == 0xEF && data[i + 1] == 0xBC &&
        (data[i + 2] == 0x9D || data[i + 2] == 0x8B ||
         data[i + 2] == 0x8D || data[i + 2] == 0xA0);
}

static CapStr *cap_escape_csv(CapStr *t) {
    if (!t) cap_panic("null string passed to cap_escape_csv", "CWE-476", 0);
    CapStr *r = (CapStr *)cap_alloc_atomic(cap_rt_checked_string_bytes(t->len, 2, 4, 0));
    char *w = r->data;
    *w++ = '"';
    if (cap_csv_formula_prefix((const unsigned char *)t->data, t->len)) *w++ = '\'';
    for (int64_t i = 0; i < t->len; i++) {
        if (t->data[i] == '"') *w++ = '"';
        *w++ = t->data[i];
    }
    *w++ = '"';
    *w = 0;
    r->len = (int64_t)(w - r->data);
    return r;
}

/* Neutralise line breaks and control bytes so input cannot forge log lines (CWE-117). */
/* Length of the valid UTF-8 sequence at p (n bytes available), or 0 if invalid;
   overlong forms and surrogates are invalid. *cp receives the code point. */
static int cap_utf8_seq(const unsigned char *p, int64_t n, uint32_t *cp) {
    unsigned char c = p[0];
    int len;
    uint32_t v, lo = 0x80, hi = 0xBF;
    if (c >= 0xC2 && c <= 0xDF) { len = 2; v = c & 0x1F; }
    else if (c >= 0xE0 && c <= 0xEF) { len = 3; v = c & 0x0F; if (c == 0xE0) lo = 0xA0; if (c == 0xED) hi = 0x9F; }
    else if (c >= 0xF0 && c <= 0xF4) { len = 4; v = c & 0x07; if (c == 0xF0) lo = 0x90; if (c == 0xF4) hi = 0x8F; }
    else return 0;
    if (n < len) return 0;
    for (int k = 1; k < len; k++) {
        unsigned char d = p[k];
        if (d < (k == 1 ? lo : 0x80) || d > (k == 1 ? hi : 0xBF)) return 0;
        v = (v << 6) | (d & 0x3F);
    }
    *cp = v;
    return len;
}

/* Code points that steer a terminal or a log viewer rather than display text:
   C1 controls (0x9B is a CSI introducer), bidirectional controls (log lines that
   display differently from what they contain), line and paragraph separators,
   and the byte-order mark. */
static bool cap_log_hostile(uint32_t cp) {
    return (cp >= 0x80 && cp <= 0x9F) || cp == 0x061C || cp == 0x200E || cp == 0x200F ||
           (cp >= 0x2028 && cp <= 0x202E) || (cp >= 0x2066 && cp <= 0x2069) || cp == 0xFEFF;
}

/* Neutralise anything that could forge or disguise a log line (CWE-117, CWE-150):
   ASCII controls, invalid UTF-8, and the hostile code points above become \xNN
   escapes, one per byte. Printable ASCII and other valid UTF-8 text are kept. */
static CapStr *cap_escape_log(CapStr *t) {
    if (!t) cap_panic("null string passed to cap_escape_log", "CWE-476", 0);
    CapStr *r = (CapStr *)cap_alloc_atomic(cap_rt_checked_string_bytes(t->len, 4, 1, 0));
    char *w = r->data;
    const unsigned char *s = (const unsigned char *)t->data;
    int64_t i = 0;
    while (i < t->len) {
        unsigned char c = s[i];
        /* Every backslash is doubled, so the output has exactly two escapes, "\\" for a backslash
           and "\xHH" for a byte, and no backslash outside them. Encoded pieces can therefore be
           joined in any order and still read back to the joined input: no escape can form across
           a boundary between two of them. */
        if (c == '\\') { *w++ = '\\'; *w++ = '\\'; i++; continue; }
        if (c >= 32 && c < 127) { *w++ = (char)c; i++; continue; }
        uint32_t cp = 0;
        int len = c >= 0x80 ? cap_utf8_seq(s + i, t->len - i, &cp) : 0;
        if (len > 0 && !cap_log_hostile(cp)) {
            memcpy(w, s + i, (size_t)len);
            w += len;
            i += len;
            continue;
        }
        if (len == 0) len = 1;
        for (int k = 0; k < len; k++) w += sprintf(w, "\\x%02x", s[i + k]);
        i += len;
    }
    *w = 0;
    r->len = (int64_t)(w - r->data);
    return r;
}

/* The contents of a JSON string literal (without the quotes) for any bytes
   (CWE-116): '"' and '\\' are escaped; controls, DEL, '<', '>', '&' and the line
   separators U+2028/U+2029 become \uXXXX (safe inside an HTML <script> too, CWE-79);
   valid UTF-8 is kept; each invalid byte becomes U+FFFD, so the output is always
   valid JSON. */
static CapStr *cap_escape_json(CapStr *t) {
    if (!t) cap_panic("null string passed to cap_escape_json", "CWE-476", 0);
    CapStr *r = (CapStr *)cap_alloc_atomic(cap_rt_checked_string_bytes(t->len, 6, 1, 0));
    char *w = r->data;
    const unsigned char *s = (const unsigned char *)t->data;
    int64_t i = 0;
    while (i < t->len) {
        unsigned char c = s[i];
        if (c == '"' || c == '\\') { *w++ = '\\'; *w++ = (char)c; i++; continue; }
        if (c == '\n') { *w++ = '\\'; *w++ = 'n'; i++; continue; }
        if (c == '\t') { *w++ = '\\'; *w++ = 't'; i++; continue; }
        if (c == '\r') { *w++ = '\\'; *w++ = 'r'; i++; continue; }
        if (c < 32 || c == 127 || c == '<' || c == '>' || c == '&') { w += sprintf(w, "\\u%04x", c); i++; continue; }
        if (c < 128) { *w++ = (char)c; i++; continue; }
        uint32_t cp = 0;
        int len = cap_utf8_seq(s + i, t->len - i, &cp);
        if (len == 0) { memcpy(w, "\\ufffd", 6); w += 6; i++; continue; }
        if (cp == 0x2028 || cp == 0x2029) { w += sprintf(w, "\\u%04x", (unsigned)cp); i += len; continue; }
        memcpy(w, s + i, (size_t)len);
        w += len;
        i += len;
    }
    *w = 0;
    r->len = (int64_t)(w - r->data);
    return r;
}

/* A one-byte string that stays untrusted: decoding escapes in untrusted text
   (%41, \u0041) cannot launder it, because the result is Tainted. */
static CapStr *cap_taint_char(int64_t c, int64_t loc) {
    if (CAP_UNLIKELY(c < 0 || c > 255)) cap_panic("taint_char() byte outside 0..255", "CWE-704", loc);
    CapStr *r = (CapStr *)cap_alloc_atomic(sizeof(CapStr) + 2);
    r->data[0] = (char)c;
    r->data[1] = 0;
    r->len = 1;
    return r;
}

/* ------------------------------------------------------------------ */
/* Injection-safe sinks (v0.1 demonstration stubs)                     */
/* The query/program text is always a compile-time literal; untrusted  */
/* values travel separately as bound parameters / argv entries.        */
/* ------------------------------------------------------------------ */

static void cap_sql_query(CapStr *tmpl, CapList *params) {
    cap_out_text("[sql] "); cap_out_text(cap_escape_log(tmpl)->data);
    for (int64_t i = 0; i < params->len; i++) {
        cap_out_text(" $"); cap_out_int((long long)(i + 1)); cap_out_text("=");
        cap_out_text(cap_escape_log((CapStr *)params->items[i].p)->data);
    }
    cap_out_text("\n");
}

static void cap_run(CapStr *prog, CapList *argv) {
    cap_out_text("[run] "); cap_out_text(cap_escape_log(prog)->data);
    for (int64_t i = 0; i < argv->len; i++) {
        cap_out_text(" argv["); cap_out_int((long long)(i + 1)); cap_out_text("]=");
        cap_out_text(cap_escape_log((CapStr *)argv->items[i].p)->data);
    }
    cap_out_text("\n");
}

/* ------------------------------------------------------------------ */
/* Secrets (CWE-798, CWE-208, CWE-532)                                 */
/* ------------------------------------------------------------------ */

#define CAP_SECRET_ENV_MAX_BYTES ((int64_t)1 << 20)
static bool cap_env_name_ok(const char *p, int64_t n);
static bool cap_net_secure_process(void);
static CapStr *cap_secret_env_bounded(CapStr *name, int64_t max, int64_t loc) {
    /* getenv() accepts a NUL-terminated name, while CapStr is length-delimited, and
       getenv("A=X") finds the entry "A=X=...", the variable A. Only a portable name
       ([A-Za-z_][A-Za-z0-9_]{0,127}, as host_env grants) is looked up; any other gives none,
       as the checker refuses it (docs/proposals/ENV-CAPABILITY-V0.1.md, E8). */
    if (!name || !cap_env_name_ok(name->data, name->len)) return NULL;
    if (CAP_UNLIKELY(max < 0 || max > CAP_SECRET_ENV_MAX_BYTES))
        cap_panic("secret_env() limit outside 0..1 MiB", "CWE-789", loc);
    /* In a set-ID process the environment belongs to the less privileged caller (E7). */
    if (cap_net_secure_process()) return NULL;
    const char *v = getenv(name->data);
    if (!v) return NULL;
    size_t value_len = strnlen(v, (size_t)max + 1);
    if (value_len > (size_t)max)
        cap_panic("secret environment value exceeds explicit byte limit", "CWE-789", loc);
    if (value_len > INT64_MAX)
        cap_panic("secret environment value exceeds string length range", "CWE-789", loc);
    int64_t n = (int64_t)value_len;
    CapStr *r = (CapStr *)cap_alloc_secret(cap_rt_checked_string_bytes(n, 1, 1, 0));
    r->len = n;
    memcpy(r->data, v, (size_t)n);
    r->data[n] = 0;
    return r;
}
/* Native unit-test compatibility wrapper; source programs must pass a bound. */
static CapStr *cap_secret_env(CapStr *name) {
    return cap_secret_env_bounded(name, CAP_SECRET_ENV_MAX_BYTES, 0);
}

static void cap_wipe(void *p, size_t n) { volatile unsigned char *w = (volatile unsigned char *)p; while (n--) *w++ = 0; }

/* Explicit-lifetime scratch for native cryptographic code. Unlike cap_alloc_secret,
   this storage is not GC-managed: the owner must destroy it on every exit path.
   Do not copy this descriptor or retain aliases to data after destruction. */
typedef struct CapSecretScratch {
    unsigned char *data;
    size_t len;
    bool active;
} CapSecretScratch;

#ifdef CAP_SECRET_SCRATCH_TEST_HOOK
static void (*cap_secret_scratch_test_wipe_hook)(const void *, size_t);
#endif

static bool cap_secret_scratch_init(CapSecretScratch *scratch, size_t n) {
    if (!scratch || scratch->active || scratch->data || scratch->len != 0 || n > CAP_MAX_LEN)
        return false;
    unsigned char *memory = NULL;
    if (n != 0) {
        memory = (unsigned char *)malloc(n);
        if (!memory) return false;
        memset(memory, 0, n);
    }
    scratch->data = memory;
    scratch->len = n;
    scratch->active = true;
    return true;
}

static void cap_secret_scratch_destroy(CapSecretScratch *scratch) {
    if (!scratch || !scratch->active) return;
    if (scratch->data) {
        cap_wipe(scratch->data, scratch->len);
#ifdef CAP_SECRET_SCRATCH_TEST_HOOK
        if (cap_secret_scratch_test_wipe_hook)
            cap_secret_scratch_test_wipe_hook(scratch->data, scratch->len);
#endif
        free(scratch->data);
    }
    cap_wipe(scratch, sizeof *scratch);
}

static bool cap_ct_eq(const char *a, int64_t an, const char *b, int64_t bn) {
    unsigned char d = (unsigned char)(an != bn);
    int64_t n = an < bn ? an : bn;
    for (int64_t i = 0; i < n; i++) d |= (unsigned char)(a[i] ^ b[i]);
    return d == 0;
}

static bool cap_secret_eq(CapStr *a, CapStr *b) { return cap_ct_eq(a->data, a->len, b->data, b->len); }

/* ------------------------------------------------------------------ */
/* Cryptography                                                         */
/* ------------------------------------------------------------------ */
/* hash(), hash_verify(), hash_password(), verify_password() and
   needs_rehash() compile to calls into Seachest, Capstan's cryptographic
   module (lib/seachest/builtins.cap), in both backends; the runtime holds no
   cryptographic primitive (tests/seachest/inventory.py). Its only part is
   the operating-system randomness Seachest's DRBG is seeded from
   (cap_os_random_bytes) and the program stop Seachest calls when a
   self-test fails (cap_seachest_fail_closed). */

/* ------------------------------------------------------------------ */
/* Host I/O for platform embedders (capstan-host-io/0.1, interim)       */
/* ------------------------------------------------------------------ */
/* Opaque owned handles for the Shroud Linux/Wayland host profile
   (docs/proposals/CAPABILITY-IO-HOST-API-V0.1.md). Capstan code never sees a
   descriptor number or pointer: a handle is a runtime object, and a closed or
   poisoned handle can never reach a reused descriptor. Errors are the stable
   negative HostError codes of lib/shroud/host_errors.cap; errno never leaks.
   Interim differences from the contract (no Result or affine types yet) are
   listed in docs/SHROUD-LINUX-HOST.md. Everything here is Linux-only; other
   platforms get no handles (issuers return none). */
#define CAP_HE_INVALID_ARGUMENT    (-1)
#define CAP_HE_INVALID_CAPABILITY  (-2)
#define CAP_HE_RESOURCE_EXHAUSTED  (-7)
#define CAP_HE_LIMIT_EXCEEDED      (-8)
#define CAP_HE_TIMED_OUT           (-11)
#define CAP_HE_PEER_CLOSED         (-13)
#define CAP_HE_PROTOCOL_VIOLATION  (-14)
#define CAP_HE_UNSUPPORTED         (-15)
#define CAP_HE_PLATFORM_FAILURE    (-16)
#define CAP_HOST_MAX_SEND          (1 << 20)
#define CAP_HOST_MAX_RECEIVE       (1 << 20)
#define CAP_HOST_MAX_TIMEOUT_MS    60000
#define CAP_HOST_MAX_SHM           ((int64_t)1 << 30)

enum { CAP_HK_DISPLAY = 1, CAP_HK_SHM_AUTH, CAP_HK_SHM, CAP_HK_CLOCK, CAP_HK_BOOT_CLOCK, CAP_HK_WALL_CLOCK, CAP_HK_DIR,
       CAP_HK_DEADLINE, CAP_HK_TCP_AUTH, CAP_HK_TCP, CAP_HK_UDP_AUTH, CAP_HK_UDP, CAP_HK_STDOUT,
       CAP_HK_NET_ADDRESS, CAP_HK_ENV };
typedef struct CapHost {
    int kind;
    int fd;              /* -1 once closed; never exposed */
    int64_t status;      /* 0, or the HostError that poisoned the handle */
    int64_t size;        /* SharedMemory: exact byte length; ShmAuthority: ceiling */
    int64_t live;        /* ShmAuthority: bytes in live objects */
    int64_t last_ms;     /* MonotonicClock, BootClock: last value returned */
    struct CapHost *auth;/* SharedMemory: issuing authority */
    int held_fd;         /* DisplayConnection: an announced inbound descriptor, or -1 */
    bool expect_fd;      /* DisplayConnection: display_expect_fd() armed one descriptor */
    uint8_t sa[28];      /* network authority: the socket address it grants; NetAddress: the address bytes */
    int salen;           /* network authority: its length */
    int domain;          /* network authority: its address family; NetAddress: 6 or 4 */
    int64_t used;        /* network authority: bytes sent and received (never released) */
    int64_t max_live;    /* network authority: live-connection ceiling */
    CapStr *env_names;   /* Environment: the names it grants, as host_env() was given them */
} CapHost;

static CapHost *cap_host_new(int kind) {
    CapHost *h = (CapHost *)cap_alloc(sizeof(CapHost));
    h->kind = kind; h->fd = -1; h->status = 0; h->auth = NULL; h->held_fd = -1; h->expect_fd = false;
    h->size = 0; h->live = 0; h->last_ms = 0; memset(h->sa, 0, sizeof h->sa); h->salen = 0; h->domain = 0; h->used = 0; h->max_live = 0;
    h->env_names = NULL;
    return h;
}

/* Stop on a handle of the wrong kind: the checker makes this unreachable. */
static void cap_host_kind(CapHost *h, int kind) {
    if (!h || h->kind != kind) cap_panic("host handle of the wrong kind", "CWE-843", 0);
}

/* Close a held inbound descriptor exactly once. */
static void cap_host_drop_held(CapHost *h) {
    if (h->held_fd >= 0) { close(h->held_fd); h->held_fd = -1; }
    h->expect_fd = false;
}

/* A network connection's live reservation on its authority, released exactly once. */
static void cap_host_unreserve(CapHost *h) {
    if ((h->kind == CAP_HK_TCP || h->kind == CAP_HK_UDP) && h->live == 1 && h->auth) { h->auth->live -= 1; h->live = 0; }
}

static void cap_host_close(CapHost *h) {
    if (!h) return;
    cap_host_unreserve(h);
    if (h->fd >= 0) { close(h->fd); h->fd = -1; }
    cap_host_drop_held(h);
    if (h->kind == CAP_HK_SHM && h->auth) {   /* release the reservation exactly once */
        h->auth->live -= h->size;
        h->auth = NULL;
    }
    h->status = CAP_HE_INVALID_CAPABILITY;
}

static void cap_host_poison(CapHost *h, int64_t err) {
    cap_host_unreserve(h);
    if (h->fd >= 0) { close(h->fd); h->fd = -1; }
    cap_host_drop_held(h);
    h->status = err;
}

/* Monotonic milliseconds, or a negative HostError. */
static int64_t cap_host_mono_ms(void) {
    struct timespec ts;
    if (clock_gettime(CLOCK_MONOTONIC, &ts) != 0 || ts.tv_sec < 0) return CAP_HE_PLATFORM_FAILURE;
    if ((int64_t)ts.tv_sec > INT64_MAX / 1000 - 1) return CAP_HE_LIMIT_EXCEEDED;
    return (int64_t)ts.tv_sec * 1000 + ts.tv_nsec / 1000000;
}

static CapHost *cap_host_clock(void) {
#if defined(__linux__)
    if (cap_host_mono_ms() < 0) return NULL;
    CapHost *h = cap_host_new(CAP_HK_CLOCK);
    h->last_ms = 0;
    return h;
#else
    return NULL;
#endif
}

static int64_t cap_clock_now_ms(CapHost *h) {
    cap_host_kind(h, CAP_HK_CLOCK);
    if (h->status) return h->status;
    int64_t now = cap_host_mono_ms();
    if (now < 0) return now;
    if (now < h->last_ms) { cap_host_poison(h, CAP_HE_PLATFORM_FAILURE); return h->status; }
    h->last_ms = now;
    return now;
}

#if defined(__linux__)
/* A clock's reading in milliseconds, or a negative HostError. */
static int64_t cap_host_clock_ms(clockid_t id) {
    struct timespec ts;
    if (clock_gettime(id, &ts) != 0 || ts.tv_sec < 0) return CAP_HE_PLATFORM_FAILURE;
    if ((int64_t)ts.tv_sec > INT64_MAX / 1000 - 1) return CAP_HE_LIMIT_EXCEEDED;
    return (int64_t)ts.tv_sec * 1000 + ts.tv_nsec / 1000000;
}
#endif

/* BootClock: CLOCK_BOOTTIME, monotonic and counting while the machine is suspended. */
static CapHost *cap_host_boot_clock(void) {
#if defined(__linux__)
    if (cap_host_clock_ms(CLOCK_BOOTTIME) < 0) return NULL;
    CapHost *h = cap_host_new(CAP_HK_BOOT_CLOCK);
    h->last_ms = 0;
    return h;
#else
    return NULL;
#endif
}

static int64_t cap_boot_clock_now_ms(CapHost *h) {
    cap_host_kind(h, CAP_HK_BOOT_CLOCK);
    if (h->status) return h->status;
#if defined(__linux__)
    int64_t now = cap_host_clock_ms(CLOCK_BOOTTIME);
    if (now < 0) return now;
    if (now < h->last_ms) { cap_host_poison(h, CAP_HE_PLATFORM_FAILURE); return h->status; }
    h->last_ms = now;
    return now;
#else
    return CAP_HE_PLATFORM_FAILURE;
#endif
}

/* WallClock: CLOCK_REALTIME, which the administrator, NTP or an attacker can set either way,
   so it is read as untrusted text (milliseconds since 1970), never as a trusted int. */
static CapHost *cap_host_wall_clock(void) {
#if defined(__linux__)
    return cap_host_new(CAP_HK_WALL_CLOCK);
#else
    return NULL;
#endif
}

/* StandardOutput: standard output as a data channel, on every platform. stdout_write() writes
   its bytes as given and flushes, so a reader on a pipe sees each message when it is written;
   it shares stdio's buffer with print(), so their output keeps its order. A failed write
   poisons the handle. */
static CapHost *cap_host_stdout(void) {
    return cap_host_new(CAP_HK_STDOUT);
}

static int64_t cap_stdout_write(CapHost *h, CapStr *data) {
    cap_host_kind(h, CAP_HK_STDOUT);
    if (h->status) return h->status;
    if (!data) cap_panic("null string passed to stdout_write", "CWE-476", 0);
    size_t w = fwrite(data->data, 1, (size_t)data->len, stdout);
    if (w != (size_t)data->len || fflush(stdout) != 0) {
        h->status = CAP_HE_PLATFORM_FAILURE;
        return h->status;
    }
    return 0;
}

static CapStr *cap_wall_clock_read(CapHost *h) {
    cap_host_kind(h, CAP_HK_WALL_CLOCK);
    if (h->status) return NULL;
#if defined(__linux__)
    int64_t now = cap_host_clock_ms(CLOCK_REALTIME);
    if (now < 0) return NULL;
    return cap_int_to_str(now);
#else
    return NULL;
#endif
}

/* The display endpoint is resolved here, by the issuer, from the session
   ($WAYLAND_DISPLAY, relative to $XDG_RUNTIME_DIR unless absolute). Only main
   and tests may call the issuer (checker rule), so library code cannot choose
   an endpoint or read the environment. */
static CapHost *cap_host_display(void) {
#if defined(__linux__)
    const char *name = getenv("WAYLAND_DISPLAY");
    if (!name || !*name) name = "wayland-0";
    char path[sizeof(((struct sockaddr_un *)0)->sun_path)];
    int n;
    if (name[0] == '/') {
        n = snprintf(path, sizeof path, "%s", name);
    } else {
        const char *dir = getenv("XDG_RUNTIME_DIR");
        if (!dir || dir[0] != '/') return NULL;
        n = snprintf(path, sizeof path, "%s/%s", dir, name);
    }
    if (n <= 0 || (size_t)n >= sizeof path) return NULL;
    int fd = socket(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0);
    if (fd < 0) return NULL;
    struct sockaddr_un addr;
    memset(&addr, 0, sizeof addr);
    addr.sun_family = AF_UNIX;
    memcpy(addr.sun_path, path, (size_t)n + 1);
    int r;
    do { r = connect(fd, (struct sockaddr *)&addr, sizeof addr); } while (r != 0 && errno == EINTR);
    if (r != 0) { close(fd); return NULL; }
    int fl = fcntl(fd, F_GETFL);
    if (fl < 0 || fcntl(fd, F_SETFL, fl | O_NONBLOCK) != 0) { close(fd); return NULL; }
    CapHost *h = cap_host_new(CAP_HK_DISPLAY);
    h->fd = fd;
    return h;
#else
    return NULL;
#endif
}

static int64_t cap_host_errno(int e) {
    if (e == EPIPE || e == ECONNRESET || e == ENOTCONN) return CAP_HE_PEER_CLOSED;
    if (e == ENOMEM || e == ENOBUFS || e == EMFILE || e == ENFILE) return CAP_HE_RESOURCE_EXHAUSTED;
    return CAP_HE_PLATFORM_FAILURE;
}

/* Wait until fd is ready or the absolute deadline passes: 1 ready, or a negative HostError. */
static int64_t cap_host_wait(int fd, short events, int64_t deadline) {
    for (;;) {
        int64_t now = cap_host_mono_ms();
        if (now < 0) return now;
        if (now >= deadline) return CAP_HE_TIMED_OUT;
        struct pollfd p = { fd, events, 0 };
        int r = poll(&p, 1, (int)(deadline - now));
        if (r < 0 && errno == EINTR) continue;
        if (r < 0) return cap_host_errno(errno);
        if (r == 0) return CAP_HE_TIMED_OUT;
        if (p.revents & POLLNVAL) return CAP_HE_PLATFORM_FAILURE;
        if (p.revents & events) return 1;
        if (p.revents & (POLLHUP | POLLERR)) return CAP_HE_PEER_CLOSED;
    }
}

static int64_t cap_host_deadline(int64_t timeout_ms) {
    if (timeout_ms < 0 || timeout_ms > CAP_HOST_MAX_TIMEOUT_MS) return CAP_HE_INVALID_ARGUMENT;
    int64_t now = cap_host_mono_ms();
    return now < 0 ? now : now + timeout_ms;
}

/* Send all of data, attaching shm's descriptor to the first sendmsg that makes
   progress. Either every byte is sent (0), or the connection is poisoned and a
   HostError returned: partial bytes and committed descriptors are never resent,
   because the connection can no longer be used. */
static int64_t cap_display_send(CapHost *c, CapStr *data, CapHost *shm, int64_t timeout_ms) {
    cap_host_kind(c, CAP_HK_DISPLAY);
    if (c->status) return c->status;
    if (shm) { cap_host_kind(shm, CAP_HK_SHM); if (shm->status || shm->fd < 0) return CAP_HE_INVALID_CAPABILITY; }
    if (data->len <= 0 || data->len > CAP_HOST_MAX_SEND) return CAP_HE_LIMIT_EXCEEDED;
    int64_t deadline = cap_host_deadline(timeout_ms);
    if (deadline < 0) return deadline;
#if defined(__linux__)
    int64_t off = 0;
    bool fd_sent = (shm == NULL);
    while (off < data->len) {
        struct iovec iov = { data->data + off, (size_t)(data->len - off) };
        struct msghdr m;
        memset(&m, 0, sizeof m);
        m.msg_iov = &iov; m.msg_iovlen = 1;
        union { char buf[CMSG_SPACE(sizeof(int))]; struct cmsghdr align; } ctl;
        if (!fd_sent) {
            memset(&ctl, 0, sizeof ctl);
            m.msg_control = ctl.buf; m.msg_controllen = sizeof ctl.buf;
            struct cmsghdr *cm = CMSG_FIRSTHDR(&m);
            cm->cmsg_level = SOL_SOCKET; cm->cmsg_type = SCM_RIGHTS; cm->cmsg_len = CMSG_LEN(sizeof(int));
            memcpy(CMSG_DATA(cm), &shm->fd, sizeof(int));
        }
        ssize_t r = sendmsg(c->fd, &m, MSG_NOSIGNAL | MSG_DONTWAIT);
        if (r > 0) { off += r; fd_sent = true; continue; }
        if (r == 0) { cap_host_poison(c, CAP_HE_PLATFORM_FAILURE); return c->status; }
        if (errno == EINTR) continue;
        if (errno == EAGAIN || errno == EWOULDBLOCK) {
            int64_t w = cap_host_wait(c->fd, POLLOUT, deadline);
            if (w < 0) { cap_host_poison(c, w); return c->status; }
            continue;
        }
        cap_host_poison(c, cap_host_errno(errno));
        return c->status;
    }
    return 0;
#else
    return CAP_HE_UNSUPPORTED;
#endif
}

/* Receive up to max_bytes: the bytes (untrusted), "" if none arrived before the
   timeout, or none once the peer has closed or the connection is poisoned
   (display_status() says why). A descriptor from the peer is a protocol
   violation, closed with the connection poisoned, unless display_expect_fd()
   announced it: then exactly one descriptor, arriving while none is held, is
   kept (close-on-exec, never visible to the program) for display_read_fd(). */
static CapStr *cap_display_receive(CapHost *c, int64_t max_bytes, int64_t timeout_ms) {
    cap_host_kind(c, CAP_HK_DISPLAY);
    if (c->status) return NULL;
    if (max_bytes <= 0 || max_bytes > CAP_HOST_MAX_RECEIVE) { cap_host_poison(c, CAP_HE_LIMIT_EXCEEDED); return NULL; }
    int64_t deadline = cap_host_deadline(timeout_ms);
    if (deadline < 0) { cap_host_poison(c, deadline); return NULL; }
#if defined(__linux__)
    CapStr *out = (CapStr *)cap_alloc_atomic(cap_rt_checked_string_bytes(max_bytes, 1, 1, 0));
    for (;;) {
        struct iovec iov = { out->data, (size_t)max_bytes };
        struct msghdr m;
        memset(&m, 0, sizeof m);
        union { char buf[CMSG_SPACE(sizeof(int) * 28)]; struct cmsghdr align; } ctl;
        m.msg_iov = &iov; m.msg_iovlen = 1;
        m.msg_control = ctl.buf; m.msg_controllen = sizeof ctl.buf;
        ssize_t r = recvmsg(c->fd, &m, MSG_DONTWAIT | MSG_CMSG_CLOEXEC);
        if (r < 0 && errno == EINTR) continue;
        if (r < 0 && (errno == EAGAIN || errno == EWOULDBLOCK)) {
            if (timeout_ms == 0) { out->len = 0; out->data[0] = 0; return out; }
            int64_t w = cap_host_wait(c->fd, POLLIN, deadline);
            if (w == CAP_HE_TIMED_OUT) { out->len = 0; out->data[0] = 0; return out; }
            if (w < 0) { cap_host_poison(c, w); return NULL; }
            continue;
        }
        if (r < 0) { cap_host_poison(c, cap_host_errno(errno)); return NULL; }
        size_t nfds = 0;
        int first = -1;
        for (struct cmsghdr *cm = CMSG_FIRSTHDR(&m); cm; cm = CMSG_NXTHDR(&m, cm)) {
            if (cm->cmsg_level == SOL_SOCKET && cm->cmsg_type == SCM_RIGHTS) {
                size_t k = (cm->cmsg_len - CMSG_LEN(0)) / sizeof(int);
                for (size_t i = 0; i < k; i++) {
                    int fd; memcpy(&fd, CMSG_DATA(cm) + i * sizeof(int), sizeof fd);
                    if (nfds == 0) first = fd; else close(fd);
                    nfds++;
                }
            }
        }
        /* Keep it only if announced, alone, and nothing is held; else fail closed. */
        bool keep = nfds == 1 && c->expect_fd && c->held_fd < 0 && !(m.msg_flags & (MSG_CTRUNC | MSG_TRUNC));
        if (nfds > 0 && !keep) { close(first); first = -1; }
        if ((nfds > 0 && !keep) || (m.msg_flags & (MSG_CTRUNC | MSG_TRUNC))) { cap_host_poison(c, CAP_HE_PROTOCOL_VIOLATION); return NULL; }
        if (keep) { c->held_fd = first; c->expect_fd = false; }
        if (r == 0) { cap_host_poison(c, CAP_HE_PEER_CLOSED); return NULL; }
        out->len = r;
        out->data[r] = 0;
        return out;
    }
#else
    cap_host_poison(c, CAP_HE_UNSUPPORTED);
    return NULL;
#endif
}

static int64_t cap_display_status(CapHost *c) { cap_host_kind(c, CAP_HK_DISPLAY); return c->status; }

/* Announce that the peer will send one descriptor (for example the keymap of
   wl_keyboard.keymap): 0, the connection's status if it is poisoned or closed,
   or HOST_INVALID_ARGUMENT if one is already expected or held. */
static int64_t cap_display_expect_fd(CapHost *c) {
    cap_host_kind(c, CAP_HK_DISPLAY);
    if (c->status) return c->status;
    if (c->expect_fd || c->held_fd >= 0) return CAP_HE_INVALID_ARGUMENT;
    c->expect_fd = true;
    return 0;
}

/* The first size bytes (0 <= size <= max <= 2^20) of the held descriptor, read
   with pread from offset 0, as untrusted bytes. The descriptor is closed exactly
   once, on every path that has one. none if no descriptor is held (connection
   not poisoned), or if size/max are out of range (HOST_LIMIT_EXCEEDED) or the
   descriptor is not a regular file of at least size bytes, or a read fails or
   ends early (HOST_PROTOCOL_VIOLATION; a pipe or socket is refused, never read,
   so this never blocks). */
static CapStr *cap_display_read_fd(CapHost *c, int64_t size, int64_t max) {
    cap_host_kind(c, CAP_HK_DISPLAY);
    if (c->status || c->held_fd < 0) return NULL;
    int fd = c->held_fd;
    c->held_fd = -1;
    if (max <= 0 || max > CAP_HOST_MAX_RECEIVE || size < 0 || size > max) {
        close(fd);
        cap_host_poison(c, CAP_HE_LIMIT_EXCEEDED);
        return NULL;
    }
    struct stat st;
    if (fstat(fd, &st) != 0 || !S_ISREG(st.st_mode) || st.st_size < size) {
        close(fd);
        cap_host_poison(c, CAP_HE_PROTOCOL_VIOLATION);
        return NULL;
    }
    CapStr *out = (CapStr *)cap_alloc_atomic(cap_rt_checked_string_bytes(size, 1, 1, 0));
    int64_t got = 0;
    while (got < size) {
        ssize_t r = pread(fd, out->data + got, (size_t)(size - got), (off_t)got);
        if (r < 0 && errno == EINTR) continue;
        if (r <= 0) {
            close(fd);
            cap_host_poison(c, CAP_HE_PROTOCOL_VIOLATION);
            return NULL;
        }
        got += r;
    }
    close(fd);
    out->len = size;
    out->data[size] = 0;
    return out;
}

static CapHost *cap_host_shm(int64_t ceiling) {
#if defined(__linux__)
    if (ceiling <= 0 || ceiling > CAP_HOST_MAX_SHM) return NULL;
    CapHost *h = cap_host_new(CAP_HK_SHM_AUTH);
    h->size = ceiling; h->live = 0;
    return h;
#else
    (void)ceiling;
    return NULL;
#endif
}

/* An anonymous, sealed (no grow, no shrink) backing object of exactly n bytes. */
static CapHost *cap_shm_create(CapHost *a, int64_t n) {
    cap_host_kind(a, CAP_HK_SHM_AUTH);
    if (a->status || n <= 0 || n > a->size - a->live) return NULL;
#if defined(__linux__)
    int fd = (int)syscall(SYS_memfd_create, "capstan-shm", 0x0001U /* MFD_CLOEXEC */ | 0x0002U /* MFD_ALLOW_SEALING */);
    if (fd < 0) return NULL;
    int r;
    do { r = ftruncate(fd, (off_t)n); } while (r != 0 && errno == EINTR);
    if (r != 0 || fcntl(fd, 1033 /* F_ADD_SEALS */, 0x0002 | 0x0004 | 0x0001 /* SHRINK|GROW|SEAL */) != 0) { close(fd); return NULL; }
    CapHost *h = cap_host_new(CAP_HK_SHM);
    h->fd = fd; h->size = n; h->auth = a;
    a->live += n;
    return h;
#else
    return NULL;
#endif
}

/* Write px[first .. first+count) as 32-bit little-endian words (Wayland
   ARGB8888 on little-endian targets) at byte offset `offset`: 0 or a HostError. */
static int64_t cap_shm_write_pixels(CapHost *m, int64_t offset, CapList *px, int64_t first, int64_t count) {
    cap_host_kind(m, CAP_HK_SHM);
    if (m->status || m->fd < 0) return CAP_HE_INVALID_CAPABILITY;
    if (offset < 0 || first < 0 || count <= 0 || first > px->len || count > px->len - first) return CAP_HE_INVALID_ARGUMENT;
    if (count > m->size / 4 || offset > m->size - count * 4) return CAP_HE_LIMIT_EXCEEDED;
#if defined(__linux__)
    unsigned char buf[16384];
    int64_t done = 0;
    while (done < count) {
        int64_t k = count - done;
        if (k > (int64_t)(sizeof buf / 4)) k = (int64_t)(sizeof buf / 4);
        for (int64_t i = 0; i < k; i++) {
            uint32_t v = (uint32_t)px->items[first + done + i].i;
            buf[i * 4] = (unsigned char)v; buf[i * 4 + 1] = (unsigned char)(v >> 8);
            buf[i * 4 + 2] = (unsigned char)(v >> 16); buf[i * 4 + 3] = (unsigned char)(v >> 24);
        }
        size_t want = (size_t)k * 4, put = 0;
        while (put < want) {
            ssize_t r = pwrite(m->fd, buf + put, want - put, (off_t)(offset + done * 4 + (int64_t)put));
            if (r < 0 && errno == EINTR) continue;
            if (r <= 0) return r < 0 ? cap_host_errno(errno) : CAP_HE_PLATFORM_FAILURE;
            put += (size_t)r;
        }
        done += k;
    }
    return 0;
#else
    return CAP_HE_UNSUPPORTED;
#endif
}

/* ------------------------------------------------------------------ */
/* Directory capabilities (std/fs, STDLIB-V06 P1)                        */
/* ------------------------------------------------------------------ */
/* A Directory is a descriptor of one directory plus its rights. Every
   operation names a file relative to it, resolved beneath it with no symlink,
   magic link or mount crossing. A sub-directory capability carries at most its
   parent's rights, and closing a Directory revokes every Directory made from
   it. The last error of a call that returns none is kept in the handle for
   dir_error().

   Linux: the descriptor is O_PATH and the kernel resolves each name in one
   call (openat2, RESOLVE_BENEATH | RESOLVE_NO_SYMLINKS | RESOLVE_NO_MAGICLINKS
   | RESOLVE_NO_XDEV); without openat2 the operations fail closed with
   UNSUPPORTED.

   macOS, which has neither openat2 nor O_PATH: the descriptor is
   O_RDONLY | O_DIRECTORY and cap_fs_walk resolves a name one component at a
   time, each with openat(.., O_NOFOLLOW) on the descriptor of the one before.
   The confinement argument is beside cap_fs_walk. CAP_FS_FORCE_WALK selects
   the same code on Linux, which is how tests/fs/fs_ops.py exercises it there.

   Elsewhere host_directory gives none. */
#define CAP_FS_READ    1
#define CAP_FS_WRITE   2
#define CAP_FS_CREATE  4
#define CAP_FS_LIST    8
#define CAP_HE_FS_DENIED       (-20)
#define CAP_HE_FS_NOT_FOUND    (-21)
#define CAP_HE_FS_EXISTS       (-22)
#define CAP_HE_FS_NOT_REGULAR  (-23)
#define CAP_FS_MAX_LIST        (1 << 20)

/* The rights a literal such as "read,write" names, or -1 if it names none or
   something else (the checker makes that unreachable). */
static int64_t cap_fs_rights(CapStr *r) {
    int64_t bits = 0, start = 0;
    for (int64_t i = 0; i <= r->len; i++) {
        if (i == r->len || r->data[i] == ',') {
            int64_t n = i - start;
            const char *w = r->data + start;
            if (n == 4 && memcmp(w, "read", 4) == 0) bits |= CAP_FS_READ;
            else if (n == 5 && memcmp(w, "write", 5) == 0) bits |= CAP_FS_WRITE;
            else if (n == 6 && memcmp(w, "create", 6) == 0) bits |= CAP_FS_CREATE;
            else if (n == 4 && memcmp(w, "list", 4) == 0) bits |= CAP_FS_LIST;
            else return -1;
            start = i + 1;
        }
    }
    return bits;
}

/* 0 if d and every Directory it was made from are open; otherwise the error. */
static int64_t cap_dir_live(CapHost *d) {
    cap_host_kind(d, CAP_HK_DIR);
    for (CapHost *h = d; h; h = h->auth) {
        if (h->status) return CAP_HE_INVALID_CAPABILITY;
        if (h->fd < 0) return CAP_HE_INVALID_CAPABILITY;
    }
    return 0;
}

/* Record err as d's last error and return it. */
static int64_t cap_dir_fail(CapHost *d, int64_t err) { d->live = err; return err; }

static int64_t cap_dir_errno(int e) {
    if (e == ENOENT || e == ENOTDIR) return CAP_HE_FS_NOT_FOUND;
    if (e == EEXIST || e == ENOTEMPTY) return CAP_HE_FS_EXISTS;
    if (e == EACCES || e == EPERM || e == EROFS) return CAP_HE_FS_DENIED;
    if (e == ELOOP || e == EXDEV || e == EAGAIN) return CAP_HE_FS_DENIED;   /* refused resolution */
    if (e == ENOSYS || e == EOPNOTSUPP) return CAP_HE_UNSUPPORTED;
    if (e == EFBIG || e == ENOSPC || e == EDQUOT || e == ENAMETOOLONG) return CAP_HE_LIMIT_EXCEEDED;
    return CAP_HE_PLATFORM_FAILURE;
}

#if (defined(__APPLE__) || (defined(__linux__) && defined(CAP_FS_FORCE_WALK))) && defined(O_NOFOLLOW) && defined(O_DIRECTORY) && defined(AT_SYMLINK_NOFOLLOW)
#define CAP_FS_SUPPORTED 1
#define CAP_FS_WALK 1
/* A Directory's own descriptor: readable, because there is no O_PATH. */
#define CAP_FS_DIR_FLAGS (O_RDONLY | O_DIRECTORY | O_CLOEXEC)
#ifndef NAME_MAX
#define NAME_MAX 255
#endif

/* Open path beneath the directory descriptor base, one component at a time.

   Confinement. The caller has checked path with cap_workspace_components_ok,
   and the loop checks again: path is not absolute and no component is empty,
   "." or "..". Each component is one name with no '/', opened with
   openat(previous descriptor, name, O_NOFOLLOW): the kernel looks that one
   name up in the directory the previous descriptor pins, and refuses it if it
   is a symlink. A component that is not the last is opened O_DIRECTORY, so the
   next lookup starts from a real directory that is an entry of the one before.
   By induction every descriptor the walk holds is base or a descendant of base
   reached through directory entries only: no step can go up (no ".."), start
   again from the root (no absolute path, no symlink) or be redirected (no
   symlink at any component, the last included). Nothing is resolved from a
   path string twice, so replacing a component with a symlink during the walk
   makes that step fail (ELOOP) instead of being followed; the check and the
   use are the same system call. With same_dev, a component on another device
   than base is refused (EXDEV), as RESOLVE_NO_XDEV does.

   As with RESOLVE_BENEATH, a directory that another process moves out of the
   tree while a descriptor to it is held is still reached through that
   descriptor; with no ".." component that gives access to what the directory
   holds and to nothing above it.

   flags are those of the last component; O_NOFOLLOW and O_CLOEXEC are always
   added. -1 and errno on failure: ELOOP for a symlink at any component,
   whatever the kernel reported for it. base stays open. */
static int cap_fs_walk(int base, const char *path, int flags, bool same_dev) {
    struct stat root, st;
    if (fstat(base, &root) != 0) return -1;
    if (!S_ISDIR(root.st_mode)) { errno = ENOTDIR; return -1; }
    int cur = base;
    const char *p = path;
    for (;;) {
        const char *slash = strchr(p, '/');
        size_t n = slash ? (size_t)(slash - p) : strlen(p);
        char seg[NAME_MAX + 1];
        int e = 0;
        if (n == 0 || (n == 1 && p[0] == '.') || (n == 2 && p[0] == '.' && p[1] == '.')) e = EINVAL;
        else if (n > NAME_MAX) e = ENAMETOOLONG;
        if (e) { if (cur != base) close(cur); errno = e; return -1; }
        memcpy(seg, p, n);
        seg[n] = 0;
        int fd = openat(cur, seg, (slash ? (O_RDONLY | O_DIRECTORY) : flags) | O_NOFOLLOW | O_CLOEXEC);
        if (fd < 0) {
            /* Kernels disagree on the error for a refused symlink (ELOOP, EMLINK,
               or ENOTDIR with O_DIRECTORY); report one. This lstat only chooses
               the error code of a step that has already failed. */
            e = errno;
            if (fstatat(cur, seg, &st, AT_SYMLINK_NOFOLLOW) == 0 && S_ISLNK(st.st_mode)) e = ELOOP;
        } else if (fstat(fd, &st) != 0) {
            e = errno; close(fd); fd = -1;
        } else if (same_dev && st.st_dev != root.st_dev) {
            e = EXDEV; close(fd); fd = -1;
        } else if (slash && !S_ISDIR(st.st_mode)) {
            e = ENOTDIR; close(fd); fd = -1;
        }
        if (cur != base) close(cur);
        if (fd < 0) { errno = e; return -1; }
        if (!slash) return fd;
        cur = fd;
        p = slash + 1;
    }
}

/* Open rel (a validated relative path, or "" for d itself) beneath d. */
static int cap_dir_open_beneath(CapHost *d, CapStr *rel, int flags) {
    if (rel->len == 0) return openat(d->fd, ".", flags | O_NOFOLLOW | O_CLOEXEC);
    return cap_fs_walk(d->fd, rel->data, flags, true);
}

/* Split rel into its directory part (opened beneath d, O_RDONLY|O_DIRECTORY,
   so it can be fsynced) and its last segment. -1 and errno on failure. */
static int cap_dir_open_parent(CapHost *d, CapStr *rel, const char **name) {
    int64_t cut = -1;
    for (int64_t i = 0; i < rel->len; i++) if (rel->data[i] == '/') cut = i;
    *name = rel->data + cut + 1;
    if (cut < 0) return openat(d->fd, ".", O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC);
    CapStr *dir = cap_str_new(rel->data, cut);
    return cap_fs_walk(d->fd, dir->data, O_RDONLY | O_DIRECTORY, true);
}

/* The descriptor of the absolute directory root, which must hold no symlink,
   "." or ".." component (on macOS /tmp and /var are symlinks: name
   /private/tmp), or -1. Mount points may be crossed on the way to a root, as
   on Linux. */
static int64_t cap_fs_open_root(CapStr *root) {
    if (!cap_workspace_components_ok(root, true)) return -1;
    int slash = open("/", CAP_FS_DIR_FLAGS);
    if (slash < 0) return -1;
    if (root->len == 1) return slash;
    int fd = cap_fs_walk(slash, root->data + 1, O_RDONLY | O_DIRECTORY, false);
    close(slash);
    return fd < 0 ? -1 : (int64_t)fd;
}
#elif defined(__linux__) && defined(O_PATH) && defined(CAP_RESOLVE_BENEATH) && defined(CAP_RESOLVE_NO_SYMLINKS) && defined(CAP_RESOLVE_NO_XDEV)
#define CAP_FS_SUPPORTED 1
#define CAP_FS_DIR_FLAGS (O_PATH | O_DIRECTORY | O_CLOEXEC)
#define CAP_FS_RESOLVE (CAP_RESOLVE_BENEATH | CAP_RESOLVE_NO_SYMLINKS | CAP_RESOLVE_NO_MAGICLINKS | CAP_RESOLVE_NO_XDEV)

/* Open rel (a validated relative path, or "" for d itself) beneath d. */
static int cap_dir_open_beneath(CapHost *d, CapStr *rel, uint64_t flags) {
    if (rel->len == 0) return cap_openat2_checked(d->fd, ".", flags, CAP_FS_RESOLVE);
    return cap_openat2_checked(d->fd, rel->data, flags, CAP_FS_RESOLVE);
}

/* Split rel into its directory part (opened beneath d, O_RDONLY|O_DIRECTORY,
   so it can be fsynced) and its last segment. -1 and errno on failure. */
static int cap_dir_open_parent(CapHost *d, CapStr *rel, const char **name) {
    int64_t cut = -1;
    for (int64_t i = 0; i < rel->len; i++) if (rel->data[i] == '/') cut = i;
    *name = rel->data + cut + 1;
    if (cut < 0) return cap_openat2_checked(d->fd, ".", O_RDONLY | O_DIRECTORY | O_CLOEXEC, CAP_FS_RESOLVE);
    CapStr *dir = cap_str_new(rel->data, cut);
    /* RESOLVE_NO_SYMLINKS refuses a symlink at every component, the last included (ELOOP). */
    return cap_openat2_checked(d->fd, dir->data, O_RDONLY | O_DIRECTORY | O_CLOEXEC, CAP_FS_RESOLVE);
}

static int64_t cap_fs_open_root(CapStr *root) { return cap_workspace_open(root); }
#endif

static CapHost *cap_host_directory(CapStr *root, CapStr *rights) {
#if defined(CAP_FS_SUPPORTED)
    int64_t bits = cap_fs_rights(rights);
    if (bits <= 0) return NULL;
    int64_t fd = cap_fs_open_root(root);
    if (fd < 0) return NULL;
    CapHost *h = cap_host_new(CAP_HK_DIR);
    h->fd = (int)fd; h->size = bits; h->live = 0;
    return h;
#else
    (void)root; (void)rights;
    return NULL;
#endif
}

/* The error of d's last failed operation, 0 if none failed, or d's own error. */
static int64_t cap_dir_error(CapHost *d) {
    int64_t live = cap_dir_live(d);
    return live ? live : d->live;
}

static CapHost *cap_dir_sub(CapHost *d, CapStr *rel, CapStr *rights) {
    if (cap_dir_live(d)) { cap_dir_fail(d, CAP_HE_INVALID_CAPABILITY); return NULL; }
    int64_t bits = cap_fs_rights(rights);
    if (bits <= 0) { cap_dir_fail(d, CAP_HE_INVALID_ARGUMENT); return NULL; }
    if ((bits & ~d->size) != 0) { cap_dir_fail(d, CAP_HE_FS_DENIED); return NULL; }   /* attenuate only */
    if (!cap_workspace_components_ok(rel, false)) { cap_dir_fail(d, CAP_HE_INVALID_ARGUMENT); return NULL; }
#if defined(CAP_FS_SUPPORTED)
    int fd = cap_dir_open_beneath(d, rel, CAP_FS_DIR_FLAGS);
    if (fd < 0) { cap_dir_fail(d, cap_dir_errno(errno)); return NULL; }
    CapHost *h = cap_host_new(CAP_HK_DIR);
    h->fd = fd; h->size = bits; h->live = 0; h->auth = d;
    d->live = 0;
    return h;
#else
    cap_dir_fail(d, CAP_HE_UNSUPPORTED);
    return NULL;
#endif
}

/* The bytes of the regular file rel beneath d, at most max of them, or none
   (dir_error says why). FIFOs, devices, sockets, directories, symlinks and
   files with more than one link are refused, never read, so a read cannot
   block on a writer (STDLIB-V06 finding 11). */
static CapStr *cap_dir_read(CapHost *d, CapStr *rel, int64_t max, int64_t loc) {
    if (CAP_UNLIKELY(max < 0 || max > CAP_READ_FILE_MAX_BYTES))
        cap_panic("dir_read() limit outside 0..2^30", "CWE-789", loc);
    if (cap_dir_live(d)) { cap_dir_fail(d, CAP_HE_INVALID_CAPABILITY); return NULL; }
    if (!(d->size & CAP_FS_READ)) { cap_dir_fail(d, CAP_HE_FS_DENIED); return NULL; }
    if (!cap_workspace_components_ok(rel, false)) { cap_dir_fail(d, CAP_HE_INVALID_ARGUMENT); return NULL; }
#if defined(CAP_FS_SUPPORTED)
    int fd = cap_dir_open_beneath(d, rel, O_RDONLY | O_NONBLOCK | O_NOCTTY | O_CLOEXEC | O_NOFOLLOW);
    if (fd < 0) { cap_dir_fail(d, cap_dir_errno(errno)); return NULL; }
    struct stat st;
    if (fstat(fd, &st) != 0) { close(fd); cap_dir_fail(d, CAP_HE_PLATFORM_FAILURE); return NULL; }
#if defined(CAP_FS_WALK)
    /* The descriptor the walk opened is the one that is read: nothing is
       resolved a second time. */
    if (!S_ISREG(st.st_mode) || st.st_nlink != 1) { close(fd); cap_dir_fail(d, CAP_HE_FS_NOT_REGULAR); return NULL; }
    if (st.st_size > max) { close(fd); cap_dir_fail(d, CAP_HE_LIMIT_EXCEEDED); return NULL; }
    CapStr *got = cap_read_pinned_fd(fd, max);
#else
    close(fd);
    if (!S_ISREG(st.st_mode) || st.st_nlink != 1) { cap_dir_fail(d, CAP_HE_FS_NOT_REGULAR); return NULL; }
    if (st.st_size > max) { cap_dir_fail(d, CAP_HE_LIMIT_EXCEEDED); return NULL; }
    /* The read itself is workspace_read_file's: the inode is pinned and must not
       change while it is read. */
    CapStr *got = cap_workspace_read_file(d->fd, rel, max, loc);
#endif
    if (!got) { cap_dir_fail(d, CAP_HE_PLATFORM_FAILURE); return NULL; }
    d->live = 0;
    return got;
#else
    cap_dir_fail(d, CAP_HE_UNSUPPORTED);
    return NULL;
#endif
}

#if defined(CAP_FS_SUPPORTED)
/* Write data to a fresh temporary file in the directory pdir, fsync it, and
   give its name in tmp (at least 40 bytes). 0 or an error. */
static int64_t cap_dir_write_temp(int pdir, CapStr *data, mode_t mode, char *tmp) {
    static uint64_t counter = 0;
    int fd = -1;
    for (int attempt = 0; attempt < 16 && fd < 0; attempt++) {
        struct timespec ts;
        clock_gettime(CLOCK_MONOTONIC, &ts);
        snprintf(tmp, 40, ".capstan-%lx-%llx-%x", (unsigned long)getpid(),
                 (unsigned long long)(++counter ^ (uint64_t)ts.tv_nsec), (unsigned)attempt);
        fd = openat(pdir, tmp, O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, mode);
        if (fd < 0 && errno != EEXIST) return cap_dir_errno(errno);
    }
    if (fd < 0) return CAP_HE_FS_EXISTS;
    int64_t done = 0;
    while (done < data->len) {
        ssize_t w = write(fd, data->data + done, (size_t)(data->len - done));
        if (w < 0 && errno == EINTR) continue;
        if (w <= 0) { int e = errno; close(fd); unlinkat(pdir, tmp, 0); return cap_dir_errno(e); }
        done += (int64_t)w;
    }
    if (fsync(fd) != 0) { int e = errno; close(fd); unlinkat(pdir, tmp, 0); return cap_dir_errno(e); }
    if (close(fd) != 0) { int e = errno; unlinkat(pdir, tmp, 0); return cap_dir_errno(e); }
    return 0;
}
#endif

/* Replace (or, with the create right, create) the regular file rel beneath d
   with exactly data: written to a temporary file in the same directory,
   fsynced, renamed over the target, and the directory fsynced. Readers see the
   old content or the new, never part of either. 0 or a negative error. */
static int64_t cap_dir_write(CapHost *d, CapStr *rel, CapStr *data) {
    if (cap_dir_live(d)) return cap_dir_fail(d, CAP_HE_INVALID_CAPABILITY);
    if (!cap_workspace_components_ok(rel, false)) return cap_dir_fail(d, CAP_HE_INVALID_ARGUMENT);
#if defined(CAP_FS_SUPPORTED)
    const char *name;
    int pdir = cap_dir_open_parent(d, rel, &name);
    if (pdir < 0) return cap_dir_fail(d, cap_dir_errno(errno));
    struct stat st;
    mode_t mode = 0644;
    if (fstatat(pdir, name, &st, AT_SYMLINK_NOFOLLOW) == 0) {
        if (!S_ISREG(st.st_mode) || st.st_nlink != 1) { close(pdir); return cap_dir_fail(d, CAP_HE_FS_NOT_REGULAR); }
        if (!(d->size & CAP_FS_WRITE)) { close(pdir); return cap_dir_fail(d, CAP_HE_FS_DENIED); }
        mode = st.st_mode & 0777;
    } else if (errno == ENOENT) {
        if (!(d->size & CAP_FS_CREATE)) { close(pdir); return cap_dir_fail(d, CAP_HE_FS_DENIED); }
    } else {
        int e = errno; close(pdir); return cap_dir_fail(d, cap_dir_errno(e));
    }
    char tmp[40];
    int64_t err = cap_dir_write_temp(pdir, data, mode, tmp);
    if (err) { close(pdir); return cap_dir_fail(d, err); }
    if (renameat(pdir, tmp, pdir, name) != 0) {
        int e = errno; unlinkat(pdir, tmp, 0); close(pdir); return cap_dir_fail(d, cap_dir_errno(e));
    }
    int synced = fsync(pdir);
    close(pdir);
    if (synced != 0) return cap_dir_fail(d, CAP_HE_PLATFORM_FAILURE);
    d->live = 0;
    return 0;
#else
    (void)data;
    return cap_dir_fail(d, CAP_HE_UNSUPPORTED);
#endif
}

/* Create the regular file rel beneath d with exactly data, failing with
   EXISTS if anything is already there: the content is complete before the
   name appears (link of a fsynced temporary, which never replaces). */
static int64_t cap_dir_create(CapHost *d, CapStr *rel, CapStr *data) {
    if (cap_dir_live(d)) return cap_dir_fail(d, CAP_HE_INVALID_CAPABILITY);
    if (!(d->size & CAP_FS_CREATE)) return cap_dir_fail(d, CAP_HE_FS_DENIED);
    if (!cap_workspace_components_ok(rel, false)) return cap_dir_fail(d, CAP_HE_INVALID_ARGUMENT);
#if defined(CAP_FS_SUPPORTED)
    const char *name;
    int pdir = cap_dir_open_parent(d, rel, &name);
    if (pdir < 0) return cap_dir_fail(d, cap_dir_errno(errno));
    char tmp[40];
    int64_t err = cap_dir_write_temp(pdir, data, 0644, tmp);
    if (err) { close(pdir); return cap_dir_fail(d, err); }
    int linked = linkat(pdir, tmp, pdir, name, 0);
    int e = errno;
    unlinkat(pdir, tmp, 0);
    if (linked != 0) { close(pdir); return cap_dir_fail(d, cap_dir_errno(e)); }
    int synced = fsync(pdir);
    close(pdir);
    if (synced != 0) return cap_dir_fail(d, CAP_HE_PLATFORM_FAILURE);
    d->live = 0;
    return 0;
#else
    (void)data;
    return cap_dir_fail(d, CAP_HE_UNSUPPORTED);
#endif
}

/* Make the directory rel beneath d (its parent must exist). */
static int64_t cap_dir_make(CapHost *d, CapStr *rel) {
    if (cap_dir_live(d)) return cap_dir_fail(d, CAP_HE_INVALID_CAPABILITY);
    if (!(d->size & CAP_FS_CREATE)) return cap_dir_fail(d, CAP_HE_FS_DENIED);
    if (!cap_workspace_components_ok(rel, false)) return cap_dir_fail(d, CAP_HE_INVALID_ARGUMENT);
#if defined(CAP_FS_SUPPORTED)
    const char *name;
    int pdir = cap_dir_open_parent(d, rel, &name);
    if (pdir < 0) return cap_dir_fail(d, cap_dir_errno(errno));
    int made = mkdirat(pdir, name, 0755);
    int e = errno;
    if (made == 0) made = fsync(pdir);
    close(pdir);
    if (made != 0) return cap_dir_fail(d, cap_dir_errno(e));
    d->live = 0;
    return 0;
#else
    return cap_dir_fail(d, CAP_HE_UNSUPPORTED);
#endif
}

/* Remove the regular file rel beneath d: never a directory, never recursive. */
static int64_t cap_dir_remove(CapHost *d, CapStr *rel) {
    if (cap_dir_live(d)) return cap_dir_fail(d, CAP_HE_INVALID_CAPABILITY);
    if (!(d->size & CAP_FS_WRITE)) return cap_dir_fail(d, CAP_HE_FS_DENIED);
    if (!cap_workspace_components_ok(rel, false)) return cap_dir_fail(d, CAP_HE_INVALID_ARGUMENT);
#if defined(CAP_FS_SUPPORTED)
    const char *name;
    int pdir = cap_dir_open_parent(d, rel, &name);
    if (pdir < 0) return cap_dir_fail(d, cap_dir_errno(errno));
    struct stat st;
    if (fstatat(pdir, name, &st, AT_SYMLINK_NOFOLLOW) != 0) { int e = errno; close(pdir); return cap_dir_fail(d, cap_dir_errno(e)); }
    if (!S_ISREG(st.st_mode)) { close(pdir); return cap_dir_fail(d, CAP_HE_FS_NOT_REGULAR); }
    int gone = unlinkat(pdir, name, 0);
    int e = errno;
    if (gone == 0) gone = fsync(pdir);
    close(pdir);
    if (gone != 0) return cap_dir_fail(d, cap_dir_errno(e));
    d->live = 0;
    return 0;
#else
    return cap_dir_fail(d, CAP_HE_UNSUPPORTED);
#endif
}

static int cap_dir_name_cmp(const void *a, const void *b) {
    CapStr *x = (CapStr *)((const CapVal *)a)->p, *y = (CapStr *)((const CapVal *)b)->p;
    int64_t n = x->len < y->len ? x->len : y->len;
    int c = memcmp(x->data, y->data, (size_t)n);
    if (c) return c;
    return x->len < y->len ? -1 : (x->len > y->len ? 1 : 0);
}

/* The names in the directory rel beneath d ("" for d itself), sorted by bytes,
   without "." and "..", as untrusted text; none if there are more than max
   (1..2^20) or the listing fails (dir_error says why). */
static CapList *cap_dir_list(CapHost *d, CapStr *rel, int64_t max, int64_t loc) {
    if (CAP_UNLIKELY(max < 1 || max > CAP_FS_MAX_LIST))
        cap_panic("dir_list() limit outside 1..2^20", "CWE-789", loc);
    if (cap_dir_live(d)) { cap_dir_fail(d, CAP_HE_INVALID_CAPABILITY); return NULL; }
    if (!(d->size & CAP_FS_LIST)) { cap_dir_fail(d, CAP_HE_FS_DENIED); return NULL; }
    if (rel->len > 0 && !cap_workspace_components_ok(rel, false)) { cap_dir_fail(d, CAP_HE_INVALID_ARGUMENT); return NULL; }
#if defined(CAP_FS_SUPPORTED)
    int fd = cap_dir_open_beneath(d, rel, O_RDONLY | O_DIRECTORY | O_CLOEXEC);
    if (fd < 0) { cap_dir_fail(d, cap_dir_errno(errno)); return NULL; }
    DIR *dir = fdopendir(fd);
    if (!dir) { int e = errno; close(fd); cap_dir_fail(d, cap_dir_errno(e)); return NULL; }
    /* Names go straight into the managed list, which the collector sees (a
       malloc'd array of managed strings would not keep them alive). */
    CapList *l = cap_list_new();
    struct dirent *ent;
    errno = 0;
    while ((ent = readdir(dir)) != NULL) {
        if (strcmp(ent->d_name, ".") == 0 || strcmp(ent->d_name, "..") == 0) { errno = 0; continue; }
        if (l->len == max) { closedir(dir); cap_dir_fail(d, CAP_HE_LIMIT_EXCEEDED); return NULL; }
        cap_list_push(l, cap_vp(cap_str_new(ent->d_name, (int64_t)strlen(ent->d_name))));
        errno = 0;
    }
    int e = errno;
    closedir(dir);
    if (e) { cap_dir_fail(d, cap_dir_errno(e)); return NULL; }
    if (l->len > 1) qsort(l->items, (size_t)l->len, sizeof *l->items, cap_dir_name_cmp);
    d->live = 0;
    return l;
#else
    cap_dir_fail(d, CAP_HE_UNSUPPORTED);
    return NULL;
#endif
}

/* ------------------------------------------------------------------ */
/* Network clients (net/0.1, docs/proposals/NETWORK-CLIENT-V0.1.md)     */
/* ------------------------------------------------------------------ */
/* Outbound only: nothing here names a local address or waits for inbound
   connections (assumption A2). An authority, issued only in main, binds one
   address (IPv6, or IPv4 through its own issuers) and port, the address class its issuer acknowledged, a
   cumulative byte budget and a live-connection budget. Every wait is bounded
   by a Deadline, an absolute instant on a MonotonicClock, sampled through that
   clock so its regression check applies. Errors poison the connection, which
   closes its descriptor and releases its reservation exactly once. The
   lib/native/rt.cap section "network clients" makes the same decisions. */
#define CAP_HE_PERMISSION_DENIED   (-3)
#define CAP_NET_REFUSED            (-18)
#define CAP_NET_UNREACHABLE        (-19)
#define CAP_NET_MAX_BYTES          ((int64_t)1 << 40)
#define CAP_NET_MAX_LIVE           64
#define CAP_NET_MAX_IO             (1 << 20)
#define CAP_DEADLINE_MAX_MS        600000

static int cap_net_hex(char c) {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    return -1;
}

/* IPv6 in RFC 5952 canonical text only: parsed, printed back canonically, and
   compared, so every address has exactly one accepted spelling. */
static int cap_net_parse_ipv6(CapStr *a, uint8_t out[16]) {
    uint32_t g[8];
    int n = 0, gap = -1;
    int64_t i = 0;
    if (a->len < 2 || a->len > 39) return 0;
    if (a->data[0] == ':') {
        if (a->data[1] != ':') return 0;
        gap = 0; i = 2;
    }
    while (i < a->len) {
        if (n >= 8) return 0;
        int64_t start = i;
        uint32_t v = 0;
        while (i < a->len && i - start < 4 && cap_net_hex(a->data[i]) >= 0) { v = v * 16 + (uint32_t)cap_net_hex(a->data[i]); i++; }
        if (i == start) return 0;
        g[n++] = v;
        if (i == a->len) break;
        if (a->data[i] != ':') return 0;
        i++;
        if (i < a->len && a->data[i] == ':') {
            if (gap >= 0) return 0;
            gap = n; i++;
        } else if (i == a->len) {
            return 0;
        }
    }
    if (gap < 0 ? n != 8 : n > 6) return 0;
    uint32_t full[8];
    int k = 0;
    for (int j = 0; j < 8; j++) {
        if (gap >= 0 && j >= gap && j < gap + 8 - n) full[j] = 0;
        else full[j] = g[k++];
    }
    int best = -1, blen = 1;
    for (int j = 0; j < 8; ) {
        if (full[j] != 0) { j++; continue; }
        int e = j;
        while (e < 8 && full[e] == 0) e++;
        if (e - j > blen) { best = j; blen = e - j; }
        j = e;
    }
    char text[48];
    int t = 0;
    for (int j = 0; j < 8; j++) {
        if (j == best) { text[t++] = ':'; text[t++] = ':'; j += blen - 1; continue; }
        if (j > 0 && j != best + blen) text[t++] = ':';
        int w = snprintf(text + t, sizeof text - (size_t)t, "%x", full[j]);
        if (w < 0 || (size_t)w >= sizeof text - (size_t)t) return 0;   /* cannot happen: 39 bytes at most */
        t += w;
    }
    if ((int64_t)t != a->len || memcmp(text, a->data, (size_t)t) != 0) return 0;
    for (int j = 0; j < 8; j++) { out[2 * j] = (uint8_t)(full[j] >> 8); out[2 * j + 1] = (uint8_t)full[j]; }
    return 1;
}

/* The IPv6 address class: "loopback", "private", "public", or NULL if never
   granted. An allowlist: only ::1, fc00::/7 and 2000::/3 minus the ranges that
   embed or reach IPv4 (Teredo, 6to4; NAT64 and IPv4-mapped are outside 2000::/3),
   are reserved, or are for documentation. */
static const char *cap_net_class6(const uint8_t *v) {
    int zero = 1;
    for (int j = 0; j < 15; j++) if (v[j]) zero = 0;
    if (zero && v[15] == 1) return "loopback";
    /* Metadata and credential services inside fc00::/7 (SINK-TYPES-NETWORK-V0.1 N2):
       fd00:ec2::254 (AWS instance metadata), fd00:ec2::23 (AWS EKS Pod Identity Agent),
       fd20:ce::254 (GCP metadata). */
    static const uint8_t never6[3][16] = {
        { 0xfd, 0x00, 0x0e, 0xc2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0x02, 0x54 },
        { 0xfd, 0x00, 0x0e, 0xc2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0x00, 0x23 },
        { 0xfd, 0x20, 0x00, 0xce, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0x02, 0x54 },
    };
    for (int k = 0; k < 3; k++) if (memcmp(v, never6[k], 16) == 0) return NULL;
    if ((v[0] & 0xfe) == 0xfc) return "private";
    if ((v[0] & 0xe0) != 0x20) return NULL;
    if (v[0] == 0x20 && v[1] == 0x01 && v[2] <= 0x01) return NULL;                /* 2001::/23, Teredo included */
    if (v[0] == 0x20 && v[1] == 0x01 && v[2] == 0x0d && v[3] == 0xb8) return NULL; /* 2001:db8::/32 */
    if (v[0] == 0x20 && v[1] == 0x02) return NULL;                                /* 2002::/16, 6to4 */
    if (v[0] == 0x3f && v[1] == 0xff && v[2] < 0x10) return NULL;                 /* 3fff::/20 */
    return "public";
}

static int64_t cap_net_errno(int e) {
    if (e == ECONNREFUSED) return CAP_NET_REFUSED;
    if (e == ENETUNREACH || e == EHOSTUNREACH) return CAP_NET_UNREACHABLE;
    if (e == ETIMEDOUT) return CAP_HE_TIMED_OUT;
    if (e == ECONNRESET || e == EPIPE || e == ENOTCONN) return CAP_HE_PEER_CLOSED;
    if (e == EACCES || e == EPERM) return CAP_HE_PERMISSION_DENIED;
    if (e == EAFNOSUPPORT || e == EPROTONOSUPPORT || e == ESOCKTNOSUPPORT || e == ENOSYS) return CAP_HE_UNSUPPORTED;
    if (e == ENOMEM || e == ENOBUFS || e == EMFILE || e == ENFILE || e == EADDRNOTAVAIL) return CAP_HE_RESOURCE_EXHAUSTED;
    if (e == EMSGSIZE) return CAP_HE_LIMIT_EXCEEDED;
    return CAP_HE_PLATFORM_FAILURE;
}

static CapHost *cap_deadline_after(CapHost *clock, int64_t ms) {
    cap_host_kind(clock, CAP_HK_CLOCK);
    CapHost *d = cap_host_new(CAP_HK_DEADLINE);
    d->auth = clock;
    if (ms < 0 || ms > CAP_DEADLINE_MAX_MS) { d->status = CAP_HE_INVALID_ARGUMENT; return d; }
    int64_t now = cap_clock_now_ms(clock);
    if (now < 0) { d->status = now; return d; }
    d->last_ms = now + ms;
    return d;
}

/* The deadline's clock reading, or a negative HostError if either is invalid. */
static int64_t cap_deadline_now(CapHost *d) {
    cap_host_kind(d, CAP_HK_DEADLINE);
    if (d->status) return d->status;
    return cap_clock_now_ms(d->auth);
}

static int64_t cap_deadline_left_ms(CapHost *d) {
    int64_t now = cap_deadline_now(d);
    if (now < 0) return now;
    return now >= d->last_ms ? 0 : d->last_ms - now;
}

/* Wait for events on fd until the deadline: the revents (events, POLLHUP or
   POLLERR), or a negative HostError. */
static int64_t cap_net_wait(int fd, short events, CapHost *d) {
    for (;;) {
        int64_t now = cap_deadline_now(d);
        if (now < 0) return now;
        if (now >= d->last_ms) return CAP_HE_TIMED_OUT;
        struct pollfd p = { fd, events, 0 };
        int r = poll(&p, 1, (int)(d->last_ms - now));
        if (r < 0 && errno == EINTR) continue;
        if (r < 0) return cap_net_errno(errno);
        if (r == 0) continue;           /* the clock decides, next time round */
        if (p.revents & POLLNVAL) return CAP_HE_PLATFORM_FAILURE;
        if (p.revents & (events | POLLHUP | POLLERR)) return p.revents;
    }
}

/* Issue an authority for one prepared socket address, if its class is the
   reach the issuer acknowledged and the budgets are in range. */
static CapHost *cap_net_grant(int kind, int domain, const void *sa, int salen, const char *cls, CapStr *reach, int64_t max_bytes, int64_t max_live) {
    if (!cls || strlen(cls) != (size_t)reach->len || memcmp(cls, reach->data, (size_t)reach->len) != 0) return NULL;
    if (max_bytes < 1 || max_bytes > CAP_NET_MAX_BYTES || max_live < 1 || max_live > CAP_NET_MAX_LIVE) return NULL;
    CapHost *h = cap_host_new(kind);
    memcpy(h->sa, sa, (size_t)salen);
    h->salen = salen; h->domain = domain; h->size = max_bytes; h->max_live = max_live;
    return h;
}

/* A port: 1..65535 in decimal, no sign, no leading zero; or -1. */
static int64_t cap_net_port(const char *p, int64_t n) {
    if (n < 1 || n > 5 || p[0] == '0') return -1;
    int64_t v = 0;
    for (int64_t i = 0; i < n; i++) {
        if (p[i] < '0' || p[i] > '9') return -1;
        v = v * 10 + (p[i] - '0');
    }
    return v <= 65535 ? v : -1;
}

static CapHost *cap_net_issue6(int kind, CapHost *addr, int64_t max_bytes, int64_t max_live, CapStr *reach) {
    cap_host_kind(addr, CAP_HK_NET_ADDRESS);
#if defined(__linux__)
    if (addr->domain != 6) return NULL;
    struct sockaddr_in6 s6;
    memset(&s6, 0, sizeof s6);
    s6.sin6_family = AF_INET6;
    s6.sin6_port = htons((uint16_t)addr->size);
    memcpy(&s6.sin6_addr, addr->sa, 16);
    return cap_net_grant(kind, AF_INET6, &s6, (int)sizeof s6, cap_net_class6(addr->sa), reach, max_bytes, max_live);
#else
    (void)kind; (void)max_bytes; (void)max_live; (void)reach;
    return NULL;
#endif
}

static CapHost *cap_host_tcp(CapHost *addr, int64_t max_bytes, int64_t max_live, CapStr *reach) {
    return cap_net_issue6(CAP_HK_TCP_AUTH, addr, max_bytes, max_live, reach);
}

/* IPv4 exists only in a build that asks for it (capstanc --net-ipv4, which
   defines CAPSTAN_NET_IPV4 in the generated C): Schooner allows no IPv4 in any
   form (David, 7 December 2026), and IPv4 is kept only as Aldis's opt-in outer
   transport on stock phones. Without it, nothing below exists, and no other code
   here names AF_INET: every socket's family comes from its authority. */
#if defined(CAPSTAN_NET_IPV4)
/* Strict dotted-quad IPv4: four decimal octets 0..255, no leading zeros, no
   other characters. 1 and out[0..3] on success, 0 otherwise. */
static int cap_net4_parse(CapStr *a, uint8_t out[16]) {
    int64_t i = 0;
    for (int part = 0; part < 4; part++) {
        if (part > 0) { if (i >= a->len || a->data[i] != '.') return 0; i++; }
        int64_t start = i;
        uint32_t o = 0;
        while (i < a->len && a->data[i] >= '0' && a->data[i] <= '9' && i - start < 3) { o = o * 10 + (uint32_t)(a->data[i] - '0'); i++; }
        if (i == start || o > 255 || (i - start > 1 && a->data[start] == '0')) return 0;
        out[part] = (uint8_t)o;
    }
    return i == a->len;
}

static const char *cap_net4_class(const uint8_t *v) {
    uint32_t a = v[0], b = v[1], c = v[2], d = v[3];
    /* 100.100.100.200 (Alibaba Cloud) and 168.63.129.16 (Azure host endpoint): metadata
       services inside granted classes (SINK-TYPES-NETWORK-V0.1 N2). */
    if ((a == 100 && b == 100 && c == 100 && d == 200) || (a == 168 && b == 63 && c == 129 && d == 16)) return NULL;
    if (a == 127) return "loopback";
    if (a == 10 || (a == 172 && b >= 16 && b <= 31) || (a == 192 && b == 168) || (a == 100 && b >= 64 && b <= 127)) return "private";
    if (a == 0 || a >= 224 || (a == 169 && b == 254) || (a == 192 && b == 0 && (c == 0 || c == 2))
        || (a == 198 && (b == 18 || b == 19)) || (a == 198 && b == 51 && c == 100) || (a == 203 && b == 0 && c == 113)) return NULL;
    return "public";
}

static CapHost *cap_net4_issue(int kind, CapHost *addr, int64_t max_bytes, int64_t max_live, CapStr *reach) {
    cap_host_kind(addr, CAP_HK_NET_ADDRESS);
#if defined(__linux__)
    if (addr->domain != 4) return NULL;
    struct sockaddr_in s4;
    memset(&s4, 0, sizeof s4);
    s4.sin_family = AF_INET;
    s4.sin_port = htons((uint16_t)addr->size);
    memcpy(&s4.sin_addr, addr->sa, 4);
    return cap_net_grant(kind, AF_INET, &s4, (int)sizeof s4, cap_net4_class(addr->sa), reach, max_bytes, max_live);
#else
    (void)kind; (void)max_bytes; (void)max_live; (void)reach;
    return NULL;
#endif
}

static CapHost *cap_host_tcp4(CapHost *addr, int64_t max_bytes, int64_t max_live, CapStr *reach) {
    return cap_net4_issue(CAP_HK_TCP_AUTH, addr, max_bytes, max_live, reach);
}
#endif

/* A NetAddress (docs/proposals/SINK-TYPES-NETWORK-V0.1.md): "[" canonical IPv6 "]:" port, or,
   in a --net-ipv4 build, a dotted quad ":" port; NULL if the text is anything else or the
   address is in no class (never granted). It holds the address bytes and the port, not a socket
   address: the issuer builds that, so a NetAddress means the same on every platform. */
static CapHost *cap_net_address_text(const char *p, int64_t n) {
    uint8_t v[16];
    memset(v, 0, sizeof v);
    int family = 0;
    int64_t port = -1;
    if (n > 0 && p[0] == '[') {
        int64_t close = -1;
        for (int64_t i = 1; i < n && close < 0; i++) if (p[i] == ']') close = i;
        if (close < 0 || close + 1 >= n || p[close + 1] != ':') return NULL;
        port = cap_net_port(p + close + 2, n - close - 2);
        if (port < 0 || !cap_net_parse_ipv6(cap_str_new(p + 1, close - 1), v) || !cap_net_class6(v)) return NULL;
        family = 6;
    } else {
#if defined(CAPSTAN_NET_IPV4)
        int64_t colon = -1;
        for (int64_t i = 0; i < n && colon < 0; i++) if (p[i] == ':') colon = i;
        if (colon < 0) return NULL;
        port = cap_net_port(p + colon + 1, n - colon - 1);
        if (port < 0 || !cap_net4_parse(cap_str_new(p, colon), v) || !cap_net4_class(v)) return NULL;
        family = 4;
#else
        return NULL;
#endif
    }
    CapHost *h = cap_host_new(CAP_HK_NET_ADDRESS);
    memcpy(h->sa, v, 16);
    h->domain = family;
    h->size = port;
    return h;
}

/* net_address("..."): the checker has parsed the literal with the same grammar, so this
   cannot fail unless the two disagree, which tests/net/address.py would show. */
static CapHost *cap_net_address(CapStr *text) {
    CapHost *h = cap_net_address_text(text->data, text->len);
    if (!h) cap_panic("net_address() literal refused at run time (the checker and the runtime disagree)", "CWE-918", 0);
    return h;
}

/* Whether this process runs with privileges its invoker does not have (set-user-ID or
   set-group-ID): then argv belongs to a less privileged caller, and the operator's issuer
   gives none (SINK-TYPES-NETWORK-V0.1 C8, after SINK-TYPES-PATHS-V0.1 C11). */
static bool cap_net_secure_process(void) {
#if defined(__linux__)
    return getauxval(AT_SECURE) != 0;
#elif defined(__APPLE__)
    return issetugid() != 0;
#else
    return true;
#endif
}

/* host_arg_address(i): command-line argument i (0 is the first after the program's name),
   read by the runtime itself, as a NetAddress; NULL if there is none, it is not one, or the
   process is set-ID. */
static CapHost *cap_host_arg_address(int64_t i) {
    if (i < 0 || i >= (int64_t)cap_argc - 1 || cap_net_secure_process()) return NULL;
    const char *a = cap_argv[i + 1];
    size_t n = strnlen(a, 65);
    if (n == 0 || n > 64) return NULL;
    return cap_net_address_text(a, (int64_t)n);
}

/* Environment (docs/proposals/ENV-CAPABILITY-V0.1.md): authority to read the variables named,
   and no others. host_env()'s literal is checked by the compiler and again here: 1..32
   comma-separated names, each [A-Za-z_][A-Za-z0-9_]{0,127} and each once. */
#define CAP_ENV_MAX_BYTES ((int64_t)1 << 20)
static bool cap_env_name_ok(const char *p, int64_t n) {
    if (n < 1 || n > 128) return false;
    for (int64_t i = 0; i < n; i++) {
        char ch = p[i];
        bool ok = (ch >= 'A' && ch <= 'Z') || (ch >= 'a' && ch <= 'z') || ch == '_' || (i > 0 && ch >= '0' && ch <= '9');
        if (!ok) return false;
    }
    return true;
}
/* Whether names (a checked literal) lists name[0..n). Also checks the literal when check. */
static bool cap_env_names_scan(CapStr *names, const char *name, int64_t n, bool check) {
    int64_t start = 0, count = 0;
    bool found = false;
    for (int64_t i = 0; i <= names->len; i++) {
        if (i == names->len || names->data[i] == ',') {
            const char *w = names->data + start;
            int64_t wl = i - start;
            if (check) {
                if (!cap_env_name_ok(w, wl)) return false;
                /* each once: compare with every earlier name */
                int64_t s2 = 0;
                for (int64_t j = 0; j < start; j++) {
                    if (names->data[j] == ',') {
                        if (j - s2 == wl && memcmp(names->data + s2, w, (size_t)wl) == 0) return false;
                        s2 = j + 1;
                    }
                }
                count++;
            }
            if (name && wl == n && memcmp(w, name, (size_t)n) == 0) found = true;
            start = i + 1;
        }
    }
    if (check) return count >= 1 && count <= 32;
    return found;
}

/* host_env(names): an Environment, or NULL in a set-user-ID or set-group-ID process, whose
   environment belongs to a less privileged caller (as glibc's secure_getenv()). */
static CapHost *cap_host_env(CapStr *names) {
    if (!names || !cap_env_names_scan(names, NULL, 0, true))
        cap_panic("host_env() names refused at run time (the checker and the runtime disagree)", "CWE-732", 0);
    if (cap_net_secure_process()) return NULL;
    CapHost *h = cap_host_new(CAP_HK_ENV);
    h->env_names = names;
    return h;
}

/* env_get(e, name, max): the value of name as Tainted text, at most max bytes, or NULL if it
   is not set. A name e does not grant, or a closed e, stops the program. */
static CapStr *cap_env_get(CapHost *e, CapStr *name, int64_t max, int64_t loc) {
    cap_host_kind(e, CAP_HK_ENV);
    if (e->status) cap_panic("env_get() on a closed Environment", "CWE-672", loc);
    if (!name || !cap_env_name_ok(name->data, name->len) || !cap_env_names_scan(e->env_names, name->data, name->len, false))
        cap_panic("env_get() reads a variable this Environment does not grant", "CWE-862", loc);
    if (max < 0 || max > CAP_ENV_MAX_BYTES) cap_panic("env_get() limit outside 0..1 MiB", "CWE-789", loc);
    const char *v = getenv(name->data);
    if (!v) return NULL;
    size_t value_len = strnlen(v, (size_t)max + 1);
    if (value_len > (size_t)max) cap_panic("environment value exceeds explicit byte limit", "CWE-789", loc);
    int64_t n = (int64_t)value_len;
    CapStr *r = (CapStr *)cap_alloc_atomic(cap_rt_checked_string_bytes(n, 1, 1, 0));
    r->len = n;
    memcpy(r->data, v, (size_t)n);
    r->data[n] = 0;
    return r;
}

/* A connection's status; a revoked authority poisons it. */
static int64_t cap_net_check(CapHost *s, int kind) {
    cap_host_kind(s, kind);
    if (s->status) return s->status;
    if (s->auth->status) { cap_host_poison(s, CAP_HE_INVALID_CAPABILITY); return s->status; }
    return 0;
}

static int64_t cap_net_status(CapHost *s) { return cap_net_check(s, s && s->kind == CAP_HK_UDP ? CAP_HK_UDP : CAP_HK_TCP); }

/* A new connection of the authority, with its live reservation and a
   nonblocking close-on-exec descriptor, or poisoned with the reason. */
static CapHost *cap_net_open(CapHost *a, int auth_kind, int kind, int type) {
    cap_host_kind(a, auth_kind);
    CapHost *s = cap_host_new(kind);
    s->auth = a;
    if (a->status) { s->status = CAP_HE_INVALID_CAPABILITY; return s; }
    if (a->live >= a->max_live) { s->status = CAP_HE_LIMIT_EXCEEDED; return s; }
    a->live += 1; s->live = 1;
#if defined(__linux__)
    int fd = socket(a->domain, type | SOCK_NONBLOCK | SOCK_CLOEXEC, 0);
    if (fd < 0) {
        int e = errno;
        cap_host_poison(s, e == EINVAL ? CAP_HE_UNSUPPORTED : cap_net_errno(e));
        return s;
    }
    s->fd = fd;
#else
    (void)type;
    cap_host_poison(s, CAP_HE_UNSUPPORTED);
#endif
    return s;
}

/* Connect s to its authority's address before the deadline; s is poisoned on failure. */
static void cap_net_connect(CapHost *s, CapHost *d) {
    if (s->status) return;
    int64_t now = cap_deadline_now(d);
    if (now < 0) { cap_host_poison(s, now); return; }
    if (now >= d->last_ms) { cap_host_poison(s, CAP_HE_TIMED_OUT); return; }
#if defined(__linux__)
    struct sockaddr_storage ss;
    memset(&ss, 0, sizeof ss);
    memcpy(&ss, s->auth->sa, (size_t)s->auth->salen);
    if (connect(s->fd, (struct sockaddr *)&ss, (socklen_t)s->auth->salen) == 0) return;
    if (errno != EINPROGRESS && errno != EINTR) { cap_host_poison(s, cap_net_errno(errno)); return; }
    int64_t w = cap_net_wait(s->fd, POLLOUT, d);
    if (w < 0) { cap_host_poison(s, w); return; }
    int err = 0;
    socklen_t len = sizeof err;
    if (getsockopt(s->fd, SOL_SOCKET, SO_ERROR, &err, &len) != 0) { cap_host_poison(s, cap_net_errno(errno)); return; }
    if (err != 0) cap_host_poison(s, cap_net_errno(err));
#else
    cap_host_poison(s, CAP_HE_UNSUPPORTED);
#endif
}

static CapHost *cap_tcp_connect(CapHost *a, CapHost *d) {
    cap_host_kind(d, CAP_HK_DEADLINE);
    CapHost *s = cap_net_open(a, CAP_HK_TCP_AUTH, CAP_HK_TCP, SOCK_STREAM);
    cap_net_connect(s, d);
    return s;
}

/* Send all of data (1..2^20 bytes) before the deadline: 0, or a HostError.
   An exhausted budget or an invalid deadline sends nothing and leaves the
   stream intact; any other failure poisons it, so partial bytes are never resent. */
static int64_t cap_tcp_send(CapHost *s, CapStr *data, CapHost *d) {
    int64_t st = cap_net_check(s, CAP_HK_TCP);
    if (st) return st;
    int64_t now = cap_deadline_now(d);
    if (now < 0) return now;
    if (data->len <= 0 || data->len > CAP_NET_MAX_IO || data->len > s->auth->size - s->auth->used) return CAP_HE_LIMIT_EXCEEDED;
    s->auth->used += data->len;
#if defined(__linux__)
    int64_t off = 0;
    while (off < data->len) {
        ssize_t r = send(s->fd, data->data + off, (size_t)(data->len - off), MSG_NOSIGNAL | MSG_DONTWAIT);
        if (r > 0) { off += r; continue; }
        if (r == 0) { cap_host_poison(s, CAP_HE_PLATFORM_FAILURE); return s->status; }
        if (errno == EINTR) continue;
        if (errno == EAGAIN || errno == EWOULDBLOCK) {
            int64_t w = cap_net_wait(s->fd, POLLOUT, d);
            if (w < 0) { cap_host_poison(s, w); return s->status; }
            continue;
        }
        cap_host_poison(s, cap_net_errno(errno));
        return s->status;
    }
    return 0;
#else
    cap_host_poison(s, CAP_HE_UNSUPPORTED);
    return s->status;
#endif
}

/* Up to max bytes, as untrusted text; "" if the deadline passed first (stream
   intact); NULL once the peer closed or the stream is poisoned (net_status
   says why). Bytes beyond the authority's budget poison the stream and are
   discarded: at most one byte more than the budget is ever read. */
static CapStr *cap_tcp_receive(CapHost *s, int64_t max, CapHost *d) {
    if (cap_net_check(s, CAP_HK_TCP)) return NULL;
    if (max <= 0 || max > CAP_NET_MAX_IO) { cap_host_poison(s, CAP_HE_LIMIT_EXCEEDED); return NULL; }
    int64_t now = cap_deadline_now(d);
    if (now < 0) { cap_host_poison(s, now); return NULL; }
    int64_t left = s->auth->size - s->auth->used;
    int64_t want = max < left + 1 ? max : left + 1;
#if defined(__linux__)
    CapStr *out = (CapStr *)cap_alloc_atomic(cap_rt_checked_string_bytes(want, 1, 1, 0));
    for (;;) {
        ssize_t r = recv(s->fd, out->data, (size_t)want, MSG_DONTWAIT);
        if (r < 0 && errno == EINTR) continue;
        if (r < 0 && (errno == EAGAIN || errno == EWOULDBLOCK)) {
            int64_t w = cap_net_wait(s->fd, POLLIN, d);
            if (w == CAP_HE_TIMED_OUT) { out->len = 0; out->data[0] = 0; return out; }
            if (w < 0) { cap_host_poison(s, w); return NULL; }
            continue;
        }
        if (r < 0) { cap_host_poison(s, cap_net_errno(errno)); return NULL; }
        if (r == 0) { cap_host_poison(s, CAP_HE_PEER_CLOSED); return NULL; }
        if (r > left) { cap_host_poison(s, CAP_HE_LIMIT_EXCEEDED); return NULL; }
        s->auth->used += r;
        out->len = r;
        out->data[r] = 0;
        return out;
    }
#else
    (void)want;
    cap_host_poison(s, CAP_HE_UNSUPPORTED);
    return NULL;
#endif
}

/* Connected UDP: the kernel delivers only datagrams from the granted address and
   port. A datagram is sent whole or not at all; a received datagram longer than
   the bound (MSG_TRUNC) or empty is dropped whole and the wait goes on. */
#define CAP_NET_MAX_DATAGRAM       65507

static CapHost *cap_host_udp(CapHost *addr, int64_t max_bytes, int64_t max_live, CapStr *reach) {
    return cap_net_issue6(CAP_HK_UDP_AUTH, addr, max_bytes, max_live, reach);
}

#if defined(CAPSTAN_NET_IPV4)
static CapHost *cap_host_udp4(CapHost *addr, int64_t max_bytes, int64_t max_live, CapStr *reach) {
    return cap_net4_issue(CAP_HK_UDP_AUTH, addr, max_bytes, max_live, reach);
}
#endif

/* A connected UDP channel (no packet is sent), or a poisoned one. */
static CapHost *cap_udp_open(CapHost *a) {
    CapHost *s = cap_net_open(a, CAP_HK_UDP_AUTH, CAP_HK_UDP, SOCK_DGRAM);
    if (s->status) return s;
#if defined(__linux__)
    struct sockaddr_storage ss;
    memset(&ss, 0, sizeof ss);
    memcpy(&ss, a->sa, (size_t)a->salen);
    int r;
    do { r = connect(s->fd, (struct sockaddr *)&ss, (socklen_t)a->salen); } while (r != 0 && errno == EINTR);
    if (r != 0) cap_host_poison(s, cap_net_errno(errno));
#endif
    return s;
}

/* One datagram of 1..65,507 bytes: 0; or, with nothing sent and the channel
   intact, HOST_LIMIT_EXCEEDED (size or budget), HOST_TIMED_OUT or an invalid
   deadline's error; or any other failure, which poisons the channel. */
static int64_t cap_udp_send(CapHost *s, CapStr *data, CapHost *d) {
    int64_t st = cap_net_check(s, CAP_HK_UDP);
    if (st) return st;
    int64_t now = cap_deadline_now(d);
    if (now < 0) return now;
    if (data->len <= 0 || data->len > CAP_NET_MAX_DATAGRAM || data->len > s->auth->size - s->auth->used) return CAP_HE_LIMIT_EXCEEDED;
#if defined(__linux__)
    for (;;) {
        ssize_t r = send(s->fd, data->data, (size_t)data->len, MSG_NOSIGNAL | MSG_DONTWAIT);
        if (r == data->len) { s->auth->used += r; return 0; }
        if (r >= 0) { cap_host_poison(s, CAP_HE_PLATFORM_FAILURE); return s->status; }
        if (errno == EINTR) continue;
        if (errno == EAGAIN || errno == EWOULDBLOCK) {
            int64_t w = cap_net_wait(s->fd, POLLOUT, d);
            if (w == CAP_HE_TIMED_OUT) return w;
            if (w < 0) { cap_host_poison(s, w); return s->status; }
            continue;
        }
        cap_host_poison(s, cap_net_errno(errno));
        return s->status;
    }
#else
    cap_host_poison(s, CAP_HE_UNSUPPORTED);
    return s->status;
#endif
}

/* One datagram of at most max (1..65,507) bytes, as untrusted text; "" if none
   arrived before the deadline (channel intact); NULL if the channel is poisoned. */
static CapStr *cap_udp_receive(CapHost *s, int64_t max, CapHost *d) {
    if (cap_net_check(s, CAP_HK_UDP)) return NULL;
    if (max <= 0 || max > CAP_NET_MAX_DATAGRAM) { cap_host_poison(s, CAP_HE_LIMIT_EXCEEDED); return NULL; }
    int64_t now = cap_deadline_now(d);
    if (now < 0) { cap_host_poison(s, now); return NULL; }
#if defined(__linux__)
    CapStr *out = (CapStr *)cap_alloc_atomic(cap_rt_checked_string_bytes(max, 1, 1, 0));
    for (;;) {
        struct iovec iov = { out->data, (size_t)max };
        struct msghdr m;
        memset(&m, 0, sizeof m);
        m.msg_iov = &iov; m.msg_iovlen = 1;
        ssize_t r = recvmsg(s->fd, &m, MSG_DONTWAIT);
        if (r < 0 && errno == EINTR) continue;
        if (r < 0 && (errno == EAGAIN || errno == EWOULDBLOCK)) {
            int64_t w = cap_net_wait(s->fd, POLLIN, d);
            if (w == CAP_HE_TIMED_OUT) { out->len = 0; out->data[0] = 0; return out; }
            if (w < 0) { cap_host_poison(s, w); return NULL; }
            continue;
        }
        if (r < 0) { cap_host_poison(s, cap_net_errno(errno)); return NULL; }
        if (r == 0 || (m.msg_flags & MSG_TRUNC)) {               /* dropped whole; a flood still ends at the deadline */
            int64_t t = cap_deadline_now(d);
            if (t < 0) { cap_host_poison(s, t); return NULL; }
            if (t >= d->last_ms) { out->len = 0; out->data[0] = 0; return out; }
            continue;
        }
        if (r > s->auth->size - s->auth->used) { cap_host_poison(s, CAP_HE_LIMIT_EXCEEDED); return NULL; }
        s->auth->used += r;
        out->len = r;
        out->data[r] = 0;
        return out;
    }
#else
    cap_host_poison(s, CAP_HE_UNSUPPORTED);
    return NULL;
#endif
}

/* ------------------------------------------------------------------ */
/* Test harness                                                        */
/* ------------------------------------------------------------------ */

static int cap_tests_run = 0, cap_tests_failed = 0;

static void cap_run_test(const char *name, void (*fn)(void)) {
    cap_tests_run++;
    cap_test_mode = 1;
    if (setjmp(cap_test_jmp) == 0) {
        fn();
        cap_out_text("  pass  "); cap_out_text(name); cap_out_text("\n");
    } else {
        cap_tests_failed++;
        cap_out_text("  FAIL  "); cap_out_text(name); cap_out_text("\n");
    }
    cap_test_mode = 0;
}

static int cap_test_summary(void) {
    cap_out_int(cap_tests_run); cap_out_text(" test(s), "); cap_out_int(cap_tests_failed); cap_out_text(" failed\n");
    return cap_tests_failed ? 1 : 0;
}

/* ------------------------------------------------------------------ */
/* Runaway recursion reaches the stack guard (CWE-674)                 */
/* ------------------------------------------------------------------ */
/* An optimising C compiler turns a call in tail position into a jump, and a
 * function that only calls itself into a loop. Recursion that never ends would
 * then never touch the guard page: the program would spin for ever instead of
 * stopping with CWE-674, as the language promises and as the native backend and
 * an unoptimised build do. So every function the compiler generates (all of
 * them come after this header) keeps its calls as calls. This is done here, not
 * with a command-line flag, so that it holds however the generated C is built;
 * the repository's own builds pass -fno-optimize-sibling-calls as well.
 *
 * gcc: the optimize pragma applies to every later function. clang has no such
 * pragma; it applies the disable_tail_calls attribute to every later function,
 * and that region has to be closed before the end of the file, which is done
 * where the generated main begins (main itself makes no tail call). */
#if defined(__clang__)
#if defined(__has_attribute) && __has_attribute(disable_tail_calls)
#pragma clang attribute push (__attribute__((disable_tail_calls)), apply_to = function)
#define main(...) cap_tail_calls_region_ends_(void); _Pragma("clang attribute pop") int main(__VA_ARGS__)
#endif
#elif defined(__GNUC__)
#pragma GCC optimize("no-optimize-sibling-calls")
#endif

#endif
