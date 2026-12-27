/* The two boats sailing in Hobsons Bay (capstan/regatta.cap) keep clear of everything under way, of the beacons, the shore and one another, move
 * without a jump, and never sail closer to the wind, or with their sails on the wrong side of it.
 * usage: regatta   prints the closest approaches; exits 1 if any is under its limit */
#include "../web/windward_web.c"
#include <math.h>
#include <stdio.h>
int main(void){
    v_start();void*sh=cv_fn_shore();const char*name[2]={"the America's Cup boat","the 2.4mR"};double near[2]={1e9,1e9},own[2]={1e9,1e9},mark[2]={1e9,1e9},jump[2]={0},last[2][3]={{1e9}, {1e9}},each=1e9,wind=180;int land[2]={-9999,-9999},bad=0,seen[2]={0},sides[2][2]={{0}},draws=0;
    double be[64],bn[64];int nb=0;int n=v_beacon(-1,0);for(;nb<n&&nb<64;nb++){be[nb]=v_beacon(nb,1);bn[nb]=v_beacon(nb,2);}
    for(int t=0;t<v_read(15);t+=2){if(t)v_tick(2);int32_t*o=v_compose(0,0,0,600,40000,0);double p[2][3];int on[2]={0};if(o[24]>draws)draws=o[24];
        for(int i=0;i<o[24];i++){int32_t*d=o+25+i*8;int k=d[0]==10||d[0]==11?0:d[0]==69||d[0]==72?1:-1;if(k<0)continue;on[k]=1;p[k][0]=d[1]/1000.;p[k][1]=-d[3]/1000.;p[k][2]=fmod(d[4]/1000.+270,360);
            int port=d[0]==10||d[0]==69;sides[k][port]++;double w=remainder(333-p[k][2],360);if(fabs(w)<wind)wind=fabs(w);if(fabs(w)<170&&(w>0)!=port){printf("%s has her sails to windward at %d\n",name[k],t);bad=1;}}
        for(int k=0;k<2;k++){if(!on[k]){last[k][0]=1e9;continue;}seen[k]++;
            if(last[k][0]<1e8){double j=hypot(p[k][0]-last[k][0],p[k][1]-last[k][1])/.2;if(j>jump[k])jump[k]=j;}for(int c=0;c<3;c++)last[k][c]=p[k][c];
            for(int i=0;i<o[24];i++){int32_t*d=o+25+i*8;double h=d[0]==37?116:0;if(d[0]!=5&&d[0]!=54&&d[0]!=37&&d[0]!=38)continue;double a=(d[4]/1000.-90)*M_PI/180;for(int q=-4;q<=4;q++){double g=hypot(d[1]/1000.+sin(a)*h*q/4-p[k][0],-d[3]/1000.+cos(a)*h*q/4-p[k][1]);if(d[0]==5){if(g<own[k])own[k]=g;}else if(g<near[k])near[k]=g;}}
            for(int b=0;b<nb;b++)mark[k]=fmin(mark[k],hypot(be[b]-p[k][0],bn[b]-p[k][1]));int r;SCRATCH(r=(int)cv_fn_inland(sh,(int)floor(p[k][0]),(int)floor(p[k][1])));if(r>land[k])land[k]=r;}
        if(on[0]&&on[1])each=fmin(each,hypot(p[0][0]-p[1][0],p[0][1]-p[1][1]));}
    for(int k=0;k<2;k++){printf("%s: %.0f m from Enterprize at the nearest, %.0f m from anyone else, %.0f m from a beacon, %d m from the shore; %.1f m/s at most; drawn %d times, %d with her sails to port\n",name[k],own[k],near[k],mark[k],-land[k],jump[k],seen[k],sides[k][1]);
        if(own[k]<55||near[k]<70||mark[k]<25||land[k]>-60||!seen[k]||!sides[k][0]||!sides[k][1]||jump[k]>(k?2.2:14))bad=1;}
    printf("each other: %.0f m; closest to the wind %.0f degrees; %d beacons; at most %d draws\n",each,wind,nb,draws);if(each<60||wind<60||nb<20||draws>96)bad=1;
    puts(bad?"FAIL":"PASS: the boats out sailing keep clear of everything");return bad;}
