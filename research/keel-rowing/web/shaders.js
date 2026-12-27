// Keel rowing, the page: how things look. Late on a clear summer afternoon, the sun in the north-west, so that it falls on the boathouses' fronts.
const LIGHT = `
uniform vec3 eye,sun;uniform sampler2DShadow wideShade,nearShade;uniform mat4 wideAt,nearAt;uniform float clip;
float hash(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float noise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){float s=0.,a=.5;for(int i=0;i<4;i++){s+=a*noise(p);p=p*2.03+7.1;a*=.5;}return s;}
vec3 sky(vec3 d){float h=max(d.y,0.);vec3 c=mix(vec3(.62,.76,.90),vec3(.11,.29,.68),pow(h,.6));float s=max(dot(d,sun),0.);c+=vec3(1.,.72,.42)*(pow(s,8.)*.12+pow(s,900.)*4.);
 if(d.y>.02){vec2 q=d.xz/(d.y+.12)*1.3;float k=smoothstep(.52,.85,fbm(q+3.))*smoothstep(.02,.2,d.y);c=mix(c,vec3(1.02,.98,.94),k*.7);}return c;}
float shade(vec3 p,vec3 n){vec4 a=nearAt*vec4(p+n*.012,1.);vec3 q=a.xyz*.5+.5;if(all(greaterThan(q,vec3(.01)))&&all(lessThan(q,vec3(.99)))){float s=0.;for(int i=0;i<4;i++)s+=texture(nearShade,q+vec3(vec2(i&1,i>>1)-.5,0.)*vec3(.0009)-vec3(0,0,.0006));s*=.25;vec3 w=(wideAt*vec4(p+n*.3,1.)).xyz*.5+.5;return min(s,texture(wideShade,w-vec3(0,0,.0012)));}
 vec3 w=(wideAt*vec4(p+n*.25,1.)).xyz*.5+.5;if(any(lessThan(w,vec3(.005)))||any(greaterThan(w,vec3(.995))))return 1.;float s=0.;for(int i=0;i<4;i++)s+=texture(wideShade,w+vec3(vec2(i&1,i>>1)-.5,0.)*vec3(.0006)-vec3(0,0,.0012));return s*.25;}
vec3 lit(vec3 c,vec3 n,vec3 v,float sh,float gloss,float spec){float d=max(dot(n,sun),0.)*sh;vec3 a=mix(vec3(.30,.29,.25),vec3(.52,.62,.78),n.y*.5+.5);vec3 h=normalize(sun+v);float s=pow(max(dot(n,h),0.),gloss)*spec*sh*(gloss+8.)*.04;float f=pow(1.-max(dot(n,v),0.),5.);return c*(a*.5+vec3(3.3,2.85,2.25)*d*.86)+vec3(1.,.93,.8)*s*2.4+sky(reflect(-v,n))*f*spec*.6;}
vec3 seen(vec3 c,vec3 p){float d=distance(p,eye);c=mix(c,vec3(.60,.71,.84),1.-exp(-d*.00016));c*=.92;c=clamp((c*(2.51*c+.03))/(c*(2.43*c+.59)+.14),0.,1.);return pow(c,vec3(1./2.2));}
`;
const STATIC_VS = `in vec3 pos;in vec4 nor,col;uniform mat4 view,model;out vec3 P,N,L;out vec4 C;void main(){vec4 p=model*vec4(pos,1.);P=p.xyz;L=pos;N=mat3(model)*nor.xyz;C=col;gl_Position=view*p;}`;
const STATIC_FS = LIGHT + SOUTHBANK_FRONTS + `in vec3 P,N,L;in vec4 C;out vec4 o;
void main(){if(clip>0.&&P.y<0.)discard;int k=int(C.a*255.+.5);vec3 v=normalize(eye-P),n=normalize(N);if(dot(n,v)<0.)n=-n;vec3 c=pow(C.rgb,vec3(2.2));float gloss=20.,spec=.12;float far=distance(eye,P),fine;
 vec3 t=abs(n.y)>.7?vec3(P.xz,0.):vec3(abs(n.x)>abs(n.z)?P.z:P.x,P.y,0.);vec2 q=t.xy;vec2 step_=fwidth(q);fine=1.-smoothstep(.018,.075,max(step_.x,step_.y));c*=.94+.12*fbm(q*1.7);
 if(k==1){float b=fract(q.y/.17),s=1.-smoothstep(.03,.1,step_.y),w=.14+step_.y*1.2;c*=1.-s*(.62*smoothstep(w,.0,b)*min(1.,.16/w)-.06*b);}
 else if(k==2){vec2 b=q/vec2(.24,.086);b.x+=.5*mod(floor(b.y),2.);vec2 f=fract(b);float m=max(smoothstep(.06,.02,f.x),smoothstep(.14,.06,f.y));c*=mix(1.,.82+.36*hash(floor(b)),fine);c=mix(c,vec3(.36,.31,.26),mix(.12,m*.6,fine));}
 else if(k==3||k==13){vec3 r=reflect(-v,n);r.y=abs(r.y);float f=.10+.9*pow(1.-max(dot(n,v),0.),4.);vec3 e=mix(sky(r),vec3(.10,.13,.08),smoothstep(.22,.05,r.y+.12*fbm(r.xz*14.)));if(k==13)e=mix(e*.22,vec3(.05,.055,.05),.5);o=vec4(seen(mix(c*.25,e,f+.12),P),1.);return;}
 else if(k==4){c*=.9+.2*fbm(q*.6);}
 else if(k==5){float b=fract(q.x/.11);c*=(1.-fine*.65*smoothstep(.2,.05,b))*(.8+.4*hash(vec2(floor(q.x/.11),3.)));}
 else if(k==6){n=normalize(n+vec3(abs(n.x)>.7?0.:1.,0.,abs(n.x)>.7?1.:0.)*sin(q.x*62.)*.35*fine);spec=.35;gloss=30.;}
 else if(k==7){float b=fract(q.y/.09);c*=1.-fine*.4*smoothstep(.3,.0,b);spec=.1;}
 else if(k==8){vec2 b=q*38.+vec2(noise(q*19.),noise(q.yx*23.+7.))*2.2,i=floor(b),f=fract(b)-.5;float h=hash(i+3.);vec3 s=c*(.45+1.1*h);s=mix(s,vec3(dot(s,vec3(.4)))*1.15,step(.78,hash(i.yx+9.)));s*=1.-.55*smoothstep(.3,.62,length(f));c=mix(c*.86,s,fine);}
 else if(k==9){float b=fract(q.y/.32);c*=(1.-fine*.35*smoothstep(.2,.0,b))*(.85+.3*hash(floor(q/vec2(.25,.32))));spec=.05;}
 else if(k==10){spec=.02;}
 else if(k==11){vec2 b=abs(n.y)>.7?L.xz/vec2(.14,3.):q/vec2(.14,3.);c*=mix(1.,.82+.36*hash(floor(b)),fine)*(1.-fine*.5*smoothstep(.1,.0,fract(b.x)));}
 else if(k==12){gloss=140.;spec=.45;}
 else if(k==20){float g=fbm(P.xz*.35),h=fbm(P.xz*9.);c=mix(vec3(.075,.115,.032),vec3(.165,.180,.068),g*.9)*(.7+.6*h);c=mix(c,vec3(.27,.22,.13),smoothstep(.62,.8,fbm(P.xz*.12+9.))*.5);n=normalize(n+vec3(h-.5,0.,fbm(P.zx*9.)-.5)*.5*fine);spec=.03;}
 else if(k==21){vec2 b=q/vec2(.7,.28);b.x+=.5*mod(floor(b.y),2.);c*=.65+.5*hash(floor(b));c*=1.-.4*smoothstep(.12,.0,min(fract(b.x),fract(b.y)));c=mix(c*vec3(.45,.5,.35),c,smoothstep(.02,.3,P.y));}
 else if(k==22){c*=.85+.3*noise(P.xz*22.)*fine;}
 else if(k==23&&abs(n.y)<.5){vec2 b=q/vec2(3.1,3.5),f=fract(b);float w=step(.16,f.x)*step(f.x,.86)*step(.28,f.y)*step(f.y,.84);vec3 r=reflect(-v,n);r.y=abs(r.y);float g=1.-smoothstep(150.,700.,far);c=mix(c,mix(vec3(.03,.045,.06),sky(r)*.8,.28+.3*hash(floor(b))),mix(.45,w*.9,g));c*=1.-(1.-g)*.18*step(fract(q.y/3.5/6.),.12);}
 else if(k==24){vec2 b=q/vec2(.9,.45);b.x+=.5*mod(floor(b.y),2.);c*=.75+.4*hash(floor(b));}
 float sh=shade(P,n);if(k>=40&&k<=60){o=vec4(seen(southbank_front(k,P,n,v,pow(C.rgb,vec3(2.2)),sh),P),1.);return;}vec3 r=lit(c,n,v,sh,gloss,spec);if(k==10)r*=.3;o=vec4(seen(r,P),1.);}`;
