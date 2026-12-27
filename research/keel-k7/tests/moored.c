/* Nothing under way comes near Alma Doepel where she lies at South Wharf, and she lies clear of the bridge and of the bank.
 * usage: moored   prints the closest approach of each vessel; exits 1 if any is under forty metres, or she is aground or adrift. */
#include "../web/windward_web.c"
#include <math.h>
#include <stdio.h>
static double seg(double e,double n,double a,double b,double c,double d){double x=c-a,y=d-b,t=((e-a)*x+(n-b)*y)/(x*x+y*y);t=t<0?0:t>1?1:t;return hypot(e-a-t*x,n-b-t*y);}
int main(void){
    v_start();int bad=0;double near[4]={1e9,1e9,1e9,1e9},half[4]={12,17,131,16},beam[4]={3,5,16,6};int when[4]={0},pack[4]={5,54,37,38};const char*name[4]={"Enterprize","Lady Cutler","the container ship","her tug"};int seen=0;double E=0,N=0,H=0;
    for(int t=0;t<v_read(15);t+=5){v_tick(5);int32_t*o=v_compose(0,0,0,600,40000,0);
        for(int i=0;i<o[24];i++){int32_t*d=o+25+i*8;if(d[0]==4){seen++;E=d[1]/1000.;N=-d[3]/1000.;H=d[4]*.001*M_PI/180;}}
        if(!seen)continue;double ax=E-cos(H)*27,ay=N+sin(H)*27,bx=E+cos(H)*17,by=N-sin(H)*17;
        for(int i=0;i<o[24];i++){int32_t*d=o+25+i*8;for(int k=0;k<4;k++)if(d[0]==pack[k]){double h=d[4]*.001*M_PI/180,x=d[1]/1000.,y=-d[3]/1000.;for(int q=-4;q<=4;q++){double g=seg(x+cos(h)*half[k]*q/4,y-sin(h)*half[k]*q/4,ax,ay,bx,by)-beam[k]-4;if(g<near[k]){near[k]=g;when[k]=t;}}}}}
    for(int k=0;k<4;k++){printf("%s comes within %.0f m of her at %d\n",name[k],near[k],when[k]);if(near[k]<40)bad=1;}
    /* Her offshore side in deep water, her quay side within two metres of the wall and not through it. */
    void*sh=cv_fn_shore();int out=0,in=0,wall=0;double sx=sin(H),sy=cos(H);SCRATCH(out=(int)cv_fn_inland(sh,(int)lround(E+sx*20),(int)lround(N+sy*20));in=(int)cv_fn_inland(sh,(int)lround(E-sx*3),(int)lround(N-sy*3));wall=(int)cv_fn_inland(sh,(int)lround(E-sx*9),(int)lround(N-sy*9)));
    printf("bank: %d m twenty metres off, %d at her side, %d on the quay\n",out,in,wall);if(!(out<-15&&in<=0&&wall>0))bad=1;
    puts(bad?"FAIL":"PASS: Alma Doepel lies clear at South Wharf");return bad;}
