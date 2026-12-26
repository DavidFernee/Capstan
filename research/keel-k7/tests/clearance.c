/* Clearance check for the container ship: against the beacons, the channel edges and Enterprize, over the whole voyage.
 * And that Enterprize leaves every beacon of the river on its proper hand going down: even numbers to starboard, odd to port.
 * usage: clearance   prints the closest approaches; exits 1 if any is under its limit */
#include "../web/windward_web.c"
#include <math.h>
#include <stdio.h>
static double seg(double e,double n,double a,double b,double c,double d){double x=c-a,y=d-b,t=((e-a)*x+(n-b)*y)/(x*x+y*y);t=t<0?0:t>1?1:t;return hypot(e-a-t*x,n-b-t*y);}
int main(void){
    v_start();int nb=v_beacon(-1,0),nl=v_leg(-1,0),bad=0;double own=1e9,mark=1e9,out=-1e9;int ot=0,mt=0,mk=0,xt=0;double xe=0,xn=0;void*sh=cv_fn_shore();double bank=1e9,be=0,bn=0;int bt=0;int seen=0,passed=-1;double lastAlong=0,pe=0,pn=0,near[64];int hand[64];for(int i=0;i<64;i++)near[i]=1e9,hand[i]=0;
    for(int t=0;t<v_read(15);t+=10){v_tick(10);int32_t*o=v_compose(0,0,0,600,40000,0);int n=o[24];double E=0,N=0,H=0,X=0,Y=0;int s=0;
        for(int i=0;i<n;i++){int32_t*d=o+25+i*8;if(d[0]==37){X=d[1]/1000.;Y=-d[3]/1000.;H=(d[4]/1000.-90)*M_PI/180;s=1;}if(d[0]==5){E=d[1]/1000.;N=-d[3]/1000.;}}
        if(t>0&&hypot(E-pe,N-pn)>.5)for(int i=0;i<nb&&i<64;i++){double x=v_beacon(i,1),y=v_beacon(i,2),q=hypot(x-E,y-N);if(q<near[i]){near[i]=q;hand[i]=(E-pe)*(y-pn)-(N-pn)*(x-pe)>0?-1:1;}}   // 1: to starboard
        pe=E;pn=N;if(!s)continue;seen++;double u=sin(H),w=cos(H),a=X+u*131,b=Y+w*131,c=X-u*131,d=Y-w*131;double g=seg(E,N,a,b,c,d)-16-12;if(g<own){own=g;ot=t;}
        double al=(E-X)*u+(N-Y)*w;if(passed<0&&lastAlong>0&&al<=0)passed=t;lastAlong=al;
        for(int i=0;i<nb;i++){double q=seg(v_beacon(i,1),v_beacon(i,2),a,b,c,d)-16.1;if(q<mark){mark=q;mt=t;mk=v_beacon(i,0);}}
        if(t%50==0)for(int k=-6;k<=6;k++)for(int y=-1;y<=1;y+=2){double p=X+u*21.8*k+w*16.1*y,q=Y+w*21.8*k-u*16.1*y;int r;SCRATCH(r=(int)cv_fn_inland(sh,(int)p,(int)q));if(-r<bank){bank=-r;bt=t;be=p;bn=q;}}
        for(int k=-1;k<=1;k++){double p=X+u*131*k,q=Y+w*131*k,best=1e9;for(int i=0;i+1<nl;i++){double r=seg(p,q,v_leg(i,0),v_leg(i,1),v_leg(i+1,0),v_leg(i+1,1))-v_leg(i,3)/2.;if(r<best)best=r;}best+=16.1;if(getenv("V")&&t%200==0&&k==0)printf("%d ship %.0f %.0f hdg %.0f out %.0f own %.0f %.0f gap %.0f\n",t,X,Y,fmod(H*180/M_PI+360,360),best,E,N,g);if(best>out&&Y<4400&&Y>-900){out=best;xt=t;xe=p;xn=q;}}
    }
    printf("closest to a bank %.0f m at %d (%.0f %.0f)\nseen for %d s\nclosest to Enterprize %.0f m at %d\nclosest to a beacon %.0f m (number %d) at %d\nside against the channel edge: %.0f m %s at %d (%.0f %.0f)\nabeam of Enterprize at %d\n",bank,bt,be,bn,seen,own,ot,mark,mk,mt,fabs(out),out>0?"OUTSIDE":"inside",xt,xe,xn,passed);
    for(int i=0;i<nb&&i<64;i++){int no=v_beacon(i,0);if(no<25||no>46)continue;int right=hand[i]==(no%2?-1:1);if(!right)bad=1;if(!right||near[i]<30)printf("Enterprize passes beacon %d %.0f m off, on %s hand\n",no,near[i],right?"its proper":"THE WRONG");}
    if(own<25||mark<15||out>0||bank<2)bad=1;return bad;}
