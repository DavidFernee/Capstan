/* Puts back a pack that tools/shrink.py set out for sending. What comes is not trusted: every count is held to what is left of the bytes, and
 * the result is a pack like any other, still to be admitted. Returns 0, and leaves n alone, for anything that is not such a file. */
#include "../host/k7.h"
#include <stdlib.h>
#include <string.h>
static uint32_t z32(const uint8_t*p){return p[0]|(uint32_t)p[1]<<8|(uint32_t)p[2]<<16|(uint32_t)p[3]<<24;}
static void p32(uint8_t*p,uint32_t v){p[0]=(uint8_t)v;p[1]=(uint8_t)(v>>8);p[2]=(uint8_t)(v>>16);p[3]=(uint8_t)(v>>24);}
static uint32_t unzig(uint32_t z){return (z>>1)^(0u-(z&1));}
static uint8_t*k7_unshrink(const uint8_t*z,size_t*n){
    size_t len=*n;if(len<16+64||z32(z)!=0x5A50374Bu||z32(z+4)!=1)return NULL;
    size_t size=z32(z+8),top=z32(z+12);if(size>K7_MAX_PACK||top<64||top>size||top>len-16)return NULL;
    uint8_t*b=calloc(1,size);if(!b)return NULL;memcpy(b,z+16,top);size_t at=16+top;
    uint32_t nm=z32(b+12),nw=z32(b+16);if(nm>K7_MAX_MESH||nw>K7_MAX_VIEW||64+(size_t)nw*96+(size_t)nm*48!=top){free(b);return NULL;}
    for(uint32_t i=0;i<nm;i++){const uint8_t*m=b+64+nw*96+i*48;size_t nv=z32(m),ni=z32(m+4),vo=z32(m+8),io=z32(m+12);
        if(nv>65535||ni>3600000||vo<top||io<top||vo>size||io>size||nv*24>size-vo||ni*2>size-io||nv*24+ni*2>len-at){free(b);return NULL;}
        const uint8_t*s=z+at;at+=nv*24+ni*2;uint8_t*v=b+vo;
        for(int c=0;c<3;c++,s+=nv*4){uint32_t a=0;for(size_t k=0;k<nv;k++){a+=unzig(s[k]|(uint32_t)s[nv+k]<<8|(uint32_t)s[2*nv+k]<<16|(uint32_t)s[3*nv+k]<<24);p32(v+k*24+c*4,a);}}
        for(int c=0;c<4;c++,s+=nv*2){uint32_t a=0;for(size_t k=0;k<nv;k++){a+=unzig(s[k]|(uint32_t)s[nv+k]<<8);v[k*24+12+c*2]=(uint8_t)a;v[k*24+13+c*2]=(uint8_t)(a>>8);}}
        for(int c=0;c<4;c++,s+=nv)for(size_t k=0;k<nv;k++)v[k*24+20+c]=s[k];
        uint32_t seen=0;uint8_t*x=b+io;for(size_t k=0;k<ni;k++){uint32_t d=s[k]|(uint32_t)s[ni+k]<<8,q=seen-d;if(!d)seen++;x[2*k]=(uint8_t)q;x[2*k+1]=(uint8_t)(q>>8);}}
    if(at!=len){free(b);return NULL;}
    *n=size;return b;}
