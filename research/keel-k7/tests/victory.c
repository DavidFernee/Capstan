/* The film of HMS Victory, or stills from it: each frame is composed in Capstan (capstan/victory_film.cap), drawn off screen and piped to ffmpeg.
 * usage: victory OUTDIR W H [take [from step count]]   take 99 is the frames for the gunport panel; with step, writes stills instead of a file per take. AA: samples a pixel, 4 unless said */
#define K7_ARENA (192<<20)   /* the pieces of two broadsides, and how she floods, are worked out in it */
#define main cap_trace_main
#include "victory_trace.c"
#undef main
#include "../host/k7.h"
#include <EGL/egl.h>
#include <EGL/eglext.h>
#define SEA_N 192   /* SWELL_SIDE, lib/physics/swell.cap */
#define SCRATCH(x) size_t keep=cap_used;x;cap_used=keep
static int load(int s,int i,uint32_t*h){char f[256];size_t keep=cap_used;CapStr nm=cv_fn_victory_stage_name(i);snprintf(f,sizeof f,"build/%s.k7",nm);cap_used=keep;FILE*q=fopen(f,"rb");if(!q){printf("no %s\n",f);return 5;}fseek(q,0,2);long m=ftell(q);rewind(q);uint8_t*b=malloc(m);if(fread(b,1,m,q)!=(size_t)m)return 6;fclose(q);int r=k7_pack_create(s,b,m,h);free(b);if(r){printf("%s refused %d\n",f,r);return 1;}return 0;}
int main(int c,char**v){
    if(c<4)return 2;setvbuf(stdout,0,_IOLBF,0);int w=atoi(v[2]),h=atoi(v[3]);
    EGLDisplay d=eglGetDisplay(EGL_DEFAULT_DISPLAY);eglInitialize(d,0,0);eglBindAPI(EGL_OPENGL_ES_API);EGLint a[]={EGL_RENDERABLE_TYPE,EGL_OPENGL_ES3_BIT,EGL_SURFACE_TYPE,0,EGL_NONE};EGLConfig g;EGLint k;eglChooseConfig(d,a,&g,1,&k);
    EGLint ca[]={EGL_CONTEXT_MAJOR_VERSION,3,EGL_NONE};EGLContext x=eglCreateContext(d,k?g:NULL,0,ca);if(!eglMakeCurrent(d,0,0,x))return 3;
    int r=k7_dev_open(1,0);if(r){printf("open %d %s\n",r,k7_dev_error());return 1;}
    int s=k7_session_open(K7_R_ALL,1200ull<<20);uint32_t t,pk[4096]={0},used[4096]={0},tock=0,held=0;r=k7_target_create(s,w,h,getenv("AA")?atoi(getenv("AA")):4,&t);if(r)return 4;
    cap_used=0;cap_init_globals();cv_St_Passage*P=cv_fn_passage_new();cv_St_Stage*ST=cv_fn_stage_new();void*LG=(void*)cv_fn_affair();int n=(int)cv_fn_victory_stage_count();if(n>4096)return 4;
(void)n;
    uint8_t*px=malloc((size_t)w*h*4),*rgb=malloc((size_t)w*h*3);static k7_frame F;static int32_t out[8192];int only=c>4?atoi(v[4]):-1,from=c>5?atoi(v[5]):0,step=c>6?atoi(v[6]):0,many=c>7?atoi(v[7]):1,time=0,panel=only==99;if(panel)only=-1;
    for(int i=0;i<(int)cv_fn_take_count();i++){if(only>=0&&i!=only)continue;if(panel&&i!=25)continue;int kind=(int)cv_fn_take_read(i,0),tick=(int)cv_fn_take_read(i,1),frames=panel?2*(int)cv_fn_panel_frames():(int)cv_fn_take_read(i,2);
        if(kind==0)while(time<tick){SCRATCH(cv_fn_passage_tick(P));time++;}char a_[600],b_[600];FILE*p=0;snprintf(a_,sizeof a_,"%s/part%02d.mp4",v[1],i);snprintf(b_,sizeof b_,"%s/take%02d.mp4",v[1],i);
        if(!step){char q[1400];snprintf(q,sizeof q,"ffmpeg -y -loglevel error -f rawvideo -pix_fmt rgb24 -s %dx%d -r 24 -i - -c:v libx264 -preset medium -crf 16 -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -vf scale=out_color_matrix=bt709 %s",w,h,a_);p=popen(q,"w");}
        int at=0,made=0;for(int f=0;f<frames;f++){int centi=f*100/24;while(kind==0&&centi/10>at){SCRATCH(cv_fn_passage_tick(P));time++;at++;}if(step&&(f<from||(f-from)%step||made>=many))continue;made++;
            SCRATCH(if(panel)cv_fn_panel_compose(P,ST,f);else cv_fn_reel_compose(P,LG,ST,centi%10,i,f));for(int k=0;k<7355+K7_MAX_PRESS*12;k++)out[k]=(int32_t)cv_fn_reel_read(ST,k);
            int32_t*o=out;memset(&F,0,sizeof F);memcpy(F.view,o,96);F.ndraw=o[24];memcpy(F.draw,o+25,sizeof F.draw);F.npose=o[601];memcpy(F.pose,o+602,sizeof F.pose);F.npress=o[7354];memcpy(F.press,o+7355,sizeof F.press);tock++;for(uint32_t j=0;j<F.ndraw;j++){uint32_t q=F.draw[j].pack;used[q]=tock;}
            for(uint32_t j=0;j<F.ndraw;j++){uint32_t q=F.draw[j].pack;if(!pk[q]){if(held>100){int old=-1;for(int z=0;z<n;z++)if(pk[z]&&used[z]!=tock&&(old<0||used[z]<used[old]))old=z;if(old<0)return 4;k7_release(s,pk[old]);pk[old]=0;held--;}if(load(s,(int)q,&pk[q]))return 5;held++;}F.draw[j].pack=pk[q];}
            if(!panel){static int32_t sea[SEA_N*SEA_N*2+3];size_t keep=cap_used;void*l=(void*)cv_fn_sea_new();int on=(int)cv_fn_reel_sea(LG,ST,i,f,l);if(on)for(int k=0;k<SEA_N*SEA_N*2+3;k++)sea[k]=(int32_t)cv_fn_sea_read(l,k);cap_used=keep;k7_dev_swell(on?sea:NULL,SEA_N,sea[SEA_N*SEA_N*2],sea[SEA_N*SEA_N*2+1],sea[SEA_N*SEA_N*2+2]);}F.target=t;F.time_ms=panel?600000:(kind?600000+(tick%100000)*10:tick*100)+f*1000/24;uint64_t e;k7_timing m;r=k7_submit(s,&F,&e,&m);if(r){printf("take %d frame %d: submit %d %s\n",i,f,r,k7_dev_error());return 1;}k7_poll(s,e,60000000000ull);r=k7_read(s,t,e,px,(size_t)w*h*4);if(r)return 7;
            for(int j=0;j<w*h;j++){rgb[j*3]=px[j*4];rgb[j*3+1]=px[j*4+1];rgb[j*3+2]=px[j*4+2];}
            if(p){if(fwrite(rgb,3,(size_t)w*h,p)!=(size_t)w*h)return 8;}else{char g_[700];snprintf(g_,sizeof g_,"%s/s%02d_%03d.ppm",v[1],i,f);FILE*q=fopen(g_,"wb");fprintf(q,"P6 %d %d 255\n",w,h);fwrite(rgb,3,(size_t)w*h,q);fclose(q);}
            if(f%24==0||step)printf("take %d frame %d of %d, %u draws, %u triangles, %.0f ms\n",i,f,frames,m.draws,m.tris,m.cpu_ms);}
        if(p){if(pclose(p)){printf("ffmpeg failed on take %d\n",i);return 9;}rename(a_,b_);}}
    return 0;}