// People: four of the poses they were made in, mixed by where in the stroke they are and whether the blade is in.
const CREW_VS = `in vec4 pos,pos1,pos2,pos3;in vec4 nor,nor1,nor2,nor3,col;vec3 open(vec4 q){vec3 n=vec3(q.xy,1.-abs(q.x)-abs(q.y));if(n.z<0.)n.xy=(1.-abs(n.yx))*vec2(n.x<0.?-1.:1.,n.y<0.?-1.:1.);return normalize(n);}uniform mat4 view,model;uniform vec4 part;uniform float mirror;out vec3 P,N;out vec4 C;out vec3 L;flat out float kind;
void main(){vec3 a=(pos.xyz*part.x+pos1.xyz*part.y+pos2.xyz*part.z+pos3.xyz*part.w)*.00025;vec3 n=open(nor)*part.x+open(nor1)*part.y+open(nor2)*part.z+open(nor3)*part.w;a.x*=mirror;n.x*=mirror;vec4 p=model*vec4(a,1.);P=p.xyz;L=a;N=mat3(model)*n;C=col;kind=col.a;gl_Position=view*p;}`;
const CREW_FS = LIGHT + `in vec3 P,N,L;in vec4 C;flat in float kind;out vec4 o;uniform vec3 suit;void main(){if(clip>0.&&P.y<0.)discard;int k=int(kind*255.+.5);vec3 v=normalize(eye-P),n=normalize(N);if(dot(n,v)<0.)n=-n;vec3 c=pow(C.rgb,vec3(2.));if(k==34&&suit.r>0.&&min(C.r,min(C.g,C.b))<.6)c=suit;float sh=shade(P,n),d=dot(n,sun);vec3 r;
 if(k==30){vec3 a=mix(vec3(.34,.30,.24),vec3(.52,.6,.74),n.y*.5+.5);vec3 w=max((vec3(d)+vec3(.13,.085,.065))/(1.+vec3(.13,.085,.065)),0.);float s=pow(max(dot(n,normalize(sun+v)),0.),26.)*.16*sh;r=c*(a*.52+vec3(3.3,2.85,2.25)*w*sh*.8)+vec3(1.,.93,.82)*s+sky(reflect(-v,n))*.05*pow(1.-max(dot(n,v),0.),3.);}
 else if(k==33){float l=noise(vec2(atan(L.x,L.z+.1)*70.,L.y*30.));c*=.72+.5*l;float s=pow(max(1.-abs(dot(n,normalize(sun+v))-.8-.1*l),0.),14.);r=lit(c,n,v,sh,10.,.02)+(c*.6+.02)*s*sh*.45;}
 else if(k==32){r=lit(c,n,v,sh,200.,.8);}else{c*=.96+.08*noise(L.xy*900.);r=lit(c,n,v,sh,14.,.05);}o=vec4(seen(r,P),1.);}`;
