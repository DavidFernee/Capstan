/* Joins the C that capstanc made of the film maker to its page. No rule of a film is here. A script or a film goes to Capstan as it came, as untrusted text, and
 * nothing of it comes back but where things are in it. The runtime stand-in is research/keel-live's, with the few things that it has not got, as in research/keel-game/web/frame.c.
 * What a call makes is dropped at the next, except by make and change. A page makes a new one of these for every new script, so memory never grows. */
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
#define cap_gc_root(p) ((void)(p))
static CapOptI cap_opt_unbox(int64_t *p) { return p ? cap_opt_some(*p) : CAP_OPT_NONE; }
static CapOptI cap_list_pop_oi(CapList *l) { return l->len ? cap_opt_some(l->items[--l->len].i) : CAP_OPT_NONE; }
#define main cap_unused_main
#include FILM
#undef main
#define API(name) __attribute__((export_name(#name)))
static cv_St_Page *the; static uintptr_t mark_; static CapStr *said, *given;
static void fresh(void) { if (!the) cap_stop(-6); cap_sealed = false; cap_top = mark_; }
static int32_t *listed(CapList *l) { int32_t *o = cap_alloc((size_t)(l->len + 1) * 4); o[0] = (int32_t)l->len; for (int64_t i = 0; i < l->len; i++) o[1 + i] = (int32_t)l->items[i].i; return o; }
API(open) void open_(void) { if (the) cap_stop(-8); cap_top = ((uintptr_t)&__heap_base + 15) & ~(uintptr_t)15; cap_init_globals(); the = cv_fn_page_new(); mark_ = cap_top; }
/* Somewhere to put so many letters, and then what they are: 0 a film, 1 a script. */
API(room) char *room(int letters) { fresh(); if (letters < 0 || letters > 100000) cap_stop(-7); given = cap_alloc(sizeof(CapStr) + (size_t)letters + 1); given->len = letters; return given->data; }
API(make) int make(int how) { if (!the || !given) cap_stop(-6); int r = (int)cv_fn_page_make(the, how, given); given = NULL; mark_ = cap_top; return r; }
API(change) int change(int what, int i, int j, int which) { fresh(); int r = cv_fn_page_change(the, what, i, j, which); mark_ = cap_top; return r; }
API(back) int back(void) { fresh(); int r = cv_fn_page_back(the); mark_ = cap_top; return r; }
API(ask) int ask(int what, int i, int j) { fresh(); return (int)cv_fn_page_ask(the, what, i, j); }
API(words) const char *words(int what, int i) { fresh(); said = cv_fn_page_words(the, what, i); return said->data; }
API(said_) int said_(void) { return said ? (int)said->len : 0; }
API(shapes) int shapes(int scene) { fresh(); int n = (int)cv_fn_page_shapes(the, scene); return n; }
/* Straight after shapes, and before anything else. */
API(shape) int32_t *shape(int i) { return listed(cv_fn_page_shape(the, i)); }
API(sky) int32_t *sky(int scene) { fresh(); return listed(cv_fn_page_sky(the, scene)); }
API(picture) int32_t *picture(int ms) { fresh(); return listed(cv_fn_page_picture(the, ms)); }
API(stopped) int stopped(void) { return cap_stopped_at; }
