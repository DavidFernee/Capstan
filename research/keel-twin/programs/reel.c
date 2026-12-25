// Makes the film's frames from the traced pictures: each picture's points, whose distances are known, are carried to where the camera (and the train) has gone.
//   reel_frames TABLE DIR FROM TO   > raw rgb24        TABLE as printed by reel.cap; DIR holds kNN.ppm and dNN.ppm
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
typedef struct { float e[3],r[3],u[3],a[3],f,off; } Cam;
static int W,H,K,A;static float bx0,bx1,bz0,bz1,by0,by1;
static unsigned char *ppm(const char*d,char c,int k){char n[512];snprintf(n,512,"%s/%c%02d.ppm",d,c,k);FILE*f=fopen(n,"rb");int w,h,m;if(!f||fscanf(f,"P6 %d %d %d",&w,&h,&m)!=3||w!=W||h!=H){fprintf(stderr,"bad %s\n",n);exit(3);}fgetc(f);unsigned char*b=malloc(W*H*3);if(fread(b,3,W*H,f)!=(size_t)W*H)exit(3);fclose(f);return b;}
typedef struct { float *p; unsigned char *c; unsigned char *cut; } Key;   // points in the world, colours, which edges are breaks (1 right, 2 down)
static float inv(const float*d,int x,int y){return 1.f/d[y*W+x];}
static int broken(float a,float b,float c,float d){float e=fabsf(b-c);if(e<.02f*fmaxf(b,c))return 0;if(fabsf((c-b)-(b-a))<.25f*e||fabsf((d-c)-(c-b))<.25f*e)return e>.35f*fmaxf(b,c);return 1;}
static Key load(const char*dir,int k,Cam*m){Key q;q.c=ppm(dir,'k',k);unsigned char*g=ppm(dir,'d',k);float*d=malloc(4*W*H);q.p=malloc(12*W*H);q.cut=calloc(W*H,1);
    for(int y=0;y<H;y++)for(int x=0;x<W;x++){int o=y*W+x;int v=g[o*3]<<16|g[o*3+1]<<8|g[o*3+2];d[o]=v?v:2e7f;float s=(x+.5f-W/2.f)/m->f,t=(H/2.f-y-.5f)/m->f;float n[3],l=0;for(int i=0;i<3;i++){n[i]=m->a[i]+m->r[i]*s+m->u[i]*t;l+=n[i]*n[i];}l=sqrtf(l);for(int i=0;i<3;i++)q.p[o*3+i]=m->e[i]+n[i]/l*d[o];
        float*p=q.p+o*3;if(p[0]>bx0+m->off&&p[0]<bx1+m->off&&p[2]>bz0&&p[2]<bz1&&p[1]>by0&&p[1]<by1)q.cut[o]|=8;}
    for(int y=0;y<H;y++)for(int x=0;x<W;x++){int o=y*W+x;if(x+1<W){int a=x?x-1:0,b=x+2<W?x+2:W-1;if(broken(inv(d,a,y),inv(d,x,y),inv(d,x+1,y),inv(d,b,y))||((q.cut[o]^q.cut[o+1])&8&&m->off!=0))q.cut[o]|=1;}if(y+1<H){int a=y?y-1:0,b=y+2<H?y+2:H-1;if(broken(inv(d,x,a),inv(d,x,y),inv(d,x,y+1),inv(d,x,b))||((q.cut[o]^q.cut[o+W])&8&&m->off!=0))q.cut[o]|=2;}}
    free(g);free(d);return q;}
static void spot(float*out,float*zb,float x0,float y0,float x1,float y1,float z,const unsigned char*c){int a=ceilf(x0-.5f),b=ceilf(x1-.5f),e=ceilf(y0-.5f),f=ceilf(y1-.5f);if(a<0)a=0;if(e<0)e=0;if(b>2*W)b=2*W;if(f>2*H)f=2*H;for(int y=e;y<f;y++)for(int x=a;x<b;x++){int o=y*2*W+x;if(z<zb[o]){zb[o]=z;out[o*3]=c[0];out[o*3+1]=c[1];out[o*3+2]=c[2];}}}
static void face(float*out,float*zb,const float*a,const float*b,const float*c,const unsigned char*ca,const unsigned char*cb,const unsigned char*cc){
    float ar=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);if(ar<=1e-6f)return;int x0=ceilf(fminf(a[0],fminf(b[0],c[0]))-.5f),x1=floorf(fmaxf(a[0],fmaxf(b[0],c[0]))-.5f),y0=ceilf(fminf(a[1],fminf(b[1],c[1]))-.5f),y1=floorf(fmaxf(a[1],fmaxf(b[1],c[1]))-.5f);if(x0<0)x0=0;if(y0<0)y0=0;if(x1>=2*W)x1=2*W-1;if(y1>=2*H)y1=2*H-1;
    for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){float px=x+.5f,py=y+.5f;float u=((c[0]-b[0])*(py-b[1])-(c[1]-b[1])*(px-b[0]))/ar,v=((a[0]-c[0])*(py-c[1])-(a[1]-c[1])*(px-c[0]))/ar,w=1-u-v;if(u<-1e-4f||v<-1e-4f||w<-1e-4f)continue;float z=1/(u/a[2]+v/b[2]+w/c[2]);int o=y*2*W+x;if(z<zb[o]){zb[o]=z;for(int i=0;i<3;i++)out[o*3+i]=ca[i]*u+cb[i]*v+cc[i]*w;}}}
