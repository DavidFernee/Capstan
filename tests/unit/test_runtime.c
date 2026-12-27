/*
 * Unit tests for the Capstan runtime (runtime/capstan_rt.h, capstan_gc.h).
 *
 * The runtime holds no cryptographic primitive: the hash and password builtins compile
 * to calls into Seachest (lib/seachest/), whose algorithms are tested against NIST ACVP
 * and RFC vectors in tests/seachest/.
 */
#define CAP_GC_TESTING 1
#define CAP_SECRET_SCRATCH_TEST_HOOK 1
#define CAP_SIPHASH_TEST_HOOK 1
#include <stddef.h>
#include "capstan_rt.h"
#include "capstan_actors.h"
#include <sys/wait.h>


static int failures = 0, checks = 0;
static const char *unit_files[] = {"unit"};

#define CHECK(cond) do { checks++; if (!(cond)) { failures++; \
    fprintf(stderr, "FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond); } } while (0)

static unsigned siphash_wipe_regions;
static unsigned siphash_wipe_failures;

static void observe_siphash_wipe(const void *memory, size_t n) {
    const volatile unsigned char *p = (const volatile unsigned char *)memory;
    siphash_wipe_regions++;
    for (size_t i = 0; i < n; i++) if (p[i] != 0) siphash_wipe_failures++;
}

static void test_siphash_wipe(void) {
    unsigned char key_bytes[16], message[1] = {0};
    for (int i = 0; i < 16; i++) key_bytes[i] = (unsigned char)i;
    uint64_t k0 = 0, k1 = 0;
    for (int i = 7; i >= 0; i--) {
        k0 = (k0 << 8) | key_bytes[i];
        k1 = (k1 << 8) | key_bytes[8 + i];
    }
    siphash_wipe_regions = siphash_wipe_failures = 0;
    cap_siphash_test_wipe_hook = observe_siphash_wipe;
    uint64_t got = cap_siphash(message, 0, k0, k1, 2, 4);
    cap_siphash_test_wipe_hook = NULL;
    CHECK(got == UINT64_C(0x726fdb47dd0e0e31));
    /* One region since the decision of 10 December 2026: the clearing area that
       cap_siphash_clear overwrites after the hash (test_siphash_residue checks that it
       covers the hash's frame and that no key or state word survives). */
    CHECK(siphash_wipe_regions == 1);
    CHECK(siphash_wipe_failures == 0);
}

/* SipHash residue. A SipHash state word is key-derived, so after a hash no copy of
   the key or of any state word may be left in memory or registers that the caller can
   later reach. The hash runs on a thread whose stack is an array we own, so every byte
   it or anything it calls ever wrote to the stack can be read back afterwards; the
   registers are captured by assembly placed directly after the call. A reference
   implementation records every value the four state words take (after each assignment,
   so intermediate rotations are included) and both key words; the test counts how many
   of those words are found, at any byte offset, in the thread's stack and in the
   captured registers. The reference runs on the main thread, never on the scanned stack.
   Registers are captured on x86-64 and AArch64 Linux; elsewhere the stack is checked
   alone. Set CAP_SIPRES_VERBOSE=1 to print the counts. */
#include <pthread.h>
#define SIPRES_STACK (256 * 1024)
#define SIPRES_MAX_WORDS 4096
/* macOS on Apple silicon has 16 KiB pages and pthread_attr_setstack refuses a stack that
   is not page-aligned, so align to the larger page size (also a multiple of 4 KiB). */
static unsigned char sipres_stack[SIPRES_STACK] __attribute__((aligned(16384)));
static uint64_t sipres_words[SIPRES_MAX_WORDS];
static size_t sipres_nwords;
static uint64_t sipres_k0, sipres_k1, sipres_result;
static const unsigned char *sipres_msg;
static size_t sipres_len;
/* Captured registers: 16 general registers then 16 vector registers (x86-64), or 31
   general registers then 32 vector registers (AArch64). */
uint64_t capstan_sipres_regs[128] __asm__("capstan_sipres_regs") __attribute__((used));
static int sipres_regs_captured;

static void sipres_note(uint64_t w) {
    if (sipres_nwords < SIPRES_MAX_WORDS) sipres_words[sipres_nwords++] = w;
}

#define SIPRES_ROUND do { \
    v0 += v1; sipres_note(v0); v1 = CAP_ROTL64(v1, 13); sipres_note(v1); v1 ^= v0; sipres_note(v1); \
    v0 = CAP_ROTL64(v0, 32); sipres_note(v0); \
    v2 += v3; sipres_note(v2); v3 = CAP_ROTL64(v3, 16); sipres_note(v3); v3 ^= v2; sipres_note(v3); \
    v0 += v3; sipres_note(v0); v3 = CAP_ROTL64(v3, 21); sipres_note(v3); v3 ^= v0; sipres_note(v3); \
    v2 += v1; sipres_note(v2); v1 = CAP_ROTL64(v1, 17); sipres_note(v1); v1 ^= v2; sipres_note(v1); \
    v2 = CAP_ROTL64(v2, 32); sipres_note(v2); } while (0)

static uint64_t sipres_reference(const unsigned char *in, size_t len, uint64_t k0, uint64_t k1, int c, int d) {
    sipres_note(k0); sipres_note(k1);
    uint64_t v0 = 0x736f6d6570736575ULL ^ k0, v1 = 0x646f72616e646f6dULL ^ k1;
    uint64_t v2 = 0x6c7967656e657261ULL ^ k0, v3 = 0x7465646279746573ULL ^ k1;
    sipres_note(v0); sipres_note(v1); sipres_note(v2); sipres_note(v3);
    size_t full = len - len % 8;
    for (size_t i = 0; i < full; i += 8) {
        uint64_t m = 0;
        for (int j = 7; j >= 0; j--) m = (m << 8) | in[i + (size_t)j];
        v3 ^= m; sipres_note(v3);
        for (int r = 0; r < c; r++) SIPRES_ROUND;
        v0 ^= m; sipres_note(v0);
    }
    uint64_t b = (uint64_t)len << 56;
    for (size_t j = 0; j < len % 8; j++) b |= (uint64_t)in[full + j] << (8 * j);
    v3 ^= b; sipres_note(v3);
    for (int r = 0; r < c; r++) SIPRES_ROUND;
    v0 ^= b; sipres_note(v0);
    v2 ^= 0xff; sipres_note(v2);
    for (int r = 0; r < d; r++) SIPRES_ROUND;
    return v0 ^ v1 ^ v2 ^ v3;
}

static int sipres_cmp(const void *a, const void *b) {
    uint64_t x = *(const uint64_t *)a, y = *(const uint64_t *)b;
    return x < y ? -1 : x > y;
}

#if defined(__linux__) && defined(__x86_64__)
#define SIPRES_CAPTURE() do { __asm__ volatile( \
    "movq %%rax, capstan_sipres_regs+0(%%rip)\n\t"   "movq %%rbx, capstan_sipres_regs+8(%%rip)\n\t" \
    "movq %%rcx, capstan_sipres_regs+16(%%rip)\n\t"  "movq %%rdx, capstan_sipres_regs+24(%%rip)\n\t" \
    "movq %%rsi, capstan_sipres_regs+32(%%rip)\n\t"  "movq %%rdi, capstan_sipres_regs+40(%%rip)\n\t" \
    "movq %%rbp, capstan_sipres_regs+48(%%rip)\n\t"  "movq %%r8, capstan_sipres_regs+56(%%rip)\n\t" \
    "movq %%r9, capstan_sipres_regs+64(%%rip)\n\t"   "movq %%r10, capstan_sipres_regs+72(%%rip)\n\t" \
    "movq %%r11, capstan_sipres_regs+80(%%rip)\n\t"  "movq %%r12, capstan_sipres_regs+88(%%rip)\n\t" \
    "movq %%r13, capstan_sipres_regs+96(%%rip)\n\t"  "movq %%r14, capstan_sipres_regs+104(%%rip)\n\t" \
    "movq %%r15, capstan_sipres_regs+112(%%rip)\n\t" \
    "movdqu %%xmm0, capstan_sipres_regs+128(%%rip)\n\t"  "movdqu %%xmm1, capstan_sipres_regs+144(%%rip)\n\t" \
    "movdqu %%xmm2, capstan_sipres_regs+160(%%rip)\n\t"  "movdqu %%xmm3, capstan_sipres_regs+176(%%rip)\n\t" \
    "movdqu %%xmm4, capstan_sipres_regs+192(%%rip)\n\t"  "movdqu %%xmm5, capstan_sipres_regs+208(%%rip)\n\t" \
    "movdqu %%xmm6, capstan_sipres_regs+224(%%rip)\n\t"  "movdqu %%xmm7, capstan_sipres_regs+240(%%rip)\n\t" \
    "movdqu %%xmm8, capstan_sipres_regs+256(%%rip)\n\t"  "movdqu %%xmm9, capstan_sipres_regs+272(%%rip)\n\t" \
    "movdqu %%xmm10, capstan_sipres_regs+288(%%rip)\n\t" "movdqu %%xmm11, capstan_sipres_regs+304(%%rip)\n\t" \
    "movdqu %%xmm12, capstan_sipres_regs+320(%%rip)\n\t" "movdqu %%xmm13, capstan_sipres_regs+336(%%rip)\n\t" \
    "movdqu %%xmm14, capstan_sipres_regs+352(%%rip)\n\t" "movdqu %%xmm15, capstan_sipres_regs+368(%%rip)\n\t" \
    ::: "memory"); sipres_regs_captured = 48; } while (0)
#elif defined(__linux__) && defined(__aarch64__)
#define SIPRES_CAPTURE() do { __asm__ volatile( \
    "adrp x16, capstan_sipres_regs\n\t" "add x16, x16, :lo12:capstan_sipres_regs\n\t" \
    "stp x0, x1, [x16, #0]\n\t"     "stp x2, x3, [x16, #16]\n\t"   "stp x4, x5, [x16, #32]\n\t" \
    "stp x6, x7, [x16, #48]\n\t"    "stp x8, x9, [x16, #64]\n\t"   "stp x10, x11, [x16, #80]\n\t" \
    "stp x12, x13, [x16, #96]\n\t"  "stp x14, x15, [x16, #112]\n\t" "stp x17, x18, [x16, #128]\n\t" \
    "stp x19, x20, [x16, #144]\n\t" "stp x21, x22, [x16, #160]\n\t" "stp x23, x24, [x16, #176]\n\t" \
    "stp x25, x26, [x16, #192]\n\t" "stp x27, x28, [x16, #208]\n\t" "stp x29, x30, [x16, #224]\n\t" \
    "add x16, x16, #256\n\t" \
    "stp q0, q1, [x16, #0]\n\t"     "stp q2, q3, [x16, #32]\n\t"   "stp q4, q5, [x16, #64]\n\t" \
    "stp q6, q7, [x16, #96]\n\t"    "stp q8, q9, [x16, #128]\n\t"  "stp q10, q11, [x16, #160]\n\t" \
    "stp q12, q13, [x16, #192]\n\t" "stp q14, q15, [x16, #224]\n\t" "stp q16, q17, [x16, #256]\n\t" \
    "stp q18, q19, [x16, #288]\n\t" "stp q20, q21, [x16, #320]\n\t" "stp q22, q23, [x16, #352]\n\t" \
    "stp q24, q25, [x16, #384]\n\t" "stp q26, q27, [x16, #416]\n\t" "stp q28, q29, [x16, #448]\n\t" \
    "stp q30, q31, [x16, #480]\n\t" \
    ::: "x16", "memory"); sipres_regs_captured = 96; } while (0)
#else
#define SIPRES_CAPTURE() do { sipres_regs_captured = 0; } while (0)
#endif

/* The test's own register clearing (not the runtime's, which is under test). */
static __attribute__((noinline)) void sipres_clear_registers(void) {
#if defined(__x86_64__)
    __asm__ volatile(
        "xorl %%eax, %%eax\n\txorl %%ecx, %%ecx\n\txorl %%edx, %%edx\n\txorl %%esi, %%esi\n\txorl %%edi, %%edi\n\t"
        "xorl %%r8d, %%r8d\n\txorl %%r9d, %%r9d\n\txorl %%r10d, %%r10d\n\txorl %%r11d, %%r11d\n\t"
        "pxor %%xmm0, %%xmm0\n\tpxor %%xmm1, %%xmm1\n\tpxor %%xmm2, %%xmm2\n\tpxor %%xmm3, %%xmm3\n\t"
        "pxor %%xmm4, %%xmm4\n\tpxor %%xmm5, %%xmm5\n\tpxor %%xmm6, %%xmm6\n\tpxor %%xmm7, %%xmm7\n\t"
        "pxor %%xmm8, %%xmm8\n\tpxor %%xmm9, %%xmm9\n\tpxor %%xmm10, %%xmm10\n\tpxor %%xmm11, %%xmm11\n\t"
        "pxor %%xmm12, %%xmm12\n\tpxor %%xmm13, %%xmm13\n\tpxor %%xmm14, %%xmm14\n\tpxor %%xmm15, %%xmm15"
        ::: "rax", "rcx", "rdx", "rsi", "rdi", "r8", "r9", "r10", "r11",
            "xmm0", "xmm1", "xmm2", "xmm3", "xmm4", "xmm5", "xmm6", "xmm7",
            "xmm8", "xmm9", "xmm10", "xmm11", "xmm12", "xmm13", "xmm14", "xmm15", "memory");
#elif defined(__aarch64__)
    __asm__ volatile(
        "mov x0, xzr\n\tmov x1, xzr\n\tmov x2, xzr\n\tmov x3, xzr\n\tmov x4, xzr\n\tmov x5, xzr\n\t"
        "mov x6, xzr\n\tmov x7, xzr\n\tmov x8, xzr\n\tmov x9, xzr\n\tmov x10, xzr\n\tmov x11, xzr\n\t"
        "mov x12, xzr\n\tmov x13, xzr\n\tmov x14, xzr\n\tmov x15, xzr\n\tmov x16, xzr\n\tmov x17, xzr\n\t"
        "movi v0.2d, #0\n\tmovi v1.2d, #0\n\tmovi v2.2d, #0\n\tmovi v3.2d, #0\n\t"
        "movi v4.2d, #0\n\tmovi v5.2d, #0\n\tmovi v6.2d, #0\n\tmovi v7.2d, #0\n\t"
        "movi v16.2d, #0\n\tmovi v17.2d, #0\n\tmovi v18.2d, #0\n\tmovi v19.2d, #0\n\t"
        "movi v20.2d, #0\n\tmovi v21.2d, #0\n\tmovi v22.2d, #0\n\tmovi v23.2d, #0\n\t"
        "movi v24.2d, #0\n\tmovi v25.2d, #0\n\tmovi v26.2d, #0\n\tmovi v27.2d, #0\n\t"
        "movi v28.2d, #0\n\tmovi v29.2d, #0\n\tmovi v30.2d, #0\n\tmovi v31.2d, #0"
        ::: "x0", "x1", "x2", "x3", "x4", "x5", "x6", "x7", "x8", "x9", "x10", "x11", "x12",
            "x13", "x14", "x15", "x16", "x17", "v0", "v1", "v2", "v3", "v4", "v5", "v6", "v7",
            "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27",
            "v28", "v29", "v30", "v31", "memory");
#endif
}

/* The calls use the runtime's own pattern: the key is loaded from globals at the call,
   as cap_hash_str loads cap_map_k0 and cap_map_k1, so no caller frame holds a copy. */
static void *sipres_thread_13(void *arg) {
    (void)arg;
    sipres_result = cap_siphash(sipres_msg, sipres_len, sipres_k0, sipres_k1, 1, 3);
    SIPRES_CAPTURE();
    return NULL;
}

static void *sipres_thread_24(void *arg) {
    (void)arg;
    sipres_result = cap_siphash(sipres_msg, sipres_len, sipres_k0, sipres_k1, 2, 4);
    SIPRES_CAPTURE();
    return NULL;
}

static size_t sipres_count(const unsigned char *p, size_t n) {
    size_t found = 0;
    for (size_t off = 0; off + 8 <= n; off++) {
        uint64_t w;
        memcpy(&w, p + off, 8);
        if (w != 0 && bsearch(&w, sipres_words, sipres_nwords, sizeof w, sipres_cmp)) found++;
    }
    return found;
}

/* One hash on the scanned stack; returns 0 if the thread could not run. */
static int sipres_run(int c, size_t len, size_t *stack_found, size_t *reg_found) {
    static unsigned char msg[64];
    for (size_t i = 0; i < sizeof msg; i++) msg[i] = (unsigned char)(0x41 + i);
    sipres_msg = msg;
    sipres_len = len;
    sipres_k0 = UINT64_C(0x9e3779b97f4a7c15);
    sipres_k1 = UINT64_C(0xd1b54a32d192ed03);
    memset(sipres_stack, 0, sizeof sipres_stack);
    memset(capstan_sipres_regs, 0, sizeof capstan_sipres_regs);
    pthread_attr_t attr;
    pthread_t t;
    if (pthread_attr_init(&attr) != 0) return 0;
    if (pthread_attr_setstack(&attr, sipres_stack, sizeof sipres_stack) != 0) { pthread_attr_destroy(&attr); return 0; }
    /* A new thread starts with the creating thread's registers, and its start-up code
       (ASan's, through the lazy-binding resolver) saves the whole register file on its
       stack. The reference is therefore computed only after the join, and the
       caller-saved registers are cleared here, so that the only state words the scan
       can find are ones the hash itself left. */
    sipres_clear_registers();
    int rc = pthread_create(&t, &attr, c == 1 ? sipres_thread_13 : sipres_thread_24, NULL);
    pthread_attr_destroy(&attr);
    if (rc != 0) return 0;
    pthread_join(t, NULL);
    sipres_nwords = 0;
    uint64_t want = sipres_reference(msg, len, sipres_k0, sipres_k1, c, c == 1 ? 3 : 4);
    qsort(sipres_words, sipres_nwords, sizeof sipres_words[0], sipres_cmp);
    CHECK(sipres_result == want);
    *stack_found = sipres_count(sipres_stack, sizeof sipres_stack);
    *reg_found = sipres_count((const unsigned char *)capstan_sipres_regs, (size_t)sipres_regs_captured * 8);
    return 1;
}

static void test_siphash_residue(void) {
    const char *verbose = getenv("CAP_SIPRES_VERBOSE");
    size_t lens[] = {0, 7, 8, 37, 64};
    size_t stack_total = 0, reg_total = 0;
    int runs = 0;
    for (int c = 1; c <= 2; c++)
        for (size_t i = 0; i < sizeof lens / sizeof lens[0]; i++) {
            size_t s = 0, r = 0;
            if (!sipres_run(c, lens[i], &s, &r)) continue;
            runs++;
            stack_total += s;
            reg_total += r;
            if (verbose) fprintf(stderr, "siphash residue c=%d len=%zu: stack %zu, registers %zu\n", c, lens[i], s, r);
        }
    if (verbose) fprintf(stderr, "siphash residue total over %d hashes: stack %zu, registers %zu (registers %s)\n",
                         runs, stack_total, reg_total, sipres_regs_captured ? "captured" : "not captured on this platform");
    CHECK(runs == 10);
    CHECK(stack_total == 0);
    CHECK(reg_total == 0);
}

static size_t secret_scratch_wipe_calls;
static size_t secret_scratch_wipe_last_len;
static int secret_scratch_wipe_clean;

static void observe_secret_scratch_wipe(const void *memory, size_t n) {
    const volatile unsigned char *bytes = (const volatile unsigned char *)memory;
    for (size_t i = 0; i < n; i++) if (bytes[i] != 0) secret_scratch_wipe_clean = 0;
    secret_scratch_wipe_last_len = n;
    secret_scratch_wipe_calls++;
}

static void test_secret_scratch_lifecycle(void) {
    CapSecretScratch scratch = {0};
    secret_scratch_wipe_calls = 0;
    secret_scratch_wipe_clean = 1;
    cap_secret_scratch_test_wipe_hook = observe_secret_scratch_wipe;

    CHECK(cap_secret_scratch_init(&scratch, 97));
    CHECK(scratch.active && scratch.data != NULL && scratch.len == 97);
    memset(scratch.data, 0xa5, scratch.len);
    CHECK(!cap_secret_scratch_init(&scratch, 8));
    cap_secret_scratch_destroy(&scratch);
    CHECK(!scratch.active && scratch.data == NULL && scratch.len == 0);
    CHECK(secret_scratch_wipe_calls == 1 && secret_scratch_wipe_clean);
    cap_secret_scratch_destroy(&scratch); /* repeated destroy is a no-op */
    CHECK(secret_scratch_wipe_calls == 1);

    CHECK(cap_secret_scratch_init(&scratch, 0));
    CHECK(scratch.active && scratch.data == NULL && scratch.len == 0);
    cap_secret_scratch_destroy(&scratch);
    CHECK(!scratch.active && secret_scratch_wipe_calls == 1);
    cap_secret_scratch_destroy(&scratch);
    CHECK(secret_scratch_wipe_calls == 1);

    CHECK(!cap_secret_scratch_init(NULL, 8));
    CHECK(!cap_secret_scratch_init(&scratch, CAP_MAX_LEN + (size_t)1));
    cap_secret_scratch_test_wipe_hook = NULL;
}

#if defined(__linux__)
/* cap_cmsg_next() (the control-message walk in display_receive()) on hand-made buffers: the
   kernel's own messages never reach its refusals, so each is driven here. */
static void test_cmsg_next(void) {
    union { struct cmsghdr align; unsigned char b[256]; } buf;
    struct msghdr m;
    memset(&buf, 0, sizeof buf);
    memset(&m, 0, sizeof m);
    m.msg_control = buf.b;
    size_t one = CMSG_SPACE(sizeof(int));
    struct cmsghdr *a = (struct cmsghdr *)(void *)buf.b;
    /* Two well-formed messages: the second is found, and nothing follows it. */
    m.msg_controllen = 2 * one;
    a->cmsg_len = CMSG_LEN(sizeof(int));
    struct cmsghdr *b = (struct cmsghdr *)(void *)(buf.b + one);
    b->cmsg_len = CMSG_LEN(sizeof(int));
    CHECK(cap_cmsg_next(&m, a) == b);
    CHECK(cap_cmsg_next(&m, b) == NULL);
    /* A length shorter than a header ends the walk. */
    a->cmsg_len = sizeof(struct cmsghdr) - 1;
    CHECK(cap_cmsg_next(&m, a) == NULL);
    /* Room after the first message for less than a header. */
    a->cmsg_len = CMSG_LEN(sizeof(int));
    m.msg_controllen = one + sizeof(struct cmsghdr) - 1;
    CHECK(cap_cmsg_next(&m, a) == NULL);
    /* A next message claiming more than the buffer holds. */
    m.msg_controllen = 2 * one;
    b->cmsg_len = 3 * one;
    CHECK(cap_cmsg_next(&m, a) == NULL);
}
#endif

static void test_validators(void) {
    int64_t *v;
    v = cap_validate_int(CAP_LIT("9223372036854775807", 19)); CHECK(v && *v == INT64_MAX);
    v = cap_validate_int(CAP_LIT("-9223372036854775808", 20)); CHECK(v && *v == INT64_MIN);
    CHECK(cap_validate_int(CAP_LIT("9223372036854775808", 19)) == NULL);
    CHECK(cap_validate_int(CAP_LIT("-9223372036854775809", 20)) == NULL);
    CHECK(cap_validate_int(CAP_LIT("", 0)) == NULL);
    CHECK(cap_validate_int(CAP_LIT("-", 1)) == NULL);
    CHECK(cap_validate_int(CAP_LIT("+1", 2)) == NULL);
    CHECK(cap_validate_int(CAP_LIT("1 ", 2)) == NULL);
    CHECK(cap_validate_int(CAP_LIT("0x10", 4)) == NULL);
    /* canonical decimal only (CWE-1389): "0" is accepted, but no leading zeros and no "-0" */
    v = cap_validate_int(CAP_LIT("0", 1)); CHECK(v && *v == 0);
    CHECK(cap_validate_int(CAP_LIT("-0", 2)) == NULL);
    CHECK(cap_validate_int(CAP_LIT("010", 3)) == NULL);
    CHECK(cap_validate_int(CAP_LIT("00", 2)) == NULL);
    CHECK(cap_validate_int(CAP_LIT("-010", 4)) == NULL);
    v = cap_validate_int(CAP_LIT("100", 3)); CHECK(v && *v == 100);
    v = cap_validate_int(CAP_LIT("-10", 3)); CHECK(v && *v == -10);
    CHECK(cap_validate_ident(CAP_LIT("_a9", 3)) != NULL);
    CHECK(cap_validate_ident(CAP_LIT("9a", 2)) == NULL);
    CHECK(cap_validate_ident(CAP_LIT("a-b", 3)) == NULL);
    CHECK(cap_validate_ident(CAP_LIT("", 0)) == NULL);
    CHECK(cap_validate_ident(cap_str_new("a\0b", 3)) == NULL);
    char longid[300]; memset(longid, 'x', 300);
    CHECK(cap_validate_ident(cap_str_new(longid, 256)) == NULL);
    CHECK(cap_validate_ident(cap_str_new(longid, 255)) != NULL);
}

static void test_escapers(void) {
    CHECK(strcmp(cap_escape_html(CAP_LIT("<a href=\"x\">'&'</a>", 19))->data,
                 "&lt;a href=&quot;x&quot;&gt;&#39;&amp;&#39;&lt;/a&gt;") == 0);
    CHECK(strcmp(cap_escape_log(cap_str_new("a\nb\r\x1b[31m\x7f", 10))->data, "a\\x0ab\\x0d\\x1b[31m\\x7f") == 0);
    CHECK(strcmp(cap_escape_c(CAP_LIT("?\?=", 3))->data, "\\?\\?=") == 0);   /* no trigraphs */
    /* every byte value survives escape_c; checked end to end by tests/unit/escape_roundtrip.sh */
    char all[256];
    for (int i = 0; i < 256; i++) all[i] = (char)i;
    CapStr *e = cap_escape_c(cap_str_new(all, 256));
    for (int64_t i = 0; i < e->len; i++) {
        unsigned char c = (unsigned char)e->data[i];
        CHECK(c >= 32 && c < 127);
        if (c == '"') CHECK(i > 0 && e->data[i - 1] == '\\');
    }
}

static bool str_is(CapStr *s, const char *want, int64_t n) {
    return s && s->len == n && memcmp(s->data, want, (size_t)n) == 0;
}

/* escape_log(): text survives, anything that could forge or disguise a log line does not. */
static void test_escape_log(void) {
    struct { const char *in; int n; const char *out; } cases[] = {
        {"plain text", 10, "plain text"},
        {"caf\xc3\xa9 \xe4\xb8\xad\xe6\x96\x87 \xf0\x9f\x9a\xa2", 17, "caf\xc3\xa9 \xe4\xb8\xad\xe6\x96\x87 \xf0\x9f\x9a\xa2"},  /* é 中文 🚢 */
        {"a\nb", 3, "a\\x0ab"},
        {"\x1b[31m", 5, "\\x1b[31m"},
        {"\xc2\x9b" "31m", 5, "\\xc2\\x9b31m"},                     /* U+009B: C1 CSI */
        {"\x9b" "31m", 4, "\\x9b31m"},                              /* raw 8-bit CSI */
        {"user \xe2\x80\xae" "nimda", 13, "user \\xe2\\x80\\xaenimda"}, /* U+202E: right-to-left override */
        {"\xe2\x81\xa6x", 4, "\\xe2\\x81\\xa6x"},                     /* U+2066 */
        {"a\xe2\x80\xa8" "b", 5, "a\\xe2\\x80\\xa8b"},                 /* U+2028: line separator */
        {"\xef\xbb\xbf" "x", 4, "\\xef\\xbb\\xbfx"},                     /* byte-order mark */
        {"\xff", 1, "\\xff"},                                        /* never valid */
        {"\xc0\xaf", 2, "\\xc0\\xaf"},                                /* overlong '/' */
        {"\xed\xa0\x80", 3, "\\xed\\xa0\\x80"},                        /* surrogate */
        {"\xf4\x90\x80\x80", 4, "\\xf4\\x90\\x80\\x80"},                /* beyond U+10FFFF */
        {"ok\xe2\x80", 4, "ok\\xe2\\x80"},                              /* truncated at the end */
        {"\xe2\x28\xa1", 3, "\\xe2(\\xa1"},                           /* bad continuation */
        {"\x7f\x00", 2, "\\x7f\\x00"},
    };
    for (size_t i = 0; i < sizeof cases / sizeof *cases; i++) {
        CapStr *e = cap_escape_log(cap_str_new(cases[i].in, cases[i].n));
        CHECK(strcmp(e->data, cases[i].out) == 0);
        if (strcmp(e->data, cases[i].out) != 0) fprintf(stderr, "  escape_log case %zu gave %s\n", i, e->data);
    }
    /* every 1- and 2-byte input: the result never contains a control byte, a raw byte
       0x80-0x9F that is not inside a kept sequence, or an escape of printable ASCII */
    for (int a = 0; a < 256; a++) {
        for (int b = 0; b < 256; b++) {
            char in[2] = {(char)a, (char)b};
            CapStr *e = cap_escape_log(cap_str_new(in, 2));
            for (int64_t k = 0; k < e->len; k++) {
                unsigned char c = (unsigned char)e->data[k];
                CHECK(c >= 32 && c != 127);
                if (c == 0xC2 && k + 1 < e->len) CHECK((unsigned char)e->data[k + 1] > 0x9F);
            }
        }
    }
}

/* validate_path(): relative paths of safe segments only (CWE-22, CWE-158), each naming exactly the
   file it spells on every target (CWE-32, CWE-33, CWE-42, CWE-43, CWE-66, CWE-67, CWE-72). */
