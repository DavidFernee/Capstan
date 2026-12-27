#include "k7.h"
#include "shaders_gen.h"
#include <GLES3/gl3.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#ifdef __EMSCRIPTEN__
#include <emscripten.h>
static double now_ms(void){return emscripten_get_now();}
#else
static double now_ms(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec*1e3+t.tv_nsec*1e-6;}
#endif
#define PI 3.14159265358979f
/* ---- small maths ---- */
typedef struct{float x,y,z;}v3;
static v3 V(float x,float y,float z){v3 r={x,y,z};return r;}
static v3 sub(v3 a,v3 b){return V(a.x-b.x,a.y-b.y,a.z-b.z);}
static float dot(v3 a,v3 b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static v3 cross(v3 a,v3 b){return V(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x);}
static v3 unit(v3 a){float l=sqrtf(dot(a,a));if(l<1e-9f)return V(0,1,0);return V(a.x/l,a.y/l,a.z/l);}
static void mul(float*r,const float*a,const float*b){float t[16];for(int c=0;c<4;c++)for(int i=0;i<4;i++){t[c*4+i]=0;for(int k=0;k<4;k++)t[c*4+i]+=a[k*4+i]*b[c*4+k];}memcpy(r,t,64);}
/* ---- device ---- */
enum{P_SKYBAKE,P_OCEAN,P_MESH,P_DEPTH,P_AO,P_SKY,P_WATER,P_DOWN,P_POST,P_LAY,P_FOLK,P_SMOKE,P_N};
#define OCT 256
#define NW 64
static const float CASC[4]={113.f,29.f,6.7f,1.63f};
#define SET(a,x,y,z,w) do{(a)[0]=(x);(a)[1]=(y);(a)[2]=(z);(a)[3]=(w);}while(0)
typedef struct{float vp[16],svp[16],svp2[16],eye[4],fwd[4],right[4],up[4],sun[4],suncol[4],water[4],ship[4],hull[4],cfg[4],res[4],casc[4],ship2[4],hull2[4],clip[4],land[4],swell[4];}ubo_t;
typedef struct{int used,lost,tier,phone,present,profile,sw,sh;uint32_t epoch;
    GLuint swell;float swellat[4];GLuint prog[P_N],ubo,noise,sky,skyfb,shadow,shadowfb,shadow2,shadow2fb,land,landfb,od,os,ofb[4],gvao,gvbo,gibo,evao;int gcount;
    int skyw,skyh,shadown;int32_t skykey[12];int skyvalid;
    float press[K7_MAX_PRESS*3][4];int npress;
    float app[3],farkey[19];uint32_t landkey;int landn;uint32_t farage;int32_t wavekey[2];float wave[4][NW][4];float omega[4][NW];int wavevalid;
    uint64_t base;}k7dev;
static k7dev D;static k7_stats S;static char err[1024];
enum{K_NONE,K_PACK,K_TARGET};
typedef struct{int kind,sess;uint32_t gen;uint64_t bytes,lastfence;
    k7_pack pk;GLuint vbo,ibo,vao[K7_MAX_MESH];uint32_t solid[K7_MAX_MESH];uint8_t land[K7_MAX_MESH]; /* land: has some ground or grass in it */ /* solid: how many of a mesh's indices, from the first, are of surfaces without holes or soft edges */
    uint32_t w,h,samples;GLuint msfb,mscol,msdep,hdrfb,hdr,preb,pre,aofb,ao,rfb,rcol,rdep,bfb[5],btex[5],outfb,out;int bw[5],bh[5],rw,rh;}slot_t;
static slot_t T[K7_MAX_SLOT];static uint32_t nextgen=1;
typedef struct{int used;uint32_t rights;uint64_t budget,bytes;struct{uint64_t id;GLsync sync;}fl[K7_IN_FLIGHT];uint64_t done;}sess_t;
static sess_t Q[K7_MAX_SESS];static uint64_t nextfence=1;

const char*k7_dev_error(void){return err;}
void k7_dev_profile(int on){D.profile=on;}
void k7_get_stats(k7_stats*o){*o=S;}
static int glbad(const char*w){GLenum e=glGetError();if(e==GL_NO_ERROR)return 0;snprintf(err,sizeof err,"%s: GL 0x%x",w,e);while(glGetError()!=GL_NO_ERROR&&e!=0x0507)e=0x0507;return 1;}

/* A program is made in two halves: asked for, and then collected. In between, a driver that can will compile it out of the page's way. */
static GLuint compile(GLenum k,const char*body,const char*def,int tier){
    const char*src[6]={"#version 300 es\n",def,"\n",tier==1?"":tier==2?"#define LOW\n#define SPARE\n":"#define LOW\n",SH_COMMON,body};GLuint s=glCreateShader(k);
    glShaderSource(s,6,src,NULL);glCompileShader(s);S.compiles++;return s;
}
static GLuint ask(const char*v,const char*f,const char*def,int tier){
    GLuint p=glCreateProgram(),a=compile(GL_VERTEX_SHADER,v,"",tier),b=compile(GL_FRAGMENT_SHADER,f,def,tier);glAttachShader(p,a);glAttachShader(p,b);glLinkProgram(p);glDeleteShader(a);glDeleteShader(b);return p;
}
static GLuint collect(GLuint p){
    GLint ok=0;glGetProgramiv(p,GL_LINK_STATUS,&ok);
    if(!ok){GLuint s[2];GLsizei n=0;err[0]=0;glGetAttachedShaders(p,2,&n,s);for(int i=0;i<n&&!err[0];i++){GLint c=1;glGetShaderiv(s[i],GL_COMPILE_STATUS,&c);if(!c){int k=snprintf(err,64,"shader: ");glGetShaderInfoLog(s[i],(GLsizei)(sizeof err-k),NULL,err+k);}}
        if(!err[0])glGetProgramInfoLog(p,sizeof err,NULL,err);glDeleteProgram(p);return 0;}
    GLuint i=glGetUniformBlockIndex(p,"Frame");if(i!=GL_INVALID_INDEX)glUniformBlockBinding(p,i,0);
    static const struct{const char*n;int u;}tx[]={{"uSky",0},{"uShadow",1},{"uD",2},{"uS",3},{"uRefl",4},{"uAO",5},{"uNoise",6},{"uDepth",7},{"uHDR",8},{"uT",8},{"uB0",9},{"uB1",10},{"uB2",11},{"uShadow2",12},{"uLandMap",13},{"uSwellMap",14}};
    glUseProgram(p);for(unsigned k=0;k<sizeof tx/sizeof*tx;k++){GLint l=glGetUniformLocation(p,tx[k].n);if(l>=0)glUniform1i(l,tx[k].u);}
    return p;
}
static void tex(int unit,GLenum t,GLuint n){glActiveTexture(GL_TEXTURE0+unit);glBindTexture(t,n);}
static GLuint tex2d(GLenum fmt,int w,int h,int levels,GLenum min,GLenum mag,GLenum ws,GLenum wt){
    GLuint t;glGenTextures(1,&t);tex(15,GL_TEXTURE_2D,t);glTexStorage2D(GL_TEXTURE_2D,levels,fmt,w,h);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,min);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,mag);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,ws);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,wt);return t;
}
static int fbok(const char*w){if(glCheckFramebufferStatus(GL_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE)return 1;snprintf(err,sizeof err,"incomplete framebuffer: %s",w);return 0;}
static GLuint fbtex(GLuint t,GLenum at,int layer){GLuint f;glGenFramebuffers(1,&f);glBindFramebuffer(GL_FRAMEBUFFER,f);
    if(layer<0)glFramebufferTexture2D(GL_FRAMEBUFFER,at,GL_TEXTURE_2D,t,0);else glFramebufferTextureLayer(GL_FRAMEBUFFER,at,t,0,layer);return f;}
/* Tileable noise, computed once. r: billow with cells, g: fine cells. */
static uint32_t hsh(uint32_t a){a^=a>>16;a*=0x7feb352dU;a^=a>>15;a*=0x846ca68bU;a^=a>>16;return a;}
static float lat(int x,int y,int z,int p,int s){x=((x%p)+p)%p;y=((y%p)+p)%p;z=((z%p)+p)%p;return (hsh((uint32_t)(x+y*157+z*24611+s*7919))&0xffff)/65535.f;}
static float val(float x,float y,float z,int p,int s){int i=(int)floorf(x),j=(int)floorf(y),k=(int)floorf(z);float a=x-i,b=y-j,c=z-k;a=a*a*(3-2*a);b=b*b*(3-2*b);c=c*c*(3-2*c);
    float r=0;for(int q=0;q<8;q++)r+=(q&1?a:1-a)*(q&2?b:1-b)*(q&4?c:1-c)*lat(i+(q&1),j+(q>>1&1),k+(q>>2&1),p,s);return r;}
static float cell(float x,float y,float z,int p,int s){int i=(int)floorf(x),j=(int)floorf(y),k=(int)floorf(z);float m=9;
    for(int c=-1;c<=1;c++)for(int b=-1;b<=1;b++)for(int a=-1;a<=1;a++){float u=i+a+lat(i+a,j+b,k+c,p,s)-x,v=j+b+lat(i+a,j+b,k+c,p,s+1)-y,w=k+c+lat(i+a,j+b,k+c,p,s+2)-z;float d=u*u+v*v+w*w;if(d<m)m=d;}
    return 1-fminf(sqrtf(m),1);}
static GLuint make_noise(void){
    enum{N=48};uint8_t*b=malloc(N*N*N*2);if(!b)return 0;
    for(int z=0;z<N;z++)for(int y=0;y<N;y++)for(int x=0;x<N;x++){float u=(float)x/N,v=(float)y/N,w=(float)z/N;
        float f=.55f*val(u*4,v*4,w*4,4,1)+.28f*val(u*8,v*8,w*8,8,2)+.17f*val(u*16,v*16,w*16,16,3);
        float c=.62f*cell(u*4,v*4,w*4,4,11)+.38f*cell(u*8,v*8,w*8,8,17);float g=.6f*cell(u*6,v*6,w*6,6,31)+.4f*cell(u*12,v*12,w*12,12,37);
        float r=f*.55f+c*.62f-.02f;r=(r-.25f)*1.55f;if(r<0)r=0;if(r>1)r=1;
        b[(z*N*N+y*N+x)*2]=(uint8_t)(r*255);b[(z*N*N+y*N+x)*2+1]=(uint8_t)((1-g)*255);}
    GLuint t;glGenTextures(1,&t);tex(6,GL_TEXTURE_3D,t);glTexStorage3D(GL_TEXTURE_3D,1,GL_RG8,N,N,N);
    glPixelStorei(GL_UNPACK_ALIGNMENT,1);glTexSubImage3D(GL_TEXTURE_3D,0,0,0,0,N,N,N,GL_RG,GL_UNSIGNED_BYTE,b);
    glTexParameteri(GL_TEXTURE_3D,GL_TEXTURE_MIN_FILTER,GL_LINEAR);glTexParameteri(GL_TEXTURE_3D,GL_TEXTURE_MAG_FILTER,GL_LINEAR);
    free(b);return t;
}
static GLuint asked[P_N];
/* A telephone's graphics have little room to compile in, so there the one large program is two: P_FOLK draws whatever has bones. */
static const char*const vf[P_N][2]={{SH_FULL_VERT,SH_SKYBAKE},{SH_FULL_VERT,SH_OCEAN},{SH_MESH_VERT,SH_MESH},{SH_MESH_VERT,SH_DEPTH},{SH_FULL_VERT,SH_AO},{SH_FULL_VERT,SH_SKY},{SH_WATER_VERT,SH_WATER},{SH_FULL_VERT,SH_DOWN},{SH_POST_VERT,SH_POST},{SH_MESH_VERT,SH_DEPTH},{SH_MESH_VERT,SH_MESH},{SH_SMOKE_VERT,SH_SMOKE}};
int k7_dev_ask(int tier,int i){if(i<0||i>=P_N||D.used)return K7_E_ARG;if(asked[i]||(i==P_FOLK&&tier!=2))return K7_OK;
    asked[i]=ask(vf[i][0],vf[i][1],i==P_LAY?"#define SOLID\n":i==P_FOLK?"#define FOLK\n":i==P_MESH&&tier==2?"#define THINGS\n":"",tier);return K7_OK;}
/* Whether it has been made, where the driver can say so without waiting (KHR_parallel_shader_compile); otherwise this waits for it. */
int k7_dev_asked(int i){if(i<0||i>=P_N||!asked[i])return 1;GLint done=1;glGetProgramiv(asked[i],0x91B1,&done);if(glGetError()!=GL_NO_ERROR)glGetProgramiv(asked[i],GL_LINK_STATUS,&done);else return done!=0;return 1;}
static void ask_where(int k);
int k7_dev_open(int tier,int present){
    if(D.used)return K7_E_BUSY;
    uint32_t ep=D.epoch+1;memset(&D,0,sizeof D);D.epoch=ep;S.epoch=ep;D.used=1;D.tier=tier==1;D.phone=tier==2; /* 0 plain, 1 full, 2 plain and spare: a telephone */D.present=present;err[0]=0;
    while(glGetError()!=GL_NO_ERROR&&glGetError()!=0x0507){}
    {D.used=0;for(int i=0;i<P_N;i++)k7_dev_ask(tier,i);D.used=1;}
    for(int i=0;i<P_N;i++)if(asked[i]){D.prog[i]=collect(asked[i]);asked[i]=0;if(!D.prog[i]){char e[900];snprintf(e,sizeof e,"program %d: %.880s",i,err);memcpy(err,e,sizeof e);for(int k=i+1;k<P_N;k++){if(asked[k])glDeleteProgram(asked[k]);asked[k]=0;}k7_dev_close();return K7_E_DEVICE;}}
    glGenBuffers(1,&D.ubo);glBindBuffer(GL_UNIFORM_BUFFER,D.ubo);glBufferData(GL_UNIFORM_BUFFER,sizeof(ubo_t),NULL,GL_DYNAMIC_DRAW);glBindBufferBase(GL_UNIFORM_BUFFER,0,D.ubo);
    glGenVertexArrays(1,&D.evao);D.noise=make_noise();
    D.skyw=D.tier?4096:D.phone?2048:3072;D.skyh=D.tier?1280:D.phone?640:896;D.shadown=D.tier?4096:2048;
    int lv=1;while((D.skyw>>lv)>0)lv++;
    D.sky=tex2d(GL_RGBA16F,D.skyw,D.skyh,lv,GL_LINEAR_MIPMAP_LINEAR,GL_LINEAR,GL_REPEAT,GL_CLAMP_TO_EDGE);D.skyfb=fbtex(D.sky,GL_COLOR_ATTACHMENT0,-1);int ok=fbok("sky");
    D.shadow=tex2d(GL_DEPTH_COMPONENT24,D.shadown,D.shadown,1,GL_LINEAR,GL_LINEAR,GL_CLAMP_TO_EDGE,GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_COMPARE_MODE,GL_COMPARE_REF_TO_TEXTURE);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_COMPARE_FUNC,GL_LEQUAL);
    D.shadowfb=fbtex(D.shadow,GL_DEPTH_ATTACHMENT,-1);GLenum none=GL_NONE;glDrawBuffers(1,&none);ok=ok&&fbok("shadow");
    D.shadow2=tex2d(GL_DEPTH_COMPONENT24,D.phone?16:D.shadown,D.phone?16:D.shadown,1,GL_LINEAR,GL_LINEAR,GL_CLAMP_TO_EDGE,GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_COMPARE_MODE,GL_COMPARE_REF_TO_TEXTURE);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_COMPARE_FUNC,GL_LEQUAL);
    D.shadow2fb=fbtex(D.shadow2,GL_DEPTH_ATTACHMENT,-1);glDrawBuffers(1,&none);ok=ok&&fbok("wide shadow");
    D.landn=D.phone?1024:2048;D.land=tex2d(GL_DEPTH_COMPONENT24,D.landn,D.landn,1,GL_NEAREST,GL_NEAREST,GL_CLAMP_TO_EDGE,GL_CLAMP_TO_EDGE);D.landfb=fbtex(D.land,GL_DEPTH_ATTACHMENT,-1);glDrawBuffers(1,&none);ok=ok&&fbok("map of the land");
    GLuint*oa[2]={&D.od,&D.os};
    for(int i=0;i<2;i++){glGenTextures(1,oa[i]);tex(15,GL_TEXTURE_2D_ARRAY,*oa[i]);glTexStorage3D(GL_TEXTURE_2D_ARRAY,9,GL_RGBA16F,OCT,OCT,4);
        glTexParameteri(GL_TEXTURE_2D_ARRAY,GL_TEXTURE_MIN_FILTER,GL_LINEAR_MIPMAP_LINEAR);glTexParameteri(GL_TEXTURE_2D_ARRAY,GL_TEXTURE_MAG_FILTER,GL_LINEAR);}
    glBindTexture(GL_TEXTURE_2D_ARRAY,0);
    for(int i=0;i<4;i++){D.ofb[i]=fbtex(D.od,GL_COLOR_ATTACHMENT0,i);glFramebufferTextureLayer(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT1,D.os,0,i);
        GLenum b[2]={GL_COLOR_ATTACHMENT0,GL_COLOR_ATTACHMENT1};glDrawBuffers(2,b);ok=ok&&fbok("ocean");}
    /* Water grid, fixed for the life of the device. */
    int gx=D.tier?320:D.phone?150:240,gy=D.tier?300:D.phone?130:200;float*g=malloc((size_t)(gx+1)*(gy+1)*8);uint32_t*x=malloc((size_t)gx*gy*24);
    if(!g||!x){free(g);free(x);k7_dev_close();return K7_E_DEVICE;}
    int n=0;for(int j=0;j<=gy;j++)for(int i=0;i<=gx;i++){g[n++]=2.f*i/gx-1;g[n++]=(float)j/gy;}
    n=0;for(int j=0;j<gy;j++)for(int i=0;i<gx;i++){uint32_t a=(uint32_t)(j*(gx+1)+i),b=a+1,c=a+gx+1,d=c+1;x[n++]=a;x[n++]=b;x[n++]=d;x[n++]=a;x[n++]=d;x[n++]=c;}
    glGenVertexArrays(1,&D.gvao);glBindVertexArray(D.gvao);glGenBuffers(1,&D.gvbo);glBindBuffer(GL_ARRAY_BUFFER,D.gvbo);glBufferData(GL_ARRAY_BUFFER,(gx+1)*(gy+1)*8,g,GL_STATIC_DRAW);
    glEnableVertexAttribArray(0);glVertexAttribPointer(0,2,GL_FLOAT,0,8,0);glGenBuffers(1,&D.gibo);glBindBuffer(GL_ELEMENT_ARRAY_BUFFER,D.gibo);glBufferData(GL_ELEMENT_ARRAY_BUFFER,(GLsizeiptr)n*4,x,GL_STATIC_DRAW);
    glBindVertexArray(0);D.gcount=n;free(g);free(x);
    D.base=(uint64_t)D.skyw*D.skyh*8*4/3+(uint64_t)D.shadown*D.shadown*8+2ull*OCT*OCT*8*4*4/3+48*48*48*2+(uint64_t)(gx+1)*(gy+1)*8+(uint64_t)n*4+sizeof(ubo_t);
    S.bytes=D.base;if(S.bytes>S.peak)S.peak=S.bytes;
    if(!ok||glbad("device setup")){k7_dev_close();return K7_E_DEVICE;}
    for(int i=0;i<P_N;i++)ask_where(i);
    D.lost=0;return K7_OK;
}
/* ---- resource table ---- */
static void del_target(slot_t*t){GLuint f[]={t->msfb,t->hdrfb,t->preb,t->aofb,t->rfb,t->outfb,t->bfb[0],t->bfb[1],t->bfb[2],t->bfb[3],t->bfb[4]};glDeleteFramebuffers(11,f);
    GLuint r[]={t->mscol,t->msdep,t->rdep};glDeleteRenderbuffers(3,r);GLuint x[]={t->hdr,t->pre,t->ao,t->rcol,t->out,t->btex[0],t->btex[1],t->btex[2],t->btex[3],t->btex[4]};glDeleteTextures(10,x);}
