/* Joins the C that capstanc made from the television to the page. No rule of any screen is here: it passes
 * buttons and touches in, and one picture and the words for it out. */
#define main cap_unused_main
#include "schooner-tv-web.c"
#undef main
#define API(name) __attribute__((export_name(#name)))
#define WIDE 2880
#define HIGH 1620
static CapStr *font[4]; static CapList *fonts, *sea_is; static cv_St_Tv *tv; static cv_St_Pixmap *screen, *sea, *sheet; static uint8_t *out; static char said[1024];
static void ready(void) { if (!tv) cap_stop(-6); }
API(begin) void begin(void) { cap_top = ((uintptr_t)&__heap_base + 15) & ~(uintptr_t)15; cap_init_globals(); }
API(room) char *room(int k, int n) { if (k < 0 || k > 3 || n < 0) cap_stop(-8); font[k] = cap_alloc(sizeof(CapStr) + (size_t)n + 1); font[k]->len = n; return font[k]->data; }
API(open) int open_(int now) {
    fonts = cap_list_new();
    for (int i = 0; i < 4; i++) { cv_St_Font *f = cv_fn_font_load(font[i]); if (!f) return 0; cap_list_push(fonts, cap_vp(f)); }
    sea_is = cap_list_new(); cap_list_push(sea_is, cap_vi(-1));
    screen = cv_fn_new_pixmap(WIDE, HIGH); sea = cv_fn_new_pixmap(WIDE, HIGH); sheet = cv_fn_new_pixmap(cv_g_SHEET_W, cv_g_SHEET_H); out = cap_alloc((size_t)WIDE * HIGH * 4);
    tv = cv_fn_tv_open(now); return 1;
}
/* A press changes only numbers the television already keeps, so what it made to decide is dropped. */
API(press) void press(int k) { ready(); uintptr_t m = cap_top; cv_fn_tv_press(tv, k); cap_top = m; }
API(touch) void touch(int x, int y) { ready(); uintptr_t m = cap_top; cv_fn_tv_touch(tv, x, y); cap_top = m; }
API(letter) void letter(int k) { ready(); if (k < 0 || k > 27 || tv->cv_f_screen != cv_g_ON_FIND) return; cv_fn_type_letter(tv, k); }
API(hear) void hear(int c) { ready(); uintptr_t m = cap_top; cv_fn_tv_hear(tv, c); cap_top = m; }
API(hearing) int hearing(void) { ready(); return tv->cv_f_hearing; }
API(go) void go(int berth) { ready(); uintptr_t m = cap_top; cv_fn_tv_go(tv, berth); cap_top = m; }
API(signed_in) void signed_in(void) { ready(); cv_fn_tv_signed_in(tv); }
API(second) int second(void) { ready(); uintptr_t m = cap_top; int r = cv_fn_tv_second(tv); cap_top = m; return r; }
API(sea_due) int sea_due(void) { ready(); return sea_is->items[0].i != cv_fn_Tv__setting(tv, cv_g_SET_PICTURE); }
API(aloud) int aloud(void) { ready(); return (int)cv_fn_Tv__setting(tv, cv_g_SET_ALOUD); }
API(where) int where(void) { ready(); return (int)tv->cv_f_screen; }
/* The fonts keep each letter the first time it is drawn; anything else a drawing makes is dropped. So the
 * screen is gone over once with nothing in reach of the pen, for the letters, and then drawn. */
static CapStr *once(bool dry) {
    cv_St_Pen *p = cap_alloc(sizeof *p); p->cv_f_cv = cv_fn_new_canvas(screen); p->cv_f_fonts = fonts;
    if (dry) cv_fn_Canvas__push_clip(p->cv_f_cv, cv_fn_rect(0, 0, 0, 0));
    return cv_fn_tv_draw(p, tv, sea, sheet);
}
static int64_t kept(void) { int64_t n = 0; for (int64_t i = 0; i < fonts->len; i++) { cv_St_Font *a = fonts->items[i].p; n = n * 100003 + a->cv_f_cached + (int64_t)(uintptr_t)a->cv_f_cache; } return n; }
API(draw) uint8_t *draw(void) {
    ready(); uintptr_t m = cap_top;
    cv_fn_tv_sea(tv, sea, sea_is); cap_top = m;
    int64_t was = kept(); once(true); if (kept() == was) cap_top = m; else m = cap_top;
    was = kept(); CapStr *s = once(false);
    size_t n = (size_t)s->len; if (n > sizeof said - 1) n = sizeof said - 1; memcpy(said, s->data, n); said[n] = 0;
    CapVal *px = screen->cv_f_px->items; uint32_t *o = (uint32_t *)(void *)out;
    for (size_t i = 0; i < (size_t)WIDE * HIGH; i++) { uint32_t c = (uint32_t)px[i].i; o[i] = 0xFF000000u | (c & 255) << 16 | (c & 0xFF00) | (c >> 16 & 255); }
    if (kept() == was) cap_top = m;
    return out;
}
/* The games' covers come in once, as red, green, blue and alpha, where the picture goes out. */
API(covers_room) uint8_t *covers_room(void) { ready(); if (cv_g_SHEET_W * cv_g_SHEET_H > WIDE * HIGH) cap_stop(-7); return out; }
API(covers) void covers(void) { ready(); for (int i = 0; i < cv_g_SHEET_W * cv_g_SHEET_H; i++) sheet->cv_f_px->items[i].i = 0xFF000000ll | (int64_t)out[i * 4] << 16 | (int64_t)out[i * 4 + 1] << 8 | out[i * 4 + 2]; }
API(wanted) int wanted(void) { ready(); return (int)cv_fn_tv_page_wanted(tv); }
API(words) const char *words(void) { return said; }
API(used) int used(void) { return (int)(cap_top >> 20); }
API(stopped) int stopped(void) { return cap_stopped_at; }
