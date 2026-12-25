/* In-process developer preview (no service): quick pack view w h out.ppm [time] */
#include "../host/k7.h"
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int main(int c,char**v){
    (void)c;FILE*f=fopen(v[1],"rb");fseek(f,0,2);long n=ftell(f);rewind(f);uint8_t*b=malloc(n);if(fread(b,1,n,f)!=(size_t)n)return 9;
    EGLDisplay d=eglGetDisplay(EGL_DEFAULT_DISPLAY);eglInitialize(d,0,0);eglBindAPI(EGL_OPENGL_ES_API);EGLint a[]={EGL_RENDERABLE_TYPE,EGL_OPENGL_ES3_BIT,EGL_SURFACE_TYPE,0,EGL_NONE};EGLConfig g;EGLint k;eglChooseConfig(d,a,&g,1,&k);
    EGLint ca[]={EGL_CONTEXT_MAJOR_VERSION,3,EGL_NONE};EGLContext x=eglCreateContext(d,k?g:NULL,0,ca);if(!eglMakeCurrent(d,0,0,x)){printf("egl %x\n",eglGetError());return 1;}
    int r=k7_dev_open(getenv("K7_TIER")?1:0,0);if(r){printf("open %d %s\n",r,k7_dev_error());return 1;}k7_dev_profile(1);
    int s=k7_session_open(K7_R_ALL,900ull<<20);uint32_t h,t;r=k7_pack_create(s,b,n,&h);if(r){printf("pack %d\n",r);return 1;}
    static k7_pack p;k7_admit(b,n,&p);int w=atoi(v[3]),hh=atoi(v[4]);r=k7_target_create(s,w,hh,4,&t);if(r){printf("target %d %s\n",r,k7_dev_error());return 1;}
    k7_frame fr;memset(&fr,0,sizeof fr);fr.target=t;fr.time_ms=c>6?atoi(v[6]):12000;memcpy(fr.view,p.view[atoi(v[2])],96);
    for(int i=7;i+1<c;i+=2)fr.view[atoi(v[i])]=atoi(v[i+1]);
    fr.ndraw=1;fr.draw[0].pack=h;fr.draw[0].sway=p.scene<2;if(getenv("K7_AT"))sscanf(getenv("K7_AT"),"%d %d %d %d %d %d",&fr.draw[0].x,&fr.draw[0].y,&fr.draw[0].z,&fr.draw[0].heading,&fr.draw[0].pitch,&fr.draw[0].roll),fr.draw[0].sway=0;
    /* K7_EXTRA="pack x y z heading sway;..." adds further instances. */
    char*x2=getenv("K7_EXTRA");while(x2&&*x2){char nm[256];k7_draw*d=&fr.draw[fr.ndraw];unsigned sw;if(sscanf(x2,"%255s %d %d %d %d %u",nm,&d->x,&d->y,&d->z,&d->heading,&sw)!=6)return 8;d->sway=sw;
        FILE*g2=fopen(nm,"rb");if(!g2)return 7;fseek(g2,0,2);long m2=ftell(g2);rewind(g2);uint8_t*b2=malloc(m2);if(fread(b2,1,m2,g2)!=(size_t)m2)return 9;r=k7_pack_create(s,b2,m2,&d->pack);free(b2);if(r){printf("extra %d\n",r);return 1;}fr.ndraw++;x2=strchr(x2,';');if(x2)x2++;}uint64_t e;k7_timing m;
    for(int i=0;i<2;i++){r=k7_submit(s,&fr,&e,&m);if(r){printf("submit %d %s\n",r,k7_dev_error());return 1;}k7_poll(s,e,60000000000ull);
        printf("draws %u tris %u | sky %.0f ocean %.0f shadow %.0f refl %.0f ao %.0f main %.0f post %.0f total %.0f ms\n",m.draws,m.tris,m.ms[0],m.ms[1],m.ms[2],m.ms[3],m.ms[4],m.ms[5],m.ms[6],m.ms[7]);}
    uint8_t*q=malloc((size_t)w*hh*4);r=k7_read(s,t,e,q,(size_t)w*hh*4);if(r){printf("read %d\n",r);return 1;}
    f=fopen(v[5],"wb");fprintf(f,"P6 %d %d 255\n",w,hh);for(int i=0;i<w*hh;i++)fwrite(q+4*i,1,3,f);fclose(f);return 0;}
