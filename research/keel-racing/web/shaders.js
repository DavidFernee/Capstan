// Keel racing, the page: how things look. A little after three on a clear afternoon in early November: the sun is high in the north-west.
'use strict';
const LIGHT = `
uniform vec3 eye,sun;uniform sampler2DShadow wideShade,nearShade;uniform mat4 wideAt,nearAt;uniform float time;
float hash(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float noise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){float s=0.,a=.5;for(int i=0;i<4;i++){s+=a*noise(p);p=p*2.03+7.1;a*=.5;}return s;}
vec3 sky(vec3 d){
  float h=max(d.y,0.);
  vec3 c=mix(vec3(.66,.79,.92),vec3(.12,.30,.68),pow(h,.55));
  float s=max(dot(d,sun),0.);
  c+=vec3(1.,.82,.60)*(pow(s,8.)*.10+pow(s,1200.)*6.);
  if(d.y>.015){
    vec2 q=d.xz/(d.y+.14)*1.1;
    float k=smoothstep(.50,.86,fbm(q+3.))*smoothstep(.015,.16,d.y);
    c=mix(c,vec3(1.04,1.02,1.),k*.75);
  }
  return c;
}
float shade(vec3 p,vec3 n){
  float far_=1.;
  vec3 w=(wideAt*vec4(p+n*.25,1.)).xyz*.5+.5;
  if(all(greaterThan(w,vec3(.003)))&&all(lessThan(w,vec3(.997)))){
    far_=0.;
    for(int i=0;i<4;i++)far_+=texture(wideShade,w+vec3(vec2(i&1,i>>1)-.5,0.)*vec3(.0005)-vec3(0,0,.0012));
    far_*=.25;
  }
  vec3 q=(nearAt*vec4(p+n*.014,1.)).xyz*.5+.5;
  if(all(greaterThan(q,vec3(.01)))&&all(lessThan(q,vec3(.99)))){
    float s=0.;
    for(int i=0;i<4;i++)s+=texture(nearShade,q+vec3(vec2(i&1,i>>1)-.5,0.)*vec3(.0009)-vec3(0,0,.0007));
    far_=min(far_,s*.25);
  }
  return far_;
}
const vec3 SUNLIGHT=vec3(3.5,3.2,2.75);
vec3 around(vec3 n){return mix(vec3(.27,.30,.20),vec3(.52,.64,.84),n.y*.5+.5);}
vec3 lit(vec3 c,vec3 n,vec3 v,float sh,float gloss,float spec){
  float d=max(dot(n,sun),0.)*sh;
  vec3 h=normalize(sun+v);
  float s=pow(max(dot(n,h),0.),gloss)*spec*sh*(gloss+8.)*.04;
  float f=pow(1.-max(dot(n,v),0.),5.);
  return c*(around(n)*.62+SUNLIGHT*d*.80)+vec3(1.,.95,.86)*s*2.4+sky(reflect(-v,n))*f*spec*.5;
}
vec3 seen(vec3 c,vec3 p){
  float d=distance(p,eye);
  c=mix(c,vec3(.64,.75,.87),1.-exp(-d*.000135));
  c*=.88;
  c=clamp((c*(2.51*c+.03))/(c*(2.43*c+.59)+.14),0.,1.);
  return pow(c,vec3(1./2.2));
}
vec3 open(vec2 q){vec3 n=vec3(q,1.-abs(q.x)-abs(q.y));if(n.z<0.)n.xy=(1.-abs(n.yx))*vec2(n.x<0.?-1.:1.,n.y<0.?-1.:1.);return normalize(n);}
`;
const DARK_FS = `void main(){}`;

