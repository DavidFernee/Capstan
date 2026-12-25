/* Joins the C that capstanc made from a game to the page, or to the program that checks it without one. No rule of any game is here.
 * -DGAME='"outback.c"' names that C. What the game makes in live_open is kept; what another call makes is dropped at the next. */
#define main cap_unused_main
#include GAME
#undef main
#ifdef __wasm__
#define API(name) __attribute__((export_name(#name)))
#else
#define API(name) static
#endif
static cv_St_Game *the; static uintptr_t mark_; static bool ready_; static CapStr *said;
static void fresh(void) { if (!the) cap_stop(-6); cap_sealed = false; cap_top = mark_; }
/* A list as plain 32-bit numbers, the first saying how many follow. A colour with how thick it is may use all 32 bits. */
static int32_t *flat(CapList *l) {
    int32_t *o = cap_alloc((size_t)(l->len + 1) * 4); o[0] = (int32_t)l->len;
    for (int64_t i = 0; i < l->len; i++) { int64_t v = l->items[i].i; if ((int32_t)v != v && (uint32_t)v != v) cap_stop(-7); o[i + 1] = (int32_t)v; }
    return o;
}
API(open) void open_(int seed, int players) {
    static uintptr_t start; if (!ready_) { start = ((uintptr_t)&__heap_base + 15) & ~(uintptr_t)15; ready_ = true; }
    cap_sealed = false; cap_top = start; cap_init_globals(); the = cv_fn_live_open(seed, players); mark_ = cap_top;
    /* Room for the busiest picture, asked for now and not in the middle of a game. */
    cap_alloc((size_t)6 << 20); cap_top = mark_;
}
API(press) void press(int player, int what, int much) { fresh(); cap_sealed = true; cv_fn_live_press(the, player, what, much); cap_sealed = false; }
API(step) void step(void) { fresh(); cap_sealed = true; cv_fn_live_step(the); cap_sealed = false; }
API(frame) int32_t *frame(void) { fresh(); return flat(cv_fn_live_frame(the)); }
API(get) int get(int player, int what) { fresh(); return (int)cv_fn_live_get(the, player, what); }
API(say) const char *say(int player, int what) { fresh(); said = cv_fn_live_say(the, player, what); return said->data; }
API(said_) int said_(void) { return said ? (int)said->len : 0; }
API(models) int models(void) { fresh(); return (int)cv_fn_live_models(the); }
API(model) int32_t *model(int k) { fresh(); return flat(cv_fn_live_model(the, k)); }
API(reach) int reach(int k) { fresh(); return (int)cv_fn_live_reach(k); }
API(scatter) int32_t *scatter(void) { fresh(); return flat(cv_fn_live_scatter(the)); }
API(stopped) int stopped(void) { return cap_stopped_at; }
