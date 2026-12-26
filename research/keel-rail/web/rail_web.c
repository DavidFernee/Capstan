/* Joins the C that capstanc made from the train's rules to the page: numbers in and out. No rule of the game is here.
 * What lasts is made in r_new; everything else a call makes is dropped at the next. */
#define main cap_unused_main
#include "rail.c"
#undef main
#define API(name) __attribute__((export_name(#name)))
static cv_St_Run *R; static cv_St_Way *W; static uintptr_t start_, mark_; static float out_[256]; static char name_[64];
static float real(int64_t v) { return (float)((double)v / 268435456.0); }
API(r_new) void r_new(int wet) {
    if (!start_) { cap_top = ((uintptr_t)&__heap_base + 15) & ~(uintptr_t)15; cap_init_globals(); W = cv_fn_to_hawthorn(); start_ = (cap_top + 15) & ~(uintptr_t)15; }
    /* Room for the marks of every stop is taken now, because a list that grows later would grow into what is dropped. */
    cap_top = start_; R = cv_fn_run(W); R->cv_f_wet = wet != 0; for (int i = 0; i < 16; i++) cap_ilist_push(R->cv_f_marks, 0); R->cv_f_marks->len = 0; mark_ = (cap_top + 15) & ~(uintptr_t)15;
}
static cv_St_Mark keep_[16];
static void kept(void) { for (int64_t i = 0; i < R->cv_f_marks->len && i < 16; i++) { cv_St_Mark *m = R->cv_f_marks->items[i].p; if (m != &keep_[i]) { keep_[i] = *m; R->cv_f_marks->items[i].p = &keep_[i]; } } }
/* own: 1 for the driver who drives it well */
API(r_tick) void r_tick(int steps, int handle, int own) {
    for (int i = 0; i < steps; i++) { cap_top = mark_; if (own) { handle = (int)cv_fn_steady_hand(R, W); if (cv_fn_Run__can_shut(R, W) || (cv_fn_Run__can_open(R, W) && cv_fn_Run__left(R, W) < 1500)) cv_fn_Run__press(R, W); }
        cv_fn_Run__tick(R, handle, W); cv_fn_Run__look_back(R, W); kept(); }
}
API(r_press) void r_press(void) { cap_top = mark_; cv_fn_Run__press(R, W); kept(); }
/* Puts the train somewhere, standing or running, for a picture. */
API(r_put) void r_put(float at, float speed, int next) { R->cv_f_at_ = (int64_t)((double)at * 268435456.0); R->cv_f_speed = (int64_t)((double)speed * 268435456.0); if (next >= 0) { R->cv_f_next = next; R->cv_f_stage = 1; R->cv_f_doors = 0; } }
API(r_state) float *r_state(void) {
    cap_top = mark_; float *o = out_; bool more = R->cv_f_next < W->cv_f_stops->len;
    *o++ = real(R->cv_f_at_); *o++ = real(R->cv_f_speed); *o++ = real(R->cv_f_pull); *o++ = real(R->cv_f_brake); *o++ = real(R->cv_f_felt); *o++ = R->cv_f_stage; *o++ = R->cv_f_next; *o++ = (float)R->cv_f_steps / 60; *o++ = R->cv_f_doors / 1000.f; *o++ = R->cv_f_tripped; *o++ = R->cv_f_slipping; *o++ = R->cv_f_handle;
    *o++ = more ? cv_fn_Run__left(R, W) / 1000.f : 0; *o++ = cv_fn_Run__can_open(R, W); *o++ = cv_fn_Run__can_shut(R, W); *o++ = R->cv_f_stage == 0 ? cv_fn_Run__wait_(R, W) : 0; *o++ = cv_fn_limit_at(R->cv_f_at_, W->cv_f_caps); *o++ = cv_fn_Run__ahead(R, W); *o++ = cv_fn_Run__points(R); *o++ = R->cv_f_passed; *o++ = R->cv_f_over / 60.f; *o++ = R->cv_f_rough / 60.f; *o++ = R->cv_f_used / 3.6e6f;
    *o++ = R->cv_f_marks->len; for (int64_t i = 0; i < R->cv_f_marks->len && i < 8; i++) { cv_St_Mark *m = R->cv_f_marks->items[i].p; *o++ = m->cv_f_stop; *o++ = m->cv_f_off / 100.f; *o++ = m->cv_f_late; *o++ = m->cv_f_made; }
    float *l = out_ + 64; *l++ = R->cv_f_lit->len; for (int64_t i = 0; i < R->cv_f_lit->len; i++) *l++ = R->cv_f_lit->items[i].i; return out_;
}
/* What does not change: how many stops, then for each where its platform begins and ends, its side, when it is due and when to go; how many signals and where; how many numbers of limits and those. */
API(r_table) float *r_table(void) {
    float *o = out_ + 128; *o++ = W->cv_f_stops->len; for (int64_t i = 0; i < W->cv_f_stops->len; i++) { cv_St_Stop *s = W->cv_f_stops->items[i].p; *o++ = s->cv_f_from; *o++ = s->cv_f_to; *o++ = s->cv_f_side; *o++ = s->cv_f_due; *o++ = s->cv_f_leave; }
    CapList *l = W->cv_f_posts; *o++ = l->len; for (int64_t i = 0; i < l->len; i++) *o++ = l->items[i].i; l = W->cv_f_caps; *o++ = l->len; for (int64_t i = 0; i < l->len; i++) *o++ = l->items[i].i; return out_ + 128;
}
API(r_name) char *r_name(int i) { CapStr *s = ((cv_St_Stop *)W->cv_f_stops->items[i].p)->cv_f_name; int64_t n = s->len < 63 ? s->len : 63; memcpy(name_, s->data, n); name_[n] = 0; return name_; }
API(r_where) int r_where(void) { return cap_stopped_at; }
