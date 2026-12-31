/* Joins the C that capstanc made of First Solo's picture to a page. -DPICTURE='"made.c"' names that C. No rule of drawing is here: only how lists go in
 * and out. What `kept_` calls make stays; what a picture makes is dropped at the next. in_(0..1) says where the page may put a list. As research/keel-draw/web/door.c. */
#define main cap_unused_main
#include PICTURE
#undef main
#define API(name) __attribute__((export_name(#name)))
enum { MOST = 1 << 19 };
static cv_St_FlightPicture *the; static uintptr_t mark_;
static int32_t lists[2][MOST]; static CapVal wide_[2][MOST];
static CapList in_list[2];
static CapList *taken(int i, int n) {
    if (i < 0 || i > 1 || n < 0 || n > MOST) cap_stop(-6);
    for (int j = 0; j < n; j++) wide_[i][j].i = lists[i][j];
    in_list[i].len = n; in_list[i].cap = n; in_list[i].items = wide_[i]; return &in_list[i];
}
/* The same, for a list that the picture goes on holding. */
static CapList *copied(int i, int n) {
    CapList *t = taken(i, n), *l = cap_alloc(sizeof *l); l->len = l->cap = n; l->items = cap_alloc((size_t)(n + 1) * sizeof(CapVal)); memcpy(l->items, t->items, (size_t)n * sizeof(CapVal)); return l;
}
static void keeping(void) {
    if (!the) cap_stop(-6);
    cap_top = mark_; if (cap_made > 16u << 20) { uint32_t root = (uint32_t)(uintptr_t)the; cap_tidy(&root, &root + 1); }
    cap_reuse = true; cv_fn_draw_begin(the);
}
static void kept_(void) { mark_ = cap_top; cap_reuse = false; }
API(in_) int32_t *in_(int i) { return i == 0 || i == 1 ? lists[i] : 0; }
API(most) int most(void) { return MOST; }
API(open) void open_(int light, int n) { cap_floor = cap_top = ((uintptr_t)&__heap_base + 15) & ~(uintptr_t)15; cap_init_globals(); the = cv_fn_draw_open(light, copied(0, n)); }
/* The orders so far, the first number saying how many follow. */
API(told) int32_t *told(void) {
    CapList *l = cv_fn_draw_told(the); int32_t *o = cap_alloc((size_t)(l->len + 1) * 4); o[0] = (int32_t)l->len;
    for (int64_t i = 0; i < l->len; i++) { int64_t v = l->items[i].i; if ((int32_t)v != v && (uint32_t)v != v) cap_stop(-7); o[i + 1] = (int32_t)v; }
    if (!mark_) kept_(); return o;
}
API(wrong) const char *wrong(void) { return cv_fn_draw_wrong(the)->data; }
API(triangles) int triangles(void) { return (int)cv_fn_draw_triangles(the); }
API(picture_of) int picture_of(int which) { return which < 0 || which > 8 ? -1 : (int)cv_fn_draw_picture_of(the, which); }
API(photograph) void photograph(int which, int w, int h) { if (which < 0 || which > 4) cap_stop(-6); keeping(); cv_fn_draw_photograph(the, which, w, h); kept_(); }
API(shape) int shape(int block, int corners, int indices) { keeping(); int r = (int)cv_fn_draw_shape(the, block, corners, indices); kept_(); return r; }
API(settled) void settled(void) { keeping(); cv_fn_draw_settled(the); kept_(); }
API(woodland) void woodland(int trees, int squares) { keeping(); CapList *t = copied(0, trees); cv_fn_draw_woodland(the, t, copied(1, squares)); kept_(); }
API(town) void town(int houses, int squares) { keeping(); CapList *h = taken(0, houses); cv_fn_draw_town(the, h, copied(1, squares)); kept_(); }
API(seated) void seated(int n) { keeping(); cv_fn_draw_seated(the, taken(0, n)); kept_(); }
API(size) void size(int w, int h) { keeping(); cv_fn_draw_size(the, w, h); kept_(); }
API(picture) void picture(int w, int h, int n) { if (!the) cap_stop(-6); cap_top = mark_; cap_reuse = false; cv_fn_draw_begin(the); size_t made = cap_made; cv_fn_draw_picture(the, w, h, taken(0, n)); cap_made = made; }
API(stopped) int stopped(void) { return cap_stopped_at; }