static void carry(Key*q,Cam*from,Cam*to,float*out,float*zb,float*s){for(int i=0;i<W*H*4;i++)zb[i]=1e30f;float mv=to->off-from->off;
    for(int o=0;o<W*H;o++){float p[3]={q->p[o*3]+((q->cut[o]&8)?mv:0)-to->e[0],q->p[o*3+1]-to->e[1],q->p[o*3+2]-to->e[2]};float z=p[0]*to->a[0]+p[1]*to->a[1]+p[2]*to->a[2],x=p[0]*to->r[0]+p[1]*to->r[1]+p[2]*to->r[2],y=p[0]*to->u[0]+p[1]*to->u[1]+p[2]*to->u[2];s[o*3+2]=z;if(z<50){s[o*3+2]=-1;continue;}s[o*3]=(x/z*to->f+W/2.f)*2;s[o*3+1]=(H/2.f-y/z*to->f)*2;}
    for(int y=0;y<H;y++)for(int x=0;x<W;x++){int o=y*W+x;float*a=s+o*3;if(a[2]<0)continue;int c=q->cut[o]&3;int torn=c||(x&&q->cut[o-1]&1)||(y&&q->cut[o-W]&2)||!x||!y||x==W-1||y==H-1;if(torn)spot(out,zb,a[0]-1.05f,a[1]-1.05f,a[0]+1.05f,a[1]+1.05f,a[2]*1.01f,q->c+o*3);
        if(x+1<W&&y+1<H&&!c&&!(q->cut[o+1]&2)&&!(q->cut[o+W]&1)){float*b=a+3,*d=a+W*3,*e=d+3;if(b[2]<0||d[2]<0||e[2]<0)continue;const unsigned char*k=q->c+o*3;face(out,zb,a,b,e,k,k+3,k+W*3+3);face(out,zb,a,e,d,k,k+W*3+3,k+W*3);}}}
int main(int n,char**v){if(n<5)return 2;FILE*t=fopen(v[1],"r");if(!t||fscanf(t,"%d %d %d %d %f %f %f %f %f %f",&W,&H,&K,&A,&bx0,&bx1,&bz0,&bz1,&by0,&by1)!=10)return 3;int all=(K-1)*A+1;Cam*c=calloc(all,sizeof(Cam));for(int i=0;i<all;i++){float*q=(float*)&c[i];for(int k=0;k<14;k++)if(fscanf(t,"%f",q+k)!=1)return 3;for(int k=3;k<12;k++)q[k]/=1048576;}
    int from=atoi(v[3]),to=atoi(v[4]);if(to>all)to=all;float*ia=malloc(W*H*48),*ib=malloc(W*H*48),*za=malloc(W*H*16),*zb=malloc(W*H*16),*s=malloc(W*H*12);unsigned char*o=malloc(W*H*3);int have=-1;Key a,b;
    for(int f=from;f<to;f++){int k=f/A;if(k>K-2)k=K-2;if(k!=have){if(have>=0){free(a.p);free(a.c);free(a.cut);}if(have==k-1&&have>=0)a=b;else a=load(v[2],k,&c[k*A]);b=load(v[2],k+1,&c[(k+1)*A]);have=k;}
        float w=(float)(f-k*A)/A;w=w*w*(3-2*w);carry(&a,&c[k*A],&c[f],ia,za,s);carry(&b,&c[(k+1)*A],&c[f],ib,zb,s);
        for(int i=0;i<W*H*4;i++){float x=w;if(za[i]>1e29f&&zb[i]>1e29f){int j=i;while(j>0&&za[j]>1e29f&&j%(2*W))j--;ia[i*3]=ia[j*3];ia[i*3+1]=ia[j*3+1];ia[i*3+2]=ia[j*3+2];za[i]=za[j]>1e29f?1e7f:za[j];x=0;}else if(za[i]>1e29f)x=1;else if(zb[i]>1e29f)x=0;else if(za[i]<zb[i]*.93f)x=0;else if(zb[i]<za[i]*.93f)x=1;for(int q=0;q<3;q++)ia[i*3+q]+=(ib[i*3+q]-ia[i*3+q])*x;}
        for(int y=0;y<H;y++)for(int x=0;x<W;x++)for(int q=0;q<3;q++){int i=(y*2*W*2+x*2)*3+q;o[(y*W+x)*3+q]=(ia[i]+ia[i+3]+ia[i+2*W*3]+ia[i+2*W*3+3])/4+.5f;}
        fwrite(o,3,W*H,stdout);}
    return 0;}
