/* Joins the C that capstanc made from one display to the page. -DHUD='"hud-wet.c"' names that C. No rule of any display is here.
 * What it makes when it opens is kept; the frame and the step may make nothing, and stop the program if they try. */
#define main cap_unused_main
#include HUD
#undef main
#define API(name) __attribute__((export_name(#name)))
#define MARKS 1400
#define CLIPS 24
static cv_St_Display *the; static CapStr *font[2]; static uintptr_t base_, mark_;
static char said[1024]; static int32_t out[2 + MARKS * 12 + CLIPS * 6];
static cv_St_Hud *hud(void) { if (!the) cap_stop(-6); return cv_fn_display_hud(the); }
API(begin) void begin(void) { cap_sealed = false; cap_top = ((uintptr_t)&__heap_base + 15) & ~(uintptr_t)15; cap_init_globals(); }
/* Room for a font's bytes, kept through every opening. */
API(room) char *room(int k, int n) { if (k < 0 || k > 1 || n < 0) cap_stop(-8); CapStr *s = cap_alloc(sizeof(CapStr) + (size_t)n + 1); s->len = n; font[k] = s; base_ = cap_top; return s->data; }
API(open) int open_(int w, int h, int dens, int l, int t, int r, int b, int touch) {
    cap_sealed = false; cap_top = base_; the = cv_fn_display_open(w, h, dens, l, t, r, b, touch != 0, font[0], font[1]); mark_ = cap_top; return the != 0;
}
API(tell) void tell(int slot, int v) { hud(); cap_sealed = true; cv_fn_display_tell(the, slot, v); cap_sealed = false; }
API(text) char *text(void) { return said; }
API(word) void word(int slot, int n) { hud(); if (n < 0 || n > (int)sizeof said) cap_stop(-8); cap_top = mark_; cv_fn_display_word(the, slot, cap_str_new(said, n)); }
API(step) void step(void) { hud(); cap_sealed = true; cv_fn_display_step(the); cap_sealed = false; }
API(frame) int32_t *frame(void) {
    cv_St_Hud *h = hud(); cap_sealed = true; cv_fn_display_frame(the); cap_sealed = false; int32_t *o = out; int64_t n = h->cv_f_n, c = h->cv_f_clip_n;
    if (n > MARKS || c > CLIPS) cap_stop(-7);
    *o++ = (int32_t)n; *o++ = (int32_t)c; for (int64_t i = 0; i < n * 12; i++) *o++ = (int32_t)h->cv_f_marks->items[i].i; for (int64_t i = 0; i < c * 6; i++) *o++ = (int32_t)h->cv_f_clips->items[i].i; return out;
}
API(lost) int lost(void) { return (int)hud()->cv_f_lost; }
API(rows) int rows(void) { return (int)hud()->cv_f_rows; }
/* The atlas, two bytes a dot, written over the room its list had not used yet: read it before anything else is asked. */
API(atlas) uint8_t *atlas(void) { CapList *l = hud()->cv_f_atlas; cap_top = mark_; uint8_t *o = cap_alloc((size_t)l->len * 2); for (int64_t i = 0; i < l->len; i++) { o[i * 2] = (uint8_t)l->items[i].i; o[i * 2 + 1] = (uint8_t)(l->items[i].i >> 8); } return o; }
API(spots) int32_t *spots(void) { hud(); static int32_t s[1 + 16 * 5]; cv_St_Spots *p = cv_fn_display_spots(the); if (p->cv_f_n > 16) cap_stop(-7); s[0] = (int32_t)p->cv_f_n; for (int64_t i = 0; i < p->cv_f_n * 5; i++) s[i + 1] = (int32_t)p->cv_f_at->items[i].i; return s; }
API(stopped) int stopped(void) { return cap_stopped_at; }
