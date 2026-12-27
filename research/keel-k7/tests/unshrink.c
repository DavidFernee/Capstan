/* tests/test_shrink.py runs this: every pack must come back to the byte, and a damaged one must be refused or decoded inside its bounds. */
#include "../web/unshrink.h"
#include <stdio.h>
int main(int c,char**v){for(int i=1;i<c;i++){char f[400];snprintf(f,400,"%s.z",v[i]);FILE*q=fopen(f,"rb");static uint8_t a[50<<20],o[50<<20];size_t n=fread(a,1,sizeof a,q);fclose(q);q=fopen(v[i],"rb");size_t m=fread(o,1,sizeof o,q);fclose(q);uint8_t*b=k7_unshrink(a,&n);if(!b||n!=m||memcmp(b,o,m)){printf("FAIL %s\n",v[i]);return 1;}free(b);
 /* damage */ size_t z=0;q=fopen(f,"rb");z=fread(a,1,sizeof a,q);fclose(q);srand(i);for(int k=0;k<60;k++){uint8_t*t=malloc(z);memcpy(t,a,z);for(int j=0;j<4;j++)t[rand()%(j<3?400:z)]^=1<<(rand()%8);size_t w=k%3?z:z-(rand()%5000);uint8_t*r=k7_unshrink(t,&w);free(r);free(t);}}
 puts("ok");}