// ---- the ground: flat sheets, laid one on another in the order they come ----
const GROUND_VS = `in vec4 pos;in float uv;uniform mat4 view;out vec3 P;out vec2 U;flat out int K;
void main(){P=vec3(pos.x,0.,pos.y);U=pos.zw;K=int(uv+.5);gl_Position=view*vec4(P,1.);}`;
const GROUND_FS = LIGHT + `in vec3 P;in vec2 U;flat in int K;out vec4 o;
void main(){
  vec3 v=normalize(eye-P),n=vec3(0,1,0),c;float d=distance(eye,P);
  float near_=1.-smoothstep(10.,70.,d),mid=1.-smoothstep(60.,420.,d),spec=.02,gloss=12.;
  float big=fbm(P.xz*.021),some=fbm(P.xz*.31),fine=mix(.5,fbm(P.xz*5.3),mid);
  if(K==6){                                     // the track: thick turf, mown to and fro, worn a little along the rail
    c=mix(vec3(.040,.082,.018),vec3(.070,.116,.028),big*.7+some*.3);
    float band=sin(U.x*.314)*.5+.5;band=smoothstep(.35,.65,band);
    float to=mix(-1.,1.,band)*dot(normalize(v.xz+1e-4),vec2(.965,-.262));
    c*=1.+.13*to*smoothstep(900.,60.,d);
    c=mix(c,vec3(.092,.110,.042),.45*smoothstep(3.2,.4,U.y)*smoothstep(-.3,.4,U.y)*(.6+.4*some));
    c*=.72+.56*fine;
    float px=length(fwidth(P.xz)),blade=noise(mat2(.8,.6,-.6,.8)*P.xz*vec2(43.,21.))*noise(mat2(.28,.96,-.96,.28)*P.xz*vec2(71.,37.));
    c*=mix(1.,.55+1.8*blade,near_*(1.-smoothstep(.006,.03,px)));
    n=normalize(vec3((noise(P.xz*23.)-.5)*.5*near_,1.,(noise(P.zx*23.+9.)-.5)*.5*near_));
  }
  else if(K==7){c=mix(vec3(.048,.094,.022),vec3(.074,.128,.034),some);float s=step(.5,fract(P.x*.21-P.z*.057));c*=.94+.12*s*mid;c*=.78+.44*fine;}
  else if(K==4){c=mix(vec3(.066,.098,.030),vec3(.118,.132,.054),big*.8+some*.4);c*=.72+.56*fine;}
  else if(K==1){c=mix(vec3(.080,.125,.035),vec3(.175,.180,.080),big*1.1);c*=.75+.5*fine;}
  else if(K==2){c=vec3(.105,.106,.110)*(.8+.4*fine);}
  else if(K==9){c=vec3(.17,.15,.13)*(.7+.6*fine);}
  else if(K==5){c=vec3(.42,.33,.22)*(.82+.36*fine);}
  else if(K==8){vec2 b=P.xz/vec2(.9,.6);c=vec3(.40,.375,.335)*(.88+.24*some)*(1.-.18*near_*smoothstep(.08,.0,min(fract(b.x),fract(b.y))));}
  else if(K==3){
    vec2 q=P.xz*.35+time*.12;vec2 g=vec2(noise(q+.1)-noise(q-.1),noise(q.yx+.1)-noise(q.yx-.1))*.12*mid;
    n=normalize(vec3(g.x,1.,g.y));vec3 r=reflect(-v,n);r.y=abs(r.y);float f=.04+.9*pow(1.-max(dot(n,v),0.),5.);
    o=vec4(seen(mix(vec3(.055,.060,.035),sky(r)*.85,f),P),1.);return;
  }
  else{c=mix(vec3(.165,.165,.125),vec3(.105,.125,.068),smoothstep(.35,.65,fbm(P.xz*.012)));c*=.8+.4*fbm(P.xz*.09);}
  float sh=shade(P,vec3(0,1,0));
  o=vec4(seen(lit(c,n,v,sh,gloss,spec),P),1.);
}`;