static void test_paths(void) {
    const char *good[] = {"a", "dir/file.txt", "a-b_c.d", "x/y/z", "a..b", ".hidden", "v1.2.3/notes", "file...name",
                          "CONSOLE", "con1", "COM", "COMA", "LPT10", "nul_", "a.con", "x/.h.txt",
                          /* Unicode names (SINK-TYPES-PATHS-V0.1, D4): an inner space, punctuation, NFC */
                          "a b", "~root", "a;b", "$HOME", "caf\xc3\xa9"};
    for (size_t i = 0; i < sizeof good / sizeof *good; i++) {
        CapStr *in = cap_str_new(good[i], (int64_t)strlen(good[i]));
        CHECK(str_is(cap_validate_path(in), good[i], in->len));
    }
    const char *bad[] = {"", "/etc/passwd", "..", ".", "../x", "a/../b", "a/..", "a/./b", "./a", "a//b", "a/", "/",
                         "a\\b", "C:x", "a\nb", " a", "a ", "-x", "a/-x", "a*", "a?", "a|b", "<a>", "\"a",
                         /* not NFC, a format control (ZWJ), a C1 control, invalid UTF-8 (D4) */
                         "cafe\xcc\x81", "x\xe2\x80\x8dy", "x\xc2\x85", "x\xff",
                         /* all-dot and ".."-prefixed names (CWE-32, CWE-33) and the resource fork (CWE-72) */
                         "...", "....", "a/...", "..x", "file/..namedfork/rsrc", "..namedfork", "._file", "dir/._x",
                         /* trailing dots, which Windows strips (CWE-42, CWE-43) */
                         "file.", "file....", "dir./x",
                         /* Windows device names, in any case, with or without an extension (CWE-66, CWE-67) */
                         "CON", "con", "Prn", "aux.txt", "NUL.tar.gz", "COM1", "com0", "LPT9", "lpt3.log", "a/CON/b"};
    for (size_t i = 0; i < sizeof bad / sizeof *bad; i++) CHECK(cap_validate_path(cap_str_new(bad[i], (int64_t)strlen(bad[i]))) == NULL);
    CHECK(cap_validate_path(cap_str_new("a\0b", 3)) == NULL);
    /* a whole path is at most 4096 bytes, and each segment at most 255 */
    char longp[5000];
    memset(longp, 'p', sizeof longp);
    for (size_t i = 99; i < sizeof longp; i += 100) longp[i] = '/';
    CHECK(cap_validate_path(cap_str_new(longp, 4096)) != NULL);
    CHECK(cap_validate_path(cap_str_new(longp, 4097)) == NULL);
    memset(longp, 'q', 300);
    CHECK(cap_validate_path(cap_str_new(longp, 255)) != NULL);
    CHECK(cap_validate_path(cap_str_new(longp, 256)) == NULL);
}

/* validate_range(): an integer inside [lo, hi] (CWE-1284). */
static void test_ranges(void) {
    int64_t *v;
    v = cap_validate_range(CAP_LIT("5", 1), 1, 10); CHECK(v && *v == 5);
    v = cap_validate_range(CAP_LIT("1", 1), 1, 10); CHECK(v && *v == 1);
    v = cap_validate_range(CAP_LIT("10", 2), 1, 10); CHECK(v && *v == 10);
    CHECK(cap_validate_range(CAP_LIT("0", 1), 1, 10) == NULL);
    CHECK(cap_validate_range(CAP_LIT("11", 2), 1, 10) == NULL);
    CHECK(cap_validate_range(CAP_LIT("-1", 2), 0, 10) == NULL);
    CHECK(cap_validate_range(CAP_LIT("5", 1), 10, 1) == NULL);       /* empty range */
    CHECK(cap_validate_range(CAP_LIT("x", 1), 0, 10) == NULL);
    CHECK(cap_validate_range(CAP_LIT("99999999999999999999", 20), INT64_MIN, INT64_MAX) == NULL);
    v = cap_validate_range(CAP_LIT("-9223372036854775808", 20), INT64_MIN, INT64_MAX); CHECK(v && *v == INT64_MIN);
}

/* escape_csv(): one quoted field; formula prefixes neutralised (CWE-1236). */
static void test_csv(void) {
    CHECK(str_is(cap_escape_csv(CAP_LIT("abc", 3)), "\"abc\"", 5));
    CHECK(str_is(cap_escape_csv(CAP_LIT("", 0)), "\"\"", 2));
    CHECK(str_is(cap_escape_csv(CAP_LIT("say \"hi\"", 8)), "\"say \"\"hi\"\"\"", 12));
    CHECK(str_is(cap_escape_csv(CAP_LIT("a,b\nc", 5)), "\"a,b\nc\"", 7));
    const char *formulas[] = {"=SUM(A1)", "+1", "-1", "@cmd", "\tx", "\rx"};
    for (size_t i = 0; i < sizeof formulas / sizeof *formulas; i++) {
        size_t n = strlen(formulas[i]);
        CapStr *e = cap_escape_csv(cap_str_new(formulas[i], (int64_t)n));
        CHECK(e->len == (int64_t)n + 3 && e->data[0] == '"' && e->data[1] == '\'' && memcmp(e->data + 2, formulas[i], n) == 0);
    }
    CHECK(str_is(cap_escape_csv(CAP_LIT("a=b", 3)), "\"a=b\"", 5));   /* only a leading prefix matters */
    CHECK(str_is(cap_escape_csv(cap_str_new("\0=", 2)), "\"\0=\"", 4));
    CHECK(str_is(cap_escape_csv(CAP_LIT("\"=x", 3)), "\"\"\"=x\"", 6));
    /* Spreadsheet formula prefixes after leading spaces and in full-width form. */
    CHECK(str_is(cap_escape_csv(CAP_LIT(" =1+1", 5)), "\"' =1+1\"", 8));
    CHECK(str_is(cap_escape_csv(CAP_LIT("  @cmd", 6)), "\"'  @cmd\"", 9));
    const char fullwidth_equals[] = "\xEF\xBC\x9D" "1+1";
    CapStr *fw = cap_escape_csv(cap_str_new(fullwidth_equals, (int64_t)(sizeof fullwidth_equals - 1)));
    CHECK(fw->len == (int64_t)sizeof fullwidth_equals + 2 && fw->data[0] == '"' &&
        fw->data[1] == '\'' && memcmp(fw->data + 2, fullwidth_equals, sizeof fullwidth_equals - 1) == 0);
    const char fullwidth_plus[] = "\xEF\xBC\x8B" "1";
    fw = cap_escape_csv(cap_str_new(fullwidth_plus, (int64_t)(sizeof fullwidth_plus - 1)));
    CHECK(fw->data[1] == '\'');
    CHECK(str_is(cap_escape_csv(CAP_LIT("\n=1", 3)), "\"'\n=1\"", 6));

}

/* secret_eq(): constant-time comparison gives the right answer in every case. */
static void test_secret_eq(void) {
    CHECK(cap_secret_eq(CAP_LIT("hunter2", 7), CAP_LIT("hunter2", 7)));
    CHECK(!cap_secret_eq(CAP_LIT("hunter2", 7), CAP_LIT("hunter3", 7)));
    CHECK(!cap_secret_eq(CAP_LIT("hunter2", 7), CAP_LIT("Hunter2", 7)));
    CHECK(!cap_secret_eq(CAP_LIT("hunter2", 7), CAP_LIT("hunter", 6)));
    CHECK(!cap_secret_eq(CAP_LIT("hunter", 6), CAP_LIT("hunter2", 7)));
    CHECK(!cap_secret_eq(CAP_LIT("", 0), CAP_LIT("x", 1)));
    CHECK(cap_secret_eq(CAP_LIT("", 0), CAP_LIT("", 0)));
    CHECK(!cap_secret_eq(cap_str_new("a\0b", 3), cap_str_new("a\0c", 3)));
    CHECK(!cap_secret_eq(cap_str_new("a\0", 2), cap_str_new("a", 1)));
}

/* read_file(), write_file(), read_line(): every byte survives, and bad paths fail safely. */
static void test_files(void) {
    char dir[] = "/tmp/capstan-unit-XXXXXX";
    CHECK(mkdtemp(dir) != NULL);
    /* Files through a Directory (SINK-TYPES-PATHS-V0.1: no file operation takes a string). The
       directory is issued as the start directory, so the test changes into it and back. */
    int back = open(".", O_RDONLY | O_DIRECTORY | O_CLOEXEC);
    CHECK(back >= 0 && chdir(dir) == 0);
    CapHost *d = cap_host_start_directory(CAP_LIT("read,write,create,list", 22));
    CHECK(d != NULL && fchdir(back) == 0);
    close(back);
    CapStr *p = CAP_LIT("data.bin", 8);
    char all[256];
    for (int i = 0; i < 256; i++) all[i] = (char)i;
    CHECK(cap_dir_write(d, p, cap_str_new(all, 256)) == 0);
    CHECK(str_is(cap_dir_read(d, p, 256, 0), all, 256));
    CHECK(cap_dir_read(d, p, 255, 0) == NULL && cap_dir_error(d) == CAP_HE_LIMIT_EXCEEDED);
    CHECK(cap_dir_write(d, p, CAP_LIT("", 0)) == 0);
    CHECK(str_is(cap_dir_read(d, p, 256, 0), "", 0));
    /* larger than the read chunk, so the buffer must grow */
    char *big = (char *)malloc(300000);
    for (int i = 0; i < 300000; i++) big[i] = (char)(i * 7);
    CHECK(cap_dir_write(d, p, cap_str_new(big, 300000)) == 0);
    CHECK(str_is(cap_dir_read(d, p, 300000, 0), big, 300000));
    free(big);
    CHECK(cap_dir_make(d, CAP_LIT("sub", 3)) == 0);
    CHECK(cap_dir_read(d, CAP_LIT("sub", 3), 10, 0) == NULL && cap_dir_error(d) == CAP_HE_FS_NOT_REGULAR);
    CHECK(cap_dir_read(d, CAP_LIT("missing", 7), 10, 0) == NULL && cap_dir_error(d) == CAP_HE_FS_NOT_FOUND);
    /* The second line behind the RelPath type: the runtime refuses, before any system call, the
       names no RelPath can hold, for every operation. */
    const char *bad[] = {"../x", "/x", "a//b", ".", "", "a/./b", "x/..", "a\0b"};
    const int64_t bad_len[] = {4, 2, 4, 1, 0, 5, 4, 3};
    for (int k = 0; k < 8; k++) {
        CapStr *r = cap_str_new(bad[k], bad_len[k]);
        CHECK(cap_dir_read(d, r, 10, 0) == NULL && cap_dir_error(d) == CAP_HE_INVALID_ARGUMENT);
        CHECK(cap_dir_write(d, r, CAP_LIT("x", 1)) == CAP_HE_INVALID_ARGUMENT);
        CHECK(cap_dir_create(d, r, CAP_LIT("x", 1)) == CAP_HE_INVALID_ARGUMENT);
        CHECK(cap_dir_make(d, r) == CAP_HE_INVALID_ARGUMENT);
        CHECK(cap_dir_remove(d, r) == CAP_HE_INVALID_ARGUMENT);
        CHECK(cap_dir_sub(d, r, CAP_LIT("read", 4)) == NULL && cap_dir_error(d) == CAP_HE_INVALID_ARGUMENT);
        if (bad_len[k] > 0) CHECK(cap_dir_list(d, r, 10, 0) == NULL && cap_dir_error(d) == CAP_HE_INVALID_ARGUMENT);
    }
    CHECK(cap_dir_remove(d, p) == 0);
    cap_host_close(d);
    /* read_line(): from a file standing in for standard input */
    char in[256];
    snprintf(in, sizeof in, "%s/stdin.txt", dir);
    FILE *f = fopen(in, "wb");
    fwrite("ab\0cd\n\nx\r\n", 1, 10, f);
    for (int i = 0; i < 10000; i++) fputc('L', f);
    fwrite("\nlast", 1, 5, f);
    fclose(f);
    CHECK(freopen(in, "rb", stdin) != NULL);
    CHECK(str_is(cap_read_line(), "ab\0cd", 5));
    CHECK(str_is(cap_read_line(), "", 0));
    CHECK(str_is(cap_read_line(), "x\r", 2));
    CapStr *longl = cap_read_line();
    CHECK(longl && longl->len == 10000 && longl->data[0] == 'L' && longl->data[9999] == 'L');
    CHECK(str_is(cap_read_line(), "last", 4)); /* EOF without a trailing newline */
    CHECK(cap_read_line() == NULL);
    CHECK(cap_read_line() == NULL);

    /* The source-level limit is passed through to the runtime. */
    f = fopen(in, "wb");
    fwrite("abc\n", 1, 4, f);
    fclose(f);
    CHECK(freopen(in, "rb", stdin) != NULL);
    CHECK(str_is(cap_read_line_max(3, 0), "abc", 3));
    CHECK(cap_read_line_max(3, 0) == NULL);

    /* Exactly the configured maximum is accepted, and the next line remains intact. */
    f = fopen(in, "wb");
    char line_chunk[4096];
    memset(line_chunk, 'Q', sizeof line_chunk);
    for (int i = 0; i < CAP_READ_LINE_MAX / (int64_t)sizeof line_chunk; i++)
        CHECK(fwrite(line_chunk, 1, sizeof line_chunk, f) == sizeof line_chunk);
    fwrite("\nnext\n", 1, 6, f);
    fclose(f);
    CHECK(freopen(in, "rb", stdin) != NULL);
    CapStr *at_limit = cap_read_line();
    CHECK(at_limit && at_limit->len == CAP_READ_LINE_MAX &&
          at_limit->data[0] == 'Q' && at_limit->data[CAP_READ_LINE_MAX - 1] == 'Q');
    CHECK(str_is(cap_read_line(), "next", 4));
    CHECK(cap_read_line() == NULL);

    /* One byte over the limit fails closed without growing the buffer further. */
    f = fopen(in, "wb");
    for (int i = 0; i < CAP_READ_LINE_MAX / (int64_t)sizeof line_chunk; i++)
        CHECK(fwrite(line_chunk, 1, sizeof line_chunk, f) == sizeof line_chunk);
    fputc('X', f);
    fclose(f);
    CHECK(freopen(in, "rb", stdin) != NULL);
    int old_test_mode = cap_worker.test_mode;
    cap_worker.test_mode = 1;
    int rejected = setjmp(cap_worker.test_jmp) != 0;
    if (!rejected) (void)cap_read_line();
    cap_worker.test_mode = old_test_mode;
    CHECK(rejected);
    CHECK(cap_read_line() == NULL);
    remove(in);
    char sub[300];
    snprintf(sub, sizeof sub, "%s/sub", dir);
    rmdir(sub);
    rmdir(dir);
}

static int expect_runtime_panic(void (*fn)(void));
static void trigger_negative_string_length(void) {
    (void)cap_str_new(NULL, -1);
}
static void trigger_null_string_source(void) {
    (void)cap_str_new(NULL, 1);
}
static void trigger_negative_permanent_string_length(void) {
    (void)cap_str_perm(NULL, -1);
}
static void trigger_string_expansion_overflow(void) {
    (void)cap_rt_checked_string_bytes(INT64_MAX, 6, 1, 0);
}
static void trigger_escape_length_overflow(void) {
    CapStr forged = {.len = INT64_MAX};
    (void)cap_escape_html(&forged);
}
static void trigger_concat_invalid_operand(void) {
    CapStr bad = {.len = -1};
    CapStr good = {.len = 1};
    (void)cap_str_concat(&bad, &good, 0);
}
static void trigger_join_invalid_collection(void) {
    CapList parts = {.len = 2, .cap = 1, .items = NULL};
    (void)cap_join(&parts, CAP_LIT("", 0), 0);
}
static void test_string_allocation_bounds(void) {
    CHECK(expect_runtime_panic(trigger_negative_string_length));
    CHECK(expect_runtime_panic(trigger_null_string_source));
    CHECK(expect_runtime_panic(trigger_negative_permanent_string_length));
    CHECK(expect_runtime_panic(trigger_string_expansion_overflow));
    CHECK(expect_runtime_panic(trigger_escape_length_overflow));
    CHECK(expect_runtime_panic(trigger_concat_invalid_operand));
    CHECK(expect_runtime_panic(trigger_join_invalid_collection));
    size_t max_plain = CAP_MAX_LEN - sizeof(CapStr) - 1;
    CHECK(cap_rt_checked_string_bytes((int64_t)max_plain, 1, 1, 0) == CAP_MAX_LEN);
    size_t max_html = (CAP_MAX_LEN - sizeof(CapStr) - 1) / 6;
    CHECK(cap_rt_checked_string_bytes((int64_t)max_html, 6, 1, 0) ==
          sizeof(CapStr) + max_html * 6 + 1);
    CapStr *plain = cap_str_new("abc", 3);
    CHECK(plain->len == 3 && memcmp(plain->data, "abc", 3) == 0);
}

/* Shifts and wrapping arithmetic at the edges of the 64-bit range (no panics here;
   the stops are covered by tests/runtime/shift_*.cap). */
static int expect_runtime_panic(void (*fn)(void));
static void trigger_gc_add_overflow(void) {
    (void)cap_gc_checked_add(SIZE_MAX, 1);
}
static void trigger_gc_mul_overflow(void) {
    (void)cap_gc_checked_mul(SIZE_MAX, 2);
}
static void trigger_gc_capacity_overflow(void) {
    (void)cap_gc_next_capacity(0, SIZE_MAX, 8, sizeof(CapLarge));
}
static void trigger_gc_heap_invariant(void) {
    (void)cap_gc_heap_would_exceed(&cap_gc, 0);
}
static void trigger_full_page_table_lookup(void) {
    (void)cap_gc_page_of(&cap_gc, (uintptr_t)0x30000);
}
static void trigger_null_registered_root(void) {
    cap_gc_root(NULL);
}
static void trigger_full_page_table_insert(void) {
    CapPage pg = {.base = (char *)(uintptr_t)0x30000};
    cap_gc_ptab_insert(&cap_gc, &pg);
}
static void trigger_null_page_table_insert(void) {
    cap_gc_ptab_insert(&cap_gc, NULL);
}
static void trigger_duplicate_page_table_insert(void) {
    CapPage duplicate = {.base = (char *)(uintptr_t)0x10000};
    cap_gc_ptab_insert(&cap_gc, &duplicate);
}
static void trigger_bad_heap_limit_suffix(void) {
    (void)cap_gc_parse_heap_limit("12MB");
}
static void trigger_heap_limit_shift_overflow(void) {
    (void)cap_gc_parse_heap_limit("18446744073709551615G");
}
static void trigger_negative_heap_limit(void) {
    (void)cap_gc_parse_heap_limit("-1");
}
static void trigger_signed_heap_limit(void) {
    (void)cap_gc_parse_heap_limit(" -1");
}
static void trigger_plus_heap_limit(void) {
    (void)cap_gc_parse_heap_limit("+1");
}
static void test_gc_allocator_arithmetic(void) {
    CHECK(expect_runtime_panic(trigger_gc_add_overflow));
    CHECK(expect_runtime_panic(trigger_gc_mul_overflow));
    CHECK(expect_runtime_panic(trigger_gc_capacity_overflow));
    CHECK(expect_runtime_panic(trigger_bad_heap_limit_suffix));
    CHECK(expect_runtime_panic(trigger_heap_limit_shift_overflow));
    CHECK(expect_runtime_panic(trigger_negative_heap_limit));
    CHECK(expect_runtime_panic(trigger_signed_heap_limit));
    CHECK(expect_runtime_panic(trigger_plus_heap_limit));
    /* The size-class table gives, for every small size, the class a search finds. */
    for (size_t n = 1; n <= cap_class_size[CAP_NCLASS - 1]; n++) {
        int searched = 0;
        while (cap_class_size[searched] < n) searched++;
        CHECK(cap_class_of[(n + 15) >> 4] == searched);
    }
    /* The slot index by multiplication equals the index by division, for every offset. */
    for (int c = 0; c < CAP_NCLASS; c++) {
        uint32_t d = cap_class_size[c], m = cap_gc_inverse(d);
        int same = 1;
        for (uint32_t x = 0; x < CAP_PAGE_SIZE; x++)
            if ((uint32_t)(((uint64_t)x * m) >> 32) != x / d) same = 0;
        CHECK(same);
    }
    CHECK(cap_gc_parse_heap_limit("128K") == ((size_t)128 << 10));
    CHECK(cap_gc_parse_heap_limit("0") == 0);
    CHECK(cap_gc_effective_heap_limit(cap_gc_parse_heap_limit("0")) == CAP_MAX_LEN);
    CHECK(cap_gc_effective_heap_limit((size_t)CAP_MAX_LEN + 1) == CAP_MAX_LEN);
    CHECK(cap_gc_effective_heap_limit((size_t)128 << 20) == ((size_t)128 << 20));
    CHECK(cap_gc_parse_heap_limit("1G") == ((size_t)1 << 30));
    CHECK(cap_gc_physical_heap_limit(1024, 4096) == ((size_t)3 << 20));
    CHECK(cap_gc_physical_heap_limit(SIZE_MAX, 4096) == CAP_MAX_LEN);
    CHECK(cap_gc_physical_heap_limit(0, 4096) == ((size_t)1 << 34));
    size_t saved_heap = cap_gc.heap, saved_limit = cap_gc.max_heap;
    cap_gc.heap = 100;
    cap_gc.max_heap = 101;
    CHECK(!cap_gc_heap_would_exceed(&cap_gc, 1));
    CHECK(cap_gc_heap_would_exceed(&cap_gc, 2));
    cap_gc.heap = 1;
    cap_gc.max_heap = 0;
    CHECK(!cap_gc_heap_would_exceed(&cap_gc, SIZE_MAX));
    cap_gc.heap = 100;
    cap_gc.max_heap = 99;
    CHECK(expect_runtime_panic(trigger_gc_heap_invariant));
    cap_gc.heap = saved_heap;
    cap_gc.max_heap = saved_limit;
    CHECK(cap_gc_saturating_add(SIZE_MAX - 1, 2) == SIZE_MAX);
    CHECK(cap_gc_next_capacity(64, 128, 64, sizeof(CapPage *)) == 128);
    CHECK(expect_runtime_panic(trigger_null_registered_root));
    CHECK(expect_runtime_panic(trigger_null_page_table_insert));
    {
        size_t saved_cap = cap_gc.ptab_cap, saved_pages = cap_gc.npages;
        cap_gc.ptab_cap = 0; cap_gc.npages = 1;
        CHECK(expect_runtime_panic(trigger_full_page_table_insert));
        cap_gc.ptab_cap = saved_cap; cap_gc.npages = saved_pages;
    }
    {
        CapPage **saved_table = cap_gc.ptab;
        size_t saved_cap = cap_gc.ptab_cap;
        cap_gc.ptab = NULL; cap_gc.ptab_cap = 2;
        CHECK(expect_runtime_panic(trigger_full_page_table_lookup));
        cap_gc.ptab = saved_table; cap_gc.ptab_cap = saved_cap;
    }
    {
        CapPage existing = {.base = (char *)(uintptr_t)0x10000};
        CapPage *table[4] = {&existing, NULL, NULL, NULL};
        CapPage **saved_table = cap_gc.ptab;
        size_t saved_cap = cap_gc.ptab_cap, saved_pages = cap_gc.npages;
        cap_gc.ptab = table; cap_gc.ptab_cap = 4; cap_gc.npages = 1;
        CHECK(expect_runtime_panic(trigger_duplicate_page_table_insert));
        cap_gc.ptab = saved_table; cap_gc.ptab_cap = saved_cap; cap_gc.npages = saved_pages;
    }
    {
        CapPage first = {.base = (char *)(uintptr_t)0x10000};
        CapPage second = {.base = (char *)(uintptr_t)0x20000};
        CapPage *full_table[2] = {&first, &second};
        CapPage **saved_table = cap_gc.ptab;
        size_t saved_cap = cap_gc.ptab_cap, saved_pages = cap_gc.npages;
        cap_gc.ptab = full_table; cap_gc.ptab_cap = 2; cap_gc.npages = 0;
        CHECK(expect_runtime_panic(trigger_full_page_table_lookup));
        CHECK(expect_runtime_panic(trigger_full_page_table_insert));
        cap_gc.ptab = saved_table; cap_gc.ptab_cap = saved_cap; cap_gc.npages = saved_pages;
    }
}

static void test_bitwise(void) {
    CHECK(cap_as_signed(0) == 0 && cap_as_signed(UINT64_MAX) == -1);
    CHECK(cap_as_signed((uint64_t)INT64_MAX) == INT64_MAX && cap_as_signed((uint64_t)INT64_MAX + 1) == INT64_MIN);
    CHECK(cap_shl(1, 62, 0) == (int64_t)1 << 62 && cap_shl(-1, 63, 0) == INT64_MIN && cap_shl(0, 63, 0) == 0);
    CHECK(cap_shl(-3, 61, 0) == -3 * ((int64_t)1 << 61));
    CHECK(cap_sar(INT64_MIN, 63, 0) == -1 && cap_sar(-1, 1, 0) == -1 && cap_sar(-16, 2, 0) == -4 && cap_sar(INT64_MAX, 62, 0) == 1);
    CHECK(cap_sar(-7, 1, 0) == -4);                                 /* rounds toward minus infinity */
    CHECK(cap_shr(-1, 0, 0) == -1 && cap_shr(-1, 1, 0) == INT64_MAX && cap_shr(-1, 63, 0) == 1 && cap_shr(INT64_MIN, 63, 0) == 1);
    CHECK(cap_wrapping_add(INT64_MAX, 1) == INT64_MIN && cap_wrapping_sub(INT64_MIN, 1) == INT64_MAX);
    CHECK(cap_wrapping_mul(INT64_MIN, -1) == INT64_MIN && cap_wrapping_mul(0x100000000LL, 0x100000000LL) == 0);
    CHECK(cap_wrapping_shl(3, 63, 0) == INT64_MIN && cap_wrapping_shl(-1, 63, 0) == INT64_MIN);
    CHECK(cap_shl_proved(5, 3, 0) == 40 && cap_sar_proved(-9, 1, 0) == -5 && cap_shr_proved(-2, 63, 0) == 1);
}

/* Keep the longjmp target in its own frame for deterministic failure tests. */
__attribute__((noinline)) static int expect_runtime_panic(void (*fn)(void)) {
    cap_worker.test_mode = 1;
    if (setjmp(cap_worker.test_jmp) == 0) {
        fn();
        cap_worker.test_mode = 0;
        return 0;
    }
    cap_worker.test_mode = 0;
    return 1;
}

static void trigger_unreachable(void) { cap_unreachable(0); }

/* A boolean list popped empty and popped back to empty; and the impossible-match stop. */
static void test_blist_pop_and_unreachable(void) {
    CapBList *b = cap_blist_new();
    CHECK(cap_blist_pop(b) == NULL);
    cap_blist_push(b, true);
    cap_blist_push(b, false);
    int64_t *v = cap_blist_pop(b);
    CHECK(v && *v == 0 && b->len == 1);
    v = cap_blist_pop(b);
    CHECK(v && *v == 1 && b->len == 0);
    CHECK(cap_blist_pop(b) == NULL);
    CHECK(expect_runtime_panic(trigger_unreachable));
}

static void trigger_dir_list_zero(void) { (void)cap_dir_list(NULL, CAP_LIT("", 0), 0, 0); }
static void trigger_dir_list_huge(void) { (void)cap_dir_list(NULL, CAP_LIT("", 0), (int64_t)CAP_FS_MAX_LIST + 1, 0); }

/* Every errno class the network runtime names, and dir_list()'s limit refused before the
   directory is touched. */
static void test_net_errno_and_list_limit(void) {
    CHECK(cap_net_errno(ECONNREFUSED) == CAP_NET_REFUSED);
    CHECK(cap_net_errno(ENETUNREACH) == CAP_NET_UNREACHABLE && cap_net_errno(EHOSTUNREACH) == CAP_NET_UNREACHABLE);
    CHECK(cap_net_errno(ETIMEDOUT) == CAP_HE_TIMED_OUT);
    CHECK(cap_net_errno(ECONNRESET) == CAP_HE_PEER_CLOSED && cap_net_errno(EPIPE) == CAP_HE_PEER_CLOSED);
    CHECK(cap_net_errno(EACCES) == CAP_HE_PERMISSION_DENIED && cap_net_errno(EPERM) == CAP_HE_PERMISSION_DENIED);
    CHECK(cap_net_errno(EAFNOSUPPORT) == CAP_HE_UNSUPPORTED && cap_net_errno(ENOSYS) == CAP_HE_UNSUPPORTED);
    CHECK(cap_net_errno(ENOMEM) == CAP_HE_RESOURCE_EXHAUSTED && cap_net_errno(EMFILE) == CAP_HE_RESOURCE_EXHAUSTED);
    CHECK(cap_net_errno(EADDRNOTAVAIL) == CAP_HE_RESOURCE_EXHAUSTED);
    CHECK(cap_net_errno(EMSGSIZE) == CAP_HE_LIMIT_EXCEEDED);
    CHECK(cap_net_errno(EIO) == CAP_HE_PLATFORM_FAILURE);
    CHECK(expect_runtime_panic(trigger_dir_list_zero));
    CHECK(expect_runtime_panic(trigger_dir_list_huge));
}

static void trigger_bad_growth(void) {
    (void)cap_rt_growth_capacity(0, INT64_MAX, 8, sizeof(CapVal), 0, 0);
}
static void trigger_bad_buffer_length(void) {
    CapBuf b = cap_buf_new(64);
    b.s->len = INT64_MAX - 1;
    b.cap = INT64_MAX;
    cap_buf_put(&b, "x", 1);
}
static void trigger_negative_buffer_append(void) {
    CapBuf b = cap_buf_new(64);
    cap_buf_put(&b, "x", -1);
}
static void trigger_oversized_initial_buffer(void) {
    (void)cap_buf_new(INT64_MAX);
}
static void trigger_negative_initial_buffer(void) {
    (void)cap_buf_new(-1);
}
static void trigger_non_power_of_two_map_index(void) {
    CapMap m = {0};
    m.index_cap = 3;
    (void)cap_map_find(&m, CAP_LIT("k", 1));
}
static void trigger_out_of_range_map_index_entry(void) {
    CapMap m = {0};
    CapStr *key = cap_str_new("k", 1);
    CapStr *keys[1] = {key};
    CapVal vals[1] = {{.i = 1}};
    int64_t index[2] = {2, 2};
    m.len = 1; m.cap = 1; m.keys = keys; m.vals = vals;
    m.index = index; m.index_cap = 2;
    (void)cap_map_find(&m, key);
}
static void trigger_full_map_index(void) {
    CapMap m = {0};
    CapStr *stored = cap_str_new("stored", 6);
    CapStr *missing = cap_str_new("missing", 7);
    CapStr *keys[1] = {stored};
    CapVal vals[1] = {{.i = 1}};
    int64_t index[2] = {1, 1};
    m.len = 1; m.cap = 1; m.keys = keys; m.vals = vals;
    m.index = index; m.index_cap = 2;
    (void)cap_map_find(&m, missing);
}
/* The same corruptions in maps whose every other invariant holds (entries in use, kept
   hashes), so that the index checks themselves are what stops the lookup. */
