/* Joins the C that capstanc made from the train's rules to the page: numbers in and out. No rule of the game is here.
 * What lasts is made in r_new; everything else a call makes is dropped at the next. */
#define main cap_unused_main
#include "rail.c"
#undef main
#define API(name) __attribute__((export_name(#name)))
static cv_St_Run *R; static cv_St_Way *W; static cv_St_Wreck *K; static CapList *B; static int64_t car_ = -1; static uintptr_t start_, mark_; static int which_ = 0; static float out_[256]; static char name_[64];
static float real(int64_t v) { return (float)((double)v / 268435456.0); }
API(r_new) void r_new(int wet) {
    if (!start_) { cap_top = ((uintptr_t)&__heap_base + 15) & ~(uintptr_t)15; cap_init_globals(); W = cv_fn_way_of(which_); B = cv_fn_level(W->cv_f_high->len); start_ = (cap_top + 15) & ~(uintptr_t)15; }
    K = 0; car_ = -1;
    /* Room for the marks of every stop is taken now, because a list that grows later would grow into what is dropped. */
    cap_top = start_; R = cv_fn_run(W); R->cv_f_wet = wet != 0; for (int i = 0; i < 16; i++) cap_ilist_push(R->cv_f_marks, 0); R->cv_f_marks->len = 0; mark_ = (cap_top + 15) & ~(uintptr_t)15;
}
/* Which way is driven from the next r_new on: 0 to Hawthorn, 1 to 5 the legs to Mernda. */
API(r_way) void r_way(int n) { if (n != which_) { which_ = n; start_ = 0; } }
static cv_St_Mark keep_[16];
static void kept(void) { for (int64_t i = 0; i < R->cv_f_marks->len && i < 16; i++) { cv_St_Mark *m = R->cv_f_marks->items[i].p; if (m != &keep_[i]) { keep_[i] = *m; R->cv_f_marks->items[i].p = &keep_[i]; } } }
/* own: 1 for the driver who drives it well */
API(r_tick) void r_tick(int steps, int handle, int own) {
    for (int i = 0; i < steps; i++) { cap_top = mark_;
        /* About to touch what is in the way: from here every carriage goes by itself. What the wreck is made of has to last, so what is dropped begins after it. */
        if (!K && R->cv_f_stage == 1) { int64_t what = cv_fn_in_the_way(R, car_); if (what) { K = cv_fn_wreck(R, what, W, B, car_); mark_ = (cap_top + 15) & ~(uintptr_t)15; } }
        if (K) { cv_fn_Wreck__tick(K, R); continue; }
        if (own) { handle = (int)cv_fn_steady_hand(R, W); if (cv_fn_Run__can_shut(R, W) || (cv_fn_Run__can_open(R, W) && cv_fn_Run__left(R, W) < 1500)) cv_fn_Run__press(R, W); }
        cv_fn_Run__tick(R, handle, W); cv_fn_Run__look_back(R, W); kept(); }
}
API(r_press) void r_press(void) { if (K) return; cap_top = mark_; cv_fn_Run__press(R, W); kept(); }
/* Puts the train somewhere, standing or running, for a picture. */
API(r_put) void r_put(float at, float speed, int next) { R->cv_f_at_ = (int64_t)((double)at * 268435456.0); R->cv_f_speed = (int64_t)((double)speed * 268435456.0); if (next >= 0) { R->cv_f_next = next; R->cv_f_stage = 1; R->cv_f_doors = 0; } }
API(r_state) float *r_state(void) {
    cap_top = mark_; float *o = out_; bool more = R->cv_f_next < W->cv_f_stops->len;
    *o++ = real(R->cv_f_at_); *o++ = real(R->cv_f_speed); *o++ = real(R->cv_f_pull); *o++ = real(R->cv_f_brake); *o++ = real(R->cv_f_felt); *o++ = R->cv_f_stage; *o++ = R->cv_f_next; *o++ = (float)R->cv_f_steps / 60; *o++ = R->cv_f_doors / 1000.f; *o++ = R->cv_f_tripped; *o++ = R->cv_f_slipping; *o++ = R->cv_f_handle;
    *o++ = more ? cv_fn_Run__left(R, W) / 1000.f : 0; *o++ = cv_fn_Run__can_open(R, W); *o++ = cv_fn_Run__can_shut(R, W); *o++ = R->cv_f_stage == 0 ? cv_fn_Run__wait_(R, W) : 0; *o++ = cv_fn_limit_at(R->cv_f_at_, W->cv_f_caps); *o++ = real(R->cv_f_tail - R->cv_f_at_); *o++ = cv_fn_Run__points(R); *o++ = R->cv_f_passed; *o++ = R->cv_f_over / 60.f; *o++ = R->cv_f_rough / 60.f; *o++ = R->cv_f_used / 3.6e6f;
    *o++ = R->cv_f_marks->len; for (int64_t i = 0; i < R->cv_f_marks->len && i < 8; i++) { cv_St_Mark *m = R->cv_f_marks->items[i].p; *o++ = m->cv_f_stop; *o++ = m->cv_f_off / 100.f; *o++ = m->cv_f_late; *o++ = m->cv_f_made; }
    float *l = out_ + 64; *l++ = R->cv_f_lit->len; for (int64_t i = 0; i < R->cv_f_lit->len; i++) *l++ = R->cv_f_lit->items[i].i; return out_;
}
/* How sharply the line bends, 1/m, + to the right, at ten metres times i: the page knows where the line goes. */
API(r_bend) void r_bend(int i, float v) { if (i >= 0 && i < B->len) B->items[i].i = (int64_t)((double)v * 268435456.0); }
/* A car on the line at so many metres, and the clock put on to when the train would be there. */
API(r_car) void r_car(float at, int seconds) { car_ = (int64_t)((double)at * 268435456.0); R->cv_f_steps = seconds * 60; }
/* A train broken down on the line, its tail at so many metres, and the signals that ought to say so out of order. */
API(r_stuck) void r_stuck(float at, int seconds) { R->cv_f_stuck = (int64_t)((double)at * 268435456.0); R->cv_f_steps = seconds * 60; }
/* The wreck: 0 if there is none, else what was met; whether all is still; seconds since; how fast they met; energy; taken in by crushing; the hardest that each train was thrown; how many
 * things there are; then 11 numbers for each from the lowest: middle along, right, up, yaw, pitch, roll, crushed in front, crushed behind, bogies off in front and behind, speed. */
