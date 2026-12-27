/* Joins the C that capstanc made of the renderer to a page. -DSCENE='"scene-made.c"' names that C. No rule of drawing is here: only how lists go in
 * and out. What `kept_` calls make stays; what a picture makes is dropped at the next. in_(0..1) says where the page may put a list. */
#define main cap_unused_main
#include SCENE
#undef main
#define API(name) __attribute__((export_name(#name)))
enum { MOST = 1 << 19 };
static cv_St_KeelScene *the; static uintptr_t mark_;
static int32_t lists[2][MOST]; static CapVal wide_[2][MOST];
static CapList in_list[2];
static CapList *taken(int i, int n) {
    if (i < 0 || i > 1 || n < 0 || n > MOST) cap_stop(-6);
    for (int j = 0; j < n; j++) wide_[i][j].i = lists[i][j];
    in_list[i].len = n; in_list[i].cap = n; in_list[i].items = wide_[i]; return &in_list[i];
}
static void begin_(void) { if (!the) cap_stop(-6); cap_top = mark_; cap_reuse = false; cv_fn_draw_begin(the); }
/* Before what is to be kept. It is swept whenever sixteen million bytes more have been made. The program's own constants are all numbers, so the scene is all that it holds. */
static void keeping(void) {
    if (!the) cap_stop(-6);
    cap_top = mark_; if (cap_made > 16u << 20) { uint32_t root = (uint32_t)(uintptr_t)the; cap_tidy(&root, &root + 1); }
    cap_reuse = true; cv_fn_draw_begin(the);
}
static void kept_(void) { mark_ = cap_top; cap_reuse = false; }
API(in_) int32_t *in_(int i) { return i == 0 || i == 1 ? lists[i] : 0; }
API(most) int most(void) { return MOST; }
API(open) void open_(int light, int near_, int far_) { cap_floor = cap_top = ((uintptr_t)&__heap_base + 15) & ~(uintptr_t)15; cap_init_globals(); the = cv_fn_draw_open(light, near_, far_); }
/* The orders so far, the first number saying how many follow. */
API(told) int32_t *told(void) {
    CapList *l = cv_fn_draw_told(the); int32_t *o = cap_alloc((size_t)(l->len + 1) * 4); o[0] = (int32_t)l->len;
    for (int64_t i = 0; i < l->len; i++) { int64_t v = l->items[i].i; if ((int32_t)v != v && (uint32_t)v != v) cap_stop(-7); o[i + 1] = (int32_t)v; }
    if (!mark_) kept_(); return o;
}
API(wrong) const char *wrong(void) { return cv_fn_draw_wrong(the)->data; }
API(triangles) int triangles(void) { return (int)cv_fn_draw_triangles(the); }
API(size) void size(int w, int h) { keeping(); cv_fn_draw_size(the, w, h); kept_(); }
API(weather) void weather(int n) { keeping(); cv_fn_draw_weather(the, taken(0, n)); kept_(); }
API(now) void now_(int what, int much) { cv_fn_draw_now(the, what, much); }
API(grass) void grass(int shape, int n) { keeping(); CapList *t = taken(0, n), *l = cap_alloc(sizeof *l); l->len = l->cap = n; l->items = cap_alloc((size_t)n * sizeof(CapVal)); memcpy(l->items, t->items, (size_t)n * sizeof(CapVal)); cv_fn_draw_grass(the, shape, l); kept_(); }
API(country) void country(int side, int side2, int a, int b, int c, int d) { keeping(); cv_fn_draw_country(the, side, side2, a, b, c, d); kept_(); }
API(photograph) int photograph(int which) { return (int)cv_fn_draw_photograph(the, which); }
API(person) int person(int n, int m) { keeping(); int r = (int)cv_fn_draw_person(the, taken(0, n), taken(1, m)); kept_(); return r; }
API(person_picture) int person_picture(int key, int which) { return (int)cv_fn_draw_person_picture(the, key, which); }
API(cleared) void cleared(void) { keeping(); cv_fn_draw_cleared(the); kept_(); }
API(model) void model(int k, int reach, int n) { keeping(); cv_fn_draw_model(the, k, reach, taken(0, n)); kept_(); }
/* The first six numbers of the second list are given back in it. */
API(bounds) void bounds(int n) { cap_top = mark_; CapList *l = cv_fn_draw_bounds(taken(0, n)); for (int i = 0; i < 6; i++) lists[1][i] = (int32_t)l->items[i].i; }
API(packed) void packed(int n) { keeping(); cv_fn_draw_packed(the, taken(0, n)); kept_(); }
API(standing) void standing(int n) { keeping(); cv_fn_draw_standing(the, taken(0, n)); kept_(); }
API(settled) void settled(void) { keeping(); cv_fn_draw_settled(the); kept_(); }
API(picture) void picture(int w, int h, int was, int now, int between, int clock_) { begin_(); size_t made = cap_made; cv_fn_draw_picture(the, w, h, taken(0, was), taken(1, now), between, clock_); cap_made = made; }
API(stopped) int stopped(void) { return cap_stopped_at; }
