/* Nobody aboard goes through anything: every bone of the crew, as thick as the flesh that is on it at its thinnest, against the ship as she is drawn
 * (planking, rails, deckhouses, spars, shrouds), against the coils by her posts, the fenders, and against everybody else, all through the voyage.
 * usage: apart [STEP]   ticks between looks, 2 unless it is given; prints each meeting and exits 1 if there is one. FROM, TO: only between these ticks. SHOW=N: also the bones of hand N and the fenders at each look. LIST=1: and the triangle of the ship that was met. */
#include "../web/windward_web.c"
#include "../host/k7.h"
#include <math.h>
#include <string.h>
typedef struct{double x,y,z;}pt;typedef struct{pt a,b;double r;int part;}rod;typedef struct{pt a,b,c;}tri;
static pt sub(pt a,pt b){return(pt){a.x-b.x,a.y-b.y,a.z-b.z};}static double dot(pt a,pt b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static pt along(pt a,pt b,double t){return(pt){a.x+(b.x-a.x)*t,a.y+(b.y-a.y)*t,a.z+(b.z-a.z)*t};}
static double unit(double t){return t<0?0:t>1?1:t;}
static double rods(pt p,pt q,pt a,pt b){pt u=sub(q,p),v=sub(b,a),w=sub(p,a);double A=dot(u,u)+1e-9,E=dot(v,v)+1e-9,f=dot(v,w),c=dot(u,w),B=dot(u,v),d=A*E-B*B,s=d>1e-6?unit((B*f-c*E)/d):0,t=(B*s+f)/E;
    if(t<0){t=0;s=unit(-c/A);}else if(t>1){t=1;s=unit((B-c)/A);}pt m=sub(along(p,q,s),along(a,b,t));return sqrt(dot(m,m));}
static pt cross(pt a,pt b){return(pt){a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
static int over(pt p,const tri*t,double*h){pt n=cross(sub(t->b,t->a),sub(t->c,t->a));double l=sqrt(dot(n,n));if(l<1)return 0;*h=dot(sub(p,t->a),n)/l;return dot(cross(sub(t->b,t->a),sub(p,t->a)),n)>=0&&dot(cross(sub(t->c,t->b),sub(p,t->b)),n)>=0&&dot(cross(sub(t->a,t->c),sub(p,t->c)),n)>=0;}
static double to_tri(pt p,pt q,const tri*t){pt n=cross(sub(t->b,t->a),sub(t->c,t->a));double u=dot(sub(p,t->a),n),v=dot(sub(q,t->a),n),h,best=1e9;if(u*v<=0&&u!=v){pt x=along(p,q,u/(u-v));if(over(x,t,&h))return 0;}
    if(over(p,t,&h)&&fabs(h)<best)best=fabs(h);if(over(q,t,&h)&&fabs(h)<best)best=fabs(h);double e=rods(p,q,t->a,t->b);if(e<best)best=e;e=rods(p,q,t->b,t->c);if(e<best)best=e;e=rods(p,q,t->c,t->a);return e<best?e:best;}
#define C 250
#define NX 90
#define NY 60
#define NZ 28
static tri*T;static int nt;static int*cell[NX*NY*NZ],many[NX*NY*NZ],*seen,look_;
static int in(double v,int n,double o){int i=(int)floor((v-o)/C);return i<0?0:i>=n?n-1:i;}
#define OX -11000
#define OY -500
#define OZ -3500
static void hold(int i){tri*t=T+i;double l[3]={fmin(t->a.x,fmin(t->b.x,t->c.x)),fmin(t->a.y,fmin(t->b.y,t->c.y)),fmin(t->a.z,fmin(t->b.z,t->c.z))},h[3]={fmax(t->a.x,fmax(t->b.x,t->c.x)),fmax(t->a.y,fmax(t->b.y,t->c.y)),fmax(t->a.z,fmax(t->b.z,t->c.z))};
    if(l[1]>OY+C*NY)return;for(int x=in(l[0],NX,OX);x<=in(h[0],NX,OX);x++)for(int y=in(l[1],NY,OY);y<=in(h[1],NY,OY);y++)for(int z=in(l[2],NZ,OZ);z<=in(h[2],NZ,OZ);z++){int k=(x*NY+y)*NZ+z;if(!(many[k]&(many[k]-1)))cell[k]=realloc(cell[k],sizeof(int)*(many[k]?many[k]*2:1));cell[k][many[k]++]=i;}}
static int ship(const char*f){FILE*q=fopen(f,"rb");if(!q)return 0;fseek(q,0,2);long n=ftell(q);rewind(q);uint8_t*b=malloc(n);if(fread(b,1,n,q)!=(size_t)n)return 0;fclose(q);k7_pack k;if(k7_admit(b,n,&k))return 0;T=malloc(sizeof(tri)*(k.ni/3));
    for(uint32_t m=0;m<k.nmesh;m++){uint16_t*x=(uint16_t*)(b+k.mesh[m].ioff);for(uint32_t i=0;i+2<k.mesh[m].ni;i+=3){pt p[3];for(int j=0;j<3;j++){int32_t*v=(int32_t*)(b+k.mesh[m].voff+x[i+j]*24ul);p[j]=(pt){v[0],v[1],v[2]};}T[nt]=(tri){p[0],p[1],p[2]};hold(nt++);}}seen=calloc(nt,sizeof(int));return 1;}
/* The nearest of the ship to a rod, or its own thickness if nothing is within that; where: the triangle. */
static double nearest(rod r,int*where){double best=r.r;look_++;for(int x=in(fmin(r.a.x,r.b.x)-r.r,NX,OX);x<=in(fmax(r.a.x,r.b.x)+r.r,NX,OX);x++)for(int y=in(fmin(r.a.y,r.b.y)-r.r,NY,OY);y<=in(fmax(r.a.y,r.b.y)+r.r,NY,OY);y++)for(int z=in(fmin(r.a.z,r.b.z)-r.r,NZ,OZ);z<=in(fmax(r.a.z,r.b.z)+r.r,NZ,OZ);z++){int k=(x*NY+y)*NZ+z;
        for(int i=0;i<many[k];i++){int t=cell[k][i];if(seen[t]==look_)continue;seen[t]=look_;double d=to_tri(r.a,r.b,T+t);if(d<best){best=d;*where=t;}}}return best;}
static const char*PART[]={"trunk","neck","head","left upper arm","left forearm","right upper arm","right forearm","left thigh","left shin","right thigh","right shin"};
static const int ENDS[11][3]={{0,1,95},{1,2,55},{2,2,80},{3,4,36},{4,5,28},{6,7,36},{7,8,28},{9,10,58},{10,11,38},{13,14,58},{14,15,38}};
#define PARTS 11
#define INBOARD 895 /* COIL_IN */
#define COILED 296 /* its outermost turn, from its middle */
#define GIVES 20 /* a fender is full of air, and is carried hugged */
#define SQUEEZED 25 /* and gives a little more where it goes out between two ropes that are hardly wider apart than it is */
static int body(int who,rod*o){long k[5];for(int i=0;i<5;i++)k[i]=cv_fn_voyage_hand(V,who,0,i);if(!k[0])return 0;double a=k[4]*M_PI/180000,c=cos(a),s=sin(a);pt j[18];
    for(int i=0;i<18;i++){double q[3];for(int m=0;m<3;m++)q[m]=cap_list_get(V->cv_f_joint,who*54+i*3+m,0).i;j[i]=(pt){k[1]+q[0]*c-q[2]*s,k[2]+q[1],k[3]+q[0]*s+q[2]*c};}
    for(int i=0;i<PARTS;i++)o[i]=(rod){j[ENDS[i][0]],j[ENDS[i][1]],ENDS[i][2],i};return 1;}
static int a_fender(pt m,double a,rod*fen,int nf){fen[nf++]=(rod){{m.x,m.y-732*cos(a),m.z+732*sin(a)},{m.x,m.y-1325*cos(a),m.z+1325*sin(a)},180,0};fen[nf++]=(rod){{m.x,m.y-470*cos(a),m.z+470*sin(a)},{m.x,m.y-732*cos(a),m.z+732*sin(a)},60,0};return nf;}
int main(int c,char**v){
    int step=c>1?atoi(v[1]):2,all=!!getenv("LIST"),bad=0;if(!ship("build/hullrig.k7")){puts("no hullrig pack");return 2;}v_start();int crew;SCRATCH(crew=(int)cv_fn_voyage_crew(V));static int last[16][40],from[16][40],kind_[16][40];static double worst[16][40];static pt spot[16][40];static int what[16][40];memset(last,-1,sizeof last);
    /* columns: 0 the ship, 1 the fenders, 2 on: another */
    int first=getenv("FROM")?atoi(getenv("FROM")):0,end=getenv("TO")?atoi(getenv("TO")):v_read(15);
    double boxed=0;int played=0;
    for(int t=0;t<end;t+=step){v_tick(step);if(t<first)continue;static rod b[16][PARTS];int here[16]={0};int32_t*o=v_compose(0,0,0,0,0,0);rod fen[32];int nf=0;for(int i=0;i<o[24];i++){int32_t*d=o+25+i*8;if(d[0]==15)nf=a_fender((pt){d[1],d[2],d[3]},-d[7]*M_PI/180000,fen,nf);
            /* the six that hang alongside, once they are drawn as one: where the pack has them, after its two boards */
            if(!strcmp(cv_fn_stage_name(d[0]),"hanging"))for(int k=0;k<6;k++){double h[3];for(int m=0;m<3;m++)h[m]=cap_list_get(cv_g_HANGS,8+k*3+m,0).i;nf=a_fender((pt){h[0],h[1]+450,h[2]},0,fen,nf);}}
        /* a fender on its way out: between two ropes, over the rail and under the sheer pole. Not once it hangs, for then it is meant to touch her side */
        for(int f=0;f<nf;f++)if(fabs(fen[f].a.x)<4500&&(fen[f].a.z<2350||fen[f].b.y>2330)){rod r=fen[f];r.r-=GIVES;int k=0;double d=r.r-nearest(r,&k);static int told[32];if(d>SQUEEZED&&t-told[f]>step*5){printf("%d: a fender %.0f mm into the ship at %.0f,%.0f,%.0f\n",t,d,r.a.x,(r.a.y+r.b.y)/2,r.a.z);if(all){tri*q=T+k;printf("    %.0f,%.0f,%.0f  %.0f,%.0f,%.0f  %.0f,%.0f,%.0f\n",q->a.x,q->a.y,q->a.z,q->b.x,q->b.y,q->b.z,q->c.x,q->c.y,q->c.z);}bad++;}if(d>SQUEEZED)told[f]=t;}
        size_t was=cap_used;V->cv_f_touched_at=-1;for(int i=0;i<crew;i++)here[i]=body(i,b[i]);
        /* the concertina: its two ends as they are drawn, against whoever plays it but for their arms, everybody else, and the ship. It lies on a thigh, which gives */
        for(int i=0;i<o[24];i++){int32_t*d=o+25+i*8;if(strcmp(cv_fn_stage_name(d[0]),"concertina"))continue;played++;int32_t*m=o+794+((d[5]>>16)-1)*211;double y=d[4]*M_PI/180000,cy=cos(y),sy=sin(y);
            for(int e=0;e<2;e++,m+=12){double z=e?-1:1;pt q[2];for(int k=0;k<2;k++){double w=z*(75+33*k),l[3];for(int r=0;r<3;r++)l[r]=m[r*4+2]*w/16384+m[r*4+3];q[k]=(pt){d[1]+l[0]*cy-l[2]*sy,d[2]+l[1],d[3]+l[0]*sy+l[2]*cy};}rod box={q[0],q[1],72,0};double deep=0;const char*n="";int k=0;
                double g=box.r-nearest(box,&k);if(g>deep){deep=g;n="the ship";}for(int w=0;w<crew;w++)if(here[w])for(int p=0;p<PARTS;p++){if(w==(int)cv_g_PIPER&&p>2&&p<7)continue;g=box.r+b[w][p].r-GIVES-rods(box.a,box.b,b[w][p].a,b[w][p].b);if(g>deep){deep=g;n=PART[p];}}
                if(deep>boxed){boxed=deep;printf("%d: an end of the concertina %.0f mm into %s\n",t,deep,n);}}}
        /* the coils beside her two mooring posts, as they are drawn: nobody stands in one. It is COILED across from there */
        for(int i=0;i<o[24];i++){int32_t*d=o+25+i*8;if(strcmp(cv_fn_stage_name(d[0]),"coil"))continue;double y=d[4]*M_PI/180000,x=d[1]-sin(y)*INBOARD,z=d[3]+cos(y)*INBOARD;
            for(int w=0;w<crew;w++)if(here[w])for(int p=8;p<PARTS;p+=2){pt a=b[w][p].b;double deep=COILED+b[w][p].r-hypot(a.x-x,a.z-z);static int in_[16];static double most[16];if(a.y>d[2]+300||deep<=GIVES)continue;
                if(!in_[w]||t-in_[w]>step*5||deep>most[w]+60){if(t-in_[w]>step*5)most[w]=0;printf("%d: hand %d, %s %.0f mm into the coil at %.0f,%.0f\n",t,w,PART[p],deep,x,z);bad++;most[w]=deep;}in_[w]=t;}}
if(getenv("SHOW")){int i=atoi(getenv("SHOW"));printf("%d\n",t);for(int p=0;p<PARTS;p++)printf("  %s %.0f,%.0f,%.0f to %.0f,%.0f,%.0f\n",PART[p],b[i][p].a.x,b[i][p].a.y,b[i][p].a.z,b[i][p].b.x,b[i][p].b.y,b[i][p].b.z);for(int f=0;f<nf;f++)printf("  fender %.0f,%.0f,%.0f to %.0f,%.0f,%.0f\n",fen[f].a.x,fen[f].a.y,fen[f].a.z,fen[f].b.x,fen[f].b.y,fen[f].b.z);}V->cv_f_touched_at=-1;cap_used=was;
        for(int i=0;i<crew;i++)if(here[i])for(int g=0;g<2+crew;g++){if(g>=2&&(g-2<=i||!here[g-2]))continue;double deep=0;int at=0,tk=0;pt w={0};
            for(int p=0;p<PARTS;p++){rod r=b[i][p];if(g==0){int k=0;double d=r.r-nearest(r,&k);if(d>deep){deep=d;at=p;tk=k;w=r.a;w.x=(r.a.x+r.b.x)/2;w.y=(r.a.y+r.b.y)/2;w.z=(r.a.z+r.b.z)/2;}}else if(g==1){for(int f=0;f<nf;f++){double d=r.r+fen[f].r-GIVES-rods(r.a,r.b,fen[f].a,fen[f].b);if(d>deep){deep=d;at=p;w=fen[f].a;}}}
                else for(int q=0;q<PARTS;q++){rod e=b[g-2][q];double d=r.r+e.r-rods(r.a,r.b,e.a,e.b);if(d>deep){deep=d;at=p*100+q;w=r.a;}}}
            int on=deep>18;if(on){if(last[i][g]<0||t-last[i][g]>step*5){from[i][g]=t;worst[i][g]=0;}last[i][g]=t;if(deep>worst[i][g]){worst[i][g]=deep;kind_[i][g]=at;spot[i][g]=w;what[i][g]=tk;}}
            if(last[i][g]>=0&&(t-last[i][g]>step*5||t+step>=end)){bad++;int k;SCRATCH(k=(int)cv_fn_voyage_hand(V,i,0,7));char n[80];if(g>1)snprintf(n,80,"%s of hand %d",PART[kind_[i][g]%100],g-2);else strcpy(n,g?"a fender":"the ship");
                printf("%d to %d: hand %d (%d), %s %.0f mm into %s at %.0f,%.0f,%.0f\n",from[i][g],last[i][g],i,k,PART[g>1?kind_[i][g]/100:kind_[i][g]],worst[i][g],n,spot[i][g].x,spot[i][g].y,spot[i][g].z);if(!g&&all){tri*q=T+what[i][g];printf("    %.0f,%.0f,%.0f  %.0f,%.0f,%.0f  %.0f,%.0f,%.0f\n",q->a.x,q->a.y,q->a.z,q->b.x,q->b.y,q->b.z,q->c.x,q->c.y,q->c.z);}last[i][g]=-1;}}
    }
    if(boxed>18)bad++;printf("%d triangles; %s\n",nt,bad?"FAIL":"PASS: nobody goes through anything");return bad>0;
}