// ---- what is built ----
const SOLID_VS = `in vec3 pos;in vec4 nor,col;in vec2 uv;uniform mat4 view,model;out vec3 P,N;out vec2 U;out vec4 C;
void main(){vec4 p=model*vec4(pos,1.);P=p.xyz;N=mat3(model)*nor.xyz;U=uv*.02;C=vec4(col.rgb,nor.w*127.);gl_Position=view*p;}`;
const SOLID_FS = LIGHT + `in vec3 P,N;in vec2 U;in vec4 C;out vec4 o;uniform sampler2D screen;
void main(){
  int k=int(C.a+.5);vec3 v=normalize(eye-P),n=normalize(N);if(dot(n,v)<0.)n=-n;
  vec3 c=pow(C.rgb,vec3(2.2));float gloss=18.,spec=.06,d=distance(eye,P);
  float px=max(fwidth(U.x),fwidth(U.y)),fine=1.-smoothstep(.02,.12,px),mid=1.-smoothstep(.12,.9,px);
  float sh=shade(P,n);
  c*=.95+.10*fbm(U*.8+P.xz*.1);
  if(k==2){c*=.90+.18*fbm(U*3.)*fine;}
  else if(k==3){                                // glass: what is behind it, and the sky
    vec3 r=reflect(-v,n);r.y=abs(r.y);
    float f=.10+.9*pow(1.-max(dot(n,v),0.),4.);
    vec3 e=mix(sky(r),vec3(.10,.14,.07),smoothstep(.12,.02,r.y));
    vec3 in_=c*.20+vec3(.035,.034,.028)*(1.+step(.6,hash(floor(U/vec2(1.5,3.))))*1.5*mid);
    float s=pow(max(dot(r,sun),0.),700.)*4.*sh;
    o=vec4(seen(mix(in_,e*.9,f+.10)+s,P),1.);return;
  }
  else if(k==4){                                // seats, one beside another
    float a=fract(U.x/.52);c*=mix(.72,(.55+.65*smoothstep(.0,.10,a)*smoothstep(1.,.90,a)),fine);spec=.10;
  }
  else if(k==5){c*=1.02;spec=.10;gloss=30.;}
  else if(k==6||k==13){spec=.22;gloss=40.;}
  else if(k==7){o=vec4(seen(c*(around(n)*.35+SUNLIGHT*max(dot(n,sun),0.)*sh*.45)+c*sky(reflect(-v,n))*1.1+c*pow(max(dot(n,normalize(sun+v)),0.),60.)*9.*sh,P),1.);return;}
  else if(k==8||k==15){float g=noise(P.xz*9.+P.y*11.)*noise(P.zx*17.-P.y*7.);c=mix(vec3(.030,.066,.016),vec3(.085,.150,.035),g*1.6)*(.6+.8*g);n=normalize(n+vec3(g-.3,.3,noise(P.zy*13.)-.5)*.7);}
  else if(k==9){                                // roses: blooms over leaves
    vec2 q=vec2(U.x,U.y+P.y)*11.;if(n.y>.6)q=P.xz*11.;q+=.35*vec2(noise(q*.7),noise(q*.7+9.));
    vec2 i=floor(q);float r=length(fract(q)-.5-.25*(vec2(hash(i),hash(i+3.))-.5));
    float bloom=step(hash(i+9.),.42)*smoothstep(.20+.24*hash(i+2.),.10+.2*hash(i+2.),r);
    vec3 leaf=vec3(.045,.085,.022)*(.6+.9*noise(q*3.));
    c=mix(mix(leaf,c,.26),mix(leaf,c*(1.15-.9*r),bloom),mid);
    n=normalize(n+vec3(hash(i)-.5,.2,hash(i+5.)-.5)*.6);
  }
  else if(k==10){float t=max(dot(-n,sun),0.)*.35*sh;c*=.95;o=vec4(seen(lit(c,n,v,sh,10.,.02)+c*SUNLIGHT*t,P),1.);return;}
  else if(k==11){c*=.9+.2*fbm(P.xz*1.7);}
  else if(k==12){vec3 s=texture(screen,vec2(1.-U.x/18.,U.y/10.2)).rgb;o=vec4(mix(s,s*(.75+.5*fract(U.y*18.)),fine*.4)*.92,1.);return;}
  else if(k==14){o=vec4(seen(c*(.9+.35*hash(floor(U*vec2(.7,.3)))),P),1.);return;}
  else if(k==20){                               // houses and sheds: windows
    vec2 b=U/vec2(3.2,3.1),f=fract(b);float w=step(.30,f.x)*step(f.x,.68)*step(.32,f.y)*step(f.y,.74)*step(.12,hash(floor(b)));
    c=mix(c,vec3(.05,.065,.075),w*mix(.25,.85,mid));
  }
  else if(k==21){float r=fract(U.y/.32);c*=1.-.25*fine*smoothstep(.25,.0,r);}
  else if(k==22){vec2 f=fract(U/vec2(3.4,3.5));float w=step(.12,f.x)*step(.30,f.y);vec3 r=reflect(-v,n);r.y=abs(r.y);c=mix(c*.8,mix(c*.25,sky(r)*.5,.55),mix(.6,w,mid));}
  o=vec4(seen(lit(c,n,v,sh,gloss,spec),P),1.);
}`;

