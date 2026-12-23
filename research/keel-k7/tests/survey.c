/* Developer preview of the voyage: the frame Capstan composes, drawn off screen.
 * usage: survey OUTDIR W H tick [east up north east up north fov]... : free cameras along the shore   K7_TIER=1 for full quality */
#include "../web/windward_web.c"
#include "../host/k7.h"
#include <EGL/egl.h>
#include <EGL/eglext.h>
int main(int c,char**v){
    if(c<4)return 2;int w=atoi(v[2]),h=atoi(v[3]);
    EGLDisplay d=eglGetDisplay(EGL_DEFAULT_DISPLAY);eglInitialize(d,0,0);eglBindAPI(EGL_OPENGL_ES_API);EGLint a[]={EGL_RENDERABLE_TYPE,EGL_OPENGL_ES3_BIT,EGL_SURFACE_TYPE,0,EGL_NONE};EGLConfig g;EGLint k;eglChooseConfig(d,a,&g,1,&k);
    EGLint ca[]={EGL_CONTEXT_MAJOR_VERSION,3,EGL_NONE};EGLContext x=eglCreateContext(d,k?g:NULL,0,ca);if(!eglMakeCurrent(d,0,0,x))return 3;
    int r=k7_dev_open(getenv("K7_TIER")?1:0,0);if(r){printf("open %d %s\n",r,k7_dev_error());return 1;}
    int s=k7_session_open(K7_R_ALL,1000ull<<20);uint32_t t,pk[64];r=k7_target_create(s,w,h,4,&t);if(r)return 4;
    v_start();int n=(int)cv_fn_stage_count();
    for(int i=0;i<n;i++){char f[256];CapStr nm=cv_fn_stage_name(i);pk[i]=0;if(!*nm)continue;snprintf(f,sizeof f,"build/%s.k7",nm);FILE*q=fopen(f,"rb");if(!q){printf("no %s\n",f);return 5;}fseek(q,0,2);long m=ftell(q);rewind(q);uint8_t*b=malloc(m);if(fread(b,1,m,q)!=(size_t)m)return 6;fclose(q);r=k7_pack_create(s,b,m,&pk[i]);free(b);if(r){printf("%s refused %d\n",f,r);return 1;}}
    uint8_t*px=malloc((size_t)w*h*4);static k7_frame F;v_tick(atoi(v[4]));
    for(int i=5,no=0;i+6<c;i+=7,no++){int32_t*o=v_compose(5,0,0,60,40000,0);memset(&F,0,sizeof F);memcpy(F.view,o,96);F.ndraw=o[24];memcpy(F.draw,o+25,sizeof F.draw);F.npose=o[601];memcpy(F.pose,o+602,sizeof F.pose);for(uint32_t j=0;j<F.ndraw;j++)F.draw[j].pack=pk[F.draw[j].pack];
        for(int q=0;q<2;q++){F.view[q*3]=(int)(atof(v[i+q*3])*1000);F.view[q*3+1]=(int)(atof(v[i+q*3+1])*1000);F.view[q*3+2]=(int)(-atof(v[i+q*3+2])*1000);}F.view[6]=atoi(v[i+6]);
        F.target=t;F.time_ms=20000;uint64_t e;k7_timing m;r=k7_submit(s,&F,&e,&m);if(r){printf("submit %d\n",r);return 1;}k7_poll(s,e,60000000000ull);r=k7_read(s,t,e,px,(size_t)w*h*4);if(r)return 7;
        char f[256];snprintf(f,sizeof f,"%s/s%02d.ppm",v[1],no);FILE*q=fopen(f,"wb");fprintf(q,"P6 %d %d 255\n",w,h);for(int j=0;j<w*h;j++)fwrite(px+4*j,1,3,q);fclose(q);}
    return 0;}
