/* The maker's own few doors, besides those that every game on the shared frame has. The text goes to Capstan as it came, as untrusted text. */
#include "../../keel-game/web/frame.c"
API(make) int make(int how) { if (!the || !given) cap_stop(-6); int r = (int)cv_fn_page_make(the, how, given); given = NULL; mark_ = cap_top; return r; }
API(try_) int try_(void) { fresh(); cap_sealed = true; int r = (int)cv_fn_page_try(the); cap_sealed = false; return r; }
API(sheet) int sheet(int what, int i) { fresh(); return (int)cv_fn_page_sheet(the, what, i); }
API(name) const char *name(int what, int i) { fresh(); said = cv_fn_page_name(the, what, i); return said->data; }
API(sky) int32_t *sky(void) { fresh(); return listed(cv_fn_page_sky(the)); }
/* How much the game holds, in bytes, not counting what a picture needs for a moment. */
API(holds) int holds(void) { return (int)(mark_ - (((uintptr_t)&__heap_base + 15) & ~(uintptr_t)15)); }
/* The same game with its things put about another way. */
API(again) void again(int seed) { if (!the) cap_stop(-6); cap_sealed = false; cv_fn_page_begin(the, seed, 1); mark_ = cap_top; }
API(usual) int usual(int kind, int what) { fresh(); return (int)cv_fn_page_usual(the, kind, what); }
