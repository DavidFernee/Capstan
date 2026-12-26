/* Joins the C that capstanc made from the score reader (keel-stave) to the page: the score's text in, a movement or a list of faults out. No rule of the notation is here. */
#define main cap_unused_main
#include "score_web.gen.c"
#undef main
#define API(name) __attribute__((export_name(#name)))
enum { LONGEST = 4096, MOST = 4096 };
static char in_[1 << 18], out_[1 << 24]; static size_t out_n; static bool set_; static uintptr_t mark_;
static void say(CapStr *s) { if (out_n + (size_t)s->len + 1 > sizeof out_) cap_stop(-30); memcpy(out_ + out_n, s->data, (size_t)s->len); out_n += (size_t)s->len; out_[out_n++] = '\n'; }
API(text) char *text(void) { return in_; }
API(most) int most(void) { return (int)sizeof in_; }
API(said) char *said(void) { return out_; }
API(length) int length(void) { return (int)out_n; }
/* 0 and a movement, or 1 and what is wrong with it. */
API(dance) int dance(int n) {
    if (n < 0 || n > (int)sizeof in_) return 2; if (!set_) { cap_top = ((uintptr_t)&__heap_base + 15) & ~(uintptr_t)15; cap_said = say; cap_init_globals(); mark_ = (cap_top + 15) & ~(uintptr_t)15; set_ = true; }
    cap_top = mark_; out_n = 0; CapList *l = cap_list_new(); int from = 0;
    for (int i = 0; i <= n; i++) if (i == n || in_[i] == '\n') { int to = i > from && in_[i - 1] == '\r' ? i - 1 : i; if (to - from > LONGEST || l->len >= MOST) return 2; if (i < n || to > from) cap_list_push(l, cap_vp(cap_str_new(in_ + from, to - from))); from = i + 1; }
    return (int)cv_fn_danced(l);
}
API(where) int where(void) { return cap_stopped_at; }