static void trigger_out_of_range_map_index_entry_in_valid_map(void) {
    CapMap m = {0};
    CapStr *key = cap_str_new("k", 1);
    CapStr *keys[1] = {key};
    CapVal vals[1] = {{.i = 1}};
    uint64_t hashes[1] = {cap_hash_str(key)};
    int64_t index[2] = {2, 2};
    m.len = 1; m.used = 1; m.cap = 1; m.keys = keys; m.vals = vals; m.hashes = hashes;
    m.index = index; m.index_cap = 2;
    (void)cap_map_find(&m, key);
}
static void trigger_full_map_index_in_valid_map(void) {
    CapMap m = {0};
    CapStr *stored = cap_str_new("stored", 6);
    CapStr *missing = cap_str_new("missing", 7);
    CapStr *keys[1] = {stored};
    CapVal vals[1] = {{.i = 1}};
    uint64_t hashes[1] = {cap_hash_str(stored)};
    int64_t index[2] = {1, 1};
    m.len = 1; m.used = 1; m.cap = 1; m.keys = keys; m.vals = vals; m.hashes = hashes;
    m.index = index; m.index_cap = 2;
    (void)cap_map_find(&m, missing);
}
/* An index with nothing but removed-entry markers has no empty slot either. */
static void trigger_map_index_all_removed(void) {
    CapMap m = {0};
    CapStr *keys[1] = {NULL};
    CapVal vals[1] = {{.i = 0}};
    uint64_t hashes[1] = {0};
    int64_t index[2] = {-1, -1};
    m.len = 0; m.used = 1; m.cap = 1; m.keys = keys; m.vals = vals; m.hashes = hashes;
    m.index = index; m.index_cap = 2;
    (void)cap_map_find(&m, CAP_LIT("k", 1));
}
static void trigger_map_more_live_than_used(void) {
    CapMap *m = cap_map_new();
    cap_map_set(m, CAP_LIT("a", 1), cap_vi(1));
    m->used = 0;
    (void)cap_map_find(m, CAP_LIT("a", 1));
}

/* Each map invariant broken on its own, in a map that is otherwise valid (two live
   entries): the check at the start of the operation must stop every one,
   whether the operation is a lookup, an update or an insertion. Since the checks became
   once per operation (docs/architecture/RUNTIME-PERFORMANCE-V04.md, section 3) these
   cases show that none was lost when the conditions were merged. The last two break the
   index entry that a probe for "a" meets first, which only a probe can find. */
static int map_breakage;
static int map_breakage_op;
static void trigger_broken_map_invariant(void) {
    CapMap *m = cap_map_new();
    cap_map_set(m, CAP_LIT("a", 1), cap_vi(1));
    cap_map_set(m, CAP_LIT("b", 1), cap_vi(2));
    switch (map_breakage) {
    case 0: m->len = -1; break;
    case 1: m->used = -1; break;
    case 2: m->cap = -1; break;
    case 3: m->len = m->used + 1; break;
    case 4: m->used = m->cap + 1; break;
    case 5: m->keys = NULL; break;
    case 6: m->vals = NULL; break;
    case 7: m->hashes = NULL; break;
    case 8: m->index_cap = -1; break;
    case 9: m->index_cap = INT64_MIN; break;
    case 10: m->index_cap = 6; break;
    case 11: m->index = NULL; break;
    case 12: m->index_cap = 2; break;                 /* used 2 > 2 / 2 */
    case 13: m->index_cap = 0; break;                 /* entries in use, no index */
    case 14: m->index[cap_hash_str(CAP_LIT("a", 1)) & (uint64_t)(m->index_cap - 1)] = -5; break;  /* below -1 */
    default: m->index[cap_hash_str(CAP_LIT("a", 1)) & (uint64_t)(m->index_cap - 1)] = 3; break;    /* beyond used */
    }
    if (map_breakage_op == 0) (void)cap_map_find(m, CAP_LIT("a", 1));
    else if (map_breakage_op == 1) cap_map_set(m, CAP_LIT("a", 1), cap_vi(3));
    else cap_map_set(m, CAP_LIT("c", 1), cap_vi(3));
}
static void test_map_invariants_once_per_operation(void) {
    for (map_breakage_op = 0; map_breakage_op < 3; map_breakage_op++)
        for (map_breakage = 0; map_breakage <= 15; map_breakage++) {
            /* Breakages 14 and 15 are in the index, met only by a probe through slot a. */
            if (map_breakage >= 14 && map_breakage_op == 2) continue;
            int stopped = expect_runtime_panic(trigger_broken_map_invariant);
            if (!stopped) fprintf(stderr, "map invariant %d not checked by operation %d\n", map_breakage, map_breakage_op);
            CHECK(stopped);
        }
}

/* A map probe (get-then-set with one hash and probe) is used only while it is current:
   same map object, same key object, no insertion, removal, compaction or re-indexing
   since. Every way of making it stale must give the same map as an ordinary set. */
static int64_t probe_get(CapMap *m, const char *k) {
    int64_t *v = cap_map_peek_i(m, cap_str_new(k, (int64_t)strlen(k)));
    return v ? *v : -1;
}
static void test_map_probe(void) {
    CapMapProbe p;
    CapMap *m = cap_map_new();
    CapStr *a = cap_str_new("a", 1), *b = cap_str_new("b", 1);
    /* miss, then insert through the probe */
    CHECK(cap_map_peek_i_probe(m, a, &p) == NULL);
    cap_map_set_probe(m, a, cap_vi(1), &p);
    CHECK(probe_get(m, "a") == 1 && m->len == 1);
    /* hit, then update through the probe */
    CHECK(*cap_map_peek_i_probe(m, a, &p) == 1);
    cap_map_set_probe(m, a, cap_vi(2), &p);
    CHECK(probe_get(m, "a") == 2 && m->len == 1);
    /* hit, then the key is removed: the probe's entry is dead and must not be written */
    CHECK(cap_map_peek_i_probe(m, a, &p) != NULL);
    CHECK(cap_map_remove(m, a));
    cap_map_set_probe(m, a, cap_vi(3), &p);
    CHECK(probe_get(m, "a") == 3 && m->len == 1);
    /* miss, then another key takes the slot the probe ended at */
    CHECK(cap_map_peek_i_probe(m, b, &p) == NULL);
    cap_map_set(m, b, cap_vi(9));
    cap_map_set_probe(m, b, cap_vi(4), &p);
    CHECK(probe_get(m, "b") == 4 && m->len == 2);
    /* miss, then the index is rebuilt by growth */
    CapStr *c = cap_str_new("c", 1);
    CHECK(cap_map_peek_i_probe(m, c, &p) == NULL);
    for (int i = 0; i < 100; i++) cap_map_set(m, cap_int_to_str(i), cap_vi(i));
    cap_map_set_probe(m, c, cap_vi(5), &p);
    CHECK(probe_get(m, "c") == 5 && m->len == 103);
    /* hit, then compaction moves the entry */
    CHECK(cap_map_peek_i_probe(m, c, &p) != NULL);
    for (int i = 0; i < 100; i++) CHECK(cap_map_remove(m, cap_int_to_str(i)));
    cap_map_set_probe(m, c, cap_vi(6), &p);
    CHECK(probe_get(m, "c") == 6 && probe_get(m, "a") == 3 && probe_get(m, "b") == 4 && m->len == 3);
    /* a different key object with the same text, and a different map: ordinary sets */
    CHECK(cap_map_peek_i_probe(m, c, &p) != NULL);
    cap_map_set_probe(m, cap_str_new("c", 1), cap_vi(7), &p);
    CHECK(probe_get(m, "c") == 7 && m->len == 3);
    CapMap *other = cap_map_new();
    cap_map_set_probe(other, c, cap_vi(8), &p);
    CHECK(probe_get(other, "c") == 8 && other->len == 1 && probe_get(m, "c") == 7);
    /* Differential: random lookups through probes with random changes in between, against
       the same operations on a second map with ordinary sets. */
    CapMap *x = cap_map_new(), *y = cap_map_new();
    CapStr *keys[40];
    for (int i = 0; i < 40; i++) keys[i] = cap_int_to_str(i * 7919);
    uint64_t r = 88172645463325252ULL;
    int same = 1;
    for (int step = 0; step < 200000 && same; step++) {
        r ^= r << 13; r ^= r >> 7; r ^= r << 17;
        CapStr *k = keys[r % 40], *k2 = keys[(r >> 8) % 40];
        int64_t *got = cap_map_peek_i_probe(x, k, &p);
        int64_t *want = cap_map_peek_i(y, k);
        same = (got == NULL) == (want == NULL) && (!got || *got == *want);
        int64_t nv = got ? *got + 1 : 1;
        switch ((r >> 16) % 6) {
        case 0: cap_map_set(x, k2, cap_vi(-1)); cap_map_set(y, k2, cap_vi(-1)); break;
        case 1: cap_map_remove(x, k2); cap_map_remove(y, k2); break;
        case 2: cap_map_remove(x, k); cap_map_remove(y, k); break;
        default: break;
        }
        cap_map_set_probe(x, k, cap_vi(nv), &p);
        cap_map_set(y, k, cap_vi(nv));
        same = same && x->len == y->len;
    }
    for (int i = 0; same && i < 40; i++) {
        int64_t *u = cap_map_peek_i(x, keys[i]), *v = cap_map_peek_i(y, keys[i]);
        same = (u == NULL) == (v == NULL) && (!u || *u == *v);
    }
    CHECK(same);
}

/* Removal leaves a dead entry (constant time) until half the entries are dead; then the
   live ones are moved down in order. Whatever the internal state, the keys come back in
   insertion order, and removing every key costs time linear in their number. */
__attribute__((noinline)) static void test_map_removal(void) {
    CapMap *m = cap_map_new();
    char name[32];
    for (int i = 0; i < 8; i++) { int n = snprintf(name, sizeof name, "k%d", i); cap_map_set(m, cap_str_new(name, n), cap_vi(i)); }
    CHECK(m->len == 8 && m->used == 8);
    CHECK(cap_map_remove(m, CAP_LIT("k2", 2)) && !cap_map_remove(m, CAP_LIT("k2", 2)));
    /* One dead entry of eight: it stays where it is, and its index slot is marked. */
    CHECK(m->len == 7 && m->used == 8 && m->keys[2] == NULL && m->vals[2].p == NULL);
    int marked = 0;
    for (int64_t s = 0; s < m->index_cap; s++) if (m->index[s] == -1) marked++;
    CHECK(marked == 1);
    CHECK(!cap_map_has(m, CAP_LIT("k2", 2)) && cap_map_has(m, CAP_LIT("k3", 2)) && cap_map_has(m, CAP_LIT("k7", 2)));
    CapList *keys = cap_map_keys(m);
    CHECK(keys->len == 7 && cap_str_eq((CapStr *)keys->items[2].p, CAP_LIT("k3", 2)));
    /* Set again: a new entry at the end, not the dead one revived. */
    cap_map_set(m, CAP_LIT("k2", 2), cap_vi(22));
    CHECK(m->len == 8 && m->used == 9 && cap_str_eq(m->keys[8], CAP_LIT("k2", 2)));
    int64_t index_cap = m->index_cap;
    /* Three more removals make four dead of nine, still under half; the fifth compacts. */
    CHECK(cap_map_remove(m, CAP_LIT("k0", 2)) && cap_map_remove(m, CAP_LIT("k1", 2)) && cap_map_remove(m, CAP_LIT("k3", 2)));
    CHECK(m->len == 5 && m->used == 9);
    CHECK(cap_map_remove(m, CAP_LIT("k4", 2)));
    CHECK(m->len == 4 && m->used == 4 && m->index_cap == index_cap);
    static const char *want[4] = {"k5", "k6", "k7", "k2"};
    marked = 0;
    for (int64_t s = 0; s < m->index_cap; s++) if (m->index[s] == -1) marked++;
    CHECK(marked == 0);
    for (int i = 0; i < 4; i++) CHECK(m->keys[i] && cap_str_eq(m->keys[i], cap_str_new(want[i], 2)));
    for (int i = 4; i < 9; i++) CHECK(m->keys[i] == NULL && m->vals[i].p == NULL);
    int64_t *v = cap_map_get_i(m, CAP_LIT("k2", 2));
    CHECK(v && *v == 22);
    /* The kept hash is the key's hash, through growth and compaction. */
    for (int64_t i = 0; i < m->used; i++) CHECK(m->hashes[i] == cap_hash_str(m->keys[i]));
    /* Emptying a large map key by key: 200,000 removals. Quadratic removal took minutes. */
    CapMap *big = cap_map_new();
    for (int i = 0; i < 200000; i++) cap_map_set(big, cap_int_to_str(i), cap_vi(i));
    int removed = 0;
    for (int i = 0; i < 200000; i += 2) removed += cap_map_remove(big, cap_int_to_str(i));
    CHECK(removed == 100000 && big->len == 100000 && big->used == 100000);
    keys = cap_map_keys(big);
    int ordered = keys->len == 100000;
    for (int i = 0; ordered && i < 100000; i++) ordered = cap_str_eq((CapStr *)keys->items[i].p, cap_int_to_str(2 * i + 1));
    CHECK(ordered);
    for (int i = 199999; i > 0; i -= 2) removed += cap_map_remove(big, cap_int_to_str(i));
    CHECK(removed == 200000 && big->len == 0 && big->used == 0);
    cap_map_set(big, CAP_LIT("again", 5), cap_vi(1));
    CHECK(big->len == 1 && big->used == 1 && cap_map_has(big, CAP_LIT("again", 5)));
    CHECK(expect_runtime_panic(trigger_out_of_range_map_index_entry_in_valid_map));
    CHECK(expect_runtime_panic(trigger_full_map_index_in_valid_map));
    CHECK(expect_runtime_panic(trigger_map_index_all_removed));
    CHECK(expect_runtime_panic(trigger_map_more_live_than_used));
}

/* Push checks four things inline and everything else out of line
   (docs/architecture/RUNTIME-PERFORMANCE-V04.md, section 4): every corrupt header
   must still stop the push, on both list kinds. */
static int list_breakage;
static void trigger_broken_list_push(void) {
    static CapVal items[4];
    static bool bitems[4];
    int64_t len = 1, cap = 4;
    void *it = items, *bit = bitems;
    switch (list_breakage % 5) {
    case 0: len = -1; break;
    case 1: cap = -1; break;
    case 2: len = 5; break;
    case 3: len = -2; cap = -1; break;          /* len < cap as unsigned, both negative */
    default: it = NULL; bit = NULL; break;
    }
    if (list_breakage < 5) { CapList l = {.len = len, .cap = cap, .items = (CapVal *)it}; cap_list_push(&l, cap_vi(1)); }
    else { CapBList l = {.len = len, .cap = cap, .items = (bool *)bit}; cap_blist_push(&l, true); }
}
static void test_list_push_checks(void) {
    for (list_breakage = 0; list_breakage < 10; list_breakage++) CHECK(expect_runtime_panic(trigger_broken_list_push));
    CapList *l = cap_list_new();
    CapBList *b = cap_blist_new();
    for (int i = 0; i < 1000; i++) { cap_list_push(l, cap_vi(i)); cap_blist_push(b, i % 3 == 0); }
    int ok = l->len == 1000 && b->len == 1000;
    for (int i = 0; ok && i < 1000; i++) ok = l->items[i].i == i && b->items[i] == (i % 3 == 0);
    CHECK(ok);
}

static void trigger_missing_list_storage(void) {
    CapList l = {.len = 0, .cap = 1, .items = NULL};
    cap_list_push(&l, cap_vi(1));
}
static void trigger_missing_boolean_list_storage(void) {
    CapBList l = {.len = 0, .cap = 1, .items = NULL};
    cap_blist_push(&l, true);
}

static void test_runtime_growth_arithmetic(void) {
    if (!cap_map_keyed) cap_map_key_init();
    CHECK(cap_rt_growth_capacity(0, 1, 8, sizeof(CapVal), 0, 0) == 8);
    CHECK(cap_rt_growth_capacity(8, 9, 8, sizeof(CapVal), 0, 0) == 16);
    size_t max_items = cap_rt_max_count(sizeof(CapVal), 0, 0);
    CHECK(cap_rt_growth_capacity((int64_t)max_items - 1, (int64_t)max_items,
                                 8, sizeof(CapVal), 0, 0) == (int64_t)max_items);
    CHECK(expect_runtime_panic(trigger_bad_growth));
    CHECK(expect_runtime_panic(trigger_bad_buffer_length));
    CHECK(expect_runtime_panic(trigger_negative_buffer_append));
    CHECK(expect_runtime_panic(trigger_oversized_initial_buffer));
    CHECK(expect_runtime_panic(trigger_negative_initial_buffer));
    CHECK(expect_runtime_panic(trigger_non_power_of_two_map_index));
    CHECK(expect_runtime_panic(trigger_out_of_range_map_index_entry));
    CHECK(expect_runtime_panic(trigger_full_map_index));
    CHECK(expect_runtime_panic(trigger_missing_list_storage));
    CHECK(expect_runtime_panic(trigger_missing_boolean_list_storage));
}

/* noinline: keep its 100,000-key map out of main's conservative root frame. */
__attribute__((noinline)) static void test_collections(void) {
    CapMap *m = cap_map_new();
    for (int i = 0; i < 100000; i++) cap_map_set(m, cap_int_to_str(i), cap_vi(i));
    for (int i = 0; i < 100000; i += 997) cap_map_set(m, cap_int_to_str(i), cap_vi(-i));
    CHECK(m->len == 100000);
    int ok = 1;
    for (int i = 0; i < 100000; i++) {
        int64_t *v = cap_map_get_i(m, cap_int_to_str(i));
        if (!v || *v != (i % 997 == 0 ? -i : i)) ok = 0;
    }
    CHECK(ok);
    CHECK(cap_map_get_i(m, CAP_LIT("nope", 4)) == NULL);
    CapList *keys = cap_map_keys(m);
    CHECK(keys->len == 100000 && cap_str_eq((CapStr *)keys->items[0].p, CAP_LIT("0", 1))
          && cap_str_eq((CapStr *)keys->items[99999].p, CAP_LIT("99999", 5)));
    CapList *l = cap_list_new();
    for (int i = 0; i < 1000; i++) cap_list_push(l, cap_vi(i));
    CHECK(l->len == 1000 && cap_list_get(l, 999, 0).i == 999);
    CapList *parts = cap_list_new();
    cap_list_push(parts, cap_vp(CAP_LIT("a", 1)));
    cap_list_push(parts, cap_vp(CAP_LIT("", 0)));
    cap_list_push(parts, cap_vp(CAP_LIT("c", 1)));
    CHECK(strcmp(cap_join(parts, CAP_LIT("--", 2), 0)->data, "a----c") == 0);
    CHECK(cap_join(cap_list_new(), CAP_LIT(",", 1), 0)->len == 0);
    CHECK(cap_str_slice(CAP_LIT("hello", 5), 5, 5, 0)->len == 0);
}

static void test_arithmetic(void) {
    CHECK(cap_add(INT64_MAX - 1, 1, 0) == INT64_MAX);
    CHECK(cap_sub(INT64_MIN + 1, 1, 0) == INT64_MIN);
    CHECK(cap_mul(-4611686018427387904LL, 2, 0) == INT64_MIN);
    CHECK(cap_div(-7, 2, 0) == -3 && cap_mod(-7, 2, 0) == -1 && cap_mod(7, -2, 0) == 1);
    CHECK(cap_mod(INT64_MIN, -1, 0) == 0);
    CHECK(strcmp(cap_int_to_str(INT64_MIN)->data, "-9223372036854775808") == 0);
    /* int_to_str against snprintf: every power of ten and its neighbours, both
       signs, the 64-bit extremes, and a million pseudo-random values. */
    {
        int bad = 0, n = 0;
        int64_t edges[200];
        int ne = 0;
        int64_t p10 = 1;
        for (int k = 0; k < 19; k++) {
            edges[ne++] = p10 - 1; edges[ne++] = p10; edges[ne++] = p10 + 1;
            edges[ne++] = -p10 + 1; edges[ne++] = -p10; edges[ne++] = -p10 - 1;
            if (k < 18) p10 *= 10;
        }
        edges[ne++] = INT64_MAX; edges[ne++] = INT64_MAX - 1; edges[ne++] = INT64_MIN; edges[ne++] = INT64_MIN + 1;
        uint64_t x = 0x9E3779B97F4A7C15ULL;
        for (int i = 0; i < ne + 1000000; i++) {
            int64_t v;
            if (i < ne) v = edges[i];
            else { x ^= x << 13; x ^= x >> 7; x ^= x << 17; v = (int64_t)(x >> (x % 64)); if (x & 1) v = -v; }
            char want[32];
            snprintf(want, sizeof want, "%lld", (long long)v);
            CapStr *got = cap_int_to_str(v);
            n++;
            if (got->len != (int64_t)strlen(want) || memcmp(got->data, want, strlen(want)) != 0 || got->data[got->len] != 0) bad++;
        }
        CHECK(bad == 0 && n > 1000000);
    }
    CHECK(cap_ct_eq("abc", 3, "abc", 3) && !cap_ct_eq("abc", 3, "abd", 3) && !cap_ct_eq("abc", 3, "ab", 2));
}

/* Zero the stack below the caller, so stale pointers left by earlier tests (the
   collector is conservative) cannot keep their objects alive. */
CAP_NO_SANITIZE static void scrub_stack(int depth) {
    /* Volatile element stores, not memset on a cast-away-volatile pointer: the
       compiler deleted that as a dead store to a local and turned the recursion
       into an empty loop, so the stack was never scrubbed. The asm after the
       call keeps this frame (and so the recursion) alive. */
    volatile unsigned char pad[4096];
    for (size_t i = 0; i < sizeof pad; i++) pad[i] = 0;
    if (depth > 0) scrub_stack(depth - 1);
    __asm__ volatile("" :: "r"(pad) : "memory");
}

/* The collector must keep objects reachable only through interior pointers,
   large objects, registered globals, and nested structures. */
#define CAP_DISGUISE_GC ((uintptr_t)0x3c3c3c3c3c3c3c3cULL)
CAP_NO_SANITIZE static void scrub_stack(int depth);
static CapStr *global_root;
static void test_gc(void) {
    cap_gc_root((void **)&global_root);
    global_root = cap_str_new("global", 6);
    CapStr *s = cap_str_new("interior-pointer", 16);
    char *volatile interior = s->data + 5;
    s = NULL;
    CapList *big = cap_list_new();
    for (int i = 0; i < 10000; i++) cap_list_push(big, cap_vp(cap_int_to_str(i)));
    for (int round = 0; round < 50; round++) {
        for (int i = 0; i < 2000; i++) cap_str_new("garbage garbage garbage", 23);
        cap_gc_collect();
    }
    CHECK(memcmp(interior - 5, "interior-pointer", 16) == 0);
    CHECK(strcmp(global_root->data, "global") == 0);
    int ok = 1;
    for (int i = 0; i < 10000; i++) if (!cap_str_eq((CapStr *)big->items[i].p, cap_int_to_str(i))) ok = 0;
    CHECK(ok);
    size_t before = cap_gc.heap;
    for (int i = 0; i < 200000; i++) cap_str_new("x", 1);
    cap_gc_collect();
    CHECK(cap_gc.heap <= before + (size_t)8 * 65536);   /* garbage is reused, not accumulated */
    CHECK(cap_gc.live < (size_t)4 << 20);
}

/* Pages a collection leaves empty go back to the operating system beyond a reserve,
   are reused (for any size class) before new memory is requested, and a stale
   pointer into a released page is treated as pointing at nothing. */
static uintptr_t stale_addr;
__attribute__((noinline)) static void fill_and_drop(void) {
    /* About 50 MiB of garbage with no collection in between (the threshold is
       raised for the duration), so one collection then finds it all empty. */
    size_t saved = cap_gc.threshold;
    cap_gc.threshold = (size_t)1 << 40;
    for (int i = 0; i < 600000; i++) {
        CapStr *t = cap_str_new("0123456789012345678901234567890123456789", 40);
        if (i == 1000) stale_addr = (uintptr_t)t ^ CAP_DISGUISE_GC;
    }
    cap_gc.threshold = saved;
}
/* Collect from a fresh frame after clearing the stack and the callee-saved
   registers, so stale copies of dropped pointers do not keep them alive. */
__attribute__((noinline)) static void collect_clean(void) {
    scrub_stack(16);
    __asm__ volatile("" ::: "memory");
#if defined(__x86_64__)
    __asm__ volatile("xor %%r12d, %%r12d\n\txor %%r13d, %%r13d\n\txor %%r14d, %%r14d\n\txor %%r15d, %%r15d\n\txor %%ebx, %%ebx" ::: "r12", "r13", "r14", "r15", "rbx", "memory");
#elif defined(__aarch64__)
    __asm__ volatile("mov x19, xzr\n\tmov x20, xzr\n\tmov x21, xzr\n\tmov x22, xzr\n\tmov x23, xzr\n\tmov x24, xzr\n\tmov x25, xzr\n\tmov x26, xzr\n\tmov x27, xzr\n\tmov x28, xzr" ::: "x19", "x20", "x21", "x22", "x23", "x24", "x25", "x26", "x27", "x28", "memory");
#endif
    cap_gc_collect();
}
static void test_gc_release_accounting(void) {
    CapPage page;
    memset(&page, 0, sizeof page);
    size_t saved_heap = cap_gc.heap;
    size_t saved_released = cap_gc.released_total;
    cap_gc.heap = CAP_PAGE_SIZE;
    cap_gc_account_release(&cap_gc, &page, 0); /* simulated madvise failure */
    CHECK(!page.released);
    CHECK(cap_gc.heap == CAP_PAGE_SIZE);
    CHECK(cap_gc.released_total == saved_released);
    cap_gc_account_release(&cap_gc, &page, 1); /* confirmed release */
    CHECK(page.released);
    CHECK(cap_gc.heap == 0);
    CHECK(cap_gc.released_total == saved_released + 1);
    cap_gc_account_release(&cap_gc, &page, 1); /* repeated release is idempotent */
    CHECK(cap_gc.heap == 0);
    CHECK(cap_gc.released_total == saved_released + 1);
    cap_gc.heap = saved_heap;
    cap_gc.released_total = saved_released;
}

static void test_gc_stack_bounds(void) {
    uintptr_t low = 0, high = 0;
    CHECK(cap_gc_stack_bounds((uintptr_t)0x1000, 0x2000, &low, &high));
    CHECK(low == (uintptr_t)0x1000 && high == (uintptr_t)0x3000);
    CHECK(!cap_gc_stack_bounds((uintptr_t)0x1000, 0, &low, &high));
    CHECK(!cap_gc_stack_bounds(UINTPTR_MAX - 7, 16, &low, &high));
}

/* #1190: a collection the allocator starts does not treat a word in the collector's own frame
   as a root. The test plants the address of a dropped large object there (the collector keeps
   it in a volatile local for the whole collection). Two checks:
     - structural, in every build: the collection's stack scan began above the planted word;
     - observed: the object is freed. In a build without ASan, exactly that. Under ASan, the test
       cannot clear the stack below itself (ASan's redzones are never written), so the
       allocator's entry frames can keep a stale copy of the address in their padding, which is
       not cleared (#1192), and so can the test's own helper frames below it. There the object
       must be freed, or kept only by a word between the scan base and the test's own frame (the
       entry frames and the helper frames: never a collector frame, which is below the base); the
       collector records which word kept it (cap_gc_test_watch). The stack is scanned upwards
       from the base before any heap object, so a word below the base would be the first hit. Seen on CI with gcc 15 -O1 under ASan, after the entry's jmp_buf was
       cleared (cap_gc_alloc_collecting).
   The structural check alone would not notice a scan that records the base but begins
   elsewhere; the observation does, in every build.
   A collection started directly (cap_gc_collect, no allocator entry) still scans its own frame,
   which only keeps more alive. */
#define COLLECTOR_WORD_MASK ((uintptr_t)0x5a5a5a5a5a5a5a5aULL)
static uintptr_t collector_word_disguised;
static uintptr_t plant_collector_word(void) { return collector_word_disguised ^ COLLECTOR_WORD_MASK; }

/* Whether the large object with this disguised address is still allocated. Out of line, so
   the real address exists only in a frame that is gone when the test goes on. */
__attribute__((noinline)) static int large_object_present(uintptr_t disguised) {
    uintptr_t base = disguised ^ COLLECTOR_WORD_MASK;
    for (size_t i = 0; i < cap_gc.nlarge; i++)
        if ((uintptr_t)cap_gc.large[i].base == base) return 1;
    return 0;
}

/* Watch the large object with this disguised address (n bytes): the collector records the first
   scanned word that points into it. Out of line, like the other helpers. */
__attribute__((noinline)) static void watch_disguised(uintptr_t disguised, size_t n) {
    cap_gc_test_watch = disguised ^ COLLECTOR_WORD_MASK;
    cap_gc_test_watch_end = cap_gc_test_watch + n;
    cap_gc_test_watch_hit = 0;
}

/* After a collection the allocator started: the watched object is freed, or (under ASan only) it
   was kept by a word between the collection's scan base and the frame at test_frame: in the
   allocator's entry frames (#1192) or in the test's helper frames between them. Never by a word
   below the base, or anywhere else. Under ASan this also lets the register test's control pass
   with a copy of the address left in a helper frame; the builds without ASan check that strictly. */
