/* Joins the C that capstanc made from the pilot to the page. No rule of any screen is here: it passes
 * presses, words and sizes in, and pixels and what can be pressed out. Schooner needs a door of its own. */
#define main cap_unused_main
#include "schooner-pilot.c"
#undef main
#define API(name) __attribute__((export_name(#name)))
#define SPOTS 400
static CapStr *font[4]; static cv_St_Screen *the; static uint8_t *out; static size_t room_; static int32_t say[2 + SPOTS * 9]; static char said[4096];
static cv_St_Screen *it(void) { if (!the) cap_stop(-6); return the; }
API(begin) void begin(void) { cap_top = ((uintptr_t)&__heap_base + 15) & ~(uintptr_t)15; cap_init_globals(); }
API(room) char *room(int k, int n) { if (k < 0 || k > 3 || n < 0) cap_stop(-8); font[k] = cap_alloc(sizeof(CapStr) + (size_t)n + 1); font[k]->len = n; return font[k]->data; }
API(open) int open_(int w, int h) { the = cv_fn_open_screen(w, h, 1120 * 760, font[0], font[1], font[2], font[3]); if (!the) return 0; room_ = (size_t)the->cv_f_dots->len * 4; out = cap_alloc(room_); return 1; }
/* Colour comes back to what a page wants: red, green, blue, alpha, not multiplied. */
static void bytes(cv_St_Pixmap *m, uint8_t *o) {
    size_t n = (size_t)(m->cv_f_w * m->cv_f_h); if (n > (size_t)m->cv_f_px->len) cap_stop(-7);
    CapVal *px = m->cv_f_px->items;
    for (size_t i = 0; i < n; i++, o += 4) {
        uint32_t p = (uint32_t)px[i].i, a = p >> 24, r = p >> 16 & 255, g = p >> 8 & 255, b = p & 255;
        if (a && a < 255) { r = (r * 255 + a / 2) / a; g = (g * 255 + a / 2) / a; b = (b * 255 + a / 2) / a; }
        o[0] = (uint8_t)r; o[1] = (uint8_t)g; o[2] = (uint8_t)b; o[3] = (uint8_t)a;
    }
}
API(layers) int32_t *layers(void) {
    uintptr_t mark = cap_top; CapList *l = cv_fn_layers(it()); static int32_t s[1 + 16 * 6]; if (l->len > 16) cap_stop(-7);
    int32_t *o = s; *o++ = (int32_t)l->len;
    for (int64_t i = 0; i < l->len; i++) { cv_St_Layer *a = l->items[i].p; *o++ = (int32_t)a->cv_f_id; *o++ = (int32_t)a->cv_f_x; *o++ = (int32_t)a->cv_f_y; *o++ = (int32_t)a->cv_f_w; *o++ = (int32_t)a->cv_f_h; *o++ = a->cv_f_changed; }
    cap_top = mark; return s;
}
/* What a drawing makes is dropped as soon as it is read, unless a letter was drawn for the first time: the fonts keep those. */
static int64_t kept(void) { int64_t n = 0; CapList *f = the->cv_f_fonts; for (int64_t i = 0; i < f->len; i++) { cv_St_Font *a = f->items[i].p; n = n * 100003 + a->cv_f_cached + (int64_t)(uintptr_t)a->cv_f_cache; } return n; }
API(draw) int32_t *draw(int id) {
    it(); uintptr_t mark = cap_top; int64_t was = kept();
    cv_fn_draw(the, id);
    cv_St_Pixmap *m = the->cv_f_p->cv_f_cv->cv_f_pm; if ((size_t)(m->cv_f_w * m->cv_f_h * 4) > room_) cap_stop(-7);
    bytes(m, out);
    CapList *l = the->cv_f_spots; if (l->len > SPOTS) cap_stop(-7);
    int32_t *o = say; *o++ = (int32_t)(uintptr_t)out; *o++ = (int32_t)l->len;
    for (int64_t i = 0; i < l->len; i++) {
        cv_St_Spot *a = l->items[i].p; *o++ = (int32_t)a->cv_f_x; *o++ = (int32_t)a->cv_f_y; *o++ = (int32_t)a->cv_f_w; *o++ = (int32_t)a->cv_f_h;
        *o++ = (int32_t)a->cv_f_act; *o++ = (int32_t)a->cv_f_n; *o++ = a->cv_f_on; *o++ = (int32_t)(uintptr_t)a->cv_f_label->data; *o++ = (int32_t)a->cv_f_label->len;
    }
    if (kept() == was) cap_top = mark;
    return say;
}
API(settled) void settled(void) { cv_fn_settled(it()); }
API(press) void press(int act, int n) { cv_fn_press(it(), act, n); }
API(size) void size(int w, int h) { cv_fn_screen_size(it(), w, h); }
API(move) void move_(int prog, int x, int y) { cv_fn_move(it(), prog, x, y); }
API(roll) void roll_(int prog, int x, int by) { cv_fn_roll(it(), prog, x, by); }
API(later) int later(void) { return cv_fn_later(it()); }
/* What a box holds now, left where words() is; the answer is its length. */
API(holds) int holds(int where) { CapStr *w = cv_fn_words_in(it(), where); if (w->len > (int64_t)sizeof said) cap_stop(-7); memcpy(said, w->data, (size_t)w->len); return (int)w->len; }
API(time) void time_(int minutes, int weekday, int date, int month) { cv_fn_put_time(it(), minutes, weekday, date, month); }
API(words) char *words(void) { return said; }
API(type) void type_(int where, int n, int caret) { if (n < 0 || n > (int)sizeof said) cap_stop(-8); cv_fn_type(it(), where, cap_str_new(said, n), caret); }
API(scene) int scene(void) { return (int)cv_fn_Desk__scene(it()->cv_f_d); }
API(chosen) int chosen(void) { return (int)it()->cv_f_d->cv_f_picture; }
API(sheet) int sheet(void) { return (int)it()->cv_f_d->cv_f_sheet; }
/* One of the small pictures, to show while the full one is worked out. */
API(print) uint8_t *print(int k) { CapList *l = it()->cv_f_prints; if (k < 0 || k >= l->len) cap_stop(-8); bytes(l->items[k].p, out); return out; }
/* The person's own picture comes in as 800 by 500 dots of red, green, blue and alpha. */
API(own_room) uint8_t *own_room(void) { it(); return out; }
API(own) void own(void) {
    cv_St_Pixmap *m = cv_fn_blank(800, 500);
    for (int i = 0; i < 400000; i++) m->cv_f_px->items[i].i = 0xFF000000ll | (int64_t)out[i * 4] << 16 | (int64_t)out[i * 4 + 1] << 8 | out[i * 4 + 2];
    cv_fn_own_picture(it(), m);
}
/* The games' covers come in the same way, once. */
API(covers) void covers(void) {
    int n = cv_g_SHEET_W * cv_g_SHEET_H; if ((size_t)n * 4 > room_) cap_stop(-7);
    cv_St_Pixmap *m = cv_fn_blank(cv_g_SHEET_W, cv_g_SHEET_H);
    for (int i = 0; i < n; i++) m->cv_f_px->items[i].i = 0xFF000000ll | (int64_t)out[i * 4] << 16 | (int64_t)out[i * 4 + 1] << 8 | out[i * 4 + 2];
    cv_fn_show_covers(it(), m);
}
API(wanted) int wanted(void) { return (int)cv_fn_page_wanted(it()); }
/* A full picture. Asked of a fresh copy of the module, so all it used goes with it. */
API(harbour) uint8_t *harbour(int which, int w, int h, int u) { if (w < 1 || h < 1 || (int64_t)w * h > 10000000) cap_stop(-8); cv_St_Pixmap *m = cv_fn_harbour(which, w, h, u); uint8_t *o = cap_alloc((size_t)w * (size_t)h * 4); bytes(m, o); return o; }
API(stopped) int stopped(void) { return cap_stopped_at; }
