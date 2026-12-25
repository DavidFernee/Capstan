/* The film: each shot is composed in Capstan (capstan/film.cap), drawn off screen and piped to ffmpeg.
 * usage: film OUTDIR W H [shot [from step count]]   with step, writes stills instead of a file per shot. K7_PROFILE=1: time each pass */
#include "../web/windward_web.c"
#include "../host/k7.h"
#include <EGL/egl.h>
#include <EGL/eglext.h>
int main(int c,char**v){
    if(c<4)return 2;setvbuf(stdout,0,_IOLBF,0);int w=atoi(v[2]),h=atoi(v[3]);
    EGLDisplay d=eglGetDisplay(EGL_DEFAULT_DISPLAY);eglInitialize(d,0,0);eglBindAPI(EGL_OPENGL_ES_API);EGLint a[]={EGL_RENDERABLE_TYPE,EGL_OPENGL_ES3_BIT,EGL_SURFACE_TYPE,0,EGL_NONE};EGLConfig g;EGLint k;eglChooseConfig(d,a,&g,1,&k);
    EGLint ca[]={EGL_CONTEXT_MAJOR_VERSION,3,EGL_NONE};EGLContext x=eglCreateContext(d,k?g:NULL,0,ca);if(!eglMakeCurrent(d,0,0,x))return 3;
    int r=k7_dev_open(1,0);if(r){printf("open %d %s\n",r,k7_dev_error());return 1;}
    int prof=getenv("K7_PROFILE")!=0;if(prof)k7_dev_profile(1);
    int s=k7_session_open(K7_R_ALL,1000ull<<20);uint32_t t,pk[96];r=k7_target_create(s,w,h,getenv("AA")?atoi(getenv("AA")):4,&t);if(r)return 4;
    v_start();int n=(int)cv_fn_stage_count();
    for(int i=0;i<n;i++){char f[256];CapStr nm=cv_fn_stage_name(i);pk[i]=0;if(!*nm)continue;snprintf(f,sizeof f,"build/%s.k7",nm);FILE*q=fopen(f,"rb");if(!q){printf("no %s\n",f);return 5;}fseek(q,0,2);long m=ftell(q);rewind(q);uint8_t*b=malloc(m);if(fread(b,1,m,q)!=(size_t)m)return 6;fclose(q);r=k7_pack_create(s,b,m,&pk[i]);free(b);if(r){printf("%s refused %d\n",f,r);return 1;}}
    printf("set %d more %d hand %d rig %d berth %d end %d\n",v_read(11),v_read(21),v_read(12),v_read(13),v_read(14),v_read(15));
    uint8_t*px=malloc((size_t)w*h*4),*rgb=malloc((size_t)w*h*3);static k7_frame F;static int32_t out[8192];int only=c>4?atoi(v[4]):-1,from=c>5?atoi(v[5]):0,step=c>6?atoi(v[6]):0,many=c>7?atoi(v[7]):1;
    for(int i=0;i<(int)cv_fn_film_count();i++){if(only>=0&&i!=only)continue;int tick,frames;{SCRATCH(tick=(int)cv_fn_film_read(i,0));frames=(int)cv_fn_film_read(i,1);}
        if(v_read(4)>tick)v_start();v_tick(tick-v_read(4));char a[600],b[600];FILE*p=0;snprintf(a,sizeof a,"%s/part%02d.mp4",v[1],i);snprintf(b,sizeof b,"%s/shot%02d.mp4",v[1],i);
        if(!step){char q[1400];snprintf(q,sizeof q,"ffmpeg -y -loglevel error -f rawvideo -pix_fmt rgb24 -s %dx%d -r 30 -i - -c:v libx264 -preset medium -crf 15 -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -vf scale=out_color_matrix=bt709 %s",w,h,a);p=popen(q,"w");}
        int at=0,made=0;for(int f=0;f<frames;f++){int centi=f*100/30;while(centi/10>at){v_tick(1);at++;}if(step&&(f<from||(f-from)%step||made>=many))continue;made++;
            SCRATCH(cv_fn_film_compose(V,ST,centi%10,i,f));for(int k=0;k<(int)(sizeof frame/4);k++)out[k]=(int32_t)cv_fn_stage_read(ST,k);
            int32_t*o=out;memset(&F,0,sizeof F);memcpy(F.view,o,96);F.ndraw=o[24];memcpy(F.draw,o+25,sizeof F.draw);F.npose=o[601];memcpy(F.pose,o+602,sizeof F.pose);F.npress=o[7354];memcpy(F.press,o+7355,sizeof F.press);for(uint32_t j=0;j<F.ndraw;j++)F.draw[j].pack=pk[F.draw[j].pack];
            F.target=t;F.time_ms=tick*100+f*1000/30;uint64_t e;k7_timing m;r=k7_submit(s,&F,&e,&m);if(r){printf("submit %d %s\n",r,k7_dev_error());return 1;}k7_poll(s,e,60000000000ull);if(prof)printf("%2d/%-3d ms: sky %.0f sea %.0f shadow %.0f mirror %.0f depth+ao %.0f main %.0f post %.0f total %.0f | %u draws %u tris\n",i,f,m.ms[0],m.ms[1],m.ms[2],m.ms[3],m.ms[4],m.ms[5],m.ms[6],m.ms[7],m.draws,m.tris);r=k7_read(s,t,e,px,(size_t)w*h*4);if(r)return 7;
            for(int j=0;j<w*h;j++){rgb[j*3]=px[j*4];rgb[j*3+1]=px[j*4+1];rgb[j*3+2]=px[j*4+2];}
            if(p){if(fwrite(rgb,3,(size_t)w*h,p)!=(size_t)w*h)return 8;}else{char g[700];snprintf(g,sizeof g,"%s/s%02d_%03d.ppm",v[1],i,f);FILE*q=fopen(g,"wb");fprintf(q,"P6 %d %d 255\n",w,h);fwrite(rgb,3,(size_t)w*h,q);fclose(q);}
            if(f%30==0)printf("shot %d frame %d of %d\n",i,f,frames);}
        if(p){if(pclose(p)){printf("ffmpeg failed on shot %d\n",i);return 9;}rename(a,b);}}
    return 0;}