// ---- horses: each moment of the stride is its own shape, whose corners move towards where they will be a moment later ----
const HORSE_VS = LIGHT + `in vec3 pos,move;in vec2 nor;in vec4 col;in vec2 uv;uniform mat4 view,model;uniform float along,wind;out vec3 P,N,L;out vec4 C;out vec2 U;flat out float K;
void main(){
  vec3 a=(pos+move*along)*.000125;K=floor(col.x*255.+.5);
  if(K==48.){float f=uv.y*uv.y;a.y+=wind*f*.018*sin(time*23.+pos.x*.004+pos.z*.02);a.z+=wind*f*.026*sin(time*19.+pos.x*.005+uv.y*4.);}
  vec4 p=model*vec4(a,1.);P=p.xyz;L=a;N=mat3(model)*open(nor);C=vec4(col.yzw,1.);U=uv;gl_Position=view*p;
}`;
const HORSE_FS = LIGHT + `in vec3 P,N,L;in vec4 C;in vec2 U;flat in float K;out vec4 o;uniform vec3 body,under,points,cloth;uniform float number,sweat;uniform sampler2D digits;
void main(){
  vec3 v=normalize(eye-P),n=normalize(N);if(dot(n,v)<0.)n=-n;
  float sh=shade(P,n);vec3 c;float gloss=26.,spec=.20;
  if(K<.5){                                     // tack
    int m=int(C.r*255.+.5);vec2 q=C.gb;
    if(m==1){c=vec3(.075,.040,.022);spec=.25;}
    else if(m==2){c=vec3(.75);spec=.03;}
    else if(m==3){c=vec3(.55,.56,.58);spec=1.;gloss=60.;}
    else if(m==4){c=vec3(.020,.019,.020);spec=.5;gloss=50.;}
    else if(m==6){c=vec3(.62,.60,.56);spec=.04;}
    else{                                       // the number cloth, read from either side
      c=cloth*(.94+.08*noise(L.xy*260.));spec=.03;
      vec2 b=vec2((L.x+.205)/.205,(L.y-1.375)/.165);if(L.z>0.)b.x=b.x;else b.x=1.-b.x;
      if(all(greaterThan(b,vec2(0.)))&&all(lessThan(b,vec2(1.)))){float i=number-1.;float t=texture(digits,(vec2(mod(i,6.),3.-floor(i/6.))+b)/vec2(6.,4.)).r;c=mix(c,vec3(.012),t);}
    }
  }
  else{
    float w=min(C.r,min(C.g,C.b));vec3 q=max(C.rgb-w,0.)/.75;
    c=q.r*body+q.g*under+q.b*points+w*1.05*vec3(.85,.83,.80);
    if(K<45.5){
      float a=fbm(L.xy*vec2(9.,13.)+L.z*7.),hair=noise(vec2(L.x*120.,L.y*900.+L.z*700.));
      c*=.84+.22*a+.16*(hair-.5);
      // veins and working muscle under a thin wet coat
      float g=noise(L.xy*vec2(34.,30.)+L.z*21.)-noise(L.xy*vec2(34.,30.)+L.z*21.+.12);
      n=normalize(n+vec3(g,g*.7,-g)*.30);
      spec=.055+.075*sweat;gloss=11.+13.*sweat;
      float lather=sweat*smoothstep(.62,.80,fbm(L.xy*vec2(21.,17.)+5.))*smoothstep(.25,.0,abs(L.x+.62))*smoothstep(1.55,1.1,L.y);
      c=mix(c,vec3(.6),lather*.35);
    }
    else if(K<46.5){c=mix(c,vec3(.11,.095,.08),.5);spec=.25;}
    else if(K<47.5){c=vec3(.012,.008,.006);spec=1.6;gloss=220.;}
    else{                                       // a ribbon of many hairs
      float s=noise(vec2(U.x*13.+P.x*.0,U.y*1.3)),e=abs(U.x-.5)*2.;
      if(s+.55*(1.-e)-.75*U.y*U.y<.22)discard;
      c*=.55+.9*noise(vec2(U.x*40.,U.y*2.));spec=.20;gloss=18.;
    }
  }
  float d=dot(n,sun);
  vec3 r=lit(c,n,v,sh,gloss,spec);
  if(K>44.5&&K<45.5)r+=c*SUNLIGHT*.10*max(d+.35,0.)*sh;
  o=vec4(seen(r,P),1.);
}`;
const HORSE_DARK = `in vec2 U;flat in float K;void main(){if(K==48.&&abs(U.x-.5)>.42-.3*U.y)discard;}`;

