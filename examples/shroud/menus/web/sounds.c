/* Joins the C that capstanc made from sound/noises.cap to the page. What a sound was made with is dropped when the next is made. */
#define main cap_unused_main
#include "menu-sounds.c"
#undef main
#define API(name) __attribute__((export_name(#name)))
/* Samples a second, whether it goes round, how many samples, then the samples in sixteen bits. */
API(noise) int32_t *noise(int which, int seed) {
    cap_top = ((uintptr_t)&__heap_base + 15) & ~(uintptr_t)15; cap_init_globals();
    CapList *l = cv_fn_noise(which, seed); int64_t n = l->len - 2;
    int32_t *o = cap_alloc(12 + (size_t)n * 2); o[0] = (int32_t)l->items[0].i; o[1] = (int32_t)l->items[1].i; o[2] = (int32_t)n;
    int16_t *s = (int16_t *)(o + 3); for (int64_t i = 0; i < n; i++) { int64_t v = l->items[i + 2].i; if ((int16_t)v != v) cap_stop(-7); s[i] = (int16_t)v; }
    return o;
}
API(stopped) int stopped(void) { return cap_stopped_at; }
