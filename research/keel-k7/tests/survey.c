/* Developer preview of the voyage: the frame Capstan composes, drawn off screen.
 * usage: survey OUTDIR W H tick [east up north east up north fov]... : free cameras along the shore   K7_TIER=1 for full quality */
#include "../web/windward_web.c"
#include "../host/k7.h"
#ifndef ALMA_CREW
#define ALMA_CREW 7
#endif
#include <EGL/egl.h>
#include <EGL/eglext.h>
int main(int c,char**v){
    if(c<4)return 2;int w=atoi(v[2]),h=atoi(v[3]);
    EGLDisplay d=eglGetDisplay(EGL_DEFAULT_DISPLAY);eglInitialize(d,0,0);eglBindAPI(EGL_OPENGL_ES_API);EGLint a[]={EGL_RENDERABLE_TYPE,EGL_OPENGL_ES3_BIT,EGL_SURFACE_TYPE,0,EGL_NONE};EGLConfig g;EGLint k;eglChooseConfig(d,a,&g,1,&k);
    EGLint ca[]={EGL_CONTEXT_MAJOR_VERSION,3,EGL_NONE};EGLContext x=eglCreateContext(d,k?g:NULL,0,ca);if(!eglMakeCurrent(d,0,0,x))return 3;
    int r=k7_dev_open(getenv("K7_TIER")?1:0,0);if(r){printf("open %d %s\n",r,k7_dev_error());return 1;}
    int s=k7_session_open(K7_R_ALL,1000ull<<20);uint32_t t,pk[96];r=k7_target_create(s,w,h,4,&t);if(r)return 4;
    v_start();int n=(int)cv_fn_stage_count();
    for(int i=0;i<n;i++){char f[256];CapStr nm=cv_fn_stage_name(i);pk[i]=0;if(!*nm)continue;snprintf(f,sizeof f,"build/%s.k7",nm);FILE*q=fopen(f,"rb");if(!q){printf("no %s\n",f);return 5;}fseek(q,0,2);long m=ftell(q);rewind(q);uint8_t*b=malloc(m);if(fread(b,1,m,q)!=(size_t)m)return 6;fclose(q);r=k7_pack_create(s,b,m,&pk[i]);free(b);if(r){printf("%s refused %d\n",f,r);return 1;}}
    uint8_t*px=malloc((size_t)w*h*4);static k7_frame F;v_tick(atoi(v[4]));
    for(int i=5,no=0;i+6<c;i+=7,no++){int32_t*o=v_compose(5,0,0,600,40000,0);memset(&F,0,sizeof F);memcpy(F.view,o,96);F.ndraw=o[24];memcpy(F.draw,o+25,sizeof F.draw);F.npose=o[601];memcpy(F.pose,o+602,sizeof F.pose);F.npress=o[7354];memcpy(F.press,o+7355,sizeof F.press);for(uint32_t j=0;j<F.ndraw;j++)F.draw[j].pack=pk[F.draw[j].pack];
        for(int q=0;q<2;q++){F.view[q*3]=(int)(atof(v[i+q*3])*1000);F.view[q*3+1]=(int)(atof(v[i+q*3+1])*1000);F.view[q*3+2]=(int)(-atof(v[i+q*3+2])*1000);}F.view[6]=atoi(v[i+6]);if(getenv("SUN"))F.view[7]=atoi(getenv("SUN"))*1000;
        /* ALMA="ahead starboard turn": Alma Doepel under sail in company, metres and degrees from the voyage's ship. */
        if(getenv("ALMA")){static uint32_t al;if(!al){FILE*q=fopen("build/alma.k7","rb");if(!q)return 5;fseek(q,0,2);long z=ftell(q);rewind(q);uint8_t*b=malloc(z);if(fread(b,1,z,q)!=(size_t)z)return 5;fclose(q);if(k7_pack_create(s,b,z,&al))return 6;free(b);}
            double A,S,R;if(sscanf(getenv("ALMA"),"%lf %lf %lf",&A,&S,&R)!=3)return 2;uint32_t j=0;while(j<F.ndraw&&F.draw[j].pack!=pk[4])j++;if(j==F.ndraw){memmove(F.draw+1,F.draw,F.ndraw*sizeof F.draw[0]);F.ndraw++;j=0;}
            k7_draw*S0=&F.draw[F.ndraw-1];double H=(S0->heading*.001-90)*3.14159265/180;k7_draw D={al,(int)(S0->x+1000*(A*sin(H)+S*cos(H))),0,(int)(S0->z-1000*(A*cos(H)-S*sin(H))),(int)(S0->heading+R*1000)%360000,4,2600,0};F.draw[j]=D;
            /* Her people: the same hands in the same attitudes as aboard Enterprize, at stations of their own. */
            static const int at[7][3]={{16150,520,180},{12800,-2650,0},{7300,2300,20},{2600,-2500,190},{-3600,1300,0},{-7600,-900,200},{-13200,500,0}};int n0=0;static int deck[7],known;if(!known){SCRATCH(for(int q=0;q<7;q++)deck[q]=(int)cv_fn_deck_y(cv_fn_hull_alma(),at[q][0])+40);known=1;}
            for(uint32_t q=0;q<F.ndraw&&n0<ALMA_CREW&&F.ndraw<K7_MAX_DRAW-1;q++){k7_draw c=F.draw[q];if(!(c.sway>>16)||(c.sway&0xFFFF)!=3||c.y<-2000)continue;
                double h=D.heading*.001*3.14159265/180,x=at[n0][0],z=at[n0][1];c.x=(int)(D.x+x*cos(h)-z*sin(h));c.z=(int)(D.z+x*sin(h)+z*cos(h));c.y=deck[n0];c.heading=(D.heading+at[n0][2]*1000)%360000;c.sway=c.sway>>16<<16;n0++;
                memmove(F.draw+1,F.draw,F.ndraw*sizeof c);F.draw[0]=c;F.ndraw++;q++;}}
        F.target=t;F.time_ms=20000;uint64_t e;k7_timing m;r=k7_submit(s,&F,&e,&m);if(r){printf("submit %d\n",r);return 1;}k7_poll(s,e,60000000000ull);r=k7_read(s,t,e,px,(size_t)w*h*4);if(r)return 7;
        char f[256];snprintf(f,sizeof f,"%s/s%02d.ppm",v[1],no);FILE*q=fopen(f,"wb");fprintf(q,"P6 %d %d 255\n",w,h);for(int j=0;j<w*h;j++)fwrite(px+4*j,1,3,q);fclose(q);}
    return 0;}
