/* Joins the C that capstanc made from Halyard to the page: a file's bytes go in, a picture or a
 * reason comes out. Nothing here reads the file. */
#define main cap_unused_main
#include "halyard-viewer.c"
#undef main
#define API(name) __attribute__((export_name(#name)))
static CapStr *file; static cv_St_DeadeyePictureResult *got; static cv_St_ShantySoundResult *heard; static cv_St_HalyardRebuilt *made;
API(begin) char *begin(int n) {
    if (n < 0) cap_stop(-8);
    cap_top = ((uintptr_t)&__heap_base + 15) & ~(uintptr_t)15; got = 0; heard = 0; made = 0;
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
/* 1 if there is a sound. */
API(sound) int sound(int most) { heard = cv_fn_viewer_sound(file, most); return heard->cv_f_sound != 0; }
API(rate) int rate(void) { return (int)heard->cv_f_sound->cv_f_rate; }
API(channels) int channels(void) { return (int)heard->cv_f_sound->cv_f_channels; }
API(sample_width) int sample_width(void) { return (int)heard->cv_f_sound->cv_f_width; }
API(moments) int moments(void) { return (int)heard->cv_f_sound->cv_f_moments; }
API(samples) const char *samples(void) { return heard->cv_f_sound->cv_f_samples->data; }
API(sound_why) const char *sound_why(void) { return heard->cv_f_error->data; }
API(sound_why_long) int sound_why_long(void) { return (int)heard->cv_f_error->len; }
/* 1 if there is a clean file. */
API(clean) int clean(int max_pixels) { made = cv_fn_viewer_clean(file, max_pixels); return made->cv_f_file != 0; }
API(clean_sound) int clean_sound(int most) { made = cv_fn_viewer_clean_sound(file, most); return made->cv_f_file != 0; }
API(clean_file) const char *clean_file(void) { return made->cv_f_file->data; }
API(clean_long) int clean_long(void) { return (int)made->cv_f_file->len; }
API(clean_why) const char *clean_why(void) { return made->cv_f_error->data; }
API(clean_why_long) int clean_why_long(void) { return (int)made->cv_f_error->len; }
API(stopped) int stopped(void) { return cap_stopped_at; }
API(used) unsigned used(void) { return (unsigned)cap_top; }
