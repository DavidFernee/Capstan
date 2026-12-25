/* The river's shore, and what lies along it, against everything that moves on it, over the whole voyage.
 * Nothing under way touches the shore, a rock wall standing in the water, a jetty or a ship alongside; no wall or ship alongside stands ashore; and the
 * coast does not cross itself from the river to the beach.
 * usage: river   prints the closest approaches; exits 1 if any is under its limit */
#include "../web/windward_web.c"
#include <math.h>
#include <stdio.h>
static double seg(double e,double n,double a,double b,double c,double d){double x=c-a,y=d-b,l=x*x+y*y,t=l?((e-a)*x+(n-b)*y)/l:0;t=t<0?0:t>1?1:t;return hypot(e-a-t*x,n-b-t*y);}
static double side(const double*p,const double*q,const double*r){return (q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0]);}
#define TAKE(name,call) static int name[4096];static int name##_n;static void take_##name(void){SCRATCH(CapList*l=call;name##_n=(int)l->len;for(int i=0;i<name##_n&&i<4096;i++)name[i]=(int)l->items[i].i);}
TAKE(coast,cv_fn_coast_points())TAKE(wall,cv_fn_wall_points())TAKE(ship,cv_fn_river_ships())TAKE(deck,cv_fn_river_decks())TAKE(pad,cv_fn_river_pads())TAKE(tug,cv_fn_river_tugs())
int main(void){
    v_start();take_coast();take_wall();take_ship();take_deck();take_pad();take_tug();void*sh=cv_fn_shore();int bad=0;
    const char*name[4]={"Enterprize","Lady Cutler","the container ship","her tug"};int pack[4]={5,54,37,38};double half[4]={12,17,131,16},beam[4]={3,5,16,6};double w[4],s[4],b[4];int wt[4]={0},st[4]={0},bt[4]={0};for(int k=0;k<4;k++)w[k]=s[k]=b[k]=1e9;
    for(int at=0;at<wall_n;at+=1+wall[at]*2)for(int i=0;i<wall[at];i++){int r;SCRATCH(r=(int)cv_fn_inland(sh,wall[at+1+i*2],wall[at+2+i*2]));if(r>16){printf("a wall is %d m ashore at %d %d\n",r,wall[at+1+i*2],wall[at+2+i*2]);bad=1;}}
    for(int i=0;i<ship_n;i+=5){double a=ship[i+2]*M_PI/2048;for(int q=-9;q<=9;q+=3){int r;SCRATCH(r=(int)cv_fn_inland(sh,(int)(ship[i]+cos(a)*ship[i+3]*q/9.),(int)(ship[i+1]-sin(a)*ship[i+3]*q/9.)));if(r>-3){printf("the ship alongside at %d %d is ashore by %d\n",ship[i],ship[i+1],r);bad=1;break;}}}
    int from,to;SCRATCH(from=(int)cv_fn_coast_part(2);to=(int)cv_fn_coast_part(7));
    for(int i=from;i<to-1;i++)for(int j=i+2;j<to-1;j++){double p[4][2];for(int k=0;k<4;k++){int q=k<2?i+k:j+k-2;p[k][0]=coast[q*2];p[k][1]=coast[q*2+1];}if(side(p[0],p[1],p[2])*side(p[0],p[1],p[3])<0&&side(p[2],p[3],p[0])*side(p[2],p[3],p[1])<0){printf("the coast crosses itself at %.0f %.0f\n",p[0][0],p[0][1]);bad=1;}}
    // The ferry laid up at Nelson Pier (capstan/spirit.cap), the pier, and the dolphin off its end, against everybody under way, the sailing boats too.
    double laid=1e9;int lt=0;
    for(int t=0;t<v_read(15);t+=20){v_tick(20);int32_t*o=v_compose(0,0,0,600,40000,0);
        for(int i=0;i<o[24];i++){int32_t*d=o+25+i*8;int p=d[0];if(p!=5&&p!=54&&p!=37&&p!=38&&p!=10&&p!=11&&p!=69&&p!=72)continue;double l=p==37?131:16,h=d[4]*.001*M_PI/180;
            for(int q=-4;q<=4;q++){double e=d[1]/1000.+cos(h)*l*q/4,n=-d[3]/1000.-sin(h)*l*q/4,g=fmin(seg(e,n,-591.4,15.7,-467.3,165.2)-12.5,seg(e,n,-580,-6,-432.4,171.6)-9);if(g<laid){laid=g;lt=t;}}}
        for(int i=0;i<o[24];i++){int32_t*d=o+25+i*8;for(int k=0;k<4;k++)if(d[0]==pack[k]){double h=d[4]*.001*M_PI/180,x=d[1]/1000.,y=-d[3]/1000.;
            for(int q=-4;q<=4;q++){double e=x+cos(h)*half[k]*q/4,n=y-sin(h)*half[k]*q/4;if(n<1240)continue;
                for(int at=0;at<wall_n;at+=1+wall[at]*2)for(int j=0;j<wall[at]-1;j++){int*c=wall+at+1+j*2;double g=seg(e,n,c[0],c[1],c[2],c[3])-beam[k]-8;if(g<w[k]){w[k]=g;wt[k]=t;}}
                for(int j=0;j<deck_n;j+=6){double g=seg(e,n,deck[j],deck[j+1],deck[j+2],deck[j+3])-beam[k]-deck[j+4]/10.;if(g<w[k]){w[k]=g;wt[k]=t;}}
                for(int j=0;j<pad_n;j+=3){double g=hypot(e-pad[j],n-pad[j+1])-beam[k]-pad[j+2]/7.;if(g<w[k]){w[k]=g;wt[k]=t;}}
                for(int j=0;j<tug_n;j+=3){double g=hypot(e-tug[j],n-tug[j+1])-beam[k]-16;if(g<s[k]){s[k]=g;st[k]=t;}}
                for(int j=0;j<ship_n;j+=5){double a=ship[j+2]*M_PI/2048,u=cos(a)*ship[j+3],v=-sin(a)*ship[j+3];double g=seg(e,n,ship[j]-u,ship[j+1]-v,ship[j]+u,ship[j+1]+v)-beam[k]-16;if(g<s[k]){s[k]=g;st[k]=t;}}
                if(t%100==0&&n<4600){int r;SCRATCH(r=(int)cv_fn_inland(sh,(int)e,(int)n));if(-r-beam[k]<b[k]){b[k]=-r-beam[k];bt[k]=t;}}}}}}
    for(int k=0;k<4;k++){if(w[k]>1e8)continue;printf("%s: %.0f m from a wall or a jetty at %d, %.0f m from a ship alongside at %d, %.0f m from the bank below the docks at %d\n",name[k],w[k],wt[k],s[k],st[k],b[k],bt[k]);if(w[k]<25||s[k]<25||b[k]<20)bad=1;}
    printf("the ferry at Nelson Pier: nobody under way within %.0f m, at %d\n",laid,lt);if(laid<60)bad=1;
    puts(bad?"FAIL":"PASS: the river is clear for all that sails on it");return bad;}