static void check_freed_or_entry_residual(uintptr_t disguised, uintptr_t test_frame, int line) {
    checks++;
    int present = large_object_present(disguised);
    uintptr_t hit = cap_gc_test_watch_hit, base = (uintptr_t)cap_gc_test_scan_base;
    cap_gc_test_watch = cap_gc_test_watch_end = cap_gc_test_watch_hit = 0;
    if (!present) return;
#if defined(CAP_ASAN)
    if (base && hit >= base && hit < test_frame) return;
#endif
    failures++;
    if (!base) fprintf(stderr, "FAIL %s:%d: dropped object kept; the collection had no scan base\n", __FILE__, line);
    else if (!hit) fprintf(stderr, "FAIL %s:%d: dropped object kept; no scanned stack word points into it\n", __FILE__, line);
    else fprintf(stderr, "FAIL %s:%d: dropped object kept; word at base%+lld (test frame at base%+lld)\n",
                 __FILE__, line, (long long)(hit - base), (long long)(test_frame - base));
}

/* Overwrite the stack below the caller, where frames that are gone can still hold a real
   address that a later frame would leave in place (and a scan would find). */
__attribute__((noinline)) static void clear_stack_below(void) {
    volatile unsigned char area[16384];
    for (size_t i = 0; i < sizeof area; i++) area[i] = 0;
}

/* The dropped object, made out of line: its address leaves this function only disguised. */
__attribute__((noinline)) static uintptr_t dropped_large_object(size_t n) {
    void *p = cap_alloc_atomic(n);
    memset(p, 0x41, 64);
    return (uintptr_t)p ^ COLLECTOR_WORD_MASK;
}

__attribute__((noinline)) static void allocate_small_to_collect(void) {
    volatile void *q = cap_alloc(16);
    (void)q;
}

static void test_gc_collector_frame_not_a_root(void) {
    volatile char test_frame = 0;
    size_t n = cap_class_size[CAP_NCLASS - 1] * 4 + 1000;      /* a large object */
    long stress = cap_gc.stress, count = cap_gc.stress_count;
    cap_gc_collect();
    /* Started by the allocator: the planted word is not a root, so the object is freed. */
    collector_word_disguised = dropped_large_object(n);
    CHECK(large_object_present(collector_word_disguised));
    cap_gc_test_collector_word_hook = plant_collector_word;
    watch_disguised(collector_word_disguised, n);
    cap_gc.stress = 1;
    cap_gc.stress_count = 0;
    clear_stack_below();
    allocate_small_to_collect();
    cap_gc.stress = 0;
    cap_gc_test_collector_word_hook = NULL;
    CHECK(cap_gc_test_scan_base != NULL);
    CHECK(cap_gc_test_collector_word_at < (uintptr_t)cap_gc_test_scan_base);
    check_freed_or_entry_residual(collector_word_disguised, (uintptr_t)&test_frame, __LINE__);
    CHECK(cap_worker.entry_low == NULL);
    /* Started directly, with no allocator entry: scanned from the collector's own frame, the
       planted word keeps the object (the conservative fallback); the next collection frees it. */
    collector_word_disguised = dropped_large_object(n);
    cap_gc_test_collector_word_hook = plant_collector_word;
    cap_gc_collect();
    cap_gc_test_collector_word_hook = NULL;
    CHECK(cap_gc_test_scan_base == NULL);
    CHECK(large_object_present(collector_word_disguised));
    cap_gc.stress = stress;
    cap_gc.stress_count = count;
}

/* A pointer the program holds only in a callee-saved register when it calls the allocator is
   a root of the collection that allocation starts: the allocator's entry frame spills it. The
   object is reached only through the register (its address is otherwise kept disguised).

   The routine that holds it is written in assembly, so that no optimisation level can move the
   pointer to the stack (at -O0 a C register variable lives in its frame; Apple clang -O0 kept a
   copy there, on CI). held_regs(disguised, mask, mode, clear, alloc) puts disguised ^ mask in one
   callee-saved register (mode 1: rbx or x19; mode 2: r12 or x28; mode 0: none, the control),
   with no other copy anywhere, calls clear() and then alloc(), and returns that register's value
   disguised again (0 in mode 0). Two registers, so that a register the entry happens to save for
   its own use cannot make the test pass by chance (review of #1191).
   The test clears the stack below itself just before each call, so that no frame between it and
   the allocator's entry (the C wrapper below, at -O0 especially) can hold a stale copy of the
   address left there by dropped_large_object at the same depth (review of #1191).
   With the entry's spill removed, the test fails with gcc and clang at -O0, and with clang at -O1
   to -O3; with gcc at -O1 to -O3 the freed object's memory is reused first and the runtime stops
   in an earlier test. Under ASan the stack cannot be cleared that way (redzones), so the plain
   builds are the ones that tell. */
#if defined(__APPLE__)
#define HELD_REGS_SYM "_capstan_test_held_regs"
#define HELD_REGS_TYPE ""
#define HELD_REGS_SIZE ""
#define HELD_REGS_SECTION ".pushsection __TEXT,__text,regular,pure_instructions\n"
#else
#define HELD_REGS_SYM "capstan_test_held_regs"
#define HELD_REGS_TYPE ".type " HELD_REGS_SYM ", %function\n"
#define HELD_REGS_SIZE ".size " HELD_REGS_SYM ", .-" HELD_REGS_SYM "\n"
#define HELD_REGS_SECTION ".pushsection .text\n"
#endif
uintptr_t capstan_test_held_regs(uintptr_t disguised, uintptr_t mask, uintptr_t mode,
                                 void (*clear)(void), void (*alloc)(void));
#if defined(__x86_64__)
/* System V: arguments in rdi, rsi, rdx, rcx, r8; rbx, rbp, r12-r15 callee-saved. */
__asm__(
    HELD_REGS_SECTION
    ".p2align 4\n"
    ".globl " HELD_REGS_SYM "\n"
    HELD_REGS_TYPE
    HELD_REGS_SYM ":\n"
    "    .cfi_startproc\n"
    "    pushq %rbx\n"
    "    .cfi_adjust_cfa_offset 8\n"
    "    .cfi_rel_offset %rbx, 0\n"
    "    pushq %r12\n"
    "    .cfi_adjust_cfa_offset 8\n"
    "    .cfi_rel_offset %r12, 0\n"
    "    pushq %r13\n"
    "    .cfi_adjust_cfa_offset 8\n"
    "    .cfi_rel_offset %r13, 0\n"
    "    pushq %r14\n"
    "    .cfi_adjust_cfa_offset 8\n"
    "    .cfi_rel_offset %r14, 0\n"
    "    pushq %r15\n"                    /* five pushes: rsp is 16-byte aligned for the calls */
    "    .cfi_adjust_cfa_offset 8\n"
    "    .cfi_rel_offset %r15, 0\n"
    "    movq %rsi, %r13\n"               /* mask */
    "    movq %rdx, %r14\n"               /* mode */
    "    movq %r8, %r15\n"                /* alloc */
    "    xorl %ebx, %ebx\n"
    "    xorl %r12d, %r12d\n"
    "    movq %rdi, %rax\n"
    "    xorq %rsi, %rax\n"               /* the pointer, in rax only */
    "    cmpq $1, %r14\n"
    "    jne 1f\n"
    "    movq %rax, %rbx\n"
    "1:  cmpq $2, %r14\n"
    "    jne 2f\n"
    "    movq %rax, %r12\n"
    "2:  xorl %eax, %eax\n"               /* now in rbx or r12 only (or nowhere) */
    "    callq *%rcx\n"                   /* clear() */
    "    callq *%r15\n"                   /* alloc(): collects */
    "    xorl %eax, %eax\n"
    "    cmpq $1, %r14\n"
    "    jne 3f\n"
    "    movq %rbx, %rax\n"
    "    xorq %r13, %rax\n"
    "3:  cmpq $2, %r14\n"
    "    jne 4f\n"
    "    movq %r12, %rax\n"
    "    xorq %r13, %rax\n"
    "4:  xorl %ebx, %ebx\n"
    "    xorl %r12d, %r12d\n"
    "    popq %r15\n"
    "    .cfi_adjust_cfa_offset -8\n"
    "    popq %r14\n"
    "    .cfi_adjust_cfa_offset -8\n"
    "    popq %r13\n"
    "    .cfi_adjust_cfa_offset -8\n"
    "    popq %r12\n"
    "    .cfi_adjust_cfa_offset -8\n"
    "    popq %rbx\n"
    "    .cfi_adjust_cfa_offset -8\n"
    "    retq\n"
    "    .cfi_endproc\n"
    HELD_REGS_SIZE
    ".popsection\n");
#define HAVE_HELD_REGS 1
#elif defined(__aarch64__)
/* AAPCS64 (Linux and Apple): arguments in x0-x4; x19-x28, x29 callee-saved; x18 untouched. */
__asm__(
    HELD_REGS_SECTION
    ".p2align 2\n"
    ".globl " HELD_REGS_SYM "\n"
    HELD_REGS_TYPE
    HELD_REGS_SYM ":\n"
    "    .cfi_startproc\n"
    "    stp x29, x30, [sp, #-64]!\n"
    "    .cfi_def_cfa_offset 64\n"
    "    .cfi_offset x29, -64\n"
    "    .cfi_offset x30, -56\n"
    "    mov x29, sp\n"
    "    stp x19, x20, [sp, #16]\n"
    "    .cfi_offset x19, -48\n"
    "    .cfi_offset x20, -40\n"
    "    stp x21, x22, [sp, #32]\n"
    "    .cfi_offset x21, -32\n"
    "    .cfi_offset x22, -24\n"
    "    stp x27, x28, [sp, #48]\n"
    "    .cfi_offset x27, -16\n"
    "    .cfi_offset x28, -8\n"
    "    mov x20, x1\n"                   /* mask */
    "    mov x27, x2\n"                   /* mode */
    "    mov x21, x3\n"                   /* clear */
    "    mov x22, x4\n"                   /* alloc */
    "    mov x19, xzr\n"
    "    mov x28, xzr\n"
    "    eor x9, x0, x1\n"                /* the pointer, in x9 only */
    "    cmp x27, #1\n"
    "    csel x19, x9, x19, eq\n"
    "    cmp x27, #2\n"
    "    csel x28, x9, x28, eq\n"
    "    mov x9, xzr\n"                   /* now in x19 or x28 only (or nowhere) */
    "    blr x21\n"                       /* clear() */
    "    blr x22\n"                       /* alloc(): collects */
    "    mov x0, xzr\n"
    "    cmp x27, #1\n"
    "    eor x9, x19, x20\n"
    "    csel x0, x9, x0, eq\n"
    "    cmp x27, #2\n"
    "    eor x9, x28, x20\n"
    "    csel x0, x9, x0, eq\n"
    "    mov x9, xzr\n"
    "    ldp x27, x28, [sp, #48]\n"
    "    ldp x21, x22, [sp, #32]\n"
    "    ldp x19, x20, [sp, #16]\n"
    "    ldp x29, x30, [sp], #64\n"
    "    .cfi_def_cfa_offset 0\n"
    "    ret\n"
    "    .cfi_endproc\n"
    HELD_REGS_SIZE
    ".popsection\n");
#define HAVE_HELD_REGS 1
#endif

#if defined(HAVE_HELD_REGS)
__attribute__((noinline)) static uintptr_t held_in_register_across_allocation(uintptr_t disguised, int keep, int which) {
    uintptr_t mode = keep ? (uintptr_t)(which + 1) : 0;
    uintptr_t out = capstan_test_held_regs(disguised, COLLECTOR_WORD_MASK, mode, clear_stack_below,
                                           allocate_small_to_collect);
    return keep ? out : disguised;
}

__attribute__((noinline)) static int disguised_bytes_intact(uintptr_t disguised) {
    const unsigned char *p = (const unsigned char *)(disguised ^ COLLECTOR_WORD_MASK);
    return p[0] == 0x41 && p[63] == 0x41;
}

static void test_gc_register_root_at_allocator_entry(void) {
    volatile char test_frame = 0;
    size_t n = cap_class_size[CAP_NCLASS - 1] * 4 + 1000;
    long stress = cap_gc.stress, count = cap_gc.stress_count;
    cap_gc_collect();
    for (int which = 0; which < 2; which++) {
        /* Held in the register: kept, and intact. */
        uintptr_t d = dropped_large_object(n);
        cap_gc.stress = 1;
        cap_gc.stress_count = 0;
        clear_stack_below();
        uintptr_t back = held_in_register_across_allocation(d, 1, which);
        cap_gc.stress = 0;
        CHECK(back == d);
        CHECK(large_object_present(d));
        CHECK(disguised_bytes_intact(d));
        /* The control, the same with the register cleared first: freed, so it was the register
           that kept the object above. */
        uintptr_t e = dropped_large_object(n);
        watch_disguised(e, n);
        cap_gc.stress = 1;
        cap_gc.stress_count = 0;
        clear_stack_below();
        (void)held_in_register_across_allocation(e, 0, which);
        cap_gc.stress = 0;
        check_freed_or_entry_residual(e, (uintptr_t)&test_frame, __LINE__);
    }
    cap_gc.stress = stress;
    cap_gc.stress_count = count;
}
#else
static void test_gc_register_root_at_allocator_entry(void) {
    fprintf(stderr, "FAIL register-root test has no register for this architecture\n");
    failures++;
}
#endif

/* Fill the stack below the caller with this address, as frames that held it would leave it. */
__attribute__((noinline)) static void fill_stack_below(uintptr_t disguised) {
    volatile uintptr_t area[512];
    for (size_t i = 0; i < sizeof area / sizeof area[0]; i++) area[i] = disguised ^ COLLECTOR_WORD_MASK;
}

/* The allocator's entry frames are allocated over stack that earlier, deeper frames used. With
   that stack full of a dropped object's address, an allocation that collects may keep the object
   only through a word of the entry frames' padding, which is not cleared (#1192), and never
   through the entry's jmp_buf, which setjmp writes only in part and the entry clears first
   (cap_gc_alloc_collecting). */
static void test_gc_entry_frames_over_stale_stack(void) {
    volatile char test_frame = 0;
    size_t n = cap_class_size[CAP_NCLASS - 1] * 4 + 1000;
    long stress = cap_gc.stress, count = cap_gc.stress_count;
    cap_gc_collect();
    uintptr_t d = dropped_large_object(n);
    watch_disguised(d, n);
    cap_gc.stress = 1;
    cap_gc.stress_count = 0;
    fill_stack_below(d);
    allocate_small_to_collect();
    cap_gc.stress = 0;
    uintptr_t hit = cap_gc_test_watch_hit, base = (uintptr_t)cap_gc_test_scan_base;
    uintptr_t regs = cap_gc_test_entry_regs;
    cap_gc_test_watch = cap_gc_test_watch_end = cap_gc_test_watch_hit = 0;
    CHECK(base != 0 && regs >= base);
    if (large_object_present(d)) {
        CHECK(hit >= base && hit < (uintptr_t)&test_frame);         /* in the entry frames */
        CHECK(!(hit >= regs && hit < regs + sizeof(jmp_buf)));      /* not in the jmp_buf */
    }
    cap_gc_collect();
    cap_gc.stress = stress;
    cap_gc.stress_count = count;
}

#define CAP_NLARGE_SECRETS 16
static uintptr_t large_secret_addrs[CAP_NLARGE_SECRETS];
static uintptr_t large_secret_wiped_addrs[CAP_NLARGE_SECRETS];
static size_t large_secret_wipe_observations;
static int large_secret_wipe_clean;

static void observe_large_secret_wipe(const void *memory, size_t n) {
    uintptr_t address = (uintptr_t)memory;
    const volatile unsigned char *bytes = (const volatile unsigned char *)memory;
    if (n == 0 || n % CAP_PAGE_SIZE != 0) large_secret_wipe_clean = 0;
    for (size_t i = 0; i < n; i++)
        if (bytes[i] != 0) large_secret_wipe_clean = 0;
    size_t records = 0;
    for (size_t i = 0; i < cap_gc.nlarge; i++) {
        if ((uintptr_t)cap_gc.large[i].base == address) {
            records++;
            if (cap_gc.large[i].alloc_size != n || cap_gc.large[i].atomic != 2)
                large_secret_wipe_clean = 0;
        }
    }
    if (records != 1) large_secret_wipe_clean = 0;
    int original = 0;
    for (int i = 0; i < CAP_NLARGE_SECRETS; i++) {
        uintptr_t expected = large_secret_addrs[i] ^ (uintptr_t)0x5a5aa5a55a5aa5a5ULL;
        if (expected == address) original++;
    }
    if (original > 1) large_secret_wipe_clean = 0;
    if (original == 0) return;
    if (n < 8192) large_secret_wipe_clean = 0;
    size_t ordinal = large_secret_wipe_observations++;
    if (ordinal >= CAP_NLARGE_SECRETS) {
        large_secret_wipe_clean = 0;
        return;
    }
    large_secret_wiped_addrs[ordinal] = address;
}

__attribute__((noinline)) static void make_large_secrets_for_wipe(void) {
    for (int i = 0; i < CAP_NLARGE_SECRETS; i++) {
        unsigned char *p = (unsigned char *)cap_gc_alloc(8192, 2);
        memset(p, 0xa5, 8192);
        large_secret_addrs[i] = (uintptr_t)p ^ (uintptr_t)0x5a5aa5a55a5aa5a5ULL;
    }
}

static void test_gc_large_secret_mapping(void) {
    size_t heap_before = cap_gc.heap;
    large_secret_wipe_observations = 0;
    large_secret_wipe_clean = 1;
    cap_gc_test_secret_wipe_hook = observe_large_secret_wipe;
    make_large_secrets_for_wipe();
    scrub_stack(16);   /* clear the dead frame of make_large_secrets_for_wipe from this frame */
    collect_clean();
    int retained = 0;
    for (int j = 0; j < CAP_NLARGE_SECRETS; j++) {
        uintptr_t address = large_secret_addrs[j] ^ (uintptr_t)0x5a5aa5a55a5aa5a5ULL;
        int records = 0;
        for (size_t i = 0; i < cap_gc.nlarge; i++)
            if ((uintptr_t)cap_gc.large[i].base == address) records++;
        if (records > 1) large_secret_wipe_clean = 0;
        retained += records;
    }
    for (size_t j = 0; j < large_secret_wipe_observations; j++) {
        int records = 0;
        for (size_t i = 0; i < cap_gc.nlarge; i++)
            if ((uintptr_t)cap_gc.large[i].base == large_secret_wiped_addrs[j]) records++;
        if (records != 0) large_secret_wipe_clean = 0;
    }
    cap_gc_test_secret_wipe_hook = NULL;
    size_t heap_after = cap_gc.heap;
    CHECK(large_secret_wipe_observations >= CAP_NLARGE_SECRETS - 1);
    CHECK(large_secret_wipe_clean);
    CHECK(retained <= 1);
    CHECK(heap_after <= heap_before + CAP_PAGE_SIZE);
    const volatile unsigned char *fresh = (const volatile unsigned char *)cap_gc_alloc(8192, 2);
    int zeroed = 1;
    for (size_t i = 0; i < 8192; i++) if (fresh[i] != 0) zeroed = 0;
    CHECK(zeroed);
}

static void test_gc_secret_free_slots(void) {
    size_t checked = 0;
    int clean = 1;
    uint8_t seen[CAP_PAGE_SIZE / 16];
    for (size_t i = 0; i < cap_gc.npages; i++) {
        CapPage *pg = cap_gc.pages[i];
        if (pg->atomic != 2) continue;
        if (!pg->free_slots || pg->free_count > pg->free_cap ||
            pg->free_cap != pg->nobj || pg->nobj > sizeof seen) {
            clean = 0;
            continue;
        }
        memset(seen, 0, pg->nobj);
        for (uint32_t j = 0; j < pg->free_count; j++) {
            uint32_t slot = pg->free_slots[j];
            if (slot >= pg->nobj || seen[slot] || pg->alloc[slot]) {
                clean = 0;
                continue;
            }
            seen[slot] = 1;
            const volatile unsigned char *bytes =
                (const volatile unsigned char *)(pg->base + (size_t)slot * pg->objsize);
            for (uint32_t k = 0; k < pg->objsize; k++)
                if (bytes[k] != 0) clean = 0;
            checked++;
        }
        for (uint32_t j = 0; j < pg->nobj; j++)
            if (!pg->alloc[j] && !seen[j]) clean = 0;
    }
    CHECK(checked > 0 && clean);
}

enum {
    GC_META_ROOT,
    GC_META_MARK_STACK,
    GC_META_PAGE,
    GC_META_SECRET_PAGE,
    GC_META_SPARE,
    GC_META_LARGE
};

static void reset_gc_page_metadata_for_child(void) {
    cap_gc.spare = NULL;
    cap_gc.nspare = cap_gc.capspare = 0;
    cap_gc.pages = NULL;
    cap_gc.npages = cap_gc.cappages = 0;
    cap_gc.ptab = NULL;
    cap_gc.ptab_cap = 0;
}

static void trigger_gc_metadata_site(int site) {
    void *value = NULL;
    switch (site) {
    case GC_META_ROOT:
        cap_gc.roots = NULL;
        cap_gc.nroots = cap_gc.caproots = 0;
        cap_gc_root(&value);
        break;
    case GC_META_MARK_STACK:
        cap_gc.mstack = NULL;
        cap_gc.msp = cap_gc.mcap = 0;
        cap_gc_push(&cap_gc, &value, sizeof value);
        break;
    case GC_META_PAGE:
        reset_gc_page_metadata_for_child();
        cap_gc_new_page(&cap_gc, 0, 0);
        break;
    case GC_META_SECRET_PAGE:
        reset_gc_page_metadata_for_child();
        cap_gc_new_page(&cap_gc, 2, 0);
        break;
    case GC_META_SPARE: {
        CapPage page;
        memset(&page, 0, sizeof page);
        cap_gc.spare = NULL;
        cap_gc.nspare = cap_gc.capspare = 0;
        cap_gc_spare_page(&cap_gc, &page, 0);
        break;
    }
    case GC_META_LARGE:
        cap_gc.large = NULL;
        cap_gc.nlarge = cap_gc.caplarge = 0;
        cap_gc.since = 0;
        cap_gc.threshold = SIZE_MAX;
        cap_gc.stress = 0;
        cap_gc.max_heap = 0;
        (void)cap_gc_alloc(8192, 2);
        break;
    default:
        _exit(90);
    }
}

static void expect_gc_metadata_oom(int site, long successful_allocations) {
    pid_t pid = fork();
    CHECK(pid >= 0);
    if (pid < 0) return;
    if (pid == 0) {
        (void)freopen("/dev/null", "w", stdout);
        (void)freopen("/dev/null", "w", stderr);
        cap_gc_test_meta_fail_after = successful_allocations;
        trigger_gc_metadata_site(site);
        _exit(0);
    }
    int status = 0;
    pid_t waited;
    do { waited = waitpid(pid, &status, 0); } while (waited < 0 && errno == EINTR);
    CHECK(waited == pid);
    CHECK(waited == pid && WIFEXITED(status) && WEXITSTATUS(status) == 102);
}

static void test_gc_metadata_oom(void) {
    expect_gc_metadata_oom(GC_META_ROOT, 0);
    expect_gc_metadata_oom(GC_META_MARK_STACK, 0);
    expect_gc_metadata_oom(GC_META_SPARE, 0);
    expect_gc_metadata_oom(GC_META_LARGE, 0);
    for (long i = 0; i < 5; i++) expect_gc_metadata_oom(GC_META_PAGE, i);
    for (long i = 0; i < 6; i++) expect_gc_metadata_oom(GC_META_SECRET_PAGE, i);
}

static void test_gc_release(void) {
    cap_gc_collect();
    size_t released_before = cap_gc.released_total, heap_before = cap_gc.heap;
    fill_and_drop();
    collect_clean();
    CHECK(cap_gc.released_total > released_before);          /* memory went back */
    CHECK(cap_gc.heap <= heap_before + ((size_t)32 << 20));  /* at most the reserve stays */
    /* A stale pointer into the released memory must not be followed or kept. */
    volatile uintptr_t stale = stale_addr ^ CAP_DISGUISE_GC;
    cap_gc_collect();
    CHECK(stale != 0);
    /* Reuse: allocations of another size class take the spare pages first. */
    size_t reused_before = cap_gc.reused_total, pages_before = cap_gc.npages;
    CapList *keep = cap_list_new();
    for (int i = 0; i < 20000; i++) cap_list_push(keep, cap_vp(cap_str_new("a much longer string that needs a bigger size class than forty bytes", 68)));
    CHECK(cap_gc.npages == pages_before);                     /* no new memory was requested */
    CHECK(cap_gc.reused_total >= reused_before);
    int ok = 1;
    for (int i = 0; i < 20000; i++) if (((CapStr *)keep->items[i].p)->len != 68) ok = 0;
    cap_gc_collect();
    for (int i = 0; i < 20000; i++) if (((CapStr *)keep->items[i].p)->data[0] != 'a') ok = 0;
    CHECK(ok);
}

/* Pages released to the operating system are taken back, and counted, when the
   unreleased spares run out: allocate more than the reserve and keep it live. */
__attribute__((noinline)) static void test_gc_reuse_released(void) {
    fill_and_drop();
    collect_clean();
    size_t released = 0;
    for (size_t i = 0; i < cap_gc.nspare; i++) released += cap_gc.spare[i]->released;
    CHECK(released > 0);
    size_t reused_before = cap_gc.reused_total, heap_before = cap_gc.heap;
    CapList *keep = cap_list_new();
    for (int i = 0; i < 700000; i++) cap_list_push(keep, cap_vp(cap_str_new("0123456789012345678901234567890123456789", 40)));
    CHECK(cap_gc.reused_total > reused_before);               /* released pages came back */
    CHECK(cap_gc.heap > heap_before);                         /* and were charged again */
    int ok = 1;
    for (int i = 0; i < 700000; i += 997) if (((CapStr *)keep->items[i].p)->len != 40) ok = 0;
    CHECK(ok);
    keep = NULL;
    collect_clean();
}

/* Under a heap limit, the empty pages a collection keeps for reuse are no reason to refuse a
   large object: the allocation releases spares until it fits (cap_gc_release_spares_for). The
   compiler's self-compile at its own measured peak stopped here with CWE-400 whenever a
   collection moved, with some 30 MB of empty pages held. The limit itself still holds. */
__attribute__((noinline)) static void test_gc_limit_releases_spares(void) {
    fill_and_drop();
    collect_clean();
    size_t spare_bytes = 0;
    for (size_t i = 0; i < cap_gc.nspare; i++)
        if (!cap_gc.spare[i]->released) spare_bytes += CAP_PAGE_SIZE;
    const size_t big = (size_t)8 << 20;
    CHECK(spare_bytes > big + ((size_t)1 << 20));             /* the reserve can hold the object */
    size_t saved_max = cap_gc.max_heap;
    cap_gc.max_heap = cap_gc.heap + ((size_t)1 << 20);         /* 1 MiB of headroom, the object is 8 */
    /* Both allocations run in child processes, so a CWE-400 stop fails this test by name
       instead of ending the whole run. The first must succeed within the limit. */
    fflush(NULL);
    pid_t pid = fork();
    CHECK(pid >= 0);
    if (pid == 0) {
        size_t released_before = cap_gc.released_total;
        unsigned char *p = (unsigned char *)cap_gc_alloc(big, 1);
        if (!p) _exit(3);
        if (cap_gc.released_total <= released_before) _exit(4);   /* spares went back */
        if (cap_gc.heap > cap_gc.max_heap) _exit(5);              /* and the limit held */
        p[0] = 1; p[big - 1] = 2;
        _exit(p[0] == 1 && p[big - 1] == 2 ? 0 : 6);
    }
    int status = 0;
    pid_t waited;
    do { waited = waitpid(pid, &status, 0); } while (waited < 0 && errno == EINTR);
    CHECK(waited == pid && WIFEXITED(status) && WEXITSTATUS(status) == 0);
    /* Beyond what the spares could free, the limit is still enforced: a child process asks
       for more than the limit and must stop with CWE-400. */
    pid = fork();
    CHECK(pid >= 0);
    if (pid == 0) {
        int devnull = open("/dev/null", O_WRONLY);
        if (devnull >= 0) { dup2(devnull, 2); close(devnull); }
        (void)cap_gc_alloc(cap_gc.max_heap, 1);
        _exit(0);
    }
    do { waited = waitpid(pid, &status, 0); } while (waited < 0 && errno == EINTR);
    CHECK(waited == pid && WIFEXITED(status) && WEXITSTATUS(status) == 101);
    cap_gc.max_heap = saved_max;
    collect_clean();
}

/* The same on the small-object path. When the live size falls, the sweep releases the
   pages it empties and appends them to the end of the spare list, while older unreleased
   spares (still counted in the heap) sit before them. A new page comes from the end, so it
   is charged a page, and at the limit the allocation stopped with CWE-400 though the heap
   held empty pages enough. It must release those spares instead. */
static void **limit_page_head;
__attribute__((noinline)) static void limit_page_build(size_t n) {
    for (size_t i = 0; i < n; i++) {
        void **o = (void **)cap_gc_alloc(1024, 0);
        o[0] = limit_page_head;
        cap_gc_wb(o);
        limit_page_head = o;
    }
}
__attribute__((noinline)) static void limit_page_garbage(size_t n) {
    for (size_t i = 0; i < n; i++) (void)cap_gc_alloc(200, 1);
}
__attribute__((noinline)) static int limit_page_scenario(void) {
    const size_t n = 2000;
    const int cls = cap_class_of[(n + 15) >> 4];
    cap_gc_root((void **)&limit_page_head);
    /* Sized from what earlier tests left live (more under the sanitizers): the garbage
       must outnumber the reserve the second collection keeps, twice max(base, M), and the
       live data must make the first collection's reserve larger still. */
    collect_clean();
    size_t base = cap_gc.live > CAP_MIN_THRESHOLD ? cap_gc.live : CAP_MIN_THRESHOLD;
    size_t garbage = 2 * base + ((size_t)16 << 20);
    size_t live = CAP_MIN_THRESHOLD + ((size_t)8 << 20);
    cap_gc.threshold = (size_t)1 << 40;
    limit_page_build(live / 1024);
    limit_page_garbage(garbage / 200);
    collect_clean();                         /* a large reserve: the garbage pages are kept */
    limit_page_head = NULL;                  /* the live size falls */
    collect_clean();                         /* the emptied pages are released, at the end */
    size_t unreleased = 0;
    for (size_t i = 0; i < cap_gc.nspare; i++)
        if (!cap_gc.spare[i]->released) unreleased++;
    /* The case under test: a released page last, unreleased spares before it. */
    if (!cap_gc.nspare || !cap_gc.spare[cap_gc.nspare - 1]->released) return 3;
    if (unreleased == 0) return 4;
    /* Use up any free slots of the size class, so the allocation needs a new page. The
       fillers stay reachable: if they were garbage, the collection at the limit would free
       their slots and no new page would be needed. */
    cap_gc.threshold = (size_t)1 << 40;
    while (cap_gc_has_free(&cap_gc, 0, cls)) {
        void **o = (void **)cap_gc_alloc(n, 0);
        o[0] = limit_page_head;
        cap_gc_wb(o);
        limit_page_head = o;
    }
    size_t released_before = cap_gc.released_total;
    cap_gc.max_heap = cap_gc.heap;           /* at the limit */
    void *p = cap_gc_alloc(n, 0);
    if (!p) return 5;
    if (cap_gc.released_total <= released_before) return 6;   /* a spare went back */
    if (cap_gc.heap > cap_gc.max_heap) return 7;              /* and the limit held */
    return 0;
}
__attribute__((noinline)) static void test_gc_limit_page_releases_spares(void) {
    fflush(NULL);
    pid_t pid = fork();
    CHECK(pid >= 0);
    if (pid == 0) _exit(limit_page_scenario());
    int status = 0;
    pid_t waited;
    do { waited = waitpid(pid, &status, 0); } while (waited < 0 && errno == EINTR);
    CHECK(waited == pid && WIFEXITED(status) && WEXITSTATUS(status) == 0);
}

