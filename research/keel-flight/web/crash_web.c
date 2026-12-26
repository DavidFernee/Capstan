/* Joins the C that capstanc made from lib/crash.cap to the page: numbers in and out. No rule of the crash is here.
 * One crash at a time: c_start drops everything the last one made. Places are metres from a point near the crash. */
#define main cap_unused_main
#include "crash.c"
#undef main
#define API(name) __attribute__((export_name(#name)))
static cv_St_Wreck *W; static double in_[4400]; static float out_[16384];
static int64_t q28(double v) { return (int64_t)(v * 268435456.0); }
static int64_t f26(double v) { return (int64_t)(v * 67108864.0); }
static float m26(int64_t v) { return (float)((double)v / 67108864.0); }
static float m28(int64_t v) { return (float)((double)v / 268435456.0); }
/* In: place, speed, back, up, left, then turning about back, up and left; then 65 x 65 heights so many metres apart, x first. */
API(c_in) double *c_in(void) { return in_; }
API(c_start) void c_start(int cell, int wheels, int wet, int paved) {
    cap_top = ((uintptr_t)&__heap_base + 15) & ~(uintptr_t)15; cap_init_globals(); CapList *s = cap_list_new(), *h = cap_list_new();
    for (int i = 0; i < 18; i++) cap_ilist_push(s, q28(in_[i])); for (int i = 0; i < 65 * 65; i++) cap_ilist_push(h, f26(in_[18 + i]));
    W = cv_fn_wreck(s, h, 65, cell, wheels != 0, wet != 0, paved != 0);
}
API(c_tree) void c_tree(double x, double z, double foot, double tall) { cv_fn_Wreck__tree(W, f26(x), f26(z), f26(foot), f26(tall)); }
API(c_shed) void c_shed(double x, double z, double foot, double hx, double hz, double turn, double tall) { cv_fn_Wreck__shed(W, f26(x), f26(z), f26(foot), f26(hx), f26(hz), f26(turn), f26(tall)); }
/* A light building, which breaks: where its eave and its top are, whether it is a house, and where along its own sides she meets it. */
API(c_light) void c_light(double x, double z, double foot, double hx, double hz, double turn, double eave, double top, int house, double ax, double az) { cv_fn_Wreck__light(W, f26(x), f26(z), f26(foot), f26(hx), f26(hz), f26(turn), f26(eave), f26(top), house != 0, f26(ax), f26(az)); }
API(c_go) void c_go(void) { cv_fn_Wreck__go(W); }
API(c_run) int c_run(int steps) { cv_fn_Wreck__run(W, steps); return W->cv_f_quiet; }
/* Which of her parts a place on her belongs to, mm. */
API(c_part) int c_part(int x, int y, int z, int lid) { return (int)cv_fn_part_of_her(x, y, z, lid != 0); }
static float *body_(float *o, cv_St_Rigid *b) { *o++ = (float)((double)b->cv_f_px / 4294967296.0); *o++ = (float)((double)b->cv_f_py / 4294967296.0); *o++ = (float)((double)b->cv_f_pz / 4294967296.0); const double q = 1073741824.0; *o++ = (float)(b->cv_f_qw / q); *o++ = (float)(b->cv_f_qx / q); *o++ = (float)(b->cv_f_qy / q); *o++ = (float)(b->cv_f_qz / q); return o; }
/* How things lie: fourteen parts, eight numbers each (there at all, place, attitude w x y z); then the trees the same way, the first number being whether each has come loose. */
API(c_pose) float *c_pose(void) {
    float *o = out_; for (int i = 0; i < 14; i++) { cv_St_Bit *b = W->cv_f_bits->items[i].p; *o++ = b->cv_f_made; o = body_(o, b->cv_f_body); }
    for (int i = 0; i < W->cv_f_trees->len; i++) { cv_St_Rigid *b = W->cv_f_w->cv_f_bodies->items[W->cv_f_trees->items[i].i].p; *o++ = !b->cv_f_held; o = body_(o, b); }
    return out_;
}
/* The sheets of the light buildings: half length, half width and whether it is roof, once; how each lies, as the trees; and how far each of its patches is bowed, metres, or 99 where it has ripped open. */
API(c_sheets) int c_sheets(void) { float *o = out_; for (int i = 0; i < W->cv_f_sheets->len; i++) { cv_St_Sheet *q = W->cv_f_sheets->items[i].p; *o++ = m26(q->cv_f_hu); *o++ = m26(q->cv_f_hv); *o++ = (float)q->cv_f_roof; } return W->cv_f_sheets->len; }
API(c_lie) float *c_lie(void) { float *o = out_; for (int i = 0; i < W->cv_f_sheets->len; i++) { cv_St_Rigid *b = ((cv_St_Bit *)((cv_St_Sheet *)W->cv_f_sheets->items[i].p)->cv_f_bit)->cv_f_body; *o++ = !b->cv_f_held; o = body_(o, b); } return out_; }
API(c_bowed) float *c_bowed(void) { float *o = out_; for (int i = 0; i < W->cv_f_sheets->len; i++) { cv_St_Sheet *q = W->cv_f_sheets->items[i].p; for (int k = 0; k < q->cv_f_bow->len; k++) *o++ = q->cv_f_used->items[k].i >= q->cv_f_gives ? 99.f : m26(q->cv_f_bow->items[k].i); } return out_; }
API(c_out) float *c_out(void) { return out_; }
/* Where her skin is pushed in: part, x y z from the part's middle, how deep; how many come first. */
API(c_dents) float *c_dents(void) { float *o = out_ + 1; int n = 0; for (int i = 0; i < W->cv_f_skins->len; i++) { cv_St_Skin *k = W->cv_f_skins->items[i].p; if (k->cv_f_wheel) continue; *o++ = (float)k->cv_f_part; *o++ = m26(k->cv_f_x); *o++ = m26(k->cv_f_y); *o++ = m26(k->cv_f_z); *o++ = m28(cv_fn_Wreck__dent(W, i)); n++; } out_[0] = (float)n; return out_; }
/* What has happened since the last look: how hard the hardest blow was, how fast anything scrapes, how many joints have gone, how many puffs there have ever been; then the last 64 puffs, eight numbers each. */
API(c_heard) float *c_heard(void) {
    float *o = out_; *o++ = m28(W->cv_f_bang); *o++ = m28(W->cv_f_scrape); *o++ = (float)W->cv_f_torn; *o++ = (float)W->cv_f_puffed; W->cv_f_bang = 0; W->cv_f_scrape = 0;
    for (int i = 0; i < 64; i++) { cv_St_Puff *p = W->cv_f_puffs->items[i].p; *o++ = m26(p->cv_f_x); *o++ = m26(p->cv_f_y); *o++ = m26(p->cv_f_z); *o++ = m26(p->cv_f_vx); *o++ = m26(p->cv_f_vy); *o++ = m26(p->cv_f_vz); *o++ = m26(p->cv_f_size); *o++ = (float)p->cv_f_kind; }
    return out_;
}
API(c_where) int c_where(void) { return cap_stopped_at; }
