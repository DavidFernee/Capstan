/* Joins the C that capstanc made from the rides' rules to the page: numbers in and out. No rule of any ride is here.
 * What lasts is made in c_new; everything else a call makes is dropped at the next. */
#define main cap_unused_main
#include "carnival.c"
#undef main
#define API(name) __attribute__((export_name(#name)))
static cv_St_Rail *L; static cv_St_Scenic *S; static cv_St_Ride *R; static cv_St_Wheel *W; static cv_St_Chairs *C; static cv_St_Ship *B; static cv_St_Round *G; static cv_St_Floor *F;
static uintptr_t mark_; static float out_[256], line_[4096 * 8];
static float real(int64_t v) { return (float)((double)v / 268435456.0); }
static int64_t fixed(float v) { return (int64_t)((double)v * 268435456.0); }
API(c_new) void c_new(void) {
    cap_top = ((uintptr_t)&__heap_base + 15) & ~(uintptr_t)15; cap_init_globals(); S = cv_fn_luna_railway(); L = cv_fn_rail(S);
    R = cv_fn_ride(L); W = cv_fn_wheel(); C = cv_fn_chairs(); B = cv_fn_ship(); G = cv_fn_round_(); F = cv_fn_floor_(10); mark_ = (cap_top + 15) & ~(uintptr_t)15;
}
/* The railway's line: how many steps, how long it is, where the train stops, where the cable takes hold and lets go; then for each step its place, the way across it, and how far along it is. */
API(c_line) float *c_line(void) {
    float *o = line_; int64_t n = L->cv_f_n; *o++ = n; *o++ = real(L->cv_f_long_); *o++ = real(L->cv_f_stop); *o++ = real(L->cv_f_hook); *o++ = real(L->cv_f_drop); o += 3;
    for (int64_t i = 0; i < n && i < 4090; i++) { cv_St_P3 *p = S->cv_f_at->items[i].p, *r = S->cv_f_right->items[i].p; *o++ = p->cv_f_x / 1000.f; *o++ = p->cv_f_y / 1000.f; *o++ = p->cv_f_z / 1000.f; *o++ = r->cv_f_x / 16384.f; *o++ = r->cv_f_y / 16384.f; *o++ = r->cv_f_z / 16384.f; *o++ = L->cv_f_along->items[i].i / 1000.f; *o++ = 0; }
    return line_;
}
/* brake: 0 to 1000, or under 0 for a brakeman who knows the line. power and wheel: the player's dodgem, if live. */
API(c_tick) void c_tick(int steps, int brake, int live, int power, int wheel) {
    float hit = 0; for (int i = 0; i < steps; i++) { cap_top = mark_; cv_fn_Ride__tick(R, brake < 0 ? cv_fn_brakeman(R, L) : brake, L); cv_fn_Wheel__tick(W); cv_fn_Chairs__tick(C); cv_fn_Ship__tick(B); cv_fn_Round__tick(G); F->cv_f_live = live != 0; if (live) cv_fn_Floor__drive(F, 0, power, wheel); cv_fn_Floor__tick(F); float h = real(F->cv_f_hit); if (h > hit && (!live || F->cv_f_hit_a == 0 || F->cv_f_hit_b == 0)) hit = h; } out_[255] = hit;
}
API(c_release) void c_release(void) { cap_top = mark_; cv_fn_Ride__release(R, L); }
/* Rides begin again from the platform, so that nobody who gets on has to wait. which: 0 railway, 1 wheel, 2 chairs, 3 ship, 4 gallopers, 5 dodgems */
API(c_fresh) void c_fresh(int which) {
    cap_top = mark_; if (which == 0) { R->cv_f_at_ = L->cv_f_stop; R->cv_f_speed = 0; R->cv_f_gain = 0; R->cv_f_shoes = 0; R->cv_f_stage = 0; R->cv_f_laps = 0; }
    if (which == 2) { C->cv_f_ticks = 7 * 120; } if (which == 3) { B->cv_f_ticks = 0; B->cv_f_lean = 0; B->cv_f_swing = fixed(.05f); } if (which == 4) { G->cv_f_ticks = 0; }
}
API(c_put) void c_put(float at, float speed, int stage) { R->cv_f_at_ = fixed(at); R->cv_f_speed = fixed(speed); R->cv_f_stage = stage; }
API(c_state) float *c_state(int bench) {
    cap_top = mark_; float *o = out_; *o++ = real(R->cv_f_at_); *o++ = real(R->cv_f_speed); *o++ = R->cv_f_stage; *o++ = real(R->cv_f_shoes); *o++ = real(R->cv_f_top); *o++ = R->cv_f_air / 120.f; *o++ = real(R->cv_f_light); *o++ = real(R->cv_f_heavy); *o++ = real(R->cv_f_side_); *o++ = real(R->cv_f_heat); *o++ = R->cv_f_laps; *o++ = real(cv_fn_Ride__left(R, L)); *o++ = cv_fn_Ride__stuck(R, L); *o++ = R->cv_f_ticks / 120.f;
    cv_St_P3 *f = cv_fn_Ride__felt(R, bench, L); *o++ = real(f->cv_f_x); *o++ = real(f->cv_f_y); *o++ = real(f->cv_f_z);
    o = out_ + 20; *o++ = real(W->cv_f_turn); *o++ = real(W->cv_f_rate); *o++ = W->cv_f_stopped; for (int i = 0; i < 15; i++) *o++ = real(W->cv_f_lean->items[i].i);
    o = out_ + 40; *o++ = real(C->cv_f_turn); *o++ = real(C->cv_f_rate); *o++ = C->cv_f_stopped; *o++ = real(C->cv_f_out_->items[0].i); *o++ = real(C->cv_f_out_->items[1].i); *o++ = real(B->cv_f_lean); *o++ = real(B->cv_f_swing); *o++ = B->cv_f_stopped; *o++ = real(G->cv_f_turn); *o++ = real(G->cv_f_rate); *o++ = G->cv_f_stopped; *o++ = real(cv_fn_Ship__press(B, 0));
    o = out_ + 60; for (int r = 0; r < 3; r++) for (int i = 0; i < 8; i++) *o++ = real(cv_fn_Round__rises(G, r, i));
    o = out_ + 100; *o++ = F->cv_f_n; for (int64_t i = 0; i < F->cv_f_n; i++) { *o++ = real(F->cv_f_x->items[i].i); *o++ = real(F->cv_f_z->items[i].i); *o++ = real(F->cv_f_head->items[i].i); *o++ = real(F->cv_f_vx->items[i].i); *o++ = real(F->cv_f_vz->items[i].i); }
    return out_;
}
API(c_where) int c_where(void) { return cap_stopped_at; }
