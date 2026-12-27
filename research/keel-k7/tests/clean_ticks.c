/* The page clears its scratch memory after every call. Runs the voyage twice that way, once also scribbling over what was
 * cleared: if anything kept points into it, the two will differ or stop. Prints the most memory in use and a hash of the frames. */
#include "../web/windward_web.c"
#include <stdio.h>
static size_t high;static void clear_(int scribble){if(!scribble){size_t top=cap_used;for(size_t i=0;i<sizeof cap_arena-cap_used;i+=256)if(cap_arena[cap_used+i])top=cap_used+i;if(top>high)high=top;}memset(cap_arena+cap_used,scribble?0xA5:0,sizeof cap_arena-cap_used);}
static uint32_t run(int scribble){uint32_t h=2166136261u;v_start();size_t kept=cap_used;int end=v_read(15);memset(cap_arena+cap_used,0,sizeof cap_arena-cap_used);
    for(int t=0;t<end;t+=40){for(int i=0;i<40;i++){v_tick(1);if(t%2000==0||i==39)clear_(scribble);}int32_t*o=v_compose(t%10,-1,0,600,40000,0);clear_(scribble);if(!o)exit(3);
        /* and the same moment again, as when she is paused, from every place there is */
        if(t%200==0)for(int cam=0;cam<17;cam++){o=v_compose(t%10,cam,t%360,600,40000,0);clear_(scribble);for(size_t i=0;i<sizeof frame/4;i++)h=(h^(uint32_t)o[i])*16777619u;}
        for(size_t i=0;i<sizeof frame/4;i++)h=(h^(uint32_t)o[i])*16777619u;if(cap_used!=kept)exit(4);}return h;}
/* No line of hers runs off to the middle of the world in the very first picture, before the first tick. */
static int astray(void){int bad=0;v_start();int32_t*o=v_compose(0,0,0,600,40000,0);for(int j=0;j<o[24];j++){int32_t*u=o+25+j*8;if(u[7]!=0&&!u[1]&&!u[2]&&!u[3]&&(u[7]&0xFFFF)>=1000)bad++;}return bad;}
int main(void){int bad=astray();if(bad){printf("%d lines astray in the first picture\n",bad);return 1;}uint32_t a=run(0),b=run(1);printf("%u %u %zu %zu\n",a,b,high,sizeof cap_arena);return a!=b;}
