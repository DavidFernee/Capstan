/* Joins the C that capstanc generated from lib/sail/underway to the page. Scratch made during a call is dropped after it, so nothing grows. */
#define main cap_trace_main
#include "tallship_sail.c"
#undef main
#ifdef TALLSHIP_TRACE
int main(void){return cap_trace_main(0,NULL);}
#else
#ifdef __EMSCRIPTEN__
#include <emscripten.h>
#else
#define EMSCRIPTEN_KEEPALIVE
#endif
#define MOST 512
static cv_St_Underway*U;static int32_t given[MOST],folk[8+12*(8+185)];
#define SCRATCH(x) size_t keep=cap_used;x;cap_used=keep
EMSCRIPTEN_KEEPALIVE int32_t*t_given(void){return given;}
/* A new voyage, for the ship whose n numbers (sail/figures) are in given. */
EMSCRIPTEN_KEEPALIVE int t_start(int n){if(n<1||n>MOST)return 0;cap_used=0;cap_init_globals();CapList*l=cap_list_new();for(int i=0;i<n;i++)cap_ilist_push(l,given[i]);U=cv_fn_set_out(cv_fn_make_from(l));return 1;}
EMSCRIPTEN_KEEPALIVE void t_do(int what,int v){if(U){SCRATCH(cv_fn_order(U,what,v));}}
EMSCRIPTEN_KEEPALIVE void t_tick(void){if(U){SCRATCH(cv_fn_sail_on(U));}}
EMSCRIPTEN_KEEPALIVE int t_read(int i){int r=0;if(U){SCRATCH(r=(int)cv_fn_told_of(U,i));}return r;}
EMSCRIPTEN_KEEPALIVE int32_t*t_people(int centi){if(U){SCRATCH(cv_fn_people_at(U,centi));for(int i=0;i<(int)(sizeof folk/4);i++)folk[i]=(int32_t)cap_list_get(U->cv_f_f,i,0).i;}return folk;}
EMSCRIPTEN_KEEPALIVE int t_line(int i,int end,int axis){int r=0;if(U){SCRATCH(r=(int)cv_fn_line_of(U,i,end,axis));}return r;}
/* Dolphins (0 to 2) and an albatross (3) that keep her company: keel-k7's windward. */
EMSCRIPTEN_KEEPALIVE int t_wild(int who,int what,int centi){int r=0;if(U){SCRATCH(r=(int)cv_fn_company(U,who,what,centi));}return r;}
EMSCRIPTEN_KEEPALIVE int32_t*t_wild_pose(int who,int centi){static int32_t p[185];if(U){size_t keep=cap_used;CapList*l=cv_fn_company_pose(U,who,centi);for(int i=0;i<185;i++)p[i]=(int32_t)cap_list_get(l,i,0).i;cap_used=keep;}return p;}
#endif