// ---- jockeys: four of the poses they were made in, mixed ----
const RIDER_VS = LIGHT + `in vec3 pos,pos1,pos2,pos3;in vec2 nor,nor1,nor2,nor3;in vec4 col;uniform mat4 view,model;uniform vec4 part;uniform float wind;out vec3 P,N,L;out vec4 C;flat out int K;out float T;
void main(){
  vec3 a=(pos*part.x+pos1*part.y+pos2*part.z+pos3*part.w)*.000125,n=normalize(open(nor)*part.x+open(nor1)*part.y+open(nor2)*part.z+open(nor3)*part.w);
  K=int(col.x*255.+.5);T=0.;
  if(K==4){                                     // silk fills with air over the back and shakes
    float back=max(n.y,0.)*(col.y<.5/255.?1.:.45);
    float f=sin(time*47.+a.x*38.+a.z*9.)*.5+sin(time*71.-a.x*61.+a.z*27.)*.3+sin(time*33.+a.z*44.)*.3;
    a+=n*wind*back*(.012+.008*f);T=f*wind;
  }
  vec4 p=model*vec4(a,1.);P=p.xyz;L=a;N=mat3(model)*n;C=vec4(col.yzw,1.);gl_Position=view*p;
}`;
const RIDER_FS = LIGHT + `in vec3 P,N,L;in vec4 C;flat in int K;in float T;out vec4 o;uniform vec3 silk,sleeve,cap,mark;uniform int pattern,capped;
float star(vec2 p,float r){float a=atan(p.x,p.y),k=6.2832/5.;a=abs(mod(a+k*.5,k)-k*.5);p=length(p)*vec2(cos(a),sin(a));return step(p.x*.72+p.y*1.,r);}
void main(){
  vec3 v=normalize(eye-P),n=normalize(N);if(dot(n,v)<0.)n=-n;
  float sh=shade(P,n),gloss=14.,spec=.05;vec3 c=pow(C.rgb,vec3(2.)),r;
  if(K==1){
    float d=dot(n,sun);vec3 w=max((vec3(d)+vec3(.20,.10,.07))/(1.+vec3(.20,.10,.07)),0.);
    float s=pow(max(dot(n,normalize(sun+v)),0.),26.)*.16*sh;
    r=c*(around(n)*.62+SUNLIGHT*w*sh*.78)+vec3(1.,.95,.86)*s;o=vec4(seen(r,P),1.);return;
  }
  if(K==2){gloss=200.;spec=.8;}
  else if(K==3){spec=.08;}
  else if(K==4){
    vec2 q=C.gb;bool arm=C.r>.002;
    c=arm?sleeve:silk;
    if(!arm){
      float x=L.z*2.43,y=q.y;                     // y: from the hips to the neck
      if(pattern==1)c=mix(c,mark,step(.5,fract(y*3.6+.1)));
      else if(pattern==2)c=mix(c,mark,step(.5,fract(x*5.+.25)));
      else if(pattern==3)c=mix(c,mark,step(abs(y-.62+abs(x)*.9),.085));
      else if(pattern==4)c=mix(c,mark,step(abs(x*1.1+(y-.55)*.9),.10));
      else if(pattern==5)c=mix(c,mark,step(length(fract(vec2(x*5.5,y*4.5+step(1.,mod(x*5.5+8.,2.))*.5))-.5),.30));
      else if(pattern==6)c=mix(c,mark,star(vec2(x*.95,y-.56)*1.,.13));
      else if(pattern==7)c=mix(c,mark,step(0.,x*(y-.5)));
      else if(pattern==8)c=mix(c,mark,step(abs(x)*.9+abs(y-.56),.20));
      else if(pattern==9)c=mix(c,mark,step(.66,y));
    }
    else if(pattern==1||pattern==10)c=mix(c,mark,step(.5,fract(q.y*5.2)));
    // folds
    float f=fbm(L.xz*vec2(17.,31.)+T*.25)+.5*fbm(L.xy*vec2(41.,29.)-T*.2);
    vec3 g=vec3(fbm(L.xz*vec2(17.,31.)+.05+T*.25)-fbm(L.xz*vec2(17.,31.)-.05+T*.25),0.,fbm(L.zx*vec2(29.,19.)+.05-T*.2)-fbm(L.zx*vec2(29.,19.)-.05-T*.2));
    n=normalize(n+g*1.5);c*=.86+.18*f;gloss=22.;spec=.16;
  }
  else if(K==5){c=vec3(.80,.80,.78)*(.93+.1*fbm(L.xy*40.));}
  else if(K==6){c=vec3(.014,.013,.014);spec=.55;gloss=46.;}
  else if(K==10){c=vec3(.16,.085,.040);spec=.3;}
  else if(K==11){c=vec3(.82,.82,.80);}
  else if(K==7){
    c=cap;float a=C.r*6.2832;
    if(capped==1&&C.b<.5/255.)c=mix(cap,mark,step(.5,fract(C.r*4.)));
    if(capped==2&&C.b<.5/255.)c=mix(cap,mark,step(.5,fract(C.g*2.6)));
    gloss=24.;spec=.14;
  }
  else if(K==8){c=vec3(.03,.028,.026);gloss=160.;spec=.9;}
  else if(K==9){c=vec3(.02);}
  o=vec4(seen(lit(c,n,v,sh,gloss,spec),P),1.);
}`;

