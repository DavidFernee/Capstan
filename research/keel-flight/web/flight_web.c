/* Joins the C that capstanc made from the flight game to the page: numbers in and out. No rule of the game is here.
 * What lasts is made in g_new; everything else a call makes is dropped at the next. */
#define main cap_unused_main
#include "flight.c"
#undef main
#define API(name) __attribute__((export_name(#name)))
static cv_St_Sortie *S; static cv_St_Land *L; static cv_St_Hands *H; static uintptr_t start_, mark_;
static int32_t flat_[400000]; static int16_t *high_; static int land_[5]; static float pose_[64];
static void fresh(void) { cap_top = mark_; if (S) cv_fn_Sortie__wake(S); }
/* The land: the page says how it lies and puts its heights here once, decimetres, before the first flight. It is kept for good. */
API(g_hills) int16_t *g_hills(int x0, int z0, int cell, int wide, int deep) {
    cap_top = ((uintptr_t)&__heap_base + 15) & ~(uintptr_t)15; land_[0] = x0; land_[1] = z0; land_[2] = cell; land_[3] = wide; land_[4] = deep;
    high_ = cap_alloc((size_t)wide * deep * 2); start_ = 0; return high_;
}
API(g_new) void g_new(int mode) {
    if (!start_) {
        cap_init_globals(); L = cv_fn_flat_land(); L->cv_f_x0 = land_[0]; L->cv_f_z0 = land_[1]; L->cv_f_cell = land_[2]; L->cv_f_wide = land_[3]; L->cv_f_deep = land_[4];
        CapList *h = cap_list_new(); for (int i = 0; i < land_[3] * land_[4]; i++) cap_ilist_push(h, high_[i]); L->cv_f_high = h; start_ = (cap_top + 15) & ~(uintptr_t)15;
    }
    cap_top = start_; H = cv_fn_hands_off(); S = NULL; S = cv_fn_sortie(mode); mark_ = cap_top;
}
API(g_tick) void g_tick(int steps, int pull, int roll, int push, int throttle, int flaps, int brake, int wheels) {
    for (int i = 0; i < steps; i++) { fresh(); H->cv_f_pull = pull; H->cv_f_roll = roll; H->cv_f_push = push; H->cv_f_throttle = throttle; H->cv_f_flaps = flaps; H->cv_f_brake = brake; H->cv_f_wheels = wheels != 0; cv_fn_Sortie__tick(S, H, L); cv_fn_Sortie__rest(S); }
}
/* What stands near her: the page writes the numbers, trees first and houses after MOST_TREES of them, and then says how many. See NearHer in flying.cap. */
API(g_near) int32_t *g_near(void) { return flat_; }
API(g_nears) void g_nears(int trees, int houses, int wet) {
    cv_St_NearHer *n = S->cv_f_near; if (trees > 400) trees = 400; if (houses > 60) houses = 60; n->cv_f_trees = trees; n->cv_f_houses = houses; n->cv_f_wet = wet != 0;
    for (int i = 0; i < trees * 3; i++) n->cv_f_tree->items[i].i = flat_[i]; for (int i = 0; i < houses * 6; i++) n->cv_f_house->items[i].i = flat_[1200 + i];
}
API(g_mode) void g_mode(int mode) { S->cv_f_mode = mode; }
static float real(int64_t v) { return (float)((double)v / 268435456.0); }
static float *three_at(float *o, cv_St_Three *t) { o[0] = real(t->cv_f_x); o[1] = real(t->cv_f_y); o[2] = real(t->cv_f_z); return o + 3; }
/* Where she is and how she lies: place, speed, back, up, left; then height over the ground, air speed, engine, flaps, wheels, felt weight, sinking at the last touch, each wheel's give. */
API(g_pose) float *g_pose(void) {
    fresh(); cv_St_Flying *f = S->cv_f_f; float *o = pose_; o = three_at(o, f->cv_f_place); o = three_at(o, f->cv_f_speed); o = three_at(o, f->cv_f_back); o = three_at(o, f->cv_f_up); o = three_at(o, f->cv_f_left);
    *o++ = real(cv_fn_Flying__height(f, L)); *o++ = real(f->cv_f_air); *o++ = real(f->cv_f_power); *o++ = real(f->cv_f_flaps); *o++ = real(f->cv_f_gear); *o++ = real(f->cv_f_felt); *o++ = real(S->cv_f_sank);
    *o++ = real(f->cv_f_pitching); *o++ = real(f->cv_f_rolling); *o++ = real(f->cv_f_yawing);
    for (int i = 0; i < 3; i++) *o++ = real(((cv_St_Wheel *)f->cv_f_legs->items[i].p)->cv_f_squash);
    return pose_;
}
/* How the flight stands: stage, why it ended, gate, how many gates, through the middle, close by, points, what to do next, seconds, wheels touching, stalled; and where the controls are. */
API(g_state) int32_t *g_state(void) {
    fresh(); cv_St_Flying *f = S->cv_f_f; cv_St_Hands *h = S->cv_f_h; int32_t *o = flat_;
    *o++ = (int32_t)S->cv_f_stage; *o++ = (int32_t)f->cv_f_ended; *o++ = (int32_t)S->cv_f_gate; *o++ = (int32_t)cv_fn_Sortie__count(S); *o++ = (int32_t)S->cv_f_clean; *o++ = (int32_t)S->cv_f_close; *o++ = (int32_t)S->cv_f_points; *o++ = (int32_t)cv_fn_Sortie__advice(S); *o++ = (int32_t)(f->cv_f_steps / 120); *o++ = (int32_t)f->cv_f_touching; *o++ = f->cv_f_stalled;
    *o++ = (int32_t)h->cv_f_pull; *o++ = (int32_t)h->cv_f_roll; *o++ = (int32_t)h->cv_f_push; *o++ = (int32_t)h->cv_f_throttle; *o++ = (int32_t)h->cv_f_flaps; *o++ = h->cv_f_wheels; *o++ = (int32_t)S->cv_f_aside; *o++ = (int32_t)cv_fn_Sortie__landing(S); *o++ = (int32_t)cv_fn_Sortie__hoop(S);
    return flat_;
}
/* The gates: x, z and height, metres. */
API(g_gates) int32_t *g_gates(void) { fresh(); CapList *l = S->cv_f_gates; for (int64_t i = 0; i < l->len; i++) flat_[i] = (int32_t)l->items[i].i; return flat_; }
/* What a screen shows: how many numbers, then seven for each triangle. 0 map, 1 flight, 2 engine, 3 and 4 the spare ones, 5 front panel, 6 head-up. */
API(g_glass) int32_t *g_glass(int which, int across) {
    fresh(); cv_St_Told *t = cv_fn_Sortie__told(S, L); cv_St_Glass *g;
    switch (which) { case 0: g = cv_fn_map_screen(t, cv_fn_route_of(S), across); break; case 1: g = cv_fn_flight_screen(t); break; case 2: g = cv_fn_engine_screen(t); break; case 3: g = cv_fn_spare_screen(t, 0); break; case 4: g = cv_fn_spare_screen(t, 1); break; case 5: g = cv_fn_front_panel(t); break; default: g = cv_fn_head_up(t); }
    int64_t n = g->cv_f_t->len; if (n > 399999) n = 399994; flat_[0] = (int32_t)n; for (int64_t i = 0; i < n; i++) flat_[i + 1] = (int32_t)g->cv_f_t->items[i].i;
    return flat_;
}
API(g_where) int g_where(void) { return cap_stopped_at; }
