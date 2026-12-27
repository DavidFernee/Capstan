/* Joins the C that capstanc made from the pilot to the page. No rule of any screen is here: it passes
 * presses, words and sizes in, and pixels and what can be pressed out. Schooner needs a door of its own. */
#define main cap_unused_main
#include PILOT_C        /* what capstanc made, for a fine screen or a plain one */
#undef main
#define API(name) __attribute__((export_name(#name)))
#define SPOTS 400
/* A small picture, in dots: 400 by 250 points. */
#define SMALL_W ((int)cv_g_THUMB_W)
#define SMALL_H ((int)cv_g_THUMB_H)
static CapStr *font[4]; static cv_St_Screen *the; static uint8_t *out; static size_t room_; static int32_t say[2 + SPOTS * 9]; static char said[4096];
static cv_St_Screen *it(void) { if (!the) cap_stop(-6); return the; }
API(begin) void begin(void) { cap_top = ((uintptr_t)&__heap_base + 15) & ~(uintptr_t)15; cap_init_globals(); }
API(room) char *room(int k, int n) { if (k < 0 || k > 3 || n < 0) cap_stop(-8); font[k] = cap_alloc(sizeof(CapStr) + (size_t)n + 1); font[k]->len = n; return font[k]->data; }
API(open) int open_(int w, int h) { the = cv_fn_open_screen(w, h, 1120 * 760, font[0], font[1], font[2], font[3]); if (!the) return 0; room_ = (size_t)the->cv_f_dots->len * 4; out = cap_alloc(room_); return 1; }
/* Colour comes back to what a page wants: red, green, blue, alpha, not multiplied. */
static void bytes_of(cv_St_Pixmap *m, uint8_t *o, size_t from, size_t n) {
    if (n > (size_t)m->cv_f_px->len) cap_stop(-7);
    CapVal *px = m->cv_f_px->items;
    o += from * 4;
    for (size_t i = from; i < n; i++, o += 4) {
        uint32_t p = (uint32_t)px[i].i, a = p >> 24, r = p >> 16 & 255, g = p >> 8 & 255, b = p & 255;
        if (a && a < 255) { r = (r * 255 + a / 2) / a; g = (g * 255 + a / 2) / a; b = (b * 255 + a / 2) / a; }
        o[0] = (uint8_t)r; o[1] = (uint8_t)g; o[2] = (uint8_t)b; o[3] = (uint8_t)a;
    }
}
static void bytes(cv_St_Pixmap *m, uint8_t *o) { bytes_of(m, o, 0, (size_t)(m->cv_f_w * m->cv_f_h)); }
API(layers) int32_t *layers(void) {
    uintptr_t mark = cap_top; CapList *l = cv_fn_layers(it()); static int32_t s[1 + 16 * 7]; if (l->len > 16) cap_stop(-7);
    int32_t *o = s; *o++ = (int32_t)l->len;
    for (int64_t i = 0; i < l->len; i++) { cv_St_Layer *a = l->items[i].p; *o++ = (int32_t)a->cv_f_id; *o++ = (int32_t)a->cv_f_x; *o++ = (int32_t)a->cv_f_y; *o++ = (int32_t)a->cv_f_w; *o++ = (int32_t)a->cv_f_h; *o++ = a->cv_f_changed; *o++ = a->cv_f_band; }
    cap_top = mark; return s;
}
/* What a drawing makes is dropped as soon as it is read, unless a letter was drawn for the first time: the fonts keep those. */
static int64_t kept(void) { int64_t n = 0; CapList *f = the->cv_f_fonts; for (int64_t i = 0; i < f->len; i++) { cv_St_Font *a = f->items[i].p; n = n * 100003 + a->cv_f_cached + (int64_t)(uintptr_t)a->cv_f_cache; } return n; }
/* Lines y0 up to y1 of a layer, in points, in their place in `out`; and all that can be pressed on it. */
API(draw) int32_t *draw(int id, int y0, int y1) {
    it(); uintptr_t mark = cap_top; int64_t was = kept();
    cv_fn_draw_part(the, id, 0, y0, 4000, y1 - y0);
    cv_St_Pixmap *m = the->cv_f_p->cv_f_cv->cv_f_pm; if ((size_t)(m->cv_f_w * m->cv_f_h * 4) > room_) cap_stop(-7);
    int64_t top = y0 * cv_g_DOTS * m->cv_f_w, foot = y1 * cv_g_DOTS * m->cv_f_w, all = m->cv_f_w * m->cv_f_h; if (foot > all) foot = all; if (y0 < 0 || top > foot) cap_stop(-8);
    bytes_of(m, out, (size_t)top, (size_t)foot);
    CapList *l = the->cv_f_spots; if (l->len > SPOTS) cap_stop(-7);
    int32_t *o = say; *o++ = (int32_t)(uintptr_t)out; *o++ = (int32_t)l->len;
    for (int64_t i = 0; i < l->len; i++) {
        cv_St_Spot *a = l->items[i].p; *o++ = (int32_t)a->cv_f_x; *o++ = (int32_t)a->cv_f_y; *o++ = (int32_t)a->cv_f_w; *o++ = (int32_t)a->cv_f_h;
        *o++ = (int32_t)a->cv_f_act; *o++ = (int32_t)a->cv_f_n; *o++ = a->cv_f_on; *o++ = (int32_t)(uintptr_t)a->cv_f_label->data; *o++ = (int32_t)a->cv_f_label->len;
    }
    if (kept() == was) cap_top = mark;
    return say;
}
API(dots) int dots(void) { return (int)cv_g_DOTS; }
/* How large a program's window is, up or not: width * 10000 + height. */
API(shape) int shape(int id) { CapList *l = it()->cv_f_d->cv_f_wins; if (id < 0 || id >= l->len) cap_stop(-8); cv_St_Win *v = l->items[id].p; return (int)(v->cv_f_w * 10000 + v->cv_f_h); }
API(drawn) void drawn(int id) { cv_fn_drawn(it(), id); }
API(ahead) void ahead(int sheet, int y0, int y1) { it(); uintptr_t mark = cap_top; int64_t was = kept(); cv_fn_draw_ahead(the, sheet, y0, y1 - y0); if (kept() == was) cap_top = mark; }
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
/* The person's own picture comes in as SMALL_W by SMALL_H dots of red, green, blue and alpha. */
API(own_room) uint8_t *own_room(void) { it(); return out; }
API(own) void own(void) {
    cv_St_Pixmap *m = cv_fn_blank(SMALL_W, SMALL_H);
    for (int i = 0; i < SMALL_W * SMALL_H; i++) m->cv_f_px->items[i].i = 0xFF000000ll | (int64_t)out[i * 4] << 16 | (int64_t)out[i * 4 + 1] << 8 | out[i * 4 + 2];
    cv_fn_own_picture(it(), m);
}
/* What stands for a harbour (0 to 3) or the lighthouse keeper (4), in the same way. */
API(print_in) void print_in(int k) {
    cv_St_Pixmap *m = cv_fn_blank(SMALL_W, SMALL_H);
    for (int i = 0; i < SMALL_W * SMALL_H; i++) m->cv_f_px->items[i].i = 0xFF000000ll | (int64_t)out[i * 4] << 16 | (int64_t)out[i * 4 + 1] << 8 | out[i * 4 + 2];
    cv_fn_harbour_print(it(), k, m);
}
/* The three photographs, one after another, in the same way. */
API(photo_in) void photo_in(void) {
    cv_St_Pixmap *m = cv_fn_blank(SMALL_W, SMALL_H);
    for (int i = 0; i < SMALL_W * SMALL_H; i++) m->cv_f_px->items[i].i = 0xFF000000ll | (int64_t)out[i * 4] << 16 | (int64_t)out[i * 4 + 1] << 8 | out[i * 4 + 2];
    cv_fn_photo_print(it(), m);
}
API(cards) int cards(void) { return it()->cv_f_d->cv_f_cards_on; }
API(moving) int moving(void) { return it()->cv_f_d->cv_f_moving; }
API(calm) int calm(void) { return (int)it()->cv_f_d->cv_f_calm; }

