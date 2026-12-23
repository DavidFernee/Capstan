/* Joins the C that capstanc generated from capstan/windward.cap to the page. */
#define main cap_trace_main
#include "windward.c"
#undef main
#ifdef K7_TRACE
int main(void){return cap_trace_main(0,NULL);}
#else
#include <emscripten.h>
static cv_St_Game*G;
EMSCRIPTEN_KEEPALIVE void g_start(void){cap_used=0;cap_init_globals();G=cv_fn_game_new();}
EMSCRIPTEN_KEEPALIVE void g_do(int what,int v){if(G)cv_fn_game_do(G,what,v);}
EMSCRIPTEN_KEEPALIVE void g_tick(void){if(G)cv_fn_game_tick(G);}
EMSCRIPTEN_KEEPALIVE int g_read(int i){return G?(int)cv_fn_game_read(G,i):0;}
EMSCRIPTEN_KEEPALIVE int g_wild(int who,int what,int centi){return G?(int)cv_fn_wild_read(G,who,what,centi):0;}
EMSCRIPTEN_KEEPALIVE int g_arena(void){return (int)cap_used;}
#endif