// ---- the crowd: whole people close by, and pictures of them, taken as the page opens, further off ----
const FAN_VS = LIGHT + `in vec3 pos;in vec2 nor;in vec4 col;uniform mat4 view,model;out vec3 P,N;out vec4 C;void main(){vec4 p=model*vec4(pos*.000125,1.);P=p.xyz;N=mat3(model)*open(nor);C=col;gl_Position=view*p;}`;
const WORN = `
vec3 dyed(float h){vec3 k=clamp(abs(fract(h+vec3(0.,.667,.333))*6.-3.)-1.,0.,1.);return k*k;}
// What somebody wears to the races: dark suits, or a dress and hat of one bright colour, or their own clothes.
vec3 worn(vec3 c,float kind,vec4 seed){
  bool gown=seed.x>.5;float a=seed.y,b=seed.z;
  vec3 suit=a<.35?vec3(.018,.026,.060):a<.6?vec3(.045,.046,.050):a<.78?vec3(.16,.15,.14):a<.9?vec3(.30,.25,.17):vec3(.012);
  vec3 dress=b<.16?vec3(.75,.74,.70):b<.26?vec3(.02):mix(dyed(a),vec3(.62),.30+.35*b)*(.55+.45*seed.w);
  vec3 own=gown?dress:suit;
  float l=dot(c,vec3(.3,.5,.2));
  if(kind>2.5&&kind<3.5)return gown?mix(dress,vec3(.8,.76,.68),step(.6,b)):vec3(.42,.36,.25)*(.5+b);
  if(kind>.5&&kind<2.5)return own;
  if(kind>4.5)return seed.w<.72?own*(.55+1.1*l):c*1.1;
  return c;
}`;
const FAN_FS = LIGHT + WORN + `in vec3 P,N;in vec4 C;out vec4 o;uniform vec4 seed;
void main(){vec3 v=normalize(eye-P),n=normalize(N);if(dot(n,v)<0.)n=-n;vec3 c=worn(pow(C.rgb,vec3(2.)),C.a*255.,seed);o=vec4(seen(lit(c,n,v,shade(P,n),14.,.05),P),1.);}`;
const BAKE_FS = `in vec3 P,N;in vec4 C;layout(location=0) out vec4 a;layout(location=1) out vec4 b;void main(){a=vec4(C.rgb,1.);b=vec4(normalize(N)*.5+.5,C.a*255./8.);}`;
const CARD_VS = `in vec2 pos;in vec4 inst,inst1;uniform mat4 view;uniform vec3 eye;uniform float time;uniform vec4 cheer;uniform vec3 cells;out vec3 P;out vec2 U;out vec4 S;out mat2 turn;flat out float skip;
float h1(float x){return fract(sin(x*127.1)*43758.5);}
void main(){
  float how=step(999.5,inst.w),face=mod(inst.w,1000.)*.0174533;vec2 to=eye.xz-inst.xz;float d=length(vec3(to,eye.y-inst.y));
  skip=d<cheer.w?1.:0.;
  float r=inst1.x,who=floor(inst1.y*cells.z*.99999);
  float up=cheer.z*exp(-pow(length(inst.xz-cheer.xy)/95.,2.));
  float beat=floor(time*(2.2+1.6*r)+r*17.),joy=step(h1(r*91.+floor(time*.45+r*9.)),up*.96);
  float pose=how>.5?0.:4.;
  if(joy>.5)pose=how>.5?1.+mod(beat+floor(r*7.),3.):(r<.45?6.:5.);
  float hop=how*joy*step(.55,r)*abs(sin(time*(6.+3.*r)+r*30.))*.13;
  vec2 f=vec2(cos(face),sin(face)),t=normalize(to);
  float a=atan(f.x*t.y-f.y*t.x,dot(f,t));float dir=mod(floor(a/6.28318*8.+8.5),8.);
  float cell=who*56.+pose*8.+dir;vec2 at=vec2(mod(cell,cells.x),floor(cell/cells.x+.001));
  U=(at+vec2(pos.x+.5,pos.y))/cells.xy;
  vec2 x=vec2(-t.y,t.x);float s=.93+.14*inst1.z;
  P=vec3(inst.xz+x*pos.x*1.15*s,0.).xzy;P.y=inst.y+hop+pos.y*2.3*s-.12;
  S=vec4(inst1.w,inst1.z,r,fract(r*7.13+who*.37));
  turn=mat2(t.y,t.x,-t.x,t.y);
  gl_Position=skip>.5?vec4(2.,2.,2.,1.):view*vec4(P,1.);
}`;
const CARD_FS = LIGHT + WORN + `in vec3 P;in vec2 U;in vec4 S;in mat2 turn;flat in float skip;out vec4 o;uniform sampler2D look,way;
void main(){
  vec4 a=texture(look,U);if(a.a<.42)discard;vec4 b=texture(way,U);
  vec3 q=b.rgb/a.a*2.-1.;vec3 t=normalize(vec3(eye.x-P.x,0.,eye.z-P.z)),x=vec3(-t.z,0.,t.x);
  vec3 n=normalize(x*q.x+vec3(0,1,0)*q.y+t*q.z);
  vec3 c=worn(pow(a.rgb/a.a,vec3(2.)),floor(b.a/a.a*8.+.5),S);
  float sh=shade(P+t*.3,vec3(0,1,0));o=vec4(seen(lit(c,n,normalize(eye-P),sh,14.,.03),P),1.);
}`;

