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
  if(d.y>.012){
    // high streaks, combed out by the wind, and under them heaped cloud lit from the side the sun is on
    vec2 q=d.xz/(d.y+.12),w=vec2(q.x*.94+q.y*.34,q.y*.94-q.x*.34);
    float up=smoothstep(.012,.14,d.y);
    float k=fbm(vec2(w.x*.55,w.y*2.6)+vec2(4.,time*.002)+1.6*vec2(noise(w*.7)))*.75+.25*noise(vec2(w.x*3.,w.y*17.));
    c=mix(c,vec3(1.02,1.01,1.),smoothstep(.46,.86,k)*up*.42);
    vec2 p=q*.62+vec2(time*.0015,2.7);float a=fbm(p)+.28*fbm(p*3.7),b=fbm(p+sun.xz*.16)+.28*fbm((p+sun.xz*.16)*3.7);
    float m=smoothstep(.68,.88,a)*up;
    vec3 l=mix(vec3(.62,.68,.77),vec3(1.12,1.09,1.04),clamp(.55+(a-b)*3.2,0.,1.));
    c=mix(c,mix(l,vec3(.74,.82,.90),smoothstep(.16,.02,d.y)*.8),m*.92);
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
  else if(K==4){c=mix(vec3(.060,.098,.026),vec3(.108,.130,.046),big*.8+some*.4);float s=smoothstep(.42,.58,abs(fract((P.x*.26+P.z*.966)*.045)-.5)*2.);c*=(.93+.15*s*mix(1.,mid,.5))*(.72+.56*fine);c=mix(c,vec3(.135,.132,.062),.35*smoothstep(.60,.78,fbm(P.xz*.05+9.)));}
  else if(K==1){c=mix(vec3(.080,.125,.035),vec3(.175,.180,.080),big*1.1);c*=.75+.5*fine;}
  else if(K==2){c=mix(vec3(.082,.083,.087),vec3(.125,.124,.122),some)*(.8+.4*fine);}
  else if(K==9){c=vec3(.17,.15,.13)*(.7+.6*fine);}
  else if(K==5){c=vec3(.42,.33,.22)*(.82+.36*fine);}
  else if(K==8){vec2 b=P.xz/vec2(.9,.6);c=vec3(.40,.375,.335)*(.88+.24*some)*(1.-.18*near_*smoothstep(.08,.0,min(fract(b.x),fract(b.y))));}
  else if(K==3){
    vec2 q=P.xz*.35+time*.12;vec2 g=vec2(noise(q+.1)-noise(q-.1),noise(q.yx+.1)-noise(q.yx-.1))*.12*mid;
    n=normalize(vec3(g.x,1.,g.y));vec3 r=reflect(-v,n);r.y=abs(r.y);float f=.04+.9*pow(1.-max(dot(n,v),0.),5.);
    o=vec4(seen(mix(vec3(.055,.060,.035),sky(r)*.85,f),P),1.);return;
  }
  else{                                         // gardens, drives and yards
    vec2 w=P.xz+3.*vec2(noise(P.xz*.09),noise(P.zx*.09+5.)),g=floor(w/vec2(9.,13.)),f=fract(w/vec2(9.,13.))*vec2(9.,13.);float k=hash(g),lawn=fbm(P.xz*.45),blade=noise(P.xz*7.)*.5+noise(P.xz*19.)*.5;
    c=mix(vec3(.052,.094,.022),vec3(.112,.132,.042),clamp(hash(g+4.)*.6+lawn*.7-.1,0.,1.))*mix(1.,.70+.6*blade,near_);
    if(k>.80)c=mix(vec3(.17,.165,.15),vec3(.135,.085,.062),step(.93,k))*(.85+.3*lawn)*(1.-.2*near_*step(fract(f.y/1.8),.02));      // a drive or a court, laid in bays
    float bush_=smoothstep(.60,.68,fbm(P.xz*.55+11.));c=mix(c,vec3(.024,.048,.015)*(.6+.8*blade),bush_*step(k,.80)*.85);          // shrubs and beds along the fences
    c*=1.-.35*step(min(f.x,f.y),.12)*near_;
  }
  float sh=shade(P,vec3(0,1,0));
  o=vec4(seen(lit(c,n,v,sh,gloss,spec),P),1.);
}`;

// ---- what is built ----
const SOLID_VS = `in vec3 pos;in vec4 nor,col,inst,inst1;in vec2 uv;uniform mat4 view,model;out vec3 P,N;out vec2 U;out vec4 C;flat out float Y;
void main(){
  // inst: where a thing that is stood in many places is, and how it is turned; inst1: what colour it is painted
  float c=cos(inst.w),s=sin(inst.w);mat3 r=mat3(c,0.,s,0.,1.,0.,-s,0.,c);
  vec4 p=model*vec4(r*pos+inst.xyz,1.);P=p.xyz;N=mat3(model)*(r*nor.xyz);U=uv*.02;Y=floor(col.a*255.+.5);
  float k=floor(nor.w*127.+.5);C=vec4(k==16.?pow(inst1.rgb,vec3(1./2.2)):col.rgb,k);gl_Position=view*p;
}`;
const SOLID_FS = LIGHT + `in vec3 P,N;in vec2 U;in vec4 C;flat in float Y;out vec4 o;uniform sampler2D screen;
// A room behind a window, worked out from the way it is looked into: walls, a floor, a ceiling with lamps, and whoever stands in it.
vec3 room(vec2 u,vec3 size,vec3 along,vec3 n,vec3 v,float lit_){
  vec3 d=vec3(-dot(v,along),-v.y,dot(v,n));vec2 cell=floor(u/size.xy);vec3 f=vec3(u-cell*size.xy,0.);
  vec3 t=(vec3(d.x>0.?size.x:0.,d.y>0.?size.y:0.,size.z)-f)/(d+vec3(1e-5));
  float h=hash(cell+3.),near_=min(t.x,min(t.y,t.z));vec3 q=f+d*near_,c;
  vec3 wall=mix(vec3(.46,.42,.36),vec3(.34,.37,.38),h);
  if(near_==t.y)c=d.y>0.?vec3(.52,.51,.48)+vec3(1.9,1.7,1.3)*step(length(fract(q.xz/1.5)-.5),.13)*lit_:vec3(.17,.12,.085);
  else if(near_==t.z){c=wall;float w=step(abs(q.x-size.x*(.25+.5*h)),.5+.4*h)*step(abs(q.y-1.6),.45);c=mix(c,mix(vec3(.10,.11,.10),vec3(.30,.24,.17),hash(cell+5.)),w);}
  else c=wall*.72;
  c*=mix(.95,.40,q.z/size.z)*(.25+.45*lit_);
  for(int i=0;i<2;i++){                          // two rows of people, dark against it
    float z=1.1+float(i)*1.7,s=z/max(d.z,.05);vec3 a=f+d*s;if(s>near_)continue;
    float x=a.x+cell.x*size.x+float(i)*.37,k=floor(x/.85);if(hash(vec2(k,cell.y+float(i)*9.))>.46*lit_)continue;
    vec2 e=vec2(fract(x/.85)*.85-.425,a.y);float tall=1.5+.25*hash(vec2(k,3.));
    if(length(e-vec2(0.,tall))<.12)c=mix(vec3(.30,.19,.13),vec3(.12,.07,.05),hash(vec2(k,8.)));
    else if(e.y<tall-.15&&abs(e.x)<.24-.05*smoothstep(1.1,tall,e.y)){vec3 g=vec3(hash(vec2(k,5.)),hash(vec2(k,6.)),hash(vec2(k,7.)));c=mix(vec3(.03,.034,.045),mix(vec3(dot(g,vec3(.33))),g,.45)*.34,step(.55,g.x));}
  }
  return c;
}
void main(){
  int k=int(C.a+.5);vec3 v=normalize(eye-P),n=normalize(N);if(dot(n,v)<0.)n=-n;
  vec3 c=pow(C.rgb,vec3(2.2));float gloss=18.,spec=.06,d=distance(eye,P);
  vec3 px_=dFdx(P),py_=dFdy(P);vec2 ux=dFdx(U),uy=dFdy(U);
  float px=max(fwidth(U.x),fwidth(U.y)),fine=1.-smoothstep(.02,.12,px),mid=1.-smoothstep(.12,.9,px);
  float turn=ux.x*uy.y-uy.x*ux.y;vec3 T=(px_*uy.y-py_*ux.y)*sign(turn);T=length(T)>1e-9?normalize(T):vec3(1,0,0);
  float sh=shade(P,n);
  c*=.95+.10*fbm(U*.8+P.xz*.1);
  if(k==2){c*=.90+.18*fbm(U*3.)*fine;float j=min(fract(U.x/3.),fract(U.y/1.2));c*=1.-.18*fine*step(j,.012);}
  else if(k==3){                                // glass: the rooms behind it, and the sky and the lawns in front
    vec3 r=reflect(-v,n);r.y=abs(r.y);
    float f=.07+.93*pow(1.-max(dot(n,v),0.),5.);
    vec3 e=mix(sky(r),vec3(.10,.14,.07),smoothstep(.10,.02,r.y));
    bool rail_=C.r>.55;vec3 in_=rail_?c*.45:room(U,vec3(6.,3.7,6.5),T,n,v,.9);
    if(!rail_){in_=mix(vec3(.13,.125,.115),in_,mid)*mix(vec3(1.),c*2.2+.3,.5);}
    float s=pow(max(dot(r,sun),0.),700.)*4.*sh;
    o=vec4(seen(mix(in_,e*.9,min(f+.10,1.))+s,P),1.);return;
  }
  else if(k==4){                                // seats, one beside another
    float a=fract(U.x/.52);c*=mix(.72,(.55+.65*smoothstep(.0,.10,a)*smoothstep(1.,.90,a)),fine);spec=.10;
  }
  else if(k==5){c*=1.02;spec=.10;gloss=30.;c*=1.-.10*fine*step(fract(U.x/2.4),.008);}
  else if(k==6||k==13){spec=.22;gloss=40.;}
  else if(k==16||k==24){                         // car paint: colour under lacquer, which mirrors the sky more the flatter it is looked along
    vec3 w=reflect(-v,n);float f=.045+.80*pow(1.-max(dot(n,v),0.),5.);vec3 m=w.y>0.?sky(w):mix(vec3(.10,.115,.075),vec3(.30,.33,.34),smoothstep(-.35,.0,w.y));
    float s=pow(max(dot(n,normalize(sun+v)),0.),420.)*14.*sh;o=vec4(seen(lit(c,n,v,sh,26.,.05)*.94+m*f+vec3(1.,.95,.86)*s,P),1.);return;}
  else if(k==25){                               // a car's window: dark inside, the sky across it
    vec3 w=reflect(-v,n);float f=.06+.86*pow(1.-max(dot(n,v),0.),4.);vec3 m=w.y>0.?sky(w):vec3(.12,.13,.10);
    float s=pow(max(dot(n,normalize(sun+v)),0.),600.)*18.*sh;o=vec4(seen(vec3(.016,.020,.021)+m*f*1.1+vec3(1.,.95,.86)*s,P),1.);return;}
  else if(k==26){c=mix(c,vec3(.035,.033,.031),.7);spec=.03;gloss=9.;}
  else if(k==27){spec=.5;gloss=90.;}
  else if(k==28){spec=.05;gloss=12.;}
  else if(k==7){o=vec4(seen(c*(around(n)*.35+SUNLIGHT*max(dot(n,sun),0.)*sh*.45)+c*sky(reflect(-v,n))*1.1+c*pow(max(dot(n,normalize(sun+v)),0.),60.)*9.*sh,P),1.);return;}
  else if(k==8||k==15){
    vec2 q=abs(n.y)>.6?P.xz:vec2(P.x*.7+P.z*.7,P.y);float g=noise(P.xz*9.+P.y*11.)*noise(P.zx*17.-P.y*7.),l=noise(q*41.)*noise(q*23.+7.);
    c=mix(vec3(.026,.060,.014),vec3(.085,.150,.035),g*1.1+l*.7*fine)*(.6+.8*g);n=normalize(n+vec3(g-.3+(l-.25)*fine,.3,noise(P.zy*13.)-.5)*.8);
  }
  else if(k==9){                                // roses: blooms over leaves, each with its whorl of petals
    vec2 q=vec2(U.x,U.y+P.y)*14.;if(n.y>.6)q=P.xz*14.;q+=.35*vec2(noise(q*.7),noise(q*.7+9.));
    vec2 i=floor(q),e=fract(q)-.5-.25*(vec2(hash(i),hash(i+3.))-.5);float r=length(e),a=atan(e.y,e.x);
    float size_=.24+.22*hash(i+2.),bloom=step(hash(i+9.),.55)*smoothstep(size_,size_-.10,r*(1.+.10*sin(a*5.+hash(i)*6.)));
    vec3 leaf=mix(vec3(.030,.070,.016),vec3(.075,.125,.032),noise(q*3.));
    bloom*=.12;vec3 petal=c*(1.25-.55*smoothstep(.1,.9,fract(r*7.+a*.16*2.)))*(.75+.6*hash(i+1.));
    c=mix(mix(leaf,c,.30),mix(leaf,petal,bloom),mid);
    n=normalize(n+vec3(hash(i)-.5,.3,hash(i+5.)-.5)*.6*(1.-bloom)+vec3(e.x,.2,e.y)*bloom*1.2);
  }
  else if(k==10){float t=max(dot(-n,sun),0.)*.35*sh;c*=.95;o=vec4(seen(lit(c,n,v,sh,10.,.02)+c*SUNLIGHT*t,P),1.);return;}
  else if(k==11){c*=.9+.2*fbm(P.xz*1.7);}
  else if(k==12){vec3 s=texture(screen,vec2(1.-U.x/18.,U.y/10.2)).rgb;o=vec4(mix(s,s*(.75+.5*fract(U.y*18.)),fine*.4)*.92,1.);return;}
  else if(k==14){o=vec4(seen(c*(.9+.35*hash(floor(U*vec2(.7,.3)))),P),1.);return;}
  else if(k==20){                               // houses and sheds: brick, boards or render, with windows, a door and a line of shadow under the eaves
    float s0=mod(Y,3.),wide=2.8+fract(Y*.137)*1.7,tall=fract(Y*.31)*.5;
    float course_=s0<.5?.086:s0<1.5?.17:9.,row_=floor(U.y/course_);
    if(s0<.5){float b=min(fract(U.y/course_)*course_,fract(U.x/.24+.5*mod(row_,2.))*.24);c*=mix(1.,(.82+.36*hash(vec2(floor(U.x/.24+.5*mod(row_,2.)),row_)))*mix(1.35,1.,smoothstep(.0,.012,b)),fine);}
    else if(s0<1.5)c*=1.-.35*fine*smoothstep(.18,.0,fract(U.y/course_));
    if(Y>.5&&abs(n.y)<.5){
      vec2 b=U/vec2(wide,3.1),i=floor(b),f=(b-i)*vec2(wide,3.1);float some=hash(i+Y);
      bool door=i.y<.5&&some<.16;vec2 lo=door?vec2(.9,0.):vec2(.75,.95),hi=door?vec2(1.85,2.15):vec2(wide-.75,2.05+tall*.4);
      vec2 e=min(f-lo,hi-f);float in_=min(e.x,e.y);
      if(some>.10||door){
        if(in_>.0){
          float frame=1.-smoothstep(.05,.075,min(in_,door?9.:abs(f.x-(lo.x+hi.x)*.5)+.02));
          vec3 r=reflect(-v,n);r.y=abs(r.y);float g=.08+.9*pow(1.-max(dot(n,v),0.),5.);
          vec3 w=mix(room(U,vec3(wide,3.1,4.),T,n,v,.35),vec3(.42,.40,.36),step(.55,hash(i+Y+7.))*smoothstep(.45,.55,abs(f.x-wide*.5)/(hi.x-lo.x)*2.));
          w=mix(vec3(.055,.06,.062),w,mid);vec3 pane=mix(w,sky(r)*.8,g+.08);
          if(door)pane=mix(vec3(.10,.03,.02),vec3(.03,.06,.09),hash(i+Y+2.))*(.7+.4*step(.1,min(fract(f.x*2.2),fract(f.y*1.1))));
          vec3 a=mix(pane,vec3(.72,.71,.68)*(around(n)*.62+SUNLIGHT*max(dot(n,sun),0.)*sh*.8),frame*fine);
          o=vec4(seen(mix(lit(c,n,v,sh,gloss,spec)*.8,a,mix(.45,1.,mid)),P),1.);return;
        }
        c*=1.-.35*fine*step(-.10,in_)*step(f.y,lo.y)*(door?0.:1.);
      }
    }
  }
  else if(k==21){
    float t=fract(U.y/.32),i=floor(U.y/.32);c*=(1.-.30*fine*smoothstep(.25,.0,t))*(1.-.18*fine*smoothstep(.12,.0,fract(U.x/.30+.5*mod(i,2.))));
    c*=.80+.40*mix(.5,hash(vec2(floor(U.x/.30+.5*mod(i,2.)),i)),fine)*(.7+.6*fbm(P.xz*.6));
  }
  else if(k==22){                               // towers: curtain walls, bands, or rows of balconies
    float s0=mod(Y,3.);c=mix(vec3(dot(c,vec3(.33))),c,.30);
    vec2 b=vec2(s0<1.5?1.5:4.2,3.5),i=floor(U/b),f=fract(U/b);
    float w=s0<.5?step(.05,f.x)*step(.22,f.y):s0<1.5?step(.40,f.y)*step(.06,f.x)*step(.5,mod(i.x,7.)):step(.10,f.x)*step(f.x,.90)*step(.12,f.y)*step(f.y,.80);
    float bay=mod(U.x,21.);w*=step(1.1,bay);c*=1.-.45*step(bay,1.1);if(s0>=.5)c*=1.-.35*smoothstep(.40,.30,f.y)*smoothstep(.0,.10,f.y);       // a recess every six windows or so, and the shadow under each sill or balcony
    vec3 r=reflect(-v,n);r.y=abs(r.y);float h=hash(i+Y);
    vec3 in_=mix(vec3(.07,.075,.08),vec3(.17,.16,.14),step(.80,h))*(.8+.3*h);
    vec3 g=mix(in_,sky(r)*.8,.28+.6*pow(1.-max(dot(n,v),0.),4.));
    // the glass stands back from the face, so the slab over it and the wall beside it throw their shade on it; each floor has its slab's edge, and each pane its frame
    float high_=max(sun.y,0.)/max(dot(sun,n),.15),from_=dot(sun,T)/max(dot(sun,n),.15),set_=s0<.5?.12:s0<1.5?.45:1.5;
    float under=smoothstep(0.,.08,(1.-f.y)*b.y-high_*set_-.1),beside=s0>1.5?smoothstep(0.,.1,from_>0.?(1.-f.x)*b.x-from_*set_-.4:f.x*b.x+from_*set_-.4):1.;
    g*=mix(1.,.38+.62*under*beside,mid);
    vec2 bar=abs(fract(U/vec2(s0<.5?1.5:1.4,3.5))-.5);g=mix(g,vec3(.16,.17,.18)*(around(n)+max(dot(n,sun),0.)*sh),fine*step(.47,bar.x)*.8);
    if(s0>1.5&&f.y<.36)g=mix(g,g*.55+sky(r)*.22,mid*.8);        // a glass rail
    c*=1.-.25*mid*step(f.y,.03);c*=.9+.2*fbm(U*vec2(.35,.06));
    o=vec4(seen(mix(lit(c,n,v,sh,gloss,spec),g,mix(s0<.5?.72:.55,w,mid)),P),1.);return;
  }
  else if(k==23){float row_=floor(U.y/.086);c*=mix(1.,.8+.4*hash(vec2(floor(U.x/.24+.5*mod(row_,2.)),row_)),fine);}
  o=vec4(seen(lit(c,n,v,sh,gloss,spec),P),1.);
}`;

// ---- the last step: what the camera does. The background runs as it pans, what is far off is a little soft, and the edges are a little darker ----
const LAST_VS = `in vec2 pos;out vec2 q;void main(){q=pos;gl_Position=vec4(pos,0.,1.);}`;
const LAST_FS = `in vec2 q;out vec4 o;uniform sampler2D scene,deep;uniform vec3 rx,ry,rz,eye;uniform mat4 was;uniform vec2 size,reach;uniform float open_,focus,soft;
float h(vec2 p){vec3 a=fract(vec3(p.xyx)*.1031);a+=dot(a,a.yzx+33.33);return fract((a.x+a.y)*a.z);}
void main(){
  vec2 u=q*.5+.5;vec4 c=texture(scene,u);float z=texture(deep,u).r;vec3 D=rx*q.x+ry*q.y+rz;
  float far_=reach.y*reach.x/(reach.y-z*(reach.y-reach.x));
  if(z>=.99999)far_=D.y<-.0005?min(-eye.y/D.y,reach.y):reach.y;   // the ground is laid without a depth of its own
  vec4 b=was*vec4(eye+D*far_,1.);
  vec2 go=b.w>.1?(q-b.xy/b.w)*.5*open_:vec2(0.);float l=length(go*size);go*=min(1.,46./max(l,.001));
  float blur=clamp(abs(1.-focus/far_)*soft*step(focus,far_),0.,1.)*size.y*.0042;
  float still=c.a;vec3 s=c.rgb*.001;float w=.001;
  if(still<.02||(l<.6&&blur<.6)){s=c.rgb;w=1.;}
  else{
    float j=h(gl_FragCoord.xy);
    for(int i=0;i<12;i++){
      float t=(float(i)+j)/12.-.5,a=float(i)*2.4+j*6.28;vec2 at=u+go*t+vec2(cos(a),sin(a))*sqrt((float(i)+.5)/12.)*blur/size;
      vec4 e=texture(scene,at);float k=e.a;s+=e.rgb*k;w+=k;
    }
    s=mix(c.rgb*w,s,still);
  }
  s/=w;
  s=mix(s,s*s*(3.-2.*s),.16)*vec3(1.045,1.03,1.01);
  s*=1.-.14*smoothstep(.55,1.55,length(q*vec2(1.,.85)));
  o=vec4(s+(h(gl_FragCoord.xy+7.)-.5)*.012,1.);
}`;

// ---- horses: each moment of the stride is its own shape, whose corners move towards where they will be a moment later ----
const HORSE_VS = LIGHT + `in vec3 pos,move;in vec2 nor;in vec4 col;in vec2 uv;uniform mat4 view,model;uniform float along,wind;out vec3 P,N,L;out vec4 C;out vec2 U;flat out float K;
void main(){
  vec3 a=(pos+move*along)*.000125;K=floor(col.x*255.+.5);
  if(K==48.){float f=uv.y*uv.y;a.y+=wind*f*.018*sin(time*23.+pos.x*.004+pos.z*.02);a.z+=wind*f*.026*sin(time*19.+pos.x*.005+uv.y*4.);}
  vec4 p=model*vec4(a,1.);P=p.xyz;L=a;N=mat3(model)*open(nor);C=vec4(col.yzw,1.);U=uv;gl_Position=view*p;
}`;
const HORSE_FS = LIGHT + `in vec3 P,N,L;in vec4 C;in vec2 U;flat in float K;out vec4 o;uniform vec3 body,under,points,cloth;uniform float number,sweat,dapple;uniform vec4 white,white_;uniform sampler2D digits;
void main(){
  vec3 v=normalize(eye-P),n=normalize(N);if(dot(n,v)<0.)n=-n;
  float sh=shade(P,n);vec3 c,sheen=vec3(0.);float gloss=26.,spec=.20;
  if(K<.5){                                     // tack
    int m=int(C.r*255.+.5);vec2 q=C.gb;
    if(m==1){c=vec3(.075,.040,.022);spec=.25;}
    else if(m==2){c=vec3(.75);spec=.03;}
    else if(m==3){c=vec3(.55,.56,.58);spec=1.;gloss=60.;}
    else if(m==4){c=vec3(.020,.019,.020);spec=.5;gloss=50.;}
    else if(m==6){c=vec3(.62,.60,.56);spec=.04;}
    else{                                       // the number cloth, read from either side
      c=cloth*(.94+.08*noise(L.xy*260.));spec=.03;
      vec2 b=vec2((q.y-.60)/.41,(.505-abs(q.x-.5))/.31);if(q.x<.5)b.x=1.-b.x;       // behind the leg, where it can be read, and fixed to the cloth
      if(all(greaterThan(b,vec2(0.)))&&all(lessThan(b,vec2(1.)))){float i=number-1.;float t=smoothstep(.25,.65,texture(digits,(vec2(mod(i,6.),3.-floor(i/6.))+b)/vec2(6.,4.),-.6).r);c=mix(c,vec3(.012),t);}
    }
  }
  else{
    float w=min(C.r,min(C.g,C.b));vec3 q=max(C.rgb-w,0.)/.75;
    // which white marks this horse has: on the face, and on each leg, fore and hind, left and right. Where it has none its own colour is there.
    float keep=L.y>.95?white.x:L.x<0.?(L.z>0.?white.y:white.z):(L.z>0.?white.w:white_.x);
    c=q.r*body+q.g*under+q.b*points+w*1.05*mix(L.y>.95?body:points,vec3(.85,.83,.80),K<46.5?keep:1.);
    if(dapple>0.&&K<45.5&&L.y>.8){               // a grey's dapples: pale spots with darker rings about them, over the barrel and the quarters
      vec2 e=vec2(L.x,L.y+L.z*.35)*17.,i=floor(e);float m=9.;
      for(int a=-1;a<2;a++)for(int b=-1;b<2;b++){vec2 g=i+vec2(a,b);m=min(m,length(e-g-.5-.62*(vec2(hash(g),hash(g+17.))-.5)));}
      float on=dapple*smoothstep(-.95,-.45,L.x)*(.45+.55*noise(L.xy*5.));c*=mix(1.,mix(1.22,.62,smoothstep(.16,.52,m)),on);
    }
    if(K<45.5){
      float a=fbm(L.xy*vec2(9.,13.)+L.z*7.),hair=noise(vec2(L.x*120.,L.y*900.+L.z*700.));
      c*=.84+.22*a+.16*(hair-.5);
      // veins and working muscle under a thin wet coat
      float leg=smoothstep(1.02,.80,L.y),head=smoothstep(-.95,-1.15,L.x);
      vec3 q0=vec3(L.xy*mix(vec2(6.5,9.),vec2(15.,6.),leg),L.z*5.);
      float m0=fbm(q0.xy+q0.z),mx=fbm(q0.xy+q0.z+vec2(.35,0.))-m0,my=fbm(q0.xy+q0.z+vec2(0.,.35))-m0;
      float g=noise(L.xy*vec2(34.,30.)+L.z*21.)-noise(L.xy*vec2(34.,30.)+L.z*21.+.12);
      vec3 side=vec3(1.,0.,0.),up_=vec3(0.,1.,0.);side-=n*dot(side,n);up_-=n*dot(up_,n);
      n=normalize(n-(side*mx+up_*my)*mix(1.15,.55,head)+vec3(g,g*.7,-g)*.14);
      c*=.86+.30*smoothstep(.30,.62,m0);                     // the hollows between muscles are darker
      c*=mix(1.,.66,smoothstep(.1,-.75,n.y)*(1.-leg*.6));    // and so is the belly, and the inside of the legs, that the sky does not reach
      c=mix(c,c*vec3(.60,.56,.52),sweat*.6*smoothstep(.50,.66,fbm(L.xy*vec2(3.1,3.7)+9.))*smoothstep(1.0,1.25,L.y));      // wet hair is darker, in patches
      // short hair lies along the body and down the legs, and shines in a band across itself
      vec3 lay=normalize(mix(vec3(1.,-.25,0.),vec3(.12,-1.,0.),leg)),hv=normalize(sun+v);lay=normalize(lay-n*dot(lay,n)+(hair-.5)*.22*up_);
      float th=dot(lay,hv),band=pow(max(1.-th*th,0.),36.)*max(dot(n,sun)+.15,0.)*sh;
      sheen=(c*2.6+.012)*band*(.55+.7*sweat)*(.7+.6*hair);
      spec=.03+.05*sweat;gloss=14.+16.*sweat;
      float lather=sweat*.55*smoothstep(.50,.74,fbm(L.xy*vec2(9.,7.)+5.))*smoothstep(.35,.75,fbm(vec2(L.x*150.+L.y*40.,L.y*55.)))*smoothstep(.25,.0,abs(L.x+.62))*smoothstep(1.55,1.1,L.y);
      c=mix(c,vec3(.6),lather*.35);
    }
    else if(K<46.5){c=mix(c,vec3(.11,.095,.08),.5);spec=.25;}
    else if(K<47.5){c=vec3(.012,.008,.006);spec=1.6;gloss=220.;}
    else{                                       // a ribbon of many hairs
      float s=noise(vec2(U.x*9.+K,U.y*1.1)),e=abs(U.x-.5)*2.,hair=noise(vec2(U.x*23.,U.y*1.4));
      if(s+.55*(1.-e)-.75*U.y*U.y<.26)discard;
      c*=.50+.55*hair;spec=.05;gloss=22.;
      vec3 lay=normalize(dFdx(P)*dFdy(U.y)-dFdy(P)*dFdx(U.y)+1e-6),hv=normalize(sun+v);lay=normalize(cross(n,lay));      // along the lock
      float th=dot(lay,hv);sheen=(c*.45+.006)*pow(max(1.-th*th,0.),24.)*sh*hair*hair;
    }
  }
  float d=dot(n,sun);
  vec3 r=lit(c,n,v,sh,gloss,spec);
  if(K>44.5&&K<45.5)r+=c*SUNLIGHT*.10*max(d+.35,0.)*sh;
  o=vec4(seen(r+sheen,P),0.);
}`;
const HORSE_DARK = `in vec2 U;flat in float K;void main(){if(K==48.&&abs(U.x-.5)>.42-.3*U.y)discard;}`;

// ---- jockeys: four of the poses they were made in, mixed ----
const RIDER_VS = LIGHT + `in vec3 pos,pos1,pos2,pos3;in vec2 nor,nor1,nor2,nor3;in vec4 col;uniform mat4 view,model;uniform vec4 part;uniform float wind;out vec3 P,N,L;out vec4 C;flat out int K;out float T;
void main(){
  vec3 a=(pos*part.x+pos1*part.y+pos2*part.z+pos3*part.w)*.000125,n=normalize(open(nor)*part.x+open(nor1)*part.y+open(nor2)*part.z+open(nor3)*part.w);
  K=int(col.x*255.+.5);T=0.;
  if(K==4){                                     // silk fills with air over the back and shakes
    float back=max(n.y,0.)*mix(1.,.45,smoothstep(.12,.2,abs(col.w-.5)));
    float f=sin(time*47.+a.x*38.+a.z*9.)*.5+sin(time*71.-a.x*61.+a.z*27.)*.3+sin(time*33.+a.z*44.)*.3;
    a+=n*wind*back*(.004+.006*f);T=f*wind;
  }
  vec4 p=model*vec4(a,1.);P=p.xyz;L=a;N=mat3(model)*n;C=vec4(col.yzw,1.);gl_Position=view*p;
}`;
const RIDER_FS = LIGHT + `in vec3 P,N,L;in vec4 C;flat in int K;in float T;out vec4 o;uniform vec3 silk,sleeve,cap,mark;uniform int pattern,capped;
float pleat(vec2 p){float a=1.-abs(noise(p)*2.-1.),b=1.-abs(noise(p*vec2(1.7,2.3)+7.)*2.-1.);return a*a*.68+b*b*.32;}
float star(vec2 p,float r){float a=atan(p.x,p.y),k=6.2832/5.;a=abs(mod(a+k*.5,k)-k*.5);p=length(p)*vec2(cos(a),sin(a));return step(p.x*.72+p.y*1.,r);}
void main(){
  vec3 v=normalize(eye-P),n=normalize(N);if(dot(n,v)<0.)n=-n;
  float sh=shade(P,n),gloss=14.,spec=.05;vec3 c=pow(C.rgb,vec3(2.)),r,extra=vec3(0.);
  if(K==1){
    float d=dot(n,sun);vec3 w=max((vec3(d)+vec3(.20,.10,.07))/(1.+vec3(.20,.10,.07)),0.);
    float s=pow(max(dot(n,normalize(sun+v)),0.),26.)*.16*sh;
    r=c*(around(n)*.62+SUNLIGHT*w*sh*.78)+vec3(1.,.95,.86)*s;o=vec4(seen(r,P),0.);return;
  }
  if(K==2){gloss=200.;spec=.8;}
  else if(K==3){spec=.08;}
  else if(K==4){
    float x=(C.b-.5)*1.3;vec2 q=vec2(C.g,abs(x)-.19);bool arm=q.y>0.&&q.x>.45-q.y*.9;      // x: metres from the middle with the arms held out
    c=arm?sleeve:silk;
    if(!arm){
      float y=q.x;x*=2.43;                     // y: from the hips to the neck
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
    else if(pattern==1||pattern==10)c=mix(c,mark,step(.5,fract(q.y*5.8)));
    // thin satin, pulled tight over the shoulders and loose at the waist and the arms: long ridges that run with the pull, and small creases across them
    vec3 along=arm?vec3(.35,-.94,0.):vec3(-.92,.38,0.);along=normalize(along-n*dot(along,n));vec3 over=cross(n,along);
    float slack=arm?.5:mix(.5,.25,smoothstep(.45,.95,q.x));       // the big folds are in the cloth itself; these are the small ones
    vec2 w=vec2(dot(L,along)*4.,dot(L,over)*13.)+vec2(T*.5,0.);w.y+=1.1*fbm(w*vec2(.7,.3)+3.);
    float f=pleat(w),fx=pleat(w+vec2(.12,0.))-f,fy=pleat(w+vec2(0.,.12))-f;
    n=normalize(n-(over*fy*1.7+along*fx*.7)*slack);
    float sv=dot(normalize(sun+v),along),satin=pow(max(1.-sv*sv,0.),26.)*pow(max(dot(n,normalize(sun+v)),0.),5.);
    c*=mix(1.,.76+.36*f,slack)*mix(.55,1.,smoothstep(.3,.78,C.r));spec=.04;gloss=30.;extra=(c*1.1+.05)*satin*sh*.75;
  }
  else if(K==5){float f=pleat(vec2(L.x*9.+L.y*5.,L.y*24.-L.x*9.)),fy=pleat(vec2(L.x*9.+L.y*5.,L.y*24.-L.x*9.+.12))-f;n=normalize(n-vec3(0.,1.,0.)*fy*.45);c=vec3(.66,.66,.64)*(.90+.12*f);}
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
  o=vec4(seen(lit(c,n,v,sh,gloss,spec)+extra,P),0.);
}`;

// ---- the crowd: whole people close by, and pictures of them, taken as the page opens, further off ----
const FAN_VS = LIGHT + `in vec3 pos;in vec2 nor;in vec4 col;uniform mat4 view,model;out vec3 P,N;out vec4 C;void main(){vec4 p=model*vec4(pos*.000125,1.);P=p.xyz;N=mat3(model)*open(nor);C=col;gl_Position=view*p;}`;
const WORN = `
// Sixteen people and what each wears came with them. On everybody else who has the same shape the coloured cloth is dyed another colour; white, black, grey, skin, hair and straw stay.
vec3 worn(vec3 c,float kind,vec4 seed){
  if(kind<.5||kind>1.5)return c;
  float a=seed.w<.3?0.:seed.y*6.2832,k=cos(a),s=sin(a);vec3 w=vec3(.57735);
  vec3 r=max(c*k+cross(w,c)*s+w*dot(w,c)*(1.-k),0.);
  float l=dot(r,vec3(.30,.55,.15));return mix(vec3(l)*vec3(1.05,1.,.93),r,.30+.45*seed.z*seed.z)*(.72+.45*seed.w);      // dyed cloth is seldom as strong as the brightest of the sixteen
}`;
const FAN_FS = LIGHT + WORN + `in vec3 P,N;in vec4 C;out vec4 o;uniform vec4 seed;
void main(){vec3 v=normalize(eye-P),n=normalize(N);if(dot(n,v)<0.)n=-n;vec3 c=worn(pow(C.rgb,vec3(2.2)),C.a*255.,seed);o=vec4(seen(lit(c,n,v,shade(P,n),14.,.05),P),1.);}`;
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
  f=normalize(mix(f,normalize(cheer.xy-inst.xz),how*.96*smoothstep(.05,.30,up)));face=atan(f.y,f.x);         // whoever stands turns to the race as it comes by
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
  vec3 c=worn(pow(a.rgb/a.a,vec3(2.2)),floor(b.a/a.a*8.+.5),S);
  float sh=shade(P+t*.3,vec3(0,1,0));o=vec4(seen(lit(c,n,normalize(eye-P),sh,14.,.03),P),1.);
}`;

// ---- trees: one of each shape stood in many places; a card carries a spray of leaves ----
const TREE_VS = `in vec3 pos;in vec4 nor;in vec4 inst;in vec2 uv;uniform mat4 view;uniform float time;out vec3 P,N;out vec2 U;out float leaf,tint;
void main(){
  float a=fract(inst.x*.37+inst.z*.71)*6.283,s=inst.w/12.;mat2 r=mat2(cos(a),sin(a),-sin(a),cos(a));vec3 p=pos*s;p.xz=r*p.xz;
  leaf=nor.w;p.x+=min(leaf,1.)*min(s,1.)*sin(time*1.1+inst.x+pos.y)*.03;P=p+vec3(inst.x,inst.y,inst.z);N=nor.xyz;N.xz=r*N.xz;U=uv;tint=fract(inst.x*3.1+inst.z*1.7);gl_Position=view*vec4(P,1.);
}`;
const TREE_CUT = `if(leaf>1.5){vec2 q=U*2.-1.;if(length(q)>.80+.16*sin(atan(q.y,q.x)*5.+tint*40.))discard;}else if(leaf>.2){vec2 q=U*2.-1.;float a=0.;for(int i=0;i<9;i++){float t=float(i)*2.4+tint*6.;vec2 c=vec2(cos(t),sin(t))*(.18+.065*float(i));vec2 d=q-c;float w=t*1.7;d=mat2(cos(w),sin(w),-sin(w),cos(w))*d;a=max(a,1.-length(d*vec2(4.2,7.4)*soft_));}if(a<.12)discard;}`;
const TREE_FS = LIGHT + `in vec3 P,N;in vec2 U;in float leaf,tint;out vec4 o;uniform float soft_;uniform int kind;uniform vec3 dye;
void main(){` + TREE_CUT + `
  vec3 v=normalize(eye-P),n=normalize(N);vec3 c;float sh=shade(P,vec3(0.));
  if(leaf>1.5){                                 // a rose: petals wound round one another, deeper in the middle
    vec2 q=U*2.-1.;float r=length(q),w=fract(r*2.6+atan(q.y,q.x)*.16*3.);c=dye*(.55+.5*smoothstep(0.,.55,w))*(.72+.38*r)*(.8+.4*tint);if(n.y<0.)n=-n;
    o=vec4(seen(lit(c,normalize(n+vec3(0.,.4,0.)),v,sh,14.,.02)+c*SUNLIGHT*.10*sh,P),1.);
  }else if(leaf>.2){
    // planes and elms; gums, greyer and thinner; cypresses; shrubs
    vec3 a=vec3(.036,.076,.016),b=vec3(.092,.140,.036);if(kind==1){a=vec3(.056,.076,.034);b=vec3(.120,.132,.064);}if(kind==2){a=vec3(.018,.042,.014);b=vec3(.036,.066,.022);}if(kind==3){a=vec3(.040,.066,.020);b=vec3(.110,.120,.044);}
    if(kind==4){a=vec3(.022,.052,.014);b=vec3(.062,.108,.030);}
    c=mix(a,b,tint)*(.62+.76*hash(floor(P.xz*(kind==4?14.:3.))+floor(P.y*(kind==4?14.:3.))));
    float t=max(dot(-n,sun),0.)*.5;vec3 r=lit(c,n,v,sh,12.,.03)+c*vec3(1.6,1.9,.6)*t*sh;r*=.42+.58*smoothstep(-.5,.7,n.y+.3);if(kind==4)r*=.55+.45*smoothstep(.2,.6,U.y+n.y*.3);
    o=vec4(seen(r,P),1.);
  }else{c=kind==1?mix(vec3(.46,.41,.35),vec3(.24,.18,.13),smoothstep(.45,.6,fbm(P.xy*vec2(5.,1.7)+P.z))):vec3(.20,.17,.14)*(.6+.7*fbm(P.xy*vec2(7.,3.)));if(dot(n,v)<0.)n=-n;o=vec4(seen(lit(c,n,v,sh,8.,.02),P),1.);}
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
const CLOD_FS = LIGHT + `in vec3 P;in vec2 U;in float T;out vec4 o;void main(){float e=noise(U*2.3+T*50.),b=noise(U*7.+T*90.),turf=smoothstep(.15,.45,U.y+.5*(e-.5)+(T-.6));vec2 q=U*vec2(1.,1.35+T*.6);float r=length(q)+.55*(e-.5)+.22*(b-.5)-turf*.22*step(.5,noise(vec2(U.x*13.+T*30.,1.)));if(r>.66)discard;vec3 n=normalize(vec3(U.x+(b-.5)*1.4,.7,U.y+(e-.5)));vec3 c=mix(vec3(.040,.026,.015)*(.6+.8*b),vec3(.040,.080,.018)*(.6+.7*b),turf);o=vec4(seen(lit(c,n,normalize(eye-P),1.,8.,.01),P),0.);}`;
const SKY_VS = `in vec2 pos;uniform vec3 rx,ry,rz;out vec3 D;void main(){D=rx*pos.x+ry*pos.y+rz;gl_Position=vec4(pos,.99999,1.);}`;
const SKY_FS = LIGHT + `in vec3 D;out vec4 o;void main(){vec3 c=sky(normalize(D))*.88;c=clamp((c*(2.51*c+.03))/(c*(2.43*c+.59)+.14),0.,1.);o=vec4(pow(c,vec3(1./2.2)),1.);}`;
