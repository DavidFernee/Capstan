/* Capstan's own language server, tools/lsp.cap, or its formatter, tools/fmt.cap, on the page: each the program an editor
 * would start, unchanged. COMPILER_C names what capstanc made of it. Every use is a new copy that is given all it would
 * have read, answers, and is dropped. */
#include "compiler_rt.h"
#define main cap_unused_main
#include COMPILER_C
#undef main
#define API(name) __attribute__((export_name(#name)))
static CapStr *room_of(int n) { if (n < 0 || n > 1 << 24) cap_stop(-8); CapStr *s = cap_alloc(sizeof(CapStr) + (size_t)n + 1); s->len = n; return s; }
API(begin) void begin(void) { cap_top = ((uintptr_t)&__heap_base + 15) & ~(uintptr_t)15; cap_init_globals(); }
/* A word on the command line. */
API(word) char *word(int n) { if (cap_given_n == 8) cap_stop(-7); return (cap_given[cap_given_n++] = room_of(n))->data; }
API(file_name) char *file_name(int n) { if (cap_file_n == CAP_FILES) cap_stop(-7); return (cap_file_name[cap_file_n] = room_of(n))->data; }
API(file_text) char *file_text(int n) { return (cap_file_text[cap_file_n++] = room_of(n))->data; }
API(input) char *input(int n) { return (cap_input = room_of(n))->data; }
/* What it printed, and what came of it. */
API(run) int run(void) { cap_given_code = (int)cv_fn_main(); return (int)cap_out_n; }
API(code) int code(void) { return cap_given_code; }
API(output) char *output(void) { return cap_out; }
/* The first file, as it is now. */
API(kept) char *kept(void) { return cap_file_text[0]->data; }
API(kept_n) int kept_n(void) { return (int)cap_file_text[0]->len; }
API(stopped) int stopped(void) { return cap_stopped_at; }