/* Collected secrets must be wiped (CWE-244). The test keeps only disguised
   addresses, so the collector cannot see references to the secrets. A conservative
   collector may retain a few through stale register values, so the test creates
   many and requires nearly all to be wiped once collected. */
#define CAP_DISGUISE ((uintptr_t)0x5a5a5a5a5a5a5a5aULL)
#define CAP_NSECRETS 200
static uintptr_t secret_addrs[CAP_NSECRETS];
__attribute__((noinline)) static void make_secrets(void) {
    setenv("CAPSTAN_UNIT_SECRET", "correct-horse-battery-staple", 1);
    for (int i = 0; i < CAP_NSECRETS; i++) {
        CapStr *sec = cap_secret_env(CAP_LIT("CAPSTAN_UNIT_SECRET", 19));
        secret_addrs[i] = (uintptr_t)sec->data ^ CAP_DISGUISE;
    }
    unsetenv("CAPSTAN_UNIT_SECRET");
}
static void test_secret_env_name(void) {
    setenv("CAPSTAN_UNIT_SECRET_PREFIX", "prefix-value", 1);
    static const char truncated_name[] = "CAPSTAN_UNIT_SECRET_PREFIX\0SUFFIX";
    CHECK(cap_secret_env(cap_str_new(truncated_name, (int64_t)sizeof truncated_name - 1)) == NULL);
    unsetenv("CAPSTAN_UNIT_SECRET_PREFIX");
}
/* getenv("A=X") finds the entry "A=X=...", the variable A: secret_env looks up only portable
   names, so a name with '=' cannot read another variable (ENV-CAPABILITY-V0.1 E8). */
static void test_secret_env_equals_name(void) {
    setenv("CAPSTAN_UNIT_EQ", "X=hunter2", 1);
#ifdef __GLIBC__
    /* control: plain getenv() does find it */
    CHECK(getenv("CAPSTAN_UNIT_EQ=X") != NULL && strcmp(getenv("CAPSTAN_UNIT_EQ=X"), "hunter2") == 0);
#endif
    CHECK(cap_secret_env(CAP_LIT("CAPSTAN_UNIT_EQ=X", 17)) == NULL);
    CHECK(cap_secret_env(CAP_LIT("CAPSTAN_UNIT_EQ", 15)) != NULL);
    CHECK(cap_secret_env(CAP_LIT("1CAPSTAN", 8)) == NULL);
    unsetenv("CAPSTAN_UNIT_EQ");
}

static void test_secret_wipe(void) {
    make_secrets();
    scrub_stack(16);
    for (int i = 0; i < 3; i++) cap_gc_collect();
    int wiped = 0;
    for (int i = 0; i < CAP_NSECRETS; i++) {
        const volatile char *where = (const volatile char *)(secret_addrs[i] ^ CAP_DISGUISE);
        int clean = 1;
        for (int j = 0; j < 28; j++) if (where[j] != 0) clean = 0;
        wiped += clean;
    }
    CHECK(wiped >= CAP_NSECRETS - 4);
}

static void test_collection_slot_clearing(void) {
    CapList *list = cap_list_new();
    CapStr *a = cap_str_new("slot-a", 6);
    CapStr *b = cap_str_new("slot-b", 6);
    CapStr *c = cap_str_new("slot-c", 6);
    cap_list_push(list, cap_vp(a));
    CHECK(cap_list_pop_p(list) == a);
    CHECK(list->len == 0 && list->items[0].p == NULL);
    cap_list_push(list, cap_vi(17));
    int64_t *boxed = cap_list_pop_i(list);
    CHECK(boxed && *boxed == 17);
    CHECK(list->len == 0 && list->items[0].i == 0);
    cap_list_push(list, cap_vp(a));
    cap_list_push(list, cap_vp(b));
    CapVal *slots = list->items;
    cap_list_clear(list);
    CHECK(list->len == 0 && slots[0].p == NULL && slots[1].p == NULL);
    cap_list_push(list, cap_vp(a));
    cap_list_push(list, cap_vp(b));
    cap_list_push(list, cap_vp(c));
    CapVal removed = cap_list_remove(list, 1, 0);
    CHECK(removed.p == b);
    CHECK(list->len == 2 && list->items[0].p == a && list->items[1].p == c);
    CHECK(list->items[2].p == NULL);
    CapMap *map = cap_map_new();
    CapStr *ka = cap_str_new("key-a", 5);
    CapStr *kb = cap_str_new("key-b", 5);
    CapStr *va = cap_str_new("value-a", 7);
    CapStr *vb = cap_str_new("value-b", 7);
    cap_map_set(map, ka, cap_vp(va));
    cap_map_set(map, kb, cap_vp(vb));
    CHECK(cap_map_remove(map, ka));
    CHECK(map->len == 1 && map->keys[0] == kb && map->vals[0].p == vb);
    CHECK(map->keys[1] == NULL && map->vals[1].p == NULL);
}

static void test_secret_page_free_stack(void) {
    void *memory = NULL;
    CHECK(posix_memalign(&memory, CAP_PAGE_SIZE, CAP_PAGE_SIZE) == 0);
    if (!memory) return;
    memset(memory, 0xa5, CAP_PAGE_SIZE);
    CapPage page;
    memset(&page, 0, sizeof page);
    page.base = (char *)memory;
    cap_gc_format_page(&cap_gc, &page, 2, 0);
    CHECK(page.free_slots != NULL);
    CHECK(page.free_count == page.nobj && page.free_cap == page.nobj);
    int all_zero = 1;
    const volatile unsigned char *bytes = (const volatile unsigned char *)memory;
    for (size_t i = 0; i < CAP_PAGE_SIZE; i++) if (bytes[i] != 0) all_zero = 0;
    CHECK(all_zero);
    unsigned char *seen = (unsigned char *)calloc(page.nobj, 1);
    CHECK(seen != NULL);
    if (seen) {
        int unique = 1;
        for (uint32_t i = 0; i < page.free_count; i++) {
            uint32_t idx = page.free_slots[i];
            if (idx >= page.nobj || seen[idx]) unique = 0;
            else seen[idx] = 1;
        }
        CHECK(unique);
        free(seen);
    }
    /* Reformatted for ordinary objects, the page drops its secret free-slot stack
       and threads its slots onto the free list instead. */
    void *saved_freelist = cap_gc.freelist[0][0];
    cap_gc.freelist[0][0] = NULL;
    cap_gc_format_page(&cap_gc, &page, 0, 0);
    CHECK(page.free_slots == NULL && page.free_cap == 0 && page.free_count == 0);
    CHECK(page.atomic == 0 && !page.spare && !page.released);
    size_t threaded = 0;
    for (void **slot = (void **)cap_gc.freelist[0][0]; slot; slot = (void **)*slot) {
        CHECK((char *)slot >= page.base && (char *)slot < page.base + CAP_PAGE_SIZE);
        threaded++;
        if (threaded > page.nobj) break;
    }
    CHECK(threaded == page.nobj);
    cap_gc.freelist[0][0] = saved_freelist;                   /* the page was never registered */
    free(page.free_slots);
    free(page.alloc);
    free(page.mark);
    free(page.dirty);
    free(memory);
}

/* Invariant and bound checks that ordinary programs cannot reach: corrupt the
   state directly and confirm that each check stops the program. */
static void trigger_gc_zero_element(void) { (void)cap_gc_next_capacity(0, 1, 8, 0); }
static void trigger_gc_initial_capacity(void) { (void)cap_gc_next_capacity(0, 1, SIZE_MAX, 16); }
static void trigger_heap_limit_range(void) { (void)cap_gc_parse_heap_limit("99999999999999999999999"); }
static void trigger_page_table_insert(void) {
    CapPage pg = {.base = (char *)(uintptr_t)0x50000};
    cap_gc_ptab_insert(&cap_gc, &pg);
}
static void trigger_page_lookup(void) { (void)cap_gc_page_of(&cap_gc, (uintptr_t)0x50000); }
/* What a collection checks of the page table before marking, which then looks pages up
   without checking them again (cap_gc_page_marking). */
static void trigger_page_table_check(void) { cap_gc_ptab_check(&cap_gc); }
static void trigger_page_release_underflow(void) {
    CapPage pg = {.released = 0};
    cap_gc_account_release(&cap_gc, &pg, 1);
}
static void trigger_spare_page_invariant(void) {
    CapPage pg = {.spare = 0};
    cap_gc_spare_page(&cap_gc, &pg, 0);
}
static void trigger_new_page_spare_invariant(void) { cap_gc_new_page(&cap_gc, 0, 0); }
static void trigger_small_alloc(void) { (void)cap_gc_alloc(8, 0); }
static void trigger_large_alloc(void) { (void)cap_gc_alloc(CAP_PAGE_SIZE * 2, 0); }
static void trigger_invalid_alloc_kind(void) { (void)cap_gc_alloc(8, -1); }
static void trigger_oversized_alloc(void) { (void)cap_gc_alloc((size_t)CAP_MAX_LEN + 1, 0); }
static void trigger_mark_push(void) { int x = 0; cap_gc_push(&cap_gc, &x, sizeof x); }
static void trigger_secret_page_search(void) { (void)cap_gc_find_secret_page(&cap_gc, 0); }
static int gc_root_probe;
static void trigger_root_invariant(void) { cap_gc_root((void **)&gc_root_probe); }

static void test_gc_invariant_checks(void) {
    CHECK(expect_runtime_panic(trigger_gc_zero_element));
    CHECK(expect_runtime_panic(trigger_gc_initial_capacity));
    CHECK(expect_runtime_panic(trigger_heap_limit_range));
    CapPage **saved_table = cap_gc.ptab;
    size_t saved_cap = cap_gc.ptab_cap, saved_pages = cap_gc.npages;
    CapPage **saved_list = cap_gc.pages;
    CHECK(!expect_runtime_panic(trigger_page_table_check));               /* the table as it is passes */
    cap_gc.ptab = NULL; cap_gc.ptab_cap = 4; cap_gc.npages = 0;           /* storage missing */
    CHECK(expect_runtime_panic(trigger_page_table_insert));
    CHECK(expect_runtime_panic(trigger_page_table_check));
    {
        CapPage *table[3] = {NULL, NULL, NULL};
        cap_gc.ptab = table; cap_gc.ptab_cap = 3; cap_gc.npages = 0;      /* not a power of two */
        CHECK(expect_runtime_panic(trigger_page_table_insert));
        CHECK(expect_runtime_panic(trigger_page_lookup));
        CHECK(expect_runtime_panic(trigger_page_table_check));
    }
    {
        CapPage nobase = {.base = NULL};
        CapPage *table[2] = {&nobase, NULL};
        cap_gc.ptab = table; cap_gc.ptab_cap = 2; cap_gc.npages = 1;      /* rehash meets a page without a base */
        CHECK(expect_runtime_panic(trigger_page_table_insert));
        CapPage *one[1] = {&nobase};
        cap_gc.ptab = one; cap_gc.ptab_cap = 1; cap_gc.npages = 0;        /* lookup meets a page without a base */
        CHECK(expect_runtime_panic(trigger_page_lookup));
        /* A collection meets one: marking steps over an entry whose base is not the page
           it looks for, so the check before marking is what stops the program, wherever
           in the table the entry is. */
        CHECK(expect_runtime_panic(trigger_page_table_check));
        CapPage good = {.base = (char *)(uintptr_t)0x70000, .owner = &cap_gc};
        size_t home = cap_gc_slot((uintptr_t)0x70000 >> CAP_PAGE_SHIFT, 8);
        CapPage *sound[8] = {NULL};
        CapPage *list[2] = {&good, &nobase};
        sound[home] = &good; sound[(home + 1) & 7] = &nobase;
        cap_gc.ptab = sound; cap_gc.ptab_cap = 8; cap_gc.pages = list; cap_gc.npages = 2;
        CHECK(expect_runtime_panic(trigger_page_table_check));
        sound[(home + 1) & 7] = NULL; cap_gc.npages = 1;                  /* the same table without it passes */
        CHECK(!expect_runtime_panic(trigger_page_table_check));
        CHECK(cap_gc_page_marking(&cap_gc, (uintptr_t)0x70010) == &good);
        CapHeap other_heap = {0};
        good.owner = &other_heap;                                         /* a page of another heap */
        CHECK(expect_runtime_panic(trigger_page_table_check));
        good.owner = &cap_gc;
        cap_gc.npages = 5;                                                /* more pages than half the table */
        CHECK(expect_runtime_panic(trigger_page_table_check));
        cap_gc.npages = 1;
        /* Tables marking would misread without noticing: its lookup compares an entry's
           base with the address's page, where cap_gc_page_of compares page numbers.
           The page stored outside the reach of a probe from its own slot: */
        sound[home] = NULL; sound[(home + 2) & 7] = &good;
        CHECK(cap_gc_page_marking(&cap_gc, (uintptr_t)0x70010) == NULL);
        CHECK(expect_runtime_panic(trigger_page_table_check));
        sound[(home + 2) & 7] = NULL; sound[home] = &good;
        /* A base that is not the start of its page (cap_gc_page_of still finds it): */
        good.base = (char *)(uintptr_t)0x70008;
        CHECK(cap_gc_page_of(&cap_gc, (uintptr_t)0x70010) == &good && cap_gc_page_marking(&cap_gc, (uintptr_t)0x70010) == NULL);
        CHECK(expect_runtime_panic(trigger_page_table_check));
        good.base = (char *)(uintptr_t)0x70000;
        /* More entries than pages, and fewer: */
        CapPage other = {.base = (char *)(uintptr_t)0x90000};
        size_t home2 = cap_gc_slot((uintptr_t)0x90000 >> CAP_PAGE_SHIFT, 8);
        while (home2 == home || sound[home2]) home2 = (home2 + 1) & 7;
        sound[home2] = &other;
        CHECK(expect_runtime_panic(trigger_page_table_check));
        sound[home2] = NULL; list[1] = &other; cap_gc.npages = 2;
        CHECK(expect_runtime_panic(trigger_page_table_check));
        /* As many entries as pages, but not the same pages: */
        cap_gc.npages = 1; list[0] = &other;
        CHECK(expect_runtime_panic(trigger_page_table_check));
        list[0] = NULL;                                                   /* a page list with a hole */
        CHECK(expect_runtime_panic(trigger_page_table_check));
        cap_gc.pages = NULL;                                              /* page-list storage missing */
        CHECK(expect_runtime_panic(trigger_page_table_check));
        cap_gc.pages = list; list[0] = &good;
        CHECK(!expect_runtime_panic(trigger_page_table_check));
        cap_gc.ptab = NULL; cap_gc.ptab_cap = 0;                          /* pages but no table */
        CHECK(expect_runtime_panic(trigger_page_table_check));
        cap_gc.npages = 0;
        CHECK(!expect_runtime_panic(trigger_page_table_check));
    }
    {
        CapPage a = {.base = (char *)(uintptr_t)0x70000}, b = {.base = (char *)(uintptr_t)0x70000};
        CapPage *table[2] = {&a, &b};
        cap_gc.ptab = table; cap_gc.ptab_cap = 2; cap_gc.npages = 1;      /* rehash meets a duplicate page */
        CHECK(expect_runtime_panic(trigger_page_table_insert));
    }
    cap_gc.ptab = saved_table; cap_gc.ptab_cap = saved_cap; cap_gc.npages = saved_pages;
    cap_gc.pages = saved_list;
    CHECK(!expect_runtime_panic(trigger_page_table_check));

    size_t saved_heap = cap_gc.heap;
    cap_gc.heap = CAP_PAGE_SIZE - 1;
    CHECK(expect_runtime_panic(trigger_page_release_underflow));
    cap_gc.heap = saved_heap;

    size_t saved_nspare = cap_gc.nspare, saved_capspare = cap_gc.capspare;
    cap_gc.nspare = cap_gc.capspare + 1;
    CHECK(expect_runtime_panic(trigger_spare_page_invariant));
    CHECK(expect_runtime_panic(trigger_new_page_spare_invariant));
    CHECK(expect_runtime_panic(trigger_small_alloc));
    cap_gc.nspare = saved_nspare; cap_gc.capspare = saved_capspare;

    size_t saved_npages = cap_gc.npages, saved_cappages = cap_gc.cappages, saved_spare_count = cap_gc.nspare;
    void *saved_freelist = cap_gc.freelist[0][0];
    cap_gc.nspare = 0;
    cap_gc.npages = cap_gc.cappages + 1;                                    /* page metadata corrupt */
    CHECK(expect_runtime_panic(trigger_new_page_spare_invariant));
    cap_gc.freelist[0][0] = saved_freelist;                                 /* forget the unregistered page */
    cap_gc.npages = saved_npages; cap_gc.cappages = saved_cappages; cap_gc.nspare = saved_spare_count;

    size_t saved_nlarge = cap_gc.nlarge;
    cap_gc.nlarge = cap_gc.caplarge + 1;
    CHECK(expect_runtime_panic(trigger_large_alloc));
    cap_gc.nlarge = saved_nlarge;

    CHECK(expect_runtime_panic(trigger_invalid_alloc_kind));
    CHECK(expect_runtime_panic(trigger_oversized_alloc));

    size_t saved_msp = cap_gc.msp;
    cap_gc.msp = cap_gc.mcap + 1;
    CHECK(expect_runtime_panic(trigger_mark_push));
    cap_gc.msp = saved_msp;

    {
        CapPage secret = {.atomic = 2, .objsize = cap_class_size[0], .free_slots = NULL};
        CapPage *pages[1] = {&secret};
        CapPage **saved_list = cap_gc.pages;
        size_t saved_count = cap_gc.npages;
        cap_gc.pages = pages; cap_gc.npages = 1;
        CHECK(expect_runtime_panic(trigger_secret_page_search));
        cap_gc.pages = saved_list; cap_gc.npages = saved_count;
    }

    size_t saved_nroots = cap_gc.nroots;
    cap_gc.nroots = cap_gc.caproots + 1;
    CHECK(expect_runtime_panic(trigger_root_invariant));
    cap_gc.nroots = saved_nroots;
}

static void trigger_perm_null_source(void) { (void)cap_str_perm(NULL, 1); }
static void trigger_zero_element_count(void) { (void)cap_rt_max_count(0, 0, 0); }
static void trigger_initial_container_capacity(void) { (void)cap_rt_growth_capacity(0, 1, INT64_MAX, (size_t)1 << 20, 0, 0); }
static void trigger_checked_bytes(void) { (void)cap_rt_checked_bytes(SIZE_MAX, 1, 0, 0); }
static CapVal full_list_item;
static void trigger_full_list(void) {
    CapList l = {.len = INT64_MAX, .cap = INT64_MAX, .items = &full_list_item};
    cap_list_push(&l, full_list_item);
}
static bool full_blist_item;
static void trigger_full_blist(void) {
    CapBList l = {.len = INT64_MAX, .cap = INT64_MAX, .items = &full_blist_item};
    cap_blist_push(&l, true);
}
static void trigger_join_null_part(void) {
    CapVal item = {.p = NULL};
    CapList parts = {.len = 1, .cap = 1, .items = &item};
    (void)cap_join(&parts, CAP_LIT(",", 1), 0);
}
static CapMap *corrupt_map;
static void trigger_map_null_key(void) { (void)cap_map_find(corrupt_map, CAP_LIT("a", 1)); }
static void trigger_map_reindex(void) { cap_map_reindex(cap_map_new(), 3); }
static void trigger_args_bounds(void) { (void)cap_args_bounded(-1, 0, 0, 0); }
static void trigger_args_count(void) { (void)cap_args_bounded(0, 16, 16, 0); }
static void trigger_args_bytes(void) { (void)cap_args_bounded(4, 2, 16, 0); }
static void trigger_buffer_limit(void) {
    CapBuf b = cap_buf_new(8);
    cap_buf_put(&b, "x", (int64_t)CAP_MAX_LEN);
}
static void trigger_dir_read_limit(void) {
    CapHost *d = cap_host_start_directory(CAP_LIT("read", 4));
    if (d) (void)cap_dir_read(d, CAP_LIT("a", 1), -1, 0);
}
static void trigger_read_line_limit(void) { (void)cap_read_line_max(-1, 0); }
static void trigger_secret_env_limit(void) { (void)cap_secret_env_bounded(CAP_LIT("PATH", 4), -1, 0); }
static void trigger_secret_env_value(void) { (void)cap_secret_env_bounded(CAP_LIT("CAPSTAN_UNIT_SECRET", 19), 2, 0); }

/* host_temp_directory's name: written from a table, bounded by the buffer, never truncated. */
static void test_temp_directory_name(void) {
#if defined(CAP_FS_SUPPORTED)
    unsigned char r[12] = {0x00, 0x01, 0x7f, 0x80, 0xab, 0xff, 0x10, 0x09, 0xfe, 0x5a, 0xa5, 0x33};
    char name[40];
    memset(name, 'x', sizeof name);
    CHECK(cap_fs_temp_name(name, sizeof name, r, sizeof r) == 1);
    CHECK(strcmp(name, "capstan-00017f80abff1009fe5aa533") == 0);
    char exact[33];
    CHECK(cap_fs_temp_name(exact, sizeof exact, r, sizeof r) == 1);
    CHECK(strlen(exact) == 32);
    char tight[32];
    memset(tight, 'y', sizeof tight);
    CHECK(cap_fs_temp_name(tight, sizeof tight, r, sizeof r) == 0);
    CHECK(tight[0] == 'y' && tight[31] == 'y');   /* nothing written when it does not fit */
    CHECK(cap_fs_temp_name(name, sizeof name, r, SIZE_MAX / 2) == 0);
#endif
}

static void test_runtime_bound_checks(void) {
    CHECK(expect_runtime_panic(trigger_perm_null_source));
    CHECK(expect_runtime_panic(trigger_zero_element_count));
    CHECK(expect_runtime_panic(trigger_initial_container_capacity));
    CHECK(expect_runtime_panic(trigger_checked_bytes));
    CHECK(expect_runtime_panic(trigger_full_list));
    CHECK(expect_runtime_panic(trigger_full_blist));
    CHECK(expect_runtime_panic(trigger_join_null_part));
    corrupt_map = cap_map_new();
    cap_map_set(corrupt_map, CAP_LIT("a", 1), (CapVal){.i = 1});
    corrupt_map->keys[0] = NULL;
    CHECK(expect_runtime_panic(trigger_map_null_key));
    corrupt_map = NULL;
    CHECK(expect_runtime_panic(trigger_map_reindex));
    CHECK(expect_runtime_panic(trigger_args_bounds));
    {
        int saved_argc = cap_argc;
        char **saved_argv = cap_argv;
        char *argv[] = {"unit", "abcdef", NULL};
        cap_argc = 2; cap_argv = argv;
        CHECK(expect_runtime_panic(trigger_args_count));
        CHECK(expect_runtime_panic(trigger_args_bytes));
        cap_argc = saved_argc; cap_argv = saved_argv;
    }
    CHECK(expect_runtime_panic(trigger_buffer_limit));
    CHECK(expect_runtime_panic(trigger_dir_read_limit));
    CHECK(expect_runtime_panic(trigger_read_line_limit));
    CHECK(expect_runtime_panic(trigger_secret_env_limit));
    setenv("CAPSTAN_UNIT_SECRET", "abcdef", 1);
    CHECK(expect_runtime_panic(trigger_secret_env_value));
    unsetenv("CAPSTAN_UNIT_SECRET");

    /* Ordering of strings where one is a prefix of the other. */
    CapVal ab = {.p = CAP_LIT("ab", 2)}, abc = {.p = CAP_LIT("abc", 3)};
    CHECK(cap_cmp_s(ab, abc) < 0 && cap_cmp_s(abc, ab) > 0 && cap_cmp_s(ab, ab) == 0);
    CapBList *bl = cap_blist_new();
    cap_blist_push(bl, true);
    cap_blist_clear(bl);
    CHECK(bl->len == 0);

    /* Workspace paths: absolute and relative forms, dot segments rejected. */
    CHECK(cap_workspace_components_ok(CAP_LIT("/", 1), true));
    CHECK(cap_workspace_components_ok(CAP_LIT("/a/b.cap", 8), true));
    CHECK(!cap_workspace_components_ok(CAP_LIT("a/b", 3), true));
    CHECK(!cap_workspace_components_ok(CAP_LIT("/a/../b", 7), true));
    CHECK(!cap_workspace_components_ok(CAP_LIT("/a", 2), false));
    CHECK(!cap_workspace_components_ok(CAP_LIT("a//b", 4), false));
    CHECK(!cap_workspace_components_ok(CAP_LIT("./a", 3), false));
    CHECK(cap_workspace_components_ok(CAP_LIT("a/b.cap", 7), false));
}

/* Audit I4 (Seachest design §7): the C runtime keeps no stale copy of a program's data.
   A list that grows clears its old storage at once, and the collector clears every block
   it frees, as the native runtime does, so a key held in an ordinary list or string does
   not linger in freed memory. */
static void test_list_growth_clears_old_storage(void) {
    CapList *l = cap_list_new();
    for (int i = 0; i < 8; i++) cap_list_push(l, cap_vi(0x5eac4e57 + i));
    CapVal *old = l->items;
    int64_t oldcap = l->cap;
    while (l->cap == oldcap) cap_list_push(l, cap_vi(1));
    int clear = 1;
    for (int64_t i = 0; i < oldcap; i++) if (old[i].i != 0) clear = 0;
    CHECK(clear);
    CHECK(l->items[0].i == 0x5eac4e57 && l->items[7].i == 0x5eac4e57 + 7);
}

static const char freed_marker[] = "Seachest-I4-freed-block-marker-7f3a";

__attribute__((noinline)) static void make_marked_garbage(void) {
    for (int i = 0; i < 1000; i++) (void)cap_str_new(freed_marker, (int64_t)sizeof freed_marker - 1);
}

static size_t count_marker_in_heap(void) {
    size_t n = 0, m = sizeof freed_marker - 1;
    for (size_t i = 0; i < cap_gc.npages; i++) {
        const char *base = cap_gc.pages[i]->base;
        for (size_t off = 0; off + m <= CAP_PAGE_SIZE; off++)
            if (base[off] == freed_marker[0] && memcmp(base + off, freed_marker, m) == 0) n++;
    }
    return n;
}

static void test_collector_clears_freed_blocks(void) {
    make_marked_garbage();
    CHECK(count_marker_in_heap() >= 900);   /* the copies are in the heap before collection */
    cap_gc_collect();
    CHECK(count_marker_in_heap() <= 8);     /* a few may stay reachable from the stack */
}

/* Generational collection (docs/architecture/GENERATIONAL-GC.md): an old object that
   is stored into with the barrier keeps the young object alive through a minor
   collection; the barrier's last-address filter is cleared by each collection; without
   the barrier a minor collection does not trace the old object; and the verification
   mode stops a program whose minor collection would free a reachable object. */
