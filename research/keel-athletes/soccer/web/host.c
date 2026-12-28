/* Joins the C that capstanc makes from soccer/game to the page. No rule of the game is here. After research/keel-live/live.c.
 *   room(n)                a place for the n numbers of the clips           open(n, seed, half)    a new match from them
 *   press(what, much)      what the person does                             step()                 a fiftieth of a second
 *   bodies() was()         23 rows of COLS, the players and then the referee, now and a step before             balls(now) facts()     game/live.cap says what is in them */
#define main cap_unused_main
#include GAME
#undef main
#define API(name) __attribute__((export_name(#name)))
enum { ROWS = 23 * COLS, FACTS = 2 * ROWS, BALLS = FACTS + 68, WAS = BALLS + 15 * 7 }; // the same numbers as page.js; COLS is acting.cap's COLS_, which make.sh reads and gives
static cv_St_Live *the; static uintptr_t mark_; static int32_t *given; static int32_t out_[2 * ROWS + 68 + 15 * 7 * 2];
// A list of another length than the page expects stops the game at once: laid out wrongly it would throw the players about.
static void copied(int at, const CapList *l, int64_t long_) { if (l->len != long_) __builtin_trap(); for (int64_t i = 0; i < l->len; i++) out_[at + i] = (int32_t)l->items[i].i; }
static CapList *hats_l;
static int32_t *told(void) { copied(0, the->cv_f_a->cv_f_now, ROWS); copied(ROWS, the->cv_f_a->cv_f_before, ROWS); copied(FACTS, the->cv_f_facts, 68); copied(BALLS, the->cv_f_balls, 15 * 7); copied(WAS, the->cv_f_was, 15 * 7); return out_; }
API(room) int32_t *room(int n) { cap_top = ((uintptr_t)&__heap_base + 15) & ~(uintptr_t)15; cap_sealed = false; given = cap_alloc((size_t)n * 4); mark_ = cap_top; return given; }
API(open) int32_t *open_(int n, int seed, int half) { cap_top = mark_; cap_sealed = false; cap_init_globals(); CapList *l = cap_ilist_new_filled(n, 0, 0); for (int i = 0; i < n; i++) l->items[i].i = given[i]; the = cv_fn_open_(l, seed, half); hats_l = cap_ilist_new_filled(219, 0, 0); return told(); }
API(press) void press(int what, int much) { cap_sealed = true; cv_fn_press_(the, what, much); }
API(step) int32_t *step(void) { cap_sealed = true; cv_fn_step_live(the); return told(); }
/* Where the knots of the nets are, 1/256 mm: first the goal at +x. */
static int32_t knots_[2 * 585 * 3];
API(nets) int32_t *nets(void) { const CapList *l[2] = { the->cv_f_right->cv_f_p, the->cv_f_left->cv_f_p }; for (int k = 0; k < 2; k++) for (int i = 0; i < 1755; i++) knots_[k * 1755 + i] = (int32_t)l[k]->items[i].i; return knots_; }
/* The witches hats of a drill: how many, then x and z of each, mm; and from 129 on, how each of the twenty-two is doing, then tries and how many came off (game/live.cap). Room for them is made by open. */
static int32_t hats_[1 + 64 * 2 + 90];
API(hats) int32_t *hats(void) { cv_fn_hats_(the, hats_l); for (int i = 0; i < 219; i++) hats_[i] = (int32_t)hats_l->items[i].i; return hats_; }
API(stopped) int stopped(void) { return cap_stopped_at; }
