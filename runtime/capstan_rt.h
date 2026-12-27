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
#include <sys/utsname.h>
#include <fcntl.h>
#include <dirent.h>
#include <unistd.h>
#if defined(__linux__)
#include <sys/auxv.h>
#endif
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
/* Before main, every program checks that ASLR and DEP hold and refuses to run otherwise
   (decisions 4 and 5 of 15 December 2026). */
#include "capstan_platform.h"
#include "capstan_gc.h"

/* ------------------------------------------------------------------ */
/* Locations and panics                                               */
/* ------------------------------------------------------------------ */

static const char **cap_files = NULL;   /* set by generated code */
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
    if (!cap_worker.test_mode) cap_last_word();
    fprintf(stderr, "%s:%lld: runtime check failed: %s [%s prevented]\n",
            file, CAP_LOC_LINE(loc), what, cwe);
    /* A failed check inside an allocation leaves the allocator by longjmp: its entry frame is
       gone, so no later collection may scan from it (cap_worker.entry_low). One inside an actor's
       handler leaves the handler too. */
    cap_worker.entry_low = NULL;
    cap_worker.handler_top = NULL;
    cap_heap = &cap_gc;
    if (cap_worker.test_mode) longjmp(cap_worker.test_jmp, 1);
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
/* `has` is a whole word, so that no padding carries what lay on the stack into an object: into the heap of
   another actor, by way of a message. */
typedef struct CapOptI { int64_t v; int64_t has; } CapOptI;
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
/* Two workers may come to a literal at once: the first to finish makes the one that both use. */
__attribute__((cold, noinline)) static CapStr *cap_lit_make(CapStr **at, const char *s, int64_t n) {
    CapStr *made = cap_str_perm(s, n), *first = NULL;
    if (__atomic_compare_exchange_n(at, &first, made, 0, __ATOMIC_ACQ_REL, __ATOMIC_ACQUIRE)) return made;
    free(made);
    return first;
}
/* A function, not part of the macro: a local there is one more word of stack for each literal of the
   function that holds them, and clang without optimising gives each its own. */
static inline CapStr *cap_lit(CapStr **at, const char *s, int64_t n) {
    CapStr *made = __atomic_load_n(at, __ATOMIC_ACQUIRE);
    return made ? made : cap_lit_make(at, s, n);
}
#define CAP_LIT(s, n) ({ static CapStr *_cap_lit = NULL; cap_lit(&_cap_lit, (s), (n)); })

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

/* What is otherwise set on first use, by whichever call comes first, is set here before a second
   worker exists: the map key, whose source may wait, and how output is buffered. */
