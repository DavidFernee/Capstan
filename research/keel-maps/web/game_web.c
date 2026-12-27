/* Joins the C that capstanc made from the war game to the page: numbers and words in and out, and one picture. No rule of the
 * game is here. What lasts is made in w_open; everything else a call makes is dropped at the next. */
#define main cap_unused_main
#include "gameweb.c"
#undef main
#define API(name) __attribute__((export_name(#name)))
static const unsigned char plain_[] = {
#embed "../fonts/DejaVuSerif-Latin.ttf"
};
static const unsigned char bold_[] = {
#embed "../fonts/DejaVuSerif-Bold-Latin.ttf"
};
static cv_St_Table *T; static cv_St_Game *G; static cv_St_Ride *R; static int32_t flat_[16384]; static uintptr_t start_, mark_;
static void fresh(void) { cap_top = mark_; }
API(w_open) int w_open(void) {
    cap_top = start_ = ((uintptr_t)&__heap_base + 15) & ~(uintptr_t)15; cap_init_globals();
    cv_St_Font *a = cv_fn_font_load(cap_str_new((const char *)plain_, sizeof plain_)), *b = cv_fn_font_load(cap_str_new((const char *)bold_, sizeof bold_));
    if (!a || !b) return 0;
    T = cv_fn_table_(a, b); G = cv_fn_new_game(1); R = cv_fn_ride_(); mark_ = cap_top; return 1;
}
API(w_new) void w_new(int seed) { fresh(); int64_t me[19]; for (int i = 0; i < 19; i++) me[i] = G->cv_f_you->items[i].i; cv_St_Game *n = cv_fn_new_game(seed); int64_t k = cv_fn_saved_size(n); for (int64_t i = 0; i < k; i++) { fresh(); (void)cv_fn_restore_at(G, i, 0); } fresh(); n = cv_fn_new_game(seed); for (int64_t i = 0; i < k; i++) { uintptr_t t = cap_top; (void)cv_fn_restore_at(G, i, cv_fn_saved_at(n, i)); cap_top = t; } for (int i = 0; i < 19; i++) if (i < 7 || i > 9) G->cv_f_you->items[i].i = me[i]; }
API(w_size) int w_size(void) { fresh(); return (int)cv_fn_saved_size(G); }
API(w_keep) int w_keep(int i) { fresh(); return (int)cv_fn_saved_at(G, i); }
API(w_back) int w_back(int i, int v) { fresh(); return cv_fn_restore_at(G, i, v); }
API(w_may) int w_may(int u, int p) { fresh(); return (int)cv_fn_may_go(G, u, p); }
API(w_send) int w_send(int u, int p) { fresh(); return (int)cv_fn_send(G, u, p); }
API(w_mount) int w_mount(int u) { fresh(); return (int)cv_fn_mount(G, u); }
API(w_why) int w_why(int what, int p) { fresh(); return (int)cv_fn_why_not(G, what, p); }
API(w_ask) int w_ask(int what, int p) { fresh(); return (int)cv_fn_ask(G, what, p); }
API(w_cost) int w_cost(int what) { fresh(); return (int)cv_fn_cost_of(what); }
API(w_go) void w_go(void) { fresh(); cv_fn_carry_out(G); }
API(w_odds) int w_odds(int p) { fresh(); return cv_fn_attack_on(G, p) ? (int)cv_fn_odds(G, p) : -1; }
API(w_lead) int w_lead(int p) { fresh(); return (int)cv_fn_lead_corps(G, p); }
API(w_corps) int w_corps(int u) { fresh(); return (int)cv_fn_corps_of(u); }
API(w_horse) int w_horse(int u) { fresh(); return cv_fn_on_horse(u); }
API(w_full) int w_full(int u) { fresh(); return (int)cv_fn_full_strength(u); }
API(w_held) int w_held(int side) { fresh(); return (int)cv_fn_held(G, side); }
API(w_across) int w_across(int p) { fresh(); return (int)cv_fn_across_of(T, p); }
API(w_pick) int w_pick(int x, int y) { fresh(); return (int)cv_fn_pick(T, x, y); }
/* One number of the state: 0 owner, 1 works, 2 water, 3 where a unit is, 4 its strength, 5 its order, 6 mounted, 7 guns, 8 turn and the rest */
API(w_at) int w_at(int what, int i) {
    CapList *l = what == 0 ? G->cv_f_owner : what == 1 ? G->cv_f_dig : what == 2 ? G->cv_f_water : what == 3 ? G->cv_f_at_ : what == 4 ? G->cv_f_strength : what == 5 ? G->cv_f_order : what == 6 ? G->cv_f_charge : what == 7 ? G->cv_f_guns : what == 8 ? G->cv_f_misc : G->cv_f_you;
    return i < 0 || i >= l->len ? -1 : (int)l->items[i].i;
}
static CapStr *said; static cv_St_Link *link_at(int i) { CapList *l = cv_fn_chain(); return i < 0 || i >= l->len ? NULL : l->items[i].p; }
/* Words: 0 a place, 1 a unit's tag, 2 its name, 3 news, 4 a date, 5 an excuse, 6 the verdict's title, 7 the verdict, 8 advice, 9 a post in the chain, 10 who holds it */
API(w_say) const char *w_say(int what, int i) {
    fresh(); said = NULL; cv_St_Link *k;
    if (what == 0 && i >= 0 && i < T->cv_f_names->len) said = T->cv_f_names->items[i].p;
    if (what == 1 && i >= 0 && i < 26) said = cv_fn_unit_of(G, i)->cv_f_tag;
    if (what == 2) said = cv_fn_unit_name(i);
    if (what == 3) said = cv_fn_news(T, G, i);
    if (what == 4) said = cv_fn_date_of(i);
    if (what == 5) said = cv_fn_excuse(i);
    if (what == 6 || what == 7) said = cv_fn_verdict(G, what == 6);
    if (what == 8) said = cv_fn_advice(T, G);
    if ((what == 9 || what == 10) && (k = link_at(i))) said = what == 9 ? k->cv_f_post : k->cv_f_man;
    return said ? said->data : "";
}
API(w_long) int w_long(void) { return said ? (int)said->len : 0; }
API(w_link) int w_link(int i, int what) { fresh(); cv_St_Link *k = link_at(i); return !k ? -2 : (int)(what == 0 ? k->cv_f_side : what == 1 ? k->cv_f_level : k->cv_f_unit); }
/* The board, as RGBA. Drawing fills the fonts' caches, so what lasts is put back afterwards as it was. */
API(w_draw) unsigned char *w_draw(int chosen, int mask) {
    fresh(); size_t n = mark_ - start_; void *was = cap_alloc(n); memcpy(was, (void *)start_, n);
    cv_St_Pixmap *p = cv_fn_board_of(T, G, chosen, mask); int64_t m = p->cv_f_px->len; unsigned char *o = cap_alloc((size_t)m * 4);
    for (int64_t i = 0; i < m; i++) { uint32_t c = (uint32_t)p->cv_f_px->items[i].i; o[i * 4] = (unsigned char)(c >> 16); o[i * 4 + 1] = (unsigned char)(c >> 8); o[i * 4 + 2] = (unsigned char)c; o[i * 4 + 3] = (unsigned char)(c >> 24); }
    memcpy((void *)start_, was, n); return o;
}
/* The dial: what 0 its rim and gauges, 1 its card. Outlines only, so nothing that lasts is touched. */
API(f_dial) unsigned char *f_dial(int what, int size) {
    fresh(); cv_St_Pixmap *p = what ? cv_fn_dial_card(T->cv_f_bold, size, cv_fn_town_bears(R)) : cv_fn_dial_ring(T->cv_f_bold, R, size); int64_t m = p->cv_f_px->len; unsigned char *o = cap_alloc((size_t)m * 4);
    for (int64_t i = 0; i < m; i++) { uint32_t c = (uint32_t)p->cv_f_px->items[i].i; if (c >> 24 && c >> 24 < 255) c = (uint32_t)cv_fn_unpremultiply(c); o[i * 4] = (unsigned char)(c >> 16); o[i * 4 + 1] = (unsigned char)(c >> 8); o[i * 4 + 2] = (unsigned char)c; o[i * 4 + 3] = (unsigned char)(c >> 24); }
    return o;
}
API(w_where) int w_where(void) { return cap_stopped_at; }