static void drop(slot_t*t,int gl){
    if(gl){if(t->kind==K_PACK){glDeleteVertexArrays(K7_MAX_MESH,t->vao);glDeleteBuffers(1,&t->vbo);glDeleteBuffers(1,&t->ibo);}else if(t->kind==K_TARGET)del_target(t);}
    if(t->kind!=K_NONE){S.bytes-=t->bytes;S.live--;if(t->sess>=0)Q[t->sess].bytes-=t->bytes;}
    memset(t,0,sizeof*t);
}
static void clear_all(int gl){for(int i=0;i<K7_MAX_SLOT;i++)if(T[i].kind)drop(&T[i],gl);
    for(int i=0;i<K7_MAX_SESS;i++)for(int k=0;k<K7_IN_FLIGHT;k++)if(Q[i].fl[k].id){if(gl)glDeleteSync(Q[i].fl[k].sync);Q[i].fl[k].id=0;Q[i].fl[k].sync=0;}}
void k7_dev_close(void){if(!D.used)return;int gl=!D.lost;clear_all(gl);
    if(gl){for(int i=0;i<P_N;i++)if(D.prog[i])glDeleteProgram(D.prog[i]);GLuint t[]={D.noise,D.sky,D.shadow,D.shadow2,D.od,D.os,D.land,D.swell};glDeleteTextures(8,t);
        GLuint f[]={D.landfb,D.skyfb,D.shadowfb,D.shadow2fb,D.ofb[0],D.ofb[1],D.ofb[2],D.ofb[3]};glDeleteFramebuffers(8,f);GLuint b[]={D.ubo,D.gvbo,D.gibo};glDeleteBuffers(3,b);GLuint v[]={D.gvao,D.evao};glDeleteVertexArrays(2,v);}
    S.bytes-=D.base;D.base=0;D.used=0;}