static CapList *gen_holder;
static uintptr_t gen_young;
__attribute__((noinline)) static void gen_store_young(int barrier) {
    CapStr *y = cap_str_new("young-object-xyz", 16);
    gen_holder->items[0] = cap_vp(y);
    if (barrier) cap_gc_wb(gen_holder->items);
    gen_young = (uintptr_t)y ^ CAP_DISGUISE_GC;
}
__attribute__((noinline)) static void gen_minor_clean(void) {
    scrub_stack(16);
    __asm__ volatile("" ::: "memory");
#if defined(__x86_64__)
    __asm__ volatile("xor %%r12d, %%r12d\n\txor %%r13d, %%r13d\n\txor %%r14d, %%r14d\n\txor %%r15d, %%r15d\n\txor %%ebx, %%ebx" ::: "r12", "r13", "r14", "r15", "rbx", "memory");
#elif defined(__aarch64__)
    __asm__ volatile("mov x19, xzr\n\tmov x20, xzr\n\tmov x21, xzr\n\tmov x22, xzr\n\tmov x23, xzr\n\tmov x24, xzr\n\tmov x25, xzr\n\tmov x26, xzr\n\tmov x27, xzr\n\tmov x28, xzr" ::: "x19", "x20", "x21", "x22", "x23", "x24", "x25", "x26", "x27", "x28", "memory");
#endif
    cap_gc_collect_kind(&cap_gc, 0);
}
static int gen_young_allocated(void) {
    uintptr_t a = gen_young ^ CAP_DISGUISE_GC;
    CapPage *pg = cap_gc_page_of(&cap_gc, a);
    if (!pg) return 0;
    return pg->alloc[(a - (uintptr_t)pg->base) / pg->objsize];
}
static int gen_card_set(void) {
    uintptr_t a = (uintptr_t)gen_holder->items;
    CapPage *pg = cap_gc_page_of(&cap_gc, a);
    if (!pg) {
        CapLarge *l = cap_gc_large_of(&cap_gc, a);
        return l && l->dirty;
    }
    return pg->dirty[(a - (uintptr_t)pg->base) / pg->objsize];
}
static int gen_young_intact(void) {
    CapStr *y = (CapStr *)(gen_young ^ CAP_DISGUISE_GC);
    return gen_young_allocated() && y->len == 16 && memcmp(y->data, "young-object-xyz", 16) == 0;
}
static void test_gc_generational(void) {
    int saved = cap_gc.gen;
    cap_gc.gen = 1;
    cap_gc.barriered = 1;     /* as cap_gc_init_barriered: these tests make their own barriers */
    int saved_verify = cap_gc.gen_verify;
    cap_gc.gen_verify = 0;    /* the parent breaks the barrier on purpose; the children set it */
    cap_gc_root((void **)&gen_holder);
    gen_holder = cap_list_new();
    cap_list_push(gen_holder, cap_vp(NULL));
    cap_gc_collect();                          /* full: the holder and its items are old */
    size_t minors = cap_gc.minor_total;
    for (int round = 0; round < 2; round++) {  /* the second round needs the filter cleared */
        gen_store_young(1);
        gen_minor_clean();
        CHECK(gen_young_intact());
    }
    CHECK(cap_gc.minor_total == minors + 2);
    /* Without the barrier the holder's storage is not remembered (its card stays clear), so
       a minor collection would not trace it; with the barrier it is. Checked on the cards,
       not by whether the young object is freed: a stale word on the conservatively scanned
       stack may keep it either way (as under the sanitizers). */
    gen_store_young(0);
    cap_gc_wb_flush(&cap_gc);
    CHECK(!gen_card_set());
    gen_store_young(1);
    cap_gc_wb_flush(&cap_gc);
    CHECK(gen_card_set());
    gen_minor_clean();
    CHECK(!gen_card_set());                     /* a collection clears every card */
    gen_holder->items[0] = cap_vp(NULL);    /* storing null needs no barrier */
    pid_t pid = fork();
    CHECK(pid >= 0);
    if (pid == 0) {
        (void)freopen("/dev/null", "w", stdout);
        (void)freopen("/dev/null", "w", stderr);
        cap_gc.gen_verify = 1;
        gen_store_young(0);
        size_t m0 = cap_gc.minor_total;
        gen_minor_clean();
        _exit(cap_gc.minor_total == m0 ? 3 : gen_young_allocated() ? 4 : 0);
    }
    if (pid > 0) {
        int status = 0;
        pid_t waited;
        do { waited = waitpid(pid, &status, 0); } while (waited < 0 && errno == EINTR);
        CHECK(waited == pid && WIFEXITED(status) && WEXITSTATUS(status) == 101);
    }
    /* The young object also reachable from a root: only the invariant check sees the
       missed barrier (the full mark and the minor both keep the object). */
    pid = fork();
    CHECK(pid >= 0);
    if (pid == 0) {
        (void)freopen("/dev/null", "w", stdout);
        (void)freopen("/dev/null", "w", stderr);
        cap_gc.gen_verify = 1;
        CapStr *volatile kept = cap_str_new("also-from-a-root", 16);
        gen_holder->items[0] = cap_vp(kept);
        cap_gc_collect_kind(&cap_gc, 0);
        _exit(kept->len == 16 ? 0 : 5);
    }
    if (pid > 0) {
        int status = 0;
        pid_t waited;
        do { waited = waitpid(pid, &status, 0); } while (waited < 0 && errno == EINTR);
        CHECK(waited == pid && WIFEXITED(status) && WEXITSTATUS(status) == 101);
    }
    /* With the barrier, the same store passes the verification mode. */
    pid = fork();
    CHECK(pid >= 0);
    if (pid == 0) {
        (void)freopen("/dev/null", "w", stdout);
        (void)freopen("/dev/null", "w", stderr);
        cap_gc.gen_verify = 1;
        gen_store_young(1);
        gen_minor_clean();
        _exit(gen_young_intact() ? 0 : 6);
    }
    if (pid > 0) {
        int status = 0;
        pid_t waited;
        do { waited = waitpid(pid, &status, 0); } while (waited < 0 && errno == EINTR);
        CHECK(waited == pid && WIFEXITED(status) && WEXITSTATUS(status) == 0);
    }
    gen_holder = NULL;
    cap_gc.gen = saved;
    cap_gc.gen_verify = saved_verify;
    cap_gc_collect();
}

/* The minor/full policy keeps the heap within the budget of a full-only collector
   (GENERATIONAL-GC.md section 3): after a minor collection the young generation is what is
   left of L + max(L, CAP_MIN_THRESHOLD), never less than CAP_MIN_THRESHOLD, and an
   allocation that would take the old generation past that budget gets a full collection. */
static void test_gc_generational_policy(void) {
    size_t saved_at_full = cap_gc.live_at_full, saved_live = cap_gc.live;
    size_t M = CAP_MIN_THRESHOLD, L = 4 * CAP_MIN_THRESHOLD;
    cap_gc.live_at_full = 0;
    CHECK(cap_gc_budget(&cap_gc) == M);                    /* a small heap: L + M */
    cap_gc.live_at_full = L;
    CHECK(cap_gc_budget(&cap_gc) == 2 * L);
    cap_gc.live = L;
    CHECK(!cap_gc_full_for(&cap_gc, L));                    /* exactly the budget */
    CHECK(cap_gc_full_for(&cap_gc, L + 1));
    cap_gc.live = L + L / 2;                                /* old garbage and survivors */
    CHECK(!cap_gc_full_for(&cap_gc, L / 2));
    CHECK(cap_gc_full_for(&cap_gc, L / 2 + 1));
    cap_gc.live = SIZE_MAX - 1;                             /* saturates, never wraps */
    CHECK(cap_gc_full_for(&cap_gc, 16));
    cap_gc.live_at_full = saved_at_full;
    cap_gc.live = saved_live;
    /* A real minor collection: the next collection comes no later than the budget allows. */
    int saved_gen = cap_gc.gen, saved_barriered = cap_gc.barriered;
    cap_gc.gen = 1;
    cap_gc.barriered = 1;
    cap_gc_collect();
    size_t minors = cap_gc.minor_total;
    cap_gc_collect_kind(&cap_gc, 0);
    CHECK(cap_gc.minor_total == minors + 1);
    size_t budget = cap_gc_budget(&cap_gc);
    CHECK(cap_gc.threshold >= M);
    CHECK(cap_gc.threshold == M || cap_gc.live + cap_gc.threshold == budget);
    CHECK(cap_gc.live + cap_gc.threshold <= (budget > cap_gc.live + M ? budget : cap_gc.live + M));
    /* Rule 1 where it matters: with L = 4M (as if the last full collection had found that
       much live) a minor collection leaves far less than B - M old, so the next one comes
       after exactly what is left of the budget, not after a fixed L. Sized from what earlier
       tests left live: a stale stack word now and then keeps test_gc_reuse_released's
       700,000-string list (some 53 MB) alive, more often under the sanitizers, and a last full
       collection that found more than M is taken as having found four times that. */
    cap_gc_collect();
    size_t L1 = cap_gc.live > M ? 4 * cap_gc.live : L;
    cap_gc.live_at_full = L1;
    minors = cap_gc.minor_total;
    cap_gc_collect_kind(&cap_gc, 0);
    CHECK(cap_gc.minor_total == minors + 1);
    CHECK(cap_gc.live < L1);
    CHECK(cap_gc.threshold == cap_gc_budget(&cap_gc) - cap_gc.live);
    /* Rule 2 through the allocator: the old generation at L + L/4 (the most the old-growth
       rule leaves to a minor) and an allocation that starts a collection. One that keeps
       old + n within B gets a minor collection; one byte more gets a full one. */
    cap_gc.live_at_full = L;                                /* Rule 2 sets live and since itself */
    size_t room = cap_gc_budget(&cap_gc) - (L + L / 4);    /* 3M: more than M, so no other rule */
    cap_gc.live = L + L / 4;
    cap_gc.since = cap_gc.threshold;
    minors = cap_gc.minor_total;
    size_t fulls = cap_gc.full_total;
    CHECK(cap_gc_alloc(room, 1) != NULL);
    CHECK(cap_gc.minor_total == minors + 1 && cap_gc.full_total == fulls);
    cap_gc.live = L + L / 4;
    cap_gc.since = cap_gc.threshold;
    CHECK(cap_gc_alloc(room + 1, 1) != NULL);
    CHECK(cap_gc.full_total == fulls + 1 && cap_gc.minor_total == minors + 1);
    /* The heap-growth rule: a collection is full once the heap has grown by more than M
       since the last full collection left it; at exactly M it is still minor. */
    cap_gc_collect();
    size_t saved_heap_at_full = cap_gc.heap_at_full;
    CHECK(saved_heap_at_full == cap_gc.heap);
    CHECK(cap_gc.heap > M + 1);                            /* so that heap - M - 1 below is meaningful */
    cap_gc.heap_at_full = cap_gc.heap - M;
    minors = cap_gc.minor_total;
    fulls = cap_gc.full_total;
    cap_gc_collect_kind(&cap_gc, 0);
    CHECK(cap_gc.minor_total == minors + 1 && cap_gc.full_total == fulls);
    cap_gc.heap_at_full = cap_gc.heap - M - 1;
    cap_gc_collect_kind(&cap_gc, 0);
    CHECK(cap_gc.full_total == fulls + 1);
    /* Under a heap limit every collection is full once more than an eighth of it is in use. */
    size_t saved_limit = cap_gc.max_heap;
    cap_gc.max_heap = 8 * cap_gc.heap;
    minors = cap_gc.minor_total;
    fulls = cap_gc.full_total;
    cap_gc_collect_kind(&cap_gc, 0);
    CHECK(cap_gc.minor_total == minors + 1);
    cap_gc.max_heap = 8 * cap_gc.heap - 8;
    cap_gc_collect_kind(&cap_gc, 0);
    CHECK(cap_gc.full_total == fulls + 1);
    cap_gc.max_heap = saved_limit;
    cap_gc.live_at_full = saved_at_full;
    cap_gc.gen = saved_gen;
    cap_gc.barriered = saved_barriered;
    cap_gc_collect();
}


/* What a child writes to the pipe, read to its end (the child exits); the buffer keeps the first
   size - 1 bytes.
   One read is not enough: musl writes an unbuffered stderr's fprintf in several pieces, and a
   parent that closes the pipe after the first would cut the message and kill the child with
   SIGPIPE on its next piece. */
static void read_child_output(int fd, char *buf, size_t size) {
    size_t got = 0;
    for (;;) {
        char spill[256];   /* past the buffer: read and dropped, so the child never blocks */
        int full = got >= size - 1;
        ssize_t n = full ? read(fd, spill, sizeof spill) : read(fd, buf + got, size - 1 - got);
        if (n < 0 && errno == EINTR) continue;
        if (n <= 0) break;
        if (!full) got += (size_t)n;
    }
    buf[got] = 0;
}

/* CAPSTAN_GC_VERIFY (runtime/capstan_gc.h): a freed block is poisoned and never reused, and a
   write to it after it is freed stops the program (CWE-416) at the next collection. Run in a
   child, since the stop ends the process; the child turns the mode on as cap_gc_init does and
   gives every existing page its quarantine map, as cap_gc_format_page does for new ones. */
static uintptr_t quarantine_objs[200];
__attribute__((noinline)) static void quarantine_make(void) {
    for (int i = 0; i < 200; i++) {
        CapStr *o = cap_str_new("quarantined-object-0123456789", 29);
        quarantine_objs[i] = (uintptr_t)o ^ CAP_DISGUISE_GC;
    }
}
__attribute__((noinline)) static void quarantine_collect(void) {
    scrub_stack(16);
    __asm__ volatile("" ::: "memory");
#if defined(__x86_64__)
    __asm__ volatile("xor %%r12d, %%r12d\n\txor %%r13d, %%r13d\n\txor %%r14d, %%r14d\n\txor %%r15d, %%r15d\n\txor %%ebx, %%ebx" ::: "r12", "r13", "r14", "r15", "rbx", "memory");
#elif defined(__aarch64__)
    __asm__ volatile("mov x19, xzr\n\tmov x20, xzr\n\tmov x21, xzr\n\tmov x22, xzr\n\tmov x23, xzr\n\tmov x24, xzr\n\tmov x25, xzr\n\tmov x26, xzr\n\tmov x27, xzr\n\tmov x28, xzr" ::: "x19", "x20", "x21", "x22", "x23", "x24", "x25", "x26", "x27", "x28", "memory");
#endif
    cap_gc_collect();
}
static void test_gc_quarantine(void) {
    int err[2];
    CHECK(pipe(err) == 0);
    fflush(NULL);
    pid_t pid = fork();
    if (pid == 0) {
        dup2(err[1], 2);
        close(err[0]);
        cap_gc.quarantine = 1;
        for (size_t i = 0; i < cap_gc.npages; i++) {
            CapPage *pg = cap_gc.pages[i];
            if (!pg->quar) pg->quar = (uint8_t *)cap_gc_meta(pg->nobj);
        }
        quarantine_make();
        quarantine_collect();
        int quarantined = 0;
        unsigned char *victim = NULL;
        for (int i = 0; i < 200; i++) {
            uintptr_t a = quarantine_objs[i] ^ CAP_DISGUISE_GC;
            CapPage *pg = cap_gc_page_of(&cap_gc, a);
            if (!pg) _exit(10);
            uint32_t j = (uint32_t)((a - (uintptr_t)pg->base) / pg->objsize);
            if (!pg->quar[j]) continue;                       /* still reachable from somewhere */
            unsigned char *b = (unsigned char *)pg->base + (size_t)j * pg->objsize;
            for (uint32_t k = 0; k < pg->objsize; k++) if (b[k] != CAP_GC_POISON) _exit(11);
            if (pg->alloc[j]) _exit(12);
            quarantined++;
            if (!victim) victim = b;
        }
        if (quarantined < 150) _exit(13);
        for (int i = 0; i < 20000; i++) {                     /* never reused */
            CapStr *o = cap_str_new("quarantined-object-0123456789", 29);
            if ((unsigned char *)o == victim) _exit(14);
        }
        cap_gc_collect();                                     /* all still intact: no stop */
        victim[5] = 'X';                                      /* a write after free */
        cap_gc_collect();
        _exit(15);                                            /* the collection must have stopped */
    }
    close(err[1]);
    char buf[512];
    read_child_output(err[0], buf, sizeof buf);
    close(err[0]);
    int st = 0;
    CHECK(pid > 0 && waitpid(pid, &st, 0) == pid);
    CHECK(WIFEXITED(st) && WEXITSTATUS(st) == 101 && strstr(buf, "CWE-416") && strstr(buf, "CAPSTAN_GC_VERIFY"));
    if (!(WIFEXITED(st) && WEXITSTATUS(st) == 101)) fprintf(stderr, "quarantine child: status %d, %s\n", WIFEXITED(st) ? WEXITSTATUS(st) : -1, buf);
}

/* CAPSTAN_GC_VERIFY with CAPSTAN_GC_STRESS (cap_gc_quarantine_due): the collections stress forces
   check the quarantine only when it has doubled since the last full check, so a write after free
   is still stopped (CWE-416): by the program's normal exit if no collection follows (mode 0), and
   by a later forced collection once the quarantine has doubled (mode 1). */
static void quarantine_stress_child(int mode) {
    /* What earlier tests left is freed first: a large block of theirs in the quarantine would put off
       the check this test waits for until as much again had been freed. */
    cap_gc_collect();
    cap_gc.quarantine = 1;
    for (size_t i = 0; i < cap_gc.npages; i++) {
        CapPage *pg = cap_gc.pages[i];
        if (!pg->quar) pg->quar = (uint8_t *)cap_gc_meta(pg->nobj);
    }
    atexit(cap_gc_quarantine_exit);
    cap_gc.stress = 1;
    cap_gc.stress_count = 0;
    quarantine_make();
    for (int i = 0; i < 2000; i++) (void)cap_str_new("quarantine-churn", 16);   /* a collection each */
    cap_gc.stress = 0;
    unsigned char *victim = NULL;
    for (int i = 0; i < 200 && !victim; i++) {
        uintptr_t a = quarantine_objs[i] ^ CAP_DISGUISE_GC;
        CapPage *pg = cap_gc_page_of(&cap_gc, a);
        if (!pg) _exit(10);
        uint32_t j = (uint32_t)((a - (uintptr_t)pg->base) / pg->objsize);
        if (pg->quar[j]) victim = (unsigned char *)pg->base + (size_t)j * pg->objsize;
    }
    if (!victim) _exit(13);
    if (cap_gc.qchecked == 0 || cap_gc.qbytes < cap_gc.qchecked) _exit(16);   /* the schedule ran */
    victim[5] = 'X';                                          /* a write after free */
    if (mode == 0) exit(0);                                   /* the check at exit must stop it */
    cap_gc.stress = 1;
    cap_gc.stress_count = 0;
    /* Free at least as many bytes as the last full check read. That check also read whatever
       garbage the earlier tests had left (a large object that a stale stack word kept until now
       can be megabytes), so the amount is worked out here, not a fixed count of small strings. */
    static char churn[16384];
    memset(churn, 'q', sizeof churn);
    size_t need = 2 * cap_gc.qchecked;
    for (size_t freed = 0; freed <= need + 64 * sizeof churn; freed += sizeof churn)
        (void)cap_str_new(churn, sizeof churn);
    _exit(15);                                                /* a forced collection must have stopped */
}
static void test_gc_quarantine_stress(void) {
    for (int mode = 0; mode < 2; mode++) {
        int err[2];
        CHECK(pipe(err) == 0);
        fflush(NULL);
        pid_t pid = fork();
        if (pid == 0) {
            dup2(err[1], 2);
            close(err[0]);
            quarantine_stress_child(mode);
        }
        close(err[1]);
        char buf[512];
        read_child_output(err[0], buf, sizeof buf);
        close(err[0]);
        int st = 0;
        CHECK(pid > 0 && waitpid(pid, &st, 0) == pid);
        CHECK(WIFEXITED(st) && WEXITSTATUS(st) == 101 && strstr(buf, "CWE-416") && strstr(buf, "CAPSTAN_GC_VERIFY"));
        if (!(WIFEXITED(st) && WEXITSTATUS(st) == 101)) fprintf(stderr, "quarantine stress child (mode %d): status %d, %s\n", mode, WIFEXITED(st) ? WEXITSTATUS(st) : -1, buf);
    }
}

/* ---------------------------------------------------------------------------------------------
 * The runtime paths that Capstan programs exercised under AddressSanitizer before every program
 * became static (decision 9 and the ruling on P2, 20 December 2026; a program cannot run under
 * ASan's shared runtime). This file is not a program and still runs under ASan and UBSan
 * (tests/run.sh, section "sanitizers"), so these tests carry that coverage for the runtime's C:
 * packed and integer lists, bytes and byte buffers, text conversions, sorting, map compaction,
 * the output and input wrappers, collector churn, and the fs, net and display host operations,
 * each driven from C against real descriptors.
 * ------------------------------------------------------------------------------------------- */

static void test_program_paths_collections(void) {
    CapBList *b = cap_blist_new_filled(40, true, 0);
    for (int64_t i = 0; i < 40; i += 3) cap_blist_set(b, i, false, 0);
    for (int64_t i = 0; i < 200; i++) cap_blist_insert(b, i % (b->len + 1), (i & 1) != 0, 0);
    CHECK(b->len == 240);
    int64_t trues = 0;
    for (int64_t i = 0; i < b->len; i++) trues += cap_blist_get(b, i, 0);
    while (b->len > 10) CHECK(cap_blist_remove(b, b->len / 2, 0) || true);
    CapOptI last = cap_blist_pop_o(b);
    CHECK(last.has && b->len == 9 && trues > 0);
    CapList *il = cap_ilist_new_filled(5, 7, 0);
    for (int64_t i = 0; i < 2000; i++) cap_ilist_push(il, (i * 7919) % 1009 - 500);
    for (int64_t i = 0; i < 50; i++) cap_ilist_insert(il, i * 3, -i, 0);
    cap_list_sort_i(il);
    bool sorted = true;
    for (int64_t i = 1; i < il->len; i++) if (il->items[i - 1].i > il->items[i].i) sorted = false;
    CHECK(sorted && il->len == 2055);
    CapList *sl = cap_list_new();
    for (int i = 0; i < 600; i++) {
        char w[16];
        int n = snprintf(w, sizeof w, "w%05d", (i * 337) % 600);
        CapVal v; v.p = cap_str_new(w, n);
        cap_list_append(sl, v, 0);
    }
    cap_list_sort_s(sl);
    sorted = true;
    for (int64_t i = 1; i < sl->len; i++)
        if (strcmp(((CapStr *)sl->items[i - 1].p)->data, ((CapStr *)sl->items[i].p)->data) > 0) sorted = false;
    CHECK(sorted);
    CapVal x; x.p = CAP_LIT("x", 1);
    cap_list_insert(sl, 0, x, 0);
    cap_list_set(sl, sl->len - 1, x, 0);
    CHECK(str_is((CapStr *)sl->items[0].p, "x", 1) && str_is((CapStr *)sl->items[sl->len - 1].p, "x", 1));
    /* bytes: from a list, sliced, compared, decoded */
    CapList *bl = cap_list_new();
    for (int i = 0; i < 300; i++) cap_ilist_push(bl, i % 256);
    CapStr *bytes = cap_bytes_of_list(bl, 0);
    CHECK(bytes && bytes->len == 300 && (unsigned char)bytes->data[299] == 299 % 256);
    cap_ilist_push(bl, 256);
    CHECK(cap_bytes_of_list(bl, 0) == NULL);
    CapStr *mid = cap_bytes_slice(bytes, 10, 250, 0);
    CHECK(mid->len == 240 && cap_bytes_eq(mid, cap_bytes_slice(bytes, 10, 250, 0)));
    CHECK(cap_text_of_bytes(cap_bytes_slice(bytes, 1, 128, 0)) != NULL);
    CHECK(cap_text_of_bytes(cap_bytes_slice(bytes, 0, 2, 0)) == NULL);          /* a NUL */
    CHECK(cap_text_of_bytes(CAP_LIT("\xc0\xaf", 2)) == NULL);                    /* overlong */
    CHECK(cap_text_of_bytes(CAP_LIT("\xed\xa0\x80", 3)) == NULL);                /* surrogate */
    CHECK(cap_text_of_bytes(CAP_LIT("\xf4\x90\x80\x80", 4)) == NULL);            /* above U+10FFFF */
    CHECK(cap_text_of_bytes(CAP_LIT("\xe2\x82", 2)) == NULL);                    /* cut short */
    CHECK(cap_text_of_bytes(CAP_LIT("caf\xc3\xa9 \xf0\x9f\x9a\xa2", 10)) != NULL);
    /* a byte buffer grown well past its first capacity, then frozen */
    CapByteBuf *bb = cap_byte_buffer(4, 0);
    for (int i = 0; i < 5000; i++) cap_bbuf_push(bb, i & 0xff, 0);
    cap_bbuf_append(bb, bytes, 0);
    cap_bbuf_set(bb, 0, 0xaa, 0);
    CapStr *frozen = cap_bbuf_freeze(bb);
    CHECK(frozen->len == 5300 && (unsigned char)frozen->data[0] == 0xaa && (unsigned char)frozen->data[5299] == 299 % 256);
    /* text conversions at their edges */
    CHECK(str_is(cap_str_concat_int(CAP_LIT("n=", 2), INT64_MIN, 0), "n=-9223372036854775808", 22));
    CHECK(str_is(cap_str_concat_int(CAP_LIT("", 0), INT64_MAX, 0), "9223372036854775807", 19));
    CHECK(str_is(cap_char_str(0, 0), "\0", 1) && str_is(cap_char_str(255, 0), "\xff", 1));
    CHECK(str_is(cap_escape_json(CAP_LIT("a\"\\\n\x01", 5)), "a\\\"\\\\\\n\\u0001", 13));
    /* a map grown, emptied by removal and compacted */
    CapMap *m = cap_map_new();
    for (int i = 0; i < 3000; i++) {
        char k[16];
        int n = snprintf(k, sizeof k, "key%d", i);
        CapVal v; v.i = i;
        cap_map_set(m, cap_str_new(k, n), v);
    }
    for (int i = 0; i < 3000; i += 2) {
        char k[16];
        int n = snprintf(k, sizeof k, "key%d", i);
        cap_map_remove(m, cap_str_new(k, n));
    }
    cap_map_compact(m);
    CHECK(m->len == 1500 && cap_map_has(m, CAP_LIT("key2999", 7)) && !cap_map_has(m, CAP_LIT("key2998", 7)));
    CHECK(cap_map_invariants_hold(m));
}

/* The output buffer and the byte reader, against pipes in place of standard output and input. */
static void test_program_paths_io(void) {
    int in[2];
    char opath[] = "/tmp/capstan-unit-out-XXXXXX";
    int ofd = mkstemp(opath);        /* a file, not a pipe: the output is larger than a pipe holds */
    CHECK(ofd >= 0 && pipe(in) == 0);
    unlink(opath);
    cap_flush();
    int saved_out = dup(1), saved_in = dup(0);
    CHECK(saved_out >= 0 && saved_in >= 0 && dup2(ofd, 1) == 1 && dup2(in[0], 0) == 0);
    close(in[0]);
    char big[70000];
    for (int i = 0; i < (int)sizeof big; i++) big[i] = (char)('a' + i % 26);
    cap_print(CAP_LIT("hello ", 6));
    cap_out_int(-42);
    cap_out_text(" ");
    cap_println(cap_str_new(big, sizeof big));       /* longer than the output buffer */
    cap_flush();
    CHECK(dup2(saved_out, 1) == 1);
    close(saved_out);
    static char got[80000];
    size_t n = 0;
    ssize_t r;
    CHECK(lseek(ofd, 0, SEEK_SET) == 0);
    while ((r = read(ofd, got + n, sizeof got - n)) > 0) n += (size_t)r;
    close(ofd);
    CHECK(n == 6 + 3 + 1 + sizeof big + 1 && memcmp(got, "hello -42 ", 10) == 0 &&
          memcmp(got + 10, big, sizeof big) == 0 && got[n - 1] == '\n');
    const char msg[] = "0123456789abcdef";
    CHECK(write(in[1], msg, 16) == 16);
    close(in[1]);
    clearerr(stdin);                 /* standard input is a fresh pipe now: no end-of-file yet */
    CapStr *a = cap_read_bytes(10, 0);
    CapStr *b = cap_read_bytes(100, 0);
    CapStr *c = cap_read_bytes(5, 0);
    CHECK(a && str_is(a, "0123456789", 10) && b && str_is(b, "abcdef", 6) && c == NULL);   /* then end of input */
    CHECK(dup2(saved_in, 0) == 0);
    close(saved_in);
    clearerr(stdin);
}

/* Collector churn: many short-lived strings and lists while a few survive, collected often;
   every survivor keeps its contents. */
static void test_program_paths_gc_churn(void) {
    CapList *keep = cap_list_new();
    for (int round = 0; round < 40; round++) {
        for (int i = 0; i < 2000; i++) {
            char w[32];
            int n = snprintf(w, sizeof w, "garbage-%d-%d", round, i);
            CapStr *g = cap_str_concat(cap_str_new(w, n), CAP_LIT("!", 1), 0);
            if (i % 500 == 0) { CapVal v; v.p = g; cap_list_append(keep, v, 0); }
            CapList *t = cap_list_new();
            for (int j = 0; j < 8; j++) cap_ilist_push(t, j);
        }
        if (round % 4 == 0) cap_gc_collect();
    }
    cap_gc_collect();
    CHECK(keep->len == 160);
    bool intact = true;
    for (int64_t k = 0; k < keep->len; k++) {
        char w[32];
        int n = snprintf(w, sizeof w, "garbage-%d-%d!", (int)(k / 4), (int)(k % 4) * 500);
        if (!str_is((CapStr *)keep->items[k].p, w, n)) intact = false;
    }
    CHECK(intact);
}

#if defined(__linux__)
#include <netinet/in.h>
#include <sys/un.h>

/* fs: a temporary directory issued by the host, files written, read back, listed, a
   subdirectory with fewer rights, and an escape by a symbolic link refused. */
static void test_program_paths_fs(void) {
    CapHost *t = cap_host_temp_directory();
    CHECK(t != NULL);
    if (!t) return;
    for (int i = 0; i < 20; i++) {
        char name[16], body[64];
        int n = snprintf(name, sizeof name, "f%02d.txt", i), m = snprintf(body, sizeof body, "file %d\n", i);
        CHECK(cap_dir_write(t, cap_str_new(name, n), cap_str_new(body, m)) == 0);
    }
    CapList *names = cap_dir_list(t, CAP_LIT(".", 1), 100, 0);
    if (!names) names = cap_dir_list(t, CAP_LIT("", 0), 100, 0);
    CHECK(names && names->len == 20);
    CHECK(str_is(cap_dir_read(t, CAP_LIT("f07.txt", 7), 100, 0), "file 7\n", 7));
    CHECK(cap_dir_make(t, CAP_LIT("sub", 3)) == 0);
    CHECK(cap_dir_write(t, CAP_LIT("sub/inner", 9), CAP_LIT("deep", 4)) == 0);
    CapHost *ro = cap_dir_sub(t, CAP_LIT("sub", 3), CAP_LIT("read", 4));
    CHECK(ro && str_is(cap_dir_read(ro, CAP_LIT("inner", 5), 10, 0), "deep", 4));
    CHECK(ro && cap_dir_write(ro, CAP_LIT("inner", 5), CAP_LIT("no", 2)) < 0);
    CHECK(symlinkat("/etc", t->fd, "out") == 0);
    CHECK(cap_dir_read(t, CAP_LIT("out/hostname", 12), 100, 0) == NULL && cap_dir_error(t) < 0);
    CHECK(unlinkat(t->fd, "out", 0) == 0 && unlinkat(t->fd, "sub/inner", 0) == 0 && unlinkat(t->fd, "sub", AT_REMOVEDIR) == 0);
    for (int i = 0; i < 20; i++) {
        char name[16];
        int n = snprintf(name, sizeof name, "f%02d.txt", i);
        CHECK(cap_dir_remove(t, cap_str_new(name, n)) == 0);
    }
    if (ro) cap_host_close(ro);
    cap_host_close(t);
}