static float wreck_[256];
API(r_wreck) float *r_wreck(void) {
    float *o = wreck_; if (!K) { *o = 0; return o; } cap_top = mark_; cv_St_Pileup *p = K->cv_f_p; int64_t n = p->cv_f_kinds->len; *o++ = K->cv_f_what; *o++ = K->cv_f_over; *o++ = K->cv_f_ticks / 60.f; *o++ = real(K->cv_f_closing); *o++ = real(K->cv_f_energy); *o++ = real(cv_fn_Pileup__taken(p)); *o++ = real(cv_fn_Wreck__hardest(K, 0)); *o++ = n > 11 ? real(cv_fn_Wreck__hardest(K, 6)) : 0; *o++ = n;
    for (int64_t c = 0; c < n; c++) { *o++ = real(p->cv_f_x->items[c].i); *o++ = real(p->cv_f_y->items[c].i); *o++ = real(p->cv_f_z->items[c].i); *o++ = real(p->cv_f_yaw->items[c].i); *o++ = real(p->cv_f_pitch->items[c].i); *o++ = real(p->cv_f_roll->items[c].i); *o++ = real(cv_fn_Pileup__crushed(p, c, 1)); *o++ = real(cv_fn_Pileup__crushed(p, c, 0)); *o++ = p->cv_f_off->items[2 * c + 1] != 0; *o++ = p->cv_f_off->items[2 * c] != 0; *o++ = real(p->cv_f_vx->items[c].i); }
    return wreck_;
}
/* What does not change: how many stops, then for each where its platform begins and ends, its side, when it is due and when to go; how many signals and where; how many numbers of limits and those. */
API(r_table) float *r_table(void) {
    float *o = out_ + 128; *o++ = W->cv_f_stops->len; for (int64_t i = 0; i < W->cv_f_stops->len; i++) { cv_St_Stop *s = W->cv_f_stops->items[i].p; *o++ = s->cv_f_from; *o++ = s->cv_f_to; *o++ = s->cv_f_side; *o++ = s->cv_f_due; *o++ = s->cv_f_leave; }
    CapList *l = W->cv_f_posts; *o++ = l->len; for (int64_t i = 0; i < l->len; i++) *o++ = l->items[i].i; l = W->cv_f_caps; *o++ = l->len; for (int64_t i = 0; i < l->len; i++) *o++ = l->items[i].i; return out_ + 128;
}
API(r_name) char *r_name(int i) { CapStr *s = ((cv_St_Stop *)W->cv_f_stops->items[i].p)->cv_f_name; int64_t n = s->len < 63 ? s->len : 63; memcpy(name_, s->data, n); name_[n] = 0; return name_; }