int k7_dev_lost(void){if(!D.used)return K7_E_ARG;if(!D.lost){D.lost=1;S.losses++;clear_all(0);}return K7_OK;}
void k7_dev_forget(void){memset(asked,0,sizeof asked);if(D.used){k7_dev_lost();S.bytes-=D.base;D.base=0;D.used=0;}}
static sess_t*sess(int s){return s>=0&&s<K7_MAX_SESS&&Q[s].used?&Q[s]:NULL;}
static int gate(int s,uint32_t right){sess_t*q=sess(s);if(!q)return K7_E_HANDLE;if((q->rights&right)!=right)return K7_E_RIGHTS;if(!D.used||D.lost)return K7_E_LOST;return K7_OK;}
int k7_session_open(uint32_t rights,uint64_t budget){if(rights&~K7_R_ALL||budget>K7_AGGREGATE)return K7_E_ARG;
    for(int i=0;i<K7_MAX_SESS;i++)if(!Q[i].used){memset(&Q[i],0,sizeof Q[i]);Q[i].used=1;Q[i].rights=rights;Q[i].budget=budget;return i;}return K7_E_BUDGET;}
int k7_has_right(int s,uint32_t r){sess_t*q=sess(s);return q&&(q->rights&r)==r;}
int k7_session_attenuate(int s,uint32_t keep){sess_t*q=sess(s);if(!q)return K7_E_HANDLE;q->rights&=keep;return K7_OK;}
void k7_session_close(int s){sess_t*q=sess(s);if(!q)return;int gl=D.used&&!D.lost;for(int i=0;i<K7_MAX_SLOT;i++)if(T[i].kind&&T[i].sess==s)drop(&T[i],gl);
    for(int k=0;k<K7_IN_FLIGHT;k++)if(q->fl[k].id&&gl)glDeleteSync(q->fl[k].sync);memset(q,0,sizeof*q);}
/* Handle = generation (25 bits) | slot (7 bits). Generations are never reused:
 * when they run out the device refuses new resources instead of wrapping. */
static slot_t*find(int s,uint32_t h,int kind){uint32_t i=h&255;if(i>=K7_MAX_SLOT||!T[i].kind||T[i].gen!=h>>8||T[i].sess!=s||T[i].kind!=kind)return NULL;return &T[i];}
static int reserve(int s,uint64_t bytes,int kind,uint32_t*h){sess_t*q=&Q[s];
    if(bytes>q->budget-q->bytes||S.bytes>K7_AGGREGATE||bytes>K7_AGGREGATE-S.bytes)return K7_E_BUDGET;
    if(nextgen>=1u<<25)return K7_E_EXHAUSTED;
    for(uint32_t i=0;i<K7_MAX_SLOT;i++)if(!T[i].kind){memset(&T[i],0,sizeof T[i]);T[i].kind=kind;T[i].sess=s;T[i].gen=nextgen++;T[i].bytes=bytes;q->bytes+=bytes;S.bytes+=bytes;if(S.bytes>S.peak)S.peak=S.bytes;S.live++;*h=T[i].gen<<8|i;return K7_OK;}
    return K7_E_BUDGET;}
/* Rope, leaves, spray, hair, braid and engraving have holes or soft edges, so their depth takes a longer shader than the rest. */
static int cuts(int mat){return mat==5||mat==13||mat==19||mat==21||mat==26||mat==27;}
int k7_pack_create(int s,const uint8_t*p,size_t n,uint32_t*h){
    int r=gate(s,K7_R_UPLOAD);if(r)return r;
    static k7_pack pk;if((r=k7_admit(p,n,&pk)))return r;
    uint64_t vb=(uint64_t)pk.nv*24,ib=0;for(uint32_t i=0;i<pk.nmesh;i++)ib+=(pk.mesh[i].ni+(pk.mesh[i].ni&1))*2ull;
    if((r=reserve(s,vb+ib,K_PACK,h)))return r;
    slot_t*t=&T[*h&255];t->pk=pk;
    glBindVertexArray(0);glGenBuffers(1,&t->vbo);glGenBuffers(1,&t->ibo);
    glBindBuffer(GL_ARRAY_BUFFER,t->vbo);glBufferData(GL_ARRAY_BUFFER,(GLsizeiptr)vb,NULL,GL_STATIC_DRAW);
    glBindBuffer(GL_ELEMENT_ARRAY_BUFFER,t->ibo);glBufferData(GL_ELEMENT_ARRAY_BUFFER,(GLsizeiptr)ib,NULL,GL_STATIC_DRAW);
    glGenVertexArrays((GLsizei)pk.nmesh,t->vao);size_t v=0,x=0;
    for(uint32_t i=0;i<pk.nmesh;i++){k7_mesh*m=&t->pk.mesh[i];size_t isz=(m->ni+(m->ni&1))*2ul;
        glBindVertexArray(0);
        glBindBuffer(GL_ELEMENT_ARRAY_BUFFER,t->ibo);
        /* Vertices go straight from the admitted mapping to the driver. Triangles are put in two groups, solid ones first. */
        glBufferSubData(GL_ARRAY_BUFFER,(GLintptr)v,m->nv*24,p+m->voff);
        static uint16_t ord[1200001];uint32_t at=0;for(int cut=0;cut<2;cut++){for(uint32_t j=0;j+2<m->ni;j+=3){uint16_t q[3];memcpy(q,p+m->ioff+j*2ul,6);
            if(cuts(p[m->voff+q[2]*24ul+23])==cut){memcpy(ord+at,q,6);at+=3;}}if(!cut)t->solid[i]=at;}
        t->land[i]=0;for(uint32_t j=0;j<m->nv&&!t->land[i]&&!m->stray;j++){int q=p[m->voff+j*24ul+23];t->land[i]=q==11||q==15;}
        ord[at]=0;glBufferSubData(GL_ELEMENT_ARRAY_BUFFER,(GLintptr)x,(GLsizeiptr)isz,ord);
        glBindVertexArray(t->vao[i]);glBindBuffer(GL_ARRAY_BUFFER,t->vbo);glBindBuffer(GL_ELEMENT_ARRAY_BUFFER,t->ibo);
        glEnableVertexAttribArray(0);glVertexAttribPointer(0,3,GL_INT,0,24,(void*)v);glEnableVertexAttribArray(1);glVertexAttribPointer(1,2,GL_SHORT,1,24,(void*)(v+12));
        glEnableVertexAttribArray(2);glVertexAttribPointer(2,2,GL_UNSIGNED_SHORT,1,24,(void*)(v+16));glEnableVertexAttribArray(3);glVertexAttribPointer(3,4,GL_UNSIGNED_BYTE,1,24,(void*)(v+20));
        m->ioff=(uint32_t)x;v+=m->nv*24ul;x+=isz;}
    glBindVertexArray(0);
    if(glbad("pack upload")){drop(t,1);*h=0;return K7_E_DEVICE;}
    S.uploads++;return K7_OK;
}
static GLuint rb(GLenum f,int w,int h,int s){GLuint r;glGenRenderbuffers(1,&r);glBindRenderbuffer(GL_RENDERBUFFER,r);if(s>1)glRenderbufferStorageMultisample(GL_RENDERBUFFER,s,f,w,h);else glRenderbufferStorage(GL_RENDERBUFFER,f,w,h);return r;}
int k7_target_create(int s,uint32_t w,uint32_t h,uint32_t samples,uint32_t*out){
    int r=gate(s,K7_R_TARGET);if(r)return r;
    if(w<16||h<16||w>K7_MAX_DIM||h>K7_MAX_DIM||w*h>K7_MAX_PIXELS||(samples!=1&&samples!=4))return K7_E_ARG;
    uint64_t px=(uint64_t)w*h,b=px*(12ull*samples+8+4+4)+px/4*(1+8+4)+px/2;
    if((r=reserve(s,b,K_TARGET,out)))return r;
    slot_t*t=&T[*out&255];t->w=w;t->h=h;t->samples=samples;int ok=1;
    glGenFramebuffers(1,&t->msfb);glBindFramebuffer(GL_FRAMEBUFFER,t->msfb);t->mscol=rb(GL_RGBA16F,(int)w,(int)h,(int)samples);glFramebufferRenderbuffer(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_RENDERBUFFER,t->mscol);
    t->msdep=rb(GL_DEPTH_COMPONENT24,(int)w,(int)h,(int)samples);glFramebufferRenderbuffer(GL_FRAMEBUFFER,GL_DEPTH_ATTACHMENT,GL_RENDERBUFFER,t->msdep);ok&=fbok("main");
    GLenum C=GL_CLAMP_TO_EDGE,L=GL_LINEAR,N=GL_NEAREST;int hw=(int)(w+1)/2,hh=(int)(h+1)/2;
    t->hdr=tex2d(GL_RGBA16F,(int)w,(int)h,1,L,L,C,C);t->hdrfb=fbtex(t->hdr,GL_COLOR_ATTACHMENT0,-1);ok&=fbok("resolve");
    t->pre=tex2d(GL_DEPTH_COMPONENT24,(int)w,(int)h,1,N,N,C,C);t->preb=fbtex(t->pre,GL_DEPTH_ATTACHMENT,-1);GLenum none=GL_NONE;glDrawBuffers(1,&none);ok&=fbok("depth");
    t->ao=tex2d(GL_R8,hw,hh,1,L,L,C,C);t->aofb=fbtex(t->ao,GL_COLOR_ATTACHMENT0,-1);ok&=fbok("ao");
    t->rw=hw;t->rh=hh;t->rcol=tex2d(GL_RGBA16F,hw,hh,1,L,L,C,C);t->rfb=fbtex(t->rcol,GL_COLOR_ATTACHMENT0,-1);t->rdep=rb(GL_DEPTH_COMPONENT24,hw,hh,1);glFramebufferRenderbuffer(GL_FRAMEBUFFER,GL_DEPTH_ATTACHMENT,GL_RENDERBUFFER,t->rdep);ok&=fbok("reflection");
    int bw=(int)w,bh=(int)h;for(int i=0;i<5;i++){bw=(bw+1)/2;bh=(bh+1)/2;t->bw[i]=bw;t->bh[i]=bh;t->btex[i]=tex2d(GL_RGBA16F,bw,bh,1,L,L,C,C);t->bfb[i]=fbtex(t->btex[i],GL_COLOR_ATTACHMENT0,-1);ok&=fbok("bloom");}
    if(!D.present){t->out=tex2d(GL_RGBA8,(int)w,(int)h,1,N,N,C,C);t->outfb=fbtex(t->out,GL_COLOR_ATTACHMENT0,-1);ok&=fbok("output");}
    if(!ok||glbad("target")){drop(t,1);*out=0;return K7_E_DEVICE;}
    return K7_OK;
}
int k7_release(int s,uint32_t h){if(!sess(s))return K7_E_HANDLE;if(!D.used||D.lost)return K7_E_LOST;slot_t*t=find(s,h,K_PACK);if(!t)t=find(s,h,K_TARGET);if(!t)return K7_E_HANDLE;
    /* GL keeps storage alive until queued work finishes, so release never waits. */
    drop(t,1);return K7_OK;}