// ---- trees: one of each shape stood in many places; a card carries a spray of leaves ----
const TREE_VS = `in vec3 pos;in vec4 nor;in vec4 inst;in vec2 uv;uniform mat4 view;uniform float time;out vec3 P,N;out vec2 U;out float leaf,tint;
void main(){
  float a=fract(inst.x*.37+inst.z*.71)*6.283,s=inst.w/12.;mat2 r=mat2(cos(a),sin(a),-sin(a),cos(a));vec3 p=pos*s;p.xz=r*p.xz;
  leaf=nor.w;p.x+=leaf*sin(time*1.1+inst.x+pos.y)*.03;P=p+vec3(inst.x,inst.y,inst.z);N=nor.xyz;N.xz=r*N.xz;U=uv;tint=fract(inst.x*3.1+inst.z*1.7);gl_Position=view*vec4(P,1.);
}`;
const TREE_CUT = `if(leaf>.2){vec2 q=U*2.-1.;float a=0.;for(int i=0;i<9;i++){float t=float(i)*2.4+tint*6.;vec2 c=vec2(cos(t),sin(t))*(.18+.065*float(i));vec2 d=q-c;float w=t*1.7;d=mat2(cos(w),sin(w),-sin(w),cos(w))*d;a=max(a,1.-length(d*vec2(4.2,7.4)*soft_));}if(a<.12)discard;}`;
const TREE_FS = LIGHT + `in vec3 P,N;in vec2 U;in float leaf,tint;out vec4 o;uniform float soft_;
void main(){` + TREE_CUT + `
  vec3 v=normalize(eye-P),n=normalize(N);vec3 c;float sh=shade(P,vec3(0.));
  if(leaf>.2){
    c=mix(vec3(.040,.082,.018),vec3(.092,.140,.036),tint)*(.75+.5*hash(floor(P.xz*3.)));
    float t=max(dot(-n,sun),0.)*.5;vec3 r=lit(c,n,v,sh,12.,.03)+c*vec3(1.6,1.9,.6)*t*sh;r*=.50+.50*smoothstep(-.4,.7,n.y+.3);
    o=vec4(seen(r,P),1.);
  }else{c=vec3(.20,.17,.14)*(.6+.7*fbm(P.xy*vec2(7.,3.)));if(dot(n,v)<0.)n=-n;o=vec4(seen(lit(c,n,v,sh,8.,.02),P),1.);}
}`;
const TREE_DARK = `in vec3 P,N;in vec2 U;in float leaf,tint;uniform float soft_;void main(){` + TREE_CUT + `}`;