/* The background, in a copy of the module of its own. Its list is left where words() is. */
static cv_St_Living *alive; static uint8_t *from; static size_t from_room; static int32_t box[1 + 40 * 7];
API(bg_open) int32_t *bg_open(int n, int w, int h) {
    if (n < 0 || n > (int)sizeof said || w < 1 || h < 1 || w > 4000 || h > 4000) cap_stop(-8);
    cv_St_Background *b = cv_fn_background_from(cap_str_new(said, n)); if (!b) return 0;
    alive = cv_fn_living(b, w, h); size_t most = 0; CapList *p = b->cv_f_prints; int32_t *o = box; *o++ = (int32_t)p->len;
    for (int64_t i = 0; i < p->len; i++) { cv_St_Print *q = p->items[i].p; size_t k = (size_t)(q->cv_f_w * q->cv_f_h * 4); if (k > most) most = k; *o++ = (int32_t)q->cv_f_w; *o++ = (int32_t)q->cv_f_h; }
    from = cap_alloc(most ? most : 4); from_room = most; return box;
}
static cv_St_Living *the_living(void) { if (!alive) cap_stop(-6); return alive; }
API(bg_room) uint8_t *bg_room(void) { the_living(); return from; }
/* A picture's dots, left in that room as red, green, blue and alpha, not multiplied. */
API(bg_picture) void bg_picture(int k) {
    CapList *p = the_living()->cv_f_b->cv_f_prints; if (k < 0 || k >= p->len) cap_stop(-8);
    CapList *r = cv_fn_print_room(alive, k); if ((size_t)r->len * 4 > from_room) cap_stop(-7); const uint8_t *i = from;
    for (int64_t n = 0; n < r->len; n++, i += 4) { uint32_t a = i[3]; r->items[n].i = (int64_t)a << 24 | (int64_t)((i[0] * a + 127) / 255) << 16 | (int64_t)((i[1] * a + 127) / 255) << 8 | (i[2] * a + 127) / 255; }
    cv_fn_print_settled(alive, k);
}
API(bg_calm) void bg_calm(int n) { if (n < 0 || n > 300) cap_stop(-8); the_living()->cv_f_calm = n; }
/* What lies afloat (0), or the lights that come and go (1): which move, and its box. */
API(bg_boxes) int32_t *bg_boxes(int lights) {
    CapList *l = the_living()->cv_f_b->cv_f_moves; int32_t *o = box + 1; int n = 0;
    for (int64_t i = 0; i < l->len; i++) { cv_St_Move *m = l->items[i].p; if (lights ? !cv_fn_beats(m) : m->cv_f_kind != 2) continue; cv_St_Box *b = lights ? cv_fn_beat_box(alive, m) : cv_fn_afloat_box(alive, m); *o++ = (int32_t)i; *o++ = (int32_t)b->cv_f_x; *o++ = (int32_t)b->cv_f_y; *o++ = (int32_t)b->cv_f_w; *o++ = (int32_t)b->cv_f_h; n++; }
    box[0] = n; return box;
}
/* Pictures of the parts. Each is good until the next is asked for: what drawing took is given back at once. */
static uint8_t *shot; static size_t shot_room; static cv_St_Pixmap *plate; static int64_t plate_room;
static cv_St_Pixmap *room_for(int64_t w, int64_t h) {
    int64_t n = w * h; if (w < 1 || h < 1 || n > 12000000) cap_stop(-8);
    if (n > plate_room) { plate = cv_fn_blank(w, h); plate_room = n; shot = cap_alloc((size_t)n * 4); shot_room = (size_t)n * 4; }
    plate->cv_f_w = w; plate->cv_f_h = h; plate->cv_f_px->len = n; return plate;
}
/* The most room any part will want, taken before the first is drawn. */
API(bg_begin) void bg_begin(int d) { cv_St_Living *l = the_living(); (void)room_for(l->cv_f_w * d, l->cv_f_h * d); }
API(bg_hz) int bg_hz(void) { return (int)the_living()->cv_f_hz; }
API(bg_back) uint8_t *bg_back(int t, int x0, int y0, int x1, int y1) {
    cv_St_Living *l = the_living(); if (x0 < 0 || y0 < 0 || x1 > l->cv_f_w || y1 > l->cv_f_hz || x0 >= x1 || y0 >= y1) cap_stop(-8);
    cv_St_Pixmap *m = room_for(l->cv_f_w, l->cv_f_hz); uintptr_t mark = cap_top; cv_fn_back_at(l, m, t, x0, y0, x1, y1); cap_top = mark; bytes(m, shot); return shot;
}
API(bg_water) uint8_t *bg_water(int t) { cv_St_Living *l = the_living(); cv_St_Pixmap *m = room_for(l->cv_f_w, l->cv_f_h - l->cv_f_hz); uintptr_t mark = cap_top; cv_fn_water_at(l, m, t); cap_top = mark; bytes(m, shot); return shot; }
API(bg_float) uint8_t *bg_float(int which, int d, int t) {
    CapList *l = the_living()->cv_f_b->cv_f_moves; if (which < 0 || which >= l->len || d < 1 || d > 3) cap_stop(-8); uintptr_t mark = cap_top; cv_St_Box *b = cv_fn_afloat_box(alive, l->items[which].p);
    int64_t w = b->cv_f_w * d, h = b->cv_f_h * d; cap_top = mark; cv_St_Pixmap *m = room_for(w, h); mark = cap_top; cv_fn_afloat_at(alive, which, m, d, t); cap_top = mark; bytes(m, shot); return shot;
}
API(bg_shore) uint8_t *bg_shore(int d) { cv_St_Living *l = the_living(); if (d < 1 || d > 3) cap_stop(-8); cv_St_Pixmap *m = room_for(l->cv_f_w * d, l->cv_f_hz * d); memset(m->cv_f_px->items, 0, (size_t)m->cv_f_px->len * sizeof(CapVal)); uintptr_t mark = cap_top; cv_fn_shore_fine(l, m, d); cap_top = mark; bytes(m, shot); return shot; }

