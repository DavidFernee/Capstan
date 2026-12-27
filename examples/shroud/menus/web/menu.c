/* Joins the C that capstanc made from one menu to the page. -DMENU='"cell.c"' names that C. No rule of any menu is here.
 * What the menu makes when it opens is kept; what another call makes is dropped at the next. A step may make nothing. */
#define main cap_unused_main
#include MENU
#undef main
#define API(name) __attribute__((export_name(#name)))
static cv_St_Menu *the; static cv_St_Stage *stage; static uintptr_t mark_; static CapStr *said;
static void fresh(void) { if (!the) cap_stop(-6); cap_sealed = false; cap_top = mark_; }
static int32_t *flat(CapList *l) {
    int32_t *o = cap_alloc((size_t)(l->len + 1) * 4); o[0] = (int32_t)l->len;
    for (int64_t i = 0; i < l->len; i++) { int64_t v = l->items[i].i; if ((int32_t)v != v && (uint32_t)v != v) cap_stop(-7); o[i + 1] = (int32_t)v; }
    return o;
}
API(open) void open_(int w, int h, int dens, int seed) {
    cap_sealed = false; cap_top = ((uintptr_t)&__heap_base + 15) & ~(uintptr_t)15; cap_init_globals();
    the = cv_fn_menu_open(w, h, dens, seed); stage = cv_fn_menu_stage(the); mark_ = cap_top;
}
API(input) void input(int what, int a, int b) { fresh(); cap_sealed = true; cv_fn_stage_input(stage, what, a, b); cap_sealed = false; }
API(tell) void tell(int what, int value) { fresh(); cap_sealed = true; cv_fn_menu_tell(the, what, value); cap_sealed = false; }
API(step) void step(void) { fresh(); cap_sealed = true; cv_fn_menu_step(the); cap_sealed = false; }
/* The next thing the player did, its value in the top half; 0 if nothing. The menu hears of it as it is read. */
API(took) int took(void) { fresh(); int id = (int)cv_fn_stage_took(stage, 0); if (!id) return 0; int v = (int)cv_fn_stage_took(stage, 1); cv_fn_stage_took(stage, 2); cv_fn_menu_chose(the, id); return id | v << 16; }
API(frame) int32_t *frame(void) { fresh(); return flat(cv_fn_menu_frame(the)); }
/* What there is to hear since it was last asked, and what will ever be wanted. */
API(heard) int32_t *heard(void) { fresh(); return flat(cv_fn_ear_heard(cv_fn_menu_ear(the))); }
API(noises) int32_t *noises(void) { fresh(); return flat(cv_fn_menu_noises(the)); }
API(surfaces) int surfaces(void) { fresh(); return (int)cv_fn_menu_surfaces(the); }
API(surface) int32_t *surface(int k) { fresh(); return flat(cv_fn_menu_surface(the, k)); }
API(number) int number(int i, int what) { fresh(); return (int)cv_fn_stage_number(stage, i, what); }
API(words) const char *words(int i, int what) { fresh(); said = what == 9 ? cv_fn_menu_line(the) : cv_fn_stage_words(stage, i, what); return said->data; }
API(words_) int words_(void) { return said ? (int)said->len : 0; }
API(stopped) int stopped(void) { return cap_stopped_at; }
