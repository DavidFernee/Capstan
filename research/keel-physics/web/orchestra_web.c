/* Joins the C that capstanc made from the instruments to a page: numbers in and out. No rule of sound is here. */
#define main cap_unused_main
#include "orchestra.c"
#undef main
#define API(name) __attribute__((export_name(#name)))
static cv_St_Stage *S; static uintptr_t mark_; static double row_[14]; static float out_[96];
API(o_new) void o_new(void) { cap_top = ((uintptr_t)&__heap_base + 15) & ~(uintptr_t)15; cap_init_globals(); S = cv_fn_stage(); mark_ = (cap_top + 15) & ~(uintptr_t)15; }
API(o_row) double *o_row(void) { return row_; }
/* A thousandth of a second from the first n numbers of the row: 48 pairs, left and right, pascals. */
API(o_run) float *o_run(int n) {
    cap_top = mark_; for (int i = 0; i < n; i++) S->cv_f_row->items[i].i = (int64_t)row_[i]; S->cv_f_row->len = n; cv_fn_Stage__plays(S);
    for (int i = 0; i < 96; i++) out_[i] = (float)((double)S->cv_f_out->items[i].i / 268435456.0); return out_;
}