/* ---- lighting and waves, on change only ---- */
static v3 sun_light(v3 l,float haze){ /* transmittance from sea level, same model as the shader */
    double R=6360e3,m=3e-6*(1-haze*haze)+3.2e-5*haze*haze,y=l.y;double q[3]={0,0,0};double T0=-R*y+sqrt(R*R*y*y+60e3*(2*R+60e3)),dt=T0/64;
    for(int i=0;i<64;i++){double t=(i+.5)*dt,h=sqrt(R*R+t*t+2*R*t*y)-R;q[0]+=exp(-h/8000)*dt;q[1]+=exp(-h/1200)*dt;double o=1-fabs(h-25000)/15000;q[2]+=(o>0?o:0)*dt;}
    double br[3]={5.8e-6,13.5e-6,33.1e-6},bo[3]={.65e-6,1.881e-6,.085e-6};float c[3];for(int i=0;i<3;i++)c[i]=(float)(22*exp(-(br[i]*q[0]+m*1.1*q[1]+bo[i]*q[2])));return V(c[0],c[1],c[2]);
}
static uint32_t rs;static float rnd(void){rs=rs*1664525u+1013904223u;return (rs>>8)/16777216.f;}
static void make_waves(float U,float az){
    rs=20261223u;const float g=9.81f,Fe=U<3.2f?1400.f:20000.f; /* light airs: sheltered water, short fetch */float wp=22*powf(g*g/(U*Fe),1/3.f),al=.076f*powf(U*U/(Fe*g),.22f);
    static const float kl[5]={.10f,.80f,4.2f,20.f,95.f};
    for(int c=0;c<4;c++){float r=powf(kl[c+1]/kl[c],1.f/NW);
        for(int i=0;i<NW;i++){float k0=kl[c]*powf(r,(float)i),k=k0*powf(r,rnd()),dk=k0*(r-1);
            float th;for(;;){th=(rnd()-.5f)*PI*1.15f;float e=c<2?4.f:1.6f;if(rnd()<powf(cosf(th)>0?cosf(th):0,e)+.03f*(c>1))break;}
            th+=az;float f=CASC[c]/(2*PI);float n=roundf(k*cosf(th)*f),m=roundf(k*sinf(th)*f);if(n==0&&m==0)n=1;
            float kk=sqrtf(n*n+m*m)/f,w=sqrtf(g*kk+7.3e-5f*kk*kk*kk),dw=.5f*g/w*dk;
            float s=al*g*g*powf(w,-5)*expf(-1.25f*powf(wp/w,4))*powf(3.3f,expf(-powf((w-wp)/(.08f*wp),2)/2));
            if(w>3*wp){/* equilibrium range w^-4 beyond the peak */float w1=3*wp;s=al*g*g*powf(w1,-5)*expf(-1.25f*powf(wp/w1,4))*powf(w/w1,-4.35f);}
            D.wave[c][i][0]=n;D.wave[c][i][1]=m;D.wave[c][i][2]=sqrtf(2*s*dw);D.wave[c][i][3]=rnd()*2*PI;D.omega[c][i]=w;}}
}
static GLint U(GLuint p,const char*n){return glGetUniformLocation(p,n);}
static void tri3(void){glBindVertexArray(D.evao);glDrawArrays(GL_TRIANGLES,0,3);}
static int visible(const float*vp,const float*m,const k7_mesh*b){int o[5]={0,0,0,0,0};
    for(int i=0;i<8;i++){float p[4]={(i&1?b->hi[0]:b->lo[0])*.001f,(i&2?b->hi[1]:b->lo[1])*.001f,(i&4?b->hi[2]:b->lo[2])*.001f,1},q[4],c[4];
        for(int r=0;r<4;r++)q[r]=m[r]*p[0]+m[4+r]*p[1]+m[8+r]*p[2]+m[12+r];for(int r=0;r<4;r++)c[r]=vp[r]*q[0]+vp[4+r]*q[1]+vp[8+r]*q[2]+vp[12+r];
        float w=c[3]*1.02f+1;o[0]+=c[0]>w;o[1]+=c[0]<-w;o[2]+=c[1]>w;o[3]+=c[1]<-w;o[4]+=c[3]<-1;}
    for(int i=0;i<5;i++)if(o[i]==8)return 0;return 1;}
typedef struct{slot_t*p;float m[16];uint32_t sway;const float*bone,*pull;float drop[4],gaff[3],way;int aboard;}inst; /* way: -1 seen in a glass, 1 its flags go with the wind */
/* ---- living things: numbers from Capstan, in the shape the shader wants ---- */
static void bend(const k7_pose*p,float*out,float*pull){for(int i=0;i<K7_BONES+K7_HANDS;i++)for(int c=0;c<4;c++){for(int r=0;r<3;r++)out[i*16+c*4+r]=(i<K7_BONES?p->bone[i]:p->hand[i-K7_BONES])[r][c]*(c<3?1.f/16384.f:.001f);out[i*16+c*4+3]=c==3;}for(int i=0;i<K7_MUSCLES;i++)pull[i]=p->muscle[i]*(.001f/1024.f);for(int i=0;i<K7_FACE;i++)pull[K7_MUSCLES+i]=p->face[i]*(1.f/1024.f);for(int i=0;i<K7_HANDS;i++)pull[K7_MUSCLES+K7_FACE+i]=p->closed[i]*(1.f/1024.f);}
enum{ALL,SOLID,CUT};
/* The first picture can be drawn a part at a time, so that a small device is never handed all of it at once: upto says where to stop. */
static int upto=99,skyat=0;
int k7_dev_swell(const int32_t*m,int n,int32_t x,int32_t z,int32_t half){
    D.swellat[2]=0;if(!m)return K7_OK;if(!D.used||D.lost)return K7_E_DEVICE;if(n<2||n>512||half<=0||half>1000000)return K7_E_ARG;
    float*b=malloc((size_t)n*(size_t)n*2*sizeof*b);if(!b)return K7_E_BUDGET;for(int i=0;i<n*n;i++){float h=m[i*2]*.001f,w=m[i*2+1]/255.f;b[i*2]=h<-20?-20:h>20?20:h;b[i*2+1]=w<0?0:w>1?1:w;}
    if(!D.swell){glGenTextures(1,&D.swell);}glActiveTexture(GL_TEXTURE0+14);glBindTexture(GL_TEXTURE_2D,D.swell);glPixelStorei(GL_UNPACK_ALIGNMENT,4);glTexImage2D(GL_TEXTURE_2D,0,GL_RG16F,n,n,0,GL_RG,GL_FLOAT,b);free(b);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_LINEAR);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);
    SET(D.swellat,x*.001f,z*.001f,half*.001f,1.f/n);return K7_OK;}
void k7_dev_upto(int k){upto=k<0?99:k;}
int k7_dev_sky(void){return D.used&&D.skyvalid;}
static int only=0; /* 0 all, 1 what has no bones, 2 what has */
/* What a pass can show: from an eye, so many pixels to the radian; from the sun, so many to the metre wherever a thing is. A mesh is drawn as
 * plainly as strays from the truth by less than fine of a pixel (or, for a shadow, by less than shows from where the eye is: eyepx), and one smaller across than tiny of a pixel is not drawn. */
