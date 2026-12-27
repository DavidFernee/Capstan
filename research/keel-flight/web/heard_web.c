/* Joins the C that capstanc made from lib/heard.cap to the page: how she flies goes in, and sound comes out. No rule of the sound is here. */
#define main cap_unused_main
#include "heard.c"
#undef main
#define API(name) __attribute__((export_name(#name)))
static cv_St_Heard *H; static float out_[8192 * 2]; static float in_[16];
static int64_t q28(double v) { return (int64_t)(v * 268435456.0); }
API(h_new) void h_new(int rate, int seed) { cap_top = ((uintptr_t)&__heap_base + 15) & ~(uintptr_t)15; cap_init_globals(); H = cv_fn_heard(rate, seed); }
/* In, in the order of Heard's own list: power, air, along, legs, flaps, torn, ground, scrape, outside, off, stopped. */
API(h_in) float *h_in(void) { return in_; }
API(h_set) void h_set(void) {
    H->cv_f_power = q28(in_[0]); H->cv_f_air = q28(in_[1]); H->cv_f_along = q28(in_[2]); H->cv_f_legs = q28(in_[3]); H->cv_f_flaps = q28(in_[4]); H->cv_f_torn = q28(in_[5]);
    H->cv_f_ground = q28(in_[6]); H->cv_f_scrape = q28(in_[7]); H->cv_f_outside = in_[8] != 0; H->cv_f_off = q28(in_[9]); H->cv_f_stopped = in_[10] != 0;
}
API(h_fresh) void h_fresh(void) { cv_fn_Heard__fresh(H); }
API(h_hit) void h_hit(double hard, int kind) { cv_fn_Heard__hit(H, q28(hard), kind); }
/* So many samples at each ear, left and then right, by turns, Pascals. */
API(h_run) float *h_run(int n) { if (n > 8192) n = 8192; cv_fn_Heard__run(H, n); for (int i = 0; i < n; i++) { out_[i * 2] = (float)((double)H->cv_f_left->items[i].i / 268435456.0); out_[i * 2 + 1] = (float)((double)H->cv_f_right->items[i].i / 268435456.0); } return out_; }
/* What the propeller, the gas generator and the pull have come to: 1 is as fast as they are meant to turn. */
API(h_turns) double h_turns(int which) { return (double)(which == 0 ? H->cv_f_turns : which == 1 ? H->cv_f_gas : which == 2 ? H->cv_f_angle : H->cv_f_pull) / 268435456.0; }
API(h_where) int h_where(void) { return cap_stopped_at; }
