/* What Capstan's language server and formatter need besides capstan_rt.h, so that both run on the page as they are:
 * input and output are memory, and files are the few the page hands over. Each function does what runtime/capstan_rt.h
 * does. A path is stricter here: plain names of letters, digits, '_', '-' and '.' only.
 * This is NOT the Capstan runtime and carries none of its assurance. */
#ifndef CAPSTAN_COMPILER_RT_H
#define CAPSTAN_COMPILER_RT_H
#define CAP_PERM_ROOM (1 << 21)
#define CAP_OWN_ESCAPES
#include "capstan_rt.h"
struct CapHost { int which; };
#define cap_blist_get_proved cap_blist_get
static int64_t cap_wrapping_add(int64_t a, int64_t b) { return (int64_t)((uint64_t)a + (uint64_t)b); }
static int64_t cap_wrapping_shl(int64_t a, int64_t n, int64_t l) { if (n < 0 || n > 63) cap_stop(l); return (int64_t)((uint64_t)a << n); }
static CapVal cap_list_remove(CapList *l, int64_t i, int64_t n) { if ((uint64_t)i >= (uint64_t)l->len) cap_stop(n); CapVal v = l->items[i]; memmove(l->items + i, l->items + i + 1, sizeof(CapVal) * (size_t)(l->len - i - 1)); l->len--; return v; }
static int cap_before(CapStr *a, CapStr *b) { int64_t n = a->len < b->len ? a->len : b->len; int c = memcmp(a->data, b->data, (size_t)n); return c ? c < 0 : a->len < b->len; }
static void cap_list_sort_s(CapList *l) { for (int64_t i = 1; i < l->len; i++) { CapVal v = l->items[i]; int64_t j = i; while (j > 0 && cap_before(v.p, l->items[j - 1].p)) { l->items[j] = l->items[j - 1]; j--; } l->items[j] = v; } }
/* Words made safe to put somewhere */
typedef struct CapWords { char *d; int64_t n; } CapWords;
static void cap_put(CapWords *w, char c) { w->d[w->n++] = c; }
static void cap_puts(CapWords *w, const char *s) { while (*s) cap_put(w, *s++); }
static CapStr *cap_words_new(CapWords *w, int64_t most) { CapStr *r = cap_alloc(sizeof(CapStr) + (size_t)most + 1); w->d = r->data; w->n = 0; return r; }
static CapStr *cap_words_end(CapStr *r, CapWords *w) { r->len = w->n; r->data[w->n] = 0; return r; }
static CapStr *cap_escape_c(CapStr *t) {
    CapWords w; CapStr *r = cap_words_new(&w, t->len * 4);
    for (int64_t i = 0; i < t->len; i++) { unsigned char c = (unsigned char)t->data[i]; if (c == '\\' || c == '"' || c == '?') { cap_put(&w, '\\'); cap_put(&w, (char)c); } else if (c >= 32 && c < 127) cap_put(&w, (char)c); else { cap_put(&w, '\\'); cap_put(&w, (char)('0' + (c >> 6))); cap_put(&w, (char)('0' + (c >> 3 & 7))); cap_put(&w, (char)('0' + (c & 7))); } }
    return cap_words_end(r, &w);
}
/* The length of the valid UTF-8 at s, or 0. */
static int cap_seq(const unsigned char *s, int64_t n, uint32_t *cp) {
    int k; uint32_t c = s[0], lo;
    if (c < 0x80) { *cp = c; return 1; } if (c >= 0xC2 && c <= 0xDF) { k = 2; c &= 31; lo = 0x80; } else if (c >= 0xE0 && c <= 0xEF) { k = 3; c &= 15; lo = 0x800; } else if (c >= 0xF0 && c <= 0xF4) { k = 4; c &= 7; lo = 0x10000; } else return 0;
    if (n < k) return 0;
    for (int i = 1; i < k; i++) { if ((s[i] & 0xC0) != 0x80) return 0; c = c << 6 | (s[i] & 63); }
    if (c < lo || c > 0x10FFFF || (c >= 0xD800 && c <= 0xDFFF)) return 0;
    *cp = c; return k;
}
static void cap_hex(CapWords *w, uint32_t v, int n) { while (n--) cap_put(w, "0123456789abcdef"[v >> (n * 4) & 15]); }
static CapStr *cap_escape_json(CapStr *t) {
    CapWords w; CapStr *r = cap_words_new(&w, t->len * 6); const unsigned char *s = (const unsigned char *)t->data; int64_t i = 0;
    while (i < t->len) {
        unsigned char c = s[i];
        if (c == '"' || c == '\\') { cap_put(&w, '\\'); cap_put(&w, (char)c); i++; } else if (c == '\n') { cap_puts(&w, "\\n"); i++; } else if (c == '\t') { cap_puts(&w, "\\t"); i++; } else if (c == '\r') { cap_puts(&w, "\\r"); i++; }
        else if (c < 32 || c == 127 || c == '<' || c == '>' || c == '&') { cap_puts(&w, "\\u"); cap_hex(&w, c, 4); i++; }
        else { uint32_t cp = 0; int k = cap_seq(s + i, t->len - i, &cp); if (!k) { cap_puts(&w, "\\ufffd"); i++; } else if (cp == 0x2028 || cp == 0x2029) { cap_puts(&w, "\\u"); cap_hex(&w, cp, 4); i += k; } else while (k--) cap_put(&w, (char)s[i++]); }
    }
    return cap_words_end(r, &w);
}
static CapStr *cap_escape_log(CapStr *t) {
    CapWords w; CapStr *r = cap_words_new(&w, t->len * 4); const unsigned char *s = (const unsigned char *)t->data; int64_t i = 0;
    while (i < t->len) {
        uint32_t cp = 0; int k = cap_seq(s + i, t->len - i, &cp);
        bool bad = !k || cp < 32 || (cp >= 0x7F && cp <= 0x9F) || cp == '\\' || cp == 0x061C || cp == 0x200E || cp == 0x200F || (cp >= 0x2028 && cp <= 0x202E) || (cp >= 0x2066 && cp <= 0x2069) || cp == 0xFEFF;
        if (!k) k = 1;
        while (k--) { if (bad) { cap_puts(&w, "\\x"); cap_hex(&w, s[i], 2); } else cap_put(&w, (char)s[i]); i++; }
    }
    return cap_words_end(r, &w);
}
/* A checker makes no C here, but its code names what would. */
CAP_NEVER(CapStr *, cap_c_ident, (CapStr *a, CapStr *b, int64_t l)) CAP_NEVER(CapStr *, cap_c_digits, (int64_t v, int64_t l)) CAP_NEVER(CapStr *, cap_c_string, (CapStr *t, int64_t l))
static CapStr *cap_path_text(CapStr *p) { return p; }
static CapStr *cap_validate_path(CapStr *t) {
    int64_t from = 0; if (!t->len || t->len > 200) return NULL;
    for (int64_t i = 0; i <= t->len; i++) {
        char c = i < t->len ? t->data[i] : '/';
        if (c == '/') { if (i == from || t->data[from] == '.' || t->data[i - 1] == '.') return NULL; from = i + 1; }
        else if (!((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '_' || c == '-' || c == '.')) return NULL;
    }
    return cap_str_new(t->data, t->len);
}
/* What the page hands over: standard input, words on the command line, and files by name. */
#define CAP_FILES 32
static CapStr *cap_input, *cap_given[8], *cap_file_name[CAP_FILES], *cap_file_text[CAP_FILES]; static int64_t cap_input_at, cap_out_n, cap_out_room; static int cap_given_n, cap_given_code, cap_file_n; static char *cap_out;
static void cap_say(const char *s, int64_t n) {
    if (cap_out_n + n > cap_out_room) { int64_t r = (cap_out_n + n) * 2 + 4096; char *b = cap_alloc((size_t)r); if (cap_out_n) memcpy(b, cap_out, (size_t)cap_out_n); cap_out = b; cap_out_room = r; }
    memcpy(cap_out + cap_out_n, s, (size_t)n); cap_out_n += n;
}
static CapStr *cap_read_bytes(int64_t n, int64_t l) {
    if (n < 0) cap_stop(l); int64_t left = cap_input ? cap_input->len - cap_input_at : 0; if (n && !left) return NULL; if (n > left) n = left;
    CapStr *r = cap_str_new(cap_input ? cap_input->data + cap_input_at : "", n); cap_input_at += n; return r;
}
static struct CapHost cap_one;
static CapHost *cap_host_stdout(void) { return &cap_one; }
static CapHost *cap_host_start_directory(CapStr *r) { (void)r; return NULL; }
static CapHost *cap_host_arg_directory(int64_t i, CapStr *r) { (void)i; (void)r; return &cap_one; }
static int64_t cap_stdout_write(CapHost *h, CapStr *d) { (void)h; cap_say(d->data, d->len); return d->len; }
static CapStr *cap_dir_read(CapHost *d, CapStr *name, int64_t most, int64_t l) { (void)d; (void)l; for (int i = 0; i < cap_file_n; i++) if (cap_str_eq(cap_file_name[i], name) && cap_file_text[i]->len <= most) return cap_file_text[i]; return NULL; }
/* For the formatter: the file named on the command line, and what is written back in its place. */
static CapStr *cap_bytes_of_text(CapStr *t) { return t; }
static CapStr *cap_arg_name(int64_t i) { return i < cap_given_n ? cap_given[i] : NULL; }
static CapHost *cap_host_arg_parent(int64_t i, CapStr *r) { (void)i; (void)r; return &cap_one; }
static int64_t cap_dir_write_cap(CapHost *d, CapStr *name, CapStr *data) { (void)d; for (int i = 0; i < cap_file_n; i++) if (cap_str_eq(cap_file_name[i], name)) { cap_file_text[i] = data; return 0; } return -1; }
static CapList *cap_args_bounded(int64_t n, int64_t each, int64_t all, int64_t l) { (void)each; (void)all; if (cap_given_n > n) cap_stop(l); CapList *r = cap_list_new(); for (int i = 0; i < cap_given_n; i++) cap_list_push(r, cap_vp(cap_given[i])); return r; }
#endif
