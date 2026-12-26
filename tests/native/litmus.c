/* Litmus tests of what the native actor runtime takes for granted about x86-64 (concurrency step N4).
 *
 * docs/NATIVE-BACKEND.md, "Actors", says which instruction each step of the runtime uses and what order it relies on.
 * Here two threads run the same instructions, as the bytes the compiler writes (CAS, XADD, XCHG and MFENCE come from
 * lib/hol/x64atomic_tests.cap), many times over, and count the outcomes that must never be seen:
 *
 *   MP    x = 1; y = 1            | read y, then x        y new and x old: a plain store seen before an earlier one
 *   LB    read x; y = 1           | read y; x = 1         both new: a store seen before an earlier load of its thread
 *   SB+f  x = 1; f; read y        | y = 1; f; read x      both old, with f a locked instruction or mfence
 *   lock  take; n = n + 1; give   | the same              a sum that lost some: the lock let two in, or hid a write
 *   add   xadd                    | the same              a sum that lost some
 *
 * SB, with nothing between, may show both old: x86-64 allows just that. Seeing it shows that the
 * threads do run against each other closely enough for the others to mean something.
 *
 * Usage: litmus ROUNDS. Prints "name count" for each. */
#define _GNU_SOURCE
#include <pthread.h>
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>

typedef long long word;
enum { MP, LB, SB, SB_XCHG, SB_CAS, SB_XADD, SB_MFENCE, SHAPES };
static const char *const names[SHAPES] = {"MP", "LB", "SB", "SB+xchg", "SB+cmpxchg", "SB+xadd", "SB+mfence"};

/* Each word has a cache line, and more, of its own. */
struct cell { _Alignas(128) word v; };
enum { BATCH = 256 };
static struct cell xs[BATCH], ys[BATCH], lock, sum, sum2, spare[2], got[2];
static word result[2][BATCH];
static long rounds;
static long seen[SHAPES];

static word load(word *a) {
    word v;
    __asm__ volatile("movq (%1), %0" : "=r"(v) : "r"(a) : "memory");
    return v;
}
static void store(word *a, word v) { __asm__ volatile("movq %1, (%0)" : : "r"(a), "r"(v) : "memory"); }
static word swap(word *a, word v) {
    __asm__ volatile(".byte " XCHG : "+c"(v) : "d"(a) : "memory");
    return v;
}
static word add(word *a, word v) {
    __asm__ volatile(".byte " LOCK_XADD : "+c"(v) : "d"(a) : "memory", "cc");
    return v;
}
static word cas(word *a, word old, word v) {
    __asm__ volatile(".byte " LOCK_CMPXCHG : "+a"(old) : "d"(a), "c"(v) : "memory", "cc");
    return old;
}
static void fence(void) { __asm__ volatile(".byte " MFENCE : : : "memory"); }

/* Both threads leave here at about the same time. On a busy machine the other may not be running. */
static void meet(int me, long at) {
    if (me) {
        store(&spare[1].v, at);
        for (int i = 0; load(&spare[0].v) != at; i++) { if (i > 2000) { sched_yield(); } }
    } else {
        for (int i = 0; load(&spare[1].v) != at; i++) { if (i > 2000) { sched_yield(); } }
        store(&spare[0].v, at);
    }
}

static word one(int shape, int me, long i, word r) {
    word *x = &xs[i].v, *y = &ys[i].v;
    word *mine = me ? y : x, *other = me ? x : y;
    word v = 0;
    if (shape == MP) {
        if (!me) { store(x, r); store(y, r); return 0; }
        v = load(y);
        return load(x) != r && v == r;
    }
    if (shape == LB) { v = load(other); store(mine, r); return v; }
    store(mine, r);
    switch (shape) {
    case SB_XCHG: swap(&got[me].v, 0); break;
    case SB_CAS: cas(&got[me].v, 1, 1); break;
    case SB_XADD: add(&got[me].v, 0); break;
    case SB_MFENCE: fence(); break;
    default: break;
    }
    return load(other);
}

/* As rt_world_lock and rt_world_unlock, without the sleep. */
static void take(void) {
    if (load(&lock.v) == 0 && cas(&lock.v, 0, 1) == 0) { return; }
    while (swap(&lock.v, 2) != 0) { sched_yield(); }
}

static void *run(void *arg) {
    int me = arg != 0;
    long at = 0;
    for (int shape = 0; shape < SHAPES; shape++) {
        for (long n = 1; n <= rounds; n += BATCH) {
            word r = (shape + 1) * 1000000000LL + n;
            /* The other's words at hand, so that reading one is quick and a store is not. */
            for (long i = 0; i < BATCH; i++) { load(me ? &xs[i].v : &ys[i].v); }
            meet(me, ++at);
            for (long i = 0; i < BATCH; i++) { result[me][i] = one(shape, me, i, r); }
            meet(me, ++at);
            for (long i = 0; !me && i < BATCH; i++) {
                word a = result[0][i], b = result[1][i];
                seen[shape] += shape == MP ? b != 0 : shape == LB ? a == r && b == r : a != r && b != r;
            }
            meet(me, ++at);
        }
    }
    meet(me, ++at);
    for (long i = 0; i < rounds; i++) {
        take();
        store(&sum.v, load(&sum.v) + 1);
        swap(&lock.v, 0);
        add(&sum2.v, 1);
    }
    return 0;
}

int main(int argc, char **argv) {
    pthread_t t;
    rounds = argc > 1 ? atol(argv[1]) : 100000;
    if (pthread_create(&t, 0, run, &t)) { return 2; }
    run(0);
    pthread_join(t, 0);
    for (int i = 0; i < SHAPES; i++) { printf("%s %ld\n", names[i], seen[i]); }
    printf("lock %lld\nadd %lld\n", 2 * rounds - sum.v, 2 * rounds - sum2.v);
    return 0;
}
