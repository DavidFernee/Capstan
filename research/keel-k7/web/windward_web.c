/* Joins the C that capstanc generated from the game, the voyage and the stage to the page. */
#define main cap_trace_main
#include "windward.c"
#undef main
#ifdef K7_TRACE
int main(void){return cap_trace_main(0,NULL);}
#else
#ifdef __EMSCRIPTEN__
#include <emscripten.h>
#else
#define EMSCRIPTEN_KEEPALIVE
#endif
static cv_St_Game*G;
EMSCRIPTEN_KEEPALIVE void g_start(void){cap_used=0;cap_init_globals();G=cv_fn_game_new();}
EMSCRIPTEN_KEEPALIVE void g_do(int what,int v){if(G)cv_fn_game_do(G,what,v);}
EMSCRIPTEN_KEEPALIVE void g_tick(void){if(G)cv_fn_game_tick(G);}
EMSCRIPTEN_KEEPALIVE int g_read(int i){return G?(int)cv_fn_game_read(G,i):0;}
EMSCRIPTEN_KEEPALIVE int g_wild(int who,int what,int centi){return G?(int)cv_fn_wild_read(G,who,what,centi):0;}
EMSCRIPTEN_KEEPALIVE int32_t*g_pose(int who,int centi){static int32_t p[211];size_t keep=cap_used;for(int i=0;i<211;i++)p[i]=G?(int32_t)cv_fn_wild_bone(G,who,centi,i):0;cap_used=keep;return p;}
EMSCRIPTEN_KEEPALIVE int g_arena(void){return (int)cap_used;}
/* The voyage. Scratch made during a call is dropped after it: nothing that lasts
 * is allocated once v_start has returned, and only integers leave a call. */
static cv_St_Voyage*V;static cv_St_Stage*ST;static int32_t frame[24+1+96*8+1+32*211+1+20*12];
#define SCRATCH(x) size_t keep=cap_used;x;cap_used=keep
static int DAY=-1; /* the day's weather, by its number: 0 is fair. The tests and stills take it from the environment. */
EMSCRIPTEN_KEEPALIVE void v_day(int d){DAY=d;}
EMSCRIPTEN_KEEPALIVE void v_start(void){cap_used=0;cap_init_globals();if(DAY<0){const char*d=getenv("DAY");DAY=d?atoi(d):0;}V=cv_fn_voyage_in(DAY);ST=cv_fn_stage_new();
    /* Her lines lie where they belong in the very first picture, before any time has gone by. */
    for(int i=0;i<3;i++){SCRATCH(cv_fn_lines_move(V));}}
EMSCRIPTEN_KEEPALIVE void v_tick(int n){while(V&&n-->0){SCRATCH(cv_fn_voyage_tick(V));}}
/* Far on in one go: her lines are worked out over the last forty seconds only. */
EMSCRIPTEN_KEEPALIVE void v_skip(int n){while(V&&n>400){n--;SCRATCH(cv_fn_voyage_skim(V));}v_tick(n);}
EMSCRIPTEN_KEEPALIVE int v_read(int i){int r=0;if(V){SCRATCH(r=(int)cv_fn_voyage_read(V,i));}return r;}
EMSCRIPTEN_KEEPALIVE int v_beacon(int i,int w){int r=0;if(V){SCRATCH(r=(int)cv_fn_voyage_beacon(V,i,w));}return r;}
EMSCRIPTEN_KEEPALIVE int v_leg(int i,int w){int r=0;if(V){SCRATCH(r=(int)cv_fn_voyage_leg(V,i,w));}return r;}
EMSCRIPTEN_KEEPALIVE int32_t*v_compose(int centi,int cam,int az,int el,int far_,int fov){if(!V)return 0;SCRATCH(cv_fn_compose(V,ST,centi,cam,az,el,far_,fov));for(int i=0;i<(int)(sizeof frame/4);i++)frame[i]=(int32_t)cv_fn_stage_read(ST,i);return frame;}
EMSCRIPTEN_KEEPALIVE void v_look(int along,int up){if(V)cv_fn_turns_about(ST,along,up);}
EMSCRIPTEN_KEEPALIVE void v_head(int turn,int tip,int lens){if(V)cv_fn_head_to(ST,turn,tip,lens);}
EMSCRIPTEN_KEEPALIVE int v_camera(void){int r;SCRATCH(r=(int)cv_fn_director(V));return r;}
#endif