static void cap_workers_prepare(void) {
    if (!cap_map_keyed) cap_map_key_init();
    cap_out_write("", 0);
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

/* seachest_darwin(): 1 when the program runs on macOS (Darwin, any architecture), else 0.
   Seachest credits its CPU-jitter noise source with less entropy per sample there
   (lib/seachest/selftest.cap, sc_entropy_h), so every doubt resolves to 1, the lower credit:
   - a build for Darwin (__APPLE__ or __MACH__ defined by the C compiler) is 1 outright;
   - any other build asks uname() at run time, and is 1 if the system is "Darwin", so
     undefining the macros (CC="cc -U__APPLE__") does not lift macOS to 3 bits;
   - if uname() fails, it is 1.
   It takes no argument and reads no environment variable. */
static int64_t cap_seachest_darwin(void) {
#if defined(__APPLE__) || defined(__MACH__)
    return 1;
#else
    struct utsname u;
    if (uname(&u) != 0) return 1;
    return strcmp(u.sysname, "Darwin") == 0 ? 1 : 0;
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

/* The status a program reports must reach its environment unchanged: the C library keeps only
   the low 8 bits, so exit(256) would report success and exit(-1) would report 255. A status
   outside 0..255 is a failed run-time check (CWE-681, decision 3 of 14 December 2026), for
   exit() and for the value main returns alike. */
#define CAP_STATUS_OK(code) ((code) >= 0 && (code) <= 255)
__attribute__((noreturn)) static void cap_exit(int64_t code, int64_t loc) {
    if (CAP_UNLIKELY(!CAP_STATUS_OK(code))) cap_panic("exit status outside 0..255", "CWE-681", loc);
    cap_last_word();
    exit((int)code);
}
static int cap_main_status(int64_t code, int64_t loc) {
    if (CAP_UNLIKELY(!CAP_STATUS_OK(code))) cap_panic("main returned an exit status outside 0..255", "CWE-681", loc);
    return (int)code;
}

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

/* ------------------------------------------------------------------ */
/* Bytes and ByteBuffer (sink types, decision S2)                       */
/* ------------------------------------------------------------------ */
/* Bytes is an immutable packed byte sequence that is not text. It has a string's
   storage (length, then one byte per element, pointer-free), so a Bytes made from text
   shares the text's storage: both are immutable. ByteBuffer is the growable one: a
   header that the collector scans and one pointer-free block with a string's layout, so
   freeze() hands the block over as the Bytes without copying it. Lengths stop at 2^30
   bytes (CWE-789), as read_file() and read_bytes() do. */
#define CAP_BYTES_MAX ((int64_t)1 << 30)
typedef struct CapByteBuf { int64_t len, cap; CapStr *s; } CapByteBuf;

static CapStr *cap_bytes_block(int64_t cap) {
    CapStr *r = (CapStr *)cap_alloc_atomic(cap_rt_checked_string_bytes(cap, 1, 1, 0));
    r->len = 0;
    r->data[0] = 0;
    return r;
}

static CapStr *cap_bytes_of_text(CapStr *t) { return t; }

/* none (NULL) if any element is outside 0..255. */
static CapStr *cap_bytes_of_list(CapList *l, int64_t loc) {
    if (CAP_UNLIKELY(!l || l->len < 0 || l->len > l->cap || (l->len > 0 && !l->items)))
        cap_panic("invalid list length/capacity", "CWE-682", loc);
    if (l->len > CAP_BYTES_MAX) cap_panic("bytes_of_list() list longer than 2^30", "CWE-789", loc);
    for (int64_t i = 0; i < l->len; i++)
        if (l->items[i].i < 0 || l->items[i].i > 255) return NULL;
    CapStr *r = cap_bytes_block(l->len);
    for (int64_t i = 0; i < l->len; i++) r->data[i] = (char)(unsigned char)l->items[i].i;
    r->len = l->len;
    r->data[r->len] = 0;
    return r;
}

static int64_t cap_bytes_len(CapStr *b) { return b->len; }

static int64_t cap_bytes_at(CapStr *b, int64_t i, int64_t loc) {
    if (CAP_UNLIKELY((uint64_t)i >= (uint64_t)b->len)) cap_panic("Bytes index out of bounds", "CWE-125", loc);
    return (int64_t)(unsigned char)b->data[i];
}

static CapStr *cap_bytes_slice(CapStr *b, int64_t from, int64_t to, int64_t loc) {
    if (from < 0 || to < from || to > b->len) cap_panic("Bytes slice out of bounds", "CWE-125", loc);
    return cap_str_new(b->data + from, to - from);
}

static bool cap_bytes_eq(CapStr *a, CapStr *b) { return cap_str_eq(a, b); }

static CapByteBuf *cap_byte_buffer(int64_t capacity, int64_t loc) {
    if (capacity < 0 || capacity > CAP_BYTES_MAX) cap_panic("byte_buffer() capacity outside 0..2^30", "CWE-789", loc);
    CapStr *block = cap_bytes_block(capacity);
    CapByteBuf *b = (CapByteBuf *)cap_alloc(sizeof(CapByteBuf));
    b->len = 0;
    b->cap = capacity;
    b->s = block;
    return b;
}

static void cap_bbuf_check(CapByteBuf *b) {
    if (CAP_UNLIKELY(!b || !b->s || b->len < 0 || b->cap < 0 || b->len > b->cap || b->cap > CAP_BYTES_MAX))
        cap_panic("invalid ByteBuffer length/capacity", "CWE-682", 0);
}

/* Room for `more` further bytes. The old block is cleared at once, as a list's is, so a
   buffer that held key material leaves no stale copy behind when it grows. */
static void cap_bbuf_reserve(CapByteBuf *b, int64_t more, int64_t loc) {
    cap_bbuf_check(b);
    if (more < 0 || more > CAP_BYTES_MAX - b->len) cap_panic("ByteBuffer length exceeds 2^30 bytes", "CWE-789", loc);
    int64_t need = b->len + more;
    if (need <= b->cap) return;
    int64_t nc = b->cap < 16 ? 16 : b->cap;
    while (nc < need) nc = nc > CAP_BYTES_MAX / 2 ? CAP_BYTES_MAX : nc * 2;
    CapStr *ns = cap_bytes_block(nc);
    if (b->len) memcpy(ns->data, b->s->data, (size_t)b->len);
    cap_gc_clear(b->s, sizeof(CapStr) + (size_t)b->cap + 1);
    b->s = ns;
    cap_gc_wb(b);   /* the buffer may be old and ns young (docs/architecture/GENERATIONAL-GC.md) */
    b->cap = nc;
}

static int64_t cap_bbuf_len(CapByteBuf *b) { cap_bbuf_check(b); return b->len; }

static int64_t cap_bbuf_at(CapByteBuf *b, int64_t i, int64_t loc) {
    cap_bbuf_check(b);
    if (CAP_UNLIKELY((uint64_t)i >= (uint64_t)b->len)) cap_panic("ByteBuffer index out of bounds", "CWE-125", loc);
    return (int64_t)(unsigned char)b->s->data[i];
}

static void cap_bbuf_set(CapByteBuf *b, int64_t i, int64_t v, int64_t loc) {
    cap_bbuf_check(b);
    if (CAP_UNLIKELY((uint64_t)i >= (uint64_t)b->len)) cap_panic("ByteBuffer index out of bounds", "CWE-787", loc);
    if (v < 0 || v > 255) cap_panic("byte value outside 0..255", "CWE-704", loc);
    b->s->data[i] = (char)(unsigned char)v;
}

static void cap_bbuf_push(CapByteBuf *b, int64_t v, int64_t loc) {
    if (v < 0 || v > 255) cap_panic("byte value outside 0..255", "CWE-704", loc);
    cap_bbuf_reserve(b, 1, loc);
    b->s->data[b->len++] = (char)(unsigned char)v;
}

static void cap_bbuf_append(CapByteBuf *b, CapStr *bytes, int64_t loc) {
    if (CAP_UNLIKELY(!bytes || bytes->len < 0)) cap_panic("invalid Bytes length", "CWE-682", loc);
    int64_t n = bytes->len;                 /* read before growing: bytes may be this buffer's own slice */
    cap_bbuf_reserve(b, n, loc);
    if (n) memcpy(b->s->data + b->len, bytes->data, (size_t)n);
    b->len += n;
}

/* The buffer's block becomes the Bytes; the buffer is left empty with a new, empty block. */
static CapStr *cap_bbuf_freeze(CapByteBuf *b) {
    cap_bbuf_check(b);
    CapStr *empty = cap_bytes_block(0);
    CapStr *r = b->s;
    r->len = b->len;
    r->data[r->len] = 0;
    b->s = empty;
    cap_gc_wb(b);   /* the buffer may be old and the empty block young */
    b->len = 0;
    b->cap = 0;
    return r;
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

/* The largest read a dir_read() may ask for: 2^30 bytes. */
#define CAP_READ_FILE_MAX_BYTES ((int64_t)1 << 30)

/* A path's components, checked lexically before a Directory operation resolves it (the
   second line behind the RelPath type): not empty, no NUL, no empty, "." or ".." component;
   absolute exactly when absolute is true. */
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

/* Nanosecond modification and status-change times: POSIX.1-2008 names on Linux,
   the BSD names on macOS. */
#if defined(__APPLE__)
#define CAP_ST_MTIM st_mtimespec
#define CAP_ST_CTIM st_ctimespec
#else
#define CAP_ST_MTIM st_mtim
#define CAP_ST_CTIM st_ctim
#endif

/* Standard input of a program with actors. An actor may not wait for it, and stdio cannot say what
   it holds already, so these programs read it here instead (cap_in.direct). */
static struct { int direct, ended; size_t at, len; char data[65536]; } cap_in;

/* Reads what there is, waiting for some; false at the end of input, which is final. */
static bool cap_in_fill(void) {
    if (cap_in.ended) return false;
    ssize_t got;
    do got = read(STDIN_FILENO, cap_in.data, sizeof cap_in.data); while (got < 0 && errno == EINTR);
    cap_in.at = 0;
    cap_in.len = got > 0 ? (size_t)got : 0;
    cap_in.ended = got <= 0;
    return got > 0;
}

static int cap_in_byte(void) {
    if (!cap_in.direct) return getc(stdin);
    if (cap_in.at == cap_in.len && !cap_in_fill()) return EOF;
    return (unsigned char)cap_in.data[cap_in.at++];
}

static size_t cap_in_bytes(char *to, size_t want) {
    if (!cap_in.direct) return fread(to, 1, want, stdin);
    if (cap_in.at == cap_in.len && !cap_in_fill()) return 0;
    size_t n = cap_in.len - cap_in.at < want ? cap_in.len - cap_in.at : want;
    memcpy(to, cap_in.data + cap_in.at, n);
    cap_in.at += n;
    return n;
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
    while ((c = cap_in_byte()) != EOF) {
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
        size_t got = cap_in_bytes(chunk, want);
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

/* ---- CSource constructors (docs/proposals/CSOURCE-V0.1.md) ----------------------------
   Each returns one C token built from data, or stops the program: none can return text
   outside its token class, whatever it is given. */

/* One identifier: prefix (a literal the compiler has checked: a letter, then letters, digits
   or underscores, ending in an underscore) followed by name, which must be one or more of
   [A-Za-z0-9_]. */
static CapStr *cap_c_ident(CapStr *prefix, CapStr *name, int64_t loc) {
    if (!prefix || !name) cap_panic("null string passed to c_ident()", "CWE-476", loc);
    if (name->len == 0) cap_panic("c_ident() name is empty", "CWE-94", loc);
    for (int64_t i = 0; i < name->len; i++) {
        unsigned char c = (unsigned char)name->data[i];
        if (!((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '_'))
            cap_panic("c_ident() name has a byte outside [A-Za-z0-9_]", "CWE-94", loc);
    }
    return cap_str_concat(prefix, name, loc);
}

/* The decimal digits of a non-negative number. */
static CapStr *cap_c_digits(int64_t v, int64_t loc) {
    if (v < 0) cap_panic("c_digits() of a negative number", "CWE-94", loc);
    return cap_int_to_str(v);
}

/* One string literal, quotes included, holding exactly the bytes of t, whatever they are.
   Escaping and quoting are one function, so there is no body without its quotes: a double
   quote and a backslash are escaped, a question mark is written \? (no trigraph can form),
   and every byte outside printable ASCII is three octal digits, which is the longest octal
   escape C reads, so a digit that follows is never absorbed. A slash that follows a star and
   a star that follows a slash are written in octal too, so the token holds neither the end
   nor the start of a comment: placed inside a comment it cannot close it or nest one. It
   cannot fail on its input. */
static CapStr *cap_c_string(CapStr *t, int64_t loc) {
    if (!t) cap_panic("null string passed to c_string()", "CWE-476", loc);
    /* The exact size first: most literals need no escape, and four bytes for each byte would
       quadruple what the collector has to account for. */
    int64_t escapes = 0, octal = 0;
    unsigned char prev = 0;
    for (int64_t i = 0; i < t->len; i++) {
        unsigned char c = (unsigned char)t->data[i];
        if (c == '\\' || c == '"' || c == '?') escapes++;
        else if (c < 32 || c >= 127 || c == '\'' || (c == '/' && prev == '*') || (c == '*' && prev == '/')) octal++;
        prev = c;
    }
    /* the bound: at most four bytes for each byte, two quotes and the terminating NUL */
    (void)cap_rt_checked_string_bytes(t->len, 4, 3, loc);
    int64_t n = t->len + escapes + 3 * octal + 2;
    CapStr *r = (CapStr *)cap_alloc_atomic(cap_rt_checked_string_bytes(n, 1, 1, loc));
    char *w = r->data;
    *w++ = '"';
    prev = 0;
    for (int64_t i = 0; i < t->len; i++) {
        unsigned char c = (unsigned char)t->data[i];
        if (c == '\\' || c == '"' || c == '?') { *w++ = '\\'; *w++ = (char)c; }
        else if (c >= 32 && c < 127 && c != '\'' && !(c == '/' && prev == '*') && !(c == '*' && prev == '/')) *w++ = (char)c;
        else {
            *w++ = '\\';
            *w++ = (char)('0' + (c >> 6));
            *w++ = (char)('0' + ((c >> 3) & 7));
            *w++ = (char)('0' + (c & 7));
        }
        prev = c;
    }
    *w++ = '"';
    *w = 0;
    r->len = n;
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

/* text_of_bytes(): the bytes as text when they are well-formed UTF-8 (no overlong form, no
   surrogate, nothing above U+10FFFF) and hold no NUL; none (NULL) otherwise. Text and Bytes
   are both immutable, so they share the object, as in cap_bytes_of_text(). The result is
   Tainted for the checker: decoding says the bytes are text, not that the text is safe. */
static CapStr *cap_text_of_bytes(CapStr *b) {
    const unsigned char *s = (const unsigned char *)b->data;
    int64_t i = 0;
    while (i < b->len) {
        if (s[i] == 0) return NULL;
        if (s[i] < 0x80) { i++; continue; }
        uint32_t cp = 0;
        int len = cap_utf8_seq(s + i, b->len - i, &cp);
        if (len == 0) return NULL;
        i += len;
    }
    return b;
}

/* Path names (docs/proposals/SINK-TYPES-PATHS-V0.1.md, decision D4). A name is valid UTF-8 in
   Normalization Form C, refused rather than normalised, so the name a program holds is the name on
   disk. The tables below are generated from one pinned version of the Unicode Character Database
   by tools/unicode/gen_names.py, as the same text in lib/native/rt.cap, bootstrap/capstan0.py and
   compiler/ast.cap; tests/unit/path_names_agree.py holds the four implementations together. */
/* BEGIN GENERATED unicode-names (tools/unicode/gen_names.py, UCD 15.1.0; do not edit) */
static const char cap_ucd_allowed[] = "AAAgAAB+AAChAACkAACoAACsAACuAACzAAC1AAC1AAC3AAC+AADAAAG/AAHBAAK5AAK7AAMNAAMPAAN3AAN6AAN/AAOEAAOKAAOMAAOMAAOOAAOhAAOjAAUvAAUxAAVWAAVZAAWIAAWKAAWKAAWNAAWPAAWRAAXHAAXQAAXqAAXvAAX0AAYGAAYbAAYdAAbcAAbeAAcNAAcQAAdKAAdNAAexAAfAAAf6AAf9AAgtAAgwAAg+AAhAAAhbAAheAAheAAhgAAhqAAhwAAiOAAiYAAjhAAjjAAmDAAmFAAmMAAmPAAmQAAmTAAmoAAmqAAmwAAmyAAmyAAm2AAm5AAm8AAnEAAnHAAnIAAnLAAnOAAnXAAnXAAncAAndAAnfAAnjAAnmAAn+AAoBAAoDAAoFAAoKAAoPAAoQAAoTAAooAAoqAAowAAoyAAozAAo1AAo2AAo4AAo5AAo8AAo8AAo+AApCAApHAApIAApLAApNAApRAApRAApZAApcAApeAApeAApmAAp2AAqBAAqDAAqFAAqNAAqPAAqRAAqTAAqoAAqqAAqwAAqyAAqzAAq1AAq5AAq8AArFAArHAArJAArLAArNAArQAArQAArgAArjAArmAArxAAr5AAr/AAsBAAsDAAsFAAsMAAsPAAsQAAsTAAsoAAsqAAswAAsyAAszAAs1AAs5AAs8AAtEAAtHAAtIAAtLAAtNAAtVAAtXAAtcAAtdAAtfAAtjAAtmAAt3AAuCAAuDAAuFAAuKAAuOAAuQAAuSAAuVAAuZAAuaAAucAAucAAueAAufAAujAAukAAuoAAuqAAuuAAu5AAu+AAvCAAvGAAvIAAvKAAvNAAvQAAvQAAvXAAvXAAvmAAv6AAwAAAwMAAwOAAwQAAwSAAwoAAwqAAw5AAw8AAxEAAxGAAxIAAxKAAxNAAxVAAxWAAxYAAxaAAxdAAxdAAxgAAxjAAxmAAxvAAx3AAyMAAyOAAyQAAySAAyoAAyqAAyzAAy1AAy5AAy8AAzEAAzGAAzIAAzKAAzNAAzVAAzWAAzdAAzeAAzgAAzjAAzmAAzvAAzxAAzzAA0AAA0MAA0OAA0QAA0SAA1EAA1GAA1IAA1KAA1PAA1UAA1jAA1mAA1/AA2BAA2DAA2FAA2WAA2aAA2xAA2zAA27AA29AA29AA3AAA3GAA3KAA3KAA3PAA3UAA3WAA3WAA3YAA3fAA3mAA3vAA3yAA30AA4BAA46AA4/AA5bAA6BAA6CAA6EAA6EAA6GAA6KAA6MAA6jAA6lAA6lAA6nAA69AA7AAA7EAA7GAA7GAA7IAA7OAA7QAA7ZAA7cAA7fAA8AAA9HAA9JAA9sAA9xAA+XAA+ZAA+8AA++AA/MAA/OAA/aABAAABDFABDHABDHABDNABDNABDQABJIABJKABJNABJQABJWABJYABJYABJaABJdABJgABKIABKKABKNABKQABKwABKyABK1ABK4ABK+ABLAABLAABLCABLFABLIABLWABLYABMQABMSABMVABMYABNaABNdABN8ABOAABOZABOgABP1ABP4ABP9ABQAABZ/ABaBABacABagABb4ABcAABcVABcfABc2ABdAABdTABdgABdsABduABdwABdyABdzABeAABfdABfgABfpABfwABf5ABgAABgNABgPABgZABggABh4ABiAABiqABiwABj1ABkAABkeABkgABkrABkwABk7ABlAABlAABlEABltABlwABl0ABmAABmrABmwABnJABnQABnaABneABobABoeABpeABpgABp8ABp/ABqJABqQABqZABqgABqtABqwABrOABsAABtMABtQABt+ABuAABvzABv8ABw3ABw7ABxJABxNAByIAByQABy6ABy9ABzHABzQABz6AB0AAB8VAB8YAB8dAB8gAB9FAB9IAB9NAB9QAB9XAB9ZAB9ZAB9bAB9bAB9dAB9dAB9fAB99AB+AAB+0AB+2AB/EAB/GAB/TAB/WAB/bAB/dAB/vAB/yAB/0AB/2AB/+ACAQACAnACAwACA7ACA9ACBDACBFACBeACBwACBxACB0ACCOACCQACCcACCgACCoACCqACDAACDQACDwACEAACGLACGWACGnACGpACIUACIYACIeACIgACIiACIkACI1ACI3ACMBACMDACMoACMrACQmACRAACRKACRgACWrACWtACWxACWzACW5ACW7ACW7ACW9ACXDACXFACXKACXMACXXACXaACY5ACY9ACY/ACZBACZBACZDACZfACZhACZiACZkACZkACZnACZpACZsACdXACdZACtzACt2ACuVACuXACzzACz5AC0lAC0nAC0nAC0tAC0tAC0wAC1nAC1vAC1wAC1/AC2WAC2gAC2mAC2oAC2uAC2wAC22AC24AC2+AC3AAC3GAC3IAC3OAC3QAC3WAC3YAC3eAC3gAC5dAC6AAC6ZAC6bAC7zAC8AAC/VAC/wAC//ADABADAHADAKADAcADAfADA/ADBBADCWADCZADD/ADEFADEvADExADGOADGQADHjADHvADIeADIgAKSMAKSQAKTGAKTQAKYrAKZAAKb3AKcAAKfKAKfQAKfRAKfTAKfTAKfVAKfZAKfyAKgsAKgwAKg5AKhAAKh3AKiAAKjFAKjOAKjZAKjgAKlTAKlfAKl8AKmAAKnNAKnPAKnZAKneAKn+AKoAAKo2AKpAAKpNAKpQAKpZAKpcAKrCAKrbAKr2AKsBAKsGAKsJAKsOAKsRAKsWAKsgAKsmAKsoAKsuAKswAKtrAKtwAKvtAKvwAKv5AKwAANejANewANfGANfLANf7APkAAPptAPpwAPrZAPsAAPsGAPsTAPsXAPsdAPs2APs4APs8APs+APs+APtAAPtBAPtDAPtEAPtGAPvCAPvTAP2PAP2SAP3HAP3PAP3PAP3wAP4ZAP4gAP5SAP5UAP5mAP5oAP5rAP5wAP50AP52AP78AP8BAP8BAP8DAP8JAP8LAP8NAP8QAP8ZAP8bAP8bAP8dAP8dAP8gAP87AP89AP9bAP9dAP++AP/CAP/HAP/KAP/PAP/SAP/XAP/aAP/cAP/gAP/mAP/oAP/uAP/8AP/9AQAAAQALAQANAQAmAQAoAQA6AQA8AQA9AQA/AQBNAQBQAQBdAQCAAQD6AQEAAQECAQEHAQEzAQE3AQGOAQGQAQGcAQGgAQGgAQHQAQH9AQKAAQKcAQKgAQLQAQLgAQL7AQMAAQMjAQMtAQNKAQNQAQN6AQOAAQOdAQOfAQPDAQPIAQPVAQQAAQSdAQSgAQSpAQSwAQTTAQTYAQT7AQUAAQUnAQUwAQVjAQVvAQV6AQV8AQWKAQWMAQWSAQWUAQWVAQWXAQWhAQWjAQWxAQWzAQW5AQW7AQW8AQYAAQc2AQdAAQdVAQdgAQdnAQeAAQeFAQeHAQewAQeyAQe6AQgAAQgFAQgIAQgIAQgKAQg1AQg3AQg4AQg8AQg8AQg/AQhVAQhXAQieAQinAQivAQjgAQjyAQj0AQj1AQj7AQkbAQkfAQk5AQk/AQk/AQmAAQm3AQm8AQnPAQnSAQoDAQoFAQoGAQoMAQoTAQoVAQoXAQoZAQo1AQo4AQo6AQo/AQpIAQpQAQpYAQpgAQqfAQrAAQrmAQrrAQr2AQsAAQs1AQs5AQtVAQtYAQtyAQt4AQuRAQuZAQucAQupAQuvAQwAAQxIAQyAAQyyAQzAAQzyAQz6AQ0nAQ0wAQ05AQ5gAQ5+AQ6AAQ6pAQ6rAQ6tAQ6wAQ6xAQ79AQ8nAQ8wAQ9ZAQ9wAQ+JAQ+wAQ/LAQ/gAQ/2ARAAARBNARBSARB1ARB/ARC8ARC+ARDCARDQARDoARDwARD5AREAARE0ARE2ARFHARFQARF2ARGAARHfARHhARH0ARIAARIRARITARJBARKAARKGARKIARKIARKKARKNARKPARKdARKfARKpARKwARLqARLwARL5ARMAARMDARMFARMMARMPARMQARMTARMoARMqARMwARMyARMzARM1ARM5ARM7ARNEARNHARNIARNLARNNARNQARNQARNXARNXARNdARNjARNmARNsARNwARN0ARQAARRbARRdARRhARSAARTHARTQARTZARWAARW1ARW4ARXdARYAARZEARZQARZZARZgARZsARaAARa5ARbAARbJARcAARcaARcdARcrARcwARdGARgAARg7ARigARjyARj/ARkGARkJARkJARkMARkTARkVARkWARkYARk1ARk3ARk4ARk7ARlGARlQARlZARmgARmnARmqARnXARnaARnkARoAARpHARpQARqiARqwARr4ARsAARsJARwAARwIARwKARw2ARw4ARxFARxQARxsARxwARyPARySARynARypARy2AR0AAR0GAR0IAR0JAR0LAR02AR06AR06AR08AR09AR0/AR1HAR1QAR1ZAR1gAR1lAR1nAR1oAR1qAR2OAR2QAR2RAR2TAR2YAR2gAR2pAR7gAR74AR8AAR8QAR8SAR86AR8+AR9ZAR+wAR+wAR/AAR/xAR//ASOZASQAASRuASRwASR0ASSAASVDAS+QAS/yATAAATQvATRAATRVAUQAAUZGAWgAAWo4AWpAAWpeAWpgAWppAWpuAWq+AWrAAWrJAWrQAWrtAWrwAWr1AWsAAWtFAWtQAWtZAWtbAWthAWtjAWt3AWt9AWuPAW5AAW6aAW8AAW9KAW9PAW+HAW+PAW+fAW/gAW/kAW/wAW/xAXAAAYf3AYgAAYzVAY0AAY0IAa/wAa/zAa/1Aa/7Aa/9Aa/+AbAAAbEiAbEyAbEyAbFQAbFSAbFVAbFVAbFkAbFnAbFwAbL7AbwAAbxqAbxwAbx8AbyAAbyIAbyQAbyZAbycAbyfAc8AAc8tAc8wAc9GAc9QAc/DAdAAAdD1AdEAAdEmAdEpAdFyAdF7AdHqAdIAAdJFAdLAAdLTAdLgAdLzAdMAAdNWAdNgAdN4AdQAAdRUAdRWAdScAdSeAdSfAdSiAdSiAdSlAdSmAdSpAdSsAdSuAdS5AdS7AdS7AdS9AdTDAdTFAdUFAdUHAdUKAdUNAdUUAdUWAdUcAdUeAdU5AdU7AdU+AdVAAdVEAdVGAdVGAdVKAdVQAdVSAdalAdaoAdfLAdfOAdqLAdqbAdqfAdqhAdqvAd8AAd8eAd8lAd8qAeAAAeAGAeAIAeAYAeAbAeAhAeAjAeAkAeAmAeAqAeAwAeBtAeCPAeCPAeEAAeEsAeEwAeE9AeFAAeFJAeFOAeFPAeKQAeKuAeLAAeL5AeL/AeL/AeTQAeT5AefgAefmAefoAefrAeftAefuAefwAef+AegAAejEAejHAejWAekAAelLAelQAelZAeleAelfAexxAey0Ae0BAe09Ae4AAe4DAe4FAe4fAe4hAe4iAe4kAe4kAe4nAe4nAe4pAe4yAe40Ae43Ae45Ae45Ae47Ae47Ae5CAe5CAe5HAe5HAe5JAe5JAe5LAe5LAe5NAe5PAe5RAe5SAe5UAe5UAe5XAe5XAe5ZAe5ZAe5bAe5bAe5dAe5dAe5fAe5fAe5hAe5iAe5kAe5kAe5nAe5qAe5sAe5yAe50Ae53Ae55Ae58Ae5+Ae5+Ae6AAe6JAe6LAe6bAe6hAe6jAe6lAe6pAe6rAe67Ae7wAe7xAfAAAfArAfAwAfCTAfCgAfCuAfCxAfC/AfDBAfDPAfDRAfD1AfEAAfGtAfHmAfICAfIQAfI7AfJAAfJIAfJQAfJRAfJgAfJlAfMAAfbXAfbcAfbsAfbwAfb8AfcAAfd2Afd7AffZAffgAffrAffwAffwAfgAAfgLAfgQAfhHAfhQAfhZAfhgAfiHAfiQAfitAfiwAfixAfkAAfpTAfpgAfptAfpwAfp8AfqAAfqIAfqQAfq9Afq/AfrFAfrOAfrbAfrgAfroAfrwAfr4AfsAAfuSAfuUAfvKAfvwAfv5AgAAAqbfAqcAArc5ArdAArgdArggAs6hAs6wAuvgAuvwAu5dAvgAAvodAwAAAxNKAxNQAyOvDgEADgHv";
static const char cap_ucd_ccc[] = "AAMAAAMUDmAAMVAAMVDoAAMWAAMZDcAAMaAAMaDoAAMbAAMbDYAAMcAAMgDcAAMhAAMiDKAAMjAAMmDcAAMnAAMoDKAAMpAAMzDcAAM0AAM4ABAAM5AAM8DcAAM9AANEDmAANFAANFDwAANGAANGDmAANHAANJDcAANKAANMDmAANNAANODcAANQAANSDmAANTAANWDcAANXAANXDmAANYAANYDoAANZAANaDcAANbAANbDmAANcAANcDpAANdAANeDqAANfAANfDpAANgAANhDqAANiAANiDpAANjAANvDmAASDAASHDmAAWRAAWRDcAAWSAAWVDmAAWWAAWWDcAAWXAAWZDmAAWaAAWaDeAAWbAAWbDcAAWcAAWhDmAAWiAAWnDcAAWoAAWpDmAAWqAAWqDcAAWrAAWsDmAAWtAAWtDeAAWuAAWuDkAAWvAAWvDmAAWwAAWwAKAAWxAAWxALAAWyAAWyAMAAWzAAWzANAAW0AAW0AOAAW1AAW1APAAW2AAW2AQAAW3AAW3ARAAW4AAW4ASAAW5AAW6ATAAW7AAW7AUAAW8AAW8AVAAW9AAW9AWAAW/AAW/AXAAXBAAXBAYAAXCAAXCAZAAXEAAXEDmAAXFAAXFDcAAXHAAXHASAAYQAAYXDmAAYYAAYYAeAAYZAAYZAfAAYaAAYaAgAAZLAAZLAbAAZMAAZMAcAAZNAAZNAdAAZOAAZOAeAAZPAAZPAfAAZQAAZQAgAAZRAAZRAhAAZSAAZSAiAAZTAAZUDmAAZVAAZWDcAAZXAAZbDmAAZcAAZcDcAAZdAAZeDmAAZfAAZfDcAAZwAAZwAjAAbWAAbcDmAAbfAAbiDmAAbjAAbjDcAAbkAAbkDmAAbnAAboDmAAbqAAbqDcAAbrAAbsDmAAbtAAbtDcAAcRAAcRAkAAcwAAcwDmAAcxAAcxDcAAcyAAczDmAAc0AAc0DcAAc1AAc2DmAAc3AAc5DcAAc6AAc6DmAAc7AAc8DcAAc9AAc9DmAAc+AAc+DcAAc/AAdBDmAAdCAAdCDcAAdDAAdDDmAAdEAAdEDcAAdFAAdFDmAAdGAAdGDcAAdHAAdHDmAAdIAAdIDcAAdJAAdKDmAAfrAAfxDmAAfyAAfyDcAAfzAAfzDmAAf9AAf9DcAAgWAAgZDmAAgbAAgjDmAAglAAgnDmAAgpAAgtDmAAhZAAhbDcAAiYAAiYDmAAiZAAibDcAAicAAifDmAAjKAAjODmAAjPAAjTDcAAjUAAjhDmAAjjAAjjDcAAjkAAjlDmAAjmAAjmDcAAjnAAjoDmAAjpAAjpDcAAjqAAjsDmAAjtAAjvDcAAjwAAjwAbAAjxAAjxAcAAjyAAjyAdAAjzAAj1DmAAj2AAj2DcAAj3AAj4DmAAj5AAj6DcAAj7AAj/DmAAk8AAk8AHAAlNAAlNAJAAlRAAlRDmAAlSAAlSDcAAlTAAlUDmAAm8AAm8AHAAnNAAnNAJAAn+AAn+DmAAo8AAo8AHAApNAApNAJAAq8AAq8AHAArNAArNAJAAs8AAs8AHAAtNAAtNAJAAvNAAvNAJAAw8AAw8AHAAxNAAxNAJAAxVAAxVBUAAxWAAxWBbAAy8AAy8AHAAzNAAzNAJAA07AA08AJAA1NAA1NAJAA3KAA3KAJAA44AA45BnAA46AA46AJAA5IAA5LBrAA64AA65B2AA66AA66AJAA7IAA7LB6AA8YAA8ZDcAA81AA81DcAA83AA83DcAA85AA85DYAA9xAA9xCBAA9yAA9yCCAA90AA90CEAA96AA99CCAA+AAA+ACCAA+CAA+DDmAA+EAA+EAJAA+GAA+HDmAA/GAA/GDcABA3ABA3AHABA5ABA6AJABCNABCNDcABNdABNfDmABcUABcVAJABc0ABc0AJABfSABfSAJABfdABfdDmABipABipDkABk5ABk5DeABk6ABk6DmABk7ABk7DcABoXABoXDmABoYABoYDcABpgABpgAJABp1ABp8DmABp/ABp/DcABqwABq0DmABq1ABq6DcABq7ABq8DmABq9ABq9DcABq/ABrADcABrBABrCDmABrDABrEDcABrFABrJDmABrKABrKDcABrLABrODmABs0ABs0AHABtEABtEAJABtrABtrDmABtsABtsDcABttABtzDmABuqABurAJABvmABvmAHABvyABvzAJABw3ABw3AHABzQABzSDmABzUABzUABABzVABzZDcABzaABzbDmABzcABzfDcABzgABzgDmABziABzoABABztABztDcABz0ABz0DmABz4ABz5DmAB3AAB3BDmAB3CAB3CDcAB3DAB3JDmAB3KAB3KDcAB3LAB3MDmAB3NAB3NDqAB3OAB3ODWAB3PAB3PDcAB3QAB3QDKAB3RAB31DmAB32AB32DoAB33AB34DkAB35AB35DcAB36AB36DaAB37AB37DmAB38AB38DpAB39AB39DcAB3+AB3+DmAB3/AB3/DcACDQACDRDmACDSACDTABACDUACDXDmACDYACDaABACDbACDcDmACDhACDhDmACDlACDmABACDnACDnDmACDoACDoDcACDpACDpDmACDqACDrABACDsACDvDcACDwACDwDmACzvACzxDmAC1/AC1/AJAC3gAC3/DmADAqADAqDaADArADArDkADAsADAsDoADAtADAtDeADAuADAvDgADCZADCaAIAKZvAKZvDmAKZ0AKZ9DmAKaeAKafDmAKbwAKbxDmAKgGAKgGAJAKgsAKgsAJAKjEAKjEAJAKjgAKjxDmAKkrAKktDcAKlTAKlTAJAKmzAKmzAHAKnAAKnAAJAKqwAKqwDmAKqyAKqzDmAKq0AKq0DcAKq3AKq4DmAKq+AKq/DmAKrBAKrBDmAKr2AKr2AJAKvtAKvtAJAPseAPseAaAP4gAP4mDmAP4nAP4tDcAP4uAP4vDmAQH9AQH9DcAQLgAQLgDcAQN2AQN6DmAQoNAQoNDcAQoPAQoPDmAQo4AQo4DmAQo5AQo5ABAQo6AQo6DcAQo/AQo/AJAQrlAQrlDmAQrmAQrmDcAQ0kAQ0nDmAQ6rAQ6sDmAQ79AQ7/DcAQ9GAQ9HDcAQ9IAQ9KDmAQ9LAQ9LDcAQ9MAQ9MDmAQ9NAQ9QDcAQ+CAQ+CDmAQ+DAQ+DDcAQ+EAQ+EDmAQ+FAQ+FDcARBGARBGAJARBwARBwAJARB/ARB/AJARC5ARC5AJARC6ARC6AHAREAARECDmAREzARE0AJARFzARFzAHARHAARHAAJARHKARHKAHARI1ARI1AJARI2ARI2AHARLpARLpAHARLqARLqAJARM7ARM8AHARNNARNNAJARNmARNsDmARNwARN0DmARRCARRCAJARRGARRGAHARReARReDmARTCARTCAJARTDARTDAHARW/ARW/AJARXAARXAAHARY/ARY/AJARa2ARa2AJARa3ARa3AHARcrARcrAJARg5ARg5AJARg6ARg6AHARk9ARk+AJARlDARlDAHARngARngAJARo0ARo0AJARpHARpHAJARqZARqZAJARw/ARw/AJAR1CAR1CAHAR1EAR1FAJAR2XAR2XAJAR9BAR9CAJAWrwAWr0ABAWswAWs2DmAW/wAW/xAGAbyeAbyeABAdFlAdFmDYAdFnAdFpABAdFtAdFtDiAdFuAdFyDYAdF7AdGCDcAdGFAdGJDmAdGKAdGLDcAdGqAdGtDmAdJCAdJEDmAeAAAeAGDmAeAIAeAYDmAeAbAeAhDmAeAjAeAkDmAeAmAeAqDmAeCPAeCPDmAeEwAeE2DmAeKuAeKuDmAeLsAeLvDmAeTsAeTtDoAeTuAeTuDcAeTvAeTvDmAejQAejWDcAelEAelJDmAelKAelKAH";
static const char cap_ucd_decomp[] = "AADAAABBAAMAAADBAABBAAMBAADCAABBAAMCAADDAABBAAMDAADEAABBAAMIAADFAABBAAMKAADHAABDAAMnAADIAABFAAMAAADJAABFAAMBAADKAABFAAMCAADLAABFAAMIAADMAABJAAMAAADNAABJAAMBAADOAABJAAMCAADPAABJAAMIAADRAABOAAMDAADSAABPAAMAAADTAABPAAMBAADUAABPAAMCAADVAABPAAMDAADWAABPAAMIAADZAABVAAMAAADaAABVAAMBAADbAABVAAMCAADcAABVAAMIAADdAABZAAMBAADgAABhAAMAAADhAABhAAMBAADiAABhAAMCAADjAABhAAMDAADkAABhAAMIAADlAABhAAMKAADnAABjAAMnAADoAABlAAMAAADpAABlAAMBAADqAABlAAMCAADrAABlAAMIAADsAABpAAMAAADtAABpAAMBAADuAABpAAMCAADvAABpAAMIAADxAABuAAMDAADyAABvAAMAAADzAABvAAMBAAD0AABvAAMCAAD1AABvAAMDAAD2AABvAAMIAAD5AAB1AAMAAAD6AAB1AAMBAAD7AAB1AAMCAAD8AAB1AAMIAAD9AAB5AAMBAAD/AAB5AAMIAAEAAABBAAMEAAEBAABhAAMEAAECAABBAAMGAAEDAABhAAMGAAEEAABBAAMoAAEFAABhAAMoAAEGAABDAAMBAAEHAABjAAMBAAEIAABDAAMCAAEJAABjAAMCAAEKAABDAAMHAAELAABjAAMHAAEMAABDAAMMAAENAABjAAMMAAEOAABEAAMMAAEPAABkAAMMAAESAABFAAMEAAETAABlAAMEAAEUAABFAAMGAAEVAABlAAMGAAEWAABFAAMHAAEXAABlAAMHAAEYAABFAAMoAAEZAABlAAMoAAEaAABFAAMMAAEbAABlAAMMAAEcAABHAAMCAAEdAABnAAMCAAEeAABHAAMGAAEfAABnAAMGAAEgAABHAAMHAAEhAABnAAMHAAEiAABHAAMnAAEjAABnAAMnAAEkAABIAAMCAAElAABoAAMCAAEoAABJAAMDAAEpAABpAAMDAAEqAABJAAMEAAErAABpAAMEAAEsAABJAAMGAAEtAABpAAMGAAEuAABJAAMoAAEvAABpAAMoAAEwAABJAAMHAAE0AABKAAMCAAE1AABqAAMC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ACIEACIDAAM4ACIJACIIAAM4ACIMACILAAM4ACIkACIjAAM4ACImACIlAAM4ACJBACI8AAM4ACJEACJDAAM4ACJHACJFAAM4ACJJACJIAAM4ACJgAAA9AAM4ACJiACJhAAM4ACJtACJNAAM4ACJuAAA8AAM4ACJvAAA+AAM4ACJwACJkAAM4ACJxACJlAAM4ACJ0ACJyAAM4ACJ1ACJzAAM4ACJ4ACJ2AAM4ACJ5ACJ3AAM4ACKAACJ6AAM4ACKBACJ7AAM4ACKEACKCAAM4ACKFACKDAAM4ACKIACKGAAM4ACKJACKHAAM4ACKsACKiAAM4ACKtACKoAAM4ACKuACKpAAM4ACKvACKrAAM4ACLgACJ8AAM4ACLhACJ9AAM4ACLiACKRAAM4ACLjACKSAAM4ACLqACKyAAM4ACLrACKzAAM4ACLsACK0AAM4ACLtACK1AAM4ACMpADAIAAAAACMqADAJAAAAACrcACrdAAM4ADBMADBLADCZADBOADBNADCZADBQADBPADCZADBSADBRADCZADBUADBTADCZADBWADBVADCZADBYADBXADCZADBaADBZADCZADBcADBbADCZADBeADBdADCZADBgADBfADCZADBiADBhADCZADBlADBkADCZADBnADBmADCZADBpADBoADCZADBwADBvADCZADBxADBvADCaADBzADByADCZADB0ADByADCaADB2ADB1ADCZADB3ADB1ADCaADB5ADB4ADCZADB6ADB4ADCaADB8ADB7ADCZADB9ADB7ADCaADCUADBGADCZADCeADCdADCZADCsADCrADCZADCuADCtADCZADCwADCvADCZADCyADCxADCZADC0ADCzADCZADC2ADC1ADCZADC4ADC3ADCZADC6ADC5ADCZADC8ADC7ADCZADC+ADC9ADCZADDAADC/ADCZADDCADDBADCZADDFADDEADCZADDHADDGADCZADDJADDIADCZADDQADDPADCZADDRADDPADCaADDTADDSADCZADDUADDSADCaADDWADDVADCZADDXADDVADCaADDZADDYADCZADDaADDYADCaADDcADDbADCZADDdADDbADCaADD0ADCmADCZADD3ADDvADCZADD4ADDwADCZADD5ADDxADCZADD6ADDyADCZADD+ADD9ADCZAPkAAIxIAAAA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";
static const char cap_ucd_comp[] = "AAA8AAM4ACJuAAA9AAM4ACJgAAA+AAM4ACJvAABBAAMAAADAAABBAAMBAADBAABBAAMCAADCAABBAAMDAADDAABBAAMEAAEAAABBAAMGAAECAABBAAMHAAImAABBAAMIAADEAABBAAMJAB6iAABBAAMKAADFAABBAAMMAAHNAABBAAMPAAIAAABBAAMRAAICAABBAAMjAB6gAABBAAMlAB4AAABBAAMoAAEEAABCAAMHAB4CAABCAAMjAB4EAABCAAMxAB4GAABDAAMBAAEGAABDAAMCAAEIAABDAAMHAAEKAABDAAMMAAEMAABDAAMnAADHAABEAAMHAB4KAABEAAMMAAEOAABEAAMjAB4MAABEAAMnAB4QAABEAAMtAB4SAABEAAMxAB4OAABFAAMAAADIAABFAAMBAADJAABFAAMCAADKAABFAAMDAB68AABFAAMEAAESAABFAAMGAAEUAABFAAMHAAEWAABFAAMIAADLAABFAAMJAB66AABFAAMMAAEaAABFAAMPAAIEAABFAAMRAAIGAABFAAMjAB64AABFAAMnAAIoAABFAAMoAAEYAABFAAMtAB4YAABFAAMwAB4aAABGAAMHAB4eAABHAAMBAAH0AABHAAMCAAEcAABHAAMEAB4gAABHAAMGAAEeAABHAAMHAAEgAABHAAMMAAHmAABHAAMnAAEiAABIAAMCAAEkAABIAAMHAB4iAABIAAMIAB4mAABIAAMMAAIeAABIAAMjAB4kAABIAAMnAB4oAABIAAMuAB4qAABJAAMAAADMAABJAAMBAADNAABJAAMCAADOAABJAAMDAAEoAABJAAMEAAEqAABJAAMGAAEsAABJAAMHAAEwAABJAAMIAADPAABJAAMJAB7IAABJAAMMAAHPAABJAAMPAAIIAABJAAMRAAIKAABJAAMjAB7KAABJAAMoAAEuAABJAAMwAB4sAABKAAMCAAE0AABLAAMBAB4wAABLAAMMAAHoAABLAAMjAB4yAABLAAMnAAE2AABLAAMxAB40AABMAAMBAAE5AABMAAMMAAE9AABMAAMjAB42AABMAAMnAAE7AABMAAMtAB48AABMAAMxAB46AABNAAMBAB4+AABNAAMHAB5AAABNAAMjAB5CAABOAAMAAAH4AABOAAMBAAFDAABOAAMDAADRAABOAAMHAB5EAABOAAMMAAFHAABOAAMjAB5GAABOAAMnAAFFAABOAAMtAB5KAABOAAMxAB5IAABPAAMAAADSAABPAAMBAADTAABPAAMCAADUAABPAAMDAADVAABPAAMEAAFMAABPAAMGAAFOAABPAAMHAAIuAABPAAMIAADWAABPAAMJAB7OAABPAAMLAAFQAABPAAMMAAHRAABPAAMPAAIMAABPAAMRAAIOAABPAAMbAAGgAABPAAMjAB7MAABPAAMoAAHqAABQAAMBAB5UAABQAAMHAB5WAABSAAMBAAFUAABSAAMHAB5YAABSAAMMAAFYAABSAAMPAAIQAABSAAMRAAISAABSAAMjAB5aAABSAAMnAAFWAABSAAMxAB5eAABTAAMBAAFaAABTAAMCAAFcAABTAAMHAB5gAABTAAMMAAFgAABTAAMjAB5iAABTAAMmAAIYAABTAAMnAAFeAABUAAMHAB5qAABUAAMMAAFkAABUAAMjAB5sAABUAAMmAAIaAABUAAMnAAFiAABUAAMtAB5wAABUAAMxAB5uAABVAAMAAADZAABVAAMBAADaAABVAAMCAADbAABVAAMDAAFoAABVAAMEAAFqAABVAAMGAAFsAABVAAMIAADcAABVAAMJAB7mAABVAAMKAAFuAABVAAMLAAFwAABVAAMMAAHTAABVAAMPAAIUAABVAAMRAAIWAABVAAMbAAGvAABVAAMjAB7kAABVAAMkAB5yAABVAAMoAAFyAABVAAMtAB52AABVAAMwAB50AABWAAMDAB58AABWAAMjAB5+AABXAAMAAB6AAABXAAMBAB6CAABXAAMCAAF0AABXAAMHAB6GAABXAAMIAB6EAABXAAMjAB6IAABYAAMHAB6KAABYAAMIAB6MAABZAAMAAB7yAABZAAMBAADdAABZAAMCAAF2AABZAAMDAB74AABZAAMEAAIyAABZAAMHAB6OAABZAAMIAAF4AABZAAMJAB72AABZAAMjAB70AABaAAMBAAF5AABaAAMCAB6QAABaAAMHAAF7AABaAAMMAAF9AABaAAMjAB6SAABaAAMxAB6UAABhAAMAAADgAABhAAMBAADhAABhAAMCAADiAABhAAMDAADjAABhAAMEAAEBAABhAAMGAAEDAABhAAMHAAInAABhAAMIAADkAABhAAMJAB6jAABhAAMKAADlAABhAAMMAAHOAABhAAMPAAIBAABhAAMRAAIDAABhAAMjAB6hAABhAAMlAB4BAABhAAMoAAEFAABiAAMHAB4DAABiAAMjAB4FAABiAAMxAB4HAABjAAMBAAEHAABjAAMCAAEJAABjAAMHAAELAABjAAMMAAENAABjAAMnAADnAABkAAMHAB4LAABkAAMMAAEPAABkAAMjAB4NAABkAAMnAB4RAABkAAMtAB4TAABkAAMxAB4PAABlAAMAAADoAABlAAMBAADpAABlAAMCAADqAABlAAMDAB69AABlAAMEAAETAABlAAMGAAEVAABlAAMHAAEXAABlAAMIAADrAABlAAMJAB67AABlAAMMAAEbAABlAAMPAAIFAABlAAMRAAIHAABlAAMjAB65AABlAAMnAAIpAABlAAMoAAEZAABlAAMtAB4ZAABlAAMwAB4bAABmAAMHAB4fAABnAAMBAAH1AABnAAMCAAEdAABnAAMEAB4hAABnAAMGAAEfAABnAAMHAAEhAABnAAMMAAHnAABnAAMnAAEjAABoAAMCAAElAABoAAMHAB4jAABoAAMIAB4nAABoAAMMAAIfAABoAAMjAB4lAABoAAMnAB4pAABoAAMuAB4rAABoAAMxAB6WAABpAAMAAADsAABpAAMBAADtAABpAAMCAADuAABpAAMDAAEpAABpAAMEAAErAABpAAMGAAEtAABpAAMIAADvAABpAAMJAB7JAABpAAMMAAHQAABpAAMPAAIJAABpAAMRAAILAABpAAMjAB7LAABpAAMoAAEvAABpAAMwAB4tAABqAAMCAAE1AABqAAMMAAHwAABrAAMBAB4xAABrAAMMAAHpAABrAAMjAB4zAABrAAMnAAE3AABrAAMxAB41AABsAAMBAAE6AABsAAMMAAE+AABsAAMjAB43AABsAAMnAAE8AABsAAMtAB49AABsAAMxAB47AABtAAMBAB4/AABtAAMHAB5BAABtAAMjAB5DAABuAAMAAAH5AABuAAMBAAFEAABuAAMDAADxAABuAAMHAB5FAABuAAMMAAFIAABuAAMjAB5HAABuAAMnAAFGAABuAAMtAB5LAABuAAMxAB5JAABvAAMAAADyAABvAAMBAADzAABvAAMCAAD0AABvAAMDAAD1AABvAAMEAAFNAABvAAMGAAFPAABvAAMHAAIvAABvAAMIAAD2AABvAAMJAB7PAABvAAMLAAFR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AB9lAANFAB+lAB9mAANFAB+mAB9nAANFAB+nAB9oAAMAAB9qAB9oAAMBAB9sAB9oAANCAB9uAB9oAANFAB+oAB9pAAMAAB9rAB9pAAMBAB9tAB9pAANCAB9vAB9pAANFAB+pAB9qAANFAB+qAB9rAANFAB+rAB9sAANFAB+sAB9tAANFAB+tAB9uAANFAB+uAB9vAANFAB+vAB9wAANFAB+yAB90AANFAB/CAB98AANFAB/yAB+2AANFAB+3AB+/AAMAAB/NAB+/AAMBAB/OAB+/AANCAB/PAB/GAANFAB/HAB/2AANFAB/3AB/+AAMAAB/dAB/+AAMBAB/eAB/+AANCAB/fACGQAAM4ACGaACGSAAM4ACGbACGUAAM4ACGuACHQAAM4ACHNACHSAAM4ACHPACHUAAM4ACHOACIDAAM4ACIEACIIAAM4ACIJACILAAM4ACIMACIjAAM4ACIkACIlAAM4ACImACI8AAM4ACJBACJDAAM4ACJEACJFAAM4ACJHACJIAAM4ACJJACJNAAM4ACJtACJhAAM4ACJiACJkAAM4ACJwACJlAAM4ACJxACJyAAM4ACJ0ACJzAAM4ACJ1ACJ2AAM4ACJ4ACJ3AAM4ACJ5ACJ6AAM4ACKAACJ7AAM4ACKBACJ8AAM4ACLgACJ9AAM4ACLhACKCAAM4ACKEACKDAAM4ACKFACKGAAM4ACKIACKHAAM4ACKJACKRAAM4ACLiACKSAAM4ACLjACKiAAM4ACKsACKoAAM4ACKtACKpAAM4ACKuACKrAAM4ACKvACKyAAM4ACLqACKzAAM4ACLrACK0AAM4ACLsACK1AAM4ACLtADBGADCZADCUADBLADCZADBMADBNADCZADBOADBPADCZADBQADBRADCZADBSADBTADCZADBUADBVADCZADBWADBXADCZADBYADBZADCZADBaADBbADCZADBcADBdADCZADBeADBfADCZADBgADBhADCZADBiADBkADCZADBlADBmADCZADBnADBoADCZADBpADBvADCZADBwADBvADCaADBxADByADCZADBzADByADCaADB0ADB1ADCZADB2ADB1ADCaADB3ADB4ADCZADB5ADB4ADCaADB6ADB7ADCZADB8ADB7ADCaADB9ADCdADCZADCeADCmADCZADD0ADCrADCZADCsADCtADCZADCuADCvADCZADCwADCxADCZADCyADCzADCZADC0ADC1ADCZADC2ADC3ADCZADC4ADC5ADCZADC6ADC7ADCZADC8ADC9ADCZADC+ADC/ADCZADDAADDBADCZADDCADDEADCZADDFADDGADCZADDHADDIADCZADDJADDPADCZADDQADDPADCaADDRADDSADCZADDTADDSADCaADDUADDVADCZADDWADDVADCaADDXADDYADCZADDZADDYADCaADDaADDbADCZADDcADDbADCaADDdADDvADCZADD3ADDwADCZADD4ADDxADCZADD5ADDyADCZADD6ADD9ADCZADD+ARCZARC6ARCaARCbARC6ARCcARClARC6ARCrARExAREnAREuAREyAREnAREvARNHARM+ARNLARNHARNXARNMARS5ARSwARS8ARS5ARS6ARS7ARS5ARS9ARS+ARW4ARWvARW6ARW5ARWvARW7ARk1ARkwARk4";
static const char cap_ucd_bfmap[] = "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AKgACB2A2AKgACB3A3AKgACB4A4AKgACB/BuACAACCAAwACgACCBAwAIAACCBAxACgACCCAyACgACCDAzACgACCEA0AKgACCFA1AKgACCGA2AKgACCHA3AKgACCIA4AKgACCJA5AKgACCnBQACAACECBDAKgACEHBFAKgACEKBnAKgACELBIAKgACEMBIAKgACENBIAKgACEOBoAKgACEQBJAKgACERBJAKgACESBMAKgACETBsAKgACEVBOAKgACEYBQAKgACEZBQAKgACEaBRAKgACEbBSAKgACEcBSAKgACEdBSAKgACEkBaAKgACEoBaAKgACEqBLAKgACEsBCAKgACEtBDAKgACEuBlAKgACEvBlAKgACEwBFAKgACExBGAKgACEzBNAKgACE0BvAKgACISAtAKgACIaB2ADAACIeA4ACAACIpBuACAACI8B+AKgACUAAtAHAACUCAtAIgACUMAtANgACUUBMANgACUYAtANgACUsAtACAACUsBUANgACU0AtACAACVQAtACAACVSAtABAACVUAtAMgACVYBMABAACVZBMABAACVaBMANgACVbAtABAACVcAtABAACVdAtANgACVkAtACAACVkBUABAACVlAtACAACVlBUABAACVmAtACAACVmBUANgACVnAtACAACVoAtACAACVpAtACAACWAAtANgACWEAtANgACWIAtANgACWRAtANgACWSAtANgACWTAtANgAP8EAkD/hAP8NAtD/hAP8QAwD/hAP8RAxD/hAP8SAyD/hAP8TAzD/hAP8UA0D/hAP8VA1D/hAP8WA2D/hAP8XA3D/hAP8YA4D/hAP8ZA5D/hAP8hBBD/hAP8iBCD/hAP8jBDD/hAP8kBED/hAP8lBFD/hAP8mBGD/hAP8nBHD/hAP8oBID/hAP8pBJD/hAP8qBKD/hAP8rBLD/hAP8sBMD/hAP8tBND/hAP8uBOD/hAP8vBPD/hAP8wBQD/hAP8xBRD/hAP8yBSD/hAP8zBTD/hAP80BUD/hAP81BVD/hAP82BWD/hAP83BXD/hAP84BYD/hAP85BZD/hAP86BaD/hAP9BBhD/hAP9CBiD/hAP9DBjD/hAP9EBkD/hAP9FBlD/hAP9GBmD/hAP9HBnD/hAP9IBoD/hAP9JBpD/hAP9KBqD/hAP9LBrD/hAP9MBsD/hAP9NBtD/hAP9OBuD/hAP9PBvD/hAP9QBwD/hAP9RBxD/hAP9SByD/hAP9TBzD/hAP9UB0D/hAP9VB1D/hAP9WB2D/hAP9XB3D/hAP9YB4D/hAP9ZB5D/hAP9aB6D/hAP9eB+D/h";
/* END GENERATED unicode-names */
/* The data of the exact-name rule on a directory that folds names (cap_fs_fold_key, cap_fs_exact). */
/* BEGIN GENERATED unicode-fold (tools/unicode/gen_names.py, UCD 15.1.0; do not edit) */
static const char cap_ucd_fold[] = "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ABDNAC0tAAAAAAAAABP4ABPwAAAAAAAAABP5ABPxAAAAAAAAABP6ABPyAAAAAAAAABP7ABPzAAAAAAAAABP8ABP0AAAAAAAAABP9ABP1AAAAAAAAAByAAAQyAAAAAAAAAByBAAQ0AAAAAAAAAByCAAQ+AAAAAAAAAByDAARBAAAAAAAAAByEAARCAAAAAAAAAByFAARCAAAAAAAAAByGAARKAAAAAAAAAByHAARjAAAAAAAAAByIAKZLAAAAAAAAAByQABDQAAAAAAAAAByRABDRAAAAAAAAABySABDSAAAAAAAAAByTABDTAAAAAAAAAByUABDUAAAAAAAAAByVABDVAAAAAAAAAByWABDWAAAAAAAAAByXABDXAAAAAAAAAByYABDYAAAAAAAAAByZABDZAAAAAAAAAByaABDaAAAAAAAAABybABDbAAAAAAAAABycABDcAAAAAAAAABydABDdAAAAAAAAAByeABDeAAAAAAAAAByfABDfAAAAAAAAABygABDgAAAAAAAAAByhABDhAAAAAAAAAByiABDiAAAAAAAAAByjABDjAAAAAAAAABykABDkAAAAAAAAABylABDlAAAAAAAAABymABDmAAAAAAAAABynABDnAAAAAAAAAByoABDoAAAAAAAAABypABDpAAAAAAAAAByqABDqAAAAAAAAAByrABDrAAAAAAAAABysABDsAAAAAAAAABytABDtAAAAAAAAAByuABDuAAAAAAAAAByvABDvAAAAAAAAABywABDwAAAAAAAAAByxABDxAAAAAAAAAByyABDyAAAAAAAAAByzABDzAAAAAAAAABy0ABD0AAAAAAAAABy1ABD1AAAAAAAAABy2ABD2AAAAAAAAABy3ABD3AAAAAAAAABy4ABD4AAAAAAAAABy5ABD5AAAAAAAAABy6ABD6AAAAAAAAABy9ABD9AAAAAAAAABy+ABD+AAAAAAAAABy/ABD/AAAAAAAAAB4AAB4BAAAAAAAAAB4CAB4DAAAAAAAAAB4EAB4FAAAAAAAAAB4GAB4HAAAAAAAAAB4IAB4JAAAAAAAAAB4KAB4LAAAAAAAAAB4MAB4NAAAAAAAAAB4OAB4PAAAAAAAAAB4QAB4RAAAAAAAAAB4SAB4TAAAAAAAAAB4UAB4VAAAAAAAAAB4WAB4XAAAAAAAAAB4YAB4ZAAAAAAAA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ACTDACTdAAAAAAAAACTEACTeAAAAAAAAACTFACTfAAAAAAAAACTGACTgAAAAAAAAACTHACThAAAAAAAAACTIACTiAAAAAAAAACTJACTjAAAAAAAAACTKACTkAAAAAAAAACTLACTlAAAAAAAAACTMACTmAAAAAAAAACTNACTnAAAAAAAAACTOACToAAAAAAAAACTPACTpAAAAAAAAACwAACwwAAAAAAAAACwBACwxAAAAAAAAACwCACwyAAAAAAAAACwDACwzAAAAAAAAACwEACw0AAAAAAAAACwFACw1AAAAAAAAACwGACw2AAAAAAAAACwHACw3AAAAAAAAACwIACw4AAAAAAAAACwJACw5AAAAAAAAACwKACw6AAAAAAAAACwLACw7AAAAAAAAACwMACw8AAAAAAAAACwNACw9AAAAAAAAACwOACw+AAAAAAAAACwPACw/AAAAAAAAACwQACxAAAAAAAAAACwRACxBAAAAAAAAACwSACxCAAAAAAAAACwTACxDAAAAAAAAACwUACxEAAAAAAAAACwVACxFAAAAAAAAACwWACxGAAAAAAAAACwXACxHAAAAAAAAACwYACxIAAAAAAAAACwZACxJAAAAAAAAACwaACxKAAAAAAAAACwbACxLAAAAAAAAACwcACxMAAAAAAAAACwdACxNAAAAAAAAACweACxOAAAAAAAAACwfACxPAAAAAAAAACwgACxQAAAAAAAAACwhACxRAAAAAAAAACwiACxSAAAAAAAAACwjACxTAAAAAAAAACwkACxUAAAAAAAAACwlACxVAAAAAAAAACwmACxWAAAAAAAAACwnACxXAAAAAAAAACwoACxYAAAAAAAAACwpACxZAAAAAAAAACwqACxaAAAAAAAAACwrACxbAAAAAAAAACwsACxcAAAAAAAAACwtACxdAAAAAAAAACwuACxeAAAAAAAAACwvACxfAAAAAAAAACxgACxhAAAAAAAAACxiAAJrAAAAAAAAACxjAB19AAAAAAAAACxkAAJ9AAAAAAAAACxnACxoAAAAAAAAACxpACxqAAAAAAAAACxrACxsAAAAAAAAACxtAAJRAAAAAAAAACxuAAJxAAAAAAAAACxvAAJQAAAAAAAAACxwAAJSAAAAAAAAACxyACxzAAAAAAAAACx1ACx2AAAAAAAAACx+AAI/AAAAAAAAACx/AAJAAAAAAAAAACyAACyBAAAAAAAAACyCACyDAAAAAAAAACyEACyFAAAAAAAAACyGACyHAAAAAAAAACyIACyJAAAAAAAAACyKACyLAAAAAAAAACyMACyNAAAAAAAAACyOACyPAAAAAAAAACyQACyRAAAAAAAAACySACyTAAAAAAAAACyUACyVAAAAAAAAACyWACyXAAAAAAAAACyYACyZAAAAAAAAACyaACybAAAAAAAAACycACydAAAAAAAAACyeACyfAAAAAAAAACygACyhAAAAAAAAACyiACyjAAAAAAAAACykACylAAAAAAAAACymACynAAAAAAAAACyoACypAAAAAAAAACyqACyrAAAAAAAAACysACytAAAAAAAAACyuACyvAAAAAAAAACywACyxAAAAAAAAACyyACyzAAAAAAAAACy0ACy1AAAAAAAAACy2ACy3AAAAAAAAACy4ACy5AAAAAAAAACy6ACy7AAAAAAAAACy8ACy9AAAAAAAAACy+ACy/AAAAAAAAACzAACzBAAAAAAAAACzCACzDAAAAAAAAACzEACzFAAAAAAAAACzGACzHAAAAAAAAACzIACzJAAAAAAAAACzKACzLAAAAAAAAACzMACzNAAAAAAAAACzOACzPAAAAAAAAACzQACzRAAAAAAAAACzSACzTAAAAAAAAACzUACzVAAAAAAAAACzWACzXAAAAAAAAACzYACzZAAAAAAAAACzaACzbAAAAAAAAACzcACzdAAAAAAAAACzeACzfAAAAAAAAACzgACzhAAAAAAAAACziACzjAAAAAAAAACzrACzsAAAAAAAAACztACzuAAAAAAAAACzyACzzAAAAAAAAAKZAAKZBAAAAAAAAAKZCAKZDAAAAAAAAAKZEAKZFAAAAAAAAAKZGAKZHAAAAAAAAAKZIAKZJAAAAAAAAAKZKAKZLAAAAAAAAAKZMAKZNAAAAAAAAAKZOAKZPAAAAAAAAAKZQAKZRAAAAAAAAAKZSAKZTAAAAAAAAAKZUAKZVAAAAAAAAAKZWAKZXAAAAAAAAAKZYAKZZAAAAAAAAAKZaAKZbAAAAAAAAAKZcAKZdAAAAAAAAAKZeAKZfAAAAAAAAAKZgAKZhAAAAAAAAAKZiAKZjAAAAAAAAAKZkAKZlAAAAAAAAAKZmAKZnAAAAAAAAAKZoAKZpAAAAAAAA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";
static const char cap_ucd_ignore[] = "AACtAACtAANPAANPAAYcAAYcABFfABFgABe0ABe1ABgLABgPACALACAPACAqACAuACBgACBvADFkADFkAP4AAP4PAP7/AP7/AP+gAP+gAP/wAP/4AbygAbyjAdFzAdF6DgAADg//";
static const char cap_ucd_foldclass[] = "AAA7AAA7BAAA8AAA+CAABBAABaBAABgAAB6BAACoAACoCAAC0AAC1BAAC3AAC3BAADAAADWBAADYAAD2BAAD4AAEwBAAEyAAE3BAAE5AAGMBAAGOAAGaBAAGcAAGpBAAGsAAG5BAAG8AAG9BAAG/AAG/BAAHEAAIgBAAIiAAIzBAAI6AAJUBAAJWAAJXBAAJZAAJZBAAJbAAJcBAAJgAAJhBAAJjAAJjBAAJlAAJmBAAJoAAJsBAAJvAAJvBAAJxAAJyBAAJ1AAJ1BAAJ9AAJ9BAAKAAAKABAAKCAAKDBAAKHAAKMBAAKSAAKSBAAKdAAKeBAAK5AAK5BAAK8AAK8CAAMAAAMBBAAMIAAMICAAMTAAMTBAANAAANBBAANDAANFBAANwAAN0BAAN2AAN3BAAN7AAN/BAAOFAAOKBAAOMAAOMBAAOOAAOhBAAOjAAPRBAAPSAAPSCAAPTAAP1BAAP3AAP7BAAP9AASBBAASKAAUvBAAUxAAVWBAAVhAAWHBAAXQAAXWCAAXYAAXcCAAXeAAXeCAAXgAAXhCAAXjAAXkCAAXmAAXqCAAXyAAXyCAAYiAAYmBAAYnAAYnCAAZIAAZICAAZKAAZKCAAbAAAbABAAbBAAbBCAAbCAAbCBAAbSAAbSCAAbTAAbTBAAbVAAbVCAAkVAAkXCAAkcAAkcCAAkhAAkiCAAkoAAkoCAAkpAAkpBAAkrAAkrCAAkvAAkwCAAkxAAkxBAAkzAAkzCAAk0AAk0BAAlYAAlfBAAmhAAmiCAAmvAAmvCAAnHAAnHCAAnLAAnMBAAncAAndBAAnfAAnfBAAoWAAoXCAAocAAocCAAorAAorCAAoyAAoyCAAozAAozBAAo2AAo2BAAo4AAo4CAApZAApbBAApeAApeBAAshAAsiCAAtHAAtHCAAtIAAtIBAAtLAAtMBAAtcAAtdBAAuSAAuSCAAuUAAuUBAAvGAAvHCAAvKAAvMBAAxGAAxGCAAxIAAxIBAAy/AAy/CAAzAAAzABAAzGAAzGCAAzHAAzIBAAzKAAzLBAA1GAA1HCAA1KAA1MBAA3ZAA3ZCAA3aAA3aBAA3cAA3eBAA9AAA9ACAA9CAA9CCAA9DAA9DBAA9MAA9MCAA9NAA9NBAA9RAA9RCAA9SAA9SBAA9WAA9WCAA9XAA9XBAA9bAA9bCAA9cAA9cBAA9pAA9pBAA9xAA9xCAA9zAA9zBAA91AA92BAA94AA94BAA+BAA+BBAA+QAA+QCAA+SAA+SCAA+TAA+TBAA+cAA+cCAA+dAA+dBAA+hAA+hCAA+iAA+iBAA+mAA+mCAA+nAA+nBAA+rAA+rCAA+sAA+sBAA+yAA+zCAA+5AA+5BABAlABAlCABAmABAmBABCgABDFBABDHABDHBABDNABDNBABDQABD6BABD9ABD/BABEAABESCABOgABP1BABP4ABP9BABsFABsFCABsGABsGBABsHABsHCABsIABsIBABsJABsJCABsKABsKBABsLABsLCABsMABsMBABsNABsNCABsOABsOBABsRABsRCABsSABsSBABs6ABs6CABs7ABs7BABs8ABs8CABs9ABs9BABs+ABs/CABtAABtBBABtCABtCCABtDABtDBAByAAByIBAByQABy6BABy9ABy/BAB15AB15BAB19AB19BAB2OAB2OBAB4AAB6bBAB6eAB6eBAB6gAB8VBAB8YAB8dBAB8gAB9FBAB9IAB9NBAB9QAB9XBAB9ZAB9ZBAB9bAB9bBAB9dAB9dBAB9fAB99BAB+AAB+0BAB+2AB+8BAB++AB++BAB+/AB+/CAB/BAB/EBAB/GAB/TBAB/WAB/bBAB/dAB/vBAB/yAB/0BAB/2AB/9BAB/+AB/+CACAAACADBACEmACEmBACEqACErBACEyACEyBACFOACFOBACFgACF/BACGDACGEBACGQACGQCACGSACGSCACGUACGUCACGaACGbBACGuACGuBACHNACHPBACHQACHQCACHSACHSCACHUACHUCACIDACIDCACIEACIEBACIIACIICACIJACIJBACILACILCACIMACIMBACIjACIjCACIkACIkBACIlACIlCACImACImBACI8ACI8CACJBACJBBACJDACJDCACJEACJEBACJFACJFCACJHACJHBACJIACJICACJJACJJBACJNACJNCACJgACJgBACJhACJhCACJiACJiBACJkACJlCACJtACJxBACJyACJzCACJ0ACJ1BACJ2ACJ3CACJ4ACJ5BACJ6ACJ9CACKAACKBBACKCACKDCACKEACKFBACKGACKHCACKIACKJBACKRACKSCACKiACKiCACKoACKpCACKrACKrCACKsACKvBACKyACK1CACLgACLjBACLqACLtBACMpACMqBACS2ACTpBACrcACrcBACrdACrdCACwAACxwBACxyACxzBACx1ACx2BACx+ACzjBACzrACzuBACzyACzzBAC0AAC0lBAC0nAC0nBAC0tAC0tBADAIADAJBADBGADBGCADBLADBLCADBMADBMBADBNADBNCADBOADBOBADBPADBPCADBQADBQBADBRADBRCADBSADBSBADBTADBTCADBUADBUBADBVADBVCADBWADBWBADBXADBXCADBYADBYBADBZADBZCADBaADBaBADBbADBbCADBcADBcBADBdADBdCADBeADBeBADBfADBfCADBgADBgBADBhADBhCADBiADBiBADBkADBkCADBlADBlBADBmADBmCADBnADBnBADBoADBoCADBpADBpBADBvADBvCADBwADBxBADByADByCADBzADB0BADB1ADB1CADB2ADB3BADB4ADB4CADB5ADB6BADB7ADB7CADB8ADB9BADCUADCUBADCdADCdCADCeADCeBADCmADCmCADCrADCrCADCsADCsBADCtADCtCADCuADCuBADCvADCvCADCwADCwBADCxADCxCADCyADCyBADCzADCzCADC0ADC0BADC1ADC1CADC2ADC2BADC3ADC3CADC4ADC4BADC5ADC5CADC6ADC6BADC7ADC7CADC8ADC8BADC9ADC9CADC+ADC+BADC/ADC/CADDAADDABADDBADDBCADDCADDCBADDEADDECADDFADDFBADDGADDGCADDHADDHBADDIADDICADDJADDJBADDPADDPCADDQADDRBADDSADDSCADDTADDUBADDVADDVCADDWADDXBADDYADDYCADDZADDaBADDbADDbCADDcADDdBADDvADDyCADD0ADD0BADD3ADD6BADD9ADD9CADD+ADD+BADSeADSeBADS5ADS5BADS7ADS7BADTfADTfBADUVADUVBADbuADbuBADb8ADb8BADeBADeBBADgvADgvBADhiADhiBADh8ADh8BADjHADjHBADjjADjjBADkcADkcBADk6ADk6BADouADouBADpsADpsBADrkADrkBADsIADsIBADsZADsZBADtJADtJBADudADudBADwYADwYBADxOADxOBAD0zAD0zBAD2WAD2WBAD6sAD6sBAD64AD64BAD8bAD8bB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";
static const char cap_ucd_partner[] = "AAA7AAN+AABgAB/vAABhAABBAABiAABCAABjAABDAABkAABEAABlAABFAABmAABGAABnAABHAABoAABIAABpAABJAABqAABKAABrAABLAABsAABMAABtAABNAABuAABOAABvAABPAABwAABQAABxAABRAAByAABSAABzAABTAAB0AABUAAB1AABVAAB2AABWAAB3AABXAAB4AABYAAB5AABZAAB6AABaAAC0AB/9AAC3AAOHAADmAADGAADwAADQAAD4AADYAAD+AADeAAERAAEQAAEnAAEmAAEzAAEyAAFAAAE/AAFCAAFBAAFLAAFKAAFTAAFSAAFnAAFmAAGDAAGCAAGFAAGEAAGIAAGHAAGMAAGLAAGSAAGRAAGVAAH2AAGZAAGYAAGeAAIgAAGjAAGiAAGlAAGkAAGoAAGnAAGtAAGsAAG0AAGzAAG2AAG1AAG5AAG4AAG9AAG8AAG/AAH3AAHGAAHEAAHJAAHHAAHMAAHKAAHdAAGOAAHlAAHkAAHzAAHxAAIdAAIcAAIjAAIiAAIlAAIkAAJTAAGBAAJUAAGGAAJWAAGJAAJXAAGKAAJZAAGPAAJbAAGQAAJgAAGTAAJjAAGUAAJoAAGXAAJpAAGWAAJvAAGcAAJyAAGdAAJ1AAGfAAKAAAGmAAKDAAGpAAKIAAGuAAKKAAGxAAKLAAGyAAKSAAG3AAK5AAN0AAMAAANAAAMBAANBAAMTAANDAAOxAAORAAOyAAOSAAOzAAOTAAO0AAOUAAO1AAOVAAO2AAOWAAO3AAOXAAO4AAOYAAO5AANFAAO6AAOaAAO7AAObAAO8AAC1AAO9AAOdAAO+AAOeAAO/AAOfAAPAAAOgAAPBAAOhAAPDAAOjAAPEAAOkAAPFAAOlAAPGAAOmAAPHAAOnAAPIAAOoAAPJAAOpAAPZAAPYAAPbAAPaAAPdAAPcAAPfAAPeAAPhAAPgAAPjAAPiAAPlAAPkAAPnAAPmAAPpAAPoAAPrAAPqAAPtAAPsAAPvAAPuAAQwAAQQAAQxAAQRAAQyAAQSAAQzAAQTAAQ0AAQUAAQ1AAQVAAQ2AAQWAAQ3AAQXAAQ4AAQYAAQ6AAQaAAQ7AAQbAAQ8AAQcAAQ9AAQdAAQ+AAQeAAQ/AAQfAARAAAQgAARBAAQhAARCAAQiAARDAAQjAAREAAQkAARFAAQlAARGAAQmAARHAAQnAARIAAQoAARJAAQpAARKAAQqAARLAAQrAARMAAQsAARNAAQtAAROAAQuAARPAAQvAARSAAQCAARUAAQEAARVAAQFAARWAAQGAARYAAQIAARZAAQJAARaAAQKAARbAAQLAARfAAQPAARhAARgAARjAARiAARlAARkAARnAARmAARpAARoAARrAARqAARtAARsAARvAARuAARxAARwAARzAARyAAR1AAR0AAR5AAR4AAR7AAR6AAR9AAR8AAR/AAR+AASBAASAAASLAASKAASNAASMAASPAASOAASRAASQAASTAASSAASVAASUAASXAASWAASZAASYAASbAASaAASdAAScAASfAASeAAShAASgAASjAASiAASlAASkAASnAASmAASpAASoAASrAASqAAStAASsAASvAASuAASxAASwAASzAASyAAS1AAS0AAS3AAS2AAS5AAS4AAS7AAS6AAS9AAS8AAS/AAS+AATEAATDAATGAATFAATIAATHAATKAATJAATMAATLAATOAATNAATVAATUAATZAATYAAThAATgAATpAAToAAUBAAUAAAUDAAUCAAUFAAUEAAUHAAUGAAUJAAUIAAULAAUKAAUNAAUMAAUPAAUOAAVhAAUxAAViAAUyAAVjAAUzAAVkAAU0AAVlAAU1AAVmAAU2AAVnAAU3AAVoAAU4AAVpAAU5AAVqAAU6AAVrAAU7AAVsAAU8AAVtAAU9AAVuAAU+AAVvAAU/AAVwAAVAAAVxAAVBAAVyAAVCAAVzAAVDAAV0AAVEAAV1AAVFAAV2AAVGAAV3AAVHAAV4AAVIAAV5AAVJAAV6AAVKAAV7AAVLAAV8AAVMAAV9AAVNAAV+AAVOAAV/AAVPAAWAAAVQAAWBAAVRAAWCAAVSAAWDAAVTAAWEAAVUAAWFAAVVAAWGAAVWACACACAAACADACABACFwACFgACFxACFhACFyACFiACFzACFjACF0ACFkACF1ACFlACF2ACFmACF3ACFnACF4ACFoACF5ACFpACF6ACFqACF7ACFrACF8ACFsACF9ACFtACF+ACFuACF/ACFvACTQACS2ACTRACS3ACTSACS4ACTTACS5ACTUACS6ACTVACS7ACTWACS8ACTXACS9ACTYACS+ACTZACS/ACTaACTAACTbACTBACTcACTCACTdACTDACTeACTEACTfACTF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";
static const char cap_ucd_old[] = "AAAAAAIgAAIiAAIzAAJQAAKtAAKwAALuAAMAAANPAANgAANvAAN0AAN1AAN6AAN6AAN+AAN+AAOEAAOKAAOMAAOMAAOOAAOhAAOjAAPOAAPQAAP2AAQAAASGAASIAATOAATQAAT1AAT4AAT5AAUAAAUPAAUxAAVWAAVZAAVfAAVhAAWHAAWJAAWKAAWRAAWhAAWjAAW5AAW7AAXEAAXQAAXqAAXwAAX0AAYMAAYMAAYbAAYbAAYfAAYfAAYhAAY6AAZAAAZVAAZgAAbtAAbwAAb+AAcAAAcNAAcPAAcsAAcwAAdKAAeAAAexAAkBAAkDAAkFAAk5AAk8AAlNAAlQAAlUAAlYAAlwAAmBAAmDAAmFAAmMAAmPAAmQAAmTAAmoAAmqAAmwAAmyAAmyAAm2AAm5AAm8AAm8AAm+AAnEAAnHAAnIAAnLAAnNAAnXAAnXAAncAAndAAnfAAnjAAnmAAn6AAoCAAoCAAoFAAoKAAoPAAoQAAoTAAooAAoqAAowAAoyAAozAAo1AAo2AAo4AAo5AAo8AAo8AAo+AApCAApHAApIAApLAApNAApZAApcAApeAApeAApmAAp0AAqBAAqDAAqFAAqLAAqNAAqNAAqPAAqRAAqTAAqoAAqqAAqwAAqyAAqzAAq1AAq5AAq8AArFAArHAArJAArLAArNAArQAArQAArgAArgAArmAArvAAsBAAsDAAsFAAsMAAsPAAsQAAsTAAsoAAsqAAswAAsyAAszAAs2AAs5AAs8AAtDAAtHAAtIAAtLAAtNAAtWAAtXAAtcAAtdAAtfAAthAAtmAAtwAAuCAAuDAAuFAAuKAAuOAAuQAAuSAAuVAAuZAAuaAAucAAucAAueAAufAAujAAukAAuoAAuqAAuuAAu1AAu3AAu5AAu+AAvCAAvGAAvIAAvKAAvNAAvXAAvXAAvnAAvyAAwBAAwDAAwFAAwMAAwOAAwQAAwSAAwoAAwqAAwzAAw1AAw5AAw+AAxEAAxGAAxIAAxKAAxNAAxVAAxWAAxgAAxhAAxmAAxvAAyCAAyDAAyFAAyMAAyOAAyQAAySAAyoAAyqAAyzAAy1AAy5AAy+AAzEAAzGAAzIAAzKAAzNAAzVAAzWAAzeAAzeAAzgAAzhAAzmAAzvAA0CAA0DAA0FAA0MAA0OAA0QAA0SAA0oAA0qAA05AA0+AA1DAA1GAA1IAA1KAA1NAA1XAA1XAA1gAA1hAA1mAA1vAA2CAA2DAA2FAA2WAA2aAA2xAA2zAA27AA29AA29AA3AAA3GAA3KAA3KAA3PAA3UAA3WAA3WAA3YAA3fAA3yAA30AA4BAA46AA4/AA5bAA6BAA6CAA6EAA6EAA6HAA6IAA6KAA6KAA6NAA6NAA6UAA6XAA6ZAA6fAA6hAA6jAA6lAA6lAA6nAA6nAA6qAA6rAA6tAA65AA67AA69AA7AAA7EAA7GAA7GAA7IAA7NAA7QAA7ZAA7cAA7dAA8AAA9HAA9JAA9qAA9xAA+LAA+QAA+XAA+ZAA+8AA++AA/MAA/PAA/PABAAABAhABAjABAnABApABAqABAsABAyABA2ABA5ABBAABBZABCgABDFABDQABD4ABD7ABD7ABEAABFZABFfABGiABGoABH5ABIAABIGABIIABJGABJIABJIABJKABJNABJQABJWABJYABJYABJaABJdABJgABKGABKIABKIABKKABKNABKQABKuABKwABKwABKyABK1ABK4ABK+ABLAABLAABLCABLFABLIABLOABLQABLWABLYABLuABLwABMOABMQABMQABMSABMVABMYABMeABMgABNGABNIABNaABNhABN8ABOgABP0ABQBABZ2ABaAABacABagABbwABcAABcMABcOABcUABcgABc2ABdAABdTABdgABdsABduABdwABdyABdzABeAABfcABfgABfpABgAABgOABgQABgZABggABh3ABiAABipAB4AAB6bAB6gAB75AB8AAB8VAB8YAB8dAB8gAB9FAB9IAB9NAB9QAB9XAB9ZAB9ZAB9bAB9bAB9dAB9dAB9fAB99AB+AAB+0AB+2AB/EAB/GAB/TAB/WAB/bAB/dAB/vAB/yAB/0AB/2AB/+ACAAACBSACBXACBXACBfACBjACBqACBxACB0ACCOACCgACCxACDQACDqACEAACE6ACE9ACFLACFTACGDACGQACPOACQAACQmACRAACRKACRgACT+ACUAACYTACYWACYXACYZACZ9ACaAACaJACcBACcEACcGACcJACcMACcnACcpACdLACdNACdNACdPACdSACdWACdWACdYACdeACdhACeUACeYACevACexACe+ACfQACfrACfwACr/AC6AAC6ZAC6bAC7zAC8AAC/VAC/wAC/7ADAAADA/ADBBADCWADCZADD/ADEFADEsADExADGOADGQADG3ADHwADIcADIgADJDADJRADJ7ADJ/ADLLADLQADL+ADMAADN2ADN7ADPdADPgADP+ADQAAE21AE4AAJ+lAKAAAKSMAKSQAKTGAKwAANejAOAAAPotAPowAPpqAPsAAPsGAPsTAPsXAPsdAPs2APs4APs8APs+APs+APtAAPtBAPtDAPtEAPtGAPuxAPvTAP0/AP1QAP2PAP2SAP3HAP3wAP38AP4AAP4PAP4gAP4jAP4wAP5GAP5JAP5SAP5UAP5mAP5oAP5rAP5wAP50AP52AP78AP7/AP7/AP8BAP++AP/CAP/HAP/KAP/PAP/SAP/XAP/aAP/cAP/gAP/mAP/oAP/uAP/5AP/9AQMAAQMeAQMgAQMjAQMwAQNKAQQAAQQlAQQoAQRNAdAAAdD1AdEAAdEmAdEqAdHdAdQAAdRUAdRWAdScAdSeAdSfAdSiAdSiAdSlAdSmAdSpAdSsAdSuAdS5AdS7AdS7AdS9AdTAAdTCAdTDAdTFAdUFAdUHAdUKAdUNAdUUAdUWAdUcAdUeAdU5AdU7AdU+AdVAAdVEAdVGAdVGAdVKAdVQAdVSAdajAdaoAdfJAdfOAdf/AgAAAqbWAvgAAvodDgABDgABDgAgDgB/DwAAD//9EAAAEP/9";
/* END GENERATED unicode-fold */

/* The value of w letters of a generated table at t + i (gen_names.py enc()). */
static int64_t cap_ucd_val(const char *t, int64_t i, int w) {
    int64_t v = 0;
    for (int k = 0; k < w; k++) {
        unsigned char c = (unsigned char)t[i + k];
        int d = (c >= 'A' && c <= 'Z') ? c - 'A' : (c >= 'a' && c <= 'z') ? c - 'a' + 26 :
                (c >= '0' && c <= '9') ? c - '0' + 52 : c == '+' ? 62 : 63;
        v = v * 64 + d;
    }
    return v;
}

/* The index of the range record [lo, hi, ...] of rec letters that holds cp, or -1. */
static int64_t cap_ucd_range(const char *t, int64_t len, int rec, int64_t cp) {
    int64_t lo = 0, hi = len / rec - 1;
    while (lo <= hi) {
        int64_t mid = lo + (hi - lo) / 2;
        if (cp < cap_ucd_val(t, mid * rec, 4)) hi = mid - 1;
        else if (cp > cap_ucd_val(t, mid * rec + 4, 4)) lo = mid + 1;
        else return mid;
    }
    return -1;
}

static int64_t cap_ucd_class(int64_t cp) {
    int64_t i = cap_ucd_range(cap_ucd_ccc, (int64_t)sizeof cap_ucd_ccc - 1, 10, cp);
    return i < 0 ? 0 : cap_ucd_val(cap_ucd_ccc, i * 10 + 8, 2);
}

/* Append the full canonical decomposition of cp to out (at most cap code points; *n counts). */
static bool cap_ucd_decompose(int64_t cp, int64_t *out, int64_t *n, int64_t cap) {
    if (cp >= 0xAC00 && cp < 0xAC00 + 11172) {
        int64_t s = cp - 0xAC00;
        if (*n + 3 > cap) return false;
        out[(*n)++] = 0x1100 + s / 588;
        out[(*n)++] = 0x1161 + (s % 588) / 28;
        if (s % 28) out[(*n)++] = 0x11A7 + s % 28;
        return true;
    }
    const char *t = cap_ucd_decomp;
    int64_t lo = 0, hi = ((int64_t)sizeof cap_ucd_decomp - 1) / 12 - 1;
    while (lo <= hi) {
        int64_t mid = lo + (hi - lo) / 2;
        int64_t v = cap_ucd_val(t, mid * 12, 4);
        if (v == cp) {
            int64_t b = cap_ucd_val(t, mid * 12 + 8, 4);
            if (!cap_ucd_decompose(cap_ucd_val(t, mid * 12 + 4, 4), out, n, cap)) return false;
            return b == 0 || cap_ucd_decompose(b, out, n, cap);
        }
        if (v < cp) lo = mid + 1; else hi = mid - 1;
    }
    if (*n >= cap) return false;
    out[(*n)++] = cp;
    return true;
}

/* The primary composite of a and b, or -1. */
static int64_t cap_ucd_compose(int64_t a, int64_t b) {
    if (a >= 0x1100 && a < 0x1113 && b >= 0x1161 && b < 0x1176)
        return 0xAC00 + ((a - 0x1100) * 21 + (b - 0x1161)) * 28;
    if (a >= 0xAC00 && a < 0xAC00 + 11172 && (a - 0xAC00) % 28 == 0 && b >= 0x11A8 && b < 0x11C3)
        return a + (b - 0x11A7);
    const char *t = cap_ucd_comp;
    int64_t lo = 0, hi = ((int64_t)sizeof cap_ucd_comp - 1) / 12 - 1;
    while (lo <= hi) {
        int64_t mid = lo + (hi - lo) / 2;
        int64_t x = cap_ucd_val(t, mid * 12, 4), y = cap_ucd_val(t, mid * 12 + 4, 4);
        if (x == a && y == b) return cap_ucd_val(t, mid * 12 + 8, 4);
        if (x < a || (x == a && y < b)) lo = mid + 1; else hi = mid - 1;
    }
    return -1;
}

/* Whether the n code points cps are in NFC: NFC(cps) == cps (UAX #15: decompose fully, order
   non-starters canonically, compose). A canonical decomposition is at most 18 code points
   long (UAX #15 section 13), so 18 per input code point bounds d. */
static bool cap_ucd_is_nfc(const int64_t *cps, int64_t n) {
    int64_t cap = n * 18, m = 0;
    int64_t *d = (int64_t *)cap_alloc_atomic(cap_rt_checked_string_bytes(cap, 8, 8, 0));
    for (int64_t i = 0; i < n; i++)
        if (!cap_ucd_decompose(cps[i], d, &m, cap)) return false;
    for (int64_t i = 1; i < m; i++)
        for (int64_t j = i; j > 0 && cap_ucd_class(d[j]) != 0 && cap_ucd_class(d[j - 1]) > cap_ucd_class(d[j]); j--) {
            int64_t x = d[j]; d[j] = d[j - 1]; d[j - 1] = x;
        }
    if (m == 0) return true;
    int64_t r = 1, starter = 0, last = cap_ucd_class(d[0]);
    if (last != 0) last = 256;   /* no starter yet: nothing composes */
    for (int64_t i = 1; i < m; i++) {
        int64_t ch = d[i], cc = cap_ucd_class(ch);
        if ((last == 0 || last < cc) && last != 256) {
            int64_t c = cap_ucd_compose(d[starter], ch);
            if (c >= 0) { d[starter] = c; continue; }
        }
        if (cc == 0) starter = r;
        last = cc;
        d[r++] = ch;
    }
    if (r != n) return false;
    for (int64_t i = 0; i < n; i++) if (d[i] != cps[i]) return false;
    return true;
}

/* Folding (the exact-name rule, decision D8, on a directory that folds names as Linux's utf8
   casefolding does: ext4, f2fs, tmpfs). The data is the "unicode-fold" block above,
   generated by tools/unicode/gen_names.py, as the same text in lib/native/rt.cap and
   bootstrap/capstan0.py. */

static bool cap_fs_in_ranges(const char *t, int64_t len, int rec, int64_t cp) {
    return cap_ucd_range(t, len, rec, cp) >= 0;
}

/* The full case folding of cp into out (at most three code points): their number, 0 if cp
   folds to itself. */
static int cap_fs_casefold(int64_t cp, int64_t out[3]) {
    const char *t = cap_ucd_fold;
    int64_t lo = 0, hi = ((int64_t)sizeof cap_ucd_fold - 1) / 16 - 1;
    while (lo <= hi) {
        int64_t mid = lo + (hi - lo) / 2;
        int64_t v = cap_ucd_val(t, mid * 16, 4);
        if (v == cp) {
            int n = 0;
            for (int k = 0; k < 3; k++) {
                int64_t x = cap_ucd_val(t, mid * 16 + 4 + 4 * k, 4);
                if (x) out[n++] = x;
            }
            return n;
        }
        if (v < cp) lo = mid + 1; else hi = mid - 1;
    }
    return 0;
}

/* Append the fold key of cp to out (at most cap code points, *n counts): its case folding, or
   else its canonical decomposition, each code point of that in turn, and (with strip) nothing
   for a default-ignorable code point, as the kernel's "nfdicf" tables (gen_names.fold_key). */
static bool cap_fs_key_cp(int64_t cp, bool strip, int64_t *out, int64_t *n, int64_t cap) {
    if (strip && cap_fs_in_ranges(cap_ucd_ignore, (int64_t)sizeof cap_ucd_ignore - 1, 8, cp)) return true;
    int64_t f[3];
    int k = cap_fs_casefold(cp, f);
    if (k) {
        for (int i = 0; i < k; i++) if (!cap_fs_key_cp(f[i], strip, out, n, cap)) return false;
        return true;
    }
    int64_t d[18], m = 0;
    if (!cap_ucd_decompose(cp, d, &m, 18)) return false;
    if (m == 1 && d[0] == cp) {
        if (*n >= cap) return false;
        out[(*n)++] = cp;
        return true;
    }
    for (int64_t i = 0; i < m; i++) if (!cap_fs_key_cp(d[i], strip, out, n, cap)) return false;
    return true;
}

/* The fold key of the n bytes s into out (at most cap code points), in canonical order: its
   length, or -1 if s is not valid UTF-8 or the key is longer than cap. */
static int64_t cap_fs_fold_key(const char *s, int64_t n, bool strip, int64_t *out, int64_t cap) {
    const unsigned char *b = (const unsigned char *)s;
    int64_t m = 0;
    for (int64_t i = 0; i < n;) {
        uint32_t cp = b[i];
        int k = 1;
        if (cp >= 0x80 && !(k = cap_utf8_seq(b + i, n - i, &cp))) return -1;
        if (!cap_fs_key_cp(cp, strip, out, &m, cap)) return -1;
        i += k;
    }
    for (int64_t i = 1; i < m; i++)
        for (int64_t j = i; j > 0 && cap_ucd_class(out[j]) != 0 && cap_ucd_class(out[j - 1]) > cap_ucd_class(out[j]); j--) {
            int64_t x = out[j]; out[j] = out[j - 1]; out[j - 1] = x;
        }
    return m;
}

/* Whether the name s (n bytes) is the only spelling of its fold key, ignorables aside (the
   caller probes for a kernel that ignores them): no code point of it folds to anything else or
   is what another one folds to (FOLDCLASS 1); none begins another's longer key when the name has more
   than one code point (FOLDCLASS 2); and no two neighbouring combining marks of different classes,
   which canonical order would let swap. False for invalid UTF-8. */
static bool cap_fs_sole_spelling(const char *s, int64_t n) {
    const unsigned char *b = (const unsigned char *)s;
    int64_t count = 0, prev = 0;
    bool many = false;
    for (int64_t i = 0; i < n;) {
        uint32_t cp = b[i];
        int k = 1;
        if (cp >= 0x80 && !(k = cap_utf8_seq(b + i, n - i, &cp))) return false;
        if (i + k < n) many = true;
        int64_t f = 0, ci = cap_ucd_range(cap_ucd_foldclass, (int64_t)sizeof cap_ucd_foldclass - 1, 9, cp);
        if (ci >= 0) f = cap_ucd_val(cap_ucd_foldclass, ci * 9 + 8, 1);
        if (f == 1 || (f == 2 && (many || count > 0))) return false;
        int64_t cc = cap_ucd_class(cp);
        if (cc != 0 && prev != 0 && cc != prev) return false;
        prev = cc;
        count++;
        i += k;
    }
    return true;
}

/* Append the UTF-8 of cp to buf at *w (at most cap bytes): false if it does not fit. */
static bool cap_fs_put_utf8(char *buf, int64_t *w, int64_t cap, int64_t cp) {
    unsigned char t[4];
    int k;
    if (cp < 0x80) { t[0] = (unsigned char)cp; k = 1; }
    else if (cp < 0x800) { t[0] = (unsigned char)(0xC0 | (cp >> 6)); t[1] = (unsigned char)(0x80 | (cp & 0x3F)); k = 2; }
    else if (cp < 0x10000) { t[0] = (unsigned char)(0xE0 | (cp >> 12)); t[1] = (unsigned char)(0x80 | ((cp >> 6) & 0x3F)); t[2] = (unsigned char)(0x80 | (cp & 0x3F)); k = 3; }
    else { t[0] = (unsigned char)(0xF0 | (cp >> 18)); t[1] = (unsigned char)(0x80 | ((cp >> 12) & 0x3F)); t[2] = (unsigned char)(0x80 | ((cp >> 6) & 0x3F)); t[3] = (unsigned char)(0x80 | (cp & 0x3F)); k = 4; }
    if (*w + k > cap) return false;
    memcpy(buf + *w, t, (size_t)k);
    *w += k;
    return true;
}

/* A probe for whether a directory folds names: into buf (256 bytes), name s (n bytes)
   with one code point replaced by another spelling of it that every kernel's tables fold
   together with it (PARTNER, or the code point's own key, all of it assigned by Unicode 3.2,
   OLD): true if one was made. With ignorable, instead s with U+00AD (SOFT HYPHEN, a
   default-ignorable code point) after its first code point, which a kernel that ignores them
   folds together with s. */
static bool cap_fs_fold_probe(const char *s, int64_t n, bool ignorable, char *buf) {
    const unsigned char *b = (const unsigned char *)s;
    for (int64_t i = 0; i < n;) {
        uint32_t cp = b[i];
        int k = 1;
        if (cp >= 0x80 && !(k = cap_utf8_seq(b + i, n - i, &cp))) return false;
        int64_t alt[18], m = 0;
        if (ignorable) {
            alt[m++] = cp;
            alt[m++] = 0xAD;
        } else if (cap_fs_in_ranges(cap_ucd_old, (int64_t)sizeof cap_ucd_old - 1, 8, cp)) {
            const char *t = cap_ucd_partner;
            int64_t lo = 0, hi = ((int64_t)sizeof cap_ucd_partner - 1) / 8 - 1;
            while (lo <= hi && m == 0) {
                int64_t mid = lo + (hi - lo) / 2, v = cap_ucd_val(t, mid * 8, 4);
                if (v == cp) alt[m++] = cap_ucd_val(t, mid * 8 + 4, 4);
                else if (v < cp) lo = mid + 1; else hi = mid - 1;
            }
            if (m == 0) {
                if (!cap_fs_key_cp(cp, false, alt, &m, 18)) m = 0;
                if (m > 3 || (m == 1 && alt[0] == cp)) m = 0;
                for (int64_t j = 0; j < m; j++)
                    if (alt[j] == 0 || alt[j] == '/' || !cap_fs_in_ranges(cap_ucd_old, (int64_t)sizeof cap_ucd_old - 1, 8, alt[j])) m = 0;
            }
        }
        if (m > 0) {
            int64_t w = i;
            if (i > 255) return false;
            memcpy(buf, s, (size_t)i);
            bool fits = true;
            for (int64_t j = 0; j < m && fits; j++) fits = cap_fs_put_utf8(buf, &w, 255, alt[j]);
            if (fits && w + (n - i - k) <= 255) {
                memcpy(buf + w, s + i + k, (size_t)(n - i - k));
                buf[w + n - i - k] = 0;
                return true;
            }
            if (ignorable) return false;
        }
        i += k;
    }
    return false;
}

/* One name names exactly the file it spells on every target:
   - 1 to 255 bytes of valid UTF-8 in NFC, refused rather than normalised (D4);
   - no code point of the general categories Cc (controls: a forged log line, CWE-117), Cf (format
     and bidirectional controls, so also ZWJ and ZWNJ), Cs, Co, Cn (unassigned: its meaning may
     change), Zl, Zp, and no space separator but U+0020, which is not first or last;
   - none of '/' (the separator), '\\' and ':' (Windows separators, alternate data streams:
     CWE-69), '*', '?', '"', '<', '>' and '|' (wildcards and characters Windows refuses);
   - no leading '-', which a program it is passed to reads as an option (CWE-88);
   - never "." or "..", nor any name beginning "..", such as "...", which some Windows and FTP layers
     collapse into "..\..", or "..namedfork", which macOS resolves to a file's resource fork
     (CWE-32, CWE-33, CWE-72);
   - not "._" followed by anything: macOS keeps a file's resource fork and extended attributes in
     the AppleDouble file "._name" on volumes without native forks (SMB, FAT, exFAT), so writing it
     changes another file (CWE-72);
   - no trailing '.', which Windows strips, so that "file." would alias "file" (CWE-42, CWE-43);
   - not a Windows device name (CON, PRN, AUX, NUL, CONIN$, CONOUT$, COM0-9, LPT0-9 and COM or LPT
     with a superscript 1, 2 or 3, with or without an extension and spaces before it, in any
     case), which opens the device rather than a file (CWE-66, CWE-67).
   Confusable characters are a display matter, outside what a name promises. A name that differs
   from another only by case or normalisation is one the exact-name rule of the dir_ operations
   refuses to confuse (C16). */
static int cap_upper_ascii(unsigned char c) { return (c >= 'a' && c <= 'z') ? c - 32 : c; }

/* Whether the stem w (n bytes, upper-cased ASCII; other bytes as they are) is a Windows device
   name: CON, PRN, AUX, NUL, CONIN$, CONOUT$, COM0-9, LPT0-9, or COM or LPT with a superscript
   1, 2 or 3. */
static bool cap_device_stem(const unsigned char *w, int64_t n) {
    if (n == 3 && (memcmp(w, "CON", 3) == 0 || memcmp(w, "PRN", 3) == 0 || memcmp(w, "AUX", 3) == 0 || memcmp(w, "NUL", 3) == 0)) return true;
    if ((n == 6 && memcmp(w, "CONIN$", 6) == 0) || (n == 7 && memcmp(w, "CONOUT$", 7) == 0)) return true;
    if (n >= 4 && (memcmp(w, "COM", 3) == 0 || memcmp(w, "LPT", 3) == 0))
        return (n == 4 && w[3] >= '0' && w[3] <= '9') || (n == 5 && w[3] == 0xC2 && (w[4] == 0xB9 || w[4] == 0xB2 || w[4] == 0xB3));
    return false;
}

/* Decision D9, the positional rules: the name's best-fit image under each code page of the
   published tables (BFMAP; a character a code page does not turn into ASCII stays as it is) must
   not begin with '-', must not be a device name (with or without an extension and spaces before
   it, in any case), and must not be an 8.3 alias NAME~N (one to six characters, '~', a digit
   1-9 and up to five more digits, and an extension of at most three), so that a program that
   hands the name to an "A" API names the file the name spells. The characters that a code page
   turns into a byte D4 refuses anywhere are not in ALLOWED. */
static bool cap_bf_images_ok(const unsigned char *b, int64_t n) {
    const char *t = cap_ucd_bfmap;
    int64_t recs = ((int64_t)sizeof cap_ucd_bfmap - 1) / 9;
    for (int k = 0; k < 15; k++) {
        unsigned char img[255];
        int64_t m = 0;
        bool changed = false;
        for (int64_t i = 0; i < n;) {
            if (b[i] < 0x80) { img[m++] = b[i++]; continue; }
            uint32_t cp;
            int len = cap_utf8_seq(b + i, n - i, &cp);
            if (!len) return false;
            int64_t lo = 0, hi = recs - 1, at = -1;
            while (lo <= hi) {
                int64_t mid = lo + (hi - lo) / 2, v = cap_ucd_val(t, mid * 9, 4);
                if (v < (int64_t)cp) lo = mid + 1; else { if (v == (int64_t)cp) at = mid; hi = mid - 1; }
            }
            int64_t byte = -1;
            for (int64_t r = at; r >= 0 && r < recs && cap_ucd_val(t, r * 9, 4) == (int64_t)cp && byte < 0; r++)
                if ((cap_ucd_val(t, r * 9 + 6, 3) >> k) & 1) byte = cap_ucd_val(t, r * 9 + 4, 2);
            if (byte >= 0) { img[m++] = (unsigned char)byte; changed = true; }
            else { memcpy(img + m, b + i, (size_t)len); m += len; }
            i += len;
        }
        if (!changed) continue;
        if (img[0] == '-') return false;
        int64_t stem = 0;
        while (stem < m && img[stem] != '.') stem++;
        int64_t trim = stem;
        while (trim > 0 && img[trim - 1] == ' ') trim--;
        unsigned char w[255];
        for (int64_t i = 0; i < trim; i++) w[i] = (unsigned char)cap_upper_ascii(img[i]);
        if (cap_device_stem(w, trim)) return false;
        int64_t dot = -1;
        for (int64_t i = 0; i < m; i++) if (img[i] == '.') dot = i;
        int64_t base = dot < 0 ? m : dot, tilde = -1;
        for (int64_t i = 0; i < base; i++) if (img[i] == '~') tilde = i;
        /* Lengths in characters, not bytes: a character a code page cannot convert becomes one
           byte, its default character. */
        int64_t pre = 0, ext = 0;
        for (int64_t i = 0; i < tilde; i++) pre += (img[i] & 0xC0) != 0x80;
        for (int64_t i = dot + 1; dot >= 0 && i < m; i++) ext += (img[i] & 0xC0) != 0x80;
        if (tilde >= 1 && pre <= 6 && base - tilde >= 2 && base - tilde <= 7 && (dot < 0 || ext <= 3) &&
            img[tilde + 1] >= '1' && img[tilde + 1] <= '9') {
            bool digits = true;
            for (int64_t i = tilde + 1; i < base; i++) digits = digits && img[i] >= '0' && img[i] <= '9';
            bool plain = true;
            for (int64_t i = 0; i < tilde; i++) plain = plain && img[i] != '~';
            if (digits && plain) return false;
        }
    }
    return true;
}
static bool cap_name_ok(const char *s, int64_t n) {
    if (n <= 0 || n > 255) return false;
    const unsigned char *b = (const unsigned char *)s;
    if (b[0] == '-' || b[0] == ' ' || b[n - 1] == ' ' || b[n - 1] == '.') return false;
    if (b[0] == '.' && (n == 1 || b[1] == '.' || b[1] == '_')) return false;
    int64_t cps[255], m = 0;
    bool ascii = true;
    for (int64_t i = 0; i < n;) {
        unsigned char c = b[i];
        if (c < 0x80) {
            if (c < 0x20 || c == 0x7F || c == '/' || c == '\\' || c == ':' || c == '*' || c == '?' ||
                c == '"' || c == '<' || c == '>' || c == '|') return false;
            cps[m++] = c; i++;
            continue;
        }
        uint32_t cp;
        int k = cap_utf8_seq(b + i, n - i, &cp);
        if (!k || cap_ucd_range(cap_ucd_allowed, (int64_t)sizeof cap_ucd_allowed - 1, 8, cp) < 0) return false;
        cps[m++] = cp; i += k; ascii = false;
    }
    int64_t stem = 0;
    while (stem < n && b[stem] != '.') stem++;
    while (stem > 0 && b[stem - 1] == ' ') stem--;
    char w[8];
    if (stem <= 7) {
        for (int64_t i = 0; i < stem; i++) w[i] = (char)cap_upper_ascii(b[i]);
        w[stem] = 0;
        if (strcmp(w, "CON") == 0 || strcmp(w, "PRN") == 0 || strcmp(w, "AUX") == 0 || strcmp(w, "NUL") == 0 ||
            strcmp(w, "CONIN$") == 0 || strcmp(w, "CONOUT$") == 0) return false;
        if (stem >= 4 && (memcmp(w, "COM", 3) == 0 || memcmp(w, "LPT", 3) == 0) &&
            ((stem == 4 && w[3] >= '0' && w[3] <= '9') ||
             (stem == 5 && b[3] == 0xC2 && (b[4] == 0xB9 || b[4] == 0xB2 || b[4] == 0xB3)))) return false;
    }
    return ascii || (cap_ucd_is_nfc(cps, m) && cap_bf_images_ok(b, n));
}

/* validate_name: one name (above), or none. */
static CapStr *cap_validate_name(CapStr *t) {
    if (!cap_name_ok(t->data, t->len)) return NULL;
    return cap_str_new(t->data, t->len);
}

/* path_text: a path's own text. */
static CapStr *cap_path_text(CapStr *p) { return p; }

/* path_name: a path's last name; path_parent: the names before it, or none for one name. */
static CapStr *cap_path_name(CapStr *p) {
    int64_t cut = 0;
    for (int64_t i = 0; i < p->len; i++) if (p->data[i] == '/') cut = i + 1;
    return cap_str_new(p->data + cut, p->len - cut);
}
static CapStr *cap_path_parent(CapStr *p) {
    int64_t cut = -1;
    for (int64_t i = 0; i < p->len; i++) if (p->data[i] == '/') cut = i;
    return cut < 0 ? NULL : cap_str_new(p->data, cut);
}

/* validate_path: one or more names joined by '/', at most 4,096 bytes: never absolute, never
   empty, never up (CWE-22). */
static CapStr *cap_validate_path(CapStr *t) {
    if (t->len == 0 || t->len > 4096) return NULL;
    int64_t seg = 0;
    for (int64_t i = 0; i <= t->len; i++) {
        if (i == t->len || t->data[i] == '/') {
            if (!cap_name_ok(t->data + seg, i - seg)) return NULL;
            seg = i + 1;
        }
    }
    return cap_str_new(t->data, t->len);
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

/* A number in a value position of run() ("--lines=" + int_to_str(n)): a computed int there
   must not be negative (sink types, decision S3a), and the program stops if it is. */
static CapStr *cap_arg_nat(int64_t v, int64_t loc) {
    if (CAP_UNLIKELY(v < 0)) cap_panic("run() argument number is negative", "CWE-88", loc);
    return cap_int_to_str(v);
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
       CAP_HK_NET_ADDRESS, CAP_HK_ENV, CAP_HK_NET_BYTES };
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
    int tmp_parent;      /* Directory from host_temp_directory(): its parent, or -1 */
    char tmp_name[40];   /* and its name there, removed at host_close if empty */
    CapStr *env_names;   /* Environment: the names it grants, as host_env() was given them; NetBytes: what arrived, or NULL */
} CapHost;

static void cap_host_init(CapHost *h, int kind) {
    h->kind = kind; h->fd = -1; h->status = 0; h->auth = NULL; h->held_fd = -1; h->expect_fd = false;
    h->size = 0; h->live = 0; h->last_ms = 0; memset(h->sa, 0, sizeof h->sa); h->salen = 0; h->domain = 0; h->used = 0; h->max_live = 0;
    h->tmp_parent = -1; h->tmp_name[0] = 0;
    h->env_names = NULL;
}

static CapHost *cap_host_new(int kind) {
    CapHost *h = (CapHost *)cap_alloc(sizeof(CapHost));
    cap_host_init(h, kind);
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
    if (h->tmp_parent >= 0) {   /* host_temp_directory(): removed if empty, never recursively */
        (void)unlinkat(h->tmp_parent, h->tmp_name, AT_REMOVEDIR);
        close(h->tmp_parent);
        h->tmp_parent = -1;
    }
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

/* Monotonic milliseconds, or a negative HostError. The time that the machine is suspended does not count:
   CLOCK_MONOTONIC leaves it out on Linux, and counts it on macOS. */
static int64_t cap_host_mono_ms(void) {
#if defined(__APPLE__)
    uint64_t t = clock_gettime_nsec_np(CLOCK_UPTIME_RAW);
    return t ? (int64_t)(t / 1000000) : CAP_HE_PLATFORM_FAILURE;
#else
    struct timespec ts;
    if (clock_gettime(CLOCK_MONOTONIC, &ts) != 0 || ts.tv_sec < 0) return CAP_HE_PLATFORM_FAILURE;
    if ((int64_t)ts.tv_sec > INT64_MAX / 1000 - 1) return CAP_HE_LIMIT_EXCEEDED;
    return (int64_t)ts.tv_sec * 1000 + ts.tv_nsec / 1000000;
#endif
}

/* On macOS too, for the timers of actors. */
static CapHost *cap_host_clock(void) {
#if defined(__linux__) || defined(__APPLE__)
    if (cap_host_mono_ms() < 0) return NULL;
    CapHost *h = cap_host_new(CAP_HK_CLOCK);
    h->last_ms = 0;
    return h;
#else
    return NULL;
#endif
}

/* The time that a program with actors sees when CAPSTAN_SCHED_SEED replays it, or -1: it moves only when
   a timer fires (capstan_actors.h), so that the same seed gives the same run. */
static int64_t cap_seeded_ms = -1;

/* What the machine's clock says, for a wait on the machine. */
static int64_t cap_clock_real_ms(CapHost *h) {
    cap_host_kind(h, CAP_HK_CLOCK);
    if (h->status) return h->status;
    int64_t now = cap_host_mono_ms();
    if (now < 0) return now;
    if (now < h->last_ms) { cap_host_poison(h, CAP_HE_PLATFORM_FAILURE); return h->status; }
    h->last_ms = now;
    return now;
}

static int64_t cap_clock_now_ms(CapHost *h) {
    cap_host_kind(h, CAP_HK_CLOCK);
    if (cap_seeded_ms < 0 || h->status) return cap_clock_real_ms(h);
    return cap_seeded_ms;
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
    cap_out_drain();   /* what print() has buffered was written before this */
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
#if defined(__linux__)
/* The control message after cm in m, or NULL: CMSG_NXTHDR as glibc defines it, written out
   because musl's macro (every program on Linux is linked against musl) compares a size_t with a
   pointer difference, which Clang reports (-Wsign-compare) in every program that includes this. */
static struct cmsghdr *cap_cmsg_next(struct msghdr *m, struct cmsghdr *cm) {
    const size_t align = sizeof(size_t);
    if (cm->cmsg_len < sizeof(struct cmsghdr)) return NULL;
    unsigned char *end = (unsigned char *)m->msg_control + m->msg_controllen;
    unsigned char *next = (unsigned char *)cm + ((cm->cmsg_len + align - 1) & ~(align - 1));
    if (next >= end || (size_t)(end - next) < sizeof(struct cmsghdr)) return NULL;
    struct cmsghdr *n = (struct cmsghdr *)(void *)next;
    if (((n->cmsg_len + align - 1) & ~(align - 1)) > (size_t)(end - next)) return NULL;
    return n;
}
#endif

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
        for (struct cmsghdr *cm = CMSG_FIRSTHDR(&m); cm; cm = cap_cmsg_next(&m, cm)) {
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

   Linux and macOS: cap_fs_walk resolves a name one component at a time, each opened beneath
   the descriptor of the one before: on Linux by openat2 with RESOLVE_BENEATH,
   RESOLVE_NO_SYMLINKS, RESOLVE_NO_MAGICLINKS and RESOLVE_NO_XDEV, on macOS by openat with
   O_NOFOLLOW and the mount compared (cap_fs_same_mount). A Directory's descriptor, and each
   directory the walk passes through, is O_PATH | O_DIRECTORY on Linux, so search permission is
   enough to pass through one, and O_RDONLY | O_DIRECTORY on macOS. The confinement argument is
   beside cap_fs_walk. Each component must also be, byte for byte, the name stored in the
   directory it is looked up in (the exact-name rule, SINK-TYPES-PATHS-V0.1 C16 and decision D8):
   where a file system would match another spelling (case or Unicode folding, a normalisation
   form, an 8.3 short name), the operation fails with NAME_COLLISION instead of reaching that
   entry. cap_fs_may_fold says which directories may match another spelling; only those are
   listed, and one that cannot be listed (search permission only) is accepted only where a probe
   proves the name exact (cap_fs_exact). CAP_FS_FORCE_WALK is accepted and changes nothing. A
   new file is named by a rename that never replaces (cap_fs_place_new); a typed write only
   under a name of its format (cap_dir_write_as, FORMAT_MISMATCH).

   Elsewhere every issuer gives none. */
#define CAP_FS_READ    1
#define CAP_FS_WRITE   2
#define CAP_FS_CREATE  4
#define CAP_FS_LIST    8
#define CAP_HE_FS_DENIED       (-20)
#define CAP_HE_FS_NOT_FOUND    (-21)
#define CAP_HE_FS_EXISTS       (-22)
#define CAP_HE_FS_NOT_REGULAR  (-23)
#define CAP_HE_FS_NAME_COLLISION (-24)
#define CAP_HE_FS_FORMAT_MISMATCH (-25)   /* a typed write to a name of another format (S2) */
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
    if (e == EILSEQ) return CAP_HE_FS_NAME_COLLISION;   /* cap_fs_walk: not the stored name */
    return CAP_HE_PLATFORM_FAILURE;
}

#if (defined(__APPLE__) || defined(__linux__)) && defined(O_NOFOLLOW) && defined(O_DIRECTORY) && defined(AT_SYMLINK_NOFOLLOW)
#define CAP_FS_SUPPORTED 1
#define CAP_FS_WALK 1
#ifndef NAME_MAX
#define NAME_MAX 255
#endif
#if defined(__linux__)
#include <sys/vfs.h>
#include <sys/ioctl.h>
/* A Directory's own descriptor, and each directory the walk passes through: O_PATH, so search
   permission is all a directory needs (a 0711 directory can be passed through). */
#define CAP_FS_DIR_FLAGS (O_PATH | O_DIRECTORY | O_CLOEXEC)
#define CAP_FS_RESOLVE (CAP_RESOLVE_BENEATH | CAP_RESOLVE_NO_SYMLINKS | CAP_RESOLVE_NO_MAGICLINKS | CAP_RESOLVE_NO_XDEV)
#else
#include <sys/param.h>
#include <sys/mount.h>
/* macOS has no O_PATH: a Directory's descriptor is readable. */
#define CAP_FS_DIR_FLAGS (O_RDONLY | O_DIRECTORY | O_CLOEXEC)
#endif

/* Whether the descriptor fd is on the same mount as the walk's root (whose device is root_dev,
   and on macOS whose fstatfs is *root_fs). Linux: the walk's openat2 refuses every crossing
   (RESOLVE_NO_XDEV, a bind mount included), and the device is compared as well. macOS, where
   openat has no such flag: the device, the file-system id and the mount-on path must all be the
   root's. A mount of the same volume elsewhere (a bindfs or nullfs mount, or a second mount of a
   disk image) has another mount-on path, so it is refused even where its device is the same. */
#if defined(__APPLE__)
typedef struct statfs CapFsMount;
static int cap_fs_mount_of(int fd, CapFsMount *m) { return fstatfs(fd, m); }
static bool cap_fs_same_mount(int fd, dev_t dev, dev_t root_dev, const CapFsMount *root) {
    if (dev != root_dev) return false;
    struct statfs here;
    if (fstatfs(fd, &here) != 0) return false;
    return here.f_fsid.val[0] == root->f_fsid.val[0] && here.f_fsid.val[1] == root->f_fsid.val[1] &&
           strncmp(here.f_mntonname, root->f_mntonname, sizeof here.f_mntonname) == 0;
}
#else
typedef int CapFsMount;
static int cap_fs_mount_of(int fd, CapFsMount *m) { (void)fd; *m = 0; return 0; }
static bool cap_fs_same_mount(int fd, dev_t dev, dev_t root_dev, const CapFsMount *root) {
    (void)fd; (void)root;
    return dev == root_dev;
}
#endif

/* CAP_FS_TEST_FOLD (tests/fs/fs_names.py only): the lookups of the walk and of the exact-name
   check behave as on a directory that folds names, so the rule can be tested where no such
   volume can be mounted. A name with no entry of its own resolves to an entry with the same fold
   key. The value says which directory:
     1  Unicode folding as Linux's utf8 tables (ignorables dropped); the directory can be listed
     2  the same, searchable but not listable (cap_fs_may_fold cannot read its flag)
     3  xfs ascii-ci (ASCII letters fold), searchable but not listable
     4  Unicode folding without dropping ignorables, searchable but not listable */
#if defined(CAP_FS_TEST_FOLD)
#include <strings.h>
static bool cap_fs_test_same(const char *a, const char *b) {
#if CAP_FS_TEST_FOLD == 3
    return strcasecmp(a, b) == 0;
#else
    int64_t ka[255 * 18], kb[255 * 18];
    bool strip = CAP_FS_TEST_FOLD != 4;
    int64_t na = cap_fs_fold_key(a, (int64_t)strlen(a), strip, ka, 255 * 18);
    int64_t nb = cap_fs_fold_key(b, (int64_t)strlen(b), strip, kb, 255 * 18);
    return na >= 0 && na == nb && memcmp(ka, kb, (size_t)na * sizeof ka[0]) == 0;
#endif
}
static const char *cap_fs_fold(int dirfd, const char *name, char *buf) {
    struct stat st;
    if (fstatat(dirfd, name, &st, AT_SYMLINK_NOFOLLOW) == 0) return name;
    int lfd = openat(dirfd, ".", O_RDONLY | O_DIRECTORY | O_CLOEXEC);
    DIR *dir = lfd < 0 ? NULL : fdopendir(lfd);
    if (!dir) { if (lfd >= 0) close(lfd); return name; }
    struct dirent *ent;
    const char *out = name;
    while ((ent = readdir(dir)) != NULL)
        if (strcmp(ent->d_name, ".") != 0 && strcmp(ent->d_name, "..") != 0 && strlen(ent->d_name) <= NAME_MAX &&
            cap_fs_test_same(ent->d_name, name)) { strcpy(buf, ent->d_name); out = buf; break; }
    closedir(dir);
    return out;
}
#define CAP_FS_LOOKUP(dirfd, name, buf) cap_fs_fold(dirfd, name, buf)
#else
#define CAP_FS_LOOKUP(dirfd, name, buf) ((void)(buf), (name))
#endif

/* One step of a walk: the single name seg beneath the directory descriptor cur, never through a
   link, never across a mount (Linux: openat2 with RESOLVE_BENEATH, RESOLVE_NO_SYMLINKS,
   RESOLVE_NO_MAGICLINKS and RESOLVE_NO_XDEV, which also sees a bind mount of the same file
   system; macOS: openat with O_NOFOLLOW, and the mount compared by the caller with
   cap_fs_same_mount). -1 and errno. */
static int cap_fs_step(int cur, const char *seg, int flags) {
#if defined(__linux__)
    struct cap_open_how how = {0};
    how.flags = (uint64_t)(flags | O_CLOEXEC | O_NOFOLLOW);
    how.resolve = CAP_FS_RESOLVE;
    char fold[NAME_MAX + 1];
    return (int)syscall(SYS_openat2, cur, CAP_FS_LOOKUP(cur, seg, fold), &how, sizeof how);
#else
    char fold[NAME_MAX + 1];
    return openat(cur, CAP_FS_LOOKUP(cur, seg, fold), flags | O_NOFOLLOW | O_CLOEXEC);
#endif
}

/* The exact-name rule (SINK-TYPES-PATHS-V0.1 C16, D8): how the directory dirfd may match a
   name under another spelling.
     0  it does not: the kernel compares bytes;
     1  it may, by rules not known here (vfat, exfat, NTFS, SMB/CIFS, HFS+, FUSE, NFS, ZFS, every
        type not named below, and every macOS volume): its entries are listed, and if it cannot
        be listed the name is refused;
     2  it may fold as Linux's utf8 casefolding does (an ext4, f2fs, tmpfs or overlayfs directory
        whose FS_CASEFOLD_FL is set or cannot be read, the latter for a directory with search
        permission only): listed where it can be, otherwise the Unicode rule of cap_fs_exact;
     3  it may fold ASCII case (xfs whose ascii-ci flag is set or cannot be read): listed where it
        can be, otherwise probed. */
#define CAP_FS_CASEFOLD_FL 0x40000000
#define CAP_XFS_IOC_FSGEOMETRY_V1 0x80705864UL   /* _IOR('X', 100, struct xfs_fsop_geom_v1) */
#define CAP_XFS_GEOM_FLAGS_DIRV2CI 0x1000        /* XFS_FSOP_GEOM_FLAGS_DIRV2CI: ascii-ci */
static int cap_fs_may_fold(int dirfd) {
#if defined(CAP_FS_TEST_FOLD)
    (void)dirfd;
    return CAP_FS_TEST_FOLD == 3 ? 3 : 2;
#elif defined(__linux__)
    struct statfs sf;
    if (fstatfs(dirfd, &sf) != 0) return 1;
    unsigned long t = (unsigned long)sf.f_type;
    if (t == 0x9123683EUL /* btrfs */ || t == 0x9FA0UL /* proc */ || t == 0x62656572UL /* sysfs */ ||
        t == 0x858458F6UL /* ramfs */) return 0;
    if (t == 0x58465342UL /* xfs */) {
        /* The ascii-ci flag is the file system's (mkfs.xfs -n version=ci). The ioctl needs a
           descriptor that is not O_PATH; a directory that cannot be opened for reading is
           treated as one that may fold. */
        int rfd = openat(dirfd, ".", O_RDONLY | O_DIRECTORY | O_CLOEXEC);
        if (rfd < 0) return 3;
        unsigned char geom[112];
        memset(geom, 0, sizeof geom);
        int got = ioctl(rfd, CAP_XFS_IOC_FSGEOMETRY_V1, geom);
        close(rfd);
        if (got != 0) return 3;
        uint32_t flags;
        memcpy(&flags, geom + 92, sizeof flags);
        return (flags & CAP_XFS_GEOM_FLAGS_DIRV2CI) ? 3 : 0;
    }
    if (t == 0xEF53UL /* ext2-4 */ || t == 0xF2F52010UL /* f2fs */ || t == 0x01021994UL /* tmpfs */ ||
        t == 0x794C7630UL /* overlayfs */) {
        int rfd = openat(dirfd, ".", O_RDONLY | O_DIRECTORY | O_CLOEXEC);
        if (rfd < 0) return 2;
        int flags = 0;
        int got = ioctl(rfd, 0x80086601UL /* FS_IOC_GETFLAGS */, &flags);
        close(rfd);
        if (got != 0) return errno == ENOTTY || errno == EOPNOTSUPP || errno == EINVAL ? 0 : 2;
        return (flags & CAP_FS_CASEFOLD_FL) ? 2 : 0;
    }
    return 1;
#else
    (void)dirfd;
    return 1;
#endif
}

/* The inode that name reaches in dirfd (not through a link); 0 if nothing answers to it (ENOENT,
   and only that); CAP_FS_INO_UNKNOWN if the lookup failed otherwise, which proves nothing. */
#define CAP_FS_INO_UNKNOWN ((ino_t)-1)
static ino_t cap_fs_ino(int dirfd, const char *name) {
    struct stat st;
    char fold[NAME_MAX + 1];
#if defined(CAP_FS_TEST_PROBE_FAIL)
    /* tests/fs/fs_names.py: the U+00AD probe fails as an I/O error would */
    if (strstr(name, "\xC2\xAD") != NULL) { errno = EIO; return CAP_FS_INO_UNKNOWN; }
#endif
    if (fstatat(dirfd, CAP_FS_LOOKUP(dirfd, name, fold), &st, AT_SYMLINK_NOFOLLOW) != 0)
        return errno == ENOENT ? 0 : CAP_FS_INO_UNKNOWN;
    return st.st_ino;
}

/* Whether a probe spelling reaches the object ino, or the lookup cannot say (rv22 L2): only a
   probe that finds nothing (ENOENT) or another object is a miss. */
static bool cap_fs_probe_hits(int dirfd, const char *probe, ino_t ino) {
    ino_t got = cap_fs_ino(dirfd, probe);
    return got == ino || got == CAP_FS_INO_UNKNOWN;
}

/* Whether name, which reached the object with inode ino in dirfd (ino 0: nothing yet), is the
   entry stored with exactly those bytes. 0 if it is, or if nothing in dirfd answers to it by
   any spelling (ino 0); EILSEQ if another spelling answers, or if that cannot be ruled out.

   Where the directory can be listed, the entry must hold the name and the inode. Where it
   cannot (search permission only), the spelling on disk cannot be learned: no kernel interface
   gives the stored name of an entry reached by another spelling (readlink of /proc/self/fd/N
   gives the dentry's name, which on ext4 and f2fs is the spelling of whichever lookup made the
   dentry, not the entry's), so the name is accepted only where it is provably exact:
     Unicode (2). A probe (cap_fs_fold_probe) that every kernel's tables fold together with the
       name, and that misses, proves the directory does not fold: accepted. One that reaches the
       object proves it does: refused. Without such a probe, a kernel that drops ignorables
       (every kernel since utf8 casefolding, fs/unicode/mkutf8data.c ignore_init) reaches the name
       with U+00AD inserted, so that probe reaching the object is refused; and otherwise the name
       is accepted only if it is the sole spelling of its fold key under the pinned tables
       (cap_fs_sole_spelling). A name such as "1;2" is never accepted on the assumption that
       folding is ASCII: U+037E folds to ';' and U+1FEF to '`'.
     ASCII (3). xfs ascii-ci folds A to Z (kernels before 6.3 also folded the bytes C0 to DE of a
       UTF-8 name as Latin-1): the name with its first letter's case swapped, or else its first
       such byte's, reaches the object only where the directory folds. */
static int cap_fs_exact(int dirfd, const char *name, ino_t ino) {
    int k = cap_fs_may_fold(dirfd);
    if (k == 0) return 0;
    if (ino == 0) {
        ino = cap_fs_ino(dirfd, name);
        if (ino == CAP_FS_INO_UNKNOWN) return EILSEQ;
        if (ino == 0) return 0;   /* nothing answers to the name: it may be made */
    }
    size_t n = strlen(name);
    if (n > NAME_MAX) return EILSEQ;
#if defined(CAP_FS_TEST_FOLD) && CAP_FS_TEST_FOLD >= 2
    int lfd = -1;   /* the simulated directory has search permission only */
#else
    int lfd = openat(dirfd, ".", O_RDONLY | O_DIRECTORY | O_CLOEXEC);
#endif
    if (lfd >= 0) {
        DIR *dir = fdopendir(lfd);
        if (!dir) { close(lfd); return EILSEQ; }
        struct dirent *ent;
        bool found = false;
        while (!found && (ent = readdir(dir)) != NULL)
            found = strcmp(ent->d_name, name) == 0 && (ino_t)ent->d_ino == ino;
        closedir(dir);
        return found ? 0 : EILSEQ;
    }
    if (k == 1) return EILSEQ;   /* may fold by rules not known here, cannot be listed: refused */
    char probe[NAME_MAX + 1];
    if (k == 3) {
        size_t at = n;
        for (size_t i = 0; i < n && at == n; i++)
            if ((name[i] | 0x20) >= 'a' && (name[i] | 0x20) <= 'z') at = i;
        for (size_t i = 0; i < n && at == n; i++) {
            unsigned char c = (unsigned char)name[i];
            if ((c >= 0xC0 && c <= 0xDE && c != 0xD7) || (c >= 0xE0 && c <= 0xFE && c != 0xF7)) at = i;
        }
        if (at == n) return 0;   /* nothing in it folds */
        memcpy(probe, name, n + 1);
        probe[at] = (char)(probe[at] ^ 0x20);
        return cap_fs_probe_hits(dirfd, probe, ino) ? EILSEQ : 0;
    }
    if (cap_fs_fold_probe(name, (int64_t)n, false, probe))
        return cap_fs_probe_hits(dirfd, probe, ino) ? EILSEQ : 0;
    if (!cap_fs_fold_probe(name, (int64_t)n, true, probe) || cap_fs_probe_hits(dirfd, probe, ino)) return EILSEQ;
    return cap_fs_sole_spelling(name, (int64_t)n) ? 0 : EILSEQ;
}

/* For an operation on the last name of a path: 0 if name may be acted on (it is the stored
   name, or nothing answers to it), or the error. */
static int64_t cap_fs_exact_last(int pdir, const char *name) {
    return cap_fs_exact(pdir, name, 0) ? CAP_HE_FS_NAME_COLLISION : 0;
}

/* Open path beneath the directory descriptor base, one component at a time (cap_fs_step).

   Confinement. The caller has checked path with cap_workspace_components_ok, and the loop
   checks again: no component is empty, "." or "..", and none is absolute. Each component is one
   name with no '/', opened beneath the descriptor of the one before without following a link
   or crossing a mount; a component that is not the last is a directory (O_DIRECTORY). By
   induction every descriptor the walk holds is base or a descendant of base reached through
   directory entries only: no step can go up, start again from the root or be redirected.
   Nothing is resolved from a path string twice, so replacing a component with a link during the
   walk makes that step fail instead of being followed. Each component must also be the name its
   directory stores, the same entry by inode (cap_fs_exact). As with RESOLVE_BENEATH, a
   directory moved out of the tree while a descriptor to it is held is still reached through
   that descriptor, and with no ".." nothing above it is.

   flags are those of the last component. -1 and errno on failure: ELOOP for a link at any
   component, EXDEV for a mount, EILSEQ for another spelling. base stays open. */
static int cap_fs_walk(int base, const char *path, int flags, bool same_dev) {
    struct stat root, st;
    CapFsMount root_mount;
    memset(&root_mount, 0, sizeof root_mount);
    if (fstat(base, &root) != 0) return -1;
    if (!S_ISDIR(root.st_mode)) { errno = ENOTDIR; return -1; }
    if (same_dev && cap_fs_mount_of(base, &root_mount) != 0) return -1;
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
        int fd = cap_fs_step(cur, seg, slash ? CAP_FS_DIR_FLAGS : flags);
        if (fd < 0) {
            /* Kernels disagree on the error for a refused symlink (ELOOP, EMLINK, or ENOTDIR
               with O_DIRECTORY); report one. This lstat only chooses the error code of a step
               that has already failed. */
            e = errno;
            if (fstatat(cur, seg, &st, AT_SYMLINK_NOFOLLOW) == 0 && S_ISLNK(st.st_mode)) e = ELOOP;
        } else if (fstat(fd, &st) != 0) {
            e = errno; close(fd); fd = -1;
        } else if (same_dev && !cap_fs_same_mount(fd, st.st_dev, root.st_dev, &root_mount)) {
            e = EXDEV; close(fd); fd = -1;
        } else if (slash && !S_ISDIR(st.st_mode)) {
            e = ENOTDIR; close(fd); fd = -1;
        } else if (same_dev && (e = cap_fs_exact(cur, seg, st.st_ino)) != 0) {
            close(fd); fd = -1;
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
    char *dir = strndup(rel->data, (size_t)cut);     /* in no heap: a thread for files has none */
    if (!dir) return -1;
    int fd = cap_fs_walk(d->fd, dir, O_RDONLY | O_DIRECTORY, true);
    int e = errno;
    free(dir);
    errno = e;
    return fd;
}

/* The descriptor of the absolute directory root, which must hold no symlink,
   "." or ".." component (on macOS /tmp and /var are symlinks: name
   /private/tmp), or -1. Mount points may be crossed on the way to a root, as
   on Linux. */
static int64_t cap_fs_open_root(CapStr *root) {
    if (!cap_workspace_components_ok(root, true)) return -1;
    /* The system's temporary location: one fixed name, opened without following a link in it
       (mount points may be crossed on the way: /tmp is often a mount). */
    int fd = open(root->data, CAP_FS_DIR_FLAGS | O_NOFOLLOW);
    if (fd < 0) return -1;
    struct stat st;
    if (fstat(fd, &st) != 0 || !S_ISDIR(st.st_mode)) { close(fd); return -1; }
    return (int64_t)fd;
}
#endif


/* Root issuers (SINK-TYPES-PATHS-V0.1 section 2, decisions D2, D5, D6). None takes text from
   the program: the start directory, a new private temporary directory, or a command-line
   argument named by its position, whose directory the launcher opened and passed (decision 18:
   no issuer opens a path from the command line). The checker allows them only in main or a
   test, with literal rights. */

/* Whether this process runs with privileges its invoker does not have (set-user-ID or
   set-group-ID): then argv and the working directory belong to a less privileged caller, and
   the issuers that carry the operator's choice give none (C11). */
static bool cap_fs_secure_process(void) {
#if defined(__linux__)
    return getauxval(AT_SECURE) != 0;
#elif defined(__APPLE__)
    return issetugid() != 0;
#else
    return true;
#endif
}

static CapHost *cap_fs_issue(int fd, int64_t bits) {
    CapHost *h = cap_host_new(CAP_HK_DIR);
    h->fd = fd; h->size = bits; h->live = 0; h->tmp_parent = -1;
    return h;
}

/* host_start_directory("rights"): the directory the operator started the program in. */
static CapHost *cap_host_start_directory(CapStr *rights) {
#if defined(CAP_FS_SUPPORTED)
    int64_t bits = cap_fs_rights(rights);
    if (bits <= 0 || cap_fs_secure_process()) return NULL;
    int fd = open(".", CAP_FS_DIR_FLAGS);
    return fd < 0 ? NULL : cap_fs_issue(fd, bits);
#else
    (void)rights;
    return NULL;
#endif
}

/* The text of command-line argument i (0 is the first after the program name), or NULL. Only
   arg_name reads it, for the last name; no issuer opens it (decision 18). */
static const char *cap_fs_arg(int64_t i) {
    if (i < 0 || i >= (int64_t)cap_argc - 1 || cap_fs_secure_process()) return NULL;
    const char *a = cap_argv[i + 1];
    size_t n = strnlen(a, 4097);
    return n == 0 || n > 4096 ? NULL : a;
}

/* Preopened directories (decision 18; SINK-TYPES-PATHS-V0.1 section 2.1). The runtime never opens
   a path taken from the command line. Whatever launches the program (bin/capstan-launch) opens
   each directory the operator named and passes the open descriptor, listed in the environment
   variable

       CAPSTAN_PREOPENS=PID:DIGEST;I:K:F,I:K:F,...

   PID is the process the launcher ran (it execs the program, so the ID is kept). DIGEST is 16
   lowercase hexadecimal digits of SipHash-1-3 with key 0 over the program's arguments (argv[1]
   on), each as its length in decimal, ':' and its bytes. I is an argument's position (0 is the
   first after the program name), K is 'd' for the directory the argument names
   (host_arg_directory) or 'p' for the directory that holds its last name (host_arg_parent), and
   F is the descriptor, 3 or more. The variable holds no path.

   cap_preopens_init reads it once, before main (the generated main calls it). It refuses the
   whole variable if it is over 64 KiB or malformed, if PID is not this process or DIGEST not
   these arguments (so a variable inherited by another program, or written for another command
   line, gives nothing), or if any entry is listed twice, names a position past the last
   argument or a descriptor that is not an open directory now, or if the entries name more than
   1024 distinct descriptors. Otherwise it records the
   entries, marks each descriptor close-on-exec and never closes it, so its number cannot later
   name a descriptor the program opened itself. The variable is then removed from the
   environment either way. The issuers use only what was recorded. */
#define CAP_PREOPEN_MAX 65536
#define CAP_PREOPEN_MAX_FDS 1024
static int64_t *cap_preopen_tab = NULL;   /* [position, kind, descriptor] per entry */
static int64_t cap_preopen_n = 0;

/* The digest of argv[1] on, as 16 hexadecimal digits, into out[17]; false if it cannot be made. */
static bool cap_preopen_digest(char out[17]) {
    size_t total = 0;
    for (int k = 1; k < cap_argc; k++) {
        size_t n = strlen(cap_argv[k]);
        if (n > SIZE_MAX / 2 - total - 32) return false;
        total += n + 21;
    }
    unsigned char *buf = (unsigned char *)malloc(total + 1);
    if (!buf) return false;
    size_t at = 0;
    for (int k = 1; k < cap_argc; k++) {
        size_t n = strlen(cap_argv[k]);
        int w = snprintf((char *)buf + at, total + 1 - at, "%zu:", n);
        if (w < 0 || (size_t)w >= total + 1 - at) { free(buf); return false; }
        at += (size_t)w;
        memcpy(buf + at, cap_argv[k], n);
        at += n;
    }
    uint64_t h = cap_siphash(buf, at, 0, 0, 1, 3);
    free(buf);
    snprintf(out, 17, "%016llx", (unsigned long long)h);
    return true;
}

/* A decimal number of 1 to 9 digits at v[*k], or -1. */
static int64_t cap_preopen_number(const char *v, size_t n, size_t *k) {
    int64_t x = 0;
    size_t start = *k;
    while (*k < n && v[*k] >= '0' && v[*k] <= '9') {
        if (*k - start >= 9) return -1;
        x = x * 10 + (v[(*k)++] - '0');
    }
    return *k == start ? -1 : x;
}

static void cap_preopens_parse(const char *v) {
    size_t n = strnlen(v, CAP_PREOPEN_MAX + 1);
    if (n == 0 || n > CAP_PREOPEN_MAX) return;
    size_t k = 0;
    int64_t pid = cap_preopen_number(v, n, &k);
    if (pid < 0 || pid != (int64_t)getpid() || k >= n || v[k++] != ':') return;
    char want[17];
    if (!cap_preopen_digest(want) || n - k < 17 || memcmp(v + k, want, 16) != 0 || v[k + 16] != ';') return;
    k += 17;
    size_t most = (n - k) / 6 + 1;
    int64_t *tab = (int64_t *)calloc(most * 3, sizeof(int64_t));
    if (!tab) return;
    int64_t count = 0, distinct = 0;
    while (k < n) {
        if (count >= (int64_t)most) { free(tab); return; }
        int64_t pos = cap_preopen_number(v, n, &k);
        if (pos < 0 || k + 2 >= n || v[k] != ':' || (v[k + 1] != 'd' && v[k + 1] != 'p') || v[k + 2] != ':') { free(tab); return; }
        int64_t kind = v[k + 1];
        k += 3;
        int64_t fd = cap_preopen_number(v, n, &k);
        if (fd < 3 || fd > INT_MAX || pos >= (int64_t)cap_argc - 1) { free(tab); return; }
        if (k < n) {
            if (v[k] != ',' || k + 1 == n) { free(tab); return; }
            k++;
        }
        bool seen_fd = false;
        for (int64_t j = 0; j < count; j++) {
            if (tab[3 * j] == pos && tab[3 * j + 1] == kind) { free(tab); return; }
            if (tab[3 * j + 2] == fd) seen_fd = true;
        }
        if (!seen_fd) {
            /* A descriptor repeated across entries is checked once; more than
               CAP_PREOPEN_MAX_FDS distinct descriptors refuse the variable, as in every runtime. */
            if (++distinct > CAP_PREOPEN_MAX_FDS) { free(tab); return; }
            struct stat st;
            if (fstat((int)fd, &st) != 0 || !S_ISDIR(st.st_mode)) { free(tab); return; }
        }
        tab[3 * count] = pos; tab[3 * count + 1] = kind; tab[3 * count + 2] = fd;
        count++;
    }
    if (count == 0) { free(tab); return; }
    for (int64_t j = 0; j < count; j++) {
        int flags = fcntl((int)tab[3 * j + 2], F_GETFD);
        if (flags >= 0) (void)fcntl((int)tab[3 * j + 2], F_SETFD, flags | FD_CLOEXEC);
    }
    cap_preopen_tab = tab;
    cap_preopen_n = count;
}

static void cap_preopens_init(void) {
    const char *v = getenv("CAPSTAN_PREOPENS");
    if (!v) return;
    cap_preopens_parse(v);
    (void)unsetenv("CAPSTAN_PREOPENS");
}

/* The descriptor recorded for (i, kind), or -1. */
static int cap_fs_preopen_fd(int64_t i, char kind) {
    for (int64_t j = 0; j < cap_preopen_n; j++)
        if (cap_preopen_tab[3 * j] == i && cap_preopen_tab[3 * j + 1] == kind) return (int)cap_preopen_tab[3 * j + 2];
    return -1;
}

/* Issue the handle recorded for (i, kind): a duplicate, close-on-exec, of a descriptor that is
   still a directory. The recorded descriptor stays open. */
static CapHost *cap_fs_issue_preopen(int64_t i, char kind, int64_t bits) {
#if defined(CAP_FS_SUPPORTED)
    if (bits <= 0 || !cap_fs_arg(i)) return NULL;
    int src = cap_fs_preopen_fd(i, kind);
    if (src < 0) return NULL;
    struct stat st;
    if (fstat(src, &st) != 0 || !S_ISDIR(st.st_mode)) return NULL;
    int fd = fcntl(src, F_DUPFD_CLOEXEC, 3);
    return fd < 0 ? NULL : cap_fs_issue(fd, bits);
#else
    (void)i; (void)kind; (void)bits;
    return NULL;
#endif
}

/* host_arg_directory(i, "rights"): the directory argument i names, as the launcher opened it
   (relative to the start directory, links followed, once). None if none was passed. */
static CapHost *cap_host_arg_directory(int64_t i, CapStr *rights) {
#if defined(CAP_FS_SUPPORTED)
    return cap_fs_issue_preopen(i, 'd', cap_fs_rights(rights));
#else
    (void)i; (void)rights;
    return NULL;
#endif
}

/* The offset of argument a's last name (after its last '/'), or -1 if it has none that
   validate_name() accepts. */
static int64_t cap_fs_arg_cut(const char *a) {
    int64_t n = (int64_t)strlen(a), cut = 0;
    for (int64_t k = 0; k < n; k++) if (a[k] == '/') cut = k + 1;
    return cap_name_ok(a + cut, n - cut) ? cut : -1;
}

/* arg_name(i): the last name of argument i, as a PathName, or none. */
static CapStr *cap_arg_name(int64_t i) {
    const char *a = cap_fs_arg(i);
    if (!a) return NULL;
    int64_t cut = cap_fs_arg_cut(a);
    if (cut < 0) return NULL;
    return cap_str_new(a + cut, (int64_t)strlen(a) - cut);
}

/* host_arg_parent(i, "rights"): argument i names a file; the directory that holds it, as the
   launcher opened it (the argument up to its last '/', or the start directory; links followed,
   once). The file is then arg_name(i) beneath it, and is never reached through a link (D6). None
   if the argument's last name is not a name, or if no directory was passed. */
static CapHost *cap_host_arg_parent(int64_t i, CapStr *rights) {
#if defined(CAP_FS_SUPPORTED)
    const char *a = cap_fs_arg(i);
    if (!a || cap_fs_arg_cut(a) < 0) return NULL;
    return cap_fs_issue_preopen(i, 'p', cap_fs_rights(rights));
#else
    (void)i; (void)rights;
    return NULL;
#endif
}

/* The name of a temporary directory: "capstan-" and the hex digits of r, NUL-terminated, written
   from a table with every index checked against the buffer; 0 (nothing usable) if it does not fit. */
static int cap_fs_temp_name(char *out, size_t cap, const unsigned char *r, size_t n) {
    static const char hex[] = "0123456789abcdef";
    static const char prefix[] = "capstan-";
    size_t plen = sizeof prefix - 1;
    if (n > (SIZE_MAX - plen - 1) / 2 || plen + 2 * n + 1 > cap) return 0;
    memcpy(out, prefix, plen);
    for (size_t k = 0; k < n; k++) {
        out[plen + 2 * k] = hex[r[k] >> 4];
        out[plen + 2 * k + 1] = hex[r[k] & 15];
    }
    out[plen + 2 * n] = 0;
    return 1;
}

/* host_temp_directory(): a new, empty directory that only this process's user can open,
   created exclusively with a random name and mode 0700 in the system's temporary location
   (never $TMPDIR: the environment does not choose a place, C9, C12), with every right. It is
   removed at host_close if it is empty then. */
static CapHost *cap_host_temp_directory(void) {
#if defined(CAP_FS_SUPPORTED)
#if defined(__APPLE__)
    CapStr *base_name = cap_str_new("/private/tmp", 12);
#else
    CapStr *base_name = cap_str_new("/tmp", 4);
#endif
    int64_t base = cap_fs_open_root(base_name);
    if (base < 0) return NULL;
    for (int attempt = 0; attempt < 16; attempt++) {
        unsigned char r[12];
        FILE *u = fopen("/dev/urandom", "rb");
        if (u) setvbuf(u, NULL, _IONBF, 0);
        size_t got = u ? fread(r, 1, sizeof r, u) : 0;
        if (u) fclose(u);
        if (got != sizeof r) break;
        char name[40];
        if (!cap_fs_temp_name(name, sizeof name, r, sizeof r)) break;
        if (mkdirat((int)base, name, 0700) != 0) { if (errno == EEXIST) continue; break; }
        int fd = openat((int)base, name, CAP_FS_DIR_FLAGS | O_NOFOLLOW);
        struct stat st;
        if (fd < 0 || fstat(fd, &st) != 0 || !S_ISDIR(st.st_mode) || st.st_uid != geteuid() || (st.st_mode & 0777) != 0700) {
            if (fd >= 0) close(fd);
            (void)unlinkat((int)base, name, AT_REMOVEDIR);
            break;
        }
        CapHost *h = cap_fs_issue(fd, CAP_FS_READ | CAP_FS_WRITE | CAP_FS_CREATE | CAP_FS_LIST);
        h->tmp_parent = (int)base;
        memcpy(h->tmp_name, name, strlen(name) + 1);
        return h;
    }
    close((int)base);
    return NULL;
#else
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

/* Who takes the bytes of a file. The first call has n == 0 and in `expected` the size the file seems to
   have. 0, or an error, which ends the reading. */
typedef int64_t (*CapPour)(void *to, const char *bytes, int64_t n, int64_t expected);

/* Pours the bytes of the open descriptor fd, which is closed on every path. An error, which makes what
   was poured worthless, unless it is a regular file with one link and at most max bytes, and the inode
   it pins did not change while it was read. */
static int64_t cap_pour_pinned_fd(int fd, int64_t max, CapPour pour, void *to) {
    struct stat before;
    if (fstat(fd, &before) != 0 || !S_ISREG(before.st_mode) ||
        before.st_nlink != 1 || before.st_size < 0 || before.st_size > max) {
        close(fd);
        return CAP_HE_PLATFORM_FAILURE;
    }
    int64_t err = pour(to, NULL, 0, (int64_t)before.st_size);
    if (err) { close(fd); return err; }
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
        err = pour(to, chunk, (int64_t)got, 0);
        if (err) { close(fd); return err; }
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
    return failed || too_long ? CAP_HE_PLATFORM_FAILURE : 0;
}
static int64_t cap_buf_pour(void *to, const char *bytes, int64_t n, int64_t expected) {
    CapBuf *b = (CapBuf *)to;
    if (n) cap_buf_put(b, bytes, n); else *b = cap_buf_new(expected > 0 ? expected + 1 : 4096);
    return 0;
}

/* The bytes of the regular file rel beneath d, at most max of them, or none
   (dir_error says why). FIFOs, devices, sockets, directories, symlinks and
   files with more than one link are refused, never read, so a read cannot
   block on a writer (STDLIB-V06 finding 11). */
static int64_t cap_dir_pour(CapHost *d, CapStr *rel, int64_t max, CapPour pour, void *to) {
    if (cap_dir_live(d)) return cap_dir_fail(d, CAP_HE_INVALID_CAPABILITY);
    if (!(d->size & CAP_FS_READ)) return cap_dir_fail(d, CAP_HE_FS_DENIED);
    if (!cap_workspace_components_ok(rel, false)) return cap_dir_fail(d, CAP_HE_INVALID_ARGUMENT);
#if defined(CAP_FS_SUPPORTED)
    int fd = cap_dir_open_beneath(d, rel, O_RDONLY | O_NONBLOCK | O_NOCTTY | O_CLOEXEC | O_NOFOLLOW);
    if (fd < 0) return cap_dir_fail(d, cap_dir_errno(errno));
    struct stat st;
    if (fstat(fd, &st) != 0) { close(fd); return cap_dir_fail(d, CAP_HE_PLATFORM_FAILURE); }
    /* The descriptor the walk opened is the one that is read: nothing is
       resolved a second time. */
    if (!S_ISREG(st.st_mode) || st.st_nlink != 1) { close(fd); return cap_dir_fail(d, CAP_HE_FS_NOT_REGULAR); }
    if (st.st_size > max) { close(fd); return cap_dir_fail(d, CAP_HE_LIMIT_EXCEEDED); }
    return cap_dir_fail(d, cap_pour_pinned_fd(fd, max, pour, to));    /* 0: it is read */
#else
    (void)max; (void)pour; (void)to;
    return cap_dir_fail(d, CAP_HE_UNSUPPORTED);
#endif
}
static CapStr *cap_dir_read(CapHost *d, CapStr *rel, int64_t max, int64_t loc) {
    if (CAP_UNLIKELY(max < 0 || max > CAP_READ_FILE_MAX_BYTES))
        cap_panic("dir_read() limit outside 0..2^30", "CWE-789", loc);
    CapBuf b = {NULL, 0};
    return cap_dir_pour(d, rel, max, cap_buf_pour, &b) ? NULL : b.s;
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
                 (unsigned long long)(__atomic_add_fetch(&counter, 1, __ATOMIC_RELAXED) ^ (uint64_t)ts.tv_nsec), (unsigned)attempt);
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

/* Give the fsynced temporary file tmp in pdir the name name, which must not exist: never
   replacing an entry that appeared meanwhile (by that spelling or, on a folding volume, another).
   Linux: renameat2(RENAME_NOREPLACE), which ext4, xfs, btrfs, tmpfs, f2fs, vfat, exfat and SMB
   support; macOS: renameatx_np(RENAME_EXCL). Where the file system has neither, a hard link, which
   never replaces either; where it has no hard links (vfat, exfat or SMB on an old kernel), the
   operation is refused (-15) rather than done by a rename that could replace. tmp is gone on
   return either way; the mode bits are the temporary file's. 0, or -1 and errno. */
#if defined(__linux__) && !defined(SYS_renameat2) && defined(__x86_64__)
#define SYS_renameat2 316
#endif
static int cap_fs_place_new(int pdir, const char *tmp, const char *name) {
    int r = -1, e = ENOSYS;
#if defined(CAP_FS_TEST_NO_RENAME2)
    /* tests/fs/fs_ops.py: as on a file system without a rename that never replaces */
#elif defined(__linux__) && defined(SYS_renameat2)
    r = (int)syscall(SYS_renameat2, pdir, tmp, pdir, name, 1u /* RENAME_NOREPLACE */);
    e = errno;
    if (r == 0) return 0;
#elif defined(__APPLE__) && defined(RENAME_EXCL)
    r = renameatx_np(pdir, tmp, pdir, name, RENAME_EXCL);
    e = errno;
    if (r == 0) return 0;
#endif
    if (e == EINVAL || e == ENOSYS || e == EOPNOTSUPP || e == ENOTSUP) {
        r = linkat(pdir, tmp, pdir, name, 0);
        e = errno;
        if (r != 0 && (e == EPERM || e == EOPNOTSUPP || e == ENOTSUP || e == ENOSYS)) e = EOPNOTSUPP;
    }
    (void)unlinkat(pdir, tmp, 0);
    if (r != 0) { errno = e; return -1; }
    return 0;
}

/* Replace (or, with the create right, create) the regular file rel beneath d
   with exactly data: written to a temporary file in the same directory,
   fsynced, renamed over the target, and the directory fsynced. Readers see the
   old content or the new, never part of either. 0 or a negative error. */
/* cap_fs_replace: put the temporary tmp in pdir in place of the regular file name, which was
   there when the caller looked, without ever creating name (review of #1074: a Directory with
   write but not create rights must not create a file that vanished between the look and the
   rename). Linux: renameat2(RENAME_EXCHANGE); macOS: renameatx_np(RENAME_SWAP). Each fails if name
   is gone. The entry swapped out must still be one regular file (else it is swapped back and
   CAP_HE_FS_NOT_REGULAR); it is then removed. If name is gone, a Directory that may create places
   the file with cap_fs_place_new; one that may not gets CAP_HE_FS_DENIED. Where the file system
   cannot exchange, a Directory that may create renames over name; one that may not gets
   CAP_HE_UNSUPPORTED (fail closed). 0, or a CAP_HE_ error.
   The temporary name is removed only while it is known to hold the file this write made (its
   device and inode, taken before the exchange) or the regular file it replaced: an entry the
   program did not write is never deleted. If the entry swapped out is not one regular file and
   swapping it back fails (another process renamed in the same directory meanwhile), both names
   are left as they are and the result is CAP_HE_PLATFORM_FAILURE. If the swapped-out entry can no
   longer be examined, the new content is in place: the result is 0 and that entry is left at the
   temporary name. */
static int64_t cap_fs_replace(int pdir, const char *tmp, const char *name, bool may_create) {
    int r = -1, e = ENOSYS;
    struct stat mine;
    if (fstatat(pdir, tmp, &mine, AT_SYMLINK_NOFOLLOW) != 0) { int fe = errno; (void)unlinkat(pdir, tmp, 0); return cap_dir_errno(fe); }
#if defined(CAP_FS_TEST_NO_RENAME2)
#elif defined(__linux__) && defined(SYS_renameat2)
    r = (int)syscall(SYS_renameat2, pdir, tmp, pdir, name, 2u /* RENAME_EXCHANGE */);
    e = errno;
#elif defined(__APPLE__) && defined(RENAME_SWAP)
    r = renameatx_np(pdir, tmp, pdir, name, RENAME_SWAP);
    e = errno;
#endif
    if (r == 0) {
        struct stat old;
        if (fstatat(pdir, tmp, &old, AT_SYMLINK_NOFOLLOW) != 0) return 0;   /* the new content is in place */
        if (S_ISREG(old.st_mode) && old.st_nlink == 1) {
            (void)unlinkat(pdir, tmp, 0);
            return 0;
        }
        int back = -1;
#if defined(__linux__) && defined(SYS_renameat2)
        back = (int)syscall(SYS_renameat2, pdir, tmp, pdir, name, 2u);
#elif defined(__APPLE__) && defined(RENAME_SWAP)
        back = renameatx_np(pdir, tmp, pdir, name, RENAME_SWAP);
#endif
        struct stat now;
        if (back == 0 && fstatat(pdir, tmp, &now, AT_SYMLINK_NOFOLLOW) == 0 &&
            now.st_dev == mine.st_dev && now.st_ino == mine.st_ino) {
            (void)unlinkat(pdir, tmp, 0);
            return CAP_HE_FS_NOT_REGULAR;
        }
        return CAP_HE_PLATFORM_FAILURE;   /* both names left as they are */
    }
    if (e == ENOENT) {
        if (!may_create) { (void)unlinkat(pdir, tmp, 0); return CAP_HE_FS_DENIED; }
        return cap_fs_place_new(pdir, tmp, name) == 0 ? 0 : cap_dir_errno(errno);
    }
    if (e == EINVAL || e == ENOSYS || e == EOPNOTSUPP || e == ENOTSUP) {
        if (!may_create) { (void)unlinkat(pdir, tmp, 0); return CAP_HE_UNSUPPORTED; }
        if (renameat(pdir, tmp, pdir, name) == 0) return 0;
        e = errno;
    }
    (void)unlinkat(pdir, tmp, 0);
    return cap_dir_errno(e);
}

static int64_t cap_dir_write(CapHost *d, CapStr *rel, CapStr *data) {
    if (cap_dir_live(d)) return cap_dir_fail(d, CAP_HE_INVALID_CAPABILITY);
    if (!cap_workspace_components_ok(rel, false)) return cap_dir_fail(d, CAP_HE_INVALID_ARGUMENT);
#if defined(CAP_FS_SUPPORTED)
    const char *name;
    int pdir = cap_dir_open_parent(d, rel, &name);
    if (pdir < 0) return cap_dir_fail(d, cap_dir_errno(errno));
    int64_t exact = cap_fs_exact_last(pdir, name);
    if (exact) { close(pdir); return cap_dir_fail(d, exact); }
    struct stat st;
    mode_t mode = 0644;
    bool existed = false;
    if (fstatat(pdir, name, &st, AT_SYMLINK_NOFOLLOW) == 0) {
        if (!S_ISREG(st.st_mode) || st.st_nlink != 1) { close(pdir); return cap_dir_fail(d, CAP_HE_FS_NOT_REGULAR); }
        if (!(d->size & CAP_FS_WRITE)) { close(pdir); return cap_dir_fail(d, CAP_HE_FS_DENIED); }
        mode = st.st_mode & 0777;
        existed = true;
    } else if (errno == ENOENT) {
        if (!(d->size & CAP_FS_CREATE)) { close(pdir); return cap_dir_fail(d, CAP_HE_FS_DENIED); }
    } else {
        int e = errno; close(pdir); return cap_dir_fail(d, cap_dir_errno(e));
    }
    char tmp[40];
    int64_t err = cap_dir_write_temp(pdir, data, mode, tmp);
    if (err) { close(pdir); return cap_dir_fail(d, err); }
    /* A file that was there (by its exact name) is replaced by an exchange that never creates it
       (cap_fs_replace); a new one is placed by a rename that never replaces (cap_fs_place_new), so
       no entry that appeared meanwhile, under this spelling or another, is overwritten. */
    if (existed) {
        int64_t rep = cap_fs_replace(pdir, tmp, name, (d->size & CAP_FS_CREATE) != 0);
        if (rep != 0) { close(pdir); return cap_dir_fail(d, rep); }
    } else if (cap_fs_place_new(pdir, tmp, name) != 0) {
        int e = errno; close(pdir); return cap_dir_fail(d, cap_dir_errno(e));
    }
    int synced = fsync(pdir);
    int se = errno;
    close(pdir);
    if (synced != 0) return cap_dir_fail(d, cap_dir_errno(se));   /* fsync's own error */
    d->live = 0;
    return 0;
#else
    (void)data;
    return cap_dir_fail(d, CAP_HE_UNSUPPORTED);
#endif
}

/* The typed writes (SINK-TYPES-V0.1, S2, an allow-list since rv27): each format is written
   only to a last name with exactly one '.', followed by ASCII that is, without ASCII case, one of
   the format's extensions (exts, separated by spaces; "!" for an executable, a name with no
   '.'), so that whoever chooses the name cannot choose how the program's text or bytes are read
   (CWE-434): not x.php.png, not a.html.xyz, and not a look-alike of an extension (a.jſ,
   x.ｈｔｍｌ), since no character outside ASCII equals one inside it by case folding, and D9 refuses
   every best-fit '.' in a name. The checker refuses a fixed name that does not fit; this refuses
   a validated one: HOST_FS_FORMAT_MISMATCH, and nothing is written. */
static bool cap_fs_ext_fits(CapStr *rel, const char *exts) {
    int64_t start = 0, dots = 0, dot = -1;
    for (int64_t i = 0; i < rel->len; i++) {
        if (rel->data[i] == '/') { start = i + 1; dots = 0; dot = -1; }
        else if (rel->data[i] == '.') { dots++; dot = i; }
    }
    (void)start;
    if (strcmp(exts, "!") == 0) return dots == 0;   /* an executable: no '.' at all */
    if (dots != 1) return false;                     /* x.php.png, a.html.xyz */
    int64_t n = rel->len - dot - 1;
    for (int64_t k = 0; k < n; k++) if ((unsigned char)rel->data[dot + 1 + k] >= 0x80) return false;   /* look-alikes */
    const char *e = exts;
    while (*e) {
        size_t w = strcspn(e, " ");
        if ((int64_t)w == n) {
            bool same = true;
            for (int64_t k = 0; k < n && same; k++) {
                unsigned char c = (unsigned char)rel->data[dot + 1 + k];
                if (c >= 'A' && c <= 'Z') c = (unsigned char)(c + 32);
                same = c == (unsigned char)e[k];
            }
            if (same) return true;
        }
        e += w;
        while (*e == ' ') e++;
    }
    return false;
}
static int64_t cap_dir_write_as(CapHost *d, CapStr *rel, CapStr *data, const char *exts) {
    if (cap_dir_live(d)) return cap_dir_fail(d, CAP_HE_INVALID_CAPABILITY);
    if (!cap_fs_ext_fits(rel, exts)) return cap_dir_fail(d, CAP_HE_FS_FORMAT_MISMATCH);
    return cap_dir_write(d, rel, data);
}
static int64_t cap_dir_write_html(CapHost *d, CapStr *rel, CapStr *data) { return cap_dir_write_as(d, rel, data, "html htm"); }
static int64_t cap_dir_write_csv(CapHost *d, CapStr *rel, CapStr *data) { return cap_dir_write_as(d, rel, data, "csv"); }
static int64_t cap_dir_write_log(CapHost *d, CapStr *rel, CapStr *data) { return cap_dir_write_as(d, rel, data, "log txt"); }
static int64_t cap_dir_write_json(CapHost *d, CapStr *rel, CapStr *data) { return cap_dir_write_as(d, rel, data, "json"); }
static int64_t cap_dir_write_c(CapHost *d, CapStr *rel, CapStr *data) { return cap_dir_write_as(d, rel, data, "c h"); }
static int64_t cap_dir_write_png(CapHost *d, CapStr *rel, CapStr *data) { return cap_dir_write_as(d, rel, data, "png"); }
static int64_t cap_dir_write_bin(CapHost *d, CapStr *rel, CapStr *data) { return cap_dir_write_as(d, rel, data, "bin elf"); }
static int64_t cap_dir_write_asm(CapHost *d, CapStr *rel, CapStr *data) { return cap_dir_write_as(d, rel, data, "s"); }
static int64_t cap_dir_write_cap(CapHost *d, CapStr *rel, CapStr *data) { return cap_dir_write_as(d, rel, data, "cap"); }
static int64_t cap_dir_write_exec(CapHost *d, CapStr *rel, CapStr *data) { return cap_dir_write_as(d, rel, data, "!"); }
static CapHost *cap_host_arg_parent(int64_t i, CapStr *rights);
static CapStr *cap_arg_name(int64_t i);
/* arg_write(i, data): Bytes to the file the operator named as argument i, beneath the directory
   that holds it (host_arg_parent with write and create, arg_name), never through a link: the
   operator chose the name, so no extension is required. 0 or a negative error. */
static int64_t cap_arg_write(int64_t i, CapStr *data) {
    CapStr *rights = cap_str_new("write,create", 12);
    CapHost *d = cap_host_arg_parent(i, rights);
    CapStr *name = cap_arg_name(i);
    if (!d || !name) { if (d) cap_host_close(d); return CAP_HE_INVALID_ARGUMENT; }
    int64_t r = cap_dir_write(d, name, data);
    cap_host_close(d);
    return r;
}
/* arg_write_c(i, data): CSource to the file the operator named, whose last extension is .c or .h. */
static int64_t cap_arg_write_c(int64_t i, CapStr *data) {
    CapStr *name = cap_arg_name(i);
    if (!name) return CAP_HE_INVALID_ARGUMENT;
    int64_t n = name->len;
    bool c = n >= 2 && name->data[n - 2] == '.' && ((name->data[n - 1] | 0x20) == 'c' || (name->data[n - 1] | 0x20) == 'h');
    if (!c) return CAP_HE_FS_FORMAT_MISMATCH;
    return cap_arg_write(i, data);
}

/* Create the regular file rel beneath d with exactly data, failing with
   EXISTS if anything is already there: the content is complete before the
   name appears (a fsynced temporary given the name by cap_fs_place_new, which never replaces). */
static int64_t cap_dir_create(CapHost *d, CapStr *rel, CapStr *data) {
    if (cap_dir_live(d)) return cap_dir_fail(d, CAP_HE_INVALID_CAPABILITY);
    if (!(d->size & CAP_FS_CREATE)) return cap_dir_fail(d, CAP_HE_FS_DENIED);
    if (!cap_workspace_components_ok(rel, false)) return cap_dir_fail(d, CAP_HE_INVALID_ARGUMENT);
#if defined(CAP_FS_SUPPORTED)
    const char *name;
    int pdir = cap_dir_open_parent(d, rel, &name);
    if (pdir < 0) return cap_dir_fail(d, cap_dir_errno(errno));
    int64_t exact = cap_fs_exact_last(pdir, name);
    if (exact) { close(pdir); return cap_dir_fail(d, exact); }
    char tmp[40];
    int64_t err = cap_dir_write_temp(pdir, data, 0644, tmp);
    if (err) { close(pdir); return cap_dir_fail(d, err); }
    if (cap_fs_place_new(pdir, tmp, name) != 0) { int e = errno; close(pdir); return cap_dir_fail(d, cap_dir_errno(e)); }
    int synced = fsync(pdir);
    int se = errno;
    close(pdir);
    if (synced != 0) return cap_dir_fail(d, cap_dir_errno(se));   /* fsync's own error */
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
    int64_t exact = cap_fs_exact_last(pdir, name);
    if (exact) { close(pdir); return cap_dir_fail(d, exact); }
    int made = mkdirat(pdir, name, 0755);
    int e = errno;
    if (made == 0 && (made = fsync(pdir)) != 0) e = errno;   /* fsync's own error, not a stale one */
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
    int64_t exact = cap_fs_exact_last(pdir, name);
    if (exact) { close(pdir); return cap_dir_fail(d, exact); }
    struct stat st;
    if (fstatat(pdir, name, &st, AT_SYMLINK_NOFOLLOW) != 0) { int e = errno; close(pdir); return cap_dir_fail(d, cap_dir_errno(e)); }
    if (!S_ISREG(st.st_mode)) { close(pdir); return cap_dir_fail(d, CAP_HE_FS_NOT_REGULAR); }
    int gone = unlinkat(pdir, name, 0);
    int e = errno;
    if (gone == 0 && (gone = fsync(pdir)) != 0) e = errno;   /* fsync's own error, not a stale one */
    close(pdir);
    if (gone != 0) return cap_dir_fail(d, cap_dir_errno(e));
    d->live = 0;
    return 0;
#else
    return cap_dir_fail(d, CAP_HE_UNSUPPORTED);
#endif
}

/* Remove the empty directory rel beneath d: never a file, a link or anything in it (a directory
   that is not empty fails with EXISTS), never recursive. Needs write. */
static int64_t cap_dir_remove_dir(CapHost *d, CapStr *rel) {
    if (cap_dir_live(d)) return cap_dir_fail(d, CAP_HE_INVALID_CAPABILITY);
    if (!(d->size & CAP_FS_WRITE)) return cap_dir_fail(d, CAP_HE_FS_DENIED);
    if (!cap_workspace_components_ok(rel, false)) return cap_dir_fail(d, CAP_HE_INVALID_ARGUMENT);
#if defined(CAP_FS_SUPPORTED)
    const char *name;
    int pdir = cap_dir_open_parent(d, rel, &name);
    if (pdir < 0) return cap_dir_fail(d, cap_dir_errno(errno));
    int64_t exact = cap_fs_exact_last(pdir, name);
    if (exact) { close(pdir); return cap_dir_fail(d, exact); }
    struct stat st;
    if (fstatat(pdir, name, &st, AT_SYMLINK_NOFOLLOW) != 0) { int e = errno; close(pdir); return cap_dir_fail(d, cap_dir_errno(e)); }
    if (!S_ISDIR(st.st_mode)) { close(pdir); return cap_dir_fail(d, CAP_HE_FS_NOT_REGULAR); }
    int gone = unlinkat(pdir, name, AT_REMOVEDIR);
    int e = errno;
    if (gone == 0 && (gone = fsync(pdir)) != 0) e = errno;   /* fsync's own error, not a stale one */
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
typedef int64_t (*CapEachName)(void *to, const char *name, size_t n);
static int64_t cap_dir_each(CapHost *d, CapStr *rel, int64_t max, CapEachName each, void *to) {
    if (cap_dir_live(d)) return cap_dir_fail(d, CAP_HE_INVALID_CAPABILITY);
    if (!(d->size & CAP_FS_LIST)) return cap_dir_fail(d, CAP_HE_FS_DENIED);
    if (rel->len > 0 && !cap_workspace_components_ok(rel, false)) return cap_dir_fail(d, CAP_HE_INVALID_ARGUMENT);
#if defined(CAP_FS_SUPPORTED)
    int fd = cap_dir_open_beneath(d, rel, O_RDONLY | O_DIRECTORY | O_CLOEXEC);
    if (fd < 0) return cap_dir_fail(d, cap_dir_errno(errno));
    DIR *dir = fdopendir(fd);
    if (!dir) { int e = errno; close(fd); return cap_dir_fail(d, cap_dir_errno(e)); }
    struct dirent *ent;
    int64_t n = 0;
    errno = 0;
    while ((ent = readdir(dir)) != NULL) {
        if (strcmp(ent->d_name, ".") == 0 || strcmp(ent->d_name, "..") == 0) { errno = 0; continue; }
        int64_t err = n++ == max ? CAP_HE_LIMIT_EXCEEDED : each(to, ent->d_name, strlen(ent->d_name));
        if (err) { closedir(dir); return cap_dir_fail(d, err); }
        errno = 0;
    }
    int e = errno;
    closedir(dir);
    return cap_dir_fail(d, e ? cap_dir_errno(e) : 0);
#else
    (void)max; (void)each; (void)to;
    return cap_dir_fail(d, CAP_HE_UNSUPPORTED);
#endif
}
/* Names go straight into the managed list, which the collector sees (a
   malloc'd array of managed strings would not keep them alive). */
static int64_t cap_list_name(void *to, const char *name, size_t n) {
    cap_list_push((CapList *)to, cap_vp(cap_str_new(name, (int64_t)n)));
    return 0;
}
static CapList *cap_dir_list(CapHost *d, CapStr *rel, int64_t max, int64_t loc) {
    if (CAP_UNLIKELY(max < 1 || max > CAP_FS_MAX_LIST))
        cap_panic("dir_list() limit outside 1..2^20", "CWE-789", loc);
    CapList *l = cap_list_new();
    if (cap_dir_each(d, rel, max, cap_list_name, l)) return NULL;
    if (l->len > 1) qsort(l->items, (size_t)l->len, sizeof *l->items, cap_dir_name_cmp);
    return l;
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
    int64_t now = cap_clock_real_ms(clock);
    if (now < 0) { d->status = now; return d; }
    d->last_ms = now + ms;
    return d;
}

/* The deadline's clock reading, or a negative HostError if either is invalid. */
static int64_t cap_deadline_now(CapHost *d) {
    cap_host_kind(d, CAP_HK_DEADLINE);
    if (d->status) return d->status;
    return cap_clock_real_ms(d->auth);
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

/* IPv4 exists only in a build that asks for it (capstanc --net-ipv4, after which
   the C compiler is given -DCAPSTAN_NET_IPV4=1; C source built as CSource may not
   define it): Schooner allows no IPv4 in any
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

/* The steps below never wait. The blocking operations take them with cap_net_wait() in between, and actors
   (capstan_actors.h) with the scheduler's poll(). Each poisons s when it fails. */
#define CAP_NET_WOULD_WAIT 1

/* Begin to connect s to its authority's address: 0 when connected, CAP_NET_WOULD_WAIT until s can be
   written to and cap_net_connect_end() says how it went, or a HostError. */
static int64_t cap_net_connect_begin(CapHost *s) {
#if defined(__linux__)
    struct sockaddr_storage ss;
    memset(&ss, 0, sizeof ss);
    memcpy(&ss, s->auth->sa, (size_t)s->auth->salen);
    if (connect(s->fd, (struct sockaddr *)&ss, (socklen_t)s->auth->salen) == 0) return 0;
    if (errno == EINPROGRESS || errno == EINTR) return CAP_NET_WOULD_WAIT;
    cap_host_poison(s, cap_net_errno(errno));
#else
    cap_host_poison(s, CAP_HE_UNSUPPORTED);
#endif
    return s->status;
}

static int64_t cap_net_connect_end(CapHost *s) {
#if defined(__linux__)
    int err = 0;
    socklen_t len = sizeof err;
    if (getsockopt(s->fd, SOL_SOCKET, SO_ERROR, &err, &len) != 0) err = errno;
    if (err != 0) cap_host_poison(s, cap_net_errno(err));
#else
    cap_host_poison(s, CAP_HE_UNSUPPORTED);
#endif
    return s->status;
}

/* Connect s to its authority's address before the deadline; s is poisoned on failure. */
static void cap_net_connect(CapHost *s, CapHost *d) {
    if (s->status) return;
    int64_t now = cap_deadline_now(d);
    if (now < 0) { cap_host_poison(s, now); return; }
    if (now >= d->last_ms) { cap_host_poison(s, CAP_HE_TIMED_OUT); return; }
    if (cap_net_connect_begin(s) != CAP_NET_WOULD_WAIT) return;
    int64_t w = cap_net_wait(s->fd, POLLOUT, d);
    if (w < 0) { cap_host_poison(s, w); return; }
    (void)cap_net_connect_end(s);
}

static CapHost *cap_tcp_connect(CapHost *a, CapHost *d) {
    cap_host_kind(d, CAP_HK_DEADLINE);
    CapHost *s = cap_net_open(a, CAP_HK_TCP_AUTH, CAP_HK_TCP, SOCK_STREAM);
    cap_net_connect(s, d);
    return s;
}

/* A stream that is not connected yet, for an actor to connect with start_tcp_connect(). */
static CapHost *cap_tcp_open(CapHost *a) { return cap_net_open(a, CAP_HK_TCP_AUTH, CAP_HK_TCP, SOCK_STREAM); }

/* Send data from *off on, as far as it goes: 0 when all is sent, CAP_NET_WOULD_WAIT or a HostError. */
static int64_t cap_tcp_send_step(CapHost *s, CapStr *data, int64_t *off) {
#if defined(__linux__)
    while (*off < data->len) {
        ssize_t r = send(s->fd, data->data + *off, (size_t)(data->len - *off), MSG_NOSIGNAL | MSG_DONTWAIT);
        if (r > 0) { *off += r; continue; }
        if (r < 0 && errno == EINTR) continue;
        if (r < 0 && (errno == EAGAIN || errno == EWOULDBLOCK)) return CAP_NET_WOULD_WAIT;
        cap_host_poison(s, r == 0 ? CAP_HE_PLATFORM_FAILURE : cap_net_errno(errno));
        return s->status;
    }
    return 0;
#else
    (void)data; (void)off;
    cap_host_poison(s, CAP_HE_UNSUPPORTED);
    return s->status;
#endif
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
    int64_t off = 0;
    for (;;) {
        st = cap_tcp_send_step(s, data, &off);
        if (st != CAP_NET_WOULD_WAIT) return st;
        int64_t w = cap_net_wait(s->fd, POLLOUT, d);
        if (w < 0) { cap_host_poison(s, w); return s->status; }
    }
}

/* Receive what there is, at most max bytes and one more than the budget has left: how many bytes, 0 if there
   are none yet, or -1 with s poisoned. */
static int64_t cap_tcp_receive_step(CapHost *s, char *to, int64_t max) {
    int64_t left = s->auth->size - s->auth->used;
#if defined(__linux__)
    ssize_t r;
    do { r = recv(s->fd, to, (size_t)(max < left + 1 ? max : left + 1), MSG_DONTWAIT); } while (r < 0 && errno == EINTR);
    if (r < 0 && (errno == EAGAIN || errno == EWOULDBLOCK)) return 0;
    if (r < 0) { cap_host_poison(s, cap_net_errno(errno)); return -1; }
    if (r == 0) { cap_host_poison(s, CAP_HE_PEER_CLOSED); return -1; }
    if (r > left) { cap_host_poison(s, CAP_HE_LIMIT_EXCEEDED); return -1; }
    s->auth->used += r;
    return r;
#else
    (void)to; (void)max; (void)left;
    cap_host_poison(s, CAP_HE_UNSUPPORTED);
    return -1;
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
    CapStr *out = (CapStr *)cap_alloc_atomic(cap_rt_checked_string_bytes(want, 1, 1, 0));
    for (;;) {
        int64_t r = cap_tcp_receive_step(s, out->data, want);
        if (r < 0) return NULL;
        if (r > 0) { out->len = r; out->data[r] = 0; return out; }
        int64_t w = cap_net_wait(s->fd, POLLIN, d);
        if (w == CAP_HE_TIMED_OUT) { out->len = 0; out->data[0] = 0; return out; }
        if (w < 0) { cap_host_poison(s, w); return NULL; }
    }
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

/* Send one datagram: 0, CAP_NET_WOULD_WAIT or a HostError. */
static int64_t cap_udp_send_step(CapHost *s, CapStr *data) {
#if defined(__linux__)
    ssize_t r;
    do { r = send(s->fd, data->data, (size_t)data->len, MSG_NOSIGNAL | MSG_DONTWAIT); } while (r < 0 && errno == EINTR);
    if (r == data->len) { s->auth->used += r; return 0; }
    if (r < 0 && (errno == EAGAIN || errno == EWOULDBLOCK)) return CAP_NET_WOULD_WAIT;
    cap_host_poison(s, r >= 0 ? CAP_HE_PLATFORM_FAILURE : cap_net_errno(errno));
#else
    (void)data;
    cap_host_poison(s, CAP_HE_UNSUPPORTED);
#endif
    return s->status;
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
    for (;;) {
        st = cap_udp_send_step(s, data);
        if (st != CAP_NET_WOULD_WAIT) return st;
        int64_t w = cap_net_wait(s->fd, POLLOUT, d);
        if (w == CAP_HE_TIMED_OUT) return w;
        if (w < 0) { cap_host_poison(s, w); return s->status; }
    }
}

/* Receive one datagram of at most max bytes: its length, 0 if there is none yet, -1 with s poisoned, or
   CAP_NET_DROPPED for one that was empty or longer. */
#define CAP_NET_DROPPED (-2)
static int64_t cap_udp_receive_step(CapHost *s, char *to, int64_t max) {
#if defined(__linux__)
    struct iovec iov = { to, (size_t)max };
    struct msghdr m;
    memset(&m, 0, sizeof m);
    m.msg_iov = &iov; m.msg_iovlen = 1;
    ssize_t r;
    do { r = recvmsg(s->fd, &m, MSG_DONTWAIT); } while (r < 0 && errno == EINTR);
    if (r < 0 && (errno == EAGAIN || errno == EWOULDBLOCK)) return 0;
    if (r < 0) { cap_host_poison(s, cap_net_errno(errno)); return -1; }
    if (r == 0 || (m.msg_flags & MSG_TRUNC)) return CAP_NET_DROPPED;
    if (r > s->auth->size - s->auth->used) { cap_host_poison(s, CAP_HE_LIMIT_EXCEEDED); return -1; }
    s->auth->used += r;
    return r;
#else
    (void)to; (void)max;
    cap_host_poison(s, CAP_HE_UNSUPPORTED);
    return -1;
#endif
}

/* One datagram of at most max (1..65,507) bytes, as untrusted text; "" if none
   arrived before the deadline (channel intact); NULL if the channel is poisoned. */
static CapStr *cap_udp_receive(CapHost *s, int64_t max, CapHost *d) {
    if (cap_net_check(s, CAP_HK_UDP)) return NULL;
    if (max <= 0 || max > CAP_NET_MAX_DATAGRAM) { cap_host_poison(s, CAP_HE_LIMIT_EXCEEDED); return NULL; }
    int64_t now = cap_deadline_now(d);
    if (now < 0) { cap_host_poison(s, now); return NULL; }
    CapStr *out = (CapStr *)cap_alloc_atomic(cap_rt_checked_string_bytes(max, 1, 1, 0));
    for (;;) {
        int64_t r = cap_udp_receive_step(s, out->data, max);
        if (r == -1) return NULL;
        if (r > 0) { out->len = r; out->data[r] = 0; return out; }
        int64_t w = 0;
        if (r == CAP_NET_DROPPED) {              /* a flood still ends at the deadline */
            w = cap_deadline_now(d);
            if (w >= d->last_ms) w = CAP_HE_TIMED_OUT;
        } else {
            w = cap_net_wait(s->fd, POLLIN, d);
        }
        if (w == CAP_HE_TIMED_OUT) { out->len = 0; out->data[0] = 0; return out; }
        if (w < 0) { cap_host_poison(s, w); return NULL; }
    }
}

/* net_bytes(b): what arrived for an actor; "" if nothing did before the deadline; NULL if the stream is
   closed. */
static CapStr *cap_net_bytes(CapHost *b) {
    cap_host_kind(b, CAP_HK_NET_BYTES);
    return b->env_names;
}

/* ------------------------------------------------------------------ */
/* Test harness                                                        */
/* ------------------------------------------------------------------ */

static int cap_tests_run = 0, cap_tests_failed = 0;

static void cap_run_test(const char *name, void (*fn)(void)) {
    cap_tests_run++;
    cap_worker.test_mode = 1;
    if (setjmp(cap_worker.test_jmp) == 0) {
        fn();
        cap_out_text("  pass  "); cap_out_text(name); cap_out_text("\n");
    } else {
        cap_tests_failed++;
        cap_out_text("  FAIL  "); cap_out_text(name); cap_out_text("\n");
    }
    cap_worker.test_mode = 0;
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
