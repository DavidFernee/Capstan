// Shows a game written in Capstan and carries hands to it. What is where, what moves and every word come from Capstan by the live_
// functions; here are only the graphics card, the clock and the hands. README.md says what each function must do.
//
//   const game = await Live.start({canvas, wasm, baked, hands, ...});   game.play(players);
const Live = (() => {
'use strict';
const FINE = 1 / 16000, WAY = 1 / 16777216, TICK = 1000 / 60, KEPT = { dull: 0, earth: 1, leaf: 2, coat: 3, pane: 4, steel: 5, ripple: 6, rubber: 7 };

// ---- shaders ----
const HEAD = `#version 300 es
precision highp float; precision highp int; precision highp sampler2DArray;
uniform vec3 sun, sunlight; uniform float clock, thick, logz, rain, wetair; uniform vec4 lamp[8]; uniform vec3 lampc[8]; uniform int lamps;
// Lamps: where from the eye, how far they reach; colour. No shadow of their own.
float roofed=1e6; // under a roof, no lamp from this far overhead
vec3 lamps_on(vec3 p,vec3 n,float wrap){ vec3 o=vec3(0.); for(int i=0;i<lamps;i++){ vec3 l=lamp[i].xyz-p; if(l.y>roofed) continue; float d2=dot(l,l),r=lamp[i].w,k=max(1.-d2/(r*r),0.); o+=lampc[i]*k*k*max((dot(n,l)/sqrt(d2+.01)+wrap)/(1.+wrap),0.)/(1.+d2*14./(r*r)); } return o; }
float r2(vec2 a){ a=fract(a*vec2(.1031,.1030)); a+=dot(a,a.yx+33.33); return fract((a.x+a.y)*a.x); }
float n2(vec2 a){ vec2 i=floor(a),u=fract(a); u=u*u*(3.-2.*u); return mix(mix(r2(i),r2(i+vec2(1,0)),u.x),mix(r2(i+vec2(0,1)),r2(i+vec2(1,1)),u.x),u.y); }
float f2(vec2 a){ float s=0.,k=.5; for(int i=0;i<5;i++){ s+=n2(a)*k; a=mat2(1.6,1.2,-1.2,1.6)*a+3.1; k*=.5; } return s; }
float down(float hi,float lo,float x){ return 1.-smoothstep(lo,hi,x); } // 1 at lo, 0 at hi
` + Light.SKY + `
vec3 air(vec3 d){ return sky_seen(d,1.); }
// Lamps light the wet air about them: what lies along the way to p, worked out rather than stepped through.
vec3 glows(vec3 p){ vec3 o=vec3(0.); if(wetair<=0.) return o; float d=length(p); vec3 v=p/d; for(int i=0;i<lamps;i++){ float b=dot(lamp[i].xyz,v),h=sqrt(max(dot(lamp[i].xyz,lamp[i].xyz)-b*b,.02)); o+=lampc[i]*(atan((d-b)/h)+atan(b/h))/h; } return o*wetair; }
vec3 far(vec3 c,vec3 p){ float d=length(p),low=exp(-max(p.y,0.)*.0016); vec3 v=normalize(vec3(p.x,max(p.y,0.)+.03*d,p.z)); return mix(sky_seen(v,3.5),c,exp(-d*thick*low))+glows(p); }`;
const OUT = `
#ifdef LOGZ
#define DEEP gl_FragDepth=log2(max(1e-6,1.+hold))*logz;
#else
#define DEEP
#endif`;
const SHADE = Light.GRAIN + `
uniform highp sampler2DShadow dark0, dark1; uniform float shadowed; uniform mat4 under[4]; uniform vec4 size_[4]; uniform int unders;
float tap(highp sampler2DShadow t,vec3 s,float b,float step_){ float o=0.; for(int i=0;i<4;i++) o+=texture(t,vec3(s.xy+(vec2(float(i&1),float(i>>1))-.5)*step_,s.z-b)); return o*.25; }
bool in_(vec3 s){ return s.x>.01&&s.y>.01&&s.x<.99&&s.y<.99&&s.z<1.; }
float lit(vec4 a,vec4 b,float slope){ if(shadowed<.5) return 1.; vec3 s=a.xyz*.5+.5; if(in_(s)) return tap(dark0,s,.0006+.0016*(1.-slope),1.4/2048.); s=b.xyz*.5+.5; if(in_(s)) return tap(dark1,s,.0008+.0022*(1.-slope),1.4/2048.); return 1.; }
// What stands close overhead keeps the sky off the ground.
float open_(vec3 p){ float o=1.; for(int i=0;i<unders;i++){ vec3 q=(under[i]*vec4(p,1.)).xyz; vec2 e=max(abs(q.xz)-size_[i].xz,0.); float d=length(e),h=max(-q.y-size_[i].y,0.); o*=1.-.78*exp(-d*1.9)*exp(-h*.9)*step(q.y,size_[i].y); } return o; }
vec3 sky_on(vec3 n){ return sky_light(n); }
float shiny(vec3 n,vec3 v,float rough){ vec3 h=normalize(sun+v); float a=rough*rough,d=max(dot(n,h),0.),q=d*d*(a*a-1.)+1.; return a*a/(3.14*q*q)*.25; }`;
const VS = HEAD + `
layout(location=0) in vec3 pos; layout(location=1) in vec4 nor; layout(location=2) in vec4 rgb; layout(location=3) in vec4 at_; layout(location=4) in vec4 m0_; layout(location=5) in vec4 m1; layout(location=6) in vec4 m2;
uniform mat4 view,near_,wide_; uniform vec3 eye; uniform float still,sway,carpet,step_,side_,cell_; uniform vec2 edge_; uniform vec4 floors[8]; uniform highp sampler2D high_; uniform sampler2D paint_; out vec3 p,n,c,q,own; out vec2 card; flat out float stuff,picture; out vec4 l0,l1; out float hold; flat out float seed;
// still: a copy that stands on the ground, at + turn, size. Otherwise a thing with its own place (from the eye) and axes.
// Grass close about the eye, where the ground is green and no floor is laid (floors: up to eight, each x0, z0, x1, z1 in metres): one tuft to each square of a mat that goes along with the eye but whose tufts stay where they are.
bool grown(out vec3 o,out vec2 how){ int n=int(side_); vec2 id=vec2(float(gl_InstanceID%n),float(gl_InstanceID/n))-side_*.5+floor(eye.xz/step_); vec2 g=(id+vec2(r2(id),r2(id+57.)))*step_; vec2 u=(g-edge_)/cell_; ivec2 i=ivec2(floor(u)); vec2 f=u-vec2(i); int most=textureSize(high_,0).x-1; if(i.x<0||i.y<0||i.x>=most||i.y>=most) return false;
 float a=texelFetch(high_,i,0).r,b=texelFetch(high_,i+ivec2(1,0),0).r,c=texelFetch(high_,i+ivec2(0,1),0).r,d=texelFetch(high_,i+ivec2(1,1),0).r; float h=f.x>=f.y?a+(b-a)*f.x+(d-b)*f.y:a+(c-a)*f.y+(d-c)*f.x; vec3 t=texture(paint_,(u+.5)/float(most+1)).rgb; float green=smoothstep(.00,.10,t.g-t.r*.80)*step(max(abs(b-a),abs(c-a)),cell_*.55); float r=length(g-eye.xz)/(side_*step_*.5); float k=r2(id+91.); if(k>green*.95+.02||t.r<.24) return false; o=vec3(g.x,h,g.y); for(int j=0;j<8;j++) if(all(greaterThan(g,floors[j].xy))&&all(lessThan(g,floors[j].zw))) return false; how=vec2(k*61.,(.45+.75*r2(id+13.))*(.55+.45*green)*down(1.,.72,r)); return how.y>.02; }
void main(){ vec3 v=pos,w=normalize(nor.xyz); own=w; q=pos; stuff=floor(nor.w*127.+.5); int code=int(rgb.a*255.+.5)-1; picture=code<0||stuff!=2.?-1.:float(code>>2); code&=3; card=vec2(code==1||code==2?1.:0.,code>1?1.:0.); seed=0.; vec4 at=at_,m0=m0_; if(carpet>.5){ vec3 o; vec2 h; if(!grown(o,h)){ gl_Position=vec4(2.,2.,2.,1.); return; } at=vec4(o,0.); m0=vec4(h,0.,0.); } if(still>.5){ float s=sin(m0.x),k=cos(m0.x); v*=m0.y; v=vec3(v.x*k+v.z*s,v.y,v.z*k-v.x*s); w=vec3(w.x*k+w.z*s,w.y,w.z*k-w.x*s); seed=fract(at.x*.37+at.z*.73); if(stuff==2.){ float g=sin(clock*1.7+at.x*.21+at.z*.17)*.6+sin(clock*4.3+pos.x*1.9+at.z)*.4; v.xz+=vec2(.05,.035)*g*min(max(pos.y,0.)*(pos.y<1.6?1.3:.3),1.6)*sway; } p=v+at.xyz-eye; }
 else { p=m0.xyz*v.x+m1.xyz*v.y+m2.xyz*v.z+at.xyz; w=m0.xyz*w.x+m1.xyz*w.y+m2.xyz*w.z; }
 n=w; c=rgb.rgb; l0=near_*vec4(p,1.); l1=wide_*vec4(p,1.); gl_Position=view*vec4(p,1.); hold=gl_Position.w; }`;
// A body bent by its bones: every corner knows three of them and how much of the second and the third. The third's number is in the top bits of the first two.
const BVS = HEAD + `
layout(location=0) in vec3 pos; layout(location=1) in vec4 nor; layout(location=2) in vec4 rgb; layout(location=7) in vec4 two; uniform mat4 view,near_,wide_; uniform mat4x3 bone[31]; out vec3 p,n,c,q,own; out vec2 card; flat out float stuff,picture; out vec4 l0,l1; out float hold; flat out float seed;
void main(){ int a=int(two.x+.5),b=int(two.y+.5),e=(a>>5)|((b>>5)<<3); float k=two.z/255.,h=two.w/255.; mat4x3 m=bone[a&31]*(1.-k-h)+bone[b&31]*k+bone[e]*h; p=m*vec4(pos,1.); n=mat3(m)*nor.xyz; own=nor.xyz; q=pos; picture=-1.; card=vec2(0.); c=rgb.rgb; stuff=floor(nor.w*127.+.5); seed=0.; l0=near_*vec4(p,1.); l1=wide_*vec4(p,1.); gl_Position=view*vec4(p,1.); hold=gl_Position.w; }`;
// Rain: short lines in a box that goes with the eye, each falling its own line and wrapped round. None under a roof, by the shadow the roof casts.
const RVS = HEAD + `
uniform mat4 view,near_,wide_; uniform vec3 eye,wind; uniform highp sampler2DShadow dark0,dark1; out float fade; float h1(float a){ return fract(sin(a*12.9898)*43758.547); }
void main(){ float i=float(gl_VertexID/2),e=float(gl_VertexID&1); vec3 box=vec3(18.,13.,18.),v=wind+vec3(0.,-11.-3.*h1(i+.3),0.); vec3 at=vec3(h1(i),h1(i+.7),h1(i+1.9))*box+v*clock; vec3 p=mod(at-eye,box)-box*.5; vec3 q=p+v*.034*e; float d=length(p); fade=down(9.,3.,d)*smoothstep(.5,1.4,d); vec4 s=near_*vec4(p,1.); vec3 u=s.xyz*.5+.5; if(u.x>0.&&u.y>0.&&u.x<1.&&u.y<1.&&u.z<1.&&textureLod(dark0,vec3(u.xy,u.z-.001),0.)<.5) fade=0.; gl_Position=view*vec4(q,1.); }`;
const RFS = HEAD + `in float fade; out vec4 o; void main(){ o=vec4(sky_light(vec3(0.,1.,0.))*1.15+.01,fade*.26*rain); }`;
// Real country laid over the painted ground: two pictures from above about the middle, near and far. land_: half their widths, m; how much of them shows by the
// middle and out past the near one. A picture keeps the root of the light a place gives back, over .45.
const OVER = `
uniform sampler2D landn_,landf_; uniform vec4 land_;
vec3 country(vec2 w,vec3 c){ if(land_.y<=0.) return c; float r=max(abs(w.x),abs(w.y)); vec3 t=mix(texture(landf_,w/land_.y*.5+.5).rgb,texture(landn_,w/land_.x*.5+.5).rgb,1.-smoothstep(.8,.98,r/land_.x)); t=pow(t*t*1.15,vec3(1./2.2)); return mix(c,t,mix(land_.z,land_.w,smoothstep(.45,.85,r/land_.x))); }`;
const FS = HEAD + SHADE + Light.LEAVES + OUT + OVER + `
in vec3 p,n,c,q,own; in vec2 card; flat in float stuff,picture,seed; in vec4 l0,l1; in float hold; out vec4 o; uniform vec4 tint; uniform float mud; uniform vec3 eye;
float n3(vec3 a){ return mix(n2(a.xy+floor(a.z)*17.3),n2(a.xy+floor(a.z)*17.3+17.3),smoothstep(0.,1.,fract(a.z))); }
void main(){ vec3 v=-normalize(p),w=normalize(n),a=pow((int(stuff+.5)==1?country(p.xz+eye.xz,c):c)*tint.rgb,vec3(2.2)); vec3 face=cross(dFdx(p),dFdy(p)); if(dot(face,v)<0.) face=-face; float away=dot(w,face); if(away<0.&&stuff!=2.) w=stuff==13.?normalize(w-face*away*1.05):-w; // skin is shut all round: a soft slope that leans off its own flat is bent back to it, not turned over
 float d=length(p),s=dot(w,sun),rough=.9,f0=.03,k=lit(l0,l1,max(s,0.)),lake=0.,hole=1.; vec3 e,m=normalize(own); int is=int(stuff+.5);
 if(is==2){ float there=1.; if(picture>=0.){ vec2 t; there=leaf(card,picture,t); if(there<.03) discard; a*=t.r*1.55; a=mix(a,vec3(dot(a,vec3(.33)))*vec3(1.45,1.15,.62),t.g*.55); if(picture>2.){ w=normalize(w+vec3(0.,.4,0.)); a=mix(vec3(dot(a,vec3(.35,.5,.15))),a,.74)*vec3(.92,.86,.98); } } a*=.80+.40*seed; float back=pow(max(dot(-v,sun),0.),3.); e=a*(sunlight*((.30+.70*max(s,0.))*mix(.12,1.,k)*.62+(back*.7+.12)*k*vec3(.95,1.05,.5))+sky_on(normalize(w+vec3(0.,.35,0.)))*.95+lamps_on(p,w,.6)); o=vec4(far(e,p),there); DEEP return; }
 if(is==10){ o=vec4(far(a*16.,p),1.); DEEP return; }
 if(is==3){ float t=n3(q*vec3(1.05,1.5,1.05)+4.)*.65+n3(q*2.7+9.)*.35; vec3 g=t<.42?vec3(.052,.060,.032):t<.55?vec3(.115,.112,.058):t<.64?vec3(.165,.128,.070):vec3(.082,.098,.048); a=mix(a,g,.80); Grain f=wrapped(q,m,1.6,4.,p,w,.07); a*=mix(vec3(1.),f.tint,.22); float dirt=down(.35,-.95,q.y+n3(q*3.)*.5+(f.high-.6))*.75+.10*n3(q*8.)+smoothstep(.7,1.,w.y)*.16; a=mix(a,vec3(.33,.135,.060)*f.tint,clamp(dirt,0.,1.)*mud); rough=.62; f0=.035; }
 else if(is==4){ a=vec3(.012,.017,.018); rough=.08; f0=.07; }
 else if(is==5){ Grain f=wrapped(q,m,1.1,4.,p,w,.25); rough=.42+.25*(f.high-.6); f0=.14; float rust=smoothstep(.56,.86,n3(q*vec3(1.7,.8,1.7)+3.)+(f.high-.6)*.5)*.5; a=mix(a*f.tint*.9,vec3(.26,.105,.045)*f.tint,rust); rough=mix(rough,.9,rust); }
 else if(is==7){ a=mix(a,vec3(.27,.12,.058),.42*mud*n3(q*4.)*1.5); rough=.85; }
 else if(is==8){ Grain f=wrapped(q,m,1.2,5.,p,w,1.); a*=f.tint; float grime=n3(vec3(q.x*.9,q.y*.35,q.z*.9)); a=mix(a,vec3(.20,.092,.045)*f.tint,smoothstep(.55,.9,grime+max(.5-q.y*.8,0.)*.5)*.55); a*=.84+.3*n2(vec2((abs(m.x)>abs(m.z)?q.z:q.x)*3.,q.y*.4)); rough=f.rough; f0=.06; hole=f.hollow; }
 else if(is==9){ Grain f=wrapped(q,m,2.6,4.,p,w,m.y>.7?.35:.10); a*=mix(vec3(1.),f.tint,m.y>.7?.6:.22)*(.78+.38*n3(q*vec3(1.1,.6,1.1))); a*=mix(.62,1.,smoothstep(0.,.5,q.y-4.2+n3(q*3.)*.3+(m.y>.7?1.:0.))); rough=max(f.rough,.82); hole=f.hollow; }
 else if(is==11){ Grain f=wrapped(q,m,3.4,4.,p,w,1.); a*=f.tint*(.74+.45*n3(q*vec3(.35,1.,.35))); rough=.55; f0=.04; hole=f.hollow; if(m.y>.7){ a=mix(a,vec3(.27,.095,.042)*f.tint,smoothstep(.45,.75,n3(vec3(q.x*.35,7.,q.z*.35))*.7+n3(vec3(q.x*1.9,3.,q.z*1.9))*.4)*.8); lake=smoothstep(.02,.16,smoothstep(.50,.72,n2(q.xz*.26)*.62+n2(q.xz*.9+5.)*.38)-f.high*.35)*rain; } }
 else if(is==12||is==19){ if(is==19){ vec3 b=q*vec3(1.,.75,1.); b+=.05*(vec3(n3(q*21.),n3(q*21.+7.),n3(q*21.+15.))-.5); float g=n3(b*8.+3.)*.7+n3(b*17.+11.)*.3,h=n3(b*9.+31.)*.7+n3(b*23.+5.)*.3; a*=g<.40?vec3(.36,.42,.34):h>.60?vec3(1.75,1.5,1.2):g>.62?vec3(.86,.62,.44):vec3(1.); if(h<.27) a*=.42; } Grain f=wrapped(q,m,.13,6.,p,w,.7*down(9.,3.,d)); a*=mix(vec3(1.),f.tint,down(9.,2.,d))*(.80+.34*n3(q*6.)); rough=.95; f0=.012; hole=f.hollow; }
 else if(is==13){ float pore=n3(q*420.)*down(1.6,.5,d); a=mix(vec3(dot(a,vec3(.35,.5,.15))),a,.70); a*=.88+.16*n3(q*34.)+.12*pore; a=mix(a,a*vec3(1.08,.88,.82),n3(q*13.)*.5); a=mix(a,vec3(.20,.085,.045),smoothstep(.52,.85,n3(q*19.+5.))*.35*mud); w=normalize(w+(vec3(n3(q*330.),n3(q*330.+9.),n3(q*330.+21.))-.5)*.10*down(1.6,.5,d)); rough=.74-.08*pore; f0=.014; }
 else if(is==14){ Grain f=wrapped(q.yxz,m.yxz,.22,7.,p,w,.4); a*=mix(vec3(1.),f.tint,.7); rough=.42; f0=.05; }
 else if(is==17){ float fine=n3(q*900.)*down(1.2,.4,d); a*=.90+.10*fine+.12*n3(q*30.); w=normalize(w+(vec3(n3(q*600.),n3(q*600.+9.),n3(q*600.+21.))-.5)*.06*down(1.2,.4,d)); rough=.58; f0=.035; }
 else if(is==18){ Grain f=wrapped(m.y>.6||abs(m.z)<.5?q.yzx:q.yxz,m.y>.6||abs(m.z)<.5?m.yzx:m.yxz,1.15,7.,p,w,.45); float at=(m.y>.6?q.z:q.y)/.155,board=floor(at),gap=smoothstep(.02,.07,min(fract(at),1.-fract(at))); a*=mix(vec3(1.),f.tint,.8)*(.80+.45*r2(vec2(board,floor(q.x*.7)+floor(q.z*.7))))*mix(.35,1.,gap); hole=f.hollow*mix(.5,1.,gap); a=mix(a,vec3(.26,.19,.12)*f.tint,smoothstep(.60,.80,n3(q*3.1)+(f.high-.5)*.4)*.7); rough=.9; }
 else if(is==20){ float lock=n3(q*vec3(150.,26.,150.)),hair_=n3(q*vec3(620.,60.,620.))*down(2.5,.6,d); a*=.62+.55*lock+.3*hair_; w=normalize(w+(vec3(n3(q*vec3(210.,30.,210.)),0.,n3(q*vec3(210.,30.,210.)+9.))-.45)*.5*down(4.,1.,d)); rough=.52; f0=.03; hole=.55+.45*lock; }
 else if(is==22){ a*=.72+.42*n3(q*38.)*n3(q*9.+4.)*2.; w=normalize(w+(vec3(n3(q*170.),n3(q*170.+9.),n3(q*170.+21.))-.5)*.16*down(2.5,.6,d)); rough=.74; f0=.03; }
 else if(is==21){ rough=.10; f0=.025; }
 else if(is==15){ Grain f=wrapped(q,vec3(m.x,0.,m.z),1.5,7.,p,w,1.); a*=f.tint; hole=f.hollow; rough=.95; }
 else if(is==16){ Grain f=wrapped(q,m,2.2,3.,p,w,1.); a*=f.tint; hole=f.hollow; rough=.9; }
 else { Grain f=wrapped(q,m,1.7,4.,p,w,.22); a*=mix(vec3(1.),f.tint,.5)*(.84+.32*n3(q*5.)); hole=f.hollow; }
 if(rain>0.&&is!=9){ float run=rain*clamp(w.y*.6+.55,0.,1.); a*=1.-(is==13?.04:.30)*rain; rough=mix(rough,.26,(is==12||is==19?.04:is==13?.06:is==20||is==21?.1:is==22?.22:.62)*run); f0=max(f0,is==12||is==19?.012:is==13?.016:.032*rain+.008); }
 if(lake>0.){ w=normalize(mix(w,vec3(0.,1.,0.)+vec3(n2(q.xz*5.+clock*1.3)-.5,0.,n2(q.xz*5.+30.-clock*1.1)-.5)*.05,lake)); a=mix(a,vec3(.05,.03,.02),lake*.7); rough=mix(rough,.04,lake); }
 s=max(dot(w,sun),0.); float fres=f0+(1.-f0)*pow(1.-max(dot(w,v),.10),5.)*(1.-rough*.85)*(is==13?.14:is==12||is==19?.35:1.); vec3 r=reflect(-v,w); float shut=clamp(.80+.45*w.y,.35,1.)*hole; if(is==12||is==19||is==13||is==20||is==22) shut=clamp(1.02+.34*w.y,.66,1.25)*mix(1.,hole,.7); if(is==9){ shut=.30*hole; s=0.; roofed=4.5; } if(is==13) s=max((dot(w,sun)+.25)/1.25,0.);
 e=a*(sunlight*s*k+sky_on(w)*shut+lamps_on(p,w,is==13?.7:is==12||is==19?.3:0.))+sunlight*shiny(w,v,rough)*fres*s*k*3.+mix(sky_light(r),sky_seen(r,rough*7.),smoothstep(-.06-.5*rough,.06+.5*rough,r.y))*fres*hole*(is==9?.08:1.); for(int i=0;i<lamps;i++){ vec3 l=lamp[i].xyz-p; float d2=dot(l,l),k3=max(1.-d2/(lamp[i].w*lamp[i].w),0.); if(l.y<roofed) e+=lampc[i]*k3*k3*pow(max(dot(r,l/sqrt(d2+.01)),0.),mix(120.,8.,rough))*fres*3.; }
 o=vec4(far(e,p),1.); DEEP }`;
const GVS = HEAD + `
layout(location=0) in vec3 pos; layout(location=1) in vec4 nor; layout(location=2) in vec4 rgb; uniform mat4 view,near_,wide_; uniform vec3 eye; out vec3 p,n,c; out vec2 w; out float up; out vec4 l0,l1; out float hold;
void main(){ p=pos-eye; w=pos.xz; up=pos.y; n=nor.xyz; c=rgb.rgb; l0=near_*vec4(p,1.); l1=wide_*vec4(p,1.); gl_Position=view*vec4(p,1.); hold=gl_Position.w; }`;
const GFS = HEAD + SHADE + OUT + OVER + `
in vec3 p,n,c; in vec2 w; in float up; in vec4 l0,l1; in float hold; out vec4 o; uniform float tide,mirror; uniform mat4 view; uniform vec4 pane_; uniform vec2 range; uniform sampler2D drawn_; uniform highp sampler2D depth_;
// What stands beyond a puddle, seen in it: a line followed across what has been drawn so far, until it goes behind something.
vec4 mirrored(vec3 at,vec3 way){ if(mirror<.5) return vec4(0.); float t=.25,last=0.; for(int i=0;i<22;i++){ vec4 s=view*vec4(at+way*t,1.); if(s.w<.1) return vec4(0.); vec2 u=s.xy/s.w*.5+.5; if(u.x<0.||u.y<0.||u.x>1.||u.y>1.) return vec4(0.); float d=textureLod(depth_,pane_.xy+u*pane_.zw,0.).r,z=2.*range.x*range.y/(range.y+range.x-(d*2.-1.)*(range.y-range.x));
  if(d>.06&&d<1.&&z<s.w&&s.w-z<(t-last)*1.6+.4){ for(int j=0;j<5;j++){ float half_=(last+t)*.5; s=view*vec4(at+way*half_,1.); u=s.xy/s.w*.5+.5; d=textureLod(depth_,pane_.xy+u*pane_.zw,0.).r; z=2.*range.x*range.y/(range.y+range.x-(d*2.-1.)*(range.y-range.x)); if(z<s.w) t=half_; else last=half_; } vec2 e=min(u,1.-u); return vec4(textureLod(drawn_,pane_.xy+u*pane_.zw,0.).rgb,smoothstep(0.,.06,min(e.x,e.y))); } last=t; t*=1.32; } return vec4(0.); }
// Laid twice, the second time large and turned, so that no pattern shows from a height.
Grain spread_(vec2 w,float size,float k){ vec2 t=mat2(.8,.6,-.6,.8)*w; return blend(grain(w/size,k),grain(t/(size*4.3)+.37,k),.38); }
void main(){ vec3 C=country(w,c),m=normalize(n),flat_n=m,a=pow(C,vec3(2.2)); a=mix(vec3(dot(a,vec3(.35,.5,.15))),a,.86)*.92; float d=length(p),flat_=smoothstep(.72,.93,m.y),k2=clamp(1.-d/16.,0.,1.);
 float green=smoothstep(-.01,.05,C.g-C.r*.80),wide=n2(w*.09)*.6+n2(w*.31)*.4,mid=n2(w*1.3); vec3 red=mix(a,vec3(.34,.115,.048),green*.75),live=mix(a,vec3(.16,.19,.065),.35);
 Grain g=spread_(w,2.6,0.),mudd=spread_(w,3.7,1.),grass=spread_(w,1.35,2.); float low=smoothstep(.45,.62,n2(w*.21)*.62+n2(w*.83+5.)*.38);
 g=over(g,mudd,smoothstep(.25,.75,low*rain+(wide-.5)*.8)); vec3 t=red*g.tint; float cover=green*flat_*smoothstep(.12,.62,wide*.55+mid*.45+green*.18); Grain both=over(g,grass,cover*.9); float turf=clamp((both.tint.g-g.tint.g)/(grass.tint.g-g.tint.g+(grass.tint.g>=g.tint.g?1e-3:-1e-3)),0.,1.); a=mix(t,live*grass.tint*1.35,mix(turf,cover,smoothstep(20.,90.,d))); g=both;
 float rock=1.-flat_; vec2 lean=g.lean; float hole=g.hollow,rough=.93; m=normalize(m+vec3(lean.x,0.,lean.y)*1.1);
 if(rock>.01){ vec3 q=vec3(w.x,up,w.y),n2_=flat_n; Grain f=wrapped(q,flat_n,5.5,3.,p,n2_,1.); a=mix(a,C*C*vec3(1.)*f.tint*mix(.9,1.,n2(vec2(up*.6,w.x*.05))),rock); m=normalize(mix(m,n2_,rock)); hole=mix(hole,f.hollow,rock); }
 a*=.80+.34*wide; float wet=1.-smoothstep(tide+.05,tide+.75,up+(mid-.5)*.3),pool=0.,damp=max(wet,rain*.75);
 // Water lies in the low places first: the grain's own height says where, dot by dot.
 if(rain>0.){ float level=smoothstep(.60,.74,n2(w*.21)*.62+n2(w*.83+5.)*.38+.03)*smoothstep(.965,.993,flat_n.y); pool=smoothstep(.0,.16,level*1.05-g.high*.72)*rain; damp=max(damp,smoothstep(0.,.5,level)*rain); }
 a*=1.-.50*damp; a=mix(a,vec3(.060,.030,.018),pool*.8); m=normalize(mix(m,vec3(0.,1.,0.),pool*.97)); hole=mix(hole,1.,pool);
 if(pool>.01){ float t1=clock*1.7; for(int i=0;i<3;i++){ vec2 u=w*(2.6+float(i)*1.9)+float(i)*7.3,c0=floor(u); float h=r2(c0+floor(t1+r2(c0)*7.)*13.1),age=fract(t1+r2(c0)*7.); vec2 to=fract(u)-.3-.4*vec2(h,fract(h*7.)); float l=length(to),ring=sin((l-age*.36)*70.)*exp(-pow((l-age*.36)*22.,2.))*(1.-age)*k2; m=normalize(m+vec3(to.x,0.,to.y)/(l+.01)*ring*pool*.55); } m=normalize(m+vec3(n2(w*5.+clock*1.3)-.5,0.,n2(w*5.+30.-clock*1.1)-.5)*.05*pool); }
 vec3 v=-normalize(p); float s=max(dot(m,sun),0.),l=lit(l0,l1,max(dot(flat_n,sun),0.)),deep=open_(p)*hole; vec3 e=a*(sunlight*s*l+sky_on(m)*deep+lamps_on(p,m,0.));
 if(damp>0.){ vec3 rr=reflect(-v,m); rr.y=abs(rr.y); float sheen=mix(.46,.035,pool),fr=(.025+.975*pow(1.-max(dot(m,v),0.),5.)*mix(.30,1.,pool))*damp; vec3 back=sky_seen(normalize(rr+vec3(0.,.05,0.)),mix(4.6,min(d*.03,3.),pool))*mix(.45,1.,smoothstep(0.,.16,rr.y)); if(pool>.25&&d<140.){ vec4 seen=mirrored(p,rr); back=mix(back,seen.rgb,seen.a*pool); } e+=back*fr*deep+min(sunlight*shiny(m,v,sheen+.04)*fr*s*l*mix(1.5,1.,pool),mix(vec3(.55,.42,.28),vec3(2.4,1.9,1.3),smoothstep(.6,1.,pool))); for(int i=0;i<lamps;i++){ vec3 L=lamp[i].xyz-p; float d2=dot(L,L),k3=max(1.-d2/(lamp[i].w*lamp[i].w),0.); e+=lampc[i]*k3*pow(max(dot(rr,L/sqrt(d2+.01)),0.),mix(18.,220.,pool))*fr*3.; } }
 o=vec4(far(e,p),1.); DEEP }`;
const WFS = HEAD + SHADE + OUT + `
in vec3 p,n,c; in vec2 w; in float up; in vec4 l0,l1; in float hold; out vec4 o;
void main(){ float d=length(p),k=1./(1.+d*.02); vec2 a=w*.55+vec2(clock*.55,0.),b=w*1.7+vec2(clock*.9,clock*.21); vec3 m=normalize(vec3((n2(a)-.5)*.34*k+(n2(b)-.5)*.26*k,1.,(n2(a+31.)-.5)*.34*k+(n2(b+17.)-.5)*.26*k)); vec3 v=-normalize(p),r=reflect(-v,m); r.y=abs(r.y);
 float f=.03+.97*pow(1.-max(dot(m,v),0.),5.); float s=lit(l0,l1,1.); vec3 mud=pow(c,vec3(2.2))*(sunlight*sun.y*mix(.4,1.,s)*.8+sky_on(vec3(0,1,0)))*open_(p); vec3 e=mix(mud,air(r)*.95,clamp(f,0.,.85))+sunlight*pow(max(dot(r,sun),0.),420.)*4.*s; float streak=smoothstep(.62,.80,n2(w*vec2(.22,1.4)+vec2(clock*.35,0.))); e=mix(e,vec3(.62,.47,.36)*sky_light(vec3(0.,1.,0.)),streak*.18); o=vec4(far(e,p),.94); DEEP }`;
const DARK = HEAD + `in vec2 card; flat in float picture; uniform sampler2DArray leaves; void main(){ if(picture>=0.&&texture(leaves,vec3(card,picture)).a<.4) discard; }`;
const SVS = HEAD + `
uniform mat4 back; out vec3 d; void main(){ vec2 a=vec2((gl_VertexID<<1)&2,gl_VertexID&2)*2.-1.; vec4 v=back*vec4(a,1.,1.); d=v.xyz; gl_Position=vec4(a,.999999,1.); }`;
const SFS = HEAD + `
in vec3 d; out vec4 o; void main(){ vec3 v=normalize(d); float s=dot(v,sun),clear_=textureLod(skymap,sky_at(v),0.).a; o=vec4(sky_seen(v,0.)+sunlight*clear_*clear_*(smoothstep(.99990,.99997,s)*40.+.05*pow(max(s,0.),900.)),1.); }`;
const PVS = HEAD + `
layout(location=0) in vec4 at; layout(location=1) in vec4 rgb; uniform mat4 view; uniform vec3 right,top; out vec2 u; out vec4 c; out vec3 p; out float hold; flat out float seed; void main(){ u=vec2(float(gl_VertexID&1),float(gl_VertexID>>1))*2.-1.; p=at.xyz+(right*u.x+top*u.y)*at.w; c=rgb; seed=fract(float(gl_InstanceID)*.618+rgb.a); gl_Position=view*vec4(p,1.); hold=gl_Position.w; }`;
const PFS = HEAD + OUT + `
in vec2 u; in vec4 c; in vec3 p; in float hold; flat in float seed; out vec4 o; void main(){ float d=1.-length(u); if(d<=0.) discard; float k=smoothstep(0.,.8,d+(f2(u*1.7+seed*40.)-.5)*.85); vec3 a=pow(c.rgb,vec3(2.2)); a=mix(a,vec3(dot(a,vec3(.33)))*vec3(1.25,1.,.85)+.04,rain*.7); vec3 e=a*(sunlight*(.24+.16*u.y)*(1.-.6*rain)+sky_light(vec3(0.,1.,0.))*.9+lamps_on(p,normalize(-p),1.)*.6); o=vec4(far(e,p),k*c.a*smoothstep(.4,2.5,length(p))); DEEP }`;
const MVS = HEAD + `
layout(location=0) in vec3 pos; layout(location=1) in vec4 rgb; uniform mat4 view; out vec4 c; out float hold; void main(){ c=rgb; gl_Position=view*vec4(pos,1.); hold=gl_Position.w; }`;
const MFS = HEAD + OUT + `
in vec4 c; in float hold; out vec4 o; void main(){ o=vec4(pow(c.rgb,vec3(2.2))*2.2,c.a); DEEP }`;

// ---- sums ----
const mul = (a, b) => { const o = new Float32Array(16); for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) { let s = 0; for (let k = 0; k < 4; k++) s += a[k * 4 + j] * b[i * 4 + k]; o[i * 4 + j] = s; } return o; };
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], unit = a => { const l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
const mix3 = (a, b, k) => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k];
const linear = h => [16, 8, 0].map(s => Math.pow((h >> s & 255) / 255, 2.2));

