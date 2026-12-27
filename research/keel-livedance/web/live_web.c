/* Joins the C that capstanc made from the dance to the page: numbers in and out. No rule of the dance is here.
 * The page puts three things in: the movement file, the cut of the skirt, and the moment it wants. */
#define main cap_unused_main
#include "live_web.gen.c"
#undef main
static bool cv_fn_is_a_body_(cv_St_Physique *b, cv_St_Stance *p) { uintptr_t was = cap_top; bool y = as_made_is_a_body_(b, p); cap_top = was; return y; }
static cv_St_Stance *cv_fn_nearest_doable(cv_St_Physique *b, cv_St_Stance *asked) {
    static CapVal n[256]; uintptr_t was = (cap_top + 15) & ~(uintptr_t)15; cap_top = was; cv_St_Stance *p = as_made_nearest_doable(b, asked), s = *p; int64_t k = p->cv_f_n->len; if (k > 256) cap_stop(-25);
    memcpy(n, p->cv_f_n->items, (size_t)k * sizeof *n); cap_top = was; p = cap_alloc(sizeof *p); *p = s; p->cv_f_n = cap_ilist_new_filled(k, 0, -26); memcpy(p->cv_f_n->items, n, (size_t)k * sizeof *n); return p;
}
#define API(name) __attribute__((export_name(#name)))
static cv_St_Living *V; static uintptr_t mark_; static bool set_; static char *text_; static int32_t *cut_; static int text_n, cut_n; static float out_[16384];
/* Room for n bytes of movement file and m numbers of the skirt; what was here before is dropped. */
API(room) char *room(int n, int m) {
    if (!set_) { cap_top = ((uintptr_t)&__heap_base + 15) & ~(uintptr_t)15; cap_init_globals(); mark_ = (cap_top + 15) & ~(uintptr_t)15; set_ = true; }
    cap_top = mark_; V = NULL; text_n = n; cut_n = m; text_ = cap_alloc((size_t)n + 1); cut_ = cap_alloc((size_t)m * 4); return text_;
}
API(cut) int32_t *cut(void) { return cut_; }
static CapList *take(int *at) { int n = *at < cut_n ? cut_[(*at)++] : 0; if (n < 0 || n > cut_n - *at) cap_stop(-20); CapList *l = cap_list_new(); for (int i = 0; i < n; i++) cap_ilist_push(l, cut_[(*at)++]); return l; }
enum { PIECE = 400 };
/* Its mending, for a check: 15 numbers a line. */
API(mending) int mending(int i) { CapList *m = V->cv_f_dance->cv_f_mend; return i < m->len ? (int)m->items[i].i : -1 << 30; }
/* How many lines of the dance last read asked for what no body can do, and were put right. */
static int put_right_; API(put_right) int put_right(void) { return put_right_; }
/* Reads the dance and makes it ready for her body. How long it lasts, ms; 0 if it could not be read. */
API(ready) int ready(void) {
    CapStr *s = cap_str_new(text_, text_n); int at = 0; CapList *a = take(&at), *b = take(&at), *c = take(&at);
    cv_St_Dance *d = cv_fn_dance_from(s); int k = (int)cv_fn_Dance__moments(d), one = (int)(d->cv_f_n->len / (k ? k : 1)); if (k < 2) return 0;
    /* A piece at a time; what each leaves behind is dropped, and its numbers kept. */
    put_right_ = 0; CapList *n = cap_ilist_new_filled((int64_t)k * one, 0, -21), *m = cap_ilist_new_filled((int64_t)k * 15, 0, -22); uintptr_t was = (cap_top + 15) & ~(uintptr_t)15;
    for (int i = 0; i < k; i += PIECE) { int to = i + PIECE < k ? i + PIECE : k; cap_top = was; cv_St_Dance *p = cv_fn_part_ready(d, i, to, a); for (int j = i; j < to; j++) put_right_ += memcmp(p->cv_f_n->items + (int64_t)(j - i) * one, d->cv_f_n->items + (int64_t)j * one, (size_t)one * 8) != 0; memcpy(n->items + (int64_t)i * one, p->cv_f_n->items, (size_t)p->cv_f_n->len * 8); memcpy(m->items + (int64_t)i * 15, p->cv_f_mend->items, (size_t)p->cv_f_mend->len * 8); }
    cap_top = was; d = cv_fn_ready_dance(n, m); V = cv_fn_living(d, a, b, c); return (int)cv_fn_Dance__lasts(d);
}
/* The same for a dance that was made ready before: the numbers after the skirt's are its lines and what mends them. */
API(ready_made) int ready_made(void) {
    int at = 0; CapList *a = take(&at), *b = take(&at), *c = take(&at), *n = take(&at), *m = take(&at); cv_St_Dance *d = cv_fn_ready_dance(n, m);
    if (cv_fn_Dance__moments(d) < 2 || m->len != cv_fn_Dance__moments(d) * 15) return 0; V = cv_fn_living(d, a, b, c); return (int)cv_fn_Dance__lasts(d);
}
static uintptr_t kept_;
/* What a step makes is dropped at the next: all that lasts is copied out of the way first. The skirt keeps its lists; the rest is numbers of one moment. */
enum { BARS = 10, SIDES = 2, TILTS = 5 }; static CapList *were_, *sides_, *tilt_;
/* Where her limbs were, which side of the skirt each arm is on and how the skirt leans, are the only things of a step that the next one asks for. */
static void hold_on(void) {
    CapList *l = V->cv_f_t->cv_f_were, *s = V->cv_f_t->cv_f_sides, *t = V->cv_f_t->cv_f_tilt; if (l->len != BARS || s->len != SIDES || t->len != TILTS) cap_stop(-23);
    if (l != were_) { for (int i = 0; i < BARS; i++) { cv_St_Bar_ *a = were_->items[i].p, *b = l->items[i].p; *a->cv_f_a = *b->cv_f_a; *a->cv_f_b = *b->cv_f_b; a->cv_f_ra = b->cv_f_ra; a->cv_f_rb = b->cv_f_rb; } V->cv_f_t->cv_f_were = were_; }
    if (s != sides_) { for (int i = 0; i < SIDES; i++) sides_->items[i] = s->items[i]; V->cv_f_t->cv_f_sides = sides_; }
    if (t != tilt_) { for (int i = 0; i < TILTS; i++) tilt_->items[i] = t->items[i]; V->cv_f_t->cv_f_tilt = tilt_; }
}
API(begin) void begin(int ms) {
    if (!kept_) { were_ = cv_fn_Tutu__limbs(V->cv_f_t, V->cv_f_rest); for (int i = 0; i < BARS; i++) { cv_St_Bar_ *a = were_->items[i].p; a->cv_f_a = cap_alloc(sizeof(cv_St_P3)); a->cv_f_b = cap_alloc(sizeof(cv_St_P3)); } /* places of its own: those of a bar are her joints' */ sides_ = cap_ilist_new_filled(SIDES, 0, -24); tilt_ = cap_ilist_new_filled(TILTS, 0, -25); kept_ = (cap_top + 15) & ~(uintptr_t)15; }
    cap_top = kept_; cv_fn_Living__begin(V, ms); hold_on();
}
API(go) void go(int ms) { if (!kept_) begin(0); cap_top = kept_; cv_fn_Living__go(V, ms); hold_on(); }
API(anew) void anew(void) { kept_ = 0; }
API(at) int at(void) { return (int)V->cv_f_now; }
/* The bones (BORNE_BONES), 12 numbers each, turns first and then shifts in mm/32; the things that give; five doings, eyes aside and up, breath; the hips, the mean place; her twelve limbs, 17 numbers each; her hips and chest, 16 and then 96 and 160; how far each arm is raised; the skirt's points and speeds. */
API(moment) float *moment(void) {
    float *o = out_; CapList *m = V->cv_f_moves; for (int64_t i = 0; i < m->len; i++) *o++ = (float)((double)m->items[i].i / 1048576.0);
    m = V->cv_f_by; for (int64_t i = 0; i < m->len; i++) *o++ = (float)m->items[i].i;
    cv_St_Mood *f = V->cv_f_mood; for (int i = 0; i < 5; i++) *o++ = (float)f->cv_f_does->items[i].i; *o++ = (float)f->cv_f_aside; *o++ = (float)f->cv_f_up; *o++ = (float)f->cv_f_breath;
    cv_St_P3 *p[2] = { ((cv_St_Rig *)V->cv_f_rig)->cv_f_pelvis->cv_f_o, V->cv_f_slow_ }; for (int i = 0; i < 2; i++) { *o++ = (float)p[i]->cv_f_x; *o++ = (float)p[i]->cv_f_y; *o++ = (float)p[i]->cv_f_z; }
    m = V->cv_f_limbs_; for (int64_t i = 0; i < m->len; i++) *o++ = (float)m->items[i].i;
    return out_;
}
static float skirt_[3 * 2 * 16384];
/* The skirt's sheet, 576 points and then their speeds, 1/128 of 1/32 mm. */
API(skirt) float *skirt(void) { float *o = skirt_; CapList *l = V->cv_f_t->cv_f_x; for (int64_t i = 0; i < l->len; i++) *o++ = (float)l->items[i].i; l = V->cv_f_t->cv_f_v; for (int64_t i = 0; i < l->len; i++) *o++ = (float)l->items[i].i; return skirt_; }
API(where) int where(void) { return cap_stopped_at; }
