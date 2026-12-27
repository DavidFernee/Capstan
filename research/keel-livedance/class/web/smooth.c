/* Draws sheets smooth, as keel-swan's lib/supple and keel-studio's lib/clinging do, on many numbers a corner at once. Built and called by forms.py. */
#include <string.h>
#include <stdlib.h>
typedef const int *I;
/* Each corner of `who` to the middle of those beside it, one after another, `times` times over. x: n corners of k numbers. */
void one_by_one(float *x, long k, I who, long m, I first, I next, int times) {
    float *s = malloc(k * sizeof *s); for (int t = 0; t < times; t++) for (long i = 0; i < m; i++) { memset(s, 0, k * sizeof *s); int a = first[i], b = first[i + 1]; for (int j = a; j < b; j++) { const float *q = x + next[j] * k; for (long c = 0; c < k; c++) s[c] += q[c]; } float w = 1.f / (b - a), *o = x + who[i] * k; for (long c = 0; c < k; c++) o[c] = s[c] * w; } free(s);
}
/* All at once. self: 1 if a corner counts itself, once for each triangle it is in. by: how far each goes, of 1. */
void together(float *x, long n, long k, I tri, long tris, const float *by, int self, int times) {
    float *s = malloc(n * k * sizeof *s), *many = calloc(n, sizeof *many); for (long i = 0; i < tris * 3; i++) many[tri[i]] += 2 + self;
    for (int t = 0; t < times; t++) { memset(s, 0, n * k * sizeof *s);
        for (long i = 0; i < tris; i++) { float *q[3], *o[3]; for (int e = 0; e < 3; e++) { q[e] = x + tri[i * 3 + e] * k; o[e] = s + tri[i * 3 + e] * k; } for (long c = 0; c < k; c++) { float a = q[0][c], b = q[1][c], d = q[2][c], all = a + b + d; o[0][c] += self ? all : all - a; o[1][c] += self ? all : all - b; o[2][c] += self ? all : all - d; } }
        for (long i = 0; i < n; i++) if (many[i] > 0 && by[i] > 0) { float w = 1 / many[i], *o = x + i * k, *q = s + i * k; for (long c = 0; c < k; c++) o[c] += (q[c] * w - o[c]) * by[i]; } }
    free(s); free(many);
}
/* A strap's threads, pairs of corners, give by so much and no more: whatever is stretched past `most` is drawn in from both ends, one thread after another. */
void strapped(float *p, I tie, const float *most, long m, int times) {
    for (int t = 0; t < times; t++) for (long i = 0; i < m; i++) { float *a = p + tie[i * 2] * 3, *b = p + tie[i * 2 + 1] * 3, x = b[0] - a[0], y = b[1] - a[1], z = b[2] - a[2], s = x * x + y * y + z * z; if (s <= most[i] * most[i]) continue; s = __builtin_sqrtf(s); s = (s - most[i]) / s / 2; a[0] += x * s; a[1] += y * s; a[2] += z * s; b[0] -= x * s; b[1] -= y * s; b[2] -= z * s; }
}
/* Hollows filled: each corner to the middle of those beside it, but only as far as that is outward. */
void outward(float *p, const float *nor, long n, I tri, long tris, const float *by, int times) {
    float *s = malloc(n * 3 * sizeof *s), *many = calloc(n, sizeof *many); for (long i = 0; i < tris * 3; i++) many[tri[i]] += 2;
    for (int t = 0; t < times; t++) { memset(s, 0, n * 3 * sizeof *s);
        for (long i = 0; i < tris; i++) { int a = tri[i * 3] * 3, b = tri[i * 3 + 1] * 3, c = tri[i * 3 + 2] * 3; for (int k = 0; k < 3; k++) { float x = p[a + k], y = p[b + k], z = p[c + k]; s[a + k] += y + z; s[b + k] += x + z; s[c + k] += x + y; } }
        for (long i = 0; i < n; i++) if (many[i] > 0 && by[i] > 0) { float *o = p + i * 3, *q = s + i * 3, w = 1 / many[i], out = 0; const float *u = nor + i * 3; for (int k = 0; k < 3; k++) out += (q[k] * w - o[k]) * u[k]; if (out > 0) for (int k = 0; k < 3; k++) o[k] += u[k] * out * by[i]; } }
    free(s); free(many);
}
