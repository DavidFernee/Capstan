/* Nobody walks through a house, a hatch or a mast: every hand aboard, twice a second from the quay to the pier. The one way into the forward house is its
 * companion, by the port door, where fenders and climbing gear are fetched up. */
#include "../web/windward_web.c"
#include <math.h>
#include <stdio.h>
int main(void){v_start();int bad=0,seen=0;double last[8][3]={{0}},fast=0;
    static const double box[5][4]={{-2050,780,850},{130,850,950},{4750,620,850},{-3950,175,175},{2040,180,180}};
    for(int t=0;t<v_read(15);t++){if(t)v_tick(1);if(t%5)continue;int32_t*o=v_compose(0,0,0,600,40000,0);int who=0;
        for(int i=0;i<o[24];i++){int32_t*d=o+25+i*8;if(d[0]<18||d[0]>25||(d[5]&0xffff)!=3)continue;seen++;double x=d[1],z=d[3];int below=fabs(x+2340)<280&&z>0;
            for(int k=below;k<5;k++){double dx=fmax(fabs(x-box[k][0])-box[k][1],0),dz=fmax(fabs(z)-box[k][2],0);if(hypot(dx,dz)<60){if(bad++<12)printf("tick %d: hand %d at %.0f %.0f is in thing %d\n",t,d[0]-18,x,z,k);}}
            int w=d[0]-18;if(last[w][2]){double s=hypot(x-last[w][0],z-last[w][1])/500.;if(s>fast)fast=s;}last[w][0]=x;last[w][1]=z;last[w][2]=1;who++;}}
    printf("%d places looked at; fastest walk %.1f m/s\n%s\n",seen,fast,bad||fast>2.2?"FAIL":"PASS: everybody goes round the houses, the hatch and the masts");return bad||fast>2.2;}
