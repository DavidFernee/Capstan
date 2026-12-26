/*
 * Capstan garbage collector (v0.2)
 *
 * A non-moving mark-sweep collector. Memory is freed automatically, and use
 * after free and double free stay impossible because programs never free
 * memory themselves.
 *
 *  - Small objects (<= 2 KiB) live in 64 KiB pages, one size class per page,
 *    so any address can be mapped to its object in constant time. Pointers
 *    into the middle of an object keep it alive.
 *  - Large objects are allocated individually and found by binary search.
 *  - "Atomic" allocations (strings, boxed integers, hash indexes) hold no
 *    pointers and are never scanned, so text cannot keep objects alive.
 *  - Secrets live in their own pages and are zeroed when collected, so a
 *    credential does not linger in freed memory (CWE-244).
 *  - The heap has a limit (CAPSTAN_MAX_HEAP, default three quarters of
 *    physical memory). Exceeding it stops the program safely (CWE-400).
 *  - Pages left empty by a collection are released to the operating system
 *    (madvise; reclaimable rather than returned on macOS, see cap_gc_release),
 *    beyond a reserve kept for reuse, and are reused before new
 *    memory is requested. Their addresses stay reserved, so a stale pointer
 *    into one is still recognised as pointing at nothing.
 *  - Roots: the machine stack, callee-saved registers (spilled with setjmp),
 *    and global variables registered by the generated code. The stack and
 *    object contents are scanned conservatively. In an allocation predicted to
 *    collect, the collection takes the program's registers and stack where the
 *    program called the allocator (cap_worker.entry_low), never the collector's
 *    own frames, whose spilled registers and locals can hold the address of an
 *    object the program has already dropped (#1190).
 *  - Generational (docs/architecture/GENERATIONAL-GC.md): marks are sticky, so
 *    an object that survives a collection stays marked ("old") until the next
 *    full collection clears every mark. A minor collection marks from the roots
 *    and from the remembered old objects only, and frees unreached young ones.
 *    Every store into a scanned heap object is followed, before anything that
 *    can allocate, by cap_gc_wb on that object (the write barrier), which logs
 *    it; the log is moved onto per-object cards when it fills and when a
 *    collection starts. Invariant (I): at the start of a minor collection every
 *    old object holding the address of a young object is on a dirty card.
 *
 * Environment:
 *   CAPSTAN_GC_STATS=1    print collector statistics on exit
 *   CAPSTAN_GC_STRESS=N   collect every N allocations (for testing)
 *   CAPSTAN_MAX_HEAP=N    heap limit in bytes; K, M and G suffixes accepted
 *   CAPSTAN_GC_GEN=0      every collection is full (generational collection off)
 *   CAPSTAN_GC_GEN_VERIFY=1  after every minor mark, run a full mark from the same
 *                         roots and stop (CWE-416) if the minor would free an
 *                         object the full mark reaches
 *   CAPSTAN_GC_VERIFY=1   quarantine every freed block: it is never reused, it is filled
 *                         with CAP_GC_POISON (a secret one with zeros, as it is wiped),
 *                         and every collection, and the program's normal exit, stop
 *                         (CWE-416) if any quarantined block has changed: a write after
 *                         free. With CAPSTAN_GC_STRESS, the collections it forces check
 *                         only when the quarantine has doubled since the last check, so
 *                         the cost stays linear (cap_gc_quarantine_due). A read after free reads the poison instead of a reused
 *                         block, so the program's output shows it. As the native
 *                         runtime's CAPSTAN_GC_VERIFY (lib/native/rt.cap); the test suite
 *                         runs the program corpus with it (tests/run.sh, "sanitizers").
 */
#ifndef CAPSTAN_GC_H
#define CAPSTAN_GC_H

#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
#include <errno.h>
#include <string.h>
#include <stdio.h>
#include <setjmp.h>
#include <pthread.h>
#include <sched.h>
#if defined(__APPLE__)
#include <dlfcn.h>
#include <mach-o/dyld.h>
#endif
#include <signal.h>
#include <unistd.h>
#if defined(__linux__)
#include <sys/resource.h>
#include <sys/syscall.h>
#endif
#include <sys/mman.h>
#if !defined(MAP_ANONYMOUS) && defined(MAP_ANON)
#define MAP_ANONYMOUS MAP_ANON
#endif

/* Upper bound on any length (see the heap limit below). */
#define CAP_MAX_LEN ((size_t)1 << 48)

#if defined(__clang__)
#define CAP_NO_SANITIZE __attribute__((no_sanitize("address"), noinline))
#elif defined(__GNUC__)
#define CAP_NO_SANITIZE __attribute__((no_sanitize_address, noinline))
#else
#define CAP_NO_SANITIZE
#endif

#if defined(__SANITIZE_ADDRESS__)
#define CAP_ASAN 1
#elif defined(__has_feature)
#if __has_feature(address_sanitizer)
#define CAP_ASAN 1
#endif
#endif

#define CAP_PAGE_SHIFT 16
#define CAP_PAGE_SIZE ((uintptr_t)1 << CAP_PAGE_SHIFT)
#define CAP_NCLASS 14
#define CAP_MIN_THRESHOLD ((size_t)8 << 20)
#define CAP_KINDS 3          /* 0: may hold pointers, 1: pointer-free, 2: secret (pointer-free, wiped) */
#define CAP_WB_LOG 1024      /* store-log entries before they are moved onto the cards */
#define CAP_GC_FULL_EVERY 8  /* a full collection after this many minor ones */
#define CAP_GC_OLD_GROWTH 4  /* ... or once the old generation has grown by a quarter of max(L, CAP_MIN_THRESHOLD) */

__attribute__((noreturn, cold, noinline)) static void cap_panic(const char *what, const char *cwe, int64_t loc);
static void cap_last_word(void);

/* Collector metadata and accounting are part of the trusted allocator. Never
   let a wrapped capacity or byte counter become an undersized allocation or
   bypass the configured heap limit. */
static size_t cap_gc_checked_add(size_t a, size_t b) {
    if (b > SIZE_MAX - a)
        cap_panic("garbage collector size addition overflow", "CWE-190", 0);
    return a + b;
}

static size_t cap_gc_checked_mul(size_t a, size_t b) {
    if (a && b > SIZE_MAX / a)
        cap_panic("garbage collector size multiplication overflow", "CWE-190", 0);
    return a * b;
}

static size_t cap_gc_next_capacity(size_t current, size_t required,
                                   size_t initial, size_t element_size) {
    if (!element_size)
        cap_panic("zero-sized garbage collector metadata element", "CWE-682", 0);
    size_t max_count = SIZE_MAX / element_size;
    if (required > max_count || current > max_count || !initial)
        cap_panic("garbage collector metadata capacity exceeds SIZE_MAX", "CWE-789", 0);
    size_t cap = current ? current : initial;
    if (cap > max_count)
        cap_panic("initial garbage collector metadata capacity exceeds SIZE_MAX", "CWE-789", 0);
    while (cap < required) {
        cap = cap > max_count / 2 ? max_count : cap * 2;
        if (!cap)
            cap_panic("garbage collector metadata capacity overflow", "CWE-190", 0);
    }
    return cap;
}

static size_t cap_gc_saturating_add(size_t a, size_t b) {
    return b > SIZE_MAX - a ? SIZE_MAX : a + b;
}

static const uint32_t cap_class_size[CAP_NCLASS] =
    {16, 32, 48, 64, 96, 128, 192, 256, 384, 512, 768, 1024, 1536, 2048};

/* The size class for n bytes (1 <= n <= 2048), by (n + 15) / 16: the first class of at
   least n bytes, as a search of cap_class_size finds it (tests/unit checks every n). */
static const uint8_t cap_class_of[129] = {
    0, 0, 1, 2, 3, 4, 4, 5, 5, 6, 6, 6, 6, 7, 7, 7, 7,
    8, 8, 8, 8, 8, 8, 8, 8, 9, 9, 9, 9, 9, 9, 9, 9,
    10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10,
    11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11,
    12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12,
    12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12,
    13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13,
    13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13};

/* For a slot size d of at most 2048 bytes: m with (x * m) >> 32 == x / d for every offset x
   in a page. m = ceil(2^32 / d) is exact while x * d < 2^32, and here x < 2^16 and
   d <= 2^11 (tests/unit checks every offset of every class). */
static uint32_t cap_gc_inverse(uint32_t d) {
    return (uint32_t)((((uint64_t)1 << 32) + d - 1) / d);
}

struct CapHeap;

typedef struct CapPage {
    char *base;
    struct CapHeap *owner;   /* the heap the page belongs to; NULL in the pool of pages no heap has */
    uint32_t objsize, nobj;
    uint32_t inverse;        /* (offset * inverse) >> 32 == offset / objsize for every offset in the page */
    int atomic;
    int spare;               /* empty and in the spare list, not in any free list */
    int released;            /* spare, released with madvise and not counted in the heap */
    uint8_t *alloc;
    uint8_t *mark;           /* sticky: set from the collection an object survives until the next full one */
    uint8_t *dirty;          /* the cards: one per slot, set for an old object stored into since the last collection */
    int any_dirty;           /* some card of this page is set */
    uint32_t *free_slots;       /* out-of-line indices for secret pages */
    uint32_t free_count, free_cap;
    uint8_t *quar;           /* CAPSTAN_GC_VERIFY: the slots freed and quarantined (never reused) */
    struct CapPage *next;    /* the next page that no heap has (cap_pages) */
} CapPage;

typedef struct { char *base; size_t size, alloc_size; int atomic, mark, dirty; } CapLarge;

/* A heap: everything the collector keeps, generational state included. The program's own is
   cap_gc; each actor has one more (cap_heap_open). A heap is collected by itself: its pages, its
   roots, its marks. That is sound because no object of one heap refers to an object of another
   (concurrency plan, D2 and G1), which CAPSTAN_GC_GEN_VERIFY and CAPSTAN_GC_VERIFY check. */
typedef struct CapHeap {
    int inited, stats;
    long stress, stress_count;
    CapPage **pages; size_t npages, cappages;
    CapPage **ptab; size_t ptab_cap;          /* hash table keyed by page number */
    void *freelist[CAP_KINDS][CAP_NCLASS];
    CapPage *recent[CAP_KINDS][CAP_NCLASS];   /* the page the last slot of this kind and class came from */
    size_t max_heap;
    CapLarge *large; size_t nlarge, caplarge;  /* sorted runs: from 0 to run[0], run[0] to run[1], ... to nlarge */
    size_t run[64]; int nrun;
    void ***roots; size_t nroots, caproots;
    uintptr_t lo, hi;
    size_t min_threshold;                     /* the least the program allocates between collections */
    size_t since, threshold, live, heap, peak_heap, total, collections;
    void **mstack; size_t msp, mcap;
    CapPage **spare; size_t nspare, capspare;  /* empty pages, reused before new ones */
    size_t released_total, reused_total;
    /* generational collection */
    int gen;                       /* 0: every collection is full (CAPSTAN_GC_GEN=0) */
    int gen_verify;                /* CAPSTAN_GC_GEN_VERIFY=1 */
    int barriered;                 /* the program was generated with write barriers (cap_gc_init_barriered) */
    int quarantine;                /* CAPSTAN_GC_VERIFY=1: freed blocks are poisoned and never reused */
    CapLarge *qlarge; size_t nqlarge, capqlarge;   /* the quarantined large objects */
    size_t qbytes;                 /* CAPSTAN_GC_VERIFY: bytes quarantined so far (they only grow) */
    size_t qchecked;               /* qbytes when the quarantine was last checked in full */
    int stress_forced;             /* the collection running was forced by CAPSTAN_GC_STRESS */
    int at_rest;                   /* the collection running has no handler's stack to scan (cap_heap_collect_at_rest) */
    size_t minors_since_full, minor_total, full_total, live_at_full;
    size_t heap_at_full;           /* heap (pages and large objects) after the last full collection */
    const void *wb_last;           /* the address logged last; cleared whenever the log is emptied */
    size_t wb_n;                   /* entries in wb_log */
    uintptr_t wb_log[CAP_WB_LOG];
    size_t reserved;               /* bytes promised to messages on their way here (cap_heap_promise) */
    int pressed;                   /* a message did not fit: collect in full at the next rest */
    int quota_busy;                /* with several workers: one of them reads or changes `heap` and `reserved` */
    struct CapHeap *next;          /* the next heap of the list that starts at cap_gc */
    int closed;                    /* CAPSTAN_GC_VERIFY: the actor is gone, its quarantine is still checked */
} CapHeap;

static CapHeap cap_gc;
/* The heap this worker allocates from: the program's, or that of the actor whose handler runs. */
static _Thread_local CapHeap *cap_heap = &cap_gc;
#define CAP_GC_UNLIKELY(x) __builtin_expect(!!(x), 0)

/* What belongs to one thread that runs Capstan code (a worker), and to no other: where its stack
   lies, where a failed check inside a test returns to, and where its allocator was entered. There
   is one worker, the main thread, until actors run (concurrency plan, step P1). */
typedef struct {
    char *stack_low, *stack_top;   /* the thread's stack */
    /* macOS: the top of main's frame, where the scan of the main thread's stack stops (NULL
       elsewhere, or when it cannot be found): the frames above main are dyld's, which hold no
       reference to the heap but do hold stale words that a conservative scan would take for
       references, keeping objects (secrets among them) that are dead. */
    char *main_top;
    /* While an allocation that collects is inside the allocator: the scan base of its collections,
       the address of a local of cap_gc_alloc_below_entry, which lies below the whole frame of
       cap_gc_alloc_collecting, where the program's callee-saved registers are spilled, and above the
       allocator's and the collector's frames. A collection with this set scans from here up, so it sees
       every register and stack word of the program and none of the collector's own frames, whose
       spilled registers and locals hold whatever the allocator and the collector last computed: such a
       word was sometimes the address of an 8 or 16 MiB buffer the program had dropped, which then
       stayed alive (about one run in a few hundred of the PNG budget test, at random; #1190). NULL
       otherwise; a collection started then (a direct cap_gc_collect, or one in an allocation that
       was not predicted to collect) scans from its own frame, as before, which is conservative. */
    char *entry_low;
    /* While an actor's handler runs: where the worker's stack stood when it started. The handler's
       frames lie below; those above belong to the scheduler and hold no reference into the actor's
       heap, so a scan stops here. NULL otherwise. */
    char *handler_top;
    size_t guard_below;            /* a fault this far below stack_low, or less, is a stack overflow; 0: no guard */
    void *altstack;                /* the signal stack of a worker other than the main thread */
    int test_mode;                 /* a failed check returns to test_jmp (cap_run_test) */
    jmp_buf test_jmp;
} CapWorker;