const DEPTH_FS = `void main(){}`;
// What the crews have done to the river, from above (water.js): x and y its slope, z foam, w how high.
const PATCH = [32, 9];                // metres of river about the boat you watch that are really raised and hollowed
const STIRRED = `uniform sampler2D fine,wide;uniform vec4 square,reach,patch_;uniform float near_;vec4 stirred(vec2 p){vec2 a=(p-square.xy)/square.zw,b=(p-reach.xy)/reach.zw;vec2 e=abs(a-.5);float k=smoothstep(.5,.47,max(e.x,e.y));return mix(textureLod(wide,b,0.),textureLod(fine,a,0.),k);}
vec2 patched(vec2 p){vec2 q=p-patch_.xy;return vec2(dot(q,patch_.zw),dot(q,vec2(-patch_.w,patch_.z)));}`;
const WATER_VS = STIRRED + `in vec3 pos;uniform mat4 view;out vec3 P;out vec4 S;void main(){P=vec3(pos.x,0.,pos.z);if(near_>.5){P.xz=patch_.xy+patch_.zw*pos.x+vec2(-patch_.w,patch_.z)*pos.z;vec2 e=abs(pos.xz)/vec2(${(PATCH[0] / 2).toFixed(2)},${(PATCH[1] / 2).toFixed(2)});P.y=stirred(P.xz).w*smoothstep(1.,.9,max(e.x,e.y));}S=view*vec4(P,1.);gl_Position=S;}`;
const WATER_FS = LIGHT + STIRRED + `in vec3 P;in vec4 S;out vec4 o;uniform sampler2D mirror;uniform float time;uniform vec4 hull[8];uniform vec4 way[8];
float swell(vec2 p){float t=time;return .5*sin(dot(p,vec2(1.9,.7))+t*1.3)+.45*sin(dot(p,vec2(-1.1,2.3))+t*1.7)+.3*sin(dot(p,vec2(3.7,2.1))-t*2.4)+1.5*(fbm(p*1.6+vec2(t*.22,-t*.13))-.5)+1.*(fbm(p*5.1-vec2(t*.35,t*.2))-.5);}
void main(){if(near_<.5){vec2 e=abs(patched(P.xz));if(e.x<${(PATCH[0] / 2 - .3).toFixed(2)}&&e.y<${(PATCH[1] / 2 - .3).toFixed(2)})discard;}for(int i=0;i<8;i++){vec2 q=P.xz-hull[i].xy;float t=abs(dot(q,way[i].xy))/max(hull[i].z,.1);if(t<.8&&abs(dot(q,vec2(-way[i].y,way[i].x)))<hull[i].w*.95*(1.-pow(t,2.3)))discard;}       // no water inside the boats
 vec3 v=eye-P;float d=length(v);v/=d;float calm=.35+.65*smoothstep(.35,.65,fbm(P.xz*.035+time*.01));float a=.010*calm,e=.04+d*.002;vec2 g=vec2(swell(P.xz+vec2(e,0))-swell(P.xz-vec2(e,0)),swell(P.xz+vec2(0,e))-swell(P.xz-vec2(0,e)))/(2.*e)*a;float foam=0.;
 vec4 st=stirred(P.xz);
 for(int i=0;i<8;i++){if(way[i].w<=0.)continue;vec2 q=P.xz-hull[i].xy,f=way[i].xy;float along=-dot(q,f),side=dot(q,vec2(-f.y,f.x)),L=hull[i].z,s=way[i].z,b=along-L;if(b< -2.*L||b>60.||abs(side)>4.)continue;
  // the water she has slid through lies smoother than the rest, and a thread of foam follows each side of her
  if(b>0.)g*=1.-.75*exp(-pow(side/(.35+b*.02),2.))*exp(-b*.05);foam+=.35*exp(-pow((abs(side)-hull[i].w*.9)/.05,2.))*smoothstep(1.2,.0,abs(along+L-.6))*min(s*.2,1.);}
 g=g*(1.-.6*min(length(st.xy)*2.,1.))+st.xy;if(st.z>.002)foam+=st.z*(.35+1.4*smoothstep(.3,.7,fbm(P.xz*27.)));
 vec3 n=normalize(vec3(-g.x,1.,-g.y));vec2 uv=S.xy/S.w*.5+.5;float far=1./(1.+d*.02);vec2 bend=n.xz*(.55*far+.05);vec3 m=vec3(0.);for(int i=-2;i<=2;i++)m+=pow(texture(mirror,clamp(uv+bend+vec2(0.,float(i)*.0022*(1.+20.*far*calm)),.002,.998)).rgb,vec3(2.2));m/=5.;
 float c=max(dot(n,v),0.),f=.025+.975*pow(1.-c,5.);f=clamp(f,0.,.93);float sh=shade(P,vec3(0,1,0));vec3 body=vec3(.088,.082,.040)*(.55+1.0*sh*max(sun.y,0.));vec3 r=reflect(-v,n);float near_=1.-smoothstep(4.,60.,d);vec3 n2=normalize(n+vec3(noise(P.xz*7.+time*1.3)-.5,0.,noise(P.zx*7.-time*1.1)-.5)*.14+vec3(noise(P.xz*43.-time*3.)-.5,0.,noise(P.zx*43.+time*3.)-.5)*(.05+.22*near_));float s=pow(max(dot(reflect(-v,n2),sun),0.),420.)*1.3*sh;vec3 q=mix(body,m*1.05,f)+vec3(1.,.86,.62)*s;q=mix(q,vec3(.80,.82,.80)*(.45+.55*sh),clamp(foam,0.,.8));
 float fog=1.-exp(-d*.00016);q=mix(q,vec3(.60,.71,.84)*.92,fog*.7);q=clamp((q*(2.51*q+.03))/(q*(2.43*q+.59)+.14)*1.,0.,1.);o=vec4(pow(q,vec3(1./2.2)),1.);}`;