/* The bus that replaces the train (lib/bus.cap). Its street is made where the train's run was, so r_new has to be called before a train is driven again. */
static cv_St_Street *S; static cv_St_Bus *U;
static int64_t fixed(float v) { return (int64_t)((double)v * 268435456.0); }
API(r_street) void r_street(int points, int stands) { if (!start_) r_new(0); K = 0; cap_top = start_; S = cv_fn_street(points, stands); mark_ = (cap_top + 15) & ~(uintptr_t)15; }
/* A place in the middle of the lane, how fast one may go there, and how far it is to the kerb on either side. */
API(r_lane) void r_lane(int i, float x, float y, float z, int fast, float left, float right) { S->cv_f_x->items[i].i = fixed(x); S->cv_f_y->items[i].i = fixed(y); S->cv_f_z->items[i].i = fixed(z); S->cv_f_fast->items[i].i = fast; S->cv_f_left->items[i].i = fixed(left); S->cv_f_right->items[i].i = fixed(right); }
API(r_stand) void r_stand(int i, int at) { ((cv_St_Stand *)S->cv_f_stands->items[i].p)->cv_f_at = at; }
API(r_bus) void r_bus(int wet) { cap_top = mark_; cv_fn_Street__ready(S); U = cv_fn_bus(S); U->cv_f_wet = wet != 0; for (int i = 0; i < 16; i++) cap_ilist_push(U->cv_f_marks, 0); U->cv_f_marks->len = 0; mark_ = (cap_top + 15) & ~(uintptr_t)15; }
static void kept_bus(void) { for (int64_t i = 0; i < U->cv_f_marks->len && i < 16; i++) { cv_St_Mark *m = U->cv_f_marks->items[i].p; if (m != &keep_[i]) { keep_[i] = *m; U->cv_f_marks->items[i].p = &keep_[i]; } } }
/* steer: -1000 hard left to 1000. help, 0 to 1000: how much of the steering is done by somebody who keeps to the lane. own: he does the rest too. */
API(r_bus_tick) void r_bus_tick(int steps, int handle, int steer, int help, int own) {
    for (int i = 0; i < steps; i++) { cap_top = mark_; int64_t lane = own || help ? cv_fn_steers_(U, S) : 0; if (own) { help = 1000; steer = 0; handle = (int)cv_fn_bus_hand(U, S); if (cv_fn_Bus__can_shut(U, S) || (cv_fn_Bus__can_open(U, S) && cv_fn_Bus__left(U, S) < 700)) cv_fn_Bus__press(U, S); }
        cv_fn_Bus__tick(U, handle, steer * (1000 - help) / 1000 + lane * help / 1000, S); cv_fn_Bus__look_back(U, S); kept_bus(); }
}
API(r_bus_press) void r_bus_press(void) { cap_top = mark_; cv_fn_Bus__press(U, S); kept_bus(); }
API(r_bus_put) void r_bus_put(float at, float speed, int next) { cap_top = mark_; cv_fn_Bus__put(U, (int)at, fixed(speed), S); if (next >= 0) { U->cv_f_next = next; U->cv_f_stage = 1; U->cv_f_doors = 0; } }
/* In the order of r_state; then from 64 how the bus itself lies. */
API(r_bus_state) float *r_bus_state(void) {
    cap_top = mark_; float *o = out_; bool more = U->cv_f_next < S->cv_f_stands->len; int64_t i = U->cv_f_at_ / 268435456 / 2; if (i >= S->cv_f_fast->len) i = S->cv_f_fast->len - 1;
    *o++ = real(U->cv_f_at_); *o++ = real(U->cv_f_speed); *o++ = real(U->cv_f_pull); *o++ = real(U->cv_f_brake); *o++ = real(U->cv_f_felt); *o++ = U->cv_f_stage; *o++ = U->cv_f_next; *o++ = (float)U->cv_f_steps / 60; *o++ = U->cv_f_doors / 1000.f; *o++ = 0; *o++ = U->cv_f_slipping; *o++ = U->cv_f_handle;
    *o++ = more ? cv_fn_Bus__left(U, S) / 1000.f : 0; *o++ = cv_fn_Bus__can_open(U, S); *o++ = cv_fn_Bus__can_shut(U, S); *o++ = U->cv_f_stage == 0 ? cv_fn_Bus__wait_(U, S) : 0; *o++ = S->cv_f_fast->items[i].i; *o++ = -9; *o++ = cv_fn_Bus__points(U); *o++ = U->cv_f_kerbs; *o++ = U->cv_f_over / 60.f; *o++ = U->cv_f_rough / 60.f; *o++ = U->cv_f_used / 3.6e6f;
    *o++ = U->cv_f_marks->len; for (int64_t k = 0; k < U->cv_f_marks->len && k < 8; k++) { cv_St_Mark *m = U->cv_f_marks->items[k].p; *o++ = m->cv_f_stop; *o++ = m->cv_f_off / 100.f; *o++ = m->cv_f_late; *o++ = m->cv_f_made; }
    o = out_ + 64; *o++ = real(U->cv_f_x); *o++ = real(U->cv_f_z); *o++ = real(U->cv_f_dx); *o++ = real(U->cv_f_dz); *o++ = real(U->cv_f_wheel); *o++ = real(U->cv_f_turned); *o++ = real(U->cv_f_side); *o++ = real(U->cv_f_off); *o++ = U->cv_f_kerbed; *o++ = U->cv_f_strayed / 60.f; return out_;
}
/* When the bus is due at each stop, and when it goes. */
API(r_bus_times) float *r_bus_times(void) { float *o = out_ + 128; for (int64_t i = 0; i < S->cv_f_stands->len; i++) { cv_St_Stand *s = S->cv_f_stands->items[i].p; *o++ = s->cv_f_due; *o++ = s->cv_f_leave; } return out_ + 128; }
API(r_where) int r_where(void) { return cap_stopped_at; }
