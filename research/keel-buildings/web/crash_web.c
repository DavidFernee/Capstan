/* Joins the C that capstanc made from lib/trial.cap to the page: numbers in and out. No rule of the breaking is here.
 * One trial at a time: b_start drops everything the last one made. */
#define main cap_unused_main
#include "buildings.c"
#undef main
#define API(name) __attribute__((export_name(#name)))
static cv_St_Trial *T; static float out_[4096];
static float m26(int64_t v) { return (float)((double)v / 67108864.0); }
API(b_start) void b_start(int house, int thing, int speed, int high, int way) { cap_top = ((uintptr_t)&__heap_base + 15) & ~(uintptr_t)15; cap_init_globals(); T = cv_fn_trial(house, thing, speed, high, way); }
API(b_run) void b_run(int steps) { cv_fn_Trial__run(T, steps); }
static float *body_(float *o, cv_St_Rigid *b) { const double p = 4294967296.0, q = 1073741824.0; *o++ = (float)(b->cv_f_px / p); *o++ = (float)(b->cv_f_py / p); *o++ = (float)(b->cv_f_pz / p); *o++ = (float)(b->cv_f_qw / q); *o++ = (float)(b->cv_f_qx / q); *o++ = (float)(b->cv_f_qy / q); *o++ = (float)(b->cv_f_qz / q); return o; }
/* First the thing: place, attitude w x y z, half its size, how fast. Then each piece there is, sixteen numbers: which, make, form (0 a box, 1 half a gable), place, attitude, half breadth, height and thickness; where its middle was in the piece it is broken from; whether it is broken. */
API(b_pose) float *b_pose(void) {
    cv_St_Rigid *c = T->cv_f_w->cv_f_bodies->items[T->cv_f_thing].p; float *o = body_(out_ + 1, c); *o++ = m26(T->cv_f_hx); *o++ = m26(T->cv_f_hy); *o++ = m26(T->cv_f_hz); *o++ = m26(c->cv_f_vx); *o++ = m26(c->cv_f_vy); *o++ = m26(c->cv_f_vz);
    cv_St_Building *b = T->cv_f_b; int n = 0; o = out_ + 16; for (int i = 0; i < b->cv_f_pieces->len; i++) { cv_St_Piece *p = b->cv_f_pieces->items[i].p; if (!p->cv_f_on) continue; *o++ = (float)i; *o++ = (float)p->cv_f_make->cv_f_id; *o++ = (float)p->cv_f_form; o = body_(o, b->cv_f_w->cv_f_bodies->items[p->cv_f_body].p); *o++ = m26(p->cv_f_hu); *o++ = m26(p->cv_f_hv); *o++ = m26(p->cv_f_hw); *o++ = m26(p->cv_f_gu); *o++ = m26(p->cv_f_gv); *o++ = p->cv_f_cut; n++; }
    out_[0] = (float)n; return out_; }
/* How many pieces it was built of, still stand, are moving; how many fixings have let go; how many sounds there have been. */
API(b_state) float *b_state(void) { cv_St_Building *b = T->cv_f_b; out_[0] = (float)b->cv_f_made; out_[1] = (float)cv_fn_Building__standing(b); out_[2] = (float)b->cv_f_awake; out_[3] = (float)b->cv_f_loose; out_[4] = (float)b->cv_f_sounded; return out_; }
/* The last 64 things that broke or were struck: place, what happened, of what, joules, which step. */
API(b_heard) float *b_heard(void) { cv_St_Building *b = T->cv_f_b; float *o = out_; for (int i = 0; i < 64; i++) { cv_St_Sound *s = b->cv_f_sounds->items[i].p; *o++ = m26(s->cv_f_x); *o++ = m26(s->cv_f_y); *o++ = m26(s->cv_f_z); *o++ = (float)s->cv_f_kind; *o++ = (float)s->cv_f_make; *o++ = (float)((double)s->cv_f_hard / 268435456.0); *o++ = (float)s->cv_f_tick; } return out_; }
/* The last 48 dents and cracks: which piece, where on it, half their size, what they are, how deep. */
API(b_marks) float *b_marks(void) { cv_St_Building *b = T->cv_f_b; float *o = out_; for (int i = 0; i < 48; i++) { cv_St_Mark *k = b->cv_f_marks->items[i].p; *o++ = (float)k->cv_f_piece; *o++ = m26(k->cv_f_u); *o++ = m26(k->cv_f_v); *o++ = m26(k->cv_f_hu); *o++ = m26(k->cv_f_hv); *o++ = (float)k->cv_f_kind; *o++ = m26(k->cv_f_deep); } return out_; }
API(b_where) int b_where(void) { return cap_stopped_at; }
