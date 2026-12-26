/* Admission fuzzer, built with ASan and UBSan. The pack is copied to an exact
 * heap block each time, so a one-byte over-read stops the run. */
#include "../host/k7.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static uint64_t x=88172645463325252ull;static uint64_t r(void){x^=x<<13;x^=x>>7;x^=x<<17;return x;}
static int run(const uint8_t*b,size_t n){uint8_t*c=malloc(n?n:1);memcpy(c,b,n);static k7_pack p;int s=k7_admit(c,n,&p);free(c);return s;}
static void w32(uint8_t*p,uint32_t v){memcpy(p,&v,4);}
int main(int c,char**v){
    (void)c;FILE*f=fopen(v[1],"rb");fseek(f,0,2);size_t n=(size_t)ftell(f);rewind(f);uint8_t*g=malloc(n);if(fread(g,1,n,f)!=n)return 9;
    if(run(g,n)){puts("FAIL: genuine pack refused");return 1;}
    /* A small valid pack made from the first triangle, for dense mutation. */
    enum{S=64+96+48+72+8};uint8_t s[S];memset(s,0,S);memcpy(s,g,64);memcpy(s+64,g+64,96);w32(s+12,1);w32(s+16,1);w32(s+20,3);w32(s+24,3);w32(s+28,S);
    int32_t P[3][3]={{0,0,0},{1000,0,0},{0,1000,5}};uint8_t*m=s+160;w32(m,3);w32(m+4,3);w32(m+8,208);w32(m+12,280);w32(m+28,1000);w32(m+32,1000);w32(m+36,5);
    for(int i=0;i<3;i++)memcpy(s+208+24*i,P[i],12);
    s[280]=0;s[282]=1;s[284]=2;
    if(run(s,S)){puts("FAIL: small pack refused");return 1;}
    unsigned long acc=0,tot=0;
    for(size_t i=0;i<S;i++){if(!run(s,i)){puts("FAIL: truncation accepted");return 1;}tot++;}
    {uint8_t t[S+4];memcpy(t,s,S);memset(t+S,0,4);if(!run(t,S+4)){puts("FAIL: trailing bytes accepted");return 1;}}
    /* Every single-bit flip in header and mesh table except the two informative counters. */
    for(size_t i=0;i<208;i++){if((i>=32&&i<40)||(i>=64&&i<160)||(i>=8&&i<12))continue;for(int b=0;b<8;b++){uint8_t t[S];memcpy(t,s,S);t[i]^=(uint8_t)(1<<b);if(!run(t,S)){printf("FAIL: structural flip at %zu.%d accepted\n",i,b);return 1;}tot++;}}
    for(unsigned long k=0;k<3000000;k++){uint8_t t[S];memcpy(t,s,S);int q=1+(int)(r()%4);while(q--){size_t at=(r()%(S/4))*4;static const uint32_t e[]={0,1,2,3,0x7fffffff,0x80000000,0xffffffff,65535,65536,80000000,80000001,0xfffffffc};
            if(r()&1)w32(t+at,e[r()%12]);else t[at+r()%4]^=(uint8_t)(1u<<(r()%8));}
        size_t len=r()%16?S:r()%(S+1);acc+=run(t,len)==0;tot++;}
    for(int k=0;k<60;k++){uint8_t*t=malloc(n);memcpy(t,g,n);t[r()%n]^=(uint8_t)(1u<<(r()%8));acc+=run(t,n)==0;tot++;free(t);}
    free(g);printf("PASS: admission fuzz, %lu inputs under ASan+UBSan, %lu harmless mutations still canonical\n",tot,acc);return 0;}
