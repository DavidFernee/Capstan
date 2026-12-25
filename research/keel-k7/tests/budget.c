/* The voyage never asks for more than the engine will draw. Composes a frame every two seconds from casting off to making fast, adds up what is in it,
 * and draws the heaviest ones at full size: none may be refused, and none drawn plainer than it should look (thrift).
 * usage: budget [light]   from research/keel-k7, with packs and build/windward.c built */
#include "../host/k7_core.c"
#define V voyage_
#define F frame_
#include "../web/windward_web.c"
#undef V
#undef F
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <string.h>
#define WORST 6
int main(int c,char**v){int light=c>1&&!strcmp(v[1],"light"),w=light?844:1920,h=light?390:1080;(void)v;
    EGLDisplay d=eglGetDisplay(EGL_DEFAULT_DISPLAY);eglInitialize(d,0,0);eglBindAPI(EGL_OPENGL_ES_API);EGLint a[]={EGL_RENDERABLE_TYPE,EGL_OPENGL_ES3_BIT,EGL_SURFACE_TYPE,0,EGL_NONE};EGLConfig g;EGLint k;eglChooseConfig(d,a,&g,1,&k);
    EGLint ca[]={EGL_CONTEXT_MAJOR_VERSION,3,EGL_NONE};if(!eglMakeCurrent(d,0,0,eglCreateContext(d,k?g:NULL,0,ca)))return 3;
    int r=k7_dev_open(light?2:1,0);if(r){printf("open %d %s\n",r,k7_dev_error());return 3;}int s=k7_session_open(K7_R_ALL,1000ull<<20);uint32_t t,pk[128]={0},tris[128]={0};if(k7_target_create(s,w,h,4,&t))return 3;
    v_start();int n=(int)cv_fn_stage_count();for(int i=0;i<n;i++){CapStr nm=cv_fn_stage_name(i);if(!*nm||(light&&(!strncmp(nm,"guest",5)||!strncmp(nm,"skirt",5))))continue;char f[256];snprintf(f,sizeof f,"build/%s%s.k7",light?"light/":"",nm);FILE*q=fopen(f,"rb");if(!q){snprintf(f,sizeof f,"build/%s.k7",nm);q=fopen(f,"rb");}if(!q){printf("no %s\n",f);return 3;}
        fseek(q,0,2);long z=ftell(q);rewind(q);uint8_t*b=malloc(z);if(fread(b,1,z,q)!=(size_t)z)return 3;fclose(q);if((r=k7_pack_create(s,b,z,&pk[i]))){printf("%s refused %d\n",f,r);return 1;}free(b);tris[i]=find(s,pk[i],K_PACK)->pk.tris;}
    /* The heaviest moments, no two within ten seconds of each other. */
    int at[WORST]={0};unsigned much[WORST]={0};for(int q=20;q<v_read(15);q+=20){v_tick(20);int32_t*o=v_compose(0,-1,0,600,40000,0);unsigned sum=0;for(int i=0;i<o[24];i++)sum+=tris[o[25+i*8]];
        int j=0;for(int i=0;i<WORST;i++)if(at[i]&&q-at[i]<100){j=i+1;break;}if(j){if(sum>much[j-1]){much[j-1]=sum;at[j-1]=q;}continue;}
        for(int i=1;i<WORST;i++)if(much[i]<much[j])j=i;if(sum>much[j]){much[j]=sum;at[j]=q;}}
    int bad=0;static k7_frame F;for(int i=0;i<WORST;i++){v_start();v_tick(at[i]);int32_t*o=v_compose(0,-1,0,600,40000,0);memset(&F,0,sizeof F);memcpy(F.view,o,96);for(int j=0;j<o[24];j++)if(pk[o[25+j*8]]){memcpy(&F.draw[F.ndraw],o+25+j*8,32);F.draw[F.ndraw++].pack=pk[o[25+j*8]];}F.npose=o[601];memcpy(F.pose,o+602,sizeof F.pose);F.target=t;F.time_ms=at[i]*100;
        uint64_t e=0;k7_timing m;r=k7_submit(s,&F,&e,&m);if(!r)k7_poll(s,e,60000000000ull);printf("tick %d: %u in all its parts, gave %d, drew %u in every pass, thrift %.2f\n",at[i],much[i],r,m.tris,thrift);if(r||thrift>1.6f)bad=1;}
    puts(bad?"FAIL":"PASS: no frame of the voyage is refused, or drawn plainer than it should look");return bad;}
