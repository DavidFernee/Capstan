/* Joins the C that capstanc made from the house to the page. No rule of any screen is here: it passes
 * touches, fingers and events in, and one picture and the words for it out. */
#include "capstan_rt.h"
/* Three things the house needs that the pilot did not: there is no collector to tell about a root, and a number
 * may be read back from its own digits. */
static void cap_gc_root(void **at) { (void)at; }
static CapOptI cap_opt_unbox(const int64_t *p) { return p ? (CapOptI){*p, true} : CAP_OPT_NONE; }
static int64_t *cap_validate_int(CapStr *t) {
    int64_t i = 0, v = 0; bool neg = t->len > 0 && t->data[0] == '-'; if (neg) i = 1;
    if (t->len == i || t->len > 18 || (t->data[i] == '0' && (neg || t->len > 1))) return 0;
    for (; i < t->len; i++) { if (t->data[i] < '0' || t->data[i] > '9') return 0; v = v * 10 + t->data[i] - '0'; }
    int64_t *r = cap_alloc(sizeof *r); *r = neg ? -v : v; return r;
}
#define main cap_unused_main
#include "schooner-home-web.c"
#undef main
#define API(name) __attribute__((export_name(#name)))
#define MOST (2880 * 1620)
static CapStr *font[2]; static CapList *fonts; static cv_St_Home *home; static uint8_t *out; static char said[2048];
static cv_St_Pixmap *screen[2], *sky[2]; static CapList *sky_is[2];
static void ready(void) { if (!home) cap_stop(-6); }
API(begin) void begin(void) { cap_top = ((uintptr_t)&__heap_base + 15) & ~(uintptr_t)15; cap_init_globals(); }
API(room) char *room(int k, int n) { if (k < 0 || k > 1 || n < 0) cap_stop(-8); font[k] = cap_alloc(sizeof(CapStr) + (size_t)n + 1); font[k]->len = n; return font[k]->data; }
static void shape(bool tall) {
    if (!screen[tall]) {
        int w = (int)cv_fn_wide_of(tall) * 2, h = (int)cv_fn_high_of(tall) * 2;
        screen[tall] = cv_fn_new_pixmap(w, h); sky[tall] = cv_fn_new_pixmap(w, h); sky_is[tall] = cap_list_new(); cap_list_push(sky_is[tall], cap_vi(-1));
    }
    home->cv_f_tall = tall;
}
API(open) int open_(int minute, int tall) {
    fonts = cap_list_new();
    for (int i = 0; i < 2; i++) { cv_St_Font *f = cv_fn_font_load(font[i]); if (!f) return 0; cap_list_push(fonts, cap_vp(f)); }
    out = cap_alloc((size_t)MOST * 4); home = cv_fn_home_open(minute, tall != 0); shape(tall != 0); return 1;
}
API(again) void again(int minute) { ready(); home = cv_fn_home_open(minute, home->cv_f_tall); }
API(tall) void tall_(int v) { ready(); shape(v != 0); }
API(touch) void touch(int x, int y) { ready(); cv_fn_home_touch(home, x, y); }
API(step) void step(int by) { ready(); cv_fn_home_step(home, by < 0 ? -1 : 1); }
API(press) void press(void) { ready(); cv_fn_home_press(home); }
API(finger) void finger(int who) { ready(); cv_fn_home_finger(home, who); }
API(happens) void happens(int k) { ready(); cv_fn_home_happens(home, k); }
API(type) void type(int c) { ready(); cv_fn_home_type(home, c); }
API(typed) void typed(void) { ready(); cv_fn_home_typed(home); }
API(panel) void panel(int k) { ready(); cv_fn_home_do(home, cv_g_DO_PANEL, k); }
API(minute) void minute(void) { ready(); cv_fn_home_minute(home); }
API(second) int second(void) { ready(); return cv_fn_home_second(home); }
API(sky_due) int sky_due(void) { ready(); return sky_is[home->cv_f_tall]->items[0].i != cv_fn_sky_of(home); }
/* What a touch changes is kept: it is small. A drawing makes much more, and all of it is dropped but the fonts'
 * letters, which they keep the first time each is drawn, and what can be touched, which is made again after. */
static CapStr *once(bool dry) {
    bool t = home->cv_f_tall; cv_St_Pen *p = cap_alloc(sizeof *p); p->cv_f_cv = cv_fn_new_canvas(screen[t]); p->cv_f_fonts = fonts;
    if (dry) cv_fn_Canvas__push_clip(p->cv_f_cv, cv_fn_rect(0, 0, 0, 0));
    return cv_fn_home_draw(p, home, sky[t]);
}
static int64_t kept(void) { int64_t n = 0; for (int64_t i = 0; i < fonts->len; i++) { cv_St_Font *a = fonts->items[i].p; n = n * 100003 + a->cv_f_cached + (int64_t)(uintptr_t)a->cv_f_cache; } return n; }
typedef struct { int64_t x, y, w, h, act, about; } Place;
API(draw) uint8_t *draw(void) {
    ready(); bool t = home->cv_f_tall; uintptr_t m = cap_top;
    cv_fn_home_sky(home, sky[t], sky_is[t]); cap_top = m;
    int64_t was = kept(); once(true); if (kept() == was) cap_top = m; else m = cap_top;
    was = kept(); CapStr *s = once(false);
    size_t n = (size_t)s->len; if (n > sizeof said - 1) n = sizeof said - 1; memcpy(said, s->data, n); said[n] = 0;
    CapVal *px = screen[t]->cv_f_px->items; uint32_t *o = (uint32_t *)(void *)out; size_t all = (size_t)screen[t]->cv_f_px->len;
    for (size_t i = 0; i < all && i < MOST; i++) { uint32_t c = (uint32_t)px[i].i; o[i] = 0xFF000000u | (c & 255) << 16 | (c & 0xFF00) | (c >> 16 & 255); }
    static Place place[64]; int64_t count = home->cv_f_spots->len; if (count > 64) cap_stop(-9);
    for (int64_t i = 0; i < count; i++) { cv_St_Spot *a = home->cv_f_spots->items[i].p; place[i] = (Place){a->cv_f_x, a->cv_f_y, a->cv_f_w, a->cv_f_h, a->cv_f_act, a->cv_f_about}; }
    if (kept() == was) cap_top = m;
    home->cv_f_spots = cap_list_new();
    for (int64_t i = 0; i < count; i++) {
        cv_St_Spot *a = cap_alloc(sizeof *a); memset(a, 0, sizeof *a);
        a->cv_f_x = place[i].x; a->cv_f_y = place[i].y; a->cv_f_w = place[i].w; a->cv_f_h = place[i].h; a->cv_f_act = place[i].act; a->cv_f_about = place[i].about;
        cap_list_push(home->cv_f_spots, cap_vp(a));
    }
    return out;
}
API(words) const char *words(void) { return said; }
API(used) int used(void) { return (int)(cap_top >> 20); }
API(stopped) int stopped(void) { return cap_stopped_at; }
