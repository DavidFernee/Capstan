/* Browser stand-in for the Capstan runtime, for the renderer. From research/keel-live/capstan_rt.h, which is for games, with sweeping, and taking out of a list, added.
 * The C that capstanc generated includes it, unmodified. Arithmetic, bounds and shift checks are kept, the "proved" ones too, and a failed
 * one stops the program. What a picture makes is dropped at the next; what loading makes is kept, and swept between calls (cap_tidy).
 * This is NOT the Capstan runtime and carries none of its assurance. */
#ifndef CAPSTAN_WEB_SHIM_H
#define CAP_PROGRAM_ENTRY      /* a page has no program to begin */
#define CAPSTAN_WEB_SHIM_H
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
void *memcpy(void *, const void *, size_t); void *memmove(void *, const void *, size_t); void *memset(void *, int, size_t); int memcmp(const void *, const void *, size_t);
typedef struct CapOptI { int64_t v; bool has; } CapOptI;
#define CAP_OPT_NONE ((CapOptI){0,false})
typedef struct CapStr { int64_t len; char data[]; } CapStr;
typedef union CapVal { int64_t i; void *p; } CapVal;
typedef struct CapList { int64_t len, cap; CapVal *items; } CapList;
typedef struct CapBList { int64_t len, cap; bool *items; } CapBList;
typedef struct CapEntry { CapStr *k; CapVal v; } CapEntry;
typedef struct CapMap { int64_t len, cap; CapEntry *e; } CapMap;
typedef struct CapMapProbe { int64_t pos; } CapMapProbe;
typedef struct CapHost CapHost;
static int32_t cap_stopped_at; /* where, for the page to say */
static _Noreturn void cap_stop(int64_t l) { cap_stopped_at = (int32_t)l; __builtin_trap(); }
extern unsigned char __heap_base;
/* Everything made lies one after another from cap_floor to cap_top, each with sixteen bytes before it that say how long it is. What a picture
 * makes is dropped by putting cap_top back. What loading makes is swept by cap_tidy, and loading may then use the holes (cap_reuse). */
typedef struct CapBlock { uint32_t size, kept; struct CapBlock *next; uint32_t spare; } CapBlock;
static uintptr_t cap_floor, cap_top; static bool cap_sealed; static bool cap_reuse; static CapBlock *cap_holes; static size_t cap_made;
static void cap_reach(uintptr_t end) { size_t have = __builtin_wasm_memory_size(0) * 65536u; if (end > have) { size_t more = (end - have + 65535) / 65536 + 64; if (__builtin_wasm_memory_grow(0, more) == (size_t)-1) cap_stop(-2); } }
static void *cap_alloc(size_t n) {
    if (cap_sealed) cap_stop(-5);
    if (n > (size_t)1 << 28) cap_stop(-1);
    n = (n + 15) & ~(size_t)15; cap_made += n;
    if (cap_reuse) for (CapBlock **q = &cap_holes; *q; q = &(*q)->next) { CapBlock *b = *q; if (b->size < n) continue;
        if (b->size - n >= 64) { CapBlock *c = (CapBlock *)((uintptr_t)(b + 1) + n); c->size = (uint32_t)(b->size - n - sizeof *c); c->kept = 0; c->next = b->next; *q = c; b->size = (uint32_t)n; } else *q = b->next;
        b->next = 0; memset(b + 1, 0, b->size); return b + 1; }
    uintptr_t p = cap_top, end = p + sizeof(CapBlock) + n; cap_reach(end); cap_top = end;
    CapBlock *b = (CapBlock *)p; b->size = (uint32_t)n; b->kept = 0; b->next = 0; memset(b + 1, 0, n); return b + 1;
}
/* Keeps what can be reached from what lies between `from` and `to`, and makes holes of the rest. Any number that could be a place is taken for
 * one, so nothing in use is ever lost. Only to be called between calls, when nothing else is held. */