typedef struct{int fromeye;v3 eye;float px,fine,tiny,eyepx;}sight;
static float thrift=1; /* how many times plainer than that this frame has to be drawn, to keep within the work allowed; 1 nearly always */
static int pick(const k7_pack*k,uint32_t*at,const inst*in,const sight*w){
    uint32_t j=*at,last=j;while(last+1<k->nmesh&&k->mesh[last+1].stray)last++;*at=last;int plain=in->sway==5||in->sway>=K7_SPAN||in->drop[0]!=0; /* a line is stretched, and a sail half up is folded */
    if(plain&&!in->bone)return (int)j;
    const k7_mesh*b=&k->mesh[j];const float*m=in->m;float u=in->bone?1.f/40000:.001f,c[3],r=0;
    if(in->bone){c[0]=0;c[1]=1;c[2]=0;r=1.5f;} /* somebody in any posture */
    else for(int a=0;a<3;a++){float lo=b->lo[a]*u,hi=b->hi[a]*u;c[a]=(lo+hi)*.5f;r+=(hi-lo)*(hi-lo)*.25f;}
    if(!in->bone)r=sqrtf(r);
    float px=w->px,also=0;v3 p=V(m[0]*c[0]+m[4]*c[1]+m[8]*c[2]+m[12]-w->eye.x,m[1]*c[0]+m[5]*c[1]+m[9]*c[2]+m[13]-w->eye.y,m[2]*c[0]+m[6]*c[1]+m[10]*c[2]+m[14]-w->eye.z);float d=sqrtf(dot(p,p));if(w->fromeye){if(2*r*px<w->tiny*d)return -1;px/=fmaxf(d-r,.05f);}
    else{if(2*r*px<w->tiny)return -1;also=w->eyepx/fmaxf(d-r,.05f);}
    int best=(int)j;for(uint32_t q=j+1;q<=last;q++)if(k->mesh[q].stray*u*px<w->fine*thrift||(also>0&&k->mesh[q].stray*u*also<.7f*thrift))best=(int)q;return best;
}
/* What a frame costs: the triangles of the plainest version of each piece that will do from the eye, seen or not. No pass draws a richer one. */
static uint64_t charge(const inst*in,uint32_t n,const sight*w){uint64_t sum=0;for(uint32_t i=0;i<n;i++){const k7_pack*k=&in[i].p->pk;for(uint32_t j=0;j<k->nmesh;j++){int g=pick(k,&j,&in[i],w);sum+=k->mesh[g].ni/3;}}return sum;}
/* Somebody out of the picture is out of it whatever they are doing. */
static int about(const float*vp,const float*m){k7_mesh b={0};for(int a=0;a<3;a++){b.lo[a]=a==1?-600:-1500;b.hi[a]=a==1?2600:1500;}return visible(vp,m,&b);}
enum{L_PASS,L_MODEL,L_LUFF,L_SPAN,L_SKIN,L_BONE,L_PULL,L_FACE,L_DROP,L_GAFF,L_APP,L_PRESS,L_PRESSED,L_WAY,L_N};
static GLint where_[P_N][L_N]; /* asked once: in a browser each question may wait for an answer */
static void ask_where(int k){static const char*const n[L_N]={"uPass","uModel","uLuff","uSpan","uSkin","uBone","uPull","uFace","uDrop","uGaff","uApp","uPress","uPressed","uWay"};for(int i=0;i<L_N;i++)where_[k][i]=D.prog[k]?U(D.prog[k],n[i]):-1;}
static void draw_all(int which,int part,inst*in,uint32_t n,int pass,const float*vp,const sight*w,k7_timing*t){
    const GLint*l=where_[which];glUseProgram(D.prog[which]);glUniform1i(l[L_PASS],pass);glUniform3fv(l[L_APP],1,D.app);if(D.npress)glUniform4fv(l[L_PRESS],D.npress*3,D.press[0]);
    for(uint32_t i=0;i<n;i++){if(in[i].sway==7||(only&&(in[i].bone!=NULL)!=(only==2)))continue;int sp=in[i].sway>=K7_SPAN,set=0;k7_pack*k=&in[i].p->pk;
        if(in[i].bone&&!about(vp,in[i].m)){t->culled+=k->nmesh;continue;}
        for(uint32_t j=0;j<k->nmesh;j++){int g=pick(k,&j,&in[i],w);if(g<0){t->culled++;continue;}uint32_t so=in[i].bone&&in[i].pull[0]>0?0:in[i].p->solid[g] /* what a jacket covers is left out, corner by corner */,from=part==CUT?so:0,many=(part==SOLID?so:k->mesh[g].ni)-from;if(!many)continue;
            if(!sp&&!in[i].bone&&!(in[i].way>0&&k->mesh[g].lo[1]>9000)&&!visible(vp,in[i].m,&k->mesh[g])){t->culled++;continue;}
            if(!set){set=1;glUniformMatrix4fv(l[L_MODEL],1,0,in[i].m);glUniform4fv(l[L_DROP],1,in[i].drop);glUniform3fv(l[L_GAFF],1,in[i].gaff);glUniform1i(l[L_SKIN],in[i].bone!=NULL);if(in[i].bone){glUniformMatrix4fv(l[L_BONE],K7_BONES+K7_HANDS,0,in[i].bone);glUniform1fv(l[L_PULL],K7_MUSCLES,in[i].pull);glUniform1fv(l[L_FACE],K7_FACE+K7_HANDS,in[i].pull+K7_MUSCLES);}
                glUniform1i(l[L_PRESSED],in[i].aboard?D.npress:0);glUniform1f(l[L_WAY],in[i].way);glUniform1f(l[L_LUFF],in[i].sway==2?1.f:0.f);glUniform1f(l[L_SPAN],sp?(in[i].sway-K7_SPAN)*.001f:-1.f);}
            glBindVertexArray(in[i].p->vao[g]);glDrawElements(GL_TRIANGLES,(GLsizei)many,GL_UNSIGNED_SHORT,(void*)((uintptr_t)k->mesh[g].ioff+from*2ul));t->draws++;t->tris+=many/3;}}
}
/* Smoke and spouts, over everything and behind whatever stands before them: soft squares turned to the eye, each a ball of drifting density. */
static void draw_smoke(const k7_frame*f,inst*in,k7_timing*t){
    GLuint p=D.prog[P_SMOKE];int any=0;for(uint32_t i=0;i<f->ndraw;i++)if(in[i].sway==7){k7_pack*k=&in[i].p->pk;
        if(!any){any=1;glUseProgram(p);glEnable(GL_BLEND);glBlendFunc(GL_ONE,GL_ONE_MINUS_SRC_ALPHA);glDepthMask(0);glDisable(GL_DEPTH_TEST);tex(6,GL_TEXTURE_3D,D.noise);}
        glUniformMatrix4fv(U(p,"uModel"),1,0,in[i].m);glUniform1f(U(p,"uAge"),f->draw[i].pitch*.01f);
        for(uint32_t j=0;j<k->nmesh;j++){if(k->mesh[j].stray)continue;glBindVertexArray(in[i].p->vao[j]);glDrawElements(GL_TRIANGLES,(GLsizei)k->mesh[j].ni,GL_UNSIGNED_SHORT,(void*)(uintptr_t)k->mesh[j].ioff);t->draws++;t->tris+=k->mesh[j].ni/3;}}
    if(any){glDisable(GL_BLEND);glDepthMask(1);glEnable(GL_DEPTH_TEST);}
}
/* The map of the land about the eye, three metres to the texel, from straight above. Drawn again only when the eye has gone some way or the packs have changed. */
#define LAND_R 3072.f
static uint32_t land_key(const inst*in,uint32_t n,const float*c){uint32_t h=2166136261u;int32_t q[2]={(int32_t)c[0],(int32_t)c[1]};h=(h^(uint32_t)q[0])*16777619u;h=(h^(uint32_t)q[1])*16777619u;
    for(uint32_t i=0;i<n;i++){int any=0;if(in[i].sway||in[i].bone)continue;for(uint32_t j=0;j<in[i].p->pk.nmesh&&!any;j++)any=in[i].p->land[j];if(any){h=(h^in[i].p->vbo)*16777619u;for(int k=0;k<16;k++){uint32_t b;memcpy(&b,&in[i].m[k],4);h=(h^b)*16777619u;}}}return h|1u;}
static void draw_land(const inst*in,uint32_t n,k7_timing*t){static const float none[4]={0};
    const GLint*l=where_[P_LAY];glUseProgram(D.prog[P_LAY]);glUniform1i(l[L_PASS],5);glUniform1i(l[L_SKIN],0);glUniform1i(l[L_PRESSED],0);glUniform1f(l[L_WAY],0);glUniform1f(l[L_LUFF],0);glUniform1f(l[L_SPAN],-1);glUniform4fv(l[L_DROP],1,none);glUniform3fv(l[L_GAFF],1,none);
    for(uint32_t i=0;i<n;i++){if(in[i].sway||in[i].bone)continue;const k7_pack*k=&in[i].p->pk;glUniformMatrix4fv(l[L_MODEL],1,0,in[i].m);
        for(uint32_t j=0;j<k->nmesh;j++)if(in[i].p->land[j]&&in[i].p->solid[j]){glBindVertexArray(in[i].p->vao[j]);glDrawElements(GL_TRIANGLES,(GLsizei)in[i].p->solid[j],GL_UNSIGNED_SHORT,(void*)(uintptr_t)k->mesh[j].ioff);t->draws++;t->tris+=in[i].p->solid[j]/3;}}}
static void mark(k7_timing*t,int i,double*at){if(D.profile)glFinish();double n=now_ms();t->ms[i]=n-*at;*at=n;}
/* What the sea does to a rope that is partly aboard. Capstan works a rope out as if the ship lay still; the ship then rolls, and what is within her sides goes with
 * her, while what is over her side by ABOARD_OUT or more stays with the shore. S: her matrix; still: the same with nothing but where she is and how she heads. */