async function start(set) {
  const canvas = set.canvas, gl = canvas.getContext('webgl2', { antialias: false, powerPreference: 'high-performance', alpha: false });
  if (!gl) throw Error('This browser has no WebGL 2, which the picture needs.');
  const E = (await WebAssembly.instantiate(set.wasm, {})).instance.exports; if (E._initialize) E._initialize();
  const list = p => { const n = new Int32Array(E.memory.buffer, p, 1)[0]; return new Int32Array(E.memory.buffer, p + 4, n); }, text = (p, n) => new TextDecoder().decode(new Uint8Array(E.memory.buffer, p, n));
  const far = set.far || 7000, near = set.near || .15, LOG = far > 20000 ? '#define LOGZ\n' : '';
  const put = s => s.replace('precision highp float;', LOG + 'precision highp float;');
  const build = (v, f) => { const p = gl.createProgram(); for (const [t, s] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]]) { const h = gl.createShader(t); gl.shaderSource(h, put(s)); gl.compileShader(h); if (!gl.getShaderParameter(h, gl.COMPILE_STATUS) && !gl.isContextLost()) throw Error(gl.getShaderInfoLog(h)); gl.attachShader(p, h); } gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS) && !gl.isContextLost()) throw Error(gl.getProgramInfoLog(p)); const u = {}; for (let i = 0; i < gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i++) { const n = gl.getActiveUniform(p, i).name.replace('[0]', ''); u[n] = gl.getUniformLocation(p, n); } return { p, u }; };
  const card = Light.card(gl), film = Light.finish(gl, card, { low: set.plain, samples: set.smooth === false ? 0 : 4 }), heaven = Light.sky(gl, card, set.plain ? 512 : 1024), stuffs = Light.grain(gl, card, set.plain ? 512 : 1024);
  const cards = Light.leaves(gl, card);
  const P = { thing: build(VS, FS), dark: build(VS, DARK), land: build(GVS, GFS), water: build(GVS, WFS), sky: build(SVS, SFS), puff: build(PVS, PFS), mark: build(MVS, MFS), body: build(BVS, FS), bodydark: build(BVS, DARK), rain: build(RVS, RFS) };
  const FAIR = { sun: [-.52, .62, .42], sunlight: [2.9, 2.62, 2.22], cover: .42, storm: .1, dust: .35, under: 0, gap: 0, strength: 1, lift: [0, 0, 0], ground: [.20, .10, .06], exposure: 1, glow: .05, contrast: 1.12, warm: [1, 1, 1], wetair: 0, thick: .00017, tide: -1e4, mud: 1, rain: 0, wind: [2, 0, 1], flash: 0, land: [.5, .95] }, sky = Object.assign({}, FAIR, set.sky || {}); let sun = unit(sky.sun), sx, sy; const turned = () => { sun = unit(sky.sun); sx = unit(cross([0, 1, 0], sun)); sy = cross(sun, sx); heaven.paint(sky); }; turned();

  // ---- models ----
  // Every corner: place, three floats; which way, three signed bytes, and its stuff; colour, four bytes. Things and copies take four more numbers fours, one set to each.
  const share = gl.createBuffer(), models = new Map(); let mat = null, tiles = [], water = [], beyond = [], stands = new Map(), strides = null;
  const corners = n => { const b = new ArrayBuffer(n * 20); return { b, f: new Float32Array(b), i: new Int8Array(b), u: new Uint8Array(b) }; };
  function load(c, index, each, two) {
    const vao = gl.createVertexArray(), vb = gl.createBuffer(); gl.bindVertexArray(vao); gl.bindBuffer(gl.ARRAY_BUFFER, vb); gl.bufferData(gl.ARRAY_BUFFER, c.b, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 20, 0); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 4, gl.BYTE, true, 20, 12); gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 4, gl.UNSIGNED_BYTE, true, 20, 16);
    if (index) { const ib = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, index, gl.STATIC_DRAW); }
    if (each) { gl.bindBuffer(gl.ARRAY_BUFFER, share); for (let k = 0; k < 4; k++) { gl.enableVertexAttribArray(3 + k); gl.vertexAttribDivisor(3 + k, 1); } }
    if (two) { gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, two, gl.STATIC_DRAW); gl.enableVertexAttribArray(7); gl.vertexAttribPointer(7, 4, gl.UNSIGNED_BYTE, false, 4, 0); }
    gl.bindVertexArray(null); return vao;
  }
  // Squares of ground are drawn plainer with distance, each with a skirt let down round it so that no gap shows between two that differ.
  function strided(side) {
    if (strides) return; const n = side - 1, all = side * side, rim = []; for (let i = 0; i < n; i++) rim.push(i); for (let i = 0; i < n; i++) rim.push(i * side + n); for (let i = n; i > 0; i--) rim.push(n * side + i); for (let i = n; i > 0; i--) rim.push(i * side);
    strides = { side, rim, at: [] }; for (const s of [1, 2, 4, 8]) { const l = []; for (let k = 0; k < n; k += s) for (let i = 0; i < n; i += s) { const a = k * side + i, b = a + s, c = a + s * side, d = c + s; l.push(a, d, b, a, c, d); } for (let i = 0; i < rim.length; i += s) { const j = (i + s) % rim.length; l.push(rim[i], rim[j], all + i, rim[j], all + j, all + i); } const ib = gl.createBuffer(); gl.bindVertexArray(null); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(l), gl.STATIC_DRAW); strides.at.push({ ib, n: l.length }); }
  }
  function made(k) {
    const m = list(E.model(k)), [kind, ox, oy, oz, fine, side, nv, nt] = m, s = fine * FINE; if (side) strided(side); const rim = side ? strides.rim : [], c = corners(nv + rim.length); let lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9], only = m[8 + 7];
    for (let i = 0; i < nv; i++) { const q = 8 + i * 8, o = i * 5, b = i * 20; for (let j = 0; j < 3; j++) { const v = m[q + j] * s + (kind === 1 ? [ox, oy, oz][j] * FINE : 0); c.f[o + j] = v; if (v < lo[j]) lo[j] = v; if (v > hi[j]) hi[j] = v; c.i[b + 12 + j] = m[q + 3 + j] / 130; } c.i[b + 15] = m[q + 7]; const h = m[q + 6]; c.u[b + 16] = h >> 16; c.u[b + 17] = h >> 8; c.u[b + 18] = h; c.u[b + 19] = h >>> 24; }
    rim.forEach((r, i) => { const a = (nv + i) * 5, b = r * 5; c.u.copyWithin(a * 4, b * 4, b * 4 + 20); c.f[a + 1] -= 6; });
    const mid = lo.map((v, j) => (v + hi[j]) / 2), round = Math.hypot(...hi.map((v, j) => v - mid[j])), one = { k, lo, hi, mid, round, n: nt * 3, big: gl.UNSIGNED_INT };
    if (side) { one.c = c; one.vao = load(c, null, false); tiles.push(one); return; }
    one.vao = load(c, new Uint32Array(m.subarray(8 + nv * 8)), true); one.reach = E.reach(k); one.only = only; models.set(k, one);
  }
  function baked(rows) { for (const [name, nv, nt, fine, data, kind = 0] of rows) { const z = typeof data === 'string' ? Uint8Array.from(atob(data), a => a.charCodeAt(0)) : data, d = new DataView(z.buffer, z.byteOffset, z.byteLength), c = corners(nv), lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9];
    for (let i = 0; i < nv; i++) { const q = i * 12, b = i * 20; for (let j = 0; j < 3; j++) { const v = d.getInt16(q + j * 2, true) * fine * FINE; c.f[i * 5 + j] = v; lo[j] = Math.min(lo[j], v); hi[j] = Math.max(hi[j], v); c.u[b + 16 + j] = z[q + 8 + j]; } let x = d.getInt8(q + 6) / 127, y = d.getInt8(q + 7) / 127, w = 1 - Math.abs(x) - Math.abs(y); if (w < 0) { const t = (1 - Math.abs(y)) * Math.sign(x || 1); y = (1 - Math.abs(x)) * Math.sign(y || 1); x = t; } const u = unit([x, w, y]); for (let j = 0; j < 3; j++) c.i[b + 12 + j] = u[j] * 126; c.i[b + 15] = z[q + 11]; }
    const ix = new Uint32Array(nt * 3); for (let i = 0; i < ix.length; i++) ix[i] = kind & 2 ? d.getUint16(nv * 12 + i * 2, true) : d.getUint32(nv * 12 + i * 4, true); const two = kind & 1 ? z.slice(nv * 12 + ix.length * (kind & 2 ? 2 : 4), nv * 16 + ix.length * (kind & 2 ? 2 : 4)) : null; const mid = lo.map((v, j) => (v + hi[j]) / 2); models.set(+name, { k: +name, vao: load(c, ix, !two, two), two: !!two, n: ix.length, lo, hi, mid, round: Math.hypot(...hi.map((v, j) => v - mid[j])), reach: 1e5, big: gl.UNSIGNED_INT }); } }
  // The ground's heights and colours as pictures, for the grass to stand on.
  // set.land: { half: [half the width of each picture, m] }, and ground(0 or 1, address) brings the near or the far one, whenever it has come; sky.land: [how much of them shows by the middle, and further out].
  let laid_ = 0; const lands = [0, 1].map(k => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([90, 80, 50, 255])); return t; });
  const ground = async (k, from) => { const im = new Image(); im.src = from; await im.decode(); gl.activeTexture(gl.TEXTURE11 + k); gl.bindTexture(gl.TEXTURE_2D, lands[k]); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, im); gl.generateMipmap(gl.TEXTURE_2D); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); laid_++; };
  function spread() { if (!tiles.length || set.grass === undefined) return; const n = Math.sqrt(tiles.length), s = strides.side - 1, w = n * s + 1, h = new Float32Array(w * w), c = new Uint8Array(w * w * 4); for (const t of tiles) { const X = t.k % n * s, Z = Math.floor(t.k / n) * s; for (let k = 0; k <= s; k++) for (let i = 0; i <= s; i++) { const a = k * (s + 1) + i, b = (Z + k) * w + X + i; h[b] = t.c.f[a * 5 + 1]; c.set(t.c.u.subarray(a * 20 + 16, a * 20 + 19), b * 4); } }
    const make = (fmt, kind, type, d, f) => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, fmt, w, w, 0, kind, type, d); for (const [a, b] of [[gl.TEXTURE_MIN_FILTER, f], [gl.TEXTURE_MAG_FILTER, f], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, a, b); return t; };
    gl.activeTexture(gl.TEXTURE2); mat = { high: make(gl.R32F, gl.RED, gl.FLOAT, h, gl.NEAREST), paint: make(gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, c, gl.LINEAR), edge: [Math.min(...tiles.map(t => t.lo[0])), Math.min(...tiles.map(t => t.lo[2]))], cell: (tiles[0].hi[0] - tiles[0].lo[0]) / s }; for (const t of tiles) t.c = null; }
  baked(set.baked || []);

  // Copies that stand about, by kind and by square of ground.
  const PATCH = 64; function stood() { stands = new Map(); const l = list(E.scatter()); for (let i = 0; i < l.length; i += 6) { const x = l[i + 1] / 1000, z = l[i + 3] / 1000, k = l[i]; if (!stands.has(k)) stands.set(k, new Map()); const g = stands.get(k), id = Math.floor(x / PATCH) + ',' + Math.floor(z / PATCH); if (!g.has(id)) g.set(id, { x: (Math.floor(x / PATCH) + .5) * PATCH, z: (Math.floor(z / PATCH) + .5) * PATCH, y: l[i + 2] / 1000, l: [] }); g.get(id).l.push(x, l[i + 2] / 1000, z, 0, l[i + 4] * Math.PI / 2048, l[i + 5] / 1000, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0); } for (const g of stands.values()) for (const p of g.values()) p.l = new Float32Array(p.l); }

  // ---- shadows: two squares about the player, a close one and a wide one ----
  const SHADE_ = 2048, darks = [0, 1].map(() => { const t = gl.createTexture(), f = gl.createFramebuffer(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.DEPTH_COMPONENT24, SHADE_, SHADE_); for (const [a, b] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE], [gl.TEXTURE_COMPARE_FUNC, gl.LEQUAL]]) gl.texParameteri(gl.TEXTURE_2D, a, b); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, t, 0); gl.drawBuffers([gl.NONE]); gl.bindFramebuffer(gl.FRAMEBUFFER, null); return { t, f }; });
  // Kept to whole dots of the map, so that edges do not crawl as the eye moves.
  function cast(eye, about, half) { const dotted = half * 2 / SHADE_, a = Math.round(dot(about, sx) / dotted) * dotted - dot(eye, sx), b = Math.round(dot(about, sy) / dotted) * dotted - dot(eye, sy), c = dot(about, sun) - dot(eye, sun), deep = half * 2 + 60; return new Float32Array([sx[0] / half, sy[0] / half, -sun[0] / deep, 0, sx[1] / half, sy[1] / half, -sun[1] / deep, 0, sx[2] / half, sy[2] / half, -sun[2] / deep, 0, -a / half, -b / half, c / deep, 1]); }

  // ---- one frame of the game's own numbers, and the one before, for the time between ticks ----
  let was = null, now = null; const read = () => { const l = Int32Array.from(list(E.frame())); let k = 1; const f = { views: [], things: [], puffs: null, marks: null }; for (let i = 0; i < l[0]; i++, k += 13) f.views.push(l.subarray(k, k + 13)); let n = l[k++]; for (let i = 0; i < n; i++, k += 14) f.things.push(l.subarray(k, k + 14)); n = l[k++]; f.puffs = l.subarray(k, k += n * 5); n = k < l.length ? l[k++] : 0; f.marks = l.subarray(k, k += n * 11); f.people = []; n = k < l.length ? l[k++] : 0; for (let i = 0; i < n; i++, k += 374) f.people.push(l.subarray(k, k + 374)); n = k < l.length ? l[k++] : 0; f.lamps = l.subarray(k, k += n * 5); return f; };
  const place = (a, b, k, o) => [0, 1, 2].map(j => (a[o + j] + (b[o + j] - a[o + j]) * k) * FINE), axis = (a, b, k, o) => unit([0, 1, 2].map(j => (a[o + j] + (b[o + j] - a[o + j]) * k) * WAY)), leapt = (a, b, o) => Math.abs(a[o] - b[o]) + Math.abs(a[o + 1] - b[o + 1]) + Math.abs(a[o + 2] - b[o + 2]) > 160000;

  const common = (g, view, eye) => { gl.useProgram(g.p); const u = g.u; const f = (n, ...v) => u[n] && gl['uniform' + v.length + 'f'](u[n], ...v); f('sun', ...sun); const bolt = sky.flash; f('sunlight', ...sky.sunlight); f('bolt', bolt); f('wetair', sky.wetair); if (u.skymap) gl.uniform1i(u.skymap, 4); if (u.skysoft) gl.uniform1i(u.skysoft, 5); if (u.look) { gl.uniform1i(u.look, 6); gl.uniform1i(u.feel, 7); } if (u.leaves) gl.uniform1i(u.leaves, 8); if (u.landn_) { gl.uniform1i(u.landn_, 11); gl.uniform1i(u.landf_, 12); f('land_', ...(laid_ > 1 && sky.land ? set.land.half.concat(sky.land) : [0, 0, 0, 0])); } f('rain', sky.rain); f('wind', ...sky.wind); if (u.lamps) { const n = Math.min(lit.length, 8); gl.uniform1i(u.lamps, n); if (n) { gl.uniform4fv(u.lamp, lit.slice(0, n).flatMap(q => q.at)); gl.uniform3fv(u.lampc, lit.slice(0, n).flatMap(q => q.c)); } } f('clock', time); f('thick', sky.thick); f('logz', 1 / Math.log2(1 + far)); f('tide', sky.tide); f('mud', sky.mud); f('sway', 1); f('shadowed', set.shadows === false ? 0 : 1); f('eye', ...eye); if (u.view) gl.uniformMatrix4fv(u.view, false, view); if (u.dark0) { gl.uniform1i(u.dark0, 0); gl.uniform1i(u.dark1, 1); } if (u.high_) { gl.uniform1i(u.high_, 2); gl.uniform1i(u.paint_, 3); gl.uniform1f(u.carpet, 0); } return u; };
  let indoors = 0, eyed = 0, time = 0, drawn = 0, lit = []; const room = new Float32Array(16 * 32000);
  const aim = off => { for (let k = 0; k < 4; k++) gl.vertexAttribPointer(3 + k, 4, gl.FLOAT, false, 64, off + k * 16); };
  // Things that move, then copies that stand, for one eye or for one shadow. seen: whether a ball could be in it.
  // Bodies: twenty-five matrices each, one draw each.
  function bodies(u, people, seen) { for (const b of people) { const m = models.get(b.k) || models.get(b.k + 1); if (!m || !seen(b.at, 2.4)) continue; if (b.front) gl.depthRange(0, .06); gl.uniformMatrix4x3fv(u.bone, false, b.m); if (u.tint) gl.uniform4f(u.tint, (b.tint >> 16 & 255) / 255, (b.tint >> 8 & 255) / 255, (b.tint & 255) / 255, 1); gl.bindVertexArray(m.vao); gl.drawElements(gl.TRIANGLES, m.n, m.big, 0); drawn += m.n / 3; if (b.front) gl.depthRange(0, 1); } }
  function crowd(u, eye, things, seen, reach, small) {
    gl.uniform1f(u.still, 0); const byKind = new Map(); for (const t of things) { const m = models.get(t.k); if (!m || !seen([t.at[0], t.at[1], t.at[2]], m.round + 1)) continue; if (!byKind.has(t.k)) byKind.set(t.k, []); byKind.get(t.k).push(t); }
    for (const [k, l] of byKind) { const m = models.get(k); gl.bindVertexArray(m.vao); gl.bindBuffer(gl.ARRAY_BUFFER, share); for (const t of l) { if (t.front) gl.depthRange(0, .06); room.set([...t.at, 0, ...t.x, 0, ...t.y, 0, ...t.z, 0]); gl.bufferData(gl.ARRAY_BUFFER, room.subarray(0, 16), gl.STREAM_DRAW); aim(0); if (u.tint) gl.uniform4f(u.tint, (t.tint >> 16 & 255) / 255, (t.tint >> 8 & 255) / 255, (t.tint & 255) / 255, 1); gl.drawElementsInstanced(gl.TRIANGLES, m.n, m.big, 0, 1); drawn += m.n / 3; if (t.front) gl.depthRange(0, 1); } }
    gl.uniform1f(u.still, 1); if (u.tint) gl.uniform4f(u.tint, 1, 1, 1, 1);
    for (const [k, g] of stands) { const m = models.get(k); if (!m || (small && m.reach < 200 && reach > 100)) continue; const go = Math.min(m.reach * fuller, reach); let n = 0; for (const p of g.values()) { const dx = p.x - eye[0], dz = p.z - eye[2]; if (dx * dx + dz * dz > (go + PATCH * .7) ** 2 || !seen([dx, p.y - eye[1], dz], PATCH * .75 + m.round * 1.5)) continue; if (n + p.l.length > room.length) break; room.set(p.l, n); n += p.l.length; }
      if (!n) continue; gl.bindVertexArray(m.vao); gl.bindBuffer(gl.ARRAY_BUFFER, share); gl.bufferData(gl.ARRAY_BUFFER, room.subarray(0, n), gl.STREAM_DRAW); aim(0); gl.drawElementsInstanced(gl.TRIANGLES, m.n, m.big, 0, n / 16); drawn += m.n / 3 * n / 16; }
  }
  const dust = gl.createVertexArray(), dustb = gl.createBuffer(), ink = gl.createVertexArray(), inkb = gl.createBuffer();
  gl.bindVertexArray(dust); gl.bindBuffer(gl.ARRAY_BUFFER, dustb); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 4, gl.FLOAT, false, 20, 0); gl.vertexAttribDivisor(0, 1); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 4, gl.UNSIGNED_BYTE, true, 20, 16); gl.vertexAttribDivisor(1, 1);
  gl.bindVertexArray(ink); gl.bindBuffer(gl.ARRAY_BUFFER, inkb); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 16, 0); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 4, gl.UNSIGNED_BYTE, true, 16, 12); gl.bindVertexArray(null);

  let scale = 1, fuller = 1; const panes = n => { const w = canvas.width, h = canvas.height; if (n < 2) return [[0, 0, w, h]]; return w > h * 1.9 ? [[0, 0, w / 2 - 1 | 0, h], [(w / 2 | 0) + 1, 0, w / 2 - 1 | 0, h]] : [[0, (h / 2 | 0) + 1, w, h / 2 - 1 | 0], [0, 0, w, h / 2 - 1 | 0]]; };
  function draw(k) {
    const dpr = Math.min(window.devicePixelRatio || 1, set.dots || 1.5) * scale, w = Math.max(1, Math.round(canvas.clientWidth * dpr)), h = Math.max(1, Math.round(canvas.clientHeight * dpr)); if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
    drawn = 0; gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL); gl.disable(gl.CULL_FACE); film.open(w, h); gl.disable(gl.SCISSOR_TEST); gl.clearColor(0, 0, 0, 1); [[4, gl.TEXTURE_2D, heaven.map], [5, gl.TEXTURE_2D, heaven.soft], [6, gl.TEXTURE_2D_ARRAY, stuffs.look], [7, gl.TEXTURE_2D_ARRAY, stuffs.feel], [8, gl.TEXTURE_2D_ARRAY, cards], [11, gl.TEXTURE_2D, lands[0]], [12, gl.TEXTURE_2D, lands[1]]].forEach(([i, kind, t]) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(kind, t); }); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); const all = panes(now.views.length);
    const lens = now.views.map((v, i) => { const b = was.views[i] || v; return pane(all[i], leapt(b, v, 0) ? v : b, v, k, i); });
    // Eyes open to the dark of a room, over a second or so.
    const dim = set.dry ? now.views.filter((v, i) => set.dry(i)).length / now.views.length : 0, gone = time - eyed; indoors = gone < 0 || gone > 3 ? dim : indoors + (dim - indoors) * (1 - Math.exp(-gone * 1.8)); eyed = time;
    film.close(all.slice(0, lens.length).map((at, i) => ({ at, lens: lens[i] })), { exposure: sky.exposure * (1 + .9 * indoors), glow: sky.glow, contrast: sky.contrast, warm: sky.warm, front: .06, logs: LOG ? Math.log2(1 + far) : 0, grainy: time });
  }
  function pane([X, Y, W, H], a, b, k, who) {
    const eye = place(a, b, k, 0), fwd = axis(a, b, k, 9), right = unit(cross(fwd, axis(a, b, k, 6))), up = cross(right, fwd), wide = (a[12] + (b[12] - a[12]) * k) / 1000, fx = wide / Math.max(1, 1), asp = W / H, fy = asp > 1.2 ? fx : fx * Math.max(asp, .62) / 1.2 * 1.25;
    const P_ = new Float32Array([fy / asp, 0, 0, 0, 0, fy, 0, 0, 0, 0, -(far + near) / (far - near), -1, 0, 0, -2 * far * near / (far - near), 0]), V = new Float32Array([right[0], up[0], -fwd[0], 0, right[1], up[1], -fwd[1], 0, right[2], up[2], -fwd[2], 0, 0, 0, 0, 1]), view = mul(P_, V);
    // The four sides of what is seen, as planes through the eye.
    const hx = asp / fy, hy = 1 / fy, sides = [unit(mix3([0, 0, 0], [fwd[0] * hx + right[0], fwd[1] * hx + right[1], fwd[2] * hx + right[2]], 1)), unit([fwd[0] * hx - right[0], fwd[1] * hx - right[1], fwd[2] * hx - right[2]]), unit([fwd[0] * hy + up[0], fwd[1] * hy + up[1], fwd[2] * hy + up[2]]), unit([fwd[0] * hy - up[0], fwd[1] * hy - up[1], fwd[2] * hy - up[2]])], seen = (p, r) => { for (const s of sides) if (dot(s, p) < -r) return false; return true; };
    const things = now.things.map((t, i) => { const o = was.things[i] && was.things[i][0] === t[0] && !leapt(was.things[i], t, 1) ? was.things[i] : t, at = place(o, t, k, 1); return { k: t[0], at: at.map((v, j) => v - eye[j]), x: axis(o, t, k, 4), y: axis(o, t, k, 7), z: axis(o, t, k, 10), tint: t[13], away: t[13] >>> 24 >> who & 1, shadeless: t[13] >>> 26 & 1, front: t[13] >>> 27 & 1 }; }), mine = things.filter(t => !t.away), casts = things.filter(t => !t.shadeless);
    const people = now.people.map((t, i) => { const o = was.people[i] && was.people[i][0] === t[0] && was.people.length === now.people.length && !leapt(was.people[i], t, 2) ? was.people[i] : t, v = (j, s) => (o[j] + (t[j] - o[j]) * k) * s; const M = new Float32Array(372); for (let b = 0; b < 31; b++) { const q = 2 + b * 12; for (let j = 0; j < 9; j++) M[b * 12 + j] = v(q + 3 + j, WAY); for (let j = 0; j < 3; j++) M[b * 12 + 9 + j] = v(q + j, FINE) - eye[j]; }
      const top = t[1] >>> 24, at = [0, 1, 2].map(j => (M[12 + 9 + j] + M[12 + 3 + j] * 1.1)); return { k: t[0], m: M, at, tint: t[1], away: top >> who & 1, shadeless: top >> 2 & 1, front: top >> 3 & 1 }; }), folk = people.filter(b => !b.away), shade_ = people.filter(b => !b.shadeless);
    lit = []; for (let i = 0; i < now.lamps.length; i += 5) { const at = [0, 1, 2].map(j => now.lamps[i + j] * FINE - eye[j]), r_ = now.lamps[i + 3] / 1000, d = Math.hypot(...at); if (d < r_ + 90 && seen(at, r_)) lit.push({ d: d / r_, at: [...at, r_], c: linear(now.lamps[i + 4]).map(v => v * 3.4) }); } lit.sort((a, b) => a.d - b.d);
    // Shadows.
    const first = things[Math.min(who * Math.round(things.length / now.views.length), things.length - 1)], about = first && !(people.length && Math.hypot(...first.at) > 7) && Math.hypot(...first.at) < 60 ? first.at.map((v, j) => v + eye[j]) : eye.map((v, j) => v + fwd[j] * 20), ahead = eye.map((v, j) => v + (j === 1 ? 0 : fwd[j] * 110)); const m0 = cast(eye, about, 22), m1 = cast(eye, ahead, 150);
    if (set.shadows !== false) { gl.viewport(0, 0, SHADE_, SHADE_); gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(1.5, 2);
      [[m0, about, 22], [m1, ahead, 150]].forEach(([m, c, half], i) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, null); gl.bindFramebuffer(gl.FRAMEBUFFER, darks[i].f); gl.clear(gl.DEPTH_BUFFER_BIT); const u = common(P.dark, m, eye), e = c.map((v, j) => v - eye[j]); const over = (p, r) => { const q = [p[0] - e[0], p[1] - e[1], p[2] - e[2]]; return Math.abs(dot(q, sx)) < half + r && Math.abs(dot(q, sy)) < half + r; }; crowd(u, eye, casts, over, i ? 330 : 90, true); if (shade_.length && !i) bodies(common(P.bodydark, m, eye), shade_, over); });
      gl.disable(gl.POLYGON_OFFSET_FILL); }
    darks.forEach((d, i) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, d.t); });
    gl.bindFramebuffer(gl.FRAMEBUFFER, film.target); gl.viewport(X, Y, W, H); gl.enable(gl.SCISSOR_TEST); gl.scissor(X, Y, W, H);
    const shaded = u => { gl.uniformMatrix4fv(u.near_, false, m0); gl.uniformMatrix4fv(u.wide_, false, m1); const big = mine.map(t => [t, models.get(t.k)]).filter(q => q[1] && q[1].round > 2 && Math.hypot(...q[0].at) < 150).slice(0, 4); if (u.unders) gl.uniform1i(u.unders, big.length); big.forEach(([t, m], i) => { if (!u.under) return; const c = [0, 1, 2].map(j => t.at[j] + t.x[j] * m.mid[0] + t.y[j] * m.mid[1] + t.z[j] * m.mid[2]), M = [t.x, t.y, t.z], o = new Float32Array(16); for (let r = 0; r < 3; r++) { for (let s = 0; s < 3; s++) o[s * 4 + r] = M[r][s]; o[12 + r] = -dot(M[r], c); } o[15] = 1; gl.uniformMatrix4fv(gl.getUniformLocation(P.land.p === gl.getParameter(gl.CURRENT_PROGRAM) ? P.land.p : P.water.p, `under[${i}]`), false, o); gl.uniform4f(gl.getUniformLocation(P.land.p === gl.getParameter(gl.CURRENT_PROGRAM) ? P.land.p : P.water.p, `size_[${i}]`), (m.hi[0] - m.lo[0]) * .46, (m.hi[1] - m.lo[1]) * .5, (m.hi[2] - m.lo[2]) * .42, 0); }); };
    if (film.samples > 1) gl.enable(gl.SAMPLE_ALPHA_TO_COVERAGE); let u = common(P.thing, view, eye); shaded(u); crowd(u, eye, mine, seen, 1e5, false); if (folk.length) { const b = common(P.body, view, eye); shaded(b); bodies(b, folk, seen); u = common(P.thing, view, eye); shaded(u); }
    if (mat && models.has(set.grass)) { const m = models.get(set.grass), n = Math.round(176 * Math.sqrt(fuller)); gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, mat.high); gl.activeTexture(gl.TEXTURE3); gl.bindTexture(gl.TEXTURE_2D, mat.paint); gl.uniform1i(u.high_, 2); gl.uniform1i(u.paint_, 3); gl.uniform1f(u.carpet, 1); gl.uniform1f(u.still, 1); gl.uniform1f(u.side_, n); gl.uniform1f(u.step_, .46); gl.uniform1f(u.cell_, mat.cell); gl.uniform2f(u.edge_, ...mat.edge); if (u.floors) gl.uniform4fv(u.floors, set.floors_ || (set.floors_ = Float32Array.from({ length: 32 }, (_, i) => (set.floors || [])[i] || 0))); gl.bindVertexArray(m.vao); gl.bindBuffer(gl.ARRAY_BUFFER, share); room.fill(0, 0, 16 * n * n); gl.bufferData(gl.ARRAY_BUFFER, room.subarray(0, 16 * n * n), gl.STREAM_DRAW); aim(0); gl.drawElementsInstanced(gl.TRIANGLES, m.n, m.big, 0, n * n); gl.uniform1f(u.carpet, 0); }
    // What is beyond the ground's squares, and shapes that stand where they were made.
    gl.uniform1f(u.still, 0); for (const m of beyond) one(m, eye);
    gl.disable(gl.SAMPLE_ALPHA_TO_COVERAGE); u = common(P.land, view, eye); shaded(u);
    if (sky.rain > 0) { const m = film.peek(); if (m) { gl.viewport(X, Y, W, H); gl.activeTexture(gl.TEXTURE9); gl.bindTexture(gl.TEXTURE_2D, m.colour); gl.activeTexture(gl.TEXTURE10); gl.bindTexture(gl.TEXTURE_2D, m.depth); gl.uniform4f(u.pane_, X / canvas.width, Y / canvas.height, W / canvas.width, H / canvas.height); gl.uniform2f(u.range, near, far); } gl.uniform1f(u.mirror, m && !LOG ? 1 : 0); } else gl.uniform1f(u.mirror, 0); gl.uniform1i(u.drawn_, 9); gl.uniform1i(u.depth_, 10);
    for (const t of tiles) { const c = [t.mid[0] - eye[0], t.mid[1] - eye[1], t.mid[2] - eye[2]]; if (!seen(c, t.round)) continue; const d = Math.max(Math.hypot(...c) - t.round, 0), s = strides.at[d < 90 * fuller ? 0 : d < 260 * fuller ? 1 : d < 620 * fuller ? 2 : 3]; gl.bindVertexArray(t.vao); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, s.ib); gl.drawElements(gl.TRIANGLES, s.n, gl.UNSIGNED_SHORT, 0); drawn += s.n / 3; }
    u = common(P.sky, view, eye); const F = P_, back = new Float32Array(16); for (let j = 0; j < 3; j++) { back[j] = right[j] / F[0]; back[4 + j] = up[j] / F[5]; back[12 + j] = fwd[j]; } back[15] = 1; gl.uniformMatrix4fv(u.back, false, back); gl.bindVertexArray(null); gl.drawArrays(gl.TRIANGLES, 0, 3);
    gl.enable(gl.BLEND); gl.blendFuncSeparate(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ZERO, gl.ONE); u = common(P.water, view, eye); shaded(u); for (const m of water) one(m, eye);
    const n = now.puffs.length / 5; if (n) { const l = []; for (let i = 0; i < n; i++) { const o = i * 5, p = [now.puffs[o] * FINE - eye[0], now.puffs[o + 1] * FINE - eye[1], now.puffs[o + 2] * FINE - eye[2]]; l.push([dot(p, fwd), p, now.puffs[o + 3] * FINE, now.puffs[o + 4]]); } l.sort((x, y) => y[0] - x[0]); const f = new Float32Array(n * 5), c = new Uint8Array(f.buffer); l.forEach(([, p, r, h], i) => { f.set([...p, r], i * 5); c.set([h >> 16 & 255, h >> 8 & 255, h & 255, h >>> 24], i * 20 + 16); }); u = common(P.puff, view, eye); gl.uniform3f(u.right, ...right); gl.uniform3f(u.top, ...up); gl.depthMask(false); gl.bindVertexArray(dust); gl.bindBuffer(gl.ARRAY_BUFFER, dustb); gl.bufferData(gl.ARRAY_BUFFER, f, gl.STREAM_DRAW); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, n); gl.depthMask(true); }
    const mk = now.marks.length / 11; if (mk) { const f = new Float32Array(mk * 12), c = new Uint8Array(f.buffer); let j = 0; for (let i = 0; i < mk; i++) { const o = i * 11; if (!(now.marks[o] >> who & 1)) continue; const h = now.marks[o + 1]; for (let e = 0; e < 3; e++, j++) { for (let q = 0; q < 3; q++) f[j * 4 + q] = now.marks[o + 2 + e * 3 + q] * FINE - eye[q]; c.set([h >> 16 & 255, h >> 8 & 255, h & 255, h >>> 24], j * 16 + 12); } } common(P.mark, view, eye); gl.depthMask(false); gl.bindVertexArray(ink); gl.bindBuffer(gl.ARRAY_BUFFER, inkb); gl.bufferData(gl.ARRAY_BUFFER, f, gl.STREAM_DRAW); gl.drawArrays(gl.TRIANGLES, 0, j); gl.depthMask(true); }
    if (sky.rain > 0 && !(set.dry && set.dry(who))) { const u = common(P.rain, view, eye); gl.uniformMatrix4fv(u.near_, false, m0); gl.depthMask(false); gl.bindVertexArray(null); gl.drawArrays(gl.LINES, 0, 2 * Math.round(3400 * sky.rain * fuller)); gl.depthMask(true); }
    gl.disable(gl.BLEND); gl.disable(gl.SCISSOR_TEST); gl.bindVertexArray(null); return [near, far, asp / fy, 1 / fy];
  }
  function one(m, eye) { gl.bindVertexArray(m.vao); gl.bindBuffer(gl.ARRAY_BUFFER, share); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-eye[0], -eye[1], -eye[2], 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0]), gl.STREAM_DRAW); aim(0); gl.drawElementsInstanced(gl.TRIANGLES, m.n, m.big, 0, 1); }

  // ---- hands: keys, fingers, a mouse and pads, all brought to thousandths on the game's own numbered channels ----
  const hands = Object.assign({ keys: [{}, {}], pad: { axes: [], buttons: [] }, channels: 8 }, set.hands || {}), held = new Set(), touch = new Map(), slid = new Map(); let players = 1, playing = false, paused = false, tape = null;
  addEventListener('keydown', e => { if (e.ctrlKey || e.metaKey || e.altKey) return; if (playing && !paused && hands.keys.some(k => e.code in k)) { e.preventDefault(); held.add(e.code); } }); addEventListener('keyup', e => held.delete(e.code)); addEventListener('blur', () => held.clear());
  function asked() {
    const pads = [...(navigator.getGamepads ? navigator.getGamepads() : [])].filter(p => p && p.connected), out = [];
    for (let p = 0; p < players; p++) { const v = new Float64Array(hands.channels); const add = (w, a) => { if (Math.abs(a) > Math.abs(v[w])) v[w] = a; };
      const sum = new Float64Array(hands.channels); hands.keys.forEach((map, i) => { if (players > 1 ? i !== p : false) return; const got = new Set(); for (const code of held) if (code in map) for (const [w, a] of Array.isArray(map[code][0]) ? map[code] : [map[code]]) { const id = w + '/' + a; if (got.has(id)) continue; got.add(id); sum[w] += a; } }); sum.forEach((a, w) => { if (a) add(w, Math.max(-1000, Math.min(1000, a))); });
      const g = pads[p]; if (g) { for (const [i, w, a] of hands.pad.axes) { const x = g.axes[i] || 0; if (Math.abs(x) > .12) add(w, Math.sign(x) * (Math.abs(x) - .12) / .88 * a); } for (const [i, w, a, seat] of hands.pad.buttons) { if (seat && api.driving && !api.driving(p)) continue; const x = g.buttons[i] ? g.buttons[i].value : 0; if (x > .05) add(w, x * a); } }
      if (p === 0) { for (const [w, a] of touch) add(w, a); for (const [w, m] of slid) { const a = Math.max(-1000, Math.min(1000, Math.trunc(m))); if (a) { add(w, a); slid.set(w, m - a); } } } out.push([...v].map(a => Math.round(a) || 0)); }
    return out;
  }
  const sent = []; function tick(given) { const all = given || asked(); all.forEach((v, p) => v.forEach((a, w) => { const i = p * hands.channels + w; if (sent[i] !== a) { sent[i] = a; E.press(p, w, a); if (tape) tape.push(ticks, p, w, a); } })); E.step(); ticks++; was = now; now = read(); if (set.told) set.told(api); }

  let ticks = 0, last = 0, owed = 0, slow = 0, quick = 0, asked_ = 0; function loop(t) {
    asked_ = requestAnimationFrame(loop); if (!playing) return; const gone = Math.min(t - last, 100); last = t; if (paused || document.hidden) return;
    owed += gone; let n = 0; while (owed >= TICK && n < 5) { tick(); owed -= TICK; n++; } if (n === 5) owed = 0; time += gone / 1000; try { draw(Math.min(owed / TICK, 1)); } catch (e) { stop(e); }
    // Fewer dots and shorter grass when the machine cannot keep up; back again, slowly, when it can.
    if (set.steady) return; if (gone > 27) { slow++; quick = 0; } else if (gone < 19) { quick++; if (slow) slow -= .2; } if (slow > 30) { slow = 0; if (scale > .55) scale *= .85; else fuller = Math.max(.35, fuller * .8); } if (quick > 900 && scale < 1) { quick = 0; scale = Math.min(1, scale / .9); }
  }
  function stop(e) { cancelAnimationFrame(asked_); playing = false; if (set.failed) set.failed(e, E.stopped()); else throw e; }
  canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); stop(Error('The graphics card was lost. Load the page again.')); });
  let landed = 0; function open(n, seed = 7) {
    players = n; E.open(seed, n); slid.clear(); sent.length = 0; ticks = 0; owed = 0; was = now = read();
    if (landed !== seed) { landed = seed; for (const t of tiles) gl.deleteVertexArray(t.vao); for (const [k, m] of models) if (k < 1000) { gl.deleteVertexArray(m.vao); models.delete(k); } tiles = []; water = []; beyond = []; const count = E.models(); for (let k = 0; k < count; k++) made(k); stood(); spread(); for (const m of models.values()) if (m.k < 1000 && !stands.has(m.k)) (m.only === KEPT.ripple ? water : beyond).push(m); }
  }
  const api = {
    E, canvas, get players() { return players; }, get ticks() { return ticks; }, get drawn() { return drawn; }, get scale() { return scale; }, touch, sky, slide(w, a) { slid.set(w, (slid.get(w) || 0) + a); }, weather(s) { Object.assign(sky, FAIR, s); turned(); }, held,
    play(n, seed) { open(n, seed); playing = true; paused = false; last = performance.now(); if (!asked_) asked_ = requestAnimationFrame(loop); }, pause(on) { paused = on; held.clear(); touch.clear(); last = performance.now(); }, get paused() { return paused; },
    // For checking: open, go so many ticks with the clock stopped, and draw once.
    open, tick, ground, bake: baked, draw(k) { time = ticks / 60; draw(k === undefined ? 1 : k); }, record() { tape = []; return tape; }, // How one of them sees now, for marks a page lays over the picture.
    view(p) { const v = now && now.views[p]; if (!v) return null; const three = o => unit([v[o] * WAY, v[o + 1] * WAY, v[o + 2] * WAY]), [, , W, H] = panes(now.views.length)[p], asp = W / H, wide = v[12] / 1000; return { eye: [v[0] * FINE, v[1] * FINE, v[2] * FINE], right: three(3), up: three(6), fwd: three(9), fy: asp > 1.2 ? wide : wide * Math.max(asp, .62) / 1.2 * 1.25, dot }; },
    frame: () => Int32Array.from(list(E.frame())),
    get: (p, w) => E.get(p, w), say: (p, w) => { const a = E.say(p, w); return text(a, E.said_()); },
  };
  return api;
}
return { start };
})();
