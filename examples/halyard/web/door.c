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
/* A film, handed over in pieces of up to `film_room` bytes and asked for one step at a time. The same room is used
 * for every piece, since Halyard keeps its own copy, and one buffer for every picture and one for all the sound. */
static cv_St_Film *film; static CapStr *piece; static CapByteBuf *dots, *tones; static int piece_room;
/* `apart` is 1 for a film whose sound is in a file of its own. Its bytes come through the same room. */
API(film_begin) char *film_begin(int room, int apart) {
    if (room < 0) cap_stop(-8);
    cap_top = ((uintptr_t)&__heap_base + 15) & ~(uintptr_t)15; got = 0; heard = 0; made = 0;
    cap_init_globals();
    film = apart ? cv_fn_film_open_apart() : cv_fn_film_open(); dots = cap_byte_buffer(0, -8); tones = cap_byte_buffer(0, -8); piece_room = room;
    piece = cap_alloc(sizeof(CapStr) + (size_t)room + 1); return piece->data;
}
API(film_push) int film_push(int n) { if (n < 0 || n > piece_room) cap_stop(-8); piece->len = n; return cv_fn_film_push(film, piece); }
API(film_end) void film_end(void) { cv_fn_film_end(film); }
API(film_sound_push) int film_sound_push(int n) { if (n < 0 || n > piece_room) cap_stop(-8); piece->len = n; return cv_fn_film_sound_push(film, piece); }
API(film_sound_end) void film_sound_end(void) { cv_fn_film_sound_end(film); }
/* 0 more bytes, 1 a picture, 2 ask again, 3 over, 4 wrong, 5 sound, 6 more bytes of the sound's own file. */
API(film_next) int film_next(void) { return (int)cv_fn_film_next(film); }
API(film_picture) const char *film_picture(void) { cv_fn_film_rgba(film, dots); return dots->s->data; }
API(film_half) const char *film_half(void) { cv_fn_film_rgba_half(film, dots); return dots->s->data; }
API(film_rest) void film_rest(void) { cv_fn_film_rest(film); }
API(film_width) int film_width(void) { return (int)cv_fn_film_width(film); }
API(film_height) int film_height(void) { return (int)cv_fn_film_height(film); }
API(film_time) double film_time(void) { return (double)cv_fn_film_time(film); }
API(film_sound) const char *film_sound(void) { cv_fn_film_sound(film, tones); return tones->s->data; }
API(film_sound_moments) int film_sound_moments(void) { return (int)cv_fn_film_sound_moments(film); }
API(film_sound_time) double film_sound_time(void) { return (double)cv_fn_film_sound_time(film); }
API(film_speakers) int film_speakers(void) { return (int)cv_fn_film_speakers(film); }
API(film_has_sound) int film_has_sound(void) { return cv_fn_film_has_sound(film); }
API(film_sound_why) const char *film_sound_why(void) { return cv_fn_film_sound_why(film)->data; }
API(film_sound_why_long) int film_sound_why_long(void) { return (int)cv_fn_film_sound_why(film)->len; }
API(film_length) double film_length(void) { return (double)cv_fn_film_length(film); }
API(film_ready) int film_ready(void) { return cv_fn_film_ready(film); }
API(film_index_at) double film_index_at(void) { return (double)cv_fn_film_index_at(film); }
API(film_indexed) int film_indexed(void) { return cv_fn_film_indexed(film); }
API(film_place_for) double film_place_for(double time) { return time >= 0 && time < 1e15 ? (double)cv_fn_film_place_for(film, (int64_t)time) : 0; }
API(film_restart) int film_restart(double place) { return place >= 0 && place < 1e15 && cv_fn_film_restart(film, (int64_t)place); }
API(film_sound_index_at) double film_sound_index_at(void) { return (double)cv_fn_film_sound_index_at(film); }
API(film_sound_indexed) int film_sound_indexed(void) { return cv_fn_film_sound_indexed(film); }
API(film_sound_place_for) double film_sound_place_for(double time) { return time >= 0 && time < 1e15 ? (double)cv_fn_film_sound_place_for(film, (int64_t)time) : 0; }
API(film_sound_restart) int film_sound_restart(double place) { return place >= 0 && place < 1e15 && cv_fn_film_sound_restart(film, (int64_t)place); }
API(film_full_width) int film_full_width(void) { return (int)cv_fn_film_full_width(film); }
API(film_why) const char *film_why(void) { return cv_fn_film_why(film)->data; }
API(film_why_long) int film_why_long(void) { return (int)cv_fn_film_why(film)->len; }
/* How much this machine can do. It lives in an instance of its own, because a film's may be given up for a new one. */
static cv_St_Pace *pace;
API(pace_begin) void pace_begin(int sizes) { cap_top = ((uintptr_t)&__heap_base + 15) & ~(uintptr_t)15; cap_init_globals(); pace = cv_fn_pace_open(sizes); }
API(pace_took) int pace_took(double took, double shown) { return cv_fn_pace_took(pace, (int64_t)took, (int64_t)shown); }
API(pace_size) int pace_size(void) { return (int)cv_fn_pace_size(pace); }
API(pace_half) int pace_half(void) { return cv_fn_pace_half(pace); }