#define ABOARD_IN 2.75f
#define ABOARD_OUT 3.10f
static v3 carried(const float*S,const float*still,v3 p){
    float d[3]={p.x-still[12],p.y-still[13],p.z-still[14]},a[3];for(int k=0;k<3;k++)a[k]=still[k*4]*d[0]+still[k*4+1]*d[1]+still[k*4+2]*d[2];
    float w=1-(fabsf(a[2])-ABOARD_IN)/(ABOARD_OUT-ABOARD_IN);w=w<0||fabsf(a[0])>14?0:w>1?1:w;
    return V(p.x+w*(S[0]*a[0]+S[4]*a[1]+S[8]*a[2]+S[12]-p.x),p.y+w*(S[1]*a[0]+S[5]*a[1]+S[9]*a[2]+S[13]-p.y),p.z+w*(S[2]*a[0]+S[6]*a[1]+S[10]*a[2]+S[14]-p.z));}
int k7_submit(int s,const k7_frame*f,uint64_t*fence,k7_timing*tm){
    double start=now_ms(),at=start;static k7_timing dummy;if(!tm)tm=&dummy;memset(tm,0,sizeof*tm);
    int r=gate(s,K7_R_SUBMIT);if(r)return r;if(!k7_frame_ok(f))return K7_E_ARG;
    slot_t*t=find(s,f->target,K_TARGET);if(!t)return K7_E_HANDLE;
    /* Every handle and the whole work charge are settled before the first GL call. */
    inst in[K7_MAX_DRAW];const int32_t*v=f->view;float time=f->time_ms*.001f;
    D.npress=(int)f->npress;for(int i=0;i<D.npress;i++)for(int k=0;k<12;k++)D.press[i*3+k/4][k%4]=k==11?(float)f->press[i][k]:f->press[i][k]*(k>=4&&k<7?1.f/16384.f:.001f);
    float calm=v[11]<560?v[11]/560.f:1.f+fminf((v[11]-560)/900.f,1.3f); /* she works more in a sea; and no more than a ship of her length does in a bay */static float bones[K7_MAX_POSE][(K7_BONES+K7_HANDS)*16],pulls[K7_MAX_POSE][K7_MUSCLES+K7_FACE+K7_HANDS];for(uint32_t i=0;i<f->npose;i++)bend(&f->pose[i],bones[i],pulls[i]);float still[16]={1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1};
    for(uint32_t i=f->ndraw;i-->0;){const k7_draw*d=&f->draw[i];if(!(in[i].p=find(s,d->pack,K_PACK)))return K7_E_HANDLE;uint32_t kind=d->sway&0xFFFFu,po=d->sway>>16;in[i].sway=kind;in[i].aboard=kind==3&&!d->x&&!d->y&&!d->z&&!d->heading;in[i].bone=NULL;in[i].way=0;if(kind==1&&po)in[i].way=1;if(kind==1||kind==5)po=0;memset(in[i].drop,0,sizeof in[i].drop);memset(in[i].gaff,0,sizeof in[i].gaff);if(po){in[i].bone=bones[po-1];in[i].pull=pulls[po-1];}
        if(kind==5){if(i==f->ndraw-1)return K7_E_ARG;{float g=d->y*.001f*PI/180,u=d->x*.001f,cg=cosf(g),sg=sinf(g);float rk=d->z?d->heading*.001f:0; /* about a mast, which rakes */ float t[16]={cg,0,sg,0, rk-rk*cg,1,-rk*sg,0, -sg,0,cg,0, u-u*cg,0,-u*sg,1};if(d->sway>>16){float k=(1025-(float)(d->sway>>16))/1024;if(k<0)in[i].way=-1;if(fabsf(k)<.06f)k=k<0?-.06f:.06f;for(int c=2;c<16;c+=4)t[c]*=k;}mul(in[i].m,in[f->ndraw-1].m,t);}in[i].drop[0]=d->pitch*.001f;if(d->z){in[i].gaff[0]=(d->z&1023)*.001f;in[i].gaff[1]=(d->z>>10)*.001f;in[i].gaff[2]=d->x*.001f;}in[i].drop[1]=(d->roll/200)*.1f;in[i].drop[2]=(d->roll%200)*.1f;in[i].drop[3]=d->heading*.001f;in[i].sway=1;continue;}
        if(kind==6){if(i==f->ndraw-1)return K7_E_ARG;in[i].sway=K7_SPAN;}
        if(kind==6||kind>=K7_SPAN){ /* basis: x along the line at its full length, y and z square to it */
            const float*S0=in[f->ndraw-1].m,*Sa=kind==6?S0:still;float a[3]={d->heading*.001f,d->pitch*.001f,d->roll*.001f};v3 A=V(Sa[0]*a[0]+Sa[4]*a[1]+Sa[8]*a[2]+Sa[12],Sa[1]*a[0]+Sa[5]*a[1]+Sa[9]*a[2]+Sa[13],Sa[2]*a[0]+Sa[6]*a[1]+Sa[10]*a[2]+Sa[14]);if(kind!=6)A=carried(S0,still,A);
            if(i==f->ndraw-1)return K7_E_ARG;v3 E_=V(d->x*.001f,d->y*.001f,d->z*.001f);if(kind==6)E_=V(S0[0]*E_.x+S0[4]*E_.y+S0[8]*E_.z+S0[12],S0[1]*E_.x+S0[5]*E_.y+S0[9]*E_.z+S0[13],S0[2]*E_.x+S0[6]*E_.y+S0[10]*E_.z+S0[14]);else E_=carried(S0,still,E_);v3 X=sub(E_,A);if(dot(X,X)<1e-4f)X=V(.01f,0,0);v3 Z=cross(X,V(0,1,0));if(dot(Z,Z)<1e-8f)Z=V(0,0,1);Z=unit(Z);v3 Y=unit(cross(Z,X));
            float q[16]={X.x,X.y,X.z,0,Y.x,Y.y,Y.z,0,Z.x,Z.y,Z.z,0,A.x,A.y,A.z,1};memcpy(in[i].m,q,64);continue;}
        float y=d->heading*.001f*PI/180,h=d->roll*.001f*PI/180,pi=kind==4||kind==7?0:d->pitch*.001f*PI/180,lift=0;
        if(kind==1||kind==2){h+=v[18]*.001f*PI/180+calm*(.030f*sinf(time*.92f)+.010f*sinf(time*1.63f+1));pi+=calm*.012f*sinf(time*1.13f+.6f);lift=calm*.09f*sinf(time*1.05f);}
        float cy=cosf(y),sy=sinf(y),cr=cosf(h),sr=sinf(h),cp=cosf(pi),sp=sinf(pi);
        /* yaw * pitch(about z) * roll(about x) */
        float a[16]={cy,0,sy,0, 0,1,0,0, -sy,0,cy,0, d->x*.001f,d->y*.001f+lift,d->z*.001f,1},b[16]={cp,sp,0,0, -sp,cp,0,0, 0,0,1,0, 0,0,0,1},c[16]={1,0,0,0, 0,cr,sr,0, 0,-sr,cr,0, 0,0,0,1};
        mul(in[i].m,a,b);mul(in[i].m,in[i].m,c);if(i==f->ndraw-1){memcpy(still,a,64);still[13]-=lift;}
        if(kind==8){in[i].sway=0;float*o=bones[po-1];for(int k=0;k<K7_ROPE;k++,o+=16){float y=k*K7_ROPE_LINK;v3 p=V(o[4]*y+o[12]+d->x*.001f,o[5]*y+o[13]+d->y*.001f,o[6]*y+o[14]+d->z*.001f),q=carried(in[f->ndraw-1].m,still,p);o[12]+=q.x-p.x;o[13]+=q.y-p.y;o[14]+=q.z-p.z;}}
        if(kind==3){if(i==f->ndraw-1)return K7_E_ARG;mul(in[i].m,in[f->ndraw-1].m,in[i].m);}}
    /* The wind the crew feels: the true wind, less the way of the ship they stand on. */
    {float wz=v[12]*.001f*PI/180,wu=v[11]*.01f,way=v[17]*.01f;const float*S0=f->ndraw?in[f->ndraw-1].m:NULL;D.app[0]=wu*cosf(wz)+(S0?S0[0]*way:0);D.app[1]=0;D.app[2]=wu*sinf(wz)+(S0?S0[2]*way:0);}
    /* Too much to draw is drawn plainer, and refused only if its plainest is still too much. */
    {sight w={1,V(v[0]*.001f,v[1]*.001f,v[2]*.001f),t->h/(2*tanf(v[6]*.0005f)),.7f,0,0};thrift=1;while(charge(in,f->ndraw,&w)>K7_FRAME_TRIS){thrift*=1.5f;if(thrift>4000)return K7_E_BUDGET;}}
    sess_t*q=&Q[s];int fl=-1;for(int k=0;k<K7_IN_FLIGHT;k++){if(q->fl[k].id){GLenum e=glClientWaitSync(q->fl[k].sync,0,0);if(e==GL_ALREADY_SIGNALED||e==GL_CONDITION_SATISFIED){if(q->fl[k].id>q->done)q->done=q->fl[k].id;glDeleteSync(q->fl[k].sync);q->fl[k].id=0;}}if(!q->fl[k].id)fl=k;}
    if(fl<0)return K7_E_BUSY;
    /* ---- frame constants ---- */
    ubo_t u;memset(&u,0,sizeof u);v3 eye=V(v[0]*.001f,v[1]*.001f,v[2]*.001f),to=V(v[3]*.001f,v[4]*.001f,v[5]*.001f);
    v3 F=unit(sub(to,eye)),R=unit(cross(F,V(0,1,0))),Up=cross(R,F);float th=tanf(v[6]*.0005f),as=(float)t->w/t->h,zf=90000;
    /* Depth is only as fine as the nearest thing drawn allows. Whoever looks from well off the ship needs nothing drawn at arm's length, and
     * the walls and windows of a town a mile away then keep their order; from her deck a rope may pass close by. */
    float zn=.3f;if(f->ndraw){v3 o=sub(V(f->draw[f->ndraw-1].x*.001f,2,f->draw[f->ndraw-1].z*.001f),eye);zn=fminf(fmaxf((sqrtf(dot(o,o))-12)*.08f,.3f),2.5f);}
    u.clip[0]=zn;u.clip[1]=zf;SET(u.land,floorf(eye.x/256+.5f)*256,floorf(eye.z/256+.5f)*256,LAND_R,1.f/D.landn);
    float vw[16]={R.x,Up.x,-F.x,0,R.y,Up.y,-F.y,0,R.z,Up.z,-F.z,0,-dot(R,eye),-dot(Up,eye),dot(F,eye),1};
    float pj[16]={1/(th*as),0,0,0,0,1/th,0,0,0,0,-(zf+zn)/(zf-zn),-1,0,0,-2*zf*zn/(zf-zn),0};mul(u.vp,pj,vw);
    float az=v[7]*.001f*PI/180,el=v[8]*.001f*PI/180;v3 L=V(cosf(az)*cosf(el),sinf(el),sinf(az)*cosf(el));
    float rad=v[21]*.001f;v3 ctr=v[19]?V(f->ndraw?f->draw[f->ndraw-1].x*.001f:0,rad*.42f,f->ndraw?f->draw[f->ndraw-1].z*.001f:0):V((eye.x+to.x)*.5f,to.y*.5f,(eye.z+to.z)*.5f);
    v3 SR=unit(cross(L,V(0,1,0))),SU=cross(SR,L);float tx=2*rad/D.shadown;float cx=floorf(dot(SR,ctr)/tx)*tx,cy=floorf(dot(SU,ctr)/tx)*tx,cz=dot(L,ctr);
    float sv[16]={SR.x/rad,SU.x/rad,-L.x/(3*rad),0,SR.y/rad,SU.y/rad,-L.y/(3*rad),0,SR.z/rad,SU.z/rad,-L.z/(3*rad),0,-cx/rad,-cy/rad,cz/(3*rad),1};memcpy(u.svp,sv,64);
    /* The wide map covers the neighbourhood of the view: buildings, bridges, wharves. */
    {float r2=fmaxf(rad*2,460.f);v3 fl=V(F.x,0,F.z);float ll=sqrtf(dot(fl,fl));if(ll>1e-4f)fl=V(fl.x/ll,0,fl.z/ll);v3 c2=V(eye.x+fl.x*r2*.72f,0,eye.z+fl.z*r2*.72f);float t2=2*r2/D.shadown*8;
        float x2=floorf(dot(SR,c2)/t2)*t2,y2=floorf(dot(SU,c2)/t2)*t2,z2=dot(L,c2);
        float s2[16]={SR.x/r2,SU.x/r2,-L.x/(4*r2),0,SR.y/r2,SU.y/r2,-L.y/(4*r2),0,SR.z/r2,SU.z/r2,-L.z/(4*r2),0,-x2/r2,-y2/r2,z2/(4*r2),1};memcpy(u.svp2,s2,64);u.sun[3]=2*r2/D.shadown;}
    float cl=v[9]*.001f,hz=v[10]*.001f,st=v[23]*.001f,wind=fmaxf(v[11]*.01f,.5f),waz=v[12]*.001f*PI/180;v3 sc=sun_light(L,hz);float ov=fminf(1,fmaxf(0,(st-.45f)/.5f));ov=ov*ov*(3-2*ov);float dim=(1-.45f*st)*(1-.985f*ov); /* no sun comes through a solid overcast */
    SET(u.eye,eye.x,eye.y,eye.z,time);SET(u.fwd,F.x,F.y,F.z,th);SET(u.right,R.x,R.y,R.z,as);SET(u.up,Up.x,Up.y,Up.z,tx);SET(u.sun,L.x,L.y,L.z,u.sun[3]);
    SET(u.suncol,sc.x*dim,sc.y*dim,sc.z*dim,v[13]*.001f*.52f);SET(u.water,v[14]*.001f,v[15]*.001f,v[16]*.001f,wind);
    float hd=f->ndraw?f->draw[f->ndraw-1].heading*.001f*PI/180:0;float aft=((v[22]&16383)>>1)*.001f; /* how far the middle of her hull is abaft the point she is placed by */
    SET(u.ship,f->ndraw?f->draw[f->ndraw-1].x*.001f+aft*cosf(hd):0,f->ndraw?f->draw[f->ndraw-1].z*.001f+aft*sinf(hd):0,cosf(hd),sinf(hd));
    /* The other vessel under way (kind 4) that looms largest from here has a wake too: her size from her pack, her speed from pitch. */
    {float best=0;for(uint32_t i=0;i<f->ndraw;i++)if((f->draw[i].sway&0xFFFFu)==4){const k7_draw*d=&f->draw[i];const k7_pack*k=&in[i].p->pk;float hl=0,hb=0;for(uint32_t j=0;j<k->nmesh;j++){float a=(k->mesh[j].hi[0]-k->mesh[j].lo[0])*.0005f,b=(k->mesh[j].hi[2]-k->mesh[j].lo[2])*.0005f;if(a>hl)hl=a;if(b>hb)hb=b;}
        float ex=v[0]-(float)d->x,ez=v[2]-(float)d->z,near=sqrtf(hl)/(1+sqrtf(ex*ex+ez*ez)*.001f);if(near>best){best=near;float y=d->heading*.001f*PI/180;SET(u.ship2,d->x*.001f,d->z*.001f,cosf(y),sinf(y));SET(u.hull2,hl,hb,d->pitch*.001f,0);}}}
    u.hull2[3]=(float)(v[22]>>14); /* rain, mm an hour */
    SET(u.hull,v[19]*.0005f,v[20]*.0005f,v[17]*.01f,st);SET(u.cfg,cl,hz,(float)(v[22]&1),waz);SET(u.res,(float)t->w,(float)t->h,1.f/t->w,1.f/t->h);SET(u.casc,CASC[0],CASC[1],CASC[2],CASC[3]);memcpy(u.swell,D.swellat,sizeof u.swell);if(D.swellat[2]>0)tex(14,GL_TEXTURE_2D,D.swell);
    glBindBuffer(GL_UNIFORM_BUFFER,D.ubo);glBindBufferBase(GL_UNIFORM_BUFFER,0,D.ubo);glBufferData(GL_UNIFORM_BUFFER,sizeof u,&u,GL_DYNAMIC_DRAW);
    glDisable(GL_BLEND);glDisable(GL_CULL_FACE);glDisable(GL_SCISSOR_TEST);glDisable(GL_DEPTH_TEST);glDepthMask(1);glColorMask(1,1,1,1);
    sight seen={1,eye,t->h/(2*th),.7f,.6f,0},glass={1,eye,t->rh/(2*th),2.f,2.f,0},near_={0,eye,1/tx,1.f,1.f,t->h/(2*th)},far_={0,eye,1/u.sun[3],1.f,1.5f,t->h/(2*th)};
    /* ---- sky: only when the light changes ---- */
    int32_t key[12]={v[7],v[8],v[9],v[10],v[23],v[12],0,0,0,0,0,0};
    if(!D.skyvalid||memcmp(key,D.skykey,sizeof key)){tex(6,GL_TEXTURE_3D,D.noise);glBindFramebuffer(GL_FRAMEBUFFER,D.skyfb);glViewport(0,0,D.skyw,D.skyh);glUseProgram(D.prog[P_SKYBAKE]);
        tex(0,GL_TEXTURE_2D,0);
        /* In strips, so that no single draw can trip a driver watchdog. */
        int n=D.phone?64:16,some=D.phone&&upto<99?2:n;if(some==n)skyat=0;
        glEnable(GL_SCISSOR_TEST);for(int i=0;i<some&&skyat<n;i++,skyat++){glScissor(D.skyw/n*skyat,0,D.skyw/n,D.skyh);tri3();glFlush();}glDisable(GL_SCISSOR_TEST);
        if(skyat>=n){skyat=0;tex(0,GL_TEXTURE_2D,D.sky);glGenerateMipmap(GL_TEXTURE_2D);memcpy(D.skykey,key,sizeof key);D.skyvalid=1;S.sky_bakes++;}}
    if(upto<1)goto enough;
    mark(tm,0,&at);
    /* ---- ocean cascades ---- */
    if(!D.wavevalid||D.wavekey[0]!=v[11]||D.wavekey[1]!=v[12]){make_waves(wind,waz);D.wavekey[0]=v[11];D.wavekey[1]=v[12];D.wavevalid=1;}
    glUseProgram(D.prog[P_OCEAN]);glViewport(0,0,OCT,OCT);tex(2,GL_TEXTURE_2D_ARRAY,0);tex(3,GL_TEXTURE_2D_ARRAY,0);
    for(int c=0;c<4;c++){float w[NW][4];memcpy(w,D.wave[c],sizeof w);for(int i=0;i<NW;i++)w[i][3]=fmodf(D.wave[c][i][3]+(float)fmod((double)D.omega[c][i]*f->time_ms*.001,6.283185307179586),2*PI);
        glBindFramebuffer(GL_FRAMEBUFFER,D.ofb[c]);glUniform4fv(U(D.prog[P_OCEAN],"uW"),NW,&w[0][0]);glUniform1f(U(D.prog[P_OCEAN],"uTile"),CASC[c]);tri3();}
    tex(2,GL_TEXTURE_2D_ARRAY,D.od);glGenerateMipmap(GL_TEXTURE_2D_ARRAY);tex(3,GL_TEXTURE_2D_ARRAY,D.os);glGenerateMipmap(GL_TEXTURE_2D_ARRAY);
    mark(tm,1,&at);if(upto<2)goto enough;
    /* ---- shadow ---- */
    tex(1,GL_TEXTURE_2D,0);glBindFramebuffer(GL_FRAMEBUFFER,D.shadowfb);glViewport(0,0,D.shadown,D.shadown);glClearDepthf(1);glClear(GL_DEPTH_BUFFER_BIT);glEnable(GL_DEPTH_TEST);glDepthFunc(GL_LEQUAL);
    glEnable(GL_POLYGON_OFFSET_FILL);glPolygonOffset(1.6f,2.f);draw_all(P_LAY,SOLID,in,f->ndraw,2,u.svp,&near_,tm);draw_all(P_DEPTH,CUT,in,f->ndraw,2,u.svp,&near_,tm);
    /* A telephone goes without the shadows of far buildings, and its water mirrors the sky alone. */
    /* The wide map lies still on the ground until the view has gone some way, and all but a few of the things in it stand still. A page draws it
     * again when it has moved, and otherwise every fourth frame for what is under way; a single picture always draws it. */
    float fk[19];memcpy(fk,u.svp2,64);fk[16]=L.x;fk[17]=L.y;fk[18]=(float)f->ndraw;int stale=!D.present||memcmp(fk,D.farkey,sizeof fk)||++D.farage>=4||upto<99;
    if(stale){memcpy(D.farkey,fk,sizeof fk);D.farage=0;tex(12,GL_TEXTURE_2D,0);glBindFramebuffer(GL_FRAMEBUFFER,D.shadow2fb);if(D.phone)glViewport(0,0,16,16);glClear(GL_DEPTH_BUFFER_BIT);}
    if(stale&&!D.phone){draw_all(P_LAY,SOLID,in,f->ndraw,4,u.svp2,&far_,tm);draw_all(P_DEPTH,CUT,in,f->ndraw,4,u.svp2,&far_,tm);}
    glDisable(GL_POLYGON_OFFSET_FILL);
    {uint32_t lk=land_key(in,f->ndraw,u.land);if(lk!=D.landkey||upto<99){D.landkey=upto<99?0:lk;tex(13,GL_TEXTURE_2D,0);glBindFramebuffer(GL_FRAMEBUFFER,D.landfb);glViewport(0,0,D.landn,D.landn);glClear(GL_DEPTH_BUFFER_BIT);draw_land(in,f->ndraw,tm);}tex(13,GL_TEXTURE_2D,D.land);}
    tex(1,GL_TEXTURE_2D,D.shadow);tex(12,GL_TEXTURE_2D,D.shadow2);
    mark(tm,2,&at);if(upto<3)goto enough;
    /* ---- mirrored view for the water ---- */
    tex(0,GL_TEXTURE_2D,D.sky);tex(4,GL_TEXTURE_2D,0);glBindFramebuffer(GL_FRAMEBUFFER,t->rfb);glViewport(0,0,t->rw,t->rh);glClearColor(0,0,0,0);glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
    if(!D.phone){float my[16]={1,0,0,0,0,-1,0,0,0,0,1,0,0,0,0,1},rv[16];mul(rv,u.vp,my);draw_all(P_MESH,ALL,in,f->ndraw,1,rv,&glass,tm);};tex(4,GL_TEXTURE_2D,t->rcol);
    mark(tm,3,&at);
    /* ---- depth and ambient occlusion ---- */
    tex(7,GL_TEXTURE_2D,0);tex(5,GL_TEXTURE_2D,0);glBindFramebuffer(GL_FRAMEBUFFER,t->preb);glViewport(0,0,(GLsizei)t->w,(GLsizei)t->h);glClear(GL_DEPTH_BUFFER_BIT);draw_all(P_LAY,SOLID,in,f->ndraw,3,u.vp,&seen,tm);draw_all(P_DEPTH,CUT,in,f->ndraw,3,u.vp,&seen,tm);
    if(upto<4)goto enough;
    glDisable(GL_DEPTH_TEST);tex(7,GL_TEXTURE_2D,t->pre);glBindFramebuffer(GL_FRAMEBUFFER,t->aofb);glViewport(0,0,(GLsizei)(t->w+1)/2,(GLsizei)(t->h+1)/2);glUseProgram(D.prog[P_AO]);glUniform2f(U(D.prog[P_AO],"uNF"),zn,zf);tri3();tex(5,GL_TEXTURE_2D,t->ao);if(upto<5)goto enough;
    mark(tm,4,&at);
    /* ---- main pass ---- */
    glBindFramebuffer(GL_FRAMEBUFFER,t->msfb);glViewport(0,0,(GLsizei)t->w,(GLsizei)t->h);glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
    glEnable(GL_DEPTH_TEST);
    if(t->samples>1)glEnable(GL_SAMPLE_ALPHA_TO_COVERAGE);if(D.prog[P_FOLK]){only=2;draw_all(P_FOLK,ALL,in,f->ndraw,0,u.vp,&seen,tm);only=1;}if(upto<6){only=0;goto enough;}draw_all(P_MESH,ALL,in,f->ndraw,0,u.vp,&seen,tm);only=0;glDisable(GL_SAMPLE_ALPHA_TO_COVERAGE);if(upto<7)goto enough;
    /* The sky last, and only where nothing stands before it. */
    glDepthMask(0);glDepthRangef(1,1);glUseProgram(D.prog[P_SKY]);glUniform1i(U(D.prog[P_SKY],"uPass"),0);tri3();glDepthRangef(0,1);glDepthMask(1);if(upto<8)goto enough;
    /* Screen-space grid from below the frame up to the horizon. */
    float hy=-F.y/(Up.y*th)-.00003f/th;if(hy>-1.6f){float top=hy<1.12f?hy:1.12f;glUseProgram(D.prog[P_WATER]);glUniform4f(U(D.prog[P_WATER],"uGridBox"),1.18f,-1.45f,top,0);glBindVertexArray(D.gvao);glEnable(GL_BLEND);glBlendFunc(GL_ONE,GL_ONE_MINUS_SRC_ALPHA);glDrawElements(GL_TRIANGLES,D.gcount,GL_UNSIGNED_INT,0);glDisable(GL_BLEND);tm->draws++;tm->tris+=(uint32_t)D.gcount/3;}
    draw_smoke(f,in,tm);
    glDisable(GL_DEPTH_TEST);
    glBindFramebuffer(GL_READ_FRAMEBUFFER,t->msfb);glBindFramebuffer(GL_DRAW_FRAMEBUFFER,t->hdrfb);glBlitFramebuffer(0,0,(GLint)t->w,(GLint)t->h,0,0,(GLint)t->w,(GLint)t->h,GL_COLOR_BUFFER_BIT,GL_NEAREST);
    {GLenum a[2]={GL_COLOR_ATTACHMENT0,GL_DEPTH_ATTACHMENT};glInvalidateFramebuffer(GL_READ_FRAMEBUFFER,2,a);}
    mark(tm,5,&at);
    if(upto<9)goto enough;
    /* ---- bloom and tone ---- */
    GLuint pd=D.prog[P_DOWN];glUseProgram(pd);GLint up=U(pd,"uP");for(int k=9;k<12;k++)tex(k,GL_TEXTURE_2D,0);
    for(int i=0;i<5;i++){glBindFramebuffer(GL_FRAMEBUFFER,t->bfb[i]);glViewport(0,0,t->bw[i],t->bh[i]);tex(8,GL_TEXTURE_2D,i?t->btex[i-1]:t->hdr);glUniform4f(up,1.f/(i?t->bw[i-1]:(int)t->w),1.f/(i?t->bh[i-1]:(int)t->h),i?0:1,0);tri3();}
    tex(8,GL_TEXTURE_2D,t->hdr);tex(9,GL_TEXTURE_2D,t->btex[2]);tex(10,GL_TEXTURE_2D,t->btex[3]);tex(11,GL_TEXTURE_2D,t->btex[4]);
    glBindFramebuffer(GL_FRAMEBUFFER,D.present?0:t->outfb);if(D.present&&D.sw)glViewport(0,0,D.sw,D.sh);else glViewport(0,0,(GLsizei)t->w,(GLsizei)t->h);glUseProgram(D.prog[P_POST]);glUniform1f(U(D.prog[P_POST],"uFlip"),D.present?0:1);tri3();
    mark(tm,6,&at);
enough:
    glDisable(GL_SAMPLE_ALPHA_TO_COVERAGE);glDisable(GL_POLYGON_OFFSET_FILL);glDepthMask(1);
    glBindVertexArray(0);
    if(glbad("frame"))return K7_E_DEVICE;
    GLsync sy=glFenceSync(GL_SYNC_GPU_COMMANDS_COMPLETE,0);if(!sy)return K7_E_DEVICE;glFlush();
    q->fl[fl].id=nextfence++;q->fl[fl].sync=sy;t->lastfence=q->fl[fl].id;*fence=q->fl[fl].id;S.frames++;tm->cpu_ms=tm->ms[7]=now_ms()-start;return K7_OK;
}
int k7_poll(int s,uint64_t fence,uint64_t ns){sess_t*q=sess(s);if(!q)return K7_E_HANDLE;if(!D.used||D.lost)return K7_E_LOST;
    for(int k=0;k<K7_IN_FLIGHT;k++)if(q->fl[k].id==fence&&fence){GLenum e=glClientWaitSync(q->fl[k].sync,GL_SYNC_FLUSH_COMMANDS_BIT,ns);
        if(e==GL_TIMEOUT_EXPIRED)return K7_E_PENDING;if(e==GL_WAIT_FAILED)return K7_E_DEVICE;glDeleteSync(q->fl[k].sync);q->fl[k].id=0;if(fence>q->done)q->done=fence;return K7_OK;}
    return fence&&fence<=q->done?K7_OK:K7_E_ARG;}
/* The size of the picture on the screen, when it is not that of the target: the last pass spreads one over the other. 0: the same. */
void k7_dev_screen(int w,int h){D.sw=w;D.sh=h;}
int k7_read(int s,uint32_t h,uint64_t fence,uint8_t*dst,size_t n){int r=gate(s,K7_R_READBACK);if(r)return r;if(D.present)return K7_E_ARG;slot_t*t=find(s,h,K_TARGET);if(!t)return K7_E_HANDLE;
    if(n!=(size_t)t->w*t->h*4)return K7_E_ARG;if(!fence||t->lastfence!=fence)return K7_E_ARG;if((r=k7_poll(s,fence,0)))return r;
    glBindFramebuffer(GL_FRAMEBUFFER,t->outfb);glPixelStorei(GL_PACK_ALIGNMENT,1);glReadPixels(0,0,(GLsizei)t->w,(GLsizei)t->h,GL_RGBA,GL_UNSIGNED_BYTE,dst);return glbad("readback")?K7_E_DEVICE:K7_OK;}