/* The first-person half. Lists go out as plain 32-bit numbers, the first saying how many. */
static int flat(CapList *l) { int64_t n = l->len < 16384 ? l->len : 16384; for (int64_t i = 0; i < n; i++) flat_[i] = (int32_t)l->items[i].i; return (int)(uintptr_t)flat_; }
API(f_may) int f_may(int u) { fresh(); return (int)cv_fn_may_ride(G, u); }
/* u: the brigade whose attack it is, or -1 for Beersheba as it happened. */
API(f_out) void f_out(int u, int seed) { fresh(); CapVal *y = G->cv_f_you->items; if (u < 0) { cv_fn_set_out(R, y[0].i, y[2].i, y[3].i, 2, 1, 1, seed, 1); cv_fn_fit_from(R, G->cv_f_you); return; } int64_t p = G->cv_f_order->items[u].i; cv_fn_set_out(R, y[0].i, y[2].i, y[3].i, cv_fn_works(G, G->cv_f_at_->items[u].i, p), G->cv_f_charge->items[u].i, p == 17 /* BEERSHEBA */, seed, 0); cv_fn_fit_from(R, G->cv_f_you); }
API(f_done) void f_done(int p) { fresh(); cv_fn_fit_to(R, G->cv_f_you); if (p < 0) { CapVal *y = G->cv_f_you->items; int64_t was8 = y[8].i, was7 = y[7].i, was9 = y[9].i, was4 = y[4].i; cv_fn_rode(G, 0, 0, R->cv_f_horse, R->cv_f_downed, 0); y[7].i = was7; y[8].i = was8; y[9].i = was9; y[4].i = was4; if (y[10].i < 6) y[10].i = 6; R->cv_f_mode = 0; return; } cv_fn_rode(G, p, cv_fn_worth_of(R), R->cv_f_horse, R->cv_f_downed, R->cv_f_end_ == 3); R->cv_f_mode = 0; }
API(f_camp) void f_camp(int seed) { fresh(); cv_fn_to_camp(R, G->cv_f_you->items[0].i, G->cv_f_you->items[1].i, seed); cv_fn_fit_from(R, G->cv_f_you); }
API(f_cairo) void f_cairo(int seed) { fresh(); cv_fn_to_cairo(R, seed); }
#define CITY (R->cv_f_mode == 3)
#define EVE (R->cv_f_mode == 4)
#define ROM (R->cv_f_mode == 5)
#define MAG (R->cv_f_mode == 6)
#define RAF (R->cv_f_mode == 7)
#define GAZ (R->cv_f_mode == 8)
#define ATA (R->cv_f_mode == 9)
#define JER (R->cv_f_mode == 10)
#define JRI (R->cv_f_mode == 11)
API(f_romani) void f_romani(int seed) { fresh(); cv_fn_to_romani(R, G->cv_f_you->items[0].i, seed); cv_fn_fit_from(R, G->cv_f_you); R->cv_f_trust = G->cv_f_you->items[2].i; }
API(f_magdhaba) void f_magdhaba(int seed) { fresh(); cv_fn_to_magdhaba(R, G->cv_f_you->items[0].i, seed); cv_fn_fit_from(R, G->cv_f_you); R->cv_f_trust = G->cv_f_you->items[2].i; }
API(f_rafa) void f_rafa(int seed) { fresh(); cv_fn_to_rafa(R, G->cv_f_you->items[0].i, seed); cv_fn_fit_from(R, G->cv_f_you); R->cv_f_trust = G->cv_f_you->items[2].i; }
API(f_gaza) void f_gaza(int seed) { fresh(); cv_fn_to_gaza(R, G->cv_f_you->items[0].i, seed); cv_fn_fit_from(R, G->cv_f_you); R->cv_f_trust = G->cv_f_you->items[2].i; }
API(f_atawineh) void f_atawineh(int seed) { fresh(); cv_fn_to_atawineh(R, G->cv_f_you->items[0].i, seed); cv_fn_fit_from(R, G->cv_f_you); R->cv_f_trust = G->cv_f_you->items[2].i; }
API(f_jerusalem) void f_jerusalem(int seed) { fresh(); cv_fn_to_jerusalem(R, G->cv_f_you->items[0].i, seed); cv_fn_fit_from(R, G->cv_f_you); R->cv_f_trust = G->cv_f_you->items[2].i; }
API(f_jericho) void f_jericho(int seed) { fresh(); cv_fn_to_jericho(R, G->cv_f_you->items[0].i, seed); cv_fn_fit_from(R, G->cv_f_you); R->cv_f_trust = G->cv_f_you->items[2].i; }
API(f_evening) void f_evening(int seed) { fresh(); cv_fn_to_evening(R, G->cv_f_you->items[0].i, seed); cv_fn_fit_from(R, G->cv_f_you); }
API(f_slept) void f_slept(void) { fresh(); cv_fn_fit_to(R, G->cv_f_you); R->cv_f_mode = 0; }
API(f_light) int f_light(int i, int w) { fresh(); return EVE ? (int)cv_fn_eve_light(R, i, w) : RAF ? (int)cv_fn_raf_light(R, i, w) : 0; }
API(f_left) void f_left(void) { fresh(); cv_fn_fit_to(R, G->cv_f_you); if (R->cv_f_mounted) cv_fn_remounted(G, R->cv_f_horse, R->cv_f_trust, R->cv_f_shod); R->cv_f_mode = 0; }
API(f_quit) void f_quit(void) { R->cv_f_mode = 0; }
API(f_ptr) const char *f_ptr(void) { return said ? said->data : ""; }
API(f_tick) void f_tick(int keys) { fresh(); JRI ? cv_fn_jri_tick(R, keys) : JER ? cv_fn_jer_tick(R, keys) : ATA ? cv_fn_ata_tick(R, keys) : GAZ ? cv_fn_gaz_tick(R, keys) : RAF ? cv_fn_raf_tick(R, keys) : MAG ? cv_fn_mag_tick(R, keys) : ROM ? cv_fn_rom_tick(R, keys) : EVE ? cv_fn_eve_tick(R, keys) : CITY ? cv_fn_city_tick(R, keys) : cv_fn_tick(R, keys); }
API(f_head) void f_head(int a, int b) { fresh(); cv_fn_turn_head(R, a, b); }
API(f_scene) int f_scene(void) { fresh(); JRI ? cv_fn_jri_scene(R) : JER ? cv_fn_jer_scene(R) : ATA ? cv_fn_ata_scene(R) : GAZ ? cv_fn_gaz_scene(R) : RAF ? cv_fn_raf_scene(R) : MAG ? cv_fn_mag_scene(R) : ROM ? cv_fn_rom_scene(R) : EVE ? cv_fn_eve_scene(R) : CITY ? cv_fn_city_scene(R) : cv_fn_scene_of(R); return flat(R->cv_f_view); }
API(f_puffs) int f_puffs(void) { return flat(R->cv_f_puff); }
API(f_heard) int f_heard(void) { int a = flat(R->cv_f_heard); R->cv_f_heard->items[0].i = 0; return a; }
API(f_eye) int f_eye(int w) { fresh(); return (int)(JRI ? cv_fn_jri_eye(R, w) : JER ? cv_fn_jer_eye(R, w) : ATA ? cv_fn_ata_eye(R, w) : GAZ ? cv_fn_gaz_eye(R, w) : RAF ? cv_fn_raf_eye(R, w) : MAG ? cv_fn_mag_eye(R, w) : ROM ? cv_fn_rom_eye(R, w) : EVE ? cv_fn_eve_eye(R, w) : CITY ? cv_fn_city_eye(R, w) : cv_fn_eye_of(R, w)); }
API(f_crop) int f_crop(int x, int z) { fresh(); return ATA ? (int)cv_fn_crop(R, x, z) : 0; }
API(f_rise) int f_rise(int x, int z) { fresh(); return (int)cv_fn_rise(R, x, z); }
API(f_get) int f_get(int w) { fresh(); if (w == 48) return (int)cv_fn_bearing_of(R); if (w == 54) return JER ? (int)cv_fn_jer_rain(R) : 0; if (w == 55) return R->cv_f_ms <= R->cv_f_until ? (int)R->cv_f_word : 0; if (w == 50 && JRI) return (int)cv_fn_jri_by(R); if (w == 50 && JER) return (int)cv_fn_jer_by(R); if (w == 50 && ATA) return (int)cv_fn_ata_by(R); if (w == 50 && GAZ) return R->cv_f_act == 5 ? 0 : 10 + (int)R->cv_f_act; if (w == 51) return JRI ? (int)cv_fn_jri_mist(R) : JER ? (int)cv_fn_jer_mist(R) : ATA ? (int)cv_fn_ata_mist(R) : GAZ ? (int)cv_fn_gaz_mist(R) : 0; if (w == 52) return GAZ ? (int)R->cv_f_city->items[26].i : 0; if (w == 50 && RAF) return (int)cv_fn_raf_by(R); if (w == 50) return MAG ? (int)cv_fn_light_by(R) : -1; if (w == 49) return (int)cv_fn_town_bears(R); if (w >= 40 && w < 48) return (int)R->cv_f_fit->items[w - 40].i; switch (w) { case 0: return (int)R->cv_f_mode; case 1: return (int)R->cv_f_state; case 2: return (int)R->cv_f_mounted; case 3: return (int)R->cv_f_horse; case 4: return (int)R->cv_f_wind; case 5: return (int)R->cv_f_sound_; case 6: return (int)R->cv_f_hurt; case 7: return (int)R->cv_f_speed; case 8: return (int)cv_fn_yards_to_go(R); case 9: return (int)R->cv_f_end_; case 10: return (int)R->cv_f_ms; case 11: return (int)(R->cv_f_ms - R->cv_f_since); case 12: return (int)R->cv_f_downed; case 13: return (int)R->cv_f_shaken; case 14: return (int)R->cv_f_works; case 15: return (int)R->cv_f_town; case 16: return (int)R->cv_f_phase; case 17: return (int)R->cv_f_true_; case 18: return (int)R->cv_f_trust; case 27: return (int)R->cv_f_city->items[0].i; case 28: return (int)R->cv_f_city->items[EVE && R->cv_f_act >= 5 ? 16 : 5].i; case 29: return (int)R->cv_f_city->items[EVE && R->cv_f_act >= 5 ? 23 : 9].i; case 30: return (int)R->cv_f_city->items[EVE && R->cv_f_act >= 5 ? 17 : 2].i; case 31: return (int)R->cv_f_city->items[EVE && R->cv_f_act >= 5 ? 19 : 4].i; case 32: return (int)R->cv_f_city->items[10].i; case 33: return (int)R->cv_f_city->items[11].i; case 37: return (int)R->cv_f_gaze; case 36: return (int)R->cv_f_dark; case 34: return (int)R->cv_f_city->items[2].i; case 35: return (int)R->cv_f_city->items[4].i; case 23: return (int)R->cv_f_act; case 24: return (int)R->cv_f_upstairs; case 26: return (int)(R->cv_f_ms - R->cv_f_act_at); case 25: return cv_fn_playing(R) ? 1 : 0; case 22: return (int)R->cv_f_cheek; case 20: return (int)cv_fn_company(R, 0); case 21: return (int)cv_fn_company(R, 1); case 19: return (int)G->cv_f_you->items[1].i; default: return (int)cv_fn_worth_of(R); } }
API(f_say) int f_say(int w, int a) { fresh(); CapStr *s; switch (w) { case 0: s = JRI ? cv_fn_jri_word(R) : JER ? cv_fn_jer_word(R) : ATA ? cv_fn_ata_word(R) : GAZ ? cv_fn_gaz_word(R) : RAF ? cv_fn_raf_word(R) : MAG ? cv_fn_mag_word(R) : ROM ? cv_fn_rom_word(R) : EVE ? cv_fn_eve_word(R) : CITY ? cv_fn_city_word(R) : cv_fn_word_of(R); break; case 4: s = JRI ? cv_fn_jri_end(R, 0) : JER ? cv_fn_jer_end(R, 0) : ATA ? cv_fn_ata_end(R, 0) : GAZ ? cv_fn_gaz_end(R, 0) : RAF ? cv_fn_raf_end(R, 0) : MAG ? cv_fn_mag_end(R, 0) : ROM ? cv_fn_rom_end(R, 0) : EVE ? cv_fn_eve_end(R, 0) : CITY ? cv_fn_city_end(0) : cv_fn_end_title(R); break; case 5: s = JRI ? cv_fn_jri_end(R, 1) : JER ? cv_fn_jer_end(R, 1) : ATA ? cv_fn_ata_end(R, 1) : GAZ ? cv_fn_gaz_end(R, 1) : RAF ? cv_fn_raf_end(R, 1) : MAG ? cv_fn_mag_end(R, 1) : ROM ? cv_fn_rom_end(R, 1) : EVE ? cv_fn_eve_end(R, 1) : CITY ? cv_fn_city_end(1) : cv_fn_end_words(R); break; case 6: s = cv_fn_horse_name(a); break; case 7: s = cv_fn_sort_text(a); break; case 14: s = JRI ? cv_fn_jri_end(R, 2) : JER ? cv_fn_jer_end(R, 2) : ATA ? cv_fn_ata_end(R, 2) : GAZ ? cv_fn_gaz_end(R, 2) : RAF ? cv_fn_raf_end(R, 2) : MAG ? cv_fn_mag_end(R, 2) : ROM ? cv_fn_rom_end(R, 2) : EVE ? cv_fn_eve_end(R, 2) : cv_fn_city_end(2); break; case 9: s = cv_fn_action_(a, 0); break; case 10: s = cv_fn_action_(a, 1); break; case 11: s = cv_fn_action_(a, 2); break; case 15: s = cv_fn_horse_word(R->cv_f_fit, 0); break; case 16: s = cv_fn_my_word(R->cv_f_fit, 0); break; case 17: s = a ? cv_fn_my_word(G->cv_f_you, 11) : cv_fn_horse_word(G->cv_f_you, 11); break; default: s = cv_fn_model_name(a); } said = s; return (int)(uintptr_t)s->data; }