/* ---- the web. A site runs in a copy of the module of its own, one for each tab, and only the site_ functions are called there. */
static int32_t hand_over(CapStr *w) { if (w->len > (int64_t)sizeof said) cap_stop(-7); memcpy(said, w->data, (size_t)w->len); return (int32_t)w->len; }
static CapStr *given(int n) { if (n < 0 || n > (int)sizeof said) cap_stop(-8); return cap_str_new(said, n); }
static int32_t web_say[16 + 8];
/* sees, tab, seq, scroll, x, y, w, h, whether a file, how many tabs, their numbers. The address is then where words() is. */
API(web) int32_t *web(int at) {
    uintptr_t mark = cap_top; cv_St_WebView *v = cv_fn_web_view(it(), at); int32_t *o = web_say; int64_t a[] = {v->cv_f_sees, v->cv_f_tab, v->cv_f_seq, v->cv_f_scroll, v->cv_f_x, v->cv_f_y, v->cv_f_w, v->cv_f_h, v->cv_f_file, v->cv_f_tabs->len};
    for (int i = 0; i < 10; i++) *o++ = (int32_t)a[i]; if (v->cv_f_tabs->len > 8) cap_stop(-7);
    for (int64_t i = 0; i < v->cv_f_tabs->len; i++) *o++ = (int32_t)v->cv_f_tabs->items[i].i; o = web_say + 18; *o++ = hand_over(v->cv_f_words); cap_top = mark; return web_say;
}
/* The bar beside the page, in its place in `out`, if it has moved; else nought. Nothing else there is to be used. */
API(web_bar) int web_bar(int at) {
    it(); uintptr_t mark = cap_top; int64_t was = kept(); int moved = cv_fn_web_bar(the, at);
    if (moved) {
        cv_St_Pixmap *m = the->cv_f_p->cv_f_cv->cv_f_pm; cv_St_WebView *v = cv_fn_web_view(the, at); int64_t w = m->cv_f_w, x = v->cv_f_w * cv_g_DOTS, y0 = v->cv_f_y * cv_g_DOTS, y1 = y0 + v->cv_f_h * cv_g_DOTS;
        if ((size_t)(w * m->cv_f_h * 4) > room_ || x < 0 || x > w || y0 < 0 || y1 > m->cv_f_h) cap_stop(-7);
        for (int64_t y = y0; y < y1; y++) bytes_of(m, out, (size_t)(y * w + x), (size_t)(y * w + w));
    }
    if (kept() == was) cap_top = mark; return moved ? (int)(uintptr_t)out : 0;
}
API(web_part) int web_part(int at) { uintptr_t mark = cap_top; int n = hand_over(cv_fn_web_view(it(), at)->cv_f_part); cap_top = mark; return n; }
API(web_found) void web_found(int at, int y) { cv_fn_web_found(it(), at, y); }
API(web_follow) void web_follow(int at, int n) { cv_fn_web_follow(it(), at, given(n)); }
API(web_file) void web_file(int n) { cv_fn_web_file(it(), given(n)); }
/* What a tab's program said of its page: eight counts left where web() leaves its answer, and the title where words() is. */
API(web_report) void web_report(int at, int seq, int sees, int deep, int n) {
    CapList *l = cap_alloc(sizeof *l); l->len = l->cap = 8; l->items = cap_alloc(8 * sizeof(CapVal)); for (int i = 0; i < 8; i++) l->items[i].i = web_say[i];
    cv_fn_web_report(it(), at, seq, sees, given(n > 400 ? 400 : n), deep, l);
}
static CapList *faces_; static cv_St_Site *site; static CapStr *coming; static uint8_t *site_out; static int32_t links_[2 + 200 * 5];
static cv_St_Site *the_site(void) { if (!site) cap_stop(-6); return site; }
API(site_room) char *site_room(int n) { if (n < 0) cap_stop(-8); coming = cap_alloc(sizeof(CapStr) + (size_t)n + 1); coming->len = n; return coming->data; }
API(site_face) void site_face(void) { if (!faces_) { faces_ = cap_alloc(sizeof *faces_); faces_->cap = 8; faces_->items = cap_alloc(8 * sizeof(CapVal)); } if (faces_->len == 8 || !coming) cap_stop(-7); faces_->items[faces_->len++].p = coming; coming = 0; }
API(site_open) int site_open(int n) { if (!faces_ || !coming) cap_stop(-6); CapStr *page = coming; coming = 0; site = cv_fn_open_site(faces_, given(n), page); return site != 0; }
API(site_wants) int site_wants(int k) { return hand_over(cv_fn_site_wants(the_site(), k)); }
API(site_sheet) void site_sheet(int k) { if (!coming) cap_stop(-6); cv_fn_site_sheet_in(the_site(), k, coming); coming = 0; }
API(site_picture_wants) int site_picture_wants(int k) { return hand_over(cv_fn_site_picture_wants(the_site(), k)); }
API(site_picture) void site_picture(int k) { if (!coming) cap_stop(-6); cv_fn_site_picture_in(the_site(), k, coming); coming = 0; }
API(site_lay) int32_t *site_lay(int w, int h) {
    cv_fn_site_lay(the_site(), w, h); site_out = cap_alloc((size_t)site->cv_f_shot->cv_f_px->len * 4); CapList *l = cv_fn_site_counts(site); if (l->len != 8) cap_stop(-7);
    for (int i = 0; i < 8; i++) web_say[i] = (int32_t)(l->items[i].i > 99999 ? 99999 : l->items[i].i); web_say[8] = (int32_t)cv_fn_site_deep(site); web_say[9] = hand_over(cv_fn_site_title(site)); return web_say;
}
static int64_t site_kept(void) { int64_t n = 0; CapList *f = site->cv_f_fonts; for (int64_t i = 0; i < f->len; i++) { cv_St_Font *a = f->items[i].p; n = n * 100003 + a->cv_f_cached + (int64_t)(uintptr_t)a->cv_f_cache; } return n * 101 + site->cv_f_p->cv_f_pictures->cv_f_made; }
/* The picture, then the links that show: number, x, y, w, h in points from the corner of what shows. */
API(site_draw) int32_t *site_draw(int down) {
    the_site(); uintptr_t mark = cap_top; int64_t was = site_kept(); cv_fn_site_draw(site, down); bytes(site->cv_f_shot, site_out);
    /* The page's own pictures, laid over it as bytes: nothing here or above has read them. */
    int64_t across = site->cv_f_shot->cv_f_w, high = site->cv_f_shot->cv_f_h; CapList *q = site->cv_f_p->cv_f_patches;
    for (int64_t i = 0; i < q->len; i++) {
        cv_St_Patch *a = q->items[i].p; int64_t x = a->cv_f_x, y = a->cv_f_y, w = a->cv_f_w, h = a->cv_f_h;
        if (x < 0 || y < 0 || w < 1 || h < 1 || w > across - x || h > high - y || a->cv_f_dots->len != w * h * 4) cap_stop(-7);
        for (int64_t j = 0; j < h; j++) memcpy(site_out + ((y + j) * across + x) * 4, a->cv_f_dots->data + j * w * 4, (size_t)w * 4);
    }
    CapList *l = site->cv_f_links; if (l->len > 200) cap_stop(-7); int32_t *o = links_; *o++ = (int32_t)(uintptr_t)site_out; *o++ = (int32_t)l->len;
    for (int64_t i = 0; i < l->len; i++) { cv_St_Link *a = l->items[i].p; *o++ = (int32_t)a->cv_f_node; *o++ = (int32_t)(a->cv_f_x / 256); *o++ = (int32_t)(a->cv_f_y / 256 - down); *o++ = (int32_t)(a->cv_f_w / 256); *o++ = (int32_t)(a->cv_f_h / 256); }
    if (site_kept() == was) cap_top = mark; return links_;
}
API(site_link) int site_link(int k) { uintptr_t mark = cap_top; int n = hand_over(cv_fn_site_link(the_site(), k)); cap_top = mark; return n; }
API(site_label) int site_label(int k) { uintptr_t mark = cap_top; int n = hand_over(cv_fn_site_label(the_site(), k)); cap_top = mark; return n; }
API(site_part) int site_part(int n) { return (int)cv_fn_site_part(the_site(), given(n)); }
API(stopped) int stopped(void) { return cap_stopped_at; }
