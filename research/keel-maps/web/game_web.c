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
static cv_St_Table *T; static cv_St_Game *G; static uintptr_t start_, mark_;
static void fresh(void) { cap_top = mark_; }
API(w_open) int w_open(void) {
    cap_top = start_ = ((uintptr_t)&__heap_base + 15) & ~(uintptr_t)15; cap_init_globals();
    cv_St_Font *a = cv_fn_font_load(cap_str_new((const char *)plain_, sizeof plain_)), *b = cv_fn_font_load(cap_str_new((const char *)bold_, sizeof bold_));
    if (!a || !b) return 0;
    T = cv_fn_table_(a, b); G = cv_fn_new_game(1); mark_ = cap_top; return 1;
}
API(w_new) void w_new(int seed) { fresh(); cv_St_Game *n = cv_fn_new_game(seed); int64_t k = cv_fn_saved_size(n); for (int64_t i = 0; i < k; i++) { fresh(); (void)cv_fn_restore_at(G, i, 0); } fresh(); n = cv_fn_new_game(seed); for (int64_t i = 0; i < k; i++) { uintptr_t t = cap_top; (void)cv_fn_restore_at(G, i, cv_fn_saved_at(n, i)); cap_top = t; } }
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
    CapList *l = what == 0 ? G->cv_f_owner : what == 1 ? G->cv_f_dig : what == 2 ? G->cv_f_water : what == 3 ? G->cv_f_at_ : what == 4 ? G->cv_f_strength : what == 5 ? G->cv_f_order : what == 6 ? G->cv_f_charge : what == 7 ? G->cv_f_guns : G->cv_f_misc;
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
API(w_where) int w_where(void) { return cap_stopped_at; }
