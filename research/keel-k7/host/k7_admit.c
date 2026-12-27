/* Scene pack admission. Reads each field once from a buffer that the caller
 * guarantees cannot change (a sealed memfd in the host, wasm memory in the
 * browser). Rejects anything that is not the one canonical encoding. */
#include "k7.h"
#include <string.h>
static uint32_t u32(const uint8_t *p){return p[0]|(uint32_t)p[1]<<8|(uint32_t)p[2]<<16|(uint32_t)p[3]<<24;}
static int32_t s32(const uint8_t *p){uint32_t v=u32(p);int32_t r;memcpy(&r,&v,4);return r;}
static int in(int32_t v,int32_t lo,int32_t hi){return v>=lo&&v<=hi;}
#define POS 80000000
int k7_view_ok(const int32_t v[24]){
    static const int32_t lo[24]={-POS,200,-POS,-POS,-POS,-POS,100,-360000,500,0,0,0,-360000,50,0,0,0,0,-30000,0,0,4000,0,0};
    static const int32_t hi[24]={POS,POS,POS,POS,POS,POS,1600,360000,90000,1000,1000,2500,360000,8000,1000,1000,1000,1500,30000,200000,40000,2000000,(120<<14)+8001,1000};
    for(int i=0;i<24;i++)if(!in(v[i],lo[i],hi[i]))return 0;
    /* The camera must look somewhere, and never straight up or down. */
    int64_t dx=(int64_t)v[3]-v[0],dz=(int64_t)v[5]-v[2];
    if(dx*dx+dz*dz<10000)return 0;
    if((v[19]==0)!=(v[20]==0))return 0;
    if((v[22]&16383)>8001)return 0;       /* the sky's flag and the hull's offset; above them rain, mm an hour */
    return 1;
}
int k7_frame_ok(const k7_frame *f){
    if(f->time_ms>86400000u||f->ndraw>K7_MAX_DRAW||f->npose>K7_MAX_POSE||!k7_view_ok(f->view))return 0;
    for(uint32_t i=0;i<f->ndraw;i++){const k7_draw*d=&f->draw[i];uint32_t kind=d->sway&0xFFFFu;
        if(!in(d->x,-POS,POS)||!in(d->y,-POS,POS)||!in(d->z,-POS,POS)||!in(d->heading,-360000,360000)||kind>K7_SPAN+20000||(kind>8&&kind<K7_SPAN)||(kind==8&&(i==f->ndraw-1||!(d->sway>>16)||d->heading||d->pitch||d->roll))||(kind==7&&(i==f->ndraw-1||d->pitch<0||d->roll||(d->sway>>16)))||(kind==5&&(d->heading<0||d->heading>4000||d->z<0||d->z>=1<<20||d->pitch<-20000||d->pitch>20000||d->roll<0||d->roll>40000))||(kind==4&&(d->pitch<0||d->pitch>20000||d->roll))||(kind==5?(d->sway>>16)>2049:kind==1?(d->sway>>16)>(i==f->ndraw-1):(d->sway>>16)>f->npose||((d->sway>>16)&&kind!=0&&kind!=3&&kind!=8))||!in(d->pitch,-90000,90000)||!in(d->roll,-90000,90000))return 0;}
    for(uint32_t i=0;i<f->npose;i++){const k7_pose*p=&f->pose[i];
        for(int k=0;k<K7_BONES;k++)for(int r=0;r<3;r++)for(int c=0;c<4;c++)if(!in(p->bone[k][r][c],c<3?-32768:-20000,c<3?32768:20000))return 0;
        for(int k=0;k<K7_MUSCLES;k++)if(!in(p->muscle[k],-1024,1024))return 0;
        for(int k=0;k<K7_FACE;k++)if(!in(p->face[k],-1024,1024))return 0;
        for(int k=0;k<K7_HANDS;k++){if(!in(p->closed[k],-1024,1024))return 0;for(int r=0;r<3;r++)for(int c=0;c<4;c++)if(!in(p->hand[k][r][c],c<3?-32768:-20000,c<3?32768:20000))return 0;}}
    if(f->npress>K7_MAX_PRESS)return 0;
    for(uint32_t i=0;i<f->npress;i++){const int32_t*p=f->press[i];for(int k=0;k<3;k++)if(!in(p[k],-200000,200000)||!in(p[4+k],-16500,16500)||!in(p[8+k],-500,500))return 0;if(!in(p[3],1,100000)||!in(p[7],1,100000)||!in(p[11],1,(1<<24)-1)||(p[11]>>12&63)>=(p[11]&4095))return 0;}
    return 1;
}
int k7_admit(const uint8_t *p,size_t n,k7_pack *o){
    memset(o,0,sizeof *o);
    if(n<64||n>K7_MAX_PACK||(n&3)||u32(p)!=0x4B50374Bu||u32(p+4)!=1)return K7_E_FORMAT;
    o->scene=u32(p+8);o->nmesh=u32(p+12);o->nview=u32(p+16);o->nv=u32(p+20);o->ni=u32(p+24);o->bytes=u32(p+28);o->soup=u32(p+32);
    if(o->scene>3||o->nmesh<1||o->nmesh>K7_MAX_MESH||o->nview<1||o->nview>K7_MAX_VIEW||o->bytes!=n)return K7_E_FORMAT;
    if(o->nv>K7_MAX_MESH*65535u||o->ni>3*2000000u)return K7_E_FORMAT;
    for(int i=40;i<64;i++)if(p[i])return K7_E_FORMAT;
    size_t at=64+o->nview*96u+o->nmesh*48u;
    if(at>n)return K7_E_FORMAT;
    const uint8_t *q=p+64;
    for(uint32_t i=0;i<o->nview;i++){for(int k=0;k<24;k++,q+=4)o->view[i][k]=s32(q);if(!k7_view_ok(o->view[i]))return K7_E_FORMAT;}
    uint64_t nv=0,ni=0;
    for(uint32_t i=0;i<o->nmesh;i++,q+=48){
        k7_mesh*m=&o->mesh[i];m->nv=u32(q);m->ni=u32(q+4);m->voff=u32(q+8);m->ioff=u32(q+12);
        for(int k=0;k<3;k++){m->lo[k]=s32(q+16+4*k);m->hi[k]=s32(q+28+4*k);}
        m->stray=u32(q+40);
        if(m->stray>100000||(m->stray&&(!i||m->stray<=o->mesh[i-1].stray))||u32(q+44)||m->nv<3||m->nv>65535||m->ni<3||m->ni>1200000||m->ni%3)return K7_E_FORMAT;
        /* Offsets are not trusted, they must equal the only possible layout. */
        if(m->voff!=at)return K7_E_FORMAT;
        at+=(size_t)m->nv*24;if(at>n||m->ioff!=at)return K7_E_FORMAT;
        at+=((size_t)m->ni+(m->ni&1))*2;if(at>n)return K7_E_FORMAT;
        nv+=m->nv;ni+=m->ni;if(!m->stray)o->tris+=m->ni/3;
    }
    if(at!=n||nv!=o->nv||ni!=o->ni)return K7_E_FORMAT;
    for(uint32_t i=0;i<o->nmesh;i++){
        const k7_mesh*m=&o->mesh[i];int32_t lo[3]={POS,POS,POS},hi[3]={-POS,-POS,-POS};
        const uint8_t*v=p+m->voff;
        for(uint32_t k=0;k<m->nv;k++,v+=24){
            for(int c=0;c<3;c++){int32_t x=s32(v+4*c);if(!in(x,-POS,POS))return K7_E_FORMAT;if(x<lo[c])lo[c]=x;if(x>hi[c])hi[c]=x;}
            if(v[23]>33)return K7_E_FORMAT;                 /* closed material list */
            if(u32(v+12)==0x80008000u)return K7_E_FORMAT;
        }
        for(int c=0;c<3;c++)if(lo[c]!=m->lo[c]||hi[c]!=m->hi[c])return K7_E_FORMAT;
        const uint8_t*x=p+m->ioff;
        for(uint32_t k=0;k<m->ni;k++)if((uint32_t)(x[2*k]|x[2*k+1]<<8)>=m->nv)return K7_E_FORMAT;
        if((m->ni&1)&&(x[2*m->ni]|x[2*m->ni+1]))return K7_E_FORMAT;
    }
    return K7_OK;
}