static _Thread_local CapWorker cap_worker;

/* What every heap shares is the list of heaps, the pool their quotas come out of, and the pages of
   closed heaps. Only its holder may read or change these. Nothing that can stop the program is called
   while it is held, because the end of the program takes it too (cap_gc_quarantine_exit). The rest of a
   heap belongs to the one thread that runs its actor. */
static pthread_mutex_t cap_heaps_mutex = PTHREAD_MUTEX_INITIALIZER;
static void cap_heaps_lock(void) {
    if (pthread_mutex_lock(&cap_heaps_mutex) != 0) cap_panic("cannot lock the list of heaps", "CWE-667", 0);
}
static void cap_heaps_unlock(void) {
    if (pthread_mutex_unlock(&cap_heaps_mutex) != 0) cap_panic("cannot unlock the list of heaps", "CWE-667", 0);
}

/* Set while several workers run actors: then no thread may look into a heap that is not its own, so the
   checks that one heap does not refer into another are left to runs with one worker. */
static int cap_many_workers = 0;

/* What a heap holds and what is promised to messages for it share its quota. The one is changed by the
   worker that runs the actor and the other by whoever sends to it, so each check of the sum, with the
   change that follows from it, is made alone. Nothing that can stop the program is called meanwhile. */
static void cap_quota_lock(CapHeap *h) {
    if (cap_many_workers) while (__atomic_exchange_n(&h->quota_busy, 1, __ATOMIC_ACQUIRE)) sched_yield();
}
static void cap_quota_unlock(CapHeap *h) {
    if (cap_many_workers) __atomic_store_n(&h->quota_busy, 0, __ATOMIC_RELEASE);
}

/* If the quota has room for `amount` more, adds `held` to what the heap holds and `promised` to what is
   promised, and returns 1. Otherwise 0, with nothing changed. */
static int cap_quota_add(CapHeap *h, size_t amount, size_t held, size_t promised) {
    cap_quota_lock(h);
    /* Zero is an uncapped sentinel for direct helper use. Initialization
       normalizes an explicit CAPSTAN_MAX_HEAP=0 to the hard CAP_MAX_LEN ceiling. */
    int sound = h->max_heap == 0 || (h->heap <= h->max_heap && h->reserved <= h->max_heap - h->heap);
    int fits = sound && (h->max_heap == 0 || amount <= h->max_heap - h->heap - h->reserved);
    if (fits && held > SIZE_MAX - h->heap) sound = 0;
    /* A sender leaves `heap` alone, which its owner reads without this lock. */
    if (fits && sound && held) h->heap += held;
    if (fits && sound && promised) h->reserved += promised;
    cap_quota_unlock(h);
    if (!sound) cap_panic("garbage collector heap accounting invariant violated", "CWE-682", 0);
    return fits;
}

static int cap_gc_heap_would_exceed(CapHeap *h, size_t amount) { return !cap_quota_add(h, amount, 0, 0); }
static int cap_gc_charge(CapHeap *h, size_t amount) { return cap_quota_add(h, amount, amount, 0); }

/* Returns 0, with nothing changed, if the heap does not hold that much. */
static int cap_gc_uncharge(CapHeap *h, size_t amount) {
    cap_quota_lock(h);
    int fits = amount <= h->heap;
    if (fits) h->heap -= amount;
    cap_quota_unlock(h);
    return fits;
}

/* Set once part of the program's limit is set aside for actors (cap_heap_reserve): from then on every
   heap's limit is that of one actor. */
static int cap_heap_shared = 0;

__attribute__((noreturn, cold, noinline)) static void cap_gc_over_limit(void) {
    cap_panic(cap_heap_shared ? "an actor needs more memory than its heap limit"
                              : "memory limit exceeded (raise it with CAPSTAN_MAX_HEAP)", "CWE-400", 0);
}

static void cap_gc_oom(void) {
    cap_last_word();
    fprintf(stderr, "capstan: out of memory\n");
    exit(102);
}

#ifdef CAP_GC_TESTING
static long cap_gc_test_meta_fail_after = -1;
#endif

static void *cap_gc_meta(size_t n) {
    /* A single metadata object must support pointer differences. */
    if (n > (size_t)PTRDIFF_MAX) cap_gc_oom();
#ifdef CAP_GC_TESTING
    if (cap_gc_test_meta_fail_after == 0) cap_gc_oom();
    if (cap_gc_test_meta_fail_after > 0) cap_gc_test_meta_fail_after--;
#endif
    void *p = calloc(1, n ? n : 1);
    if (!p) cap_gc_oom();
    return p;
}

static void *cap_gc_meta_array(size_t count, size_t element_size) {
    return cap_gc_meta(cap_gc_checked_mul(count, element_size));
}

/* Volatile clearing for secret page payloads; allocator metadata must not
   be written into a secret slot after it has been wiped. */
static void cap_gc_wipe(void *memory, size_t n) {
    volatile unsigned char *p = (volatile unsigned char *)memory;
    while (n--) *p++ = 0;
}

/* Clearing for every other freed block (design §7 of the Seachest design, audit I4):
   a freed block never keeps a program's data, as in the native runtime (rt_sweep), so
   copies of keys held in ordinary lists and strings do not linger in freed memory.
   memset, kept by the barrier, so it is fast enough for every block. */
static void cap_gc_clear(void *memory, size_t n) {
    memset(memory, 0, n);
    __asm__ __volatile__("" : : "r"(memory) : "memory");
}

#ifdef CAP_GC_TESTING
static void (*cap_gc_test_secret_wipe_hook)(const void *, size_t) = NULL;
/* Gives a word that a collection keeps in its own frame for its whole length, as a spilled
   register or a local of the collector can hold the address of a dropped object (#1190). */
static uintptr_t (*cap_gc_test_collector_word_hook)(void) = NULL;
/* Where the last collection kept the hook's word, and where its stack scan began (NULL when it
   scanned from its own frame, with no allocator entry): the word is outside the scan exactly
   when it lies below that base. */
static uintptr_t cap_gc_test_collector_word_at = 0;
static char *cap_gc_test_scan_base = NULL;
/* A watched address range: the address of the first scanned word that points into it. */
static uintptr_t cap_gc_test_watch = 0, cap_gc_test_watch_end = 0, cap_gc_test_watch_hit = 0;
/* The entry's jmp_buf in the last allocation that collected. */
static uintptr_t cap_gc_test_entry_regs = 0;
#endif

static void cap_gc_report(void) {
    fprintf(stderr, "gc: collections=%zu total_allocated=%zu live=%zu heap=%zu peak_heap=%zu pages_released=%zu pages_reused=%zu minor=%zu full=%zu\n",
            cap_gc.collections, cap_gc.total, cap_gc.live, cap_gc.heap, cap_gc.peak_heap,
            cap_gc.released_total, cap_gc.reused_total, cap_gc.minor_total, cap_gc.full_total);
}

/* ---- standard output ---------------------------------------------------------
 * What a program prints is kept here, not in stdio's buffer, so that it can be
 * written out with nothing but write(2) on every path that ends the program:
 * a normal return, exit(), a failed run-time check, out of memory, and the
 * signal handler below, where stdio must not be used. A program stopped by
 * runaway recursion (CWE-674) therefore still delivers what it printed first,
 * for example an audit line, as it does when any other check stops it.
 *
 * Buffering is as stdio's was: whole when standard output is a file or a pipe,
 * by line when it is a terminal (and a prompt is written before input is read).
 *
 * cap_out_drain is async-signal-safe: it only reads the two counters, calls
 * write, and stores them. Bytes are counted in cap_out_len only once they are in
 * the buffer, and cap_out_start moves past bytes as soon as they are written, so
 * a handler that interrupts the program anywhere writes each byte at most once.
 *
 * One worker at a time holds the buffer, to add to it or to write it out. A signal
 * handler that interrupts the holder is the same worker, so it goes ahead and
 * writes what is there; one on another worker waits for the holder, which never
 * waits for anything but write(2) while it holds the buffer. */
#define CAP_OUT_CAP 65536
static char cap_out_buf[CAP_OUT_CAP];
static volatile size_t cap_out_len = 0, cap_out_start = 0;
static int cap_out_mode = 0;             /* 0 not yet chosen, 1 whole, 2 by line */
static uintptr_t cap_out_holder = 0;     /* the worker that holds the buffer, by the address of its record */

/* Returns 1 if this call took the buffer, 0 if this worker held it already. */
static int cap_out_take(void) {
    uintptr_t me = (uintptr_t)&cap_worker, none = 0;
    if (__atomic_load_n(&cap_out_holder, __ATOMIC_RELAXED) == me) return 0;
    while (!__atomic_compare_exchange_n(&cap_out_holder, &none, me, 0, __ATOMIC_ACQUIRE, __ATOMIC_RELAXED)) {
        none = 0;
        sched_yield();
    }
    return 1;
}

static void cap_out_give(int took) {
    if (took) __atomic_store_n(&cap_out_holder, 0, __ATOMIC_RELEASE);
}

static void cap_out_raw(const char *data, size_t n) {
    while (n > 0) {
        ssize_t w = write(1, data, n);
        if (w < 0) { if (errno == EINTR) continue; return; }   /* as stdio: the output is lost */
        data += w; n -= (size_t)w;
    }
}

static void cap_out_drain(void) {
    int took = cap_out_take();
    size_t start = cap_out_start, len = cap_out_len;
    while (start < len && len <= CAP_OUT_CAP) {
        ssize_t w = write(1, cap_out_buf + start, len - start);
        if (w < 0) { if (errno == EINTR) continue; break; }
        start += (size_t)w;
        cap_out_start = start;
    }
    cap_out_len = 0;
    cap_out_start = 0;
    cap_out_give(took);
}

static void cap_out_write(const char *data, size_t n) {
    int took = cap_out_take();
    if (cap_out_mode == 0) {
        cap_out_mode = isatty(1) ? 2 : 1;
        atexit(cap_out_drain);
    }
    if (n > CAP_OUT_CAP - cap_out_len) {
        cap_out_drain();
        if (n >= CAP_OUT_CAP) { cap_out_raw(data, n); cap_out_give(took); return; }
    }
    memcpy(cap_out_buf + cap_out_len, data, n);
    cap_out_len = cap_out_len + n;
    if (cap_out_mode == 2 && memchr(data, '\n', n)) cap_out_drain();
    cap_out_give(took);
}

/* Before a worker ends the program. From here on only it prints: it keeps the buffer, and every other
   worker that comes to its own end, or has something to print, waits until the program is gone. */
static void cap_last_word(void) {
    static uintptr_t who = 0;
    uintptr_t me = (uintptr_t)&cap_worker, none = 0;
    if (!__atomic_compare_exchange_n(&who, &none, me, 0, __ATOMIC_ACQ_REL, __ATOMIC_ACQUIRE) && none != me)
        for (;;) pause();
    (void)cap_out_take();
}

/* Before reading standard input: a prompt on a terminal is shown first. */
static void cap_out_before_input(void) {
    if (cap_out_mode == 2) cap_out_drain();
}

/* ---- stack overflow guard (CWE-674) -----------------------------------------
 * Deep or infinite recursion runs into the guard page below the stack. Instead
 * of crashing, the program stops with a named runtime check, like any other. */
#define CAP_ALTSTACK 65536
#define CAP_MAIN_GUARD ((size_t)1 << 24)     /* nothing else is mapped this near the main thread's stack */
#define CAP_WORKER_GUARD ((size_t)1 << 20)   /* the guard area cap_worker_create asks for */
static char cap_altstack[CAP_ALTSTACK];      /* the main thread's */

static int cap_gc_stack_bounds(uintptr_t base, size_t size,
                                   uintptr_t *low, uintptr_t *high) {
    if (!size || size > UINTPTR_MAX - base) return 0;
    uintptr_t end = base + size;
    *low = base;
    *high = end;
    return 1;
}

static void cap_segv_handler(int sig, siginfo_t *si, void *uc) {
    (void)sig; (void)uc;
    uintptr_t address = (uintptr_t)si->si_addr;
    /* The kernel runs this on the thread that faulted, so this is that worker's record. */
    uintptr_t low = (uintptr_t)cap_worker.stack_low;
    size_t below = cap_worker.guard_below;
    uintptr_t lower = low > below ? low - below : 0;
    uintptr_t upper = low > UINTPTR_MAX - 65536 ? UINTPTR_MAX : low + 65536;
    static const char overflow_msg[] =
        "runtime check failed: stack overflow, recursion too deep [CWE-674 prevented]\n";
    static const char fault_msg[] =
        "capstan: internal error: invalid memory access; please report this as a bug\n";
    const char *msg = fault_msg;
    size_t msg_len = sizeof fault_msg - 1;
    int code = 105;
    if (below && address >= lower && address < upper) {
        msg = overflow_msg;
        msg_len = sizeof overflow_msg - 1;
        code = 101;
    }
    ssize_t written = write(2, msg, msg_len);
    (void)written;
    cap_out_drain();             /* then what the program had printed, as at any other stop */
    _exit(code);
}

static void cap_install_altstack(char *at, size_t below) {
    stack_t ss;
    ss.ss_sp = at;
    ss.ss_size = CAP_ALTSTACK;
    ss.ss_flags = 0;
    if (sigaltstack(&ss, NULL) != 0)
        cap_panic("unable to install stack overflow signal stack", "CWE-674", 0);
    cap_worker.guard_below = below;
}

