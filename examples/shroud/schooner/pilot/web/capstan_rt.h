/* Browser stand-in for the Capstan runtime, for the Schooner pilot. After examples/shroud/menus/web and research/keel-live.
 * The C that capstanc generated includes it, unmodified. Arithmetic, bounds and shift checks are kept, the "proved" ones too, and a failed
 * one stops the program. There is no collector: door.c says what is kept and what is dropped.
 * This is NOT the Capstan runtime and carries none of its assurance. */
#ifndef CAPSTAN_WEB_SHIM_H
#define CAPSTAN_WEB_SHIM_H
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <string.h>
typedef struct CapOptI { int64_t v; bool has; } CapOptI;
#define CAP_OPT_NONE ((CapOptI){0,false})
typedef struct CapStr { int64_t len; char data[]; } CapStr;
typedef union CapVal { int64_t i; void *p; } CapVal;
typedef struct CapList { int64_t len, cap; CapVal *items; } CapList;
typedef struct CapBList { int64_t len, cap; bool *items; } CapBList;
typedef struct CapEntry { CapStr *k; CapVal v; } CapEntry;
typedef struct CapMap { int64_t len, cap; CapEntry *e; int32_t *at; int64_t slots; } CapMap;
typedef struct CapMapProbe { int64_t pos; } CapMapProbe;
typedef struct CapHost CapHost;
static int32_t cap_stopped_at; /* where, for the page to say */
static _Noreturn void cap_stop(int64_t l) { cap_stopped_at = (int32_t)l; __builtin_trap(); }
extern unsigned char __heap_base;
static uintptr_t cap_top; static bool cap_sealed; /* while a step runs */
static void *cap_alloc(size_t n) {
    if (cap_sealed) cap_stop(-5);
    if (n > (size_t)1 << 28) cap_stop(-1);
    n = (n + 15) & ~(size_t)15;
    uintptr_t p = cap_top, end = p + n;
    size_t have = __builtin_wasm_memory_size(0) * 65536u;
    if (end > have) { size_t more = (end - have + 65535) / 65536 + 64; if (__builtin_wasm_memory_grow(0, more) == (size_t)-1) cap_stop(-2); }
    cap_top = end; memset((void *)p, 0, n); return (void *)p;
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
/* Bytes and ByteBuffer, as in the real runtime. The last block in the arena grows where it is. */
#define CAP_BYTES_MAX ((int64_t)1 << 30)
typedef struct CapByteBuf { int64_t len, cap; CapStr *s; } CapByteBuf;
static CapStr *cap_bytes_of_list(CapList *l, int64_t n) { (void)n; for (int64_t i = 0; i < l->len; i++) if (l->items[i].i < 0 || l->items[i].i > 255) return NULL; CapStr *r = cap_alloc(sizeof(CapStr) + (size_t)l->len + 1); r->len = l->len; for (int64_t i = 0; i < l->len; i++) r->data[i] = (char)l->items[i].i; return r; }
static CapStr *cap_bytes_of_text(CapStr *t) { return t; }
static int64_t cap_bytes_len(CapStr *b) { return b->len; }
static int64_t cap_bytes_at(CapStr *b, int64_t i, int64_t l) { if ((uint64_t)i >= (uint64_t)b->len) cap_stop(l); return (unsigned char)b->data[i]; }
static CapStr *cap_bytes_slice(CapStr *b, int64_t f, int64_t t, int64_t l) { if (f < 0 || t < f || t > b->len) cap_stop(l); return cap_str_new(b->data + f, t - f); }
#define cap_bytes_eq cap_str_eq
static CapByteBuf *cap_byte_buffer(int64_t n, int64_t l) { if (n < 0 || n > CAP_BYTES_MAX) cap_stop(l); CapByteBuf *b = cap_alloc(sizeof *b); b->s = cap_alloc(sizeof(CapStr) + (size_t)n + 1); b->cap = n; return b; }
static void cap_bbuf_reserve(CapByteBuf *b, int64_t more, int64_t l) {
    if (more <= b->cap - b->len) return;
    if (more > CAP_BYTES_MAX - b->len) cap_stop(l);
    int64_t c = b->cap < 4096 ? 4096 : b->cap; while (c < b->len + more) c = c > CAP_BYTES_MAX / 2 ? CAP_BYTES_MAX : c * 2;
    size_t was = (sizeof(CapStr) + (size_t)b->cap + 1 + 15) & ~(size_t)15, now = sizeof(CapStr) + (size_t)c + 1;
    if ((uintptr_t)b->s + was == cap_top) (void)cap_alloc(now - was); else { CapStr *n = cap_alloc(now); memcpy(n->data, b->s->data, (size_t)b->len); b->s = n; }
    b->cap = c;
}
static int64_t cap_bbuf_len(CapByteBuf *b) { return b->len; }
static int64_t cap_bbuf_at(CapByteBuf *b, int64_t i, int64_t l) { if ((uint64_t)i >= (uint64_t)b->len) cap_stop(l); return (unsigned char)b->s->data[i]; }
static void cap_bbuf_set(CapByteBuf *b, int64_t i, int64_t v, int64_t l) { if ((uint64_t)i >= (uint64_t)b->len || v < 0 || v > 255) cap_stop(l); b->s->data[i] = (char)v; }
static void cap_bbuf_push(CapByteBuf *b, int64_t v, int64_t l) { if (v < 0 || v > 255) cap_stop(l); cap_bbuf_reserve(b, 1, l); b->s->data[b->len++] = (char)v; }
static void cap_bbuf_append(CapByteBuf *b, CapStr *x, int64_t l) { cap_bbuf_reserve(b, x->len, l); memcpy(b->s->data + b->len, x->data, (size_t)x->len); b->len += x->len; }
static CapStr *cap_bbuf_freeze(CapByteBuf *b) { CapStr *r = b->s; r->len = b->len; b->s = cap_alloc(sizeof(CapStr) + 1); b->len = b->cap = 0; return r; }
/* Plain decimal only, as in the real runtime: no leading zeros, no "-0", nothing that overflows. */
static int64_t *cap_validate_int(CapStr *t) {
    int64_t i = 0, v = 0; bool neg = false;
    if (!t->len) return NULL;
    if (t->data[0] == '-') { neg = true; i = 1; if (t->len == 1) return NULL; }
    if (t->data[i] == '0' && (neg || t->len > i + 1)) return NULL;
    for (; i < t->len; i++) {
        unsigned char c = (unsigned char)t->data[i];
        if (c < '0' || c > '9') return NULL;
        if (v > INT64_MAX / 10) return NULL;
        v *= 10;
        if (__builtin_add_overflow(v, c - '0', &v)) return NULL;
    }
    int64_t *r = cap_alloc(sizeof *r); *r = neg ? -v : v; return r;
}
static int64_t *cap_validate_range(CapStr *t, int64_t lo, int64_t hi) { int64_t *v = cap_validate_int(t); return !v || *v < lo || *v > hi ? NULL : v; }
static CapOptI cap_opt_unbox(const int64_t *p) { return p ? cap_opt_some(*p) : CAP_OPT_NONE; }
static CapStr *cap_validate_ident(CapStr *t) {
    if (t->len == 0 || t->len > 255) return NULL;
    for (int64_t i = 0; i < t->len; i++) { unsigned char c = (unsigned char)t->data[i]; if (!((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || c == '_' || (c >= '0' && c <= '9' && i > 0))) return NULL; }
    return cap_str_new(t->data, t->len);
}
/* Lists */
static CapList *cap_list_new(void) { return cap_alloc(sizeof(CapList)); }
static void cap_list_push(CapList *l, CapVal v) {
    if (l->len == l->cap) {
        int64_t c = l->cap ? l->cap * 2 : 8; size_t old = (size_t)l->cap * sizeof(CapVal), was = (old + 15) & ~(size_t)15;
        if (old && (uintptr_t)l->items + was == cap_top) (void)cap_alloc((size_t)c * sizeof(CapVal) - was); /* last in the arena: it grows where it is */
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
static CapOptI cap_list_pop_oi(CapList *l) { return l->len ? cap_opt_some(l->items[--l->len].i) : CAP_OPT_NONE; }
static CapList *cap_list_new_filled(int64_t n, CapVal v, int64_t l) { return cap_ilist_new_filled(n, v.i, l); }
static CapVal cap_list_remove(CapList *l, int64_t i, int64_t n) { if ((uint64_t)i >= (uint64_t)l->len) cap_stop(n); CapVal v = l->items[i]; l->len--; memmove(l->items + i, l->items + i + 1, (size_t)(l->len - i) * sizeof(CapVal)); return v; }
static void cap_list_insert(CapList *l, int64_t i, CapVal v, int64_t n) { if ((uint64_t)i > (uint64_t)l->len) cap_stop(n); cap_list_push(l, v); memmove(l->items + i + 1, l->items + i, (size_t)(l->len - 1 - i) * sizeof(CapVal)); l->items[i] = v; }
static void cap_ilist_insert(CapList *l, int64_t i, int64_t v, int64_t n) { cap_list_insert(l, i, cap_vi(v), n); }
#define cap_gc_root(x) ((void)(x))
static void cap_list_sort_i(CapList *l) { for (int64_t i = 1; i < l->len; i++) { CapVal v = l->items[i]; int64_t j = i; while (j > 0 && l->items[j - 1].i > v.i) { l->items[j] = l->items[j - 1]; j--; } l->items[j] = v; } }
static CapBList *cap_blist_new(void) { return cap_alloc(sizeof(CapBList)); }
static void cap_blist_push(CapBList *l, bool v) { if (l->len == l->cap) { int64_t c = l->cap ? l->cap * 2 : 16; bool *n = cap_alloc((size_t)c); if (l->len) memcpy(n, l->items, (size_t)l->len); l->items = n; l->cap = c; } l->items[l->len++] = v; }
static CapBList *cap_blist_new_filled(int64_t n, bool v, int64_t l) { if (n < 0 || n > (int64_t)1 << 27) cap_stop(l); CapBList *r = cap_blist_new(); r->items = cap_alloc((size_t)n); r->len = r->cap = n; if (v) memset(r->items, 1, (size_t)n); return r; }
static bool cap_blist_get(CapBList *l, int64_t i, int64_t n) { if ((uint64_t)i >= (uint64_t)l->len) cap_stop(n); return l->items[i]; }
static void cap_blist_set(CapBList *l, int64_t i, bool v, int64_t n) { if ((uint64_t)i >= (uint64_t)l->len) cap_stop(n); l->items[i] = v; }
static CapStr *cap_join(CapList *p, CapStr *sep, int64_t l) { (void)l; int64_t n = 0; for (int64_t i = 0; i < p->len; i++) n += ((CapStr *)p->items[i].p)->len + (i ? sep->len : 0); CapStr *r = cap_alloc(sizeof(CapStr) + (size_t)n + 1); r->len = n; char *d = r->data; for (int64_t i = 0; i < p->len; i++) { if (i) { memcpy(d, sep->data, (size_t)sep->len); d += sep->len; } CapStr *s = p->items[i].p; memcpy(d, s->data, (size_t)s->len); d += s->len; } return r; }
/* Maps, in the order things were put in, with a table of places to look a key up by: the fonts keep thousands. */
static CapMap *cap_map_new(void) { return cap_alloc(sizeof(CapMap)); }
static uint32_t cap_hash(CapStr *k) { uint32_t h = 2166136261u; for (int64_t i = 0; i < k->len; i++) h = (h ^ (unsigned char)k->data[i]) * 16777619u; return h ^ h >> 15; }
static int64_t cap_map_slot(CapMap *m, CapStr *k) { int64_t i = cap_hash(k) & (m->slots - 1); while (m->at[i] && !cap_str_eq(m->e[m->at[i] - 1].k, k)) i = (i + 1) & (m->slots - 1); return i; }
static int64_t cap_map_find(CapMap *m, CapStr *k) { return m->slots ? m->at[cap_map_slot(m, k)] - 1 : -1; }
static void cap_map_table(CapMap *m) { memset(m->at, 0, (size_t)m->slots * sizeof *m->at); for (int64_t i = 0; i < m->len; i++) m->at[cap_map_slot(m, m->e[i].k)] = (int32_t)(i + 1); }
static void cap_map_set(CapMap *m, CapStr *k, CapVal v) {
    int64_t i = cap_map_find(m, k); if (i >= 0) { m->e[i].v = v; return; }
    if (m->len == m->cap) { int64_t c = m->cap ? m->cap * 2 : 8; CapEntry *n = cap_alloc((size_t)c * sizeof *n); if (m->len) memcpy(n, m->e, (size_t)m->len * sizeof *n); m->e = n; m->cap = c; m->slots = c * 2; m->at = cap_alloc((size_t)m->slots * sizeof *m->at); cap_map_table(m); }
    m->e[m->len].k = k; m->e[m->len].v = v; m->at[cap_map_slot(m, k)] = (int32_t)++m->len;
}
static bool cap_map_has(CapMap *m, CapStr *k) { return cap_map_find(m, k) >= 0; }
static void *cap_map_get_p(CapMap *m, CapStr *k) { int64_t i = cap_map_find(m, k); return i < 0 ? NULL : m->e[i].v.p; }
static CapOptI cap_map_get_oi(CapMap *m, CapStr *k) { int64_t i = cap_map_find(m, k); return i < 0 ? CAP_OPT_NONE : cap_opt_some(m->e[i].v.i); }
static int64_t *cap_map_peek_i(CapMap *m, CapStr *k) { int64_t i = cap_map_find(m, k); return i < 0 ? NULL : &m->e[i].v.i; }
static int64_t *cap_map_peek_i_probe(CapMap *m, CapStr *k, CapMapProbe *p) { p->pos = 0; return cap_map_peek_i(m, k); }
static void cap_map_set_probe(CapMap *m, CapStr *k, CapVal v, CapMapProbe *p) { (void)p; cap_map_set(m, k, v); }
static bool cap_map_remove(CapMap *m, CapStr *k) { int64_t i = cap_map_find(m, k); if (i < 0) return false; memmove(m->e + i, m->e + i + 1, (size_t)(--m->len - i) * sizeof *m->e); cap_map_table(m); return true; }
static CapList *cap_map_keys(CapMap *m) { CapList *l = cap_list_new(); for (int64_t i = 0; i < m->len; i++) cap_list_push(l, cap_vp(m->e[i].k)); return l; }
/* What a page has not got: windows, files, a clock, a console. */
static void cap_println(CapStr *s) { (void)s; }
static _Noreturn void cap_exit(int64_t c, int64_t l) { (void)c; cap_stop(l); }
#define CAP_NEVER(t, n, a) static t n a { cap_stop(-9); }
CAP_NEVER(CapHost *, cap_shm_create, (CapHost *a, int64_t n)) CAP_NEVER(int64_t, cap_display_send, (CapHost *c, CapStr *d, CapHost *s, int64_t t)) CAP_NEVER(CapStr *, cap_display_receive, (CapHost *c, int64_t m, int64_t t))
CAP_NEVER(int64_t, cap_display_status, (CapHost *c)) CAP_NEVER(int64_t, cap_dir_write_png, (CapHost *d, CapStr *r, CapStr *x)) CAP_NEVER(void, cap_host_close, (CapHost *h)) CAP_NEVER(int64_t, cap_clock_now_ms, (CapHost *h))
CAP_NEVER(int64_t, cap_shm_write_pixels, (CapHost *m, int64_t o, CapList *p, int64_t f, int64_t c)) CAP_NEVER(CapStr *, cap_escape_json, (CapStr *t)) CAP_NEVER(CapStr *, cap_escape_log, (CapStr *t))
static void cap_gc_init_barriered(void) {} static void cap_preopens_init(void) {}
static int cap_argc; static char **cap_argv; static const char *const *cap_files;
static int cap_main_status(int64_t v, int64_t l) { if (v < 0 || v > 255) cap_stop(l); return (int)v; }
#define fflush(x) ((void)0)
#endif