// ---- blades of grass about the place that is watched, and the turf that hooves throw up ----
const BLADE_VS = LIGHT + `uniform mat4 view;uniform vec4 spot;uniform vec4 edge;out vec3 P;out float up;out float tone;
void main(){
  int i=gl_InstanceID,side=${190};vec2 cell=vec2(float(i%side),float(i/side))-float(side)*.5;vec2 g=(floor(spot.xy/spot.z)+cell)*spot.z;
  float a=hash(g/spot.z+.5),b=hash(g.yx/spot.z+71.5);g+=(vec2(a,b)-.5)*spot.z*3.;
  float h=(.035+.05*b)*smoothstep(1.,.75,length(cell)/float(side)*2.);
  float across=dot(g-edge.xy,edge.zw);if(across<-6.||across>30.)h=0.;
  int k=gl_VertexID;float t=k==2?1.:0.;float w=(k==0?-1.:k==1?1.:0.)*.006;float r=a*6.28;vec2 lean=vec2(cos(r),sin(r))*h*.55*t;
  P=vec3(g.x+cos(r+1.57)*w*(1.+spot.w)+lean.x,h*t,g.y+sin(r+1.57)*w*(1.+spot.w)+lean.y);up=t;tone=b;gl_Position=view*vec4(P,1.);
}`;
const BLADE_FS = LIGHT + `in vec3 P;in float up,tone;out vec4 o;void main(){vec3 c=mix(vec3(.030,.064,.014),vec3(.088,.142,.038),up*.8+tone*.25);float sh=shade(P,vec3(0,1,0));o=vec4(seen(lit(c,vec3(0,1,0),normalize(eye-P),sh,16.,.03)+c*SUNLIGHT*.25*up*sh,P),1.);}`;
const CLOD_VS = `in vec4 inst;in vec2 pos;uniform mat4 view;uniform vec3 right,above;out vec3 P;out vec2 U;out float T;void main(){U=pos;T=fract(inst.w*7.);P=inst.xyz+(right*pos.x+above*pos.y)*fract(inst.w)*.062;gl_Position=view*vec4(P,1.);}`;
const CLOD_FS = LIGHT + `in vec3 P;in vec2 U;in float T;out vec4 o;void main(){float r=length(U)+.5*(noise(U*3.+T*50.)-.5);if(r>.8)discard;vec3 n=normalize(vec3(U.x,.6,U.y));vec3 c=mix(vec3(.050,.032,.018),vec3(.055,.105,.022),step(.62,T+.25*U.y));o=vec4(seen(lit(c,n,normalize(eye-P),1.,8.,.01),P),1.);}`;
const SKY_VS = `in vec2 pos;uniform vec3 rx,ry,rz;out vec3 D;void main(){D=rx*pos.x+ry*pos.y+rz;gl_Position=vec4(pos,.99999,1.);}`;
const SKY_FS = LIGHT + `in vec3 D;out vec4 o;void main(){vec3 c=sky(normalize(D))*.88;c=clamp((c*(2.51*c+.03))/(c*(2.43*c+.59)+.14),0.,1.);o=vec4(pow(c,vec3(1./2.2)),1.);}`;