static void cap_tidy(const uint32_t *from, const uint32_t *to) {
    cap_made = 0; size_t slots = (cap_top - cap_floor) / 16 + 1, count = 0; uintptr_t bits_at = cap_top; cap_reach(bits_at + slots / 8 + 1); uint8_t *bits = (uint8_t *)bits_at; memset(bits, 0, slots / 8 + 1);
    for (uintptr_t p = cap_floor; p < cap_top; p += sizeof(CapBlock) + ((CapBlock *)p)->size) { size_t i = (p - cap_floor) / 16; bits[i / 8] |= (uint8_t)(1 << i % 8); ((CapBlock *)p)->kept = 0; count++; }
    uintptr_t todo_at = (bits_at + slots / 8 + 16) & ~(uintptr_t)15; cap_reach(todo_at + count * sizeof(CapBlock *)); CapBlock **todo = (CapBlock **)todo_at; size_t n = 0;
    for (;;) {
        for (; from < to; from++) { uintptr_t v = *from; if (v < cap_floor + sizeof(CapBlock) || v >= cap_top || v % 16) continue; size_t i = (v - sizeof(CapBlock) - cap_floor) / 16; if (!(bits[i / 8] >> i % 8 & 1)) continue;
            CapBlock *b = (CapBlock *)(v - sizeof(CapBlock)); if (!b->kept) { b->kept = 1; todo[n++] = b; } }
        if (!n) break; CapBlock *b = todo[--n]; from = (const uint32_t *)(b + 1); to = from + b->size / 4;
    }
    CapBlock **last = &cap_holes, *hole = 0; cap_holes = 0;
    for (uintptr_t p = cap_floor; p < cap_top;) { CapBlock *b = (CapBlock *)p; p += sizeof *b + b->size; if (b->kept) { hole = 0; continue; } if (hole) { hole->size += (uint32_t)(sizeof *b + b->size); continue; } hole = b; b->next = 0; *last = b; last = &b->next; }
    if (hole) { cap_top = (uintptr_t)hole; CapBlock **q = &cap_holes; while (*q != hole) q = &(*q)->next; *q = 0; }
}
static char cap_perm[1 << 19]; static size_t cap_perm_at;
static CapStr *cap_str_perm(const char *s, int64_t n) {
    size_t b = (sizeof(CapStr) + (size_t)n + 1 + 7) & ~(size_t)7; if (b > sizeof cap_perm - cap_perm_at) cap_stop(-3);
    CapStr *r = (CapStr *)(void *)(cap_perm + cap_perm_at); cap_perm_at += b; r->len = n; if (n) memcpy(r->data, s, (size_t)n); r->data[n] = 0; return r;
}
#define CAP_LIT(s, n) ({ static CapStr *_l; if (!_l) _l = cap_str_perm((s), (n)); _l; })
static CapVal cap_vi(int64_t i) { CapVal v; v.i = i; return v; }
static CapVal cap_vp(void *p) { CapVal v; v.i = 0; v.p = p; return v; }
static CapOptI cap_opt_some(int64_t v) { return (CapOptI){v, true}; }
#define CAP_OV(name, fn) static int64_t name(int64_t a, int64_t b, int64_t l) { int64_t r; if (fn(a, b, &r)) cap_stop(l); return r; }
CAP_OV(cap_add, __builtin_add_overflow) CAP_OV(cap_sub, __builtin_sub_overflow)
static int64_t cap_mul(int64_t a, int64_t b, int64_t l) {
    if ((int32_t)a == a && (int32_t)b == b) return a * b;
    if (!a || !b) return 0;
    uint64_t x = a < 0 ? 0 - (uint64_t)a : (uint64_t)a, y = b < 0 ? 0 - (uint64_t)b : (uint64_t)b, top = (uint64_t)INT64_MAX + ((a < 0) != (b < 0));
    if (x > top / y) cap_stop(l);
    return (int64_t)((uint64_t)a * (uint64_t)b);
}
static int64_t cap_div(int64_t a, int64_t b, int64_t l) { if (!b || (a == INT64_MIN && b == -1)) cap_stop(l); return a / b; }
static int64_t cap_mod(int64_t a, int64_t b, int64_t l) { if (!b) cap_stop(l); return b == -1 ? 0 : a % b; }
static int64_t cap_neg(int64_t a, int64_t l) { if (a == INT64_MIN) cap_stop(l); return -a; }
static int64_t cap_shl(int64_t a, int64_t n, int64_t l) { if (n < 0 || n > 63) cap_stop(l); int64_t r = (int64_t)((uint64_t)a << n); if ((r >> n) != a) cap_stop(l); return r; }
static int64_t cap_sar(int64_t a, int64_t n, int64_t l) { if (n < 0 || n > 63) cap_stop(l); return a >> n; }
static int64_t cap_shr(int64_t a, int64_t n, int64_t l) { if (n < 0 || n > 63) cap_stop(l); return (int64_t)((uint64_t)a >> n); }
static int64_t cap_wrapping_mul(int64_t a, int64_t b) { return (int64_t)((uint64_t)a * (uint64_t)b); }
static _Noreturn void cap_unreachable(int64_t l) { cap_stop(l); }
#define cap_add_proved cap_add
#define cap_sub_proved cap_sub
#define cap_mul_proved cap_mul
#define cap_div_proved cap_div
#define cap_mod_proved cap_mod
#define cap_neg_proved cap_neg
#define cap_shl_proved cap_shl
#define cap_sar_proved cap_sar
#define cap_shr_proved cap_shr
#define cap_gc_wb(x) ((void)(x))
static CapVal cap_list_remove(CapList *l, int64_t i, int64_t w) { if ((uint64_t)i >= (uint64_t)l->len) cap_stop(w); CapVal v = l->items[i]; memmove(l->items + i, l->items + i + 1, (size_t)(l->len - i - 1) * sizeof(CapVal)); l->len--; return v; }
/* Strings */
static CapStr *cap_str_new(const char *s, int64_t n) { if (n < 0) cap_stop(-4); CapStr *r = cap_alloc(sizeof(CapStr) + (size_t)n + 1); r->len = n; if (n) memcpy(r->data, s, (size_t)n); return r; }
static CapStr *cap_str_concat(CapStr *a, CapStr *b, int64_t l) { CapStr *r = cap_alloc(sizeof(CapStr) + (size_t)cap_add(a->len, b->len, l) + 1); r->len = a->len + b->len; memcpy(r->data, a->data, (size_t)a->len); memcpy(r->data + a->len, b->data, (size_t)b->len); return r; }
static bool cap_str_eq(CapStr *a, CapStr *b) { return a->len == b->len && !memcmp(a->data, b->data, (size_t)a->len); }
static int64_t cap_str_at(CapStr *s, int64_t i, int64_t l) { if ((uint64_t)i >= (uint64_t)s->len) cap_stop(l); return (unsigned char)s->data[i]; }
#define cap_str_at_proved cap_str_at
static CapStr *cap_str_slice(CapStr *s, int64_t a, int64_t b, int64_t l) { if (a < 0 || b < a || b > s->len) cap_stop(l); return cap_str_new(s->data + a, b - a); }
static CapStr *cap_int_to_str(int64_t v) { char b[24]; int i = 24; uint64_t u = v < 0 ? 0 - (uint64_t)v : (uint64_t)v; do { b[--i] = (char)('0' + u % 10); u /= 10; } while (u); if (v < 0) b[--i] = '-'; return cap_str_new(b + i, 24 - i); }
static CapStr *cap_str_concat_int(CapStr *a, int64_t v, int64_t l) { return cap_str_concat(a, cap_int_to_str(v), l); }
static CapStr *cap_char_str(int64_t c, int64_t l) { if (c < 0 || c > 255) cap_stop(l); char x = (char)c; return cap_str_new(&x, 1); }
#define cap_taint_char cap_char_str
/* Lists */
static CapList *cap_list_new(void) { return cap_alloc(sizeof(CapList)); }
static void cap_list_push(CapList *l, CapVal v) {
    if (l->len == l->cap) {
        int64_t c = l->cap ? l->cap * 2 : 8; size_t old = (size_t)l->cap * sizeof(CapVal), was = (old + 15) & ~(size_t)15;
        if (old && (uintptr_t)l->items + was == cap_top) { /* last of all: it grows where it is */
            size_t more = (((size_t)c * sizeof(CapVal) + 15) & ~(size_t)15) - was; if (cap_sealed) cap_stop(-5); if (was + more > (size_t)1 << 28) cap_stop(-1);
            cap_reach(cap_top + more); memset((void *)cap_top, 0, more); cap_top += more; ((CapBlock *)(void *)l->items - 1)->size += (uint32_t)more; }
        else { CapVal *n = cap_alloc((size_t)c * sizeof(CapVal)); if (l->len) memcpy(n, l->items, (size_t)l->len * sizeof(CapVal)); l->items = n; }
        l->cap = c;
    }
    l->items[l->len++] = v;
}
static void cap_ilist_push(CapList *l, int64_t v) { cap_list_push(l, cap_vi(v)); }
static CapList *cap_ilist_new_filled(int64_t n, int64_t v, int64_t l) { if (n < 0 || n > (int64_t)1 << 25) cap_stop(l); CapList *r = cap_list_new(); r->items = cap_alloc((size_t)n * sizeof(CapVal)); r->len = r->cap = n; if (v) for (int64_t i = 0; i < n; i++) r->items[i].i = v; return r; }
static CapVal cap_list_get(CapList *l, int64_t i, int64_t n) { if ((uint64_t)i >= (uint64_t)l->len) cap_stop(n); return l->items[i]; }
static void cap_list_set(CapList *l, int64_t i, CapVal v, int64_t n) { if ((uint64_t)i >= (uint64_t)l->len) cap_stop(n); l->items[i] = v; }
#define cap_list_get_proved cap_list_get
#define cap_list_set_proved cap_list_set
static void *cap_list_pop_p(CapList *l) { if (!l->len) return NULL; void *p = l->items[--l->len].p; l->items[l->len].i = 0; return p; }
static void cap_list_sort_i(CapList *l) { for (int64_t i = 1; i < l->len; i++) { CapVal v = l->items[i]; int64_t j = i; while (j > 0 && l->items[j - 1].i > v.i) { l->items[j] = l->items[j - 1]; j--; } l->items[j] = v; } }
static CapBList *cap_blist_new(void) { return cap_alloc(sizeof(CapBList)); }
static void cap_blist_push(CapBList *l, bool v) { if (l->len == l->cap) { int64_t c = l->cap ? l->cap * 2 : 16; bool *n = cap_alloc((size_t)c); if (l->len) memcpy(n, l->items, (size_t)l->len); l->items = n; l->cap = c; } l->items[l->len++] = v; }
static CapBList *cap_blist_new_filled(int64_t n, bool v, int64_t l) { if (n < 0 || n > (int64_t)1 << 27) cap_stop(l); CapBList *r = cap_blist_new(); r->items = cap_alloc((size_t)n); r->len = r->cap = n; if (v) memset(r->items, 1, (size_t)n); return r; }
static bool cap_blist_get(CapBList *l, int64_t i, int64_t n) { if ((uint64_t)i >= (uint64_t)l->len) cap_stop(n); return l->items[i]; }
static void cap_blist_set(CapBList *l, int64_t i, bool v, int64_t n) { if ((uint64_t)i >= (uint64_t)l->len) cap_stop(n); l->items[i] = v; }
static CapStr *cap_join(CapList *p, CapStr *sep, int64_t l) { (void)l; int64_t n = 0; for (int64_t i = 0; i < p->len; i++) n += ((CapStr *)p->items[i].p)->len + (i ? sep->len : 0); CapStr *r = cap_alloc(sizeof(CapStr) + (size_t)n + 1); r->len = n; char *d = r->data; for (int64_t i = 0; i < p->len; i++) { if (i) { memcpy(d, sep->data, (size_t)sep->len); d += sep->len; } CapStr *s = p->items[i].p; memcpy(d, s->data, (size_t)s->len); d += s->len; } return r; }
/* Maps: small ones, looked through in order. */
static CapMap *cap_map_new(void) { return cap_alloc(sizeof(CapMap)); }
static int64_t cap_map_find(CapMap *m, CapStr *k) { for (int64_t i = 0; i < m->len; i++) if (cap_str_eq(m->e[i].k, k)) return i; return -1; }
static void cap_map_set(CapMap *m, CapStr *k, CapVal v) { int64_t i = cap_map_find(m, k); if (i < 0) { if (m->len == m->cap) { int64_t c = m->cap ? m->cap * 2 : 8; CapEntry *n = cap_alloc((size_t)c * sizeof *n); if (m->len) memcpy(n, m->e, (size_t)m->len * sizeof *n); m->e = n; m->cap = c; } i = m->len++; m->e[i].k = k; } m->e[i].v = v; }
static bool cap_map_has(CapMap *m, CapStr *k) { return cap_map_find(m, k) >= 0; }
static void *cap_map_get_p(CapMap *m, CapStr *k) { int64_t i = cap_map_find(m, k); return i < 0 ? NULL : m->e[i].v.p; }
static CapOptI cap_map_get_oi(CapMap *m, CapStr *k) { int64_t i = cap_map_find(m, k); return i < 0 ? CAP_OPT_NONE : cap_opt_some(m->e[i].v.i); }
static int64_t *cap_map_peek_i(CapMap *m, CapStr *k) { int64_t i = cap_map_find(m, k); return i < 0 ? NULL : &m->e[i].v.i; }
static int64_t *cap_map_peek_i_probe(CapMap *m, CapStr *k, CapMapProbe *p) { p->pos = 0; return cap_map_peek_i(m, k); }
static void cap_map_set_probe(CapMap *m, CapStr *k, CapVal v, CapMapProbe *p) { (void)p; cap_map_set(m, k, v); }
static bool cap_map_remove(CapMap *m, CapStr *k) { int64_t i = cap_map_find(m, k); if (i < 0) return false; memmove(m->e + i, m->e + i + 1, (size_t)(--m->len - i) * sizeof *m->e); return true; }
static CapList *cap_map_keys(CapMap *m) { CapList *l = cap_list_new(); for (int64_t i = 0; i < m->len; i++) cap_list_push(l, cap_vp(m->e[i].k)); return l; }
/* What a page has not got: windows, files, a clock, a console. */
static void cap_println(CapStr *s) { (void)s; }
static _Noreturn void cap_exit(int64_t c, int64_t l) { (void)c; cap_stop(l); }
#define CAP_NEVER(t, n, a) static t n a { cap_stop(-9); }
CAP_NEVER(CapHost *, cap_shm_create, (CapHost *a, int64_t n)) CAP_NEVER(int64_t, cap_display_send, (CapHost *c, CapStr *d, CapHost *s, int64_t t)) CAP_NEVER(CapStr *, cap_display_receive, (CapHost *c, int64_t m, int64_t t))
CAP_NEVER(int64_t, cap_display_status, (CapHost *c)) CAP_NEVER(int64_t, cap_dir_write_png, (CapHost *d, CapStr *r, CapStr *x)) CAP_NEVER(void, cap_host_close, (CapHost *h)) CAP_NEVER(int64_t, cap_clock_now_ms, (CapHost *h))
CAP_NEVER(int64_t, cap_shm_write_pixels, (CapHost *m, int64_t o, CapList *p, int64_t f, int64_t c)) CAP_NEVER(CapStr *, cap_validate_ident, (CapStr *t)) CAP_NEVER(CapStr *, cap_escape_json, (CapStr *t)) CAP_NEVER(CapStr *, cap_escape_log, (CapStr *t))
static void cap_gc_init_barriered(void) {} static void cap_preopens_init(void) {}
static int cap_argc; static char **cap_argv; static const char *const *cap_files;
static int cap_main_status(int64_t v, int64_t l) { if (v < 0 || v > 255) cap_stop(l); return (int)v; }
#define fflush(x) ((void)0)
#endif
