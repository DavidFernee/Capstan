/* Clearance check for Lady Cutler: against Enterprize, the container ship, the banks and quays, and the piers of Bolte Bridge.
 * Her outline is taken from her own model's form, 38.66 by 9.3 m; Enterprize's from the tip of her bowsprit to her taffrail.
 * usage: ladycutler   prints the closest approaches; exits 1 if any is under its limit */
#include "../web/windward_web.c"
#include <math.h>
#include <stdio.h>
typedef struct{double x,y;}pt;
static double ps(pt p,pt a,pt b){double x=b.x-a.x,y=b.y-a.y,l=x*x+y*y,t=l>0?((p.x-a.x)*x+(p.y-a.y)*y)/l:0;t=t<0?0:t>1?1:t;return hypot(p.x-a.x-t*x,p.y-a.y-t*y);}
static double ss(pt a,pt b,pt c,pt d){double r=fmin(fmin(ps(a,c,d),ps(b,c,d)),fmin(ps(c,a,b),ps(d,a,b)));double u=(b.x-a.x)*(d.y-c.y)-(b.y-a.y)*(d.x-c.x);if(fabs(u)>1e-9){double s=((c.x-a.x)*(d.y-c.y)-(c.y-a.y)*(d.x-c.x))/u,t=((c.x-a.x)*(b.y-a.y)-(c.y-a.y)*(b.x-a.x))/u;if(s>=0&&s<=1&&t>=0&&t<=1)return 0;}return r;}
int main(void){
    v_start();void*sh=cv_fn_shore();double own=1e9,box=1e9,bank=1e9,quay=1e9,pier=1e9,fast=0,turn=0,lat=0,side=0,away=1e9,last_h=1e9;int ot=0,bt=0,pt_=0,seen=0,people=0,poses=0,draws=0,bad=0,at_rest=0;double span=0,be=0,bn=0,ox=0,oy=0;
    for(int t=0;t<v_read(15);t+=5){if(t)v_tick(5);int32_t*o=v_compose(0,0,0,600,40000,0);int n=o[24];pt L={0},E={0},B={0};double lh=0,eh=0,bh=0;int l=0,b=0,p=0;if(o[601]>poses)poses=o[601];if(n>draws)draws=n;
        for(int i=0;i<n;i++){int32_t*d=o+25+i*8;pt q={d[1]/1000.,-d[3]/1000.};double h=(d[4]/1000.-90)*M_PI/180;if(d[0]==54){L=q;lh=h;l=1;double v=d[6]/514.4;if(v>fast)fast=v;at_rest=d[6]==0;}if(d[0]==5){E=q;eh=h;}if(d[0]==37){B=q;bh=h;b=1;}if(d[0]>=55&&d[0]<66)p++;}
        if(!l)continue;seen++;if(p>people)people=p;
        double u=sin(lh),w=cos(lh);if(last_h<1e8){double a=fabs(remainder(lh-last_h,2*M_PI))*180/M_PI/.5;if(a>turn)turn=a;}last_h=lh;
        pt a1={L.x+u*14.7,L.y+w*14.7},a2={L.x-u*14.7,L.y-w*14.7};double eu=sin(eh),ew=cos(eh);pt e1={E.x+eu*18.3,E.y+ew*18.3},e2={E.x-eu*9,E.y-ew*9};
        double g=ss(a1,a2,e1,e2)-4.65-2.6;if(g<own){own=g;ot=t;/* which side of each the other lies on: positive is to port */lat=-((L.x-E.x)*ew-(L.y-E.y)*eu);side=-((E.x-L.x)*w-(E.y-L.y)*u);ox=E.x;oy=E.y;}
        if(b){double bu=sin(bh),bw=cos(bh);pt c1={B.x+bu*116,B.y+bw*116},c2={B.x-bu*116,B.y-bw*116};double q=ss(a1,a2,c1,c2)-4.65-16.1;if(q<box)box=q;}
        /* Her outline, against the shore. She is allowed to touch only the quay she comes to. */
        for(int k=-10;k<=10;k++)for(int y=-1;y<=1;y+=2){double s=k/10.,f=4.65*(fabs(s)<.55?1:sqrt(fmax(1-pow((fabs(s)-.55)/.47,2),0)));double px=L.x+u*19.33*s+w*f*y,py=L.y+w*19.33*s-u*f*y;int r;{SCRATCH(r=(int)cv_fn_inland(sh,(int)floor(px+.5),(int)floor(py+.5)));}
            if(px>2280&&py<5060){if(-r<quay)quay=-r;}else if(-r<bank){bank=-r;bt=t;be=px;bn=py;}}
        /* Bolte Bridge: the river piers stand 173 m apart on a bearing of 010, each 14 by 12 m at the water. */
        for(int k=-1;k<=1;k++)for(int s=-1;s<=1;s+=2){double cx=1225+.17395*173*k+s*9.3*.98474,cy=4700+.98474*173*k-s*9.3*.17395;double q=ss(a1,a2,(pt){cx,cy},(pt){cx,cy})-4.65-7.7;if(q<pier){pier=q;pt_=t;span=L.y;}}
        double c=hypot(L.x-2338,L.y-5188)-19-14;if(c<away)away=c;}
    double air=0;{SCRATCH(air=13.35);}
    printf("in sight for %d s, at rest at the end: %s\nclosest to Enterprize %.1f m at tick %d (%.0f %.0f), she lies %.0f m to port of Enterprize and Enterprize %.0f m to port of her\nclosest to the container ship %.0f m\nclosest to a bank on passage %.0f m at %d (%.0f %.0f); at her berth %.0f m\nclosest to a pier of Bolte Bridge %.1f m at %d, through the span with its middle at %.0f north; air draught %.1f m under 25 m\nclosest to the ferry %.0f m\nfastest %.1f knots, quickest turn %.1f degrees a second\nat most %d people aboard drawn, %d poses and %d draws in a frame\n",seen/2,at_rest?"yes":"no",own,ot,ox,oy,lat,side,box,bank,bt,be,bn,quay,pier,pt_,span,air,away,fast,turn,people,poses,draws);
    if(own<25||own>42||lat<20||side<20||box<60||bank<25||quay<0||pier<15||fast>6||turn>4||!at_rest||away<20||people<12||people>16||poses>32||draws>72)bad=1;puts(bad?"FAIL":"PASS: Lady Cutler keeps clear of everything, and passes port to port");return bad;}
