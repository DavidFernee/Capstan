/* Browser glue: one session, one canvas. Same core, same shaders as the host. */
#include "../host/k7.h"
#include <emscripten.h>
#include <emscripten/html5.h>
#include <string.h>
#include <stdlib.h>
#include "unshrink.h"
static int S=-1;static uint32_t target;static EMSCRIPTEN_WEBGL_CONTEXT_HANDLE cx;static k7_frame F;static k7_timing T;static uint64_t last[2];
#define API EMSCRIPTEN_KEEPALIVE
API int w_context(void){EmscriptenWebGLContextAttributes a;emscripten_webgl_init_context_attributes(&a);a.majorVersion=2;a.alpha=0;a.depth=0;a.antialias=0;a.stencil=0;a.powerPreference=EM_WEBGL_POWER_PREFERENCE_HIGH_PERFORMANCE;a.enableExtensionsByDefault=1;
    cx=emscripten_webgl_create_context("#gl",&a);if(cx<=0)return K7_E_DEVICE;emscripten_webgl_make_context_current(cx);/* Every target is half-float. iPhones offer those and no wider, under a name of their own. */
    int wide=emscripten_webgl_enable_extension(cx,"EXT_color_buffer_float"),half=emscripten_webgl_enable_extension(cx,"EXT_color_buffer_half_float");return wide||half?K7_OK:K7_E_DEVICE;}
API int w_ask(int tier,int i){if(!i)emscripten_webgl_enable_extension(cx,"KHR_parallel_shader_compile");return k7_dev_ask(tier,i);}
API void w_upto(int k){k7_dev_upto(k);}
API int w_sky(void){return k7_dev_sky();}
API int w_asked(int i){return k7_dev_asked(i);}
API int w_open(int tier){int r=k7_dev_open(tier,1);if(!r&&S<0)S=k7_session_open(K7_R_UPLOAD|K7_R_TARGET|K7_R_SUBMIT,1100ull<<20);return r;}
API void w_lost(void){k7_dev_forget();target=0;}
API uint32_t w_pack(const uint8_t*p,int n){uint32_t h=0;size_t m=(size_t)n;uint8_t*w=k7_unshrink(p,&m);int r=k7_pack_create(S,w?w:p,m,&h);free(w);return r?0:h;}
API void w_drop(uint32_t h){k7_release(S,h);}
API int w_views(const uint8_t*p,int n,int32_t*o){static k7_pack k;size_t m=(size_t)n;uint8_t*w=k7_unshrink(p,&m);int bad=k7_admit(w?w:p,m,&k);free(w);if(bad)return 0;memcpy(o,k.view,sizeof k.view);return (int)k.nview;}
API int w_target(int w,int h,int samples){if(target)k7_release(S,target);target=0;return k7_target_create(S,(uint32_t)w,(uint32_t)h,(uint32_t)samples,&target);}
API void w_screen(int w,int h){k7_dev_screen(w,h);}
API int32_t*w_frame(void){return (int32_t*)&F;}
API int w_submit(void){F.target=target;uint64_t e=0;
    /* At most two frames in flight: poll, never block the page. */
    for(int i=0;i<2;i++)if(last[i]&&k7_poll(S,last[i],0)!=K7_E_PENDING)last[i]=0;if(last[0]&&last[1])return K7_E_BUSY;
    int r=k7_submit(S,&F,&e,&T);if(!r)last[last[0]?1:0]=e;return r;}
API double w_time(int i){return i<0?T.cpu_ms:T.ms[i];}
API int w_count(int i){k7_stats s;k7_get_stats(&s);switch(i){case 0:return (int)T.draws;case 1:return (int)T.tris;case 2:return (int)(s.bytes>>10);case 3:return (int)s.epoch;case 4:return (int)s.compiles;case 5:return (int)s.uploads;case 6:return (int)s.sky_bakes;}return 0;}
API const char*w_error(void){return k7_dev_error();}
int main(void){return 0;}
