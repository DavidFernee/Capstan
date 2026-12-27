/* Joins the C that capstanc made from lib/ to the page: numbers in and out. No rule of the fire is here. f_start drops everything the last fire made. */
#define main cap_unused_main
#include "fire.c"
#undef main
#define API(name) __attribute__((export_name(#name)))
static cv_St_Scene *S; static float out_[40000 * 2]; static uint8_t kinds_[40000];
static float q(int64_t v) { return (float)((double)v / 268435456.0); }
API(f_start) void f_start(void) { cap_top = ((uintptr_t)&__heap_base + 15) & ~(uintptr_t)15; cap_init_globals(); S = cv_fn_scene(); }
API(f_sky) void f_sky(int a, int b, int c, int d, int e) { cv_fn_weather(S, a, b, c, d, e); }
API(f_dry) void f_dry(int k) { cv_fn_parch(S, k); }
API(f_run) void f_run(int m) { cv_fn_ahead(S, m); }
API(f_light) int f_light(int x, int z) { return cv_fn_strike(S, x, z); }
API(f_lay) void f_lay(int x, int z, int tenths) { cv_fn_lay(S, x, z, tenths); }
API(f_kinds) uint8_t *f_kinds(void) { for (int i = 0; i < 40000; i++) kinds_[i] = (uint8_t)S->cv_f_c->cv_f_cover->items[i].i; return kinds_; }
API(f_ground) float *f_ground(void) { for (int i = 0; i < 40000; i++) out_[i] = (float)S->cv_f_c->cv_f_ground->items[i].i / 10; return out_; }
/* The edge, in cells, nought at the fire's edge and below it inside; then minutes since each place caught, or -1. */
API(f_edge) float *f_edge(void) { cv_St_Country *c = S->cv_f_c; for (int i = 0; i < 40000; i++) { out_[i] = (float)c->cv_f_phi->items[i].i / 1048576; int64_t t = c->cv_f_lit->items[i].i; out_[40000 + i] = t < 0 ? -1 : (float)(c->cv_f_clock - t) / 60; } return out_; }
/* Water on the ground, mm; then how fiercely each place burnt, kW a metre. */
API(f_more) float *f_more(void) { cv_St_Country *c = S->cv_f_c; for (int i = 0; i < 40000; i++) { out_[i] = (float)c->cv_f_laid->items[i].i / 1000; out_[40000 + i] = (float)c->cv_f_fierce->items[i].i; } return out_; }
/* seconds; cells burnt; spot fires; litres; hottest kW/m in the last minute; water in the grass, litter and heath, %; drought factor; then for each cover, km/h and kW/m at the head. */
API(f_state) float *f_state(void) { cv_St_Country *c = S->cv_f_c; float *o = out_; *o++ = (float)c->cv_f_clock; *o++ = (float)c->cv_f_burnt; *o++ = (float)c->cv_f_spots; *o++ = (float)c->cv_f_litres; *o++ = (float)c->cv_f_hottest; for (int k = 0; k < 3; k++) *o++ = q(cv_fn_Damp__moisture(c->cv_f_damp, k)); *o++ = q(cv_fn_Damp__drought(c->cv_f_damp)); for (int k = 0; k < c->cv_f_paces->len; k++) { cv_St_Pace *p = c->cv_f_paces->items[k].p; *o++ = q(p->cv_f_kmh); *o++ = (float)p->cv_f_power; } return out_; }
/* How many animals; then for each: its own number, kind, metres east and south, degrees it faces, mm a second, what it is doing (lib/fauna.cap), metres travelled. */
API(f_many) int f_many(void) { return (int)S->cv_f_wild->cv_f_all->len; }
API(f_animals) float *f_animals(void) { float *o = out_; for (int i = 0; i < S->cv_f_wild->cv_f_all->len; i++) { cv_St_Animal *a = S->cv_f_wild->cv_f_all->items[i].p; *o++ = (float)a->cv_f_id; *o++ = (float)a->cv_f_kind; *o++ = (float)a->cv_f_x / 1000; *o++ = (float)a->cv_f_z / 1000; *o++ = (float)a->cv_f_face; *o++ = (float)a->cv_f_speed; *o++ = (float)a->cv_f_doing; *o++ = (float)a->cv_f_gone / 1000; } return out_; }
/* A burning thing and a hose of so many mL a second: is it out, litres, seconds, the least litres, the least mL a second, m2 alight. */
API(f_hose) float *f_hose(int thing, int ml) { cv_fn_hose(S, thing, ml); cv_St_Blaze *b = S->cv_f_things->items[thing].p; out_[0] = S->cv_f_last->cv_f_out; out_[1] = q(S->cv_f_last->cv_f_litres); out_[2] = q(S->cv_f_last->cv_f_seconds); out_[3] = q(cv_fn_Blaze__least_water(b)); out_[4] = q(cv_fn_Blaze__least_flow(b)) * 1000; out_[5] = q(b->cv_f_area); return out_; }
API(f_where) int f_where(void) { return cap_stopped_at; }