/* net: TCP and UDP over the IPv6 loopback, through an authority for [::1]:port, against
   peers this test holds; the byte budget is enforced. */
static void test_program_paths_net(void) {
    int lis = socket(AF_INET6, SOCK_STREAM | SOCK_CLOEXEC, 0);
    if (lis < 0 && errno == EAFNOSUPPORT) {
        printf("skip: this kernel has no IPv6 (net host operations not exercised)\n");
        return;
    }
    struct sockaddr_in6 a;
    memset(&a, 0, sizeof a);
    a.sin6_family = AF_INET6;
    a.sin6_addr = in6addr_loopback;
    socklen_t al = sizeof a;
    CHECK(lis >= 0 && bind(lis, (struct sockaddr *)&a, sizeof a) == 0 && listen(lis, 4) == 0 &&
          getsockname(lis, (struct sockaddr *)&a, &al) == 0);
    if (lis < 0) return;
    char text[64];
    int tn = snprintf(text, sizeof text, "[::1]:%u", (unsigned)ntohs(a.sin6_port));
    CapHost *addr = cap_net_address_text(text, tn);
    CHECK(addr != NULL);
    CHECK(cap_net_address_text("[::1]:0", 7) == NULL && cap_net_address_text("[::1]:65536", 11) == NULL &&
          cap_net_address_text("[fd00:ec2::254]:80", 18) == NULL && cap_net_address_text("::1:80", 6) == NULL);
    CapHost *auth = cap_host_tcp(addr, 4096, 2, CAP_LIT("loopback", 8));
    CHECK(auth != NULL && cap_host_tcp(addr, 4096, 2, CAP_LIT("public", 6)) == NULL);
    CapHost *clock = cap_host_clock();
    CapHost *d = cap_deadline_after(clock, 5000);
    CapHost *s = cap_tcp_connect(auth, d);
    int peer = accept(lis, NULL, NULL);
    CHECK(peer >= 0 && cap_net_status(s) == 0);
    char block[3000];
    memset(block, 'q', sizeof block);
    CHECK(cap_tcp_send(s, cap_str_new(block, sizeof block), d) == 0);
    size_t got = 0;
    char buf[4096];
    while (got < sizeof block) { ssize_t r = recv(peer, buf, sizeof buf, 0); if (r <= 0) break; got += (size_t)r; }
    CHECK(got == sizeof block);
    CHECK(send(peer, "pong", 4, 0) == 4);
    CapStr *reply = cap_tcp_receive(s, 100, d);
    CHECK(reply && str_is(reply, "pong", 4));
    CHECK(cap_tcp_send(s, cap_str_new(block, sizeof block), d) == CAP_HE_LIMIT_EXCEEDED);  /* over the 4096 budget */
    close(peer);
    cap_host_close(s);
    close(lis);
    /* UDP */
    int us = socket(AF_INET6, SOCK_DGRAM | SOCK_CLOEXEC, 0);
    memset(&a, 0, sizeof a);
    a.sin6_family = AF_INET6;
    a.sin6_addr = in6addr_loopback;
    al = sizeof a;
    CHECK(us >= 0 && bind(us, (struct sockaddr *)&a, sizeof a) == 0 && getsockname(us, (struct sockaddr *)&a, &al) == 0);
    tn = snprintf(text, sizeof text, "[::1]:%u", (unsigned)ntohs(a.sin6_port));
    CapHost *uauth = cap_host_udp(cap_net_address_text(text, tn), 8192, 1, CAP_LIT("loopback", 8));
    CapHost *u = cap_udp_open(uauth);
    CHECK(cap_net_status(u) == 0 && cap_udp_send(u, CAP_LIT("datagram", 8), d) == 0);
    struct sockaddr_in6 from;
    socklen_t fl = sizeof from;
    ssize_t r = recvfrom(us, buf, sizeof buf, 0, (struct sockaddr *)&from, &fl);
    CHECK(r == 8 && memcmp(buf, "datagram", 8) == 0);
    CHECK(sendto(us, "back", 4, 0, (struct sockaddr *)&from, fl) == 4);
    CapStr *back = cap_udp_receive(u, 100, d);
    CHECK(back && str_is(back, "back", 4));
    CHECK(cap_udp_open(uauth) && cap_net_status(cap_udp_open(uauth)) == CAP_HE_LIMIT_EXCEEDED);  /* one live */
    cap_host_close(u);
    close(us);
}

/* The display connection (Shroud's Wayland host): bytes both ways over a Unix socket that this
   test listens on, an announced descriptor received and read, an unannounced one refused. */
static void test_program_paths_display(void) {
    char dir[] = "/tmp/capstan-display-XXXXXX";
    CHECK(mkdtemp(dir) != NULL);
    char path[200];
    snprintf(path, sizeof path, "%s/wayland-unit", dir);
    int lis = socket(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0);
    struct sockaddr_un sa;
    memset(&sa, 0, sizeof sa);
    sa.sun_family = AF_UNIX;
    memcpy(sa.sun_path, path, strlen(path) + 1);
    CHECK(lis >= 0 && bind(lis, (struct sockaddr *)&sa, sizeof sa) == 0 && listen(lis, 1) == 0);
    const char *old_dir = getenv("XDG_RUNTIME_DIR"), *old_name = getenv("WAYLAND_DISPLAY");
    char *keep_dir = old_dir ? strdup(old_dir) : NULL, *keep_name = old_name ? strdup(old_name) : NULL;
    setenv("XDG_RUNTIME_DIR", dir, 1);
    setenv("WAYLAND_DISPLAY", "wayland-unit", 1);
    CapHost *c = cap_host_display();
    int peer = accept(lis, NULL, NULL);
    CHECK(c != NULL && peer >= 0);
    if (c && peer >= 0) {
        CHECK(cap_display_send(c, CAP_LIT("request", 7), NULL, 1000) == 0);
        char buf[64];
        CHECK(recv(peer, buf, sizeof buf, 0) == 7 && memcmp(buf, "request", 7) == 0);
        /* an announced descriptor: a file of 4096 bytes */
        char fpath[220];
        snprintf(fpath, sizeof fpath, "%s/keymap", dir);
        int f = open(fpath, O_RDWR | O_CREAT | O_TRUNC | O_CLOEXEC, 0600);
        char page[4096];
        for (int i = 0; i < 4096; i++) page[i] = (char)(i * 13);
        CHECK(f >= 0 && write(f, page, sizeof page) == (ssize_t)sizeof page);
        CHECK(cap_display_expect_fd(c) == 0);
        struct msghdr m;
        memset(&m, 0, sizeof m);
        struct iovec iov = { (void *)"event", 5 };
        union { char b[CMSG_SPACE(sizeof(int))]; struct cmsghdr align; } ctl;
        memset(&ctl, 0, sizeof ctl);
        m.msg_iov = &iov; m.msg_iovlen = 1; m.msg_control = ctl.b; m.msg_controllen = sizeof ctl.b;
        struct cmsghdr *cm = CMSG_FIRSTHDR(&m);
        cm->cmsg_level = SOL_SOCKET; cm->cmsg_type = SCM_RIGHTS; cm->cmsg_len = CMSG_LEN(sizeof(int));
        memcpy(CMSG_DATA(cm), &f, sizeof f);
        CHECK(sendmsg(peer, &m, 0) == 5);
        CapStr *ev = cap_display_receive(c, 64, 1000);
        CHECK(ev && str_is(ev, "event", 5));
        CapStr *km = cap_display_read_fd(c, 4096, 1 << 20);
        CHECK(km && km->len == 4096 && memcmp(km->data, page, 4096) == 0);
        /* an unannounced descriptor poisons the connection */
        CHECK(sendmsg(peer, &m, 0) == 5);
        CHECK(cap_display_receive(c, 64, 1000) == NULL && cap_display_status(c) == CAP_HE_PROTOCOL_VIOLATION);
        close(f);
        unlink(fpath);
        cap_host_close(c);
    }
    if (peer >= 0) close(peer);
    close(lis);
    unlink(path);
    rmdir(dir);
    if (keep_dir) { setenv("XDG_RUNTIME_DIR", keep_dir, 1); free(keep_dir); } else unsetenv("XDG_RUNTIME_DIR");
    if (keep_name) { setenv("WAYLAND_DISPLAY", keep_name, 1); free(keep_name); } else unsetenv("WAYLAND_DISPLAY");
}
#endif

/* Workers (concurrency plan, step P1): what cap_worker holds is each thread's own, a stack overflow
   on any thread is reported as one after the program's output, and two threads may print. */
static int worker_bounds_ok;

static void *worker_state(void *arg) {
    (void)arg;
    volatile char here = 0;
    int ok = cap_worker.stack_low == NULL && cap_worker.test_mode == 0;
    cap_worker_start();
    ok = ok && cap_worker.stack_low < (char *)&here && (char *)&here < cap_worker.stack_top;
    /* A failed check returns to this thread's test, and leaves the main thread's alone. */
    cap_worker.test_mode = 1;
    volatile int returned = 0;
    if (setjmp(cap_worker.test_jmp) == 0) (void)cap_div(1, 0, 0);
    else returned = 1;
    ok = ok && returned;
    cap_worker_end();
    worker_bounds_ok = ok && cap_worker.guard_below == 0;
    return NULL;
}

static void test_worker_state(void) {
    pthread_t t;
    char *low = cap_worker.stack_low, *top = cap_worker.stack_top;
    worker_bounds_ok = 0;
    CHECK(cap_worker_create(&t, (size_t)1 << 20, worker_state, NULL) == 0);
    CHECK(pthread_join(t, NULL) == 0);
    CHECK(worker_bounds_ok);
    CHECK(cap_worker.stack_low == low && cap_worker.stack_top == top && cap_worker.test_mode == 0);
}

#define WORKER_LINES 20000
static void *worker_prints(void *arg) {
    char line[33];
    memset(line, *(char *)arg, sizeof line);
    line[32] = '\n';
    cap_worker_start();
    for (int i = 0; i < WORKER_LINES; i++) cap_out_write(line, sizeof line);
    cap_worker_end();
    return NULL;
}

/* Runs `child` in a process of its own with its output in `path`; returns its wait status. */
static int in_child(const char *path, void (*child)(void)) {
    fflush(NULL);
    cap_out_drain();
    pid_t pid = fork();
    if (pid < 0) return -1;
    if (pid == 0) {
        if (!freopen(path, "w", stdout) || !freopen("/dev/null", "w", stderr)) _exit(90);
        cap_out_mode = 1;
        child();
        cap_out_drain();
        _exit(0);
    }
    int status = -1;
    pid_t waited;
    do { waited = waitpid(pid, &status, 0); } while (waited < 0 && errno == EINTR);
    return waited == pid ? status : -1;
}

static void two_workers_print(void) {
    pthread_t a, b;
    cap_workers_prepare();
    if (cap_worker_create(&a, (size_t)1 << 20, worker_prints, "a") != 0) _exit(91);
    if (cap_worker_create(&b, (size_t)1 << 20, worker_prints, "b") != 0) _exit(91);
    pthread_join(a, NULL);
    pthread_join(b, NULL);
}

static void test_worker_output(void) {
    char path[] = "/tmp/cap_worker_out_XXXXXX";
    int fd = mkstemp(path);
    CHECK(fd >= 0);
    if (fd < 0) return;
    close(fd);
    CHECK(in_child(path, two_workers_print) == 0);
    FILE *f = fopen(path, "r");
    int count[2] = {0, 0}, whole = 1;
    char line[64];
    while (f && fgets(line, sizeof line, f)) {
        if (strlen(line) != 33 || (line[0] != 'a' && line[0] != 'b')) { whole = 0; continue; }
        for (int i = 1; i < 32; i++) if (line[i] != line[0]) whole = 0;
        count[line[0] - 'a']++;
    }
    if (f) fclose(f);
    CHECK(whole && count[0] == WORKER_LINES && count[1] == WORKER_LINES);
    remove(path);
}

#ifndef CAP_ASAN
__attribute__((noinline)) static int worker_descend(int n) {
    volatile char frame[512];
    frame[n & 511] = (char)n;
    return worker_descend(n + 1) + frame[n & 511];
}

static void *worker_overflows(void *arg) {
    (void)arg;
    cap_worker_start();
    cap_out_text("printed first\n");
    return (void *)(intptr_t)worker_descend(0);
}

/* A fault that is not at the end of the stack is still an internal error. */
static void *worker_faults(void *arg) {
    cap_worker_start();
    *(volatile char *)arg = 1;
    return NULL;
}

static char *no_access;
static void overflow_on_worker(void) {
    pthread_t t;
    if (cap_worker_create(&t, (size_t)1 << 20, worker_overflows, NULL) != 0) _exit(91);
    pthread_join(t, NULL);
}
static void fault_on_worker(void) {
    pthread_t t;
    if (cap_worker_create(&t, (size_t)1 << 20, worker_faults, no_access) != 0) _exit(91);
    pthread_join(t, NULL);
}

static void test_worker_stack_overflow(void) {
    char path[] = "/tmp/cap_worker_ovf_XXXXXX";
    int fd = mkstemp(path);
    CHECK(fd >= 0);
    if (fd < 0) return;
    close(fd);
    int status = in_child(path, overflow_on_worker);
    CHECK(WIFEXITED(status) && WEXITSTATUS(status) == 101);
    char text[64] = {0};
    FILE *f = fopen(path, "r");
    if (f) { (void)!fread(text, 1, sizeof text - 1, f); fclose(f); }
    CHECK(strcmp(text, "printed first\n") == 0);
    remove(path);
    /* Address 0 is far from every stack. */
    no_access = NULL;
    status = in_child("/dev/null", fault_on_worker);
    CHECK(WIFEXITED(status) && WEXITSTATUS(status) == 105);
}
#endif

/* ---- one heap for each actor (concurrency plan, step P2) ---- */

typedef struct ActorNode { struct ActorNode *next; int64_t value; } ActorNode;
typedef struct { CapHeap *heap; void *kept; int64_t n; uintptr_t seen; } ActorRecord;

#define ACTOR_QUOTA ((size_t)4 << 20)

static int64_t actor_sum(const ActorNode *n) {
    int64_t sum = 0;
    for (; n; n = n->next) sum += n->value;
    return sum;
}

/* Adds one node to the list the record keeps, and drops a few hundred kilobytes. */
static void actor_handle(void *arg) {
    ActorRecord *r = (ActorRecord *)arg;
    ActorNode *n = (ActorNode *)cap_alloc(sizeof *n);
    n->value = r->n;
    n->next = (ActorNode *)r->kept;
    cap_gc_wb(n);
    r->kept = n;
    for (int i = 0; i < 2000; i++) (void)cap_alloc_atomic((size_t)(16 + (i * 37) % 300));
    (void)cap_alloc_atomic(5000);
    r->seen = (uintptr_t)n;
}

/* Allocates into a chain that only the handler's own frame holds. */
__attribute__((noinline)) static void actor_handle_on_stack(void *arg) {
    ActorRecord *r = (ActorRecord *)arg;
    ActorNode *local = NULL;
    for (int i = 0; i < 20000; i++) {
        ActorNode *n = (ActorNode *)cap_alloc(sizeof *n);
        n->value = 1; n->next = local; cap_gc_wb(n);
        local = n;
        (void)cap_alloc_atomic(64);
    }
    r->n = actor_sum(local);
}

static void actor_handle_too_much(void *arg) {
    ActorRecord *r = (ActorRecord *)arg;
    for (;;) {
        ActorNode *n = (ActorNode *)cap_alloc(sizeof *n);
        n->next = (ActorNode *)r->kept; cap_gc_wb(n);
        r->kept = n;
    }
}

static void actor_handle_secret(void *arg) {
    ActorRecord *r = (ActorRecord *)arg;
    char *small = (char *)cap_alloc_secret(40), *text = (char *)cap_alloc_atomic(40);
    memset(small, 'S', 40);
    memset(text, 'T', 40);
    r->kept = small;
    r->seen = (uintptr_t)text;
}

static void actor_handle_nested(void *arg) { cap_heap_run(((ActorRecord *)arg)->heap, actor_handle, arg); }

static ActorRecord actor_a, actor_b;
static void trigger_actor_too_much(void) { cap_heap_run(actor_a.heap, actor_handle_too_much, &actor_a); }
static void trigger_actor_nested(void) { cap_heap_run(actor_a.heap, actor_handle_nested, &actor_a); }
static void trigger_actor_rest(void) { cap_heap_collect_at_rest(actor_a.heap, 1); }
static void trigger_close_main(void) { cap_heap_close(&cap_gc); }
static void trigger_rest_main(void) { cap_heap_collect_at_rest(&cap_gc, 1); }

static void actor_open(ActorRecord *r) {
    memset(r, 0, sizeof *r);
    r->heap = cap_heap_open(ACTOR_QUOTA);
    CHECK(r->heap != NULL);
    cap_heap_root(r->heap, &r->kept);
}

static int actor_slot_used(CapHeap *h, uintptr_t v) {
    CapPage *pg = cap_gc_page_of(h, v);
    return pg && pg->alloc[(v - (uintptr_t)pg->base) / pg->objsize];
}

static void test_actor_heaps(void) {
    size_t limit = cap_gc.max_heap;
    /* Quotas come out of the pool, and the pool out of the program's limit. */
    CHECK(cap_heap_open(ACTOR_QUOTA) == NULL);
    CHECK(!cap_heap_reserve(limit));
    CHECK(cap_gc.max_heap == limit && cap_heap_pool == 0);
    CHECK(cap_heap_reserve(2 * ACTOR_QUOTA));
    CHECK(cap_gc.max_heap == limit - 2 * ACTOR_QUOTA && cap_heap_pool == 2 * ACTOR_QUOTA);
    CHECK(cap_heap_open(CAP_PAGE_SIZE - 1) == NULL);
    actor_open(&actor_a);
    actor_open(&actor_b);
    CHECK(cap_heap_pool == 0 && cap_heap_open(CAP_PAGE_SIZE) == NULL);

    /* Two actors take turns. Each heap is collected on its own, keeps what its record reaches, and
       the program's heap takes no part. */
    size_t main_total = cap_gc.total, main_collections = cap_gc.collections;
    int64_t want = 0;
    for (int64_t i = 0; i < 200; i++) {
        want += i;
        actor_a.n = i; actor_b.n = 2 * i;
        cap_heap_run(actor_a.heap, actor_handle, &actor_a);
        cap_heap_run(actor_b.heap, actor_handle, &actor_b);
        if (i % 3 == 0) cap_heap_rest(actor_a.heap);
    }
    CHECK(actor_sum((ActorNode *)actor_a.kept) == want && actor_sum((ActorNode *)actor_b.kept) == 2 * want);
    CHECK(actor_a.heap->collections > 0 && actor_b.heap->collections > 0);
    CHECK(actor_a.heap->peak_heap <= ACTOR_QUOTA && actor_b.heap->peak_heap <= ACTOR_QUOTA);
    CHECK(cap_gc.total == main_total && cap_gc.collections == main_collections && cap_heap == &cap_gc);
    CapPage *pa = cap_gc_page_of(actor_a.heap, (uintptr_t)actor_a.kept);
    CHECK(pa && pa->owner == actor_a.heap && !cap_gc_page_of(actor_b.heap, (uintptr_t)actor_a.kept));
    CHECK(!cap_gc_page_of(&cap_gc, (uintptr_t)actor_a.kept));

    /* What only the handler's stack holds survives a collection the handler starts. */
    size_t before = actor_b.heap->collections;
    cap_heap_run(actor_b.heap, actor_handle_on_stack, &actor_b);
    CHECK(actor_b.n == 20000 && actor_b.heap->collections > before);

    /* Between handlers the stack is not a root: an address there keeps nothing alive. */
    volatile uintptr_t on_stack = actor_a.seen;
    CHECK(actor_slot_used(actor_a.heap, on_stack));
    actor_a.kept = NULL;
    cap_heap_collect_at_rest(actor_a.heap, 1);
    CHECK(!actor_slot_used(actor_a.heap, on_stack) && actor_a.heap->live == 0);

    /* An actor past its quota is stopped, and the check leaves its handler. */
    CHECK(expect_runtime_panic(trigger_actor_too_much));
    CHECK(cap_heap == &cap_gc && !cap_worker.handler_top && actor_a.heap->heap <= ACTOR_QUOTA);
    CHECK(actor_sum((ActorNode *)actor_b.kept) == 2 * want);
    actor_a.kept = NULL;
    CHECK(expect_runtime_panic(trigger_actor_nested));
    CHECK(expect_runtime_panic(trigger_close_main));
    CHECK(expect_runtime_panic(trigger_rest_main));

    /* With the checks on, a reference from one heap into another stops the program, from a root and
       from an object. */
    int verify = actor_a.heap->gen_verify;
    actor_a.heap->gen_verify = 1;
    CHECK(!expect_runtime_panic(trigger_actor_rest));
    actor_a.kept = actor_b.kept;
    CHECK(expect_runtime_panic(trigger_actor_rest));
    actor_a.kept = NULL;
    actor_a.heap->at_rest = 0;
    cap_heap_run(actor_a.heap, actor_handle, &actor_a);
    CHECK(!expect_runtime_panic(trigger_actor_rest));
    ((ActorNode *)actor_a.kept)->next = (ActorNode *)actor_b.kept;
    CHECK(expect_runtime_panic(trigger_actor_rest));
    ((ActorNode *)actor_a.kept)->next = NULL;
    actor_a.heap->at_rest = 0;
    actor_a.heap->gen_verify = verify;

    /* Closing a heap clears everything in it and gives back its pages and its quota. */
    cap_heap_run(actor_a.heap, actor_handle_secret, &actor_a);
    const volatile char *secret = (const volatile char *)actor_a.kept, *text = (const volatile char *)actor_a.seen;
    CHECK(secret[0] == 'S' && text[8] == 'T');
    size_t pages = actor_a.heap->npages, pooled = cap_pages.n;
    cap_heap_close(actor_a.heap);
    CHECK(cap_heap_pool == ACTOR_QUOTA && cap_pages.n == pooled + pages);
    int left = 0;
    for (int i = 0; i < 40; i++) left |= secret[i] == 'S' || text[i] == 'T';
    CHECK(!left);
    CHECK(actor_sum((ActorNode *)actor_b.kept) == 2 * want);

    /* A new heap takes those pages before it asks for memory, however often actors come and go. */
    for (int round = 0; round < 50; round++) {
        actor_open(&actor_a);
        for (actor_a.n = 0; actor_a.n < 5; actor_a.n++) cap_heap_run(actor_a.heap, actor_handle, &actor_a);
        CHECK(actor_sum((ActorNode *)actor_a.kept) == 10);
        cap_heap_close(actor_a.heap);
    }
    CHECK(cap_pages.n == pooled + pages);

    cap_heap_close(actor_b.heap);
    CHECK(cap_gc.next == NULL && cap_heap_pool == 2 * ACTOR_QUOTA);
    cap_heap_pool = 0;
    cap_gc.max_heap = limit;
}

/* Under CAPSTAN_GC_VERIFY a closed heap's blocks are quarantined: a write to one is still found. */
static void test_actor_heap_quarantine(void) {
    size_t limit = cap_gc.max_heap;
    CHECK(cap_heap_reserve(ACTOR_QUOTA));
    actor_open(&actor_a);
    CapHeap *h = actor_a.heap;
    h->quarantine = 1;
    cap_heap_run(h, actor_handle_secret, &actor_a);
    volatile char *gone = (volatile char *)actor_a.seen;
    cap_heap_close(h);
    CHECK(h->closed && cap_gc.next == h && (unsigned char)gone[0] == CAP_GC_POISON);
    CHECK(!expect_runtime_panic(cap_gc_quarantine_exit));
    gone[3] = 1;
    CHECK(expect_runtime_panic(cap_gc_quarantine_exit));
    gone[3] = (char)CAP_GC_POISON;
    cap_gc.next = NULL;                 /* out of the list: later tests have one heap */
    cap_heap_pool = 0;
    cap_gc.max_heap = limit;
}

/* ---- messages (concurrency plan, step P3) ----
   struct Thing { string name; List<Thing> kids; Thing? next; Map<Thing> by; Map<int> counts;
                  int id; Either? e; List<int> ints; List<bool> bits; }
   enum Either { Left(Thing t, int n), Right(string s) } */
typedef struct Thing Thing;
typedef struct { int64_t tag; Thing *left; int64_t n; CapStr *right; } Either;
struct Thing { CapStr *name; CapList *kids; Thing *next; CapMap *by, *counts; int64_t id; Either *e; CapList *ints; CapBList *bits; };
typedef struct { Thing *one, *two; int64_t n; CapStr *text; } Note;

enum { SH_TEXT, SH_THING, SH_THINGS, SH_BY, SH_COUNTS, SH_EITHER, SH_INTS, SH_BITS, SH_NOTE, SH_ADDRESS, SH_NOTE2, SH_N };
static const CapShapeField msg_fields[] = {
    {offsetof(Thing, name), -1, SH_TEXT}, {offsetof(Thing, kids), -1, SH_THINGS}, {offsetof(Thing, next), -1, SH_THING},
    {offsetof(Thing, by), -1, SH_BY}, {offsetof(Thing, counts), -1, SH_COUNTS}, {offsetof(Thing, e), -1, SH_EITHER},
    {offsetof(Thing, ints), -1, SH_INTS}, {offsetof(Thing, bits), -1, SH_BITS},
    {offsetof(Either, left), 0, SH_THING}, {offsetof(Either, right), 1, SH_TEXT},
    {offsetof(Note, one), -1, SH_THING}, {offsetof(Note, two), -1, SH_THING}, {offsetof(Note, text), -1, SH_TEXT},
    {0, -1, SH_ADDRESS},
};
static const CapShape msg_shapes[SH_N] = {
    [SH_TEXT] = {CAP_SHAPE_TEXT, -1, 0, 0, 0}, [SH_THING] = {CAP_SHAPE_RECORD, -1, sizeof(Thing), 0, 8},
    [SH_THINGS] = {CAP_SHAPE_LIST, SH_THING, 0, 0, 0}, [SH_BY] = {CAP_SHAPE_MAP, SH_THING, 0, 0, 0},
    [SH_COUNTS] = {CAP_SHAPE_MAP, -1, 0, 0, 0}, [SH_EITHER] = {CAP_SHAPE_RECORD, -1, sizeof(Either), 8, 2},
    [SH_INTS] = {CAP_SHAPE_INTS, -1, 0, 0, 0}, [SH_BITS] = {CAP_SHAPE_BOOLS, -1, 0, 0, 0},
    [SH_NOTE] = {CAP_SHAPE_RECORD, -1, sizeof(Note), 10, 3}, [SH_ADDRESS] = {CAP_SHAPE_ADDRESS, -1, 0, 0, 0},
    [SH_NOTE2] = {CAP_SHAPE_RECORD, -1, sizeof(void *), 13, 1},
};
static const CapShapes msg_table = {msg_shapes, msg_fields, SH_N, 14};

#define MSG_THINGS 300
typedef struct {
    CapHeap *from, *to;
    CapParcel parcel;
    Thing *made[MSG_THINGS];         /* the sender's, rooted while the test compares */
    void *got;                       /* the receiver's Note */
    Thing *seen[MSG_THINGS];
    uint32_t rng;
    int fits, n;
    void *sender_note;
} MsgTest;
static MsgTest mt;

static uint32_t msg_rand(uint32_t n) { mt.rng = mt.rng * 1103515245u + 12345u; return (mt.rng >> 8) % n; }

static CapStr *msg_text(int64_t n) {
    char b[80];
    int k = snprintf(b, sizeof b, "text number %lld %.*s", (long long)n, (int)(n % 40), "........................................");
    return cap_str_new(b, k);
}

/* A random graph: shared objects, cycles, empty and grown collections, removed map entries. */
static void msg_build(void *arg) {
    (void)arg;
    static CapStr *literal;
    if (!literal) literal = cap_str_perm("a literal", 9);
    for (int i = 0; i < mt.n; i++) {
        Thing *t = (Thing *)cap_alloc(sizeof *t);
        mt.made[i] = t;
        t->id = i;
        t->name = msg_rand(4) ? msg_text(i) : literal; cap_gc_wb(t);
        t->kids = cap_list_new(); cap_gc_wb(t);
        t->by = cap_map_new(); cap_gc_wb(t);
        t->counts = cap_map_new(); cap_gc_wb(t);
        t->ints = cap_list_new(); cap_gc_wb(t);
        t->bits = cap_blist_new(); cap_gc_wb(t);
    }
    for (int i = 0; i < mt.n; i++) {
        Thing *t = mt.made[i];
        if (msg_rand(3)) { t->next = mt.made[msg_rand((uint32_t)mt.n)]; cap_gc_wb(t); }
        for (uint32_t k = msg_rand(7); k > 0; k--) cap_list_push(t->kids, cap_vp(mt.made[msg_rand((uint32_t)mt.n)]));
        for (uint32_t k = msg_rand(12); k > 0; k--) cap_map_set(t->by, msg_text(k), cap_vp(mt.made[msg_rand((uint32_t)mt.n)]));
        if (msg_rand(2)) (void)cap_map_remove(t->by, msg_text(1));
        for (uint32_t k = msg_rand(30); k > 0; k--) { cap_map_set(t->counts, msg_text(k * 7), cap_vi(k)); cap_ilist_push(t->ints, k * 3); cap_blist_push(t->bits, k % 3 == 0); }
        if (msg_rand(2)) {
            Either *e = (Either *)cap_alloc(sizeof *e);
            e->tag = msg_rand(2);
            if (e->tag == 0) { e->left = mt.made[msg_rand((uint32_t)mt.n)]; e->n = i; } else e->right = t->name;
            cap_gc_wb(e);
            t->e = e; cap_gc_wb(t);
        }
    }
    Note *note = (Note *)cap_alloc(sizeof *note);
    note->one = mt.made[0]; note->two = mt.made[0]; note->n = 77; note->text = mt.made[0]->name;
    cap_gc_wb(note);
    mt.sender_note = note;
    mt.fits = cap_parcel_make(&msg_table, SH_NOTE, note, mt.from, mt.to, &mt.parcel);
}

