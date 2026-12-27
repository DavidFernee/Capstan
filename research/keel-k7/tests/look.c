/* Stills of the voyage, from any place aboard: what to look at after a change to what the crew do.
 * usage: look OUTDIR W H SHOT...   SHOT is tick:camera, or tick@ahead,starboard,up,ahead,starboard,up[,lens], mm in the ship's axes: the eye, then what it looks at.
 * or tick~round,up,off: camera 0, degrees round her and up, and how far off in mm. LIGHT=1: the plainer packs that a page draws.
 * Packs that have not been built are left out of the picture. LOOK_TIMES=1: print when each evolution falls, and stop. */
#include "../web/windward_web.c"
#include "../host/k7.h"
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <math.h>
static char said[160][32];
int main(int c,char**v){
    v_start();printf("set %d more %d hand %d rig %d berth %d again %d shift %d last %d end %d tops %d reef %d main %d\n",v_read(11),v_read(21),v_read(12),v_read(13),v_read(14),v_read(22),v_read(23),v_read(24),v_read(15),v_read(28),v_read(29),v_read(30));if(getenv("LOOK_TIMES")||c<5)return c<5&&!getenv("LOOK_TIMES")?2:0;
    setvbuf(stdout,0,_IOLBF,0);int w=atoi(v[2]),h=atoi(v[3]);
    EGLDisplay d=eglGetDisplay(EGL_DEFAULT_DISPLAY);eglInitialize(d,0,0);eglBindAPI(EGL_OPENGL_ES_API);EGLint a[]={EGL_RENDERABLE_TYPE,EGL_OPENGL_ES3_BIT,EGL_SURFACE_TYPE,0,EGL_NONE};EGLConfig g;EGLint k;eglChooseConfig(d,a,&g,1,&k);
    EGLint ca[]={EGL_CONTEXT_MAJOR_VERSION,3,EGL_NONE};EGLContext x=eglCreateContext(d,k?g:NULL,0,ca);if(!eglMakeCurrent(d,0,0,x))return 3;
    int r=k7_dev_open(1,0);if(r){printf("open %d %s\n",r,k7_dev_error());return 1;}
    int s=k7_session_open(K7_R_ALL,1000ull<<20);static uint32_t t,pk[160];r=k7_target_create(s,w,h,getenv("AA")?atoi(getenv("AA")):4,&t);if(r)return 4;
    int n=(int)cv_fn_stage_count();if(n>160)return 5;
    for(int i=0;i<n;i++){CapStr nm=cv_fn_stage_name(i);snprintf(said[i],sizeof said[i],"%s",nm);if(!*nm)continue;char f[256];snprintf(f,sizeof f,"build/light/%s.k7",said[i]);FILE*q=getenv("LIGHT")?fopen(f,"rb"):0;if(!q){snprintf(f,sizeof f,"build/%s.k7",said[i]);q=fopen(f,"rb");}if(!q)continue;fseek(q,0,2);long m=ftell(q);rewind(q);uint8_t*b=malloc(m);if(fread(b,1,m,q)!=(size_t)m)return 6;fclose(q);r=k7_pack_create(s,b,m,&pk[i]);free(b);if(r){printf("%s refused %d\n",f,r);return 1;}}
    uint8_t*px=malloc((size_t)w*h*4);static k7_frame F;
    for(int i=4;i<c;i++){int at=0,cam=0;float e[7]={0,0,0,0,0,0,850};char*q;at=strtol(v[i],&q,10);int own=*q=='@',az=0,el=0,off=0;if(*q=='~'){az=strtol(q+1,&q,10)*100;if(*q==',')el=strtol(q+1,&q,10)*100;if(*q==',')off=strtol(q+1,&q,10);}if(own){q++;for(int j=0;j<7&&*q;j++){e[j]=strtol(q,&q,10);if(*q==',')q++;}}else if(*q==':')cam=atoi(q+1);
        if(v_read(4)>at)v_start();v_tick(at-v_read(4));int32_t*o=v_compose(0,own?1:cam,az,el,off,0);
        if(own){double y=v_read(2)*M_PI/1800,S=sin(y),C=cos(y);int E=v_read(0),N=v_read(1);for(int j=0;j<2;j++){float*p=e+j*3;o[j*3]=E+(int)(p[0]*S+p[1]*C);o[j*3+1]=(int)p[2];o[j*3+2]=-N+(int)(-p[0]*C+p[1]*S);}o[6]=(int)e[6];}
        memset(&F,0,sizeof F);memcpy(F.view,o,96);F.npose=o[793];memcpy(F.pose,o+794,sizeof F.pose);F.npress=o[7546];memcpy(F.press,o+7547,sizeof F.press);
        for(int j=0;j<o[24];j++){int32_t*u=o+25+j*8;if(!pk[u[0]]){continue;}memcpy(&F.draw[F.ndraw],u,32);F.draw[F.ndraw].pack=pk[u[0]];F.ndraw++;}
        F.target=t;F.time_ms=at*100;uint64_t en;r=k7_submit(s,&F,&en,0);if(r){printf("submit %d %s\n",r,k7_dev_error());return 1;}k7_poll(s,en,60000000000ull);r=k7_read(s,t,en,px,(size_t)w*h*4);if(r){printf("read %d\n",r);return 1;}
        char f[700];snprintf(f,sizeof f,"%s/look%02d.ppm",v[1],i-4);FILE*z=fopen(f,"wb");fprintf(z,"P6 %d %d 255\n",w,h);for(int j=0;j<w*h;j++)fwrite(px+j*4,1,3,z);fclose(z);printf("%s: tick %d, %d of %d things, %d people\n",f,at,(int)F.ndraw,o[24],(int)F.npose);}
    return 0;}