/* The main thread's guard, and the handler all workers share. */
static void cap_install_stack_guard(void) {
    cap_install_altstack(cap_altstack, CAP_MAIN_GUARD);
    struct sigaction sa;
    memset(&sa, 0, sizeof sa);
    sa.sa_sigaction = cap_segv_handler;
    sa.sa_flags = SA_SIGINFO | SA_ONSTACK;
    sigemptyset(&sa.sa_mask);
    if (sigaction(SIGSEGV, &sa, NULL) != 0 || sigaction(SIGBUS, &sa, NULL) != 0)
        cap_panic("unable to install stack overflow signal handler", "CWE-674", 0);
}

static size_t cap_gc_parse_heap_limit(const char *text) {
    /* Accept decimal digits followed by at most one binary suffix; do not
       let strtoull's permissive whitespace/sign handling normalize bad input. */
    if (!text || text[0] < '0' || text[0] > '9')
        cap_panic("invalid CAPSTAN_MAX_HEAP value", "CWE-1284", 0);
    errno = 0;
    char *end = NULL;
    unsigned long long value = strtoull(text, &end, 10);
    if (errno == ERANGE || end == text)
        cap_panic("invalid CAPSTAN_MAX_HEAP value", "CWE-1284", 0);
    unsigned shift = 0;
    if (*end == 'K' || *end == 'k') shift = 10;
    else if (*end == 'M' || *end == 'm') shift = 20;
    else if (*end == 'G' || *end == 'g') shift = 30;
    if (shift) end++;
    if (*end != '\0' || (shift && value > (~0ULL >> shift)))
        cap_panic("invalid CAPSTAN_MAX_HEAP value", "CWE-1284", 0);
    value <<= shift;
    if (value > CAP_MAX_LEN) value = CAP_MAX_LEN;
    return (size_t)value;
}

static size_t cap_gc_effective_heap_limit(size_t configured) {
    /* Zero disables the user-selected lower cap, not the hard object-size ceiling. */
    return configured == 0 || configured > CAP_MAX_LEN
         ? (size_t)CAP_MAX_LEN : configured;
}

static size_t cap_gc_physical_heap_limit(size_t physical_pages, size_t page_size) {
    if (!physical_pages || !page_size) return (size_t)1 << 34;
    if (physical_pages > CAP_MAX_LEN / page_size) return CAP_MAX_LEN;
    size_t physical_bytes = physical_pages * page_size;
    size_t limit = (physical_bytes / 4) * 3 + ((physical_bytes % 4) * 3) / 4;
    return limit ? limit : CAP_MAX_LEN;
}

/* CAPSTAN_GC_VERIFY: the byte every quarantined block holds. Not the address of anything the
   collector manages (every heap address has its top bits clear), so a quarantined block never
   keeps an object alive if it is scanned. */
#define CAP_GC_POISON 0xDB

static int cap_gc_poisoned(const unsigned char *p, size_t n, unsigned char want) {
    for (size_t i = 0; i < n; i++) if (p[i] != want) return 0;
    return 1;
}

/* Every quarantined block still holds what it was left with, or stop: a block was written
   after it was freed. */
static void cap_gc_quarantine_check(CapHeap *h) {
    for (size_t i = 0; i < h->npages; i++) {
        CapPage *pg = h->pages[i];
        if (!pg->quar) continue;
        unsigned char want = pg->atomic == 2 ? 0 : CAP_GC_POISON;
        for (uint32_t j = 0; j < pg->nobj; j++)
            if (pg->quar[j] && !cap_gc_poisoned((unsigned char *)pg->base + (size_t)j * pg->objsize, pg->objsize, want))
                cap_panic("a freed block was written after it was freed (CAPSTAN_GC_VERIFY)", "CWE-416", 0);
    }
    for (size_t i = 0; i < h->nqlarge; i++)
        if (!cap_gc_poisoned((unsigned char *)h->qlarge[i].base, h->qlarge[i].alloc_size, CAP_GC_POISON))
            cap_panic("a freed block was written after it was freed (CAPSTAN_GC_VERIFY)", "CWE-416", 0);
}

static void cap_gc_quarantine_exit(void) {
    if (cap_many_workers) return;    /* stopped by one worker while others still use their heaps */
    for (CapHeap *h = &cap_gc; h; h = h->next) cap_gc_quarantine_check(h);
}

/* Whether this collection checks the quarantine in full (cap_gc_quarantine_check, which reads
   every byte of every quarantined block). Every collection does, except those CAPSTAN_GC_STRESS
   forces: collecting at every allocation and reading the whole quarantine each time would cost
   time quadratic in the bytes the program frees (158 s instead of 2 s for
   tests/accept/fast_hash_unrelated_locals.cap, #1171). A stress-forced collection checks it only
   once the bytes quarantined since the last full check (qbytes - qchecked) are at least the bytes
   that check read (qchecked), so the quarantine doubles between such checks and the total work of
   all of them is at most twice the bytes ever quarantined: linear.

   The guarantee that remains: a write to a quarantined block is detected (stop, CWE-416) before
   the program exits normally, by the check at exit (cap_gc_quarantine_exit), and at the latest by
   the first full check after the write: the next collection that is not forced by
   CAPSTAN_GC_STRESS (one the threshold, the heap limit or a caller starts), or, among the forced
   ones, the next one at which the quarantine has doubled since the last full check. Without
   CAPSTAN_GC_STRESS nothing changes: every collection checks in full, as before. Every block is
   still poisoned when it is quarantined and never reused, so a read after free still reads the
   poison at once, whatever the schedule. */
static int cap_gc_quarantine_due(const CapHeap *h) {
    if (!h->stress_forced) return 1;
    return h->qbytes > h->qchecked && h->qbytes - h->qchecked >= h->qchecked;
}

#if defined(__APPLE__)
/* A return address without its pointer-authentication code: system libraries are arm64e, so a
   library frame can hold a signed one. xpaclri is in the hint space, a no-op on cores without
   pointer authentication. */
static uintptr_t cap_gc_strip_return(uintptr_t a) {
#if defined(__aarch64__)
    register uintptr_t lr __asm__("x30") = a;
    __asm__("hint #7" : "+r"(lr));   /* xpaclri */
    return lr;
#else
    return a;
#endif
}

/* The top of main's frame on the main thread's stack, in [low, top), or 0. Each frame record
   holds the caller's frame pointer and the return address into the caller. Walking the chain,
   the frame accepted is the one whose function is the executable's `main` and whose caller is
   dyld's `start`; its record sits at the top of its frame, as Apple's clang lays frames out on
   arm64 and every compiler does on x86-64. Anything else gives 0, and the collector then scans to
   the thread's stack top: initialization before main (in a constructor), main absent from the
   stack (a tail call, an atexit handler), a broken or unterminated chain, another compiler. */
__attribute__((noinline)) static uintptr_t cap_gc_main_frame_top(uintptr_t low, uintptr_t top) {
#if defined(__clang__) && (defined(__aarch64__) || defined(__x86_64__))
    const void *image = (const void *)_dyld_get_image_header(0);
    if (!image) return 0;
    const uintptr_t w = sizeof(uintptr_t);
    uintptr_t fp = (uintptr_t)__builtin_frame_address(0);
    uintptr_t prev_ret = (uintptr_t)(void *)cap_gc_main_frame_top;   /* in the function whose frame is fp */
    for (unsigned steps = 0; steps < 1u << 20; steps++) {
        if (fp < low || fp > top - 2 * w || (fp & (w - 1))) return 0;
        uintptr_t next = ((const uintptr_t *)fp)[0];
        uintptr_t ret = cap_gc_strip_return(((const uintptr_t *)fp)[1]);
        if (ret == 0) return 0;                       /* the end of the chain, main not met */
        Dl_info here, caller;
        if (dladdr((const void *)prev_ret, &here) && here.dli_fbase == image &&
            here.dli_sname && strcmp(here.dli_sname, "main") == 0) {
            if (dladdr((const void *)ret, &caller) && caller.dli_fbase != image &&
                caller.dli_sname && strcmp(caller.dli_sname, "start") == 0 &&
                caller.dli_fname && strstr(caller.dli_fname, "/dyld"))
                return fp + 2 * w;
            return 0;                                  /* main, called from somewhere else */
        }
        if (next <= fp) return 0;                      /* frames only ever go up the stack */
        prev_ret = ret;
        fp = next;
    }
#else
    (void)low; (void)top;
#endif
    return 0;
}
#endif

/* The top of the stack scan that starts at `from`: main's frame on macOS when `from` is below it,
   else the thread's stack top (after main has returned, atexit handlers run above main's frame).
   In an actor's handler it is where the handler started. */
static char *cap_gc_scan_top(const char *from) {
    if (cap_worker.handler_top) return cap_worker.handler_top;
    if (cap_worker.main_top && (uintptr_t)from < (uintptr_t)cap_worker.main_top) return cap_worker.main_top;
    return cap_worker.stack_top;
}

/* Finds the calling thread's stack and records it in cap_worker. */
static void cap_worker_bounds(void) {
    char *low = NULL;
#if defined(__APPLE__)
    uintptr_t stack_top = (uintptr_t)pthread_get_stackaddr_np(pthread_self());
    size_t stack_size = pthread_get_stacksize_np(pthread_self());
    if (stack_size > stack_top)
        cap_panic("invalid thread stack bounds", "CWE-682", 0);
    uintptr_t stack_low, checked_top;
    if (!cap_gc_stack_bounds(stack_top - stack_size, stack_size, &stack_low, &checked_top))
        cap_panic("invalid thread stack bounds", "CWE-682", 0);
    cap_worker.stack_top = (char *)checked_top;
    low = (char *)stack_low;
    if (pthread_main_np()) {
        uintptr_t main_top = cap_gc_main_frame_top(stack_low, checked_top);
        if (main_top > stack_low && main_top <= checked_top) cap_worker.main_top = (char *)main_top;
    }
#elif defined(__linux__)
    pthread_attr_t attr;
    void *addr = NULL;
    size_t size = 0;
    if (pthread_getattr_np(pthread_self(), &attr) == 0) {
        int stack_result = pthread_attr_getstack(&attr, &addr, &size);
        pthread_attr_destroy(&attr);
#if !defined(__GLIBC__)
        /* musl (the static-pie programs bin/capstan builds, decision 9) reports for the main
           thread only the part of its stack mapped so far, not the RLIMIT_STACK extent the kernel
           lets it grow to as glibc does; the guard would then sit inside the stack's reach, and
           deep recursion would meet it as an invalid access instead of the CWE-674 check. The
           main thread's stack is therefore taken to reach RLIMIT_STACK below its top, as glibc
           reports it. */
        if (stack_result == 0 && (pid_t)syscall(SYS_gettid) == getpid()) {
            struct rlimit rl;
            if (getrlimit(RLIMIT_STACK, &rl) == 0 && rl.rlim_cur != RLIM_INFINITY && rl.rlim_cur > size &&
                rl.rlim_cur <= ((rlim_t)1 << 40) && (uintptr_t)addr + size >= rl.rlim_cur) {
                addr = (void *)((uintptr_t)addr + size - rl.rlim_cur);
                size = rl.rlim_cur;
            }
        }
#endif
        if (stack_result == 0) {
            uintptr_t stack_low, stack_high;
            if (!cap_gc_stack_bounds((uintptr_t)addr, size, &stack_low, &stack_high))
                cap_panic("invalid thread stack bounds", "CWE-682", 0);
            cap_worker.stack_top = (char *)stack_high;
            low = (char *)stack_low;
        }
    }
#endif
    if (!low || !cap_worker.stack_top)
        cap_panic("unable to determine reliable thread stack bounds", "CWE-674", 0);
    cap_worker.stack_low = low;
}

static void cap_gc_init(void) {
    if (cap_gc.inited) return;
    cap_gc.inited = 1;
    cap_gc.min_threshold = cap_gc.threshold = CAP_MIN_THRESHOLD;
    cap_gc.lo = UINTPTR_MAX;
    const char *s = getenv("CAPSTAN_GC_STRESS");
    if (s) {
        if (s[0] < '0' || s[0] > '9')
            cap_panic("invalid CAPSTAN_GC_STRESS value", "CWE-20", 0);
        char *end = NULL;
        errno = 0;
        long value = strtol(s, &end, 10);
        if (end == s || *end != '\0' || errno == ERANGE || value < 0)
            cap_panic("invalid CAPSTAN_GC_STRESS value", "CWE-20", 0);
        cap_gc.stress = value;
    }
    if (getenv("CAPSTAN_GC_STATS")) { cap_gc.stats = 1; atexit(cap_gc_report); }
    cap_gc.gen = 1;
    const char *gen = getenv("CAPSTAN_GC_GEN");
    if (gen) {
        if ((gen[0] != '0' && gen[0] != '1') || gen[1] != '\0')
            cap_panic("invalid CAPSTAN_GC_GEN value (0 or 1)", "CWE-20", 0);
        cap_gc.gen = gen[0] == '1';
    }
    const char *gv = getenv("CAPSTAN_GC_GEN_VERIFY");
    if (gv) {
        if ((gv[0] != '0' && gv[0] != '1') || gv[1] != '\0')
            cap_panic("invalid CAPSTAN_GC_GEN_VERIFY value (0 or 1)", "CWE-20", 0);
        cap_gc.gen_verify = gv[0] == '1';
    }
    const char *qv = getenv("CAPSTAN_GC_VERIFY");
    if (qv) {
        if ((qv[0] != '0' && qv[0] != '1') || qv[1] != '\0')
            cap_panic("invalid CAPSTAN_GC_VERIFY value (0 or 1)", "CWE-20", 0);
        cap_gc.quarantine = qv[0] == '1';
        if (cap_gc.quarantine) atexit(cap_gc_quarantine_exit);
    }
    const char *mh = getenv("CAPSTAN_MAX_HEAP");
    if (mh) {
        cap_gc.max_heap = cap_gc_parse_heap_limit(mh);
    } else {
        long pages = sysconf(_SC_PHYS_PAGES), psize = sysconf(_SC_PAGESIZE);
        cap_gc.max_heap = pages > 0 && psize > 0
                        ? cap_gc_physical_heap_limit((size_t)pages, (size_t)psize)
                        : (size_t)1 << 34;
    }
    /* Never more than 2^48 bytes: every string and collection is then shorter than
       2^48 elements, a bound the compiler's range analysis relies on. */
    cap_gc.max_heap = cap_gc_effective_heap_limit(cap_gc.max_heap);
    cap_worker_bounds();
#ifndef CAP_ASAN
    cap_install_stack_guard();   /* AddressSanitizer installs its own */
#endif
}