/* The sender goes on using what it sent. */
static void msg_disturb(void *arg) {
    (void)arg;
    for (int i = 0; i < mt.n; i++) {
        Thing *t = mt.made[i];
        t->id = -1; t->name = NULL; t->next = NULL;
        if (t->kids->len) t->kids->items[0] = cap_vp(NULL);
        if (t->ints->len) t->ints->items[0] = cap_vi(-5);
        cap_map_set(t->counts, msg_text(7), cap_vi(-5));
    }
}

static int msg_text_ok(const CapStr *s, int64_t n) {
    CapStr *w = msg_text(n);
    int same = (s->len == w->len && memcmp(s->data, w->data, (size_t)w->len) == 0 && cap_heap_holds(mt.to, (uintptr_t)s));
    return same || (s->len == 9 && memcmp(s->data, "a literal", 10) == 0 && !cap_heap_holds(mt.to, (uintptr_t)s));
}

/* The receiver's copy is the same graph: each object once, every link where the sender's was. The
   links are found again from the same random numbers the sender used. */
static int msg_bad;
static Thing *msg_is(Thing *t, uint32_t id) {
    if (!t || t->id != (int64_t)id || !cap_heap_holds(mt.to, (uintptr_t)t)) { msg_bad = 1; return NULL; }
    if (mt.seen[id] && mt.seen[id] != t) { msg_bad = 1; return NULL; }
    if (mt.seen[id]) return t;
    mt.seen[id] = t;
    return t;
}
static void msg_reach(Thing *t) {
    /* Record every copy first, by a list of its own: ids tell which is which. */
    static Thing *todo[MSG_THINGS + 1];
    int n = 0;
    if (msg_is(t, 0)) todo[n++] = t;
    for (int i = 0; i < n; i++) {
        Thing *x = todo[i], *out[64];
        int k = 0;
        if (x->next) out[k++] = x->next;
        for (int64_t j = 0; j < x->kids->len; j++) out[k++] = (Thing *)x->kids->items[j].p;
        for (int64_t j = 0; j < x->by->used; j++) if (x->by->keys[j]) out[k++] = (Thing *)x->by->vals[j].p;
        if (x->e && x->e->tag == 0) out[k++] = x->e->left;
        for (int j = 0; j < k; j++) {
            if (!out[j] || out[j]->id < 0 || out[j]->id >= mt.n) { msg_bad = 1; return; }
            int fresh = !mt.seen[out[j]->id];
            if (msg_is(out[j], (uint32_t)out[j]->id) && fresh) todo[n++] = out[j];
        }
    }
}
static void msg_check(void *arg) {
    (void)arg;
    Note *note = (Note *)mt.got;
    memset(mt.seen, 0, sizeof mt.seen);
    msg_bad = 0;
    if (note->one != note->two || note->n != 77 || note->text != note->one->name) msg_bad = 1;
    msg_reach(note->one);
    mt.rng = (uint32_t)(uintptr_t)arg;
    for (int i = 0; i < mt.n; i++) (void)msg_rand(4);
    for (int i = 0; i < mt.n; i++) {
        Thing *t = mt.seen[i];           /* NULL if the message did not reach it */
        if (t && !msg_text_ok(t->name, i)) msg_bad = 1;
        if (msg_rand(3)) { uint32_t to = msg_rand((uint32_t)mt.n); if (t) msg_is(t->next, to); } else if (t && t->next) msg_bad = 1;
        uint32_t kids = msg_rand(7);
        if (t && (t->kids->cap != t->kids->len || t->ints->cap != t->ints->len || t->bits->cap != t->bits->len || t->by->cap != t->by->used)) msg_bad = 1;
        if (t && (t->kids->len != (int64_t)kids || !cap_heap_holds(mt.to, (uintptr_t)t->kids))) { msg_bad = 1; return; }
        for (uint32_t k = 0; k < kids; k++) { uint32_t to = msg_rand((uint32_t)mt.n); if (t) msg_is((Thing *)t->kids->items[k].p, to); }
        uint32_t by = msg_rand(12), want[13];
        for (uint32_t k = by; k > 0; k--) want[k] = msg_rand((uint32_t)mt.n);
        int removed = (int)msg_rand(2);
        if (t) {
            if (t->by->len != (int64_t)by - (removed && by ? 1 : 0)) msg_bad = 1;
            for (uint32_t k = by; k > 0; k--) {
                void *v = cap_map_get_p(t->by, msg_text(k));
                if (k == 1 && removed) { if (v) msg_bad = 1; } else msg_is((Thing *)v, want[k]);
            }
        }
        uint32_t c = msg_rand(30);
        if (t) {
            if (t->counts->len != (int64_t)c || t->ints->len != (int64_t)c || t->bits->len != (int64_t)c) { msg_bad = 1; return; }
            for (uint32_t k = c; k > 0; k--) {
                CapOptI v = cap_map_get_oi(t->counts, msg_text(k * 7));
                if (!v.has || v.v != (int64_t)k || t->ints->items[c - k].i != (int64_t)k * 3 || t->bits->items[c - k] != (k % 3 == 0)) msg_bad = 1;
            }
        }
        if (msg_rand(2)) {
            uint32_t tag = msg_rand(2), left = tag == 0 ? msg_rand((uint32_t)mt.n) : 0;
            if (t && (!t->e || t->e->tag != (int64_t)tag)) { msg_bad = 1; return; }
            if (t && tag == 0) { msg_is(t->e->left, left); if (t->e->n != i || t->e->right) msg_bad = 1; }
            if (t && tag == 1 && (t->e->right != t->name || t->e->left)) msg_bad = 1;
        } else if (t && t->e) msg_bad = 1;
    }
}

/* The receiver changes its copy: collections grow out of the message's blocks. */
static void msg_change(void *arg) {
    (void)arg;
    Thing *t = ((Note *)mt.got)->one;
    for (int64_t k = 0; k < 500; k++) {
        cap_list_push(t->kids, cap_vp(t));
        cap_map_set(t->counts, msg_text(1000 + k), cap_vi(k));
        cap_map_set(t->by, msg_text(1000 + k), cap_vp(t));
        Thing *n = (Thing *)cap_alloc(sizeof *n);   /* a young object that only a message block holds */
        n->id = k; n->next = t->next; cap_gc_wb(n);
        t->next = n; cap_gc_wb(t);
        (void)cap_alloc_atomic(200);
    }
}
static void msg_changed(void *arg) {
    (void)arg;
    Thing *t = ((Note *)mt.got)->one, *n = t->next;
    msg_bad = 0;
    for (int64_t k = 499; k >= 0; k--, n = n ? n->next : NULL) if (!n || n->id != k) { msg_bad = 1; return; }
    for (int64_t k = 0; k < 500; k++) {
        CapOptI v = cap_map_get_oi(t->counts, msg_text(1000 + k));
        if (!v.has || v.v != k || cap_map_get_p(t->by, msg_text(1000 + k)) != t) msg_bad = 1;
    }
}

static void msg_take(void) { mt.got = cap_parcel_take(&mt.parcel, mt.to); }

static void msg_heaps(size_t from, size_t to) {
    memset(&mt, 0, sizeof mt);
    mt.from = cap_heap_open(from); mt.to = cap_heap_open(to);
    CHECK(mt.from && mt.to);
    for (int i = 0; i < MSG_THINGS; i++) cap_heap_root(mt.from, (void **)&mt.made[i]);
    cap_heap_root(mt.from, &mt.sender_note);
    cap_heap_root(mt.to, &mt.got);
}
static void msg_close(void) {
    cap_heap_close(mt.from);
    cap_heap_close(mt.to);
}

/* A list of a million things: the walk must not recurse. */
static void msg_build_chain(void *arg) {
    int64_t n = *(int64_t *)arg;
    Thing *head = NULL;
    for (int64_t i = 0; i < n; i++) {
        Thing *t = (Thing *)cap_alloc(sizeof *t);
        t->id = i; t->next = head; cap_gc_wb(t);
        head = t;
        mt.made[0] = head;
    }
    Note note = {head, NULL, 0, NULL};
    mt.fits = cap_parcel_make(&msg_table, SH_NOTE, &note, mt.from, mt.to, &mt.parcel);
}

static void msg_foreign(void) {
    Note note = {(Thing *)mt.got, NULL, 0, NULL};
    (void)cap_parcel_make(&msg_table, SH_NOTE, &note, mt.from, mt.to, &mt.parcel);
}

static void msg_build_address(void *arg) {
    (void)arg;
    void *record = cap_net_address_text("[2a00:1450::1]:443", 18);
    CHECK(record != NULL);
    mt.sender_note = record;
    mt.fits = cap_parcel_make(&msg_table, SH_NOTE2, &record, mt.from, mt.to, &mt.parcel);
}

static void trigger_msg_close(void) { cap_heap_close(mt.to); }
static void msg_hoard(void *arg) {
    (void)arg;
    for (;;) { Thing *t = (Thing *)cap_alloc(sizeof *t); t->next = (Thing *)mt.got; cap_gc_wb(t); mt.got = t; }
}
static void trigger_msg_hoard(void) { cap_heap_run(mt.to, msg_hoard, NULL); }
static void msg_garbage(void *arg) { (void)arg; for (int i = 0; i < 100; i++) (void)cap_alloc_atomic(9000); }

/* Thousands of small messages between two collections, taken in any order: every block is found, by
   its first and its last byte, and the runs that hold them stay few. */
#define MANY_NOTES 6000
static void msg_build_note(void *arg) {
    Note note = {NULL, NULL, 5, NULL};
    mt.fits = cap_parcel_make(&msg_table, SH_NOTE, &note, mt.from, mt.to, (CapParcel *)arg);
}
static void test_many_messages(void) {
    static CapParcel waiting[MANY_NOTES];
    static uintptr_t root[MANY_NOTES];
    msg_heaps((size_t)16 << 20, (size_t)16 << 20);
    mt.rng = 9;
    int made = 1;
    for (int i = 0; i < MANY_NOTES; i++) { cap_heap_run(mt.from, msg_build_note, &waiting[i]); made &= mt.fits == CAP_FITS; }
    CHECK(made);
    for (int i = MANY_NOTES - 1; i > 0; i--) {
        uint32_t j = msg_rand((uint32_t)i + 1);
        CapParcel t = waiting[i]; waiting[i] = waiting[j]; waiting[j] = t;
    }
    int found = 1, ordered = 1, runs = 0;
    for (int i = 0; i < MANY_NOTES; i++) {
        root[i] = (uintptr_t)cap_parcel_take(&waiting[i], mt.to);
        if (mt.to->nrun > runs) runs = mt.to->nrun;
        uint32_t j = msg_rand((uint32_t)i + 1);
        found &= cap_heap_holds(mt.to, root[i]) && cap_heap_holds(mt.to, root[j]) && cap_heap_holds(mt.to, root[j] + sizeof(Note) - 1);
    }
    for (int k = 0; k <= mt.to->nrun; k++)
        for (size_t i = (k ? mt.to->run[k - 1] : 0) + 1; i < (k < mt.to->nrun ? mt.to->run[k] : mt.to->nlarge); i++)
            ordered &= (uintptr_t)mt.to->large[i - 1].base < (uintptr_t)mt.to->large[i].base;
    CHECK(found && ordered && mt.to->nlarge == MANY_NOTES);
    CHECK(runs > 0 && runs <= 13);          /* log2 of 6000 */
    mt.got = (void *)root[17];
    cap_heap_collect_at_rest(mt.to, 1);
    CHECK(mt.to->nlarge == 1 && mt.to->nrun == 0 && ((Note *)mt.got)->n == 5);
    msg_close();
}

/* A Secret and a host handle move: what the sender had is wiped or closed once the message is made, and
   only then. */
typedef struct { CapStr *key; CapHost *handle; } Moved;
static const CapShapeField moved_fields[] = {{offsetof(Moved, key), -1, 1}, {offsetof(Moved, handle), -1, 2}};
static const CapShape moved_shapes[] = {
    {CAP_SHAPE_TEXT, -1, 0, 0, 0, 0}, {CAP_SHAPE_SECRET, -1, 0, 0, 0, 1}, {CAP_SHAPE_HANDLE, -1, 0, 0, 0, 1},
    {CAP_SHAPE_RECORD, -1, sizeof(Moved), 0, 2, 1},
};
static const CapShapes moved_table = {moved_shapes, moved_fields, 4, 2};
static Moved moving;
static void msg_make_moved(void *arg) {
    (void)arg;
    moving.key = (CapStr *)cap_alloc_secret(sizeof(CapStr) + 6);
    moving.key->len = 5;
    memcpy(moving.key->data, "sesam", 5);
    moving.handle = cap_host_new(CAP_HK_ENV);
    moving.handle->fd = dup(1);
    moving.handle->env_names = cap_str_new("HOME,PATH", 9);
}
static void msg_send_moved(void *arg) {
    (void)arg;
    mt.fits = cap_parcel_make(&moved_table, 3, &moving, mt.from, mt.to, &mt.parcel);
}
static void trigger_msg_dependent(void) { cap_heap_run(mt.from, msg_send_moved, NULL); }
static void moved_end(int kind, void *v, void *arg) { (*(int *)arg) += kind == CAP_MOVE_SECRET ? 1 : 100; cap_close_one(kind, v, NULL); }

static int moved_wipes;
static void moved_wiped(const void *p, size_t n) {
    moved_wipes++;
    for (size_t i = 0; i < n; i++) if (((const volatile char *)p)[i]) moved_wipes = 100;
}

static void test_moved_values(void) {
    msg_heaps((size_t)1 << 20, (size_t)1 << 20);
    cap_heap_root(mt.from, (void **)&moving.key);
    cap_heap_root(mt.from, (void **)&moving.handle);
    cap_heap_run(mt.from, msg_make_moved, NULL);
    int fd = moving.handle->fd;
    /* Refused: nothing has moved. */
    size_t quota = mt.to->max_heap;
    mt.to->max_heap = 4096;
    cap_heap_run(mt.from, msg_send_moved, NULL);
    CHECK(mt.fits == CAP_TOO_LARGE && moving.key->len == 5 && memcmp(moving.key->data, "sesam", 5) == 0);
    CHECK(moving.handle->fd == fd && moving.handle->status == 0);
    mt.to->max_heap = quota;
    cap_heap_run(mt.from, msg_send_moved, NULL);
    CHECK(mt.fits == CAP_FITS && moving.key->len == 0 && memcmp(moving.key->data, "\0\0\0\0\0", 5) == 0);
    CHECK(moving.handle->fd == -1 && moving.handle->status == CAP_HE_INVALID_CAPABILITY && fcntl(fd, F_GETFD) >= 0);
    msg_take();
    Moved *got = (Moved *)mt.got;
    CHECK(got->key != moving.key && got->key->len == 5 && memcmp(got->key->data, "sesam", 5) == 0);
    CHECK(got->handle != moving.handle && got->handle->fd == fd && got->handle->status == 0);
    CHECK(cap_heap_holds(mt.to, (uintptr_t)got->handle->env_names) && memcmp(got->handle->env_names->data, "HOME,PATH", 9) == 0);
    cap_heap_collect_at_rest(mt.to, 1);
    CHECK(got->key->len == 5 && got->key->data[4] == 'm');
    /* Closing the sender's old handle leaves the descriptor alone; ending the message closes it. */
    cap_host_close(moving.handle);
    CHECK(fcntl(fd, F_GETFD) >= 0);
    int ended = 0;
    cap_each_move(&moved_table, 3, got, moved_end, &ended);
    CHECK(ended == 101 && got->key->len == 0 && fcntl(fd, F_GETFD) < 0);
    /* The secret's own pages are wiped when the receiver drops it. */
    cap_gc_test_secret_wipe_hook = moved_wiped;
    moved_wipes = 0;
    mt.got = NULL;
    cap_heap_collect_at_rest(mt.to, 1);
    CHECK(moved_wipes == 1 && mt.to->nlarge == 0);
    cap_gc_test_secret_wipe_hook = NULL;
    /* A message that is never handled. */
    cap_heap_run(mt.from, msg_make_moved, NULL);
    cap_heap_run(mt.from, msg_send_moved, NULL);
    cap_each_move(&moved_table, 3, mt.parcel.root, cap_close_one, NULL);
    cap_parcel_drop(&mt.parcel, mt.to);
    CHECK(mt.to->reserved == 0 && mt.to->heap == 0);
    /* A handle that refers to another is never copied. */
    cap_heap_run(mt.from, msg_make_moved, NULL);
    moving.handle->auth = moving.handle;
    CHECK(expect_runtime_panic(trigger_msg_dependent));
    close(moving.handle->fd);
    moving.key = NULL;
    moving.handle = NULL;
    msg_close();
}

/* Several threads each make heaps, fill them past a collection, check what they kept, and close them,
   all out of one pool of quotas and one list of free pages; and all come to one literal at once.
   -fsanitize=thread reports any memory they share without a lock (CAP_THREADS_ONLY, tests/run.sh). */
enum { HEAP_THREADS = 4, HEAP_ROUNDS = 40 };
static int heap_threads_ok[HEAP_THREADS];
static CapStr *heap_threads_lit[HEAP_THREADS];
typedef struct { void *kept; int64_t n; } ThreadActor;
static void thread_actor_fills(void *arg) {
    ThreadActor *a = (ThreadActor *)arg;
    CapList *keep = cap_list_new();
    a->kept = keep;
    for (int64_t i = 0; i < 4000; i++) {
        CapStr *s = cap_str_concat_int(CAP_LIT("n", 1), a->n + i, 0);
        if (i % 10 == 0) cap_list_push(keep, cap_vp(s));
    }
}
static void *thread_heaps(void *arg) {
    int me = *(int *)arg, ok = 1;
    cap_worker_start();
    heap_threads_lit[me] = CAP_LIT("the same", 8);
    for (int r = 0; r < HEAP_ROUNDS; r++) {
        ThreadActor a = {NULL, (int64_t)me * 1000000 + r};
        CapHeap *h = cap_heap_open((size_t)1 << 21);
        if (!h) { ok = 0; break; }
        cap_heap_root(h, &a.kept);
        cap_heap_run(h, thread_actor_fills, &a);
        cap_heap_collect_at_rest(h, r & 1);
        CapList *keep = (CapList *)a.kept;
        for (int64_t i = 0; i < 4000; i += 10) {
            char want[32];
            int n = snprintf(want, sizeof want, "n%lld", (long long)(a.n + i));
            ok = ok && str_is((CapStr *)keep->items[i / 10].p, want, n);
        }
        cap_heap_close(h);
    }
    cap_worker_end();
    heap_threads_ok[me] = ok;
    return NULL;
}
static void test_heaps_on_threads(void) {
    pthread_t t[HEAP_THREADS];
    int me[HEAP_THREADS];
    size_t limit = cap_gc.max_heap, pool_before = cap_heap_pool;
    int shared = cap_heap_shared;
    CapHeap *heaps = cap_gc.next;
    CHECK(cap_heap_reserve((size_t)HEAP_THREADS << 21));
    size_t pool = cap_heap_pool;
    cap_many_workers = 1;
    for (int i = 0; i < HEAP_THREADS; i++) {
        me[i] = i;
        CHECK(cap_worker_create(&t[i], (size_t)1 << 20, thread_heaps, &me[i]) == 0);
    }
    for (int i = 0; i < HEAP_THREADS; i++) CHECK(pthread_join(t[i], NULL) == 0);
    cap_many_workers = 0;
    for (int i = 0; i < HEAP_THREADS; i++) CHECK(heap_threads_ok[i] && heap_threads_lit[i] == heap_threads_lit[0]);
    CHECK(cap_heap_pool == pool && cap_gc.next == heaps);
    size_t free_pages = 0;
    for (CapPage *p = cap_pages.first; p; p = p->next) free_pages += p->owner == NULL;
    CHECK(free_pages == cap_pages.n);
    cap_heap_pool = pool_before;
    cap_heap_shared = shared;
    cap_gc.max_heap = limit;
}

/* Timers fire in the order they are due, and of two due together the first started; taking any out of
   the middle, as stopping an actor does, leaves the rest in order. Checked against a plain search. */
static void test_timers(void) {
    enum { N = 200 };
    static CapReply reply[N];
    static CapTimer t[N];
    static CapActor a;
    CapTimer *table = cap_timers;
    size_t room = cap_timers_cap;
    CHECK(cap_ntimers == 0);
    cap_timers = (CapTimer *)calloc(N, sizeof(CapTimer));
    CHECK(cap_timers != NULL);
    uint64_t x = 1;
    int wrong = 0, live = 0;
    for (int step = 0; step < 20000; step++) {
        x = x * 6364136223846793005ULL + 1442695040888963407ULL;
        int i = (int)((x >> 33) % N);
        if (!reply[i].used) {
            reply[i].used = 1;
            reply[i].asker = &a;
            t[i].due = (int64_t)((x >> 45) % 50);
            t[i].order = (uint64_t)step;
            t[i].to = &reply[i];
            a.pending++;
            cap_timer_place(cap_ntimers++, t[i]);
            live++;
        } else if ((x >> 60) & 1) {
            size_t at = 0;
            while (cap_timers[at].to != &reply[i]) at++;
            wrong += cap_timer_remove(at) != &reply[i];
            reply[i].used = 0;
            live--;
        }
        int first = -1;
        for (int k = 0; k < N; k++)
            if (reply[k].used && (first < 0 || cap_timer_before(&t[k], &t[first]))) first = k;
        wrong += cap_ntimers != (size_t)live || a.pending != live || (first >= 0 && cap_timers[0].to != &reply[first]);
    }
    CHECK(wrong == 0);
    while (cap_ntimers) (void)cap_timer_remove(0);
    CHECK(a.pending == 0);
    free(cap_timers);
    cap_timers = table;
    cap_timers_cap = room;
}

static void test_messages(void) {
    size_t limit = cap_gc.max_heap;
    CHECK(cap_heap_reserve((size_t)1 << 30));
    /* Random graphs, with every collector check on, survive what sender and receiver do next. */
    for (uint32_t seed = 1; seed <= 25; seed++) {
        msg_heaps((size_t)16 << 20, (size_t)16 << 20);
        mt.from->gen_verify = mt.to->gen_verify = 1;
        mt.from->stress = seed % 5 == 0 ? 97 : 0;
        mt.n = seed < 4 ? (int)seed : MSG_THINGS;
        mt.rng = seed;
        size_t main_total = cap_gc.total;
        cap_heap_run(mt.from, msg_build, NULL);
        CHECK(mt.fits == CAP_FITS && mt.to->reserved == mt.parcel.bytes && mt.to->heap == 0);
        CHECK(cap_gc.total == main_total);
        size_t bytes = mt.parcel.bytes;
        cap_heap_run(mt.from, msg_disturb, NULL);
        cap_heap_collect_at_rest(mt.from, 1);
        msg_take();
        CHECK(mt.to->reserved == 0 && mt.to->heap == bytes && mt.parcel.root == NULL);
        mt.to->stress = 211;
        cap_heap_run(mt.to, msg_check, (void *)(uintptr_t)seed);
        CHECK(!msg_bad);
        cap_heap_collect_at_rest(mt.to, seed & 1);
        cap_heap_run(mt.to, msg_check, (void *)(uintptr_t)seed);
        CHECK(!msg_bad);
        cap_heap_run(mt.to, msg_change, NULL);
        cap_heap_collect_at_rest(mt.to, 0);
        cap_heap_run(mt.to, msg_changed, NULL);
        CHECK(!msg_bad);
        mt.got = NULL;
        cap_heap_collect_at_rest(mt.to, 1);
        CHECK(mt.to->live == 0 && mt.to->nlarge == 0);
        msg_close();
    }
    test_many_messages();
    test_moved_values();
    test_timers();
    test_heaps_on_threads();
    /* Long chains, and the three answers a sender can get. */
    msg_heaps((size_t)256 << 20, (size_t)128 << 20);
    int64_t n = 1000000;
    cap_heap_run(mt.from, msg_build_chain, &n);
    CHECK(mt.fits == CAP_FITS);
    CHECK(mt.parcel.bytes >= (size_t)n * sizeof(Thing) && mt.parcel.bytes < (size_t)n * (sizeof(Thing) + 16) + 4096);
    cap_heap_run(mt.from, msg_build_chain, &n);          /* a second does not fit beside the first */
    CHECK(mt.fits == CAP_HEAP_FULL && mt.to->pressed && mt.parcel.root == NULL);
    cap_heap_unpromise(mt.to, mt.to->reserved);          /* the first: its blocks are left to the process */
    msg_close();

    msg_heaps((size_t)16 << 20, (size_t)1 << 20);
    n = 20000;
    cap_heap_run(mt.from, msg_build_chain, &n);
    CHECK(mt.fits == CAP_TOO_LARGE && mt.to->reserved == 0);
    /* Dropping gives the room back. */
    n = 6000;
    cap_heap_run(mt.from, msg_build_chain, &n);
    CHECK(mt.fits == CAP_FITS && mt.to->reserved > 0);
    CHECK(expect_runtime_panic(trigger_msg_close));
    cap_parcel_drop(&mt.parcel, mt.to);
    CHECK(mt.to->reserved == 0 && mt.parcel.bytes == 0);
    /* A receiver whose quota is taken by garbage refuses once, then makes room. */
    mt.to->threshold = (size_t)1 << 30;
    cap_heap_run(mt.to, msg_garbage, NULL);
    cap_heap_run(mt.from, msg_build_chain, &n);
    CHECK(mt.fits == CAP_HEAP_FULL && mt.to->pressed);
    cap_heap_rest(mt.to);
    cap_heap_run(mt.from, msg_build_chain, &n);
    CHECK(mt.fits == CAP_FITS && !mt.to->pressed);
    /* What is promised to a message cannot be allocated by the receiver: it always fits. */
    CHECK(expect_runtime_panic(trigger_msg_hoard));
    mt.got = NULL;
    msg_take();
    CHECK(mt.to->heap <= mt.to->max_heap && ((Note *)mt.got)->one->id == n - 1);
    /* An object of another heap is never copied as if it were the sender's. */
    CHECK(expect_runtime_panic(msg_foreign));
    msg_close();

    msg_heaps((size_t)1 << 20, (size_t)1 << 20);
    cap_heap_run(mt.from, msg_build_address, NULL);
    CHECK(mt.fits == CAP_FITS);
    msg_take();
    CapHost *a = *(CapHost **)mt.got, *b = (CapHost *)mt.sender_note;
    CHECK(a != b && a->kind == CAP_HK_NET_ADDRESS && a->fd == -1 && a->size == 443 && a->domain == 6 && memcmp(a->sa, b->sa, 16) == 0);
    msg_close();
    CHECK(cap_gc.next == NULL && cap_heap_pool == (size_t)1 << 30);
    cap_heap_pool = 0;
    cap_gc.max_heap = limit;
}

/* Every test runs in this frame, which at -O2 holds the inlined locals of many tests (over 70 KB on
   arm64 macOS). It is laid over stack that dyld used before main, so its slots start out holding
   dyld's words, some pointing into memory that mmap later gives the collector again; main clears
   that stack first (see main). */
__attribute__((noinline)) static int run_unit_tests(void) {
    cap_gc_init();
    cap_files = unit_files;
#if defined(__APPLE__)
    /* The collector scans the main thread's stack only up to the top of main's frame. */
    volatile char inside = 0;
    CHECK(cap_worker.main_top != NULL);
    CHECK((uintptr_t)cap_worker.main_top > (uintptr_t)&inside);
    CHECK((uintptr_t)cap_worker.main_top <= (uintptr_t)cap_worker.stack_top);
#endif
    test_gc_large_secret_mapping();
    test_secret_scratch_lifecycle();
    test_siphash_wipe();
    test_siphash_residue();
    test_list_growth_clears_old_storage();
    test_collector_clears_freed_blocks();
#if defined(__linux__)
    test_cmsg_next();
#endif
    test_validators();
    test_escapers();
    test_escape_log();
    test_paths();
    test_ranges();
    test_csv();
    test_secret_eq();
    test_files();
    test_bitwise();
    test_blist_pop_and_unreachable();
    test_net_errno_and_list_limit();
    test_string_allocation_bounds();
    test_gc_allocator_arithmetic();
    test_gc_invariant_checks();
    test_temp_directory_name();
    test_runtime_bound_checks();
    test_runtime_growth_arithmetic();
    test_collections();
    test_map_removal();
    test_map_invariants_once_per_operation();
    test_list_push_checks();
    test_map_probe();
    test_collection_slot_clearing();
    test_arithmetic();
    scrub_stack(16);    /* the 100,000-key map from test_collections must not look live */
    test_gc();
    test_gc_metadata_oom();
    test_gc_release_accounting();
    test_gc_stack_bounds();
    test_gc_collector_frame_not_a_root();
    test_gc_register_root_at_allocator_entry();
    test_gc_entry_frames_over_stale_stack();
    test_secret_page_free_stack();
    test_gc_release();
    test_gc_reuse_released();
    test_gc_limit_releases_spares();
    test_gc_limit_page_releases_spares();
    test_secret_env_name();
    test_secret_env_equals_name();
    test_secret_wipe();
    test_gc_secret_free_slots();
    test_gc_generational();
    test_gc_generational_policy();
    test_program_paths_collections();
    test_program_paths_io();
    test_program_paths_gc_churn();
    test_gc_quarantine();
    test_gc_quarantine_stress();
#if defined(__linux__)
    test_program_paths_fs();
    test_program_paths_net();
    test_program_paths_display();
#endif
    test_actor_heaps();
    test_actor_heap_quarantine();
    test_messages();
    test_worker_state();
    test_worker_output();
#ifndef CAP_ASAN
    test_worker_stack_overflow();
#endif
    printf("runtime unit tests: %d checks, %d failed\n", checks, failures);
    return failures ? 1 : 0;
}

/* Zero the stack below main before run_unit_tests' frame is laid over it, so that its slots hold
   no word from before main that the collector would take for a reference. */
__attribute__((noinline)) static void clear_stack_below_main(void) {
    volatile unsigned char below[256 * 1024];
    for (size_t i = 0; i < sizeof below; i++) below[i] = 0;
}

int main(void) {
    clear_stack_below_main();
#ifdef CAP_THREADS_ONLY
    cap_gc_init();
    test_heaps_on_threads();
    printf("heaps on threads: %d failed\n", failures);
    return failures != 0;
#endif
    /* Not a tail call: main stays on the stack, under dyld's start, for the collector to find. */
    volatile int status = run_unit_tests();
    return status;
}
