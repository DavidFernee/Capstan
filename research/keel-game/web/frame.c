/* Joins the C that capstanc made from any game on the shared frame to a page. No rule of any game is here, and nothing is read from a file: a save or
 * a replay goes to the game as it came, as untrusted text. The runtime stand-in is research/keel-live's. -DGAME='"flotsam.c"' names the game's C.
 *
 * What a call makes is dropped at the next, except by open and take, which make a game. A page makes a new one of these for every save that it opens, and
 * goes on with the old one if the save is refused, so memory never grows. */
#define CAP_PROGRAM_ENTRY      /* a page has no program to begin, so no process to check first */
#include "capstan_rt.h"
static int64_t *cap_validate_int(CapStr *t) { /* the same as the Capstan runtime's: plain decimal in 64 bits, with no leading noughts and no "-0" */
    int64_t i = 0, v = 0; bool less = false;
    if (!t->len) return NULL;
    if (t->data[0] == '-') { less = true; i = 1; if (t->len == 1) return NULL; }
    if (t->data[i] == '0' && (less || t->len > i + 1)) return NULL;
    for (; i < t->len; i++) {
        unsigned char c = (unsigned char)t->data[i];
        if (c < '0' || c > '9' || __builtin_mul_overflow(v, 10, &v)) return NULL;
        if (less ? __builtin_sub_overflow(v, c - '0', &v) : __builtin_add_overflow(v, c - '0', &v)) return NULL;
    }
    int64_t *r = cap_alloc(sizeof *r); *r = v; return r;
}
/* What this game's C uses and the stand-in has not got. There is no collector, so there are no roots to tell it. */
#define cap_gc_root(p) ((void)(p))
static CapOptI cap_opt_unbox(int64_t *p) { return p ? cap_opt_some(*p) : CAP_OPT_NONE; }
static CapOptI cap_list_pop_oi(CapList *l) { return l->len ? cap_opt_some(l->items[--l->len].i) : CAP_OPT_NONE; }
#define main cap_unused_main
#include GAME
#undef main
#define API(name) __attribute__((export_name(#name)))
static cv_St_Page *the; static uintptr_t mark_; static CapStr *said, *given;
static void fresh(void) { if (!the) cap_stop(-6); cap_sealed = false; cap_top = mark_; }
API(open) void open_(int seed, int players, int phone) {
    if (the) cap_stop(-8);
    cap_top = ((uintptr_t)&__heap_base + 15) & ~(uintptr_t)15; cap_init_globals(); the = cv_fn_page_new(phone != 0); cv_fn_page_begin(the, seed, players); mark_ = cap_top;
}
/* Somewhere to put so many letters, and then what they are: 0 a save, 1 a replay. */
API(room) char *room(int letters) { fresh(); if (letters < 0 || letters > 8000001) cap_stop(-7); given = cap_alloc(sizeof(CapStr) + (size_t)letters + 1); given->len = letters; return given->data; }
API(take) int take(int what) { if (!the || !given) cap_stop(-6); int r = (int)(what ? cv_fn_page_watch(the, given) : cv_fn_page_load(the, given)); given = NULL; mark_ = cap_top; return r; }
API(pass) int pass(int millionths) { fresh(); cap_sealed = true; int r = (int)cv_fn_page_pass(the, millionths); cap_sealed = false; return r; }
API(tell) void tell(int what, int a, int b, int c) { fresh(); cap_sealed = true; cv_fn_page_tell(the, what, a, b, c); cap_sealed = false; }
API(ask) int ask(int what, int i) { fresh(); return (int)cv_fn_page_ask(the, what, i); }
API(words) const char *words(int what, int i) { fresh(); said = cv_fn_page_words(the, what, i); return said->data; }
API(said_) int said_(void) { return said ? (int)said->len : 0; }
/* The words of a picture are kept by the game until the next one, so they are handed over with it: the shapes, then each saying's place and length. */
API(show) int32_t *show(void) {
    fresh(); CapList *l = cv_fn_page_show(the); int64_t n = l->len, m = cv_fn_page_ask(the, 5, 0);
    int32_t *o = cap_alloc((size_t)(n + 2 * m + 2) * 4); o[0] = (int32_t)n; o[1] = (int32_t)m;
    for (int64_t i = 0; i < n; i++) o[2 + i] = (int32_t)l->items[i].i;
    for (int64_t i = 0; i < m; i++) { CapStr *s = cv_fn_page_words(the, 2, i); o[2 + n + 2 * i] = (int32_t)(uintptr_t)s->data; o[3 + n + 2 * i] = (int32_t)s->len; }
    return o;
}
#ifdef STAGE
/* What the shared renderer draws, each a list with its length before it. */
static int32_t *listed(CapList *l) { int32_t *o = cap_alloc((size_t)(l->len + 1) * 4); o[0] = (int32_t)l->len; for (int64_t i = 0; i < l->len; i++) o[1 + i] = (int32_t)l->items[i].i; return o; }
API(shapes) int shapes(void) { if (!the) cap_stop(-6); cap_sealed = false; int n = (int)cv_fn_page_shapes(the); mark_ = cap_top; return n; }
API(shape) int32_t *shape(int i) { fresh(); return listed(cv_fn_page_shape(the, i)); }
API(stage) int32_t *stage(void) { fresh(); return listed(cv_fn_page_stage(the)); }
#endif
API(stopped) int stopped(void) { return cap_stopped_at; }