/* A worker thread calls cap_worker_start before it runs any Capstan code, and cap_worker_end after.
   Its signal stack is its own, with an inaccessible page below it. */
static void cap_worker_start(void) {
    cap_worker_bounds();
#ifndef CAP_ASAN
    size_t page = (size_t)sysconf(_SC_PAGESIZE);
    char *at = (char *)mmap(NULL, page + CAP_ALTSTACK, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (at == (char *)MAP_FAILED || mprotect(at, page, PROT_NONE) != 0)
        cap_panic("unable to install stack overflow signal stack", "CWE-674", 0);
    cap_worker.altstack = at;
    cap_install_altstack(at + page, CAP_WORKER_GUARD);
#endif
}

static void cap_worker_end(void) {
#ifndef CAP_ASAN
    stack_t off;
    memset(&off, 0, sizeof off);
    off.ss_flags = SS_DISABLE;
    off.ss_size = CAP_ALTSTACK;      /* macOS checks the size even here */
    cap_worker.guard_below = 0;
    if (sigaltstack(&off, NULL) != 0 || munmap(cap_worker.altstack, (size_t)sysconf(_SC_PAGESIZE) + CAP_ALTSTACK) != 0)
        cap_panic("unable to remove a worker's signal stack", "CWE-404", 0);
    cap_worker.altstack = NULL;
#endif
}

/* Starts a thread with a stack of `stack` bytes above a guard area that an overflow cannot step
   over. 0, or the error pthread_create gave. */
static int cap_worker_create(pthread_t *t, size_t stack, void *(*run)(void *), void *arg) {
    pthread_attr_t attr;
    int rc = pthread_attr_init(&attr);
    if (rc != 0) return rc;
    rc = pthread_attr_setguardsize(&attr, CAP_WORKER_GUARD);
    if (rc == 0) rc = pthread_attr_setstacksize(&attr, stack);
    if (rc == 0) rc = pthread_create(t, &attr, run, arg);
    pthread_attr_destroy(&attr);
    return rc;
}

/* Generated code calls this instead of cap_gc_init: its stores carry write barriers, so
   minor collections are allowed. C generated by a compiler without barriers calls
   cap_gc_init and gets full collections only, whatever CAPSTAN_GC_GEN says. */
static void cap_gc_init_barriered(void) {
    cap_gc_init();
    cap_gc.barriered = 1;
}

/* ---- page table ------------------------------------------------------ */

static size_t cap_gc_slot(uintptr_t pageno, size_t cap) {
    return (size_t)((pageno * 11400714819323198485ULL) >> 7) & (cap - 1);
}

static void cap_gc_ptab_insert(CapHeap *h, CapPage *pg) {
    if (!pg || !pg->base)
        cap_panic("invalid page-table insertion record", "CWE-476", 0);
    if (h->ptab_cap && !h->ptab)
        cap_panic("page-table storage is missing", "CWE-476", 0);
    if ((!h->ptab_cap && h->npages) ||
        (h->ptab_cap && h->npages > h->ptab_cap / 2))
        cap_panic("page-table page-count invariant violated", "CWE-682", 0);
    if (h->ptab_cap &&
        (h->ptab_cap & (h->ptab_cap - 1)) != 0)
        cap_panic("page-table capacity is not a power of two", "CWE-682", 0);
    if (!h->ptab_cap || h->npages >= h->ptab_cap / 2) {
        size_t required = h->ptab_cap
                        ? cap_gc_checked_mul(h->ptab_cap, 2) : 64;
        size_t minimum = cap_gc_checked_add(h->npages, 1);
        if (required < minimum) required = minimum;
        size_t nc = cap_gc_next_capacity(h->ptab_cap, required,
                                         64, sizeof(CapPage *));
        CapPage **nt = (CapPage **)cap_gc_meta_array(nc, sizeof(CapPage *));
        for (size_t i = 0; i < h->ptab_cap; i++) {
            CapPage *p = h->ptab[i];
            if (!p) continue;
            if (!p->base)
                cap_panic("page-table contains a page without a base", "CWE-682", 0);
            uintptr_t page_no = (uintptr_t)p->base >> CAP_PAGE_SHIFT;
            size_t s = cap_gc_slot(page_no, nc);
            size_t probes = 0;
            while (nt[s] && probes < nc) {
                if (!nt[s]->base ||
                    ((uintptr_t)nt[s]->base >> CAP_PAGE_SHIFT) == page_no)
                    cap_panic("page-table contains a duplicate or invalid page", "CWE-682", 0);
                s = (s + 1) & (nc - 1);
                probes++;
            }
            if (probes == nc)
                cap_panic("page-table rehash found no empty slot", "CWE-400", 0);
            nt[s] = p;
        }
        free(h->ptab);
        h->ptab = nt;
        h->ptab_cap = nc;
    }
    uintptr_t page_no = (uintptr_t)pg->base >> CAP_PAGE_SHIFT;
    size_t s = cap_gc_slot(page_no, h->ptab_cap);
    for (size_t probes = 0; probes < h->ptab_cap; probes++) {
        CapPage *existing = h->ptab[s];
        if (!existing) {
            h->ptab[s] = pg;
            return;
        }
        if (!existing->base ||
            ((uintptr_t)existing->base >> CAP_PAGE_SHIFT) == page_no)
            cap_panic("duplicate or invalid page-table entry", "CWE-682", 0);
        s = (s + 1) & (h->ptab_cap - 1);
    }
    cap_panic("page table has no insertion slot", "CWE-400", 0);
}

static CapPage *cap_gc_page_of(CapHeap *h, uintptr_t addr) {
    if (!h->ptab_cap) return NULL;
    if (!h->ptab)
        cap_panic("page-table storage is missing", "CWE-476", 0);
    uintptr_t pageno = addr >> CAP_PAGE_SHIFT;
    if ((h->ptab_cap & (h->ptab_cap - 1)) != 0)
        cap_panic("page-table capacity is not a power of two", "CWE-682", 0);
    size_t s = cap_gc_slot(pageno, h->ptab_cap);
    for (size_t probes = 0; probes < h->ptab_cap; probes++) {
        CapPage *pg = h->ptab[s];
        if (!pg) return NULL;
        if (!pg->base)
            cap_panic("page-table entry has no base", "CWE-682", 0);
        if (((uintptr_t)pg->base >> CAP_PAGE_SHIFT) == pageno) return pg;
        s = (s + 1) & (h->ptab_cap - 1);
    }
    cap_panic("page table has no empty slot", "CWE-400", 0);
}

static void cap_gc_range(CapHeap *h, uintptr_t a, uintptr_t b) {
    if (a < h->lo) h->lo = a;
    if (b > h->hi) h->hi = b;
}

/* Move an empty page to the spare list, from which any size class can take it.
   With `release`, it is also released (cap_gc_release: given back to the operating
   system on Linux, made reclaimable on macOS) and no longer counted in the heap. Either
   way the address range stays reserved and the page stays in the page table
   with nothing allocated, so a stale pointer into it still maps to nothing. */
/* Update accounting only after the OS confirms the page-release advice.
   Keeping this separate makes failed advice and repeated release deterministic to test. */
static void cap_gc_account_release(CapHeap *h, CapPage *pg, int advice_succeeded) {
    if (pg->released || !advice_succeeded) return;
    if (!cap_gc_uncharge(h, CAP_PAGE_SIZE))
        cap_panic("page release would underflow heap accounting", "CWE-682", 0);
    pg->released = 1;
    h->released_total = cap_gc_saturating_add(h->released_total, 1);
}

static void cap_gc_release(CapHeap *h, CapPage *pg) {
    if (pg->released) return;
    int advised = 0;
    /* What success means differs. Linux MADV_DONTNEED drops the page at once: its
       memory goes back and the page reads as zeros when next touched. macOS MADV_FREE
       only accepts the advice: the page stays resident, with its old contents, until
       the system reclaims it under memory pressure (without pressure the resident size
       does not fall), so there the memory is reclaimable rather than returned. On both,
       a released page is no longer counted in h->heap, which is what
       CAPSTAN_MAX_HEAP limits, and is charged again when reused, so the counted heap
       still holds the limit. Its old contents are no program data: the sweep cleared
       (or, for secrets, wiped) every slot, and only free-list links remain. */
#if defined(__APPLE__)
    advised = madvise(pg->base, CAP_PAGE_SIZE, MADV_FREE) == 0;
#elif defined(MADV_DONTNEED)
    advised = madvise(pg->base, CAP_PAGE_SIZE, MADV_DONTNEED) == 0;
#endif
    /* Unsupported advice and OS errors leave the mapping counted and retryable. */
    cap_gc_account_release(h, pg, advised);
}

static void cap_gc_spare_page(CapHeap *h, CapPage *pg, int release) {
    pg->spare = 1;
    if (release) cap_gc_release(h, pg);
    if (h->nspare > h->capspare ||
        (h->capspare > 0 && !h->spare))
        cap_panic("spare-page metadata invariant violated", "CWE-682", 0);
    if (h->nspare == h->capspare) {
        size_t nc = cap_gc_next_capacity(h->capspare,
                                         cap_gc_checked_add(h->nspare, 1),
                                         16, sizeof(CapPage *));
        CapPage **ns = (CapPage **)cap_gc_meta_array(nc, sizeof(CapPage *));
        if (h->nspare) memcpy(ns, h->spare, sizeof(CapPage *) * h->nspare);
        free(h->spare);
        h->spare = ns;
        h->capspare = nc;
    }
    h->spare[h->nspare++] = pg;
}

/* Set up a page's metadata for size class `cls` and thread its slots onto the free list. */
static void cap_gc_format_page(CapHeap *h, CapPage *pg, int atomic, int cls) {
    uint32_t nobj = (uint32_t)(CAP_PAGE_SIZE / cap_class_size[cls]);
    if (pg->alloc && pg->nobj != nobj) {
        free(pg->alloc);
        free(pg->mark);
        free(pg->dirty);
        pg->alloc = NULL;
    }
    if (!pg->alloc) {
        pg->alloc = (uint8_t *)cap_gc_meta(nobj);
        pg->mark = (uint8_t *)cap_gc_meta(nobj);
        pg->dirty = (uint8_t *)cap_gc_meta(nobj);
    } else {
        memset(pg->alloc, 0, nobj);
        memset(pg->mark, 0, nobj);
        memset(pg->dirty, 0, nobj);
    }
    pg->any_dirty = 0;
    if (pg->quar) { free(pg->quar); pg->quar = NULL; }
    if (h->quarantine) pg->quar = (uint8_t *)cap_gc_meta(nobj);
    if (pg->free_slots && (atomic != 2 || pg->free_cap != nobj)) {
        free(pg->free_slots);
        pg->free_slots = NULL;
        pg->free_cap = pg->free_count = 0;
    }
    if (atomic == 2 && !pg->free_slots) {
        pg->free_slots = (uint32_t *)cap_gc_meta_array(nobj, sizeof(uint32_t));
        pg->free_cap = nobj;
    }
    pg->objsize = cap_class_size[cls];
    pg->inverse = cap_gc_inverse(cap_class_size[cls]);
    pg->nobj = nobj;
    pg->atomic = atomic;
    if (atomic == 2) cap_gc_wipe(pg->base, CAP_PAGE_SIZE);
    pg->spare = 0;
    pg->released = 0;
    pg->free_count = 0;
    for (uint32_t i = pg->nobj; i-- > 0;) {
        if (atomic == 2) {
            pg->free_slots[pg->free_count++] = i;
        } else {
            void **slot = (void **)(pg->base + (size_t)i * pg->objsize);
            *slot = h->freelist[atomic][cls];
            h->freelist[atomic][cls] = slot;
        }
    }
}

/* The pages of closed heaps, cleared and given back to the operating system as far as it takes
   them. Any heap may take one. As with spares, their addresses are never given up. */
static struct { CapPage *first; size_t n; } cap_pages;

static CapPage *cap_pages_take(void) {
    cap_heaps_lock();
    CapPage *pg = cap_pages.first;
    if (pg) { cap_pages.first = pg->next; cap_pages.n--; }
    cap_heaps_unlock();
    if (pg) pg->next = NULL;
    return pg;
}

static void cap_pages_give(CapPage *pg) {
    pg->owner = NULL;
    cap_heaps_lock();
    pg->next = cap_pages.first;
    cap_pages.first = pg;
    cap_pages.n++;
    cap_heaps_unlock();
}

/* What the next page costs: nothing if it is a spare one that is still in memory, and so still counted. */
static size_t cap_gc_page_charge(CapHeap *h) {
    if (h->nspare > h->capspare ||
        (h->nspare > 0 && !h->spare))
        cap_panic("spare-page storage invariant violated", "CWE-682", 0);
    return h->nspare && !h->spare[h->nspare - 1]->released ? 0 : (size_t)CAP_PAGE_SIZE;
}

/* A page for one size class. Its cost is charged already. */
static void cap_gc_new_page(CapHeap *h, int atomic, int cls) {
    (void)cap_gc_page_charge(h);
    if (h->nspare) {
        CapPage *pg = h->spare[--h->nspare];
        if (pg->released) h->reused_total = cap_gc_saturating_add(h->reused_total, 1);
        cap_gc_format_page(h, pg, atomic, cls);
        return;
    }
    CapPage *pg = cap_pages_take();
    if (!pg) {
        void *mem = NULL;
        if (posix_memalign(&mem, CAP_PAGE_SIZE, CAP_PAGE_SIZE) != 0) cap_gc_oom();
        pg = (CapPage *)cap_gc_meta(sizeof(CapPage));
        pg->base = (char *)mem;
    }
    pg->owner = h;
    cap_gc_format_page(h, pg, atomic, cls);
    if (h->npages > h->cappages ||
        (h->cappages > 0 && !h->pages))
        cap_panic("page metadata invariant violated", "CWE-682", 0);
    if (h->npages == h->cappages) {
        size_t nc = cap_gc_next_capacity(h->cappages,
                                         cap_gc_checked_add(h->npages, 1),
                                         16, sizeof(CapPage *));
        CapPage **np = (CapPage **)cap_gc_meta_array(nc, sizeof(CapPage *));
        if (h->npages) memcpy(np, h->pages, sizeof(CapPage *) * h->npages);
        free(h->pages);
        h->pages = np;
        h->cappages = nc;
    }
    cap_gc_ptab_insert(h, pg);
    h->pages[h->npages++] = pg;
    cap_gc_range(h, (uintptr_t)pg->base, (uintptr_t)pg->base + CAP_PAGE_SIZE);
}

static CapPage *cap_gc_find_secret_page(CapHeap *h, int cls) {
    for (size_t i = 0; i < h->npages; i++) {
        CapPage *pg = h->pages[i];
        if (!pg->spare && pg->atomic == 2 &&
            pg->objsize == cap_class_size[cls]) {
            if (!pg->free_slots || pg->free_cap != pg->nobj ||
                pg->free_count > pg->free_cap)
                cap_panic("secret-page free-slot metadata invariant failed", "CWE-682", 0);
            if (pg->free_count) return pg;
        }
    }
    return NULL;
}

static int cap_gc_has_free(CapHeap *h, int atomic, int cls) {
    return atomic == 2 ? cap_gc_find_secret_page(h, cls) != NULL
                       : h->freelist[atomic][cls] != NULL;
}

/* ---- the write barrier ------------------------------------------------------
 * The barrier rule (GENERATIONAL-GC.md §2): after every store into a scanned heap
 * object, and before anything that can allocate, the object (or any address inside
 * it) is passed to cap_gc_wb. A collection starts only inside an allocation, so
 * every store since the last collection is in the log or on a card when the next
 * one starts. The fast path is one comparison when the store repeats the object
 * logged last; the filter is cleared whenever the log is emptied, or a store into
 * that object after a collection would be dropped.
 *
 * Moving the log onto the cards looks each address up as marking does. An address
 * in an old (marked) object of a scanned page, or of a scanned large object, sets
 * that object's card; any other address (a young object, a pointer-free object,
 * memory that is not the heap) needs no card and is dropped. */

/* The large objects are kept in runs, each in address order and, from the first to the last, each
   at least twice as long as the next, so there are at most log2 n of them: adding one costs O(log n) on average and finding one O(log^2 n), however
   many small messages arrive between two collections (one sorted array would cost O(n) for each,
   CWE-407). A collection starts by sorting them into one run. */

/* The large object containing v, or NULL. */
static CapLarge *cap_gc_large_of(CapHeap *h, uintptr_t v) {
    for (int r = h->nrun; r >= 0; r--) {
        size_t lo = r ? h->run[r - 1] : 0, hi = r < h->nrun ? h->run[r] : h->nlarge;
        while (lo < hi) {
            size_t mid = lo + (hi - lo) / 2;
            CapLarge *l = &h->large[mid];
            if (v < (uintptr_t)l->base) hi = mid;
            else if (v >= (uintptr_t)l->base + l->size) lo = mid + 1;
            else return l;
        }
    }
    return NULL;
}

/* Makes room for `more` large objects after the last. */
static void cap_gc_large_room(CapHeap *h, size_t more) {
    if (h->nlarge > h->caplarge || (h->caplarge > 0 && !h->large))
        cap_panic("large-object metadata invariant violated", "CWE-682", 0);
    size_t all = cap_gc_checked_add(h->nlarge, more);
    if (all <= h->caplarge) return;
    size_t nc = cap_gc_next_capacity(h->caplarge, all, 64, sizeof(CapLarge));
    CapLarge *nl = (CapLarge *)cap_gc_meta_array(nc, sizeof(CapLarge));
    if (h->nlarge) memcpy(nl, h->large, sizeof(CapLarge) * h->nlarge);
    free(h->large);
    h->large = nl;
    h->caplarge = nc;
}

/* The last n large objects were just added, in address order: they join the last run or start one,
   and a run more than half as long as the one before it is merged with it. */
static void cap_gc_large_added(CapHeap *h, size_t n) {
    size_t at = h->nlarge - n;
    if (!n || !at) return;
    if ((uintptr_t)h->large[at - 1].base > (uintptr_t)h->large[at].base) {
        if (h->nrun >= 64) cap_panic("large-object runs out of order", "CWE-682", 0);
        h->run[h->nrun++] = at;
    }
    while (h->nrun) {
        size_t mid = h->run[h->nrun - 1], low = h->nrun > 1 ? h->run[h->nrun - 2] : 0;
        size_t later = h->nlarge - mid, earlier = mid - low;
        if (later <= earlier / 2) return;
        /* From the back, with the later run set aside. */
        CapLarge few[8], *aside = later <= 8 ? few : (CapLarge *)cap_gc_meta_array(later, sizeof(CapLarge));
        memcpy(aside, h->large + mid, later * sizeof(CapLarge));
        size_t to = h->nlarge;
        while (later) {
            if (earlier && (uintptr_t)h->large[low + earlier - 1].base > (uintptr_t)aside[later - 1].base)
                { h->large[--to] = h->large[low + earlier - 1]; earlier--; }
            else h->large[--to] = aside[--later];
        }
        if (aside != few) free(aside);
        h->nrun--;
    }
}

static void cap_gc_card(CapHeap *h, uintptr_t v) {
    if (v < h->lo || v >= h->hi) return;
    CapPage *pg = cap_gc_page_of(h, v);
    if (pg) {
        if (pg->spare || pg->atomic) return;
        uint32_t idx = (uint32_t)(((uint64_t)(uint32_t)(v - (uintptr_t)pg->base) * pg->inverse) >> 32);
        if (idx >= pg->nobj || !pg->dirty)
            cap_panic("write-barrier card outside its page", "CWE-787", 0);
        if (pg->alloc[idx] && pg->mark[idx]) { pg->dirty[idx] = 1; pg->any_dirty = 1; }
        return;
    }
    CapLarge *l = cap_gc_large_of(h, v);
    if (l && !l->atomic && l->mark) l->dirty = 1;
}

/* Move the store log onto the cards and empty it. With generational collection off,
   every collection is full and needs no cards: the log is only emptied. */
__attribute__((noinline)) static void cap_gc_wb_flush(CapHeap *h) {
    size_t n = h->wb_n > CAP_WB_LOG ? CAP_WB_LOG : h->wb_n;
    if (h->gen)
        for (size_t i = 0; i < n; i++) cap_gc_card(h, h->wb_log[i]);
    h->wb_n = 0;
    h->wb_last = NULL;
}

static inline void cap_gc_wb_heap(CapHeap *h, const void *p) {
    if (p == h->wb_last) return;
    if (h->wb_n >= CAP_WB_LOG) cap_gc_wb_flush(h);
    h->wb_log[h->wb_n++] = (uintptr_t)p;
    h->wb_last = p;
}

/* The barrier for the current heap. */
static inline void cap_gc_wb(const void *p) { cap_gc_wb_heap(cap_heap, p); }

/* ---- marking ------------------------------------------------------------ */

/* Grow the mark stack so that two more words fit. */
__attribute__((noinline)) static void cap_gc_push_grow(CapHeap *h) {
    if (h->msp > h->mcap ||
        (h->mcap > 0 && !h->mstack))
        cap_panic("mark-stack metadata invariant violated", "CWE-682", 0);
    size_t nc = cap_gc_next_capacity(h->mcap,
                                     cap_gc_checked_add(h->msp, 2),
                                     1024, sizeof(void *));
    void **ns = (void **)cap_gc_meta_array(nc, sizeof(void *));
    if (h->msp) memcpy(ns, h->mstack, sizeof(void *) * h->msp);
    free(h->mstack);
    h->mstack = ns;
    h->mcap = nc;
}

static inline void cap_gc_push(CapHeap *h, void *p, size_t n) {
    /* One comparison covers the invariant too: a stack pointer above the capacity, or
       no room for two words, goes to cap_gc_push_grow, which checks and grows. */
    if (h->msp > h->mcap || h->mcap - h->msp < 2 || !h->mstack)
        cap_gc_push_grow(h);
    h->mstack[h->msp++] = p;
    h->mstack[h->msp++] = (void *)n;
}

/* The page table's invariants, which cap_gc_page_of checks at every call. Marking looks
   up a page for every word that could be a pointer, so it checks them once, before it
   starts (cap_gc_collect): nothing changes the table during a collection. The lookup
   marking uses (cap_gc_page_marking) compares an entry's base with the address's page
   and steps over any other entry, so a table it would misread must be stopped here: an
   object in a page it cannot find is not marked, and the sweep, which walks the page
   list, frees it. One pass over the table and one over the page list a collection:
   every entry has a base, as cap_gc_page_of requires of each entry it probes, and the
   base is the start of a page; the table holds as many entries as there are pages; and
   every page in the list is found in the table by its base, so each is within reach of
   a probe from its own slot and the table and the list name the same pages. */
static void cap_gc_ptab_check(CapHeap *h) {
    if (!h->ptab_cap) {
        if (h->npages)
            cap_panic("page-table page-count invariant violated", "CWE-682", 0);
        return;
    }
    if (!h->ptab)
        cap_panic("page-table storage is missing", "CWE-476", 0);
    if ((h->ptab_cap & (h->ptab_cap - 1)) != 0)
        cap_panic("page-table capacity is not a power of two", "CWE-682", 0);
    if (h->npages > h->ptab_cap / 2)
        cap_panic("page-table page-count invariant violated", "CWE-682", 0);
    size_t entries = 0;
    for (size_t i = 0; i < h->ptab_cap; i++) {
        CapPage *pg = h->ptab[i];
        if (!pg) continue;
        if (!pg->base)
            cap_panic("page-table entry has no base", "CWE-682", 0);
        if (((uintptr_t)pg->base & (CAP_PAGE_SIZE - 1)) != 0)
            cap_panic("page-table entry's base is not the start of a page", "CWE-682", 0);
        entries++;
    }
    if (entries != h->npages)
        cap_panic("page table and page list differ in size", "CWE-682", 0);
    if (h->npages && !h->pages)
        cap_panic("page-list storage is missing", "CWE-476", 0);
    for (size_t i = 0; i < h->npages; i++) {
        CapPage *pg = h->pages[i];
        if (!pg || !pg->base || cap_gc_page_of(h, (uintptr_t)pg->base) != pg)
            cap_panic("page table does not hold a page of the page list", "CWE-682", 0);
        if (pg->owner != h)
            cap_panic("a heap holds a page of another heap", "CWE-682", 0);
    }
}

/* cap_gc_page_of for marking, after cap_gc_ptab_check: every entry's base is the start of
   its page and every page is within reach of a probe from its slot, so an entry whose base
   is not the address's page is another page. The probe count is still bounded. */
static inline CapPage *cap_gc_page_marking(CapHeap *h, uintptr_t addr) {
    size_t cap = h->ptab_cap;
    if (!cap) return NULL;
    CapPage **table = h->ptab;
    char *base = (char *)(addr & ~(CAP_PAGE_SIZE - 1));
    size_t s = cap_gc_slot(addr >> CAP_PAGE_SHIFT, cap);
    for (size_t probes = 0; probes < cap; probes++) {
        CapPage *pg = table[s];
        if (!pg) return NULL;
        if (pg->base == base) return pg;
        s = (s + 1) & (cap - 1);
    }
    cap_panic("page table has no empty slot", "CWE-400", 0);
}

static inline void cap_gc_consider(CapHeap *h, uintptr_t v) {
    if (v < h->lo || v >= h->hi) return;
    CapPage *pg = cap_gc_page_marking(h, v);
    if (pg) {
        uint32_t idx = (uint32_t)(((uint64_t)(uint32_t)(v - (uintptr_t)pg->base) * pg->inverse) >> 32);
        if (idx >= pg->nobj || !pg->alloc[idx] || pg->mark[idx]) return;
        pg->mark[idx] = 1;
        if (!pg->atomic) cap_gc_push(h, pg->base + (size_t)idx * pg->objsize, pg->objsize);
        return;
    }
    size_t lo = 0, hi = h->nlarge;
    while (lo < hi) {
        size_t mid = (lo + hi) / 2;
        CapLarge *l = &h->large[mid];
        if (v < (uintptr_t)l->base) hi = mid;
        else if (v >= (uintptr_t)l->base + l->size) lo = mid + 1;
        else {
            if (!l->mark) {
                l->mark = 1;
                if (!l->atomic) cap_gc_push(h, l->base, l->size);
            }
            return;
        }
    }
}

CAP_NO_SANITIZE static void cap_gc_scan(CapHeap *h, char *a, char *b) {
    uintptr_t p = ((uintptr_t)a + sizeof(void *) - 1) & ~(uintptr_t)(sizeof(void *) - 1);
    /* The heap's address range does not change during a collection: most words are
       integers or null and fall outside it. */
    uintptr_t lo = h->lo, hi = h->hi;
    for (; p + sizeof(void *) <= (uintptr_t)b; p += sizeof(void *)) {
        uintptr_t v = *(uintptr_t *)p;
#ifdef CAP_GC_TESTING
        if (cap_gc_test_watch && !cap_gc_test_watch_hit && v >= cap_gc_test_watch && v < cap_gc_test_watch_end)
            cap_gc_test_watch_hit = p;
#endif
        if (v >= lo && v < hi) cap_gc_consider(h, v);
    }
}

static void cap_gc_drain(CapHeap *h) {
    while (h->msp) {
        size_t n = (size_t)h->mstack[--h->msp];
        char *p = (char *)h->mstack[--h->msp];
        cap_gc_scan(h, p, p + n);
    }
}

CAP_NO_SANITIZE static void cap_gc_scan_stack(CapHeap *h) {
    volatile char here = 0;
    cap_gc_scan(h, (char *)&here, cap_gc_scan_top((const char *)&here));
}

static int cap_gc_large_cmp(const void *a, const void *b) {
    uintptr_t x = (uintptr_t)((const CapLarge *)a)->base, y = (uintptr_t)((const CapLarge *)b)->base;
    return x < y ? -1 : x > y;
}

/* Clear every card (after a collection: no young objects remain, so none is needed). */
static void cap_gc_clear_cards(CapHeap *h) {
    for (size_t i = 0; i < h->npages; i++) {
        CapPage *pg = h->pages[i];
        if (pg->any_dirty) { memset(pg->dirty, 0, pg->nobj); pg->any_dirty = 0; }
    }
    for (size_t i = 0; i < h->nlarge; i++) h->large[i].dirty = 0;
}

/* A full collection starts from no marks. */
static void cap_gc_clear_marks(CapHeap *h) {
    for (size_t i = 0; i < h->npages; i++) {
        CapPage *pg = h->pages[i];
        if (!pg->spare) memset(pg->mark, 0, pg->nobj);
    }
    for (size_t i = 0; i < h->nlarge; i++) h->large[i].mark = 0;
}

/* Minor collection roots beyond the program's: every remembered (dirty, old) object of
   a scanned page or a scanned large object is scanned whole. */
static void cap_gc_push_remembered(CapHeap *h) {
    for (size_t i = 0; i < h->npages; i++) {
        CapPage *pg = h->pages[i];
        if (!pg->any_dirty || pg->spare || pg->atomic) continue;
        for (uint32_t j = 0; j < pg->nobj; j++)
            if (pg->dirty[j] && pg->alloc[j] && pg->mark[j])
                cap_gc_push(h, pg->base + (size_t)j * pg->objsize, pg->objsize);
    }
    for (size_t i = 0; i < h->nlarge; i++) {
        CapLarge *l = &h->large[i];
        if (l->dirty && l->mark && !l->atomic) cap_gc_push(h, l->base, l->size);
    }
}

/* CAPSTAN_GC_GEN_VERIFY, between the two marks: keep the minor's marks in the cards
   (which the minor no longer needs), then clear the marks for the full mark. */
static void cap_gc_verify_save(CapHeap *h) {
    for (size_t i = 0; i < h->npages; i++) {
        CapPage *pg = h->pages[i];
        if (pg->spare) continue;
        memcpy(pg->dirty, pg->mark, pg->nobj);
        pg->any_dirty = 1;
        memset(pg->mark, 0, pg->nobj);
    }
    for (size_t i = 0; i < h->nlarge; i++) { h->large[i].dirty = h->large[i].mark; h->large[i].mark = 0; }
}

/* After the full mark: anything allocated that it reached and the minor did not would
   have been freed while reachable. Otherwise the minor's marks are put back. */
static void cap_gc_verify_check(CapHeap *h) {
    for (size_t i = 0; i < h->npages; i++) {
        CapPage *pg = h->pages[i];
        if (pg->spare) continue;
        for (uint32_t j = 0; j < pg->nobj; j++)
            if (pg->alloc[j] && pg->mark[j] && !pg->dirty[j])
                cap_panic("generational collector would free a reachable object (CAPSTAN_GC_GEN_VERIFY)", "CWE-416", 0);
        memcpy(pg->mark, pg->dirty, pg->nobj);
    }
    for (size_t i = 0; i < h->nlarge; i++) {
        CapLarge *l = &h->large[i];
        if (l->mark && !l->dirty)
            cap_panic("generational collector would free a reachable object (CAPSTAN_GC_GEN_VERIFY)", "CWE-416", 0);
        l->mark = l->dirty;
    }
}

/* CAPSTAN_GC_GEN_VERIFY, before a minor marks: invariant (I) itself. Every old scanned
   object that is not remembered must hold no word that is the address of an allocated
   young object; one that does was stored into without a barrier. Conservative like the
   marking (GENERATIONAL-GC.md §4): a stale word that aliases a reused young slot is
   reported too, and is investigated, not filtered. */
static int cap_gc_young_at(CapHeap *h, uintptr_t v) {
    if (v < h->lo || v >= h->hi) return 0;
    CapPage *pg = cap_gc_page_marking(h, v);
    if (pg) {
        if (pg->spare) return 0;
        uint32_t idx = (uint32_t)(((uint64_t)(uint32_t)(v - (uintptr_t)pg->base) * pg->inverse) >> 32);
        return idx < pg->nobj && pg->alloc[idx] && !pg->mark[idx];
    }
    CapLarge *l = cap_gc_large_of(h, v);
    return l && !l->mark;
}

CAP_NO_SANITIZE static void cap_gc_verify_remembered(CapHeap *h, char *a, char *b) {
    for (uintptr_t p = (uintptr_t)a; p + sizeof(void *) <= (uintptr_t)b; p += sizeof(void *))
        if (cap_gc_young_at(h, *(uintptr_t *)p))
            cap_panic("write barrier missed: an old object refers to a young one (CAPSTAN_GC_GEN_VERIFY)", "CWE-416", 0);
}

static void cap_gc_verify_invariant(CapHeap *h) {
    for (size_t i = 0; i < h->npages; i++) {
        CapPage *pg = h->pages[i];
        if (pg->spare || pg->atomic) continue;
        for (uint32_t j = 0; j < pg->nobj; j++)
            if (pg->alloc[j] && pg->mark[j] && !pg->dirty[j]) {
                char *o = pg->base + (size_t)j * pg->objsize;
                cap_gc_verify_remembered(h, o, o + pg->objsize);
            }
    }
    for (size_t i = 0; i < h->nlarge; i++) {
        CapLarge *l = &h->large[i];
        if (l->mark && !l->atomic && !l->dirty) cap_gc_verify_remembered(h, l->base, l->base + l->size);
    }
}

/* Mark from the program's roots: registered globals, the spilled registers, the stack. */
CAP_NO_SANITIZE static void cap_gc_mark_roots(CapHeap *h, char *regs, size_t nregs) {
    for (size_t i = 0; i < h->nroots; i++) {
        cap_gc_consider(h, (uintptr_t)*h->roots[i]);
        cap_gc_drain(h);
    }
    if (h->at_rest) return;     /* no handler of this heap's actor is running */
    if (cap_worker.entry_low) {
        /* In an allocation predicted to collect: from cap_worker.entry_low up is the program's
           stack, with its callee-saved registers spilled in cap_gc_alloc_collecting's frame. */
        if ((uintptr_t)cap_worker.entry_low < (uintptr_t)cap_worker.stack_low ||
            (uintptr_t)cap_worker.entry_low >= (uintptr_t)cap_worker.stack_top)
            cap_panic("allocator entry frame outside the thread stack", "CWE-682", 0);
#ifdef CAP_GC_TESTING
        cap_gc_test_scan_base = cap_worker.entry_low;
#endif
        cap_gc_scan(h, cap_worker.entry_low, cap_gc_scan_top(cap_worker.entry_low));
    } else {
#ifdef CAP_GC_TESTING
        cap_gc_test_scan_base = NULL;
#endif
        cap_gc_scan(h, regs, regs + nregs);
        cap_gc_scan_stack(h);
    }
    cap_gc_drain(h);
}

/* CAPSTAN_GC_GEN_VERIFY and CAPSTAN_GC_VERIFY, after marking: no root and no reachable object of h
   holds an address inside another heap. The owner of that heap collects it without looking here,
   so such a reference could outlive its object. Conservative like the marking: a number that
   happens to be such an address is reported too. */
static void cap_gc_verify_word(CapHeap *h, uintptr_t v) {
    for (CapHeap *o = &cap_gc; o; o = o->next)
        if (o != h && v >= o->lo && v < o->hi && (cap_gc_page_of(o, v) || cap_gc_large_of(o, v)))
            cap_panic("an object refers into the heap of another actor", "CWE-416", 0);
}

CAP_NO_SANITIZE static void cap_gc_verify_words(CapHeap *h, char *a, char *b) {
    for (uintptr_t p = (uintptr_t)a; p + sizeof(void *) <= (uintptr_t)b; p += sizeof(void *))
        cap_gc_verify_word(h, *(uintptr_t *)p);
}

static void cap_gc_verify_isolated(CapHeap *h) {
    if (cap_many_workers || !cap_gc.next) return;   /* or the only heap */
    for (size_t i = 0; i < h->nroots; i++) cap_gc_verify_word(h, (uintptr_t)*h->roots[i]);
    for (size_t i = 0; i < h->npages; i++) {
        CapPage *pg = h->pages[i];
        if (pg->spare || pg->atomic) continue;
        for (uint32_t j = 0; j < pg->nobj; j++)
            if (pg->alloc[j] && pg->mark[j]) {
                char *o = pg->base + (size_t)j * pg->objsize;
                cap_gc_verify_words(h, o, o + pg->objsize);
            }
    }
    for (size_t i = 0; i < h->nlarge; i++) {
        CapLarge *l = &h->large[i];
        if (l->mark && !l->atomic) cap_gc_verify_words(h, l->base, l->base + l->size);
    }
}

/* The heap a full-only collector lets the program reach before it collects again, with
   L the live size at the last full collection: L + max(L, CAP_MIN_THRESHOLD). The
   generational policy keeps within it (GENERATIONAL-GC.md §3). */
static size_t cap_gc_basis(CapHeap *h) {
    return h->live_at_full > h->min_threshold ? h->live_at_full : h->min_threshold;
}
static size_t cap_gc_budget(CapHeap *h) {
    return cap_gc_saturating_add(h->live_at_full, cap_gc_basis(h));
}

/* A collection started by an allocation of n bytes is full when what a minor would keep
   (at least the old generation, h->live, garbage included) together with those n bytes
   would pass the budget: the heap peaks just after such a collection, and only a full
   one can bring it down to what a full-only collector would hold there. */
static int cap_gc_full_for(CapHeap *h, size_t n) {
    return cap_gc_saturating_add(h->live, n) > cap_gc_budget(h);
}

/* A collection. request_full asks for a full one (the heap limit is near, or a caller
   wants everything unreachable freed); otherwise the policy of GENERATIONAL-GC.md §3
   decides. */
CAP_NO_SANITIZE static void cap_gc_collect_kind(CapHeap *h, int request_full) {
    jmp_buf regs;                       /* spill callee-saved registers onto the stack */
    __builtin_unwind_init();
    memset(&regs, 0, sizeof regs);      /* setjmp leaves part of it unwritten (cap_gc_alloc_collecting) */
    setjmp(regs);
#ifdef CAP_GC_TESTING
    volatile uintptr_t test_collector_word = cap_gc_test_collector_word_hook ? cap_gc_test_collector_word_hook() : 0;
    cap_gc_test_collector_word_at = (uintptr_t)&test_collector_word;
#endif
    h->collections = cap_gc_saturating_add(h->collections, 1);
    if (h->nlarge) qsort(h->large, h->nlarge, sizeof(CapLarge), cap_gc_large_cmp);
    h->nrun = 0;                        /* one run: marking searches it as such */
    cap_gc_ptab_check(h);
    /* The first collection is full: it sets the old generation's size the policy uses. */
    /* Under a heap limit every collection is full once more than an eighth of it is in use:
       old garbage and the fragmentation it leaves must never make a program that fits with
       full collections stop with the limit exceeded (CWE-400). With a quarter, the minors
       made before it left a page layout that, on CI, took the compiler past the peak heap
       of its own full-only run (GENERATIONAL-GC.md section 3). */
    /* The old generation's growth is measured against max(L, CAP_MIN_THRESHOLD), as the budget
       is (cap_gc_basis): against L alone a tiny program collected fully after a few bytes. */
    int near_limit = h->max_heap && h->heap > h->max_heap / 8;
    int full = request_full || near_limit || !h->gen || !h->barriered || h->full_total == 0 ||
               h->minors_since_full >= CAP_GC_FULL_EVERY ||
               h->live > cap_gc_saturating_add(h->live_at_full, cap_gc_basis(h) / CAP_GC_OLD_GROWTH) ||
               /* The heap itself (what CAPSTAN_MAX_HEAP limits and peak_heap reports) has grown
                  by more than CAP_MIN_THRESHOLD since the last full collection left it: old
                  garbage holds slots the young generation would otherwise reuse, and the pages
                  added for it are never given back while the program runs. */
               h->heap > cap_gc_saturating_add(h->heap_at_full, h->min_threshold);
    /* CAPSTAN_GC_GEN_VERIFY checks invariant (I) before every collection, full ones too: a
       missed barrier is reported even when the collection after it happens to be full. Only
       where minor collections can happen (generations on, a barriered program). */
    if (h->gen_verify && h->gen && h->barriered) {
        cap_gc_wb_flush(h);
        cap_gc_verify_invariant(h);
    }
    if (full) {
        h->wb_n = 0;
        h->wb_last = NULL;
        cap_gc_clear_cards(h);
        cap_gc_clear_marks(h);
        cap_gc_mark_roots(h, (char *)&regs, sizeof regs);
    } else {
        cap_gc_wb_flush(h);             /* the rest of the log onto the cards */
        cap_gc_push_remembered(h);
        cap_gc_drain(h);
        cap_gc_mark_roots(h, (char *)&regs, sizeof regs);
        if (h->gen_verify) {
            cap_gc_verify_save(h);
            cap_gc_mark_roots(h, (char *)&regs, sizeof regs);
            cap_gc_verify_check(h);
        }
        cap_gc_clear_cards(h);
    }

    if (h->gen_verify || h->quarantine) cap_gc_verify_isolated(h);

    /* sweep */
    if (h->quarantine && cap_gc_quarantine_due(h)) {
        cap_gc_quarantine_check(h);
        h->qchecked = h->qbytes;
    }
    size_t live = 0;
    for (int a = 0; a < CAP_KINDS; a++) for (int c = 0; c < CAP_NCLASS; c++) h->freelist[a][c] = NULL;
    /* Pages left empty are kept, up to a reserve, for the next allocations; the
       rest go back to the OS. The reserve covers what the program will allocate
       before the next collection (the new threshold), so a program in a steady
       state neither releases nor re-requests memory. It is decided after the
       sweep, once the live size is known. */
    size_t nempty = 0;
    for (size_t i = 0; i < h->npages; i++) {
        CapPage *pg = h->pages[i];
        if (pg->spare) continue;
        int cls = 0;
        while (cap_class_size[cls] != pg->objsize) cls++;
        int any = 0;
        void *head = h->freelist[pg->atomic][cls];
        if (pg->atomic != 2 && !memchr(pg->mark, 0, pg->nobj)) {
            /* Every slot is marked, so every slot is allocated and live (a mark is only
               ever set on an allocated slot): nothing to free and nothing to thread.
               The marks stay: survivors are old until the next full collection. */
            live = cap_gc_checked_add(live, (size_t)pg->nobj * pg->objsize);
            continue;
        }
        if (pg->atomic == 2) pg->free_count = 0;
        for (uint32_t j = pg->nobj; j-- > 0;) {
            if (pg->mark[j]) {
                live = cap_gc_checked_add(live, pg->objsize);
                any = 1;
            } else if (pg->quar && (pg->alloc[j] || pg->quar[j])) {
                /* CAPSTAN_GC_VERIFY: freed now or before, quarantined: never reused, so the
                   page is never empty, and its contents are checked at every collection. */
                char *slot = pg->base + (size_t)j * pg->objsize;
                if (pg->alloc[j]) {
                    if (pg->atomic == 2) cap_gc_wipe(slot, pg->objsize);
                    else memset(slot, CAP_GC_POISON, pg->objsize);
                    pg->alloc[j] = 0;
                    pg->quar[j] = 1;
                    h->qbytes = cap_gc_saturating_add(h->qbytes, pg->objsize);
                }
                any = 1;
            } else if (pg->atomic == 2) {
                if (pg->alloc[j])
                    cap_gc_wipe(pg->base + (size_t)j * pg->objsize, pg->objsize);
                pg->alloc[j] = 0;
                if (pg->free_count >= pg->free_cap)
                    cap_panic("secret-page free-slot metadata overflow", "CWE-682", 0);
                pg->free_slots[pg->free_count++] = j;
            } else {
                void **slot = (void **)(pg->base + (size_t)j * pg->objsize);
                if (pg->alloc[j]) cap_gc_clear(slot, pg->objsize);
                pg->alloc[j] = 0;
                *slot = h->freelist[pg->atomic][cls];
                h->freelist[pg->atomic][cls] = slot;
            }
        }
        if (!any) {
            /* Unthread this page's slots again: they were pushed last, so the free
               list resumes at the head it had before this page. */
            if (pg->atomic != 2) h->freelist[pg->atomic][cls] = head;
            /* Gather empty pages at the front by swapping (page order does not matter). */
            h->pages[i] = h->pages[nempty];
            h->pages[nempty] = pg;
            nempty++;
        }
    }
    {
        size_t next_threshold = live > h->min_threshold ? live : h->min_threshold;
        /* Twice the threshold: rounding up to size classes can use up to twice the
           bytes requested. */
        size_t reserve = 2 * next_threshold / CAP_PAGE_SIZE;
        /* Unreleased spares from earlier collections count towards the reserve;
           any beyond it (the program's live size has fallen) are released now. */
        size_t kept = 0;
        for (size_t i = h->nspare; i-- > 0;) {
            CapPage *sp = h->spare[i];
            if (sp->released) continue;
            if (kept < reserve) kept++; else cap_gc_release(h, sp);
        }
        /* Release the excess first and keep the reserve last, so the spare list
           (taken from the end) hands out pages that are still in memory first. */
        size_t keep_now = reserve > kept ? reserve - kept : 0;
        if (keep_now > nempty) keep_now = nempty;
        for (size_t i = keep_now; i < nempty; i++) cap_gc_spare_page(h, h->pages[i], 1);
        for (size_t i = 0; i < keep_now; i++) cap_gc_spare_page(h, h->pages[i], 0);
    }
    size_t keep = 0;
    for (size_t i = 0; i < h->nlarge; i++) {
        CapLarge l = h->large[i];
        if (l.mark) {
            l.dirty = 0;
            live = cap_gc_checked_add(live, l.alloc_size);
            h->large[keep++] = l;
        } else {
            if (h->heap < l.alloc_size)          /* only this worker changes it */
                cap_panic("large-object release would underflow heap accounting", "CWE-682", 0);
            if (l.atomic == 2) {
                cap_gc_wipe(l.base, l.alloc_size);
#ifdef CAP_GC_TESTING
                if (cap_gc_test_secret_wipe_hook)
                    cap_gc_test_secret_wipe_hook(l.base, l.alloc_size);
#endif
                if (munmap(l.base, l.alloc_size) != 0)
                    cap_panic("unable to release wiped secret mapping", "CWE-244", 0);
            } else if (h->quarantine) {
                /* CAPSTAN_GC_VERIFY: poisoned and kept, never freed, still counted in the heap. */
                memset(l.base, CAP_GC_POISON, l.alloc_size);
                if (h->nqlarge == h->capqlarge) {
                    size_t nc = h->capqlarge ? cap_gc_checked_mul(h->capqlarge, 2) : 16;
                    CapLarge *nq = (CapLarge *)cap_gc_meta_array(nc, sizeof(CapLarge));
                    if (h->nqlarge) memcpy(nq, h->qlarge, h->nqlarge * sizeof(CapLarge));
                    free(h->qlarge);
                    h->qlarge = nq;
                    h->capqlarge = nc;
                }
                h->qlarge[h->nqlarge++] = l;
                h->qbytes = cap_gc_saturating_add(h->qbytes, l.alloc_size);
                continue;
            } else {
                cap_gc_clear(l.base, l.alloc_size);
                free(l.base);
            }
            (void)cap_gc_uncharge(h, l.alloc_size);
        }
    }
    h->nlarge = keep;
    h->live = live;
    h->since = 0;
    h->threshold = live > h->min_threshold ? live : h->min_threshold;
    if (full) {
        h->live_at_full = live;
        h->heap_at_full = h->heap;
        h->minors_since_full = 0;
        h->full_total = cap_gc_saturating_add(h->full_total, 1);
    } else {
        h->minors_since_full++;
        h->minor_total = cap_gc_saturating_add(h->minor_total, 1);
    }
    /* The peak bound (GENERATIONAL-GC.md §3). With L the live size at the last full
       collection, a full-only collector lets the heap reach L + max(L, CAP_MIN_THRESHOLD)
       (the budget) before it collects again. After a minor collection the old generation
       (survivors and old garbage alike) already holds part of that budget, so the next
       collection comes after only the rest of it: the young generation shrinks as the old
       one grows. CAP_MIN_THRESHOLD (M) is the least young generation allowed, so between
       collections the heap stays within the budget plus 5M/4, not plus M: a minor that
       starts with the old generation at L + max(L, M)/4 (the most the old-growth rule
       allows) and a young generation of M can leave it at L + max(L, M)/4 + M, and the
       next young generation is M again. GENERATIONAL-GC.md §3 gives the bound and why
       forcing a full collection there instead would cost small programs their minors. */
    if (!full) {
        size_t budget = cap_gc_budget(h);
        h->threshold = budget > cap_gc_saturating_add(live, h->min_threshold)
                     ? budget - live : h->min_threshold;
    }
    /* No young objects remain: the remembered set starts empty. */
    h->wb_n = 0;
    h->wb_last = NULL;
#ifdef CAP_GC_TESTING
    (void)test_collector_word;          /* read at the end: kept in this frame throughout */
#endif
}

/* A full collection: everything unreachable is freed. */
static void cap_gc_collect(void) { cap_gc_collect_kind(cap_heap, 1); }

/* Under a heap limit, the empty pages a collection keeps for reuse (the spare reserve, up
   to twice the live size) are counted in the heap until they are released. After the full
   collection a limit starts, an allocation that would still pass the limit first releases
   spares, oldest first, until it fits, so the limit does not refuse it on account of empty
   pages the collector kept. Two paths need it:
   - a large object cannot use spare pages at all;
   - a new small-object page is taken from the end of the spare list, and the sweep appends
     the pages it releases there, so when the live size falls, released pages (charged
     again on reuse) can sit at the end while older unreleased spares, still counted,
     sit before them.
   A released spare is charged again when it is reused, so the heap still never exceeds
   the limit. Without this, a self-compile at exactly its own measured peak stopped with
   CWE-400 whenever a few kilobytes of conservative retention moved a collection, with 30
   MB of empty pages held (GENERATIONAL-GC.md section 3).
   Called only straight after a full collection: what it releases is part of what that
   collection left, so heap_at_full (the base of the full-collection trigger in
   cap_gc_collect_kind) is lowered with the heap, as if the sweep had released it. */
static void cap_gc_release_spares_for(CapHeap *h, size_t amount) {
    for (size_t i = 0; i < h->nspare && cap_gc_heap_would_exceed(h, amount); i++)
        cap_gc_release(h, h->spare[i]);
    if (h->heap < h->heap_at_full) h->heap_at_full = h->heap;
}

/* ---- allocation ------------------------------------------------------------ */

static inline void *cap_gc_alloc_body(CapHeap *h, size_t n, int atomic);

/* An allocation that will start a collection (cap_gc_alloc_may_collect) runs in three frames:

     cap_gc_alloc_collecting      spills the program's callee-saved registers: its prologue saves
                                  every one (__builtin_unwind_init), and setjmp copies them again,
                                  before any of the allocator's code runs
     cap_gc_alloc_below_entry     sets cap_worker.entry_low to the address of a local of its own
     cap_gc_alloc_body_out_of_line  the allocator (cap_gc_alloc_body), which may collect

   The collection scans from cap_worker.entry_low up. Whatever the compiler's frame layout, a local of
   the middle frame lies below the whole of cap_gc_alloc_collecting's frame, so the scan covers
   that frame's prologue spill, where the program's register values are, and its jmp_buf; and it
   covers none of the allocator's or the collector's frames, which are below. (A scan base taken
   from cap_gc_alloc_collecting's own jmp_buf would depend on where the compiler puts the spill
   relative to it: below locals on some ABIs, such as GCC's classic AArch64 frame.) The first two
   are not sanitized, so their locals are on the machine stack under AddressSanitizer too. */
__attribute__((noinline)) static void *cap_gc_alloc_body_out_of_line(CapHeap *h, size_t n, int atomic) {
    return cap_gc_alloc_body(h, n, atomic);
}
CAP_NO_SANITIZE static void *cap_gc_alloc_below_entry(CapHeap *h, size_t n, int atomic) {
    volatile char marker = 0;
    cap_worker.entry_low = (char *)&marker;
    void *p = cap_gc_alloc_body_out_of_line(h, n, atomic);
    cap_worker.entry_low = NULL;
    (void)marker;
    return p;
}
CAP_NO_SANITIZE static void *cap_gc_alloc_collecting(CapHeap *h, size_t n, int atomic) {
    jmp_buf regs;
    __builtin_unwind_init();
    /* setjmp writes only part of a jmp_buf (glibc leaves __saved_mask, 128 bytes, untouched), and
       the rest is scanned with this frame: cleared first, it cannot hold an address an earlier,
       deeper frame left there (review of #1191). */
    memset(&regs, 0, sizeof regs);
    setjmp(regs);
#ifdef CAP_GC_TESTING
    cap_gc_test_entry_regs = (uintptr_t)&regs;
#endif
    void *p = cap_gc_alloc_below_entry(h, n, atomic);
    __asm__ __volatile__("" : : "r"(&regs) : "memory");   /* regs stays live, and in this frame */
    return p;
}

/* Whether an allocation of n bytes starts a collection the usual way (the program's first
   allocation, stress mode, or the threshold), decided before the allocator does anything else.
   A collection the allocator starts otherwise (a large allocation or a page near the heap limit)
   has no entry frame and scans from its own frame, which is conservative: the prediction only
   decides where the roots are taken, never whether a collection is safe. */
static inline int cap_gc_alloc_may_collect(CapHeap *h, size_t n) {
    if (CAP_GC_UNLIKELY(!h->inited)) return 1;
    if (h->stress > 0) return h->stress_count + 1 >= h->stress;
    return cap_gc_saturating_add(h->since, n ? n : 1) > h->threshold;
}

static inline void *cap_gc_alloc(size_t n, int atomic) {
    /* Every store and write-barrier log entry made before this allocation is in memory
       before any collection it starts, even when this function is inlined. */
    __asm__ __volatile__("" ::: "memory");
    CapHeap *h = cap_heap;
    if (CAP_GC_UNLIKELY(cap_gc_alloc_may_collect(h, n))) return cap_gc_alloc_collecting(h, n, atomic);
    return cap_gc_alloc_body(h, n, atomic);
}

static inline void *cap_gc_alloc_body(CapHeap *h, size_t n, int atomic) {
    if (!h->inited) cap_gc_init();
    if (atomic < 0 || atomic >= CAP_KINDS)
        cap_panic("invalid allocation kind", "CWE-682", 0);
    if (n == 0) n = 1;
    if (n > CAP_MAX_LEN)
        cap_panic("allocation exceeds maximum object size", "CWE-789", 0);
    h->since = cap_gc_saturating_add(h->since, n);
    h->total = cap_gc_saturating_add(h->total, n);
    if (h->stress > 0) {
        if (++h->stress_count >= h->stress) {
            h->stress_count = 0;
            h->stress_forced = 1;
            cap_gc_collect_kind(h, 0);
            h->stress_forced = 0;
        }
    } else if (h->since > h->threshold) {
        cap_gc_collect_kind(h, cap_gc_full_for(h, n));
    }
    if (n > cap_class_size[CAP_NCLASS - 1]) {
        size_t alloc_size = n;
        if (atomic == 2) {
            size_t rounded = cap_gc_checked_add(n, (size_t)CAP_PAGE_SIZE - 1);
            alloc_size = rounded & ~((size_t)CAP_PAGE_SIZE - 1);
        }
        if (!cap_gc_charge(h, alloc_size)) {
            cap_gc_collect_kind(h, 1);
            cap_gc_release_spares_for(h, alloc_size);
            if (!cap_gc_charge(h, alloc_size))
                cap_gc_over_limit();
        }
        void *p;
        if (atomic == 2) {
            p = mmap(NULL, alloc_size, PROT_READ | PROT_WRITE,
                     MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
            if (p == MAP_FAILED) cap_gc_oom();
        } else {
            p = calloc(1, n);
            if (!p) cap_gc_oom();
        }
        cap_gc_large_room(h, 1);
        CapLarge l = {(char *)p, n, alloc_size, atomic, 0, 0};
        h->large[h->nlarge++] = l;
        cap_gc_large_added(h, 1);
        if (h->heap > h->peak_heap) h->peak_heap = h->heap;
        cap_gc_range(h, (uintptr_t)p, (uintptr_t)p + n);
        return p;
    }
    int cls = cap_class_of[(n + 15) >> 4];
    size_t page_charge = cap_gc_page_charge(h);
    if (!cap_gc_has_free(h, atomic, cls)) {
        int charged = cap_gc_charge(h, page_charge);
        if (!charged) {
            cap_gc_collect_kind(h, 1);
            if (!cap_gc_has_free(h, atomic, cls)) {
                cap_gc_release_spares_for(h, CAP_PAGE_SIZE);
                if (!cap_gc_charge(h, cap_gc_page_charge(h)))
                    cap_gc_over_limit();
                charged = 1;
            }
        }
        if (charged) {
            cap_gc_new_page(h, atomic, cls);
            if (h->heap > h->peak_heap) h->peak_heap = h->heap;
        }
    }
    if (atomic == 2) {
        CapPage *pg = cap_gc_find_secret_page(h, cls);
        if (!pg || !pg->free_slots || !pg->free_count ||
            pg->free_count > pg->free_cap || pg->free_cap != pg->nobj)
            cap_panic("secret-page free-slot invariant failed", "CWE-682", 0);
        uint32_t idx = pg->free_slots[--pg->free_count];
        if (idx >= pg->nobj || pg->alloc[idx])
            cap_panic("secret-page allocation bitmap invariant failed", "CWE-682", 0);
        pg->alloc[idx] = 1;
        void *secret_slot = pg->base + (size_t)idx * pg->objsize;
        memset(secret_slot, 0, pg->objsize);
        return secret_slot;
    }
    void **slot = (void **)h->freelist[atomic][cls];
    h->freelist[atomic][cls] = *slot;
    /* The slot's page: a sweep threads a page's slots one after another, so it is nearly
       always the page the last slot came from; otherwise it is looked up as before. */
    CapPage *pg = h->recent[atomic][cls];
    if (!pg || ((uintptr_t)slot & ~(CAP_PAGE_SIZE - 1)) != (uintptr_t)pg->base) {
        pg = cap_gc_page_of(h, (uintptr_t)slot);
        h->recent[atomic][cls] = pg;
    }
    pg->alloc[((uintptr_t)slot - (uintptr_t)pg->base) / pg->objsize] = 1;
    memset(slot, 0, cap_class_size[cls]);
    return slot;
}

/* Register the address of a word outside every heap that may hold a pointer into the current one:
   a global, or an actor's record. */
static void cap_gc_root(void **addr) {
    CapHeap *h = cap_heap;
    if (!addr)
        cap_panic("null registered root slot", "CWE-476", 0);
    if (h->nroots > h->caproots ||
        (h->caproots > 0 && !h->roots))
        cap_panic("root metadata invariant violated", "CWE-682", 0);
    if (h->nroots == h->caproots) {
        size_t nc = cap_gc_next_capacity(h->caproots,
                                         cap_gc_checked_add(h->nroots, 1),
                                         64, sizeof(void **));
        void ***nr = (void ***)cap_gc_meta_array(nc, sizeof(void **));
        if (h->nroots) memcpy(nr, h->roots, sizeof(void **) * h->nroots);
        free(h->roots);
        h->roots = nr;
        h->caproots = nc;
    }
    if (h->nroots >= h->caproots)
        cap_panic("root metadata capacity invariant violated", "CWE-682", 0);
    h->roots[h->nroots++] = addr;
}

/* ---- one heap for each actor -------------------------------------------------
 * Each actor allocates from a heap of its own, up to a quota fixed when it is made. The quotas come
 * out of a pool, and the pool out of the program's own limit (cap_heap_reserve), so all heaps
 * together never pass CAPSTAN_MAX_HEAP.
 *
 * A heap is collected in one of two places. Between two handlers of its actor nothing of the actor
 * is on any stack, so its registered roots are all there are (cap_heap_collect_at_rest). While a
 * handler runs, an allocation that needs a collection scans the handler's part of the stack as well
 * (cap_heap_run, cap_gc_scan_top). */

static size_t cap_heap_pool = 0;                 /* bytes promised to actors, not yet to one of them */
#define CAP_ACTOR_THRESHOLD ((size_t)1 << 20)    /* the most an actor allocates before a collection is due */

static void cap_heap_pool_give(size_t bytes) {
    cap_heaps_lock();
    int fits = bytes <= SIZE_MAX - cap_heap_pool;
    if (fits) cap_heap_pool += bytes;
    cap_heaps_unlock();
    if (!fits) cap_panic("the pool of heap quotas is larger than memory", "CWE-190", 0);
}

/* Moves `bytes` from what the program's own heap may use into the pool. Returns 0, having changed
   nothing, if the heap does not have that much left. */
static int cap_heap_reserve(size_t bytes) {
    cap_gc_init();
    if (bytes == SIZE_MAX || cap_gc_heap_would_exceed(&cap_gc, bytes + 1)) return 0;
    cap_gc.max_heap -= bytes;                    /* never to 0, which would mean no limit */
    cap_heap_pool_give(bytes);
    cap_heap_shared = 1;
    return 1;
}

/* A new, empty heap that may hold `quota` bytes, or NULL if the pool does not have them or they are
   less than one page. Its settings are those of the program's heap. */
static CapHeap *cap_heap_open(size_t quota) {
    cap_heaps_lock();
    int fits = quota >= CAP_PAGE_SIZE && quota <= cap_heap_pool;
    if (fits) cap_heap_pool -= quota;
    cap_heaps_unlock();
    if (!fits) return NULL;
    CapHeap *h = (CapHeap *)cap_gc_meta(sizeof(CapHeap));
    h->inited = 1;
    h->stress = cap_gc.stress;
    h->gen = cap_gc.gen;
    h->gen_verify = cap_gc.gen_verify;
    h->barriered = cap_gc.barriered;
    h->quarantine = cap_gc.quarantine;
    h->max_heap = quota;
    h->min_threshold = quota / 4 < CAP_ACTOR_THRESHOLD ? quota / 4 : CAP_ACTOR_THRESHOLD;
    h->threshold = h->min_threshold;
    h->lo = UINTPTR_MAX;
    cap_heaps_lock();
    h->next = cap_gc.next;
    cap_gc.next = h;
    cap_heaps_unlock();
    return h;
}

/* Registers a word of an actor's record as a root of that actor's heap. */
static void cap_heap_root(CapHeap *h, void **addr) {
    CapHeap *was = cap_heap;
    cap_heap = h;
    cap_gc_root(addr);
    cap_heap = was;
}

/* Collects h while no handler of its actor runs: from its registered roots only. */
static void cap_heap_collect_at_rest(CapHeap *h, int full) {
    /* As in cap_gc_alloc: every store and write-barrier log entry so far is in memory first. */
    __asm__ __volatile__("" ::: "memory");
    if (h == cap_heap) cap_panic("a heap in use was collected as if it were at rest", "CWE-416", 0);
    h->at_rest = 1;
    cap_gc_collect_kind(h, full);
    h->at_rest = 0;
}

/* After a handler: collect if half of what may be allocated between collections is used. It costs
   less here than in the middle of the next handler, and no stack word can keep garbage alive.
   If a message was refused for want of room, collect in full and keep no empty page. */
static void cap_heap_rest(CapHeap *h) {
    if (__atomic_exchange_n(&h->pressed, 0, __ATOMIC_RELAXED)) {
        cap_heap_collect_at_rest(h, 1);
        for (size_t i = 0; i < h->nspare; i++) cap_gc_release(h, h->spare[i]);
        if (h->heap < h->heap_at_full) h->heap_at_full = h->heap;
        return;
    }
    if (h->stress > 0 || h->since > h->threshold / 2) cap_heap_collect_at_rest(h, 0);
}

/* Runs one handler of the actor whose heap is h. What it allocates comes from h, and a collection
   it starts scans the stack from this frame down. */
CAP_NO_SANITIZE static void cap_heap_run(CapHeap *h, void (*handler)(void *), void *arg) {
    volatile char marker = 0;
    if (cap_worker.handler_top) cap_panic("a handler started inside another", "CWE-691", 0);
    CapHeap *was = cap_heap;
    cap_worker.handler_top = (char *)&marker;
    cap_heap = h;
    handler(arg);
    cap_heap = was;
    cap_worker.handler_top = NULL;
    (void)marker;
}

/* Whether v is an address inside the heap's memory. */
static int cap_heap_holds(CapHeap *h, uintptr_t v) {
    return v >= h->lo && v < h->hi && (cap_gc_page_of(h, v) || cap_gc_large_of(h, v));
}

/* ---- memory that arrives with a message ----
   A message is built outside every heap, in blocks of their own, and joins the receiver's heap when
   it is handled. Its size is promised first, out of the receiver's quota, so it always fits then,
   whatever the receiver has allocated since: a sender can be refused, but it cannot make the
   receiver pass its quota. A block counts for its exact size, as a large object does. */

enum { CAP_FITS = 0, CAP_TOO_LARGE = 1, CAP_HEAP_FULL = 2 };

/* Promises `bytes` of h's quota to a message, or says why not. */
static int cap_heap_promise(CapHeap *h, size_t bytes) {
    if (bytes > h->max_heap) return CAP_TOO_LARGE;
    if (cap_quota_add(h, bytes, 0, bytes)) return CAP_FITS;
    __atomic_store_n(&h->pressed, 1, __ATOMIC_RELAXED);
    return CAP_HEAP_FULL;
}

/* Gives back a promise whose message will not arrive. */
static void cap_heap_unpromise(CapHeap *h, size_t bytes) {
    cap_quota_lock(h);
    int fits = bytes <= h->reserved;
    if (fits) h->reserved -= bytes;
    cap_quota_unlock(h);
    if (!fits) cap_panic("more was given back than was promised to messages", "CWE-682", 0);
}

/* The blocks of a message (in any order, `bytes` in all, promised before) join h as large objects. */
static void cap_heap_adopt(CapHeap *h, CapLarge *blocks, size_t n, size_t bytes) {
    cap_quota_lock(h);
    int fits = bytes <= h->reserved;
    if (fits) { h->reserved -= bytes; h->heap += bytes; }
    cap_quota_unlock(h);
    if (!fits) cap_panic("a message was not promised its room", "CWE-682", 0);
    if (!n) return;
    size_t sum = 0;
    cap_gc_large_room(h, n);
    if (n > 1) qsort(blocks, n, sizeof(CapLarge), cap_gc_large_cmp);
    memcpy(h->large + h->nlarge, blocks, n * sizeof(CapLarge));
    h->nlarge += n;
    cap_gc_large_added(h, n);
    for (size_t i = 0; i < n; i++) {
        sum = cap_gc_checked_add(sum, blocks[i].alloc_size);
        cap_gc_range(h, (uintptr_t)blocks[i].base, (uintptr_t)blocks[i].base + blocks[i].size);
    }
    if (sum != bytes) cap_panic("a message is not the size promised for it", "CWE-682", 0);
    if (h->heap > h->peak_heap) h->peak_heap = h->heap;
    h->since = cap_gc_saturating_add(h->since, bytes);
    h->total = cap_gc_saturating_add(h->total, bytes);
}

/* The end of an actor: everything in its heap is freed, as a collection frees it (secrets are wiped,
   every other block cleared), its pages go to the pool any heap may take from, and its quota goes
   back. Under CAPSTAN_GC_VERIFY its blocks are quarantined instead, and stay checked. */
static void cap_heap_close(CapHeap *h) {
    if (h == &cap_gc || h == cap_heap || h->closed)
        cap_panic("a heap in use was closed", "CWE-416", 0);
    if (h->reserved) cap_panic("a heap was closed with a message on its way", "CWE-416", 0);
    h->nroots = 0;
    cap_heap_collect_at_rest(h, 1);
    cap_heap_pool_give(h->max_heap);
    free(h->roots); h->roots = NULL; h->caproots = 0;
    free(h->mstack); h->mstack = NULL; h->mcap = 0;
    if (h->quarantine) { h->closed = 1; return; }
    if (h->nspare != h->npages || h->nlarge)
        cap_panic("a closed heap still holds an object", "CWE-401", 0);
    for (size_t i = 0; i < h->npages; i++) {
        cap_gc_release(h, h->pages[i]);
        cap_pages_give(h->pages[i]);
    }
    cap_heaps_lock();
    CapHeap **at = &cap_gc.next;
    while (*at && *at != h) at = &(*at)->next;
    int found = *at == h;
    if (found) *at = h->next;
    cap_heaps_unlock();
    if (!found) cap_panic("a closed heap is not in the list of heaps", "CWE-682", 0);
    free(h->pages); free(h->ptab); free(h->spare); free(h->large); free(h->qlarge);
    free(h);
}

#endif