const SKY_VS = `in vec3 pos;uniform mat4 back;out vec3 D;void main(){vec4 a=back*vec4(pos.xy,1.,1.);D=a.xyz/a.w;gl_Position=vec4(pos.xy,1.,1.);}`;
const SKY_FS = LIGHT + `in vec3 D;out vec4 o;void main(){vec3 c=sky(normalize(D-eye))*.92;c=clamp((c*(2.51*c+.03))/(c*(2.43*c+.59)+.14),0.,1.);o=vec4(pow(c,vec3(1./2.2)),1.);}`;
// Trees: one of each shape, stood in many places. A leaf card carries a spray of leaves.
const TREE_VS = `in vec3 pos;in vec4 nor,inst;in vec2 uv;uniform mat4 view;uniform float time;out vec3 P,N;out vec2 U;out float leaf,tint;void main(){float a=fract(inst.x*.37+inst.z*.71)*6.283,s=inst.w/12.;mat2 r=mat2(cos(a),sin(a),-sin(a),cos(a));vec3 p=pos*s;p.xz=r*p.xz;leaf=nor.w;p.x+=leaf*sin(time*1.1+inst.x+pos.y)*.03;P=p+vec3(inst.x,inst.y,inst.z);N=nor.xyz;N.xz=r*N.xz;U=uv;tint=fract(inst.x*3.1+inst.z*1.7);gl_Position=view*vec4(P,1.);}`;
const TREE_CUT = `if(leaf>.2){vec2 q=U*2.-1.;float a=0.;for(int i=0;i<9;i++){float t=float(i)*2.4+tint*6.;vec2 c=vec2(cos(t),sin(t))*(.18+.065*float(i));vec2 d=q-c;float w=t*1.7;d=mat2(cos(w),sin(w),-sin(w),cos(w))*d;a=max(a,1.-length(d*vec2(4.2,7.4)));}if(a<.12)discard;}`;
const TREE_FS = LIGHT + `in vec3 P,N;in vec2 U;in float leaf,tint;out vec4 o;void main(){if(clip>0.&&P.y<0.)discard;` + TREE_CUT + `vec3 v=normalize(eye-P),n=normalize(N);vec3 c;float sh=shade(P,vec3(0.));if(leaf>.2){c=mix(vec3(.060,.110,.022),vec3(.125,.165,.040),tint)*(.75+.5*hash(floor(P.xz*3.)));float t=max(dot(-n,sun),0.)*.5;vec3 r=lit(c,n,v,sh,12.,.03)+c*vec3(1.6,1.9,.6)*t*sh;r*=.55+.45*smoothstep(-.4,.7,n.y+.3);o=vec4(seen(r,P),1.);}else{c=vec3(.23,.20,.16)*(.6+.7*fbm(P.xy*vec2(7.,3.)));if(dot(n,v)<0.)n=-n;o=vec4(seen(lit(c,n,v,sh,8.,.02),P),1.);}}`;
const TREE_DEPTH = `in vec3 P,N;in vec2 U;in float leaf,tint;void main(){` + TREE_CUT + `}`;
