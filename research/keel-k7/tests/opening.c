/* The first minute of the voyage, for the page to play while she herself is on her way: what the page would draw, camera and all, so that she takes its place without a jump.
 * usage: opening W H SECONDS RATE CLOCK > raw rgb24 frames. CLOCK: what the page's clock says at the first of them, seconds. */
#include "../web/windward_web.c"
#include "../host/k7.h"
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <math.h>
int main(int c,char**v){
    if(c<6)return 2;v_start();fprintf(stderr,"set %d more %d hand %d rig %d berth %d again %d shift %d last %d end %d tops %d reef %d main %d\n",v_read(11),v_read(21),v_read(12),v_read(13),v_read(14),v_read(22),v_read(23),v_read(24),v_read(15),v_read(28),v_read(29),v_read(30));
    int w=atoi(v[1]),h=atoi(v[2]),rate=atoi(v[4]),frames=atoi(v[3])*rate,clock=atoi(v[5]);
    EGLDisplay d=eglGetDisplay(EGL_DEFAULT_DISPLAY);eglInitialize(d,0,0);eglBindAPI(EGL_OPENGL_ES_API);EGLint a[]={EGL_RENDERABLE_TYPE,EGL_OPENGL_ES3_BIT,EGL_SURFACE_TYPE,0,EGL_NONE};EGLConfig g;EGLint k;eglChooseConfig(d,a,&g,1,&k);
    EGLint ca[]={EGL_CONTEXT_MAJOR_VERSION,3,EGL_NONE};EGLContext x=eglCreateContext(d,k?g:NULL,0,ca);if(!eglMakeCurrent(d,0,0,x))return 3;
    int r=k7_dev_open(1,0);if(r){fprintf(stderr,"open %d %s\n",r,k7_dev_error());return 1;}
    int s=k7_session_open(K7_R_ALL,1000ull<<20);static uint32_t t,pk[128];r=k7_target_create(s,w,h,getenv("AA")?atoi(getenv("AA")):4,&t);if(r)return 4;
    static char said[32];int n=(int)cv_fn_stage_count();if(n>128)return 5;
    for(int i=0;i<n;i++){CapStr nm=cv_fn_stage_name(i);snprintf(said,sizeof said,"%s",nm);if(!*nm)continue;char f[256];snprintf(f,sizeof f,"build/%s.k7",said);FILE*q=fopen(f,"rb");if(!q)continue;fseek(q,0,2);long m=ftell(q);rewind(q);uint8_t*b=malloc(m);if(fread(b,1,m,q)!=(size_t)m)return 6;fclose(q);r=k7_pack_create(s,b,m,&pk[i]);free(b);if(r){fprintf(stderr,"%s refused %d\n",f,r);return 1;}}
    uint8_t*px=malloc((size_t)w*h*4);static k7_frame F;
    /* K7_PART=k/n: only the k-th of n runs of frames, so that several can be drawn at once. */
    int part=0,parts=1;if(getenv("K7_PART"))sscanf(getenv("K7_PART"),"%d/%d",&part,&parts);
    for(int i=frames*part/parts;i<frames*(part+1)/parts;i++){int at=(int)((int64_t)i*10/rate),centi=(int)((int64_t)i*100/rate%10);v_tick(at-v_read(4));int32_t*o=v_compose(centi,v_camera(),0,0,0,w<h?1250:0);
        memset(&F,0,sizeof F);memcpy(F.view,o,96);F.npose=o[793];memcpy(F.pose,o+794,sizeof F.pose);F.npress=o[7546];memcpy(F.press,o+7547,sizeof F.press);
        for(int j=0;j<o[24];j++){int32_t*u=o+25+j*8;if(!pk[u[0]])continue;memcpy(&F.draw[F.ndraw],u,32);F.draw[F.ndraw].pack=pk[u[0]];F.ndraw++;}
        F.target=t;F.time_ms=clock*1000+(int64_t)i*1000/rate;uint64_t en;r=k7_submit(s,&F,&en,0);if(r){fprintf(stderr,"submit %d %s\n",r,k7_dev_error());return 1;}k7_poll(s,en,60000000000ull);r=k7_read(s,t,en,px,(size_t)w*h*4);if(r)return 1;
        for(int j=0;j<w*h;j++)if(fwrite(px+j*4,1,3,stdout)!=3)return 1;}
    return 0;}
