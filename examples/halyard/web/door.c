/* Joins the C that capstanc made from Halyard to the page: a file's bytes go in, a picture or a
 * reason comes out. Nothing here reads the file. */
#define main cap_unused_main
#include "halyard-viewer.c"
#undef main
#define API(name) __attribute__((export_name(#name)))
static CapStr *file; static cv_St_DeadeyePictureResult *got;
API(begin) char *begin(int n) {
    if (n < 0) cap_stop(-8);
    cap_top = ((uintptr_t)&__heap_base + 15) & ~(uintptr_t)15; got = 0;
    cap_init_globals();
    file = cap_alloc(sizeof(CapStr) + (size_t)n + 1); file->len = n; return file->data;
}
/* 1 if there is a picture. */
API(picture) int picture(int max_pixels) { got = cv_fn_viewer_picture(file, max_pixels); return got->cv_f_picture != 0; }
API(width) int width(void) { return (int)got->cv_f_picture->cv_f_width; }
API(height) int height(void) { return (int)got->cv_f_picture->cv_f_height; }
API(pixels) const char *pixels(void) { return got->cv_f_picture->cv_f_rgba->data; }
API(why) const char *why(void) { return got->cv_f_error->data; }
API(why_long) int why_long(void) { return (int)got->cv_f_error->len; }
API(stopped) int stopped(void) { return cap_stopped_at; }
API(used) unsigned used(void) { return (unsigned)cap_top; }
