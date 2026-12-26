// Draws the first-person half and carries keys, touches and sounds. What is where, who does what and every word come from Capstan (trooper.cap);
// the models were baked by Capstan (field/). Here are only the graphics card, the loudspeaker and the hands.
const FIELD = (() => {
const $ = i => document.getElementById(i), MM = 0.001, TURN = Math.PI * 2 / 65536;
let rain, bore = null, laid = -1, E, say, gl, prog, shade, sky, dust, models = {}, names = [], lots = null, fall = null, packs = {}, wears = {}, grips = {}, on = false, keys = 0, last = 0, left = 0, over = null, place = -1, size = 1, slow = 0, sound = null, ground = null, ending = false, frames = 0;

// ---- shaders ----
const GRADE = `
vec3 grade(vec3 c,vec2 at){ // Colour film in hard sun: clean whites, deep shadows that keep some blue, and no more grain than hides the steps between tones.
 float low=eve>.5?0.:1.-smoothstep(.10,.42,sun.y); c*=eve>1.5?1.25:eve>.5?1.35:mist>.004?1.02:mix(.66,1.02,low); if(dusk<-.1) c*=.8;
 c=(c*(2.51*c+.03))/(c*(2.43*c+.59)+.14); c=clamp(c,0.,1.); float l=dot(c,vec3(.3,.59,.11)); c=mix(vec3(l),c,eve>.5?1.05:mist>.004?.92:1.10); c+=(1.-smoothstep(0.,.45,l))*vec3(-.004,.002,.014)*(1.-min(eve,1.)); c=pow(clamp(c,0.,1.),vec3(.4545)); float g=fract(sin(dot(floor(at),vec2(12.9898,78.233)))*43758.5453); return c+(g-.5)*.008; }
vec3 air(vec3 d){ float h=max(d.y,0.),s=max(dot(d,sun),0.),low=1.-smoothstep(.08,.40,sun.y);
 if(eve>1.5) return mix(vec3(.070,.085,.120),vec3(.010,.020,.052),pow(h,.40))+vec3(.95,.96,.92)*(smoothstep(.99992,.99995,s)*1.9+pow(s,40.)*.05); if(eve>.5) return mix(vec3(.15,.095,.070),vec3(.014,.026,.062),pow(h,.36));
 // By day the blue is deepest overhead and goes white at the edge of the world; morning and evening the edge is orange, then rose, then blue.
 vec3 day=mix(vec3(.86,.86,.82),vec3(.40,.60,.86),smoothstep(0.,.14,h)); day=mix(day,vec3(.075,.225,.60),smoothstep(.06,.75,h)); float to=.5+.5*dot(normalize(d.xz+1e-4),normalize(sun.xz+1e-4)); vec3 edge=mix(vec3(.62,.46,.50),vec3(1.25,.58,.20),to*to); vec3 dawn=mix(edge,vec3(.62,.50,.58),smoothstep(0.,.20,h)); dawn=mix(dawn,vec3(.13,.22,.46),smoothstep(.10,.72,h));
 return mix(day,dawn,low)+mix(vec3(1.,.95,.82),vec3(1.,.55,.20),low)*(pow(s,mix(24.,7.,low))*mix(.22,.42,low)+pow(s,900.)*14.); }`;
const HEAD = `#version 300 es
precision highp float; uniform vec3 sun; uniform float clock; uniform float dusk; uniform float eve; uniform float mist; uniform vec4 fires[2];`;
const VS = HEAD + `
layout(location=0) in vec3 pos; layout(location=1) in vec2 way; layout(location=2) in vec3 rgb; layout(location=3) in float mat; layout(location=4) in vec4 at; layout(location=5) in vec4 how;
uniform mat4 view, light; uniform float unit,bends; out vec3 p,n,c; flat out float m,coat,wet; out vec4 lp; out vec3 q;
void about(inout vec2 v,inout vec2 w,vec2 o,float a){ float s=sin(a),k=cos(a); v-=o; v=vec2(v.x*k-v.y*s,v.x*s+v.y*k)+o; w=vec2(w.x*k-w.y*s,w.x*s+w.y*k); }
void main(){ vec3 v=pos*unit; vec3 w=vec3(way.x,1.-abs(way.x)-abs(way.y),way.y); if(w.y<0.) w.xz=(1.-abs(w.zx))*vec2(w.x<0.?-1.:1.,w.z<0.?-1.:1.); w=normalize(w); q=v;
 // With a horse's coat come how wet he is, how far his neck is bent from the pose he was baked in, and his tail swung (herd.cap).
 float a=how.x,b=how.y,z=how.z; coat=mod(z,64.); z=floor(z/64.); wet=mod(z,8.)/7.; z=floor(z/8.); float low=mod(z,128.); if(low>63.5) low-=128.; float tail=floor(z/128.); if(tail>127.5) tail-=256.;
 if(bends>.5){ float g=smoothstep(0.,.12,-v.x-.66-.38*max(.9-v.y,0.))*smoothstep(.06,.46,length(v.xy-vec2(-.72,1.34))); about(v.xy,w.xy,vec2(-.72,1.34),low*.015708*g); about(v.xz,w.xz,vec2(-.72,0.),-a*g); a=0.; if(mat>47.5&&v.x>.6){ float d=clamp((1.36-v.y)*1.1,0.,1.); v.z+=tail*.0075*d*d; v.x-=abs(tail)*.0016*d; } } float s=sin(a),k=cos(a); v.xy=vec2(v.x*k+v.y*s,-v.x*s+v.y*k); w.xy=vec2(w.x*k+w.y*s,-w.x*s+w.y*k); s=sin(b);k=cos(b); v.yz=vec2(v.y*k-v.z*s,v.y*s+v.z*k); w.yz=vec2(w.y*k-w.z*s,w.y*s+w.z*k);
 s=sin(at.w);k=cos(at.w); v.xz=vec2(v.x*k+v.z*s,v.z*k-v.x*s); w.xz=vec2(w.x*k+w.z*s,w.z*k-w.x*s); p=v+at.xyz; { float d=length(p.xz),heat=smoothstep(140.,900.,d)*smoothstep(.22,.55,sun.y)*step(eve,.5)*step(mist,.004); p.x+=sin(clock*5.3+p.y*2.1+at.x)*d*.00055*heat; p.y+=sin(clock*7.1+at.z*.7+p.y*3.)*d*.00022*heat; } n=w; c=rgb; m=mat; lp=light*vec4(p,1.); gl_Position=view*vec4(p,1.); }`;
const LIT = `
uniform highp sampler2DShadow dark; uniform float shadowed;
// After sundown: a fire in the street and a lamp in the room. They throw no shadows.
vec3 warm(vec3 a,vec3 n,vec3 p){ vec3 o=vec3(0.); for(int i=0;i<2;i++){ if(eve>1.5){ vec3 d=fires[i].xyz-p; float r=length(d); o+=a*vec3(1.,.66,.33)*fires[i].w*(.3+.7*max(dot(n,d/r),0.))/(.35+r*r*.30); continue; } vec3 d=fires[i].xyz-p; float r=length(d); o+=a*(i==0?vec3(1.,.47,.16):vec3(1.,.70,.38))*fires[i].w*(.25+.75*max(dot(n,d/r),0.))/(1.+r*r*(i==0?.045:.16)); } return o; }
float lit(vec4 l,float slope){ vec3 s=l.xyz*.5+.5; if(shadowed<.5||s.x<.01||s.y<.01||s.x>.99||s.y>.99||s.z>1.) return 1.; float o=0.,b=.0009+.0022*(1.-slope); for(int i=0;i<4;i++) o+=texture(dark,vec3(s.xy+vec2(float(i&1)-.5,float(i>>1)-.5)/1500.,s.z-b)); return o*.25; }
vec3 shine(vec3 a,vec3 n,float l){ float d=max(dot(n,sun),0.)*l*(1.-clamp(mist*24.,0.,1.)); float dawn=1.-smoothstep(.08,.40,sun.y); vec3 sky=mix(mix(vec3(.46,.30,.16),vec3(.33,.20,.17),dawn),mix(vec3(.30,.44,.74),vec3(.36,.34,.52),dawn),n.y*.5+.5); if(mist>.004) sky=vec3(.52,.54,.56)*(.7+.3*n.y); if(eve>1.5){ a=mix(a,vec3(dot(a,vec3(.3,.5,.2))),.45); return a*(vec3(.46,.60,.86)*d*1.25+mix(vec3(.050,.055,.070),vec3(.070,.105,.190),n.y*.5+.5)*(1.+step(dot(sun,sun),.01)*.75)); } if(eve>.5) return a*(vec3(.16,.19,.27)*d+mix(vec3(.10,.085,.07),vec3(.12,.14,.19),n.y*.5+.5)); return a*(mix(vec3(3.7,3.35,2.75),vec3(3.6,1.95,.92),dawn)*d+sky*mix(.80,1.12,dawn)); }
uniform float clear; vec3 far(vec3 c,vec3 p){ float d=length(p); if(mist>0.){ float low=1.-smoothstep(4.,40.,p.y)*.35; c=mix(vec3(.58,.61,.64),c,exp(-d*mist*low)); d*=1.-clamp(mist*45.,0.,1.); } return mix(air(normalize(vec3(p.x,max(p.y,0.),p.z)+vec3(0.,.001,0.))),c,exp(-d*(clear>.5?.00006:.00033+dusk*.0002+min(eve,1.)*.006-step(1.5,eve)*.0035))); }`;
const FS = HEAD + GRADE + LIT + `
in vec3 p,n,c,q; flat in float m,coat,wet; in vec4 lp; out vec4 o; uniform float linear_,folk;
float h3(vec3 a){ a=fract(a*.1031); a+=dot(a,a.zyx+31.32); return fract((a.x+a.y)*a.z); }
float v3(vec3 a){ vec3 i=floor(a),u=fract(a); u=u*u*(3.-2.*u); return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),u.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),u.x),u.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),u.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),u.x),u.y),u.z); }
vec3 slope(vec3 a){ float e=.35,o=v3(a); return vec3(v3(a+vec3(e,0,0))-o,v3(a+vec3(0,e,0))-o,v3(a+vec3(0,0,e))-o)/e; }
const vec3 body[8]=vec3[8](vec3(63,41,29),vec3(50,32,21),vec3(94,58,37),vec3(124,122,119),vec3(110,85,57),vec3(72,41,24),vec3(23,19,15),vec3(90,53,32));
const vec3 pts[8]=vec3[8](vec3(17,13,11),vec3(14,11,10),vec3(79,48,32),vec3(63,61,60),vec3(23,18,14),vec3(15,12,11),vec3(11,10,9),vec3(78,46,29));
const vec3 mane[8]=vec3[8](vec3(15,12,11),vec3(13,11,10),vec3(110,74,51),vec3(156,153,147),vec3(18,15,13),vec3(15,12,11),vec3(12,10,9),vec3(165,140,104));
void main(){ vec3 a=c; bool horse=m>44.5&&m<48.5; float ct=coat; bool self=ct>31.5; if(!self&&ct>15.5){ ct-=16.; if(!horse) discard; }
 if(horse&&self) a=c*1.25; else if(horse){ int k=int(ct+.5); float l=dot(c*255.,vec3(.3333)); if(m<45.5) a=(l<44.3?mix(pts[k],body[k],smoothstep(13.,44.,l)):body[k]*mix(1.,min(l/44.3,2.2),.8))/255.; else if(m>47.5) a=mane[k]*clamp(l/12.6,.6,1.7)/255.; a*=1.25; }
 // Sweat, dark at the neck, the girth and the flank first and then all over, and lather where the reins lie.
 if(horse&&wet>.05){ float x=q.x,y=q.y,s=max(max(smoothstep(.45,0.,abs(x+.72))*.9,smoothstep(.34,0.,abs(x+.3))*smoothstep(1.35,1.,y)),smoothstep(.3,0.,abs(x-.35))*.8); float d=clamp(wet*1.7+s-1.,0.,1.)*smoothstep(.45,.8,y); a*=mix(1.,.3,d); if(wet>.8){ float r=.5+.5*sin(x*61.+sin(y*47.)*2.)*sin(y*73.+q.z*39.); a=mix(a,vec3(.50,.47,.40),smoothstep(.35,.75,r)*smoothstep(.07,.0,abs(x+.92+(y-1.42)*.9))*smoothstep(1.1,1.25,y)*smoothstep(.8,1.,wet)*.8); } }
 if(!horse) a=linear_<.5?c*c:c*.82;
 if(eve>1.5&&!horse&&a.g>a.r*1.25) a=mix(a,vec3(dot(a,vec3(.33))),.6);
 vec3 w=normalize(n); if(!horse){ vec3 face=cross(dFdx(p),dFdy(p)); if(dot(face,p)>0.) face=-face; if(dot(w,face)<0.) w=-w; } float g=fract(sin(dot(floor(q*90.),vec3(12.9,78.2,37.7)))*43758.5); a*=.97+.06*g;
 if(folk>.5&&!horse&&m<61.5){ // People. Cloth has a weave, small creases, a bloom at its edges and dust about the legs; skin lets light in; leather and hair shine.
  vec3 v=normalize(p); float d=length(p),near=smoothstep(9.,2.,d),close=smoothstep(2.6,.9,d); bool hide=(m>16.5&&m<17.5&&c.r>c.b*1.5&&c.r<.60)||m<11.||m>58.5&&m<60.5; bool skin=m>19.5&&m<20.5,eye=m>18.5&&m<19.5,hair=m>20.5&&m<21.5; float edge=pow(1.-clamp(-dot(v,w),0.,1.),3.);
  if(!skin&&!hair&&!hide&&!eye){ vec3 f=slope(q*vec3(17.,9.,17.)+3.)*.20+slope(q*vec3(46.,30.,46.))*.12; w=normalize(w+(f-w*dot(f,w))*near); float blot=v3(q*7.); a*=.90+.20*blot; a*=1.-.34*smoothstep(.22,.5,dot(a,vec3(.33))); float tw=sin((q.y*1.9+q.x+q.z)*1900.)*sin((q.y-q.x*1.3+q.z*1.3)*1700.); a*=1.+tw*.10*close; a*=.94+.12*mix(.5,v3(q*520.),near); float dust=smoothstep(.95,.1,q.y+v3(q*5.)*.35)*.42; a=mix(a,vec3(.30,.235,.15),dust); }
  float l=lit(lp,max(dot(w,sun),0.)); vec3 h=normalize(sun-v),e;
  if(eye){ e=shine(a,w,l)+vec3(1.,.95,.85)*(pow(max(dot(w,h),0.),160.)*.9*l+.02*edge); }
  else if(skin){ if(coat>.5&&coat<3.5) a*=coat<1.5?vec3(.93,.89,.85):coat<2.5?vec3(.87,.80,.74):vec3(.67,.55,.44); a*=.93+.14*v3(q*60.); a=mix(a,a*vec3(1.12,.86,.80),smoothstep(.45,.75,v3(q*14.+5.))*.6); vec3 f=slope(q*210.)*.10*close; w=normalize(w+f); e=shine(a,w,l); float s=dot(w,sun); e+=a*vec3(1.5,.42,.18)*max(0.,.22-abs(s-.04))*1.5*max(l,.25)*step(eve,.5); if(eve>1.5) e=mix(e,vec3(dot(e,vec3(.33)))*vec3(.9,1.,1.15),.45); e+=vec3(1.,.9,.72)*(pow(max(dot(w,h),0.),22.)*.09*l+edge*.03); }
  else if(hair){ a*=.7+.6*v3(q*vec3(300.,40.,300.)); e=shine(a,w,l)+vec3(1.,.85,.6)*pow(max(dot(w,h),0.),14.)*.10*l; }
  else if(hide){ a*=.72+.5*v3(q*26.)*mix(1.,v3(q*150.)+.5,near); a=mix(a,vec3(.27,.21,.135),smoothstep(.35,.0,q.y)*.22); e=shine(a,w,l)+vec3(1.,.88,.68)*(pow(max(dot(w,h),0.),40.)*.11*l+edge*.03); }
  else e=shine(a,w,l)+a*edge*.26*vec3(1.,.93,.8);
  if(eve>.5) e+=warm(a,w,p); o=vec4(grade(far(e,p),gl_FragCoord.xy),1.); return; }
 float l=lit(lp,max(dot(w,sun),0.)); vec3 e=shine(a,w,l); if(eve>.5){ e+=warm(a,w,p); if(m>62.5) e=c*c*vec3(3.4,3.,2.4); } if(horse){ vec3 h=normalize(sun-normalize(p)); e+=vec3(1.,.8,.55)*pow(max(dot(w,h),0.),26.)*.16*l; }
 float foot=clamp(.55+p.y*0.+q.y*.5,.6,1.); if(horse) e*=mix(foot,1.,.35); o=vec4(grade(far(e,p),gl_FragCoord.xy),1.); }`;
const GVS = HEAD + `
layout(location=0) in vec3 pos; layout(location=1) in vec3 nor; uniform mat4 view,light; uniform vec3 eye; out vec3 p,n; out vec2 w; out vec4 lp; void main(){ p=pos-eye; w=pos.xz; n=nor; lp=light*vec4(p,1.); gl_Position=view*vec4(p,1.); }`;
const GFS = HEAD + GRADE + LIT + `
in vec3 p,n; in vec2 w; in vec4 lp; out vec4 o; uniform vec4 cut; uniform float camp; uniform vec2 green; uniform float sea,dunes;
float r(vec2 a){ a=fract(a*vec2(.1031,.1030)); a+=dot(a,a.yx+33.33); return fract((a.x+a.y)*a.x); }
float f(vec2 a){ vec2 i=floor(a),u=fract(a); u=u*u*(3.-2.*u); return mix(mix(r(i),r(i+vec2(1,0)),u.x),mix(r(i+vec2(0,1)),r(i+vec2(1,1)),u.x),u.y); }
void main(){ if(cut.w>.5&&abs(w.x)<100.&&(abs(w.y-cut.x)<.66||abs(w.y-cut.y)<.66)) discard;
 float d=length(p); float big=f(w*.013)*.6+f(w*.05)*.4; float mid=f(w*.6); float k=clamp(1.-d/45.,0.,1.); float fine=mix(.5,f(w*7.)*.6+f(w*23.)*.4,k); vec3 a=mix(vec3(.330,.185,.078),vec3(.500,.315,.150),big*.75+mid*.25); a*=.72+.42*fine+.12*(mid-.5);
 float scrub=smoothstep(.6,.86,f(w*.32)*.65+f(w*1.9)*.35)*(1.-camp); a=mix(a,vec3(.155,.125,.07),scrub*.5); float peb=step(.93,f(w*11.))*k; a*=1.-peb*.3; if(camp>.5) a*=.88+.24*f(w*2.3); if(green.x>.5){ float s=smoothstep(green.y+14.,green.y-22.,w.y+(f(w*.09)-.5)*38.); vec3 t=mix(vec3(.105,.130,.045),vec3(.175,.180,.068),f(w*.05)*.5+f(w*.4)*.5)*(.62+.62*mix(.5,f(w*vec2(9.,5.)),k)); t=mix(t,vec3(.27,.23,.10),smoothstep(.62,.8,f(w*.02+7.))*.55); if(eve>1.5) t=mix(t,vec3(dot(t,vec3(.33)))*vec3(.96,1.02,.98),.72); a=mix(a,t,s*(.80+.20*mid)); }
 if(sea<0.){ float e=sea+sin(w.x*.05)*2.+sin(clock*.55+w.x*.013)*1.6; if(w.y<e+5.) a*=mix(.55,1.,smoothstep(e,e+5.,w.y)); if(w.y<e){ float q=e-w.y,t=sin(w.y*.9+clock*1.5+f(w*.12)*5.)*.5+.5; vec3 v=normalize(p),b=normalize(vec3((f(w*.7+clock*.4)-.5)*.30,1.,(f(w*vec2(.35,1.1)-clock*.6)-.5)*.42)),h=reflect(v,b); h.y=abs(h.y); float k2=.05+.75*pow(1.-max(-v.y,0.),4.); vec3 c=mix(mix(vec3(.20,.21,.17),vec3(.055,.095,.10),smoothstep(0.,26.,q)),air(h)*.8,k2); float foam=smoothstep(1.4,.0,q)+smoothstep(.93,1.,t)*smoothstep(26.,3.,q)*smoothstep(.35,.7,f(w*vec2(.25,1.6)+clock*.2)); c=mix(c,vec3(.80,.77,.68),clamp(foam,0.,.85)); o=vec4(grade(far(c,p),gl_FragCoord.xy),1.); return; } }
 float low=mix(.26,1.,smoothstep(.05,.27,sun.y)); float bare=(1.-scrub)*smoothstep(.35,.62,big)*dunes; vec2 wind=normalize(vec2(.86,.5)); float ph=dot(w,wind)*17.+f(w*.45)*9.+f(w*1.7)*2.2; float rip=cos(ph)*(1.-smoothstep(9.,34.,d))*bare; a*=1.+sin(ph)*.07*(1.-smoothstep(9.,34.,d))*bare; vec3 m=normalize(n+vec3(wind.x,0.,wind.y)*rip*.26*mix(.55,1.,low)+vec3(f(w*3.)-.5,0.,f(w*3.+40.)-.5)*.32*k*low+vec3(f(w*14.)-.5,0.,f(w*14.+9.)-.5)*.30*k*low); vec3 e=shine(a,m,lit(lp,max(dot(m,sun),0.))); if(eve>.5) e+=warm(a,m,p); vec3 k3=far(e,p); if(eve<.5&&mist<.004&&sun.y>.28&&sea>=0.){ vec3 v=normalize(p); float t=atan(v.x,v.z)*90.; float g=smoothstep(-.0105,-.0035,v.y+(f(vec2(t*.35,clock*.35))-.5)*.006)*smoothstep(260.,700.,d); g*=smoothstep(.30,.55,f(vec2(t*.10,3.))+.18*f(vec2(t*1.7,clock*1.3))); k3=mix(k3,air(vec3(v.x,.035+.02*f(vec2(t,clock*2.)),v.z)),g*.85); } o=vec4(grade(k3,gl_FragCoord.xy),1.); }`;
const SVS = HEAD + `
uniform mat4 back; out vec3 d; void main(){ vec2 a=vec2((gl_VertexID<<1)&2,gl_VertexID&2)*2.-1.; vec4 v=back*vec4(a,1.,1.); d=v.xyz/v.w; gl_Position=vec4(a,.99999,1.); }`;
const SFS = HEAD + GRADE + `
in vec3 d; out vec4 o; uniform float hills,pole; float r(vec2 a){ a=fract(a*vec2(.1031,.1030)); a+=dot(a,a.yx+33.33); return fract((a.x+a.y)*a.x); }
float f(vec2 a){ vec2 i=floor(a),u=fract(a); u=u*u*(3.-2.*u); return mix(mix(r(i),r(i+vec2(1,0)),u.x),mix(r(i+vec2(0,1)),r(i+vec2(1,1)),u.x),u.y); }
void main(){ vec3 v=normalize(d); vec3 c=air(v); float a=atan(v.x,v.z)*6.; if(v.y>.01&&eve<.5){ vec2 u=v.xz/(v.y+.12)*1.3+clock*.002; float k=f(u)*.5+f(u*2.1)*.3+f(u*4.7)*.2; c=mix(c,mix(vec3(1.25,.62,.42),vec3(1.05,1.04,1.02),smoothstep(.1,.35,sun.y)),smoothstep(.62,.92,k)*(mist>.004?.9:.42)*smoothstep(.04,.3,v.y)); }
 if(eve>1.5&&v.y>.02){ vec2 g=vec2(atan(v.x,v.z)*160.,v.y*190.); vec2 i=floor(g); float k=r(i); vec2 u=fract(g)-.5-vec2(r(i+7.)-.5,r(i+13.)-.5)*.6; c+=step(.965,k)*smoothstep(.13,.0,length(u))*(.25+r(i+3.)*.75)*smoothstep(.02,.25,v.y); }
 // The Pole Star, due north and as high as it stands at Romani.
 if(pole>.5) c+=vec3(1.,.96,.88)*smoothstep(.999985,.999996,dot(v,vec3(0.,.515,-.857)))*1.5;
 float h=(.016+.052*f(vec2(a*1.3+3.,1.))+.010*f(vec2(a*6.,7.)))*hills; if(v.y<h) c=hills<.01?air(vec3(v.x,0.,v.z)):eve>1.5?vec3(.05,.055,.065):mix(vec3(.42,.30,.30),air(vec3(v.x,.03,v.z)),.58); if(mist>0.) c=mix(c,vec3(.58,.61,.64)*(1.+.12*smoothstep(0.,.5,v.y)),clamp(mist*45.,0.,1.)*mix(1.,.93,smoothstep(.1,.9,v.y))); o=vec4(grade(c,gl_FragCoord.xy),1.); }`;
// Rain: short lines in a box of air that goes about with me.
const RVS = HEAD + `
uniform mat4 view; uniform vec3 eye; out float a; float r(float n){ return fract(sin(n*12.9898)*43758.5453); } void main(){ float i=float(gl_VertexID/2),e=float(gl_VertexID&1); vec3 b=vec3(22.,13.,22.); vec3 h=vec3(r(i),r(i+.37),r(i+.71))*b; h+=vec3(clock*3.2,-clock*(10.+r(i+.9)*3.),clock*1.1)-eye; vec3 p=mod(h,b)-b*.5; p+=e*vec3(.085,-.30,.03); a=(.22+.26*r(i+.2))*(1.-smoothstep(7.,11.,length(p.xz)))*smoothstep(.5,1.6,length(p)); gl_Position=view*vec4(p,1.); }`;
const RFS = HEAD + `
in float a; out vec4 o; void main(){ o=vec4(vec3(.80,.77,.70),a); }`;
const DVS = HEAD + `
layout(location=0) in vec2 k; layout(location=1) in vec4 at; layout(location=2) in vec3 how; uniform mat4 view; uniform vec3 across; out vec2 u; out float a,z,t,up; out vec3 p; void main(){ float age=how.x,kind=how.z,life=kind<.5?2.9:kind<1.5?.7:kind<2.5?6.5:kind>4.5?5.:kind<3.5?.85:.14; t=age/life; u=k; z=kind; if(t<0.||t>1.){ gl_Position=vec4(2.); return; }
 float s=how.y*(kind<1.5?.7+t*2.1:.6+t*1.7); vec3 c=at.xyz+vec3(at.w*age*.5,kind>3.5?0.:kind>2.5?age*2.6:kind>1.5?age*1.6-age*age*.05:t*.8*how.y,0.); if(kind>2.5) s=how.y*(1.1-t*.75); if(kind>3.5) s=how.y*(.7+t*.6); if(kind>4.5) s=how.y*(.75+t*1.3); p=c+across*k.x*s+vec3(0.,1.,0.)*k.y*s*.8; a=(1.-t)*min(t*9.,1.)*(kind<.5?.34:kind<1.5?.75:kind<2.5?.62-eve*.3:kind<3.5?.9:1.); if(kind>3.5) a=1.-t*t; if(kind>4.5) a=(1.-t)*min(t*14.,1.)*.8; up=kind<2.5?p.y-at.y+.22:9.; gl_Position=view*vec4(p,1.); }`;
const DFS = HEAD + GRADE + `
in vec2 u; in float a,z,t,up; in vec3 p; out vec4 o; float r(vec2 a){ return fract(sin(dot(a,vec2(12.9,78.2)))*43758.5); } float f(vec2 a){ vec2 i=floor(a),u=fract(a); u=u*u*(3.-2.*u); return mix(mix(r(i),r(i+vec2(1,0)),u.x),mix(r(i+vec2(0,1)),r(i+vec2(1,1)),u.x),u.y); }
void main(){ float d=1.-length(u); if(d<=0.) discard; float k=smoothstep(0.,.75,d+(f(u*3.+t*2.)-.5)*.6)*a; vec3 c=z<.5?vec3(.95,.66,.38):z<1.5?vec3(1.05,1.0,.92):z<2.5?mix(vec3(.26,.20,.14),vec3(.50,.41,.30),t)*(1.-eve*.72):z<3.5?mix(vec3(2.3,.92,.13),vec3(.95,.13,.015),t):z>4.5?mix(vec3(.30,.26,.20),vec3(1.05,1.,.90),smoothstep(-.7,.6,u.y+f(u*4.)*.5-.2)):vec3(3.4,2.3,1.05)*(.6+d); if(eve>.5&&z<.5) c*=.4; o=vec4(grade(c,gl_FragCoord.xy),k*smoothstep(.6,3.,length(p))*smoothstep(0.,.55,up)); }`;
const build = (v, f) => { const p = gl.createProgram(); for (const [t, s] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]]) { const h = gl.createShader(t); gl.shaderSource(h, s); gl.compileShader(h); if (!gl.getShaderParameter(h, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(h)); gl.attachShader(p, h); } gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(p)); const u = {}; for (let i = 0; i < gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i++) { const n = gl.getActiveUniform(p, i).name; u[n] = gl.getUniformLocation(p, n); } return { p, u }; };

// ---- models ----
// Undoes field/pack.py: columns back into rows, and differences back into numbers.
function unpacked(z, at, nv, nt) {
  const o = new Uint8Array(nv * 12 + nt * 6), w = new Int16Array(o.buffer, 0, nv * 6), ix = new Uint16Array(o.buffer, nv * 12, nt * 3);
  for (let k = 0; k < 3; k++) { let v = 0; const lo = at + k * nv, hi = lo + 3 * nv; for (let i = 0; i < nv; i++) { const u = z[lo + i] | z[hi + i] << 8; v += u >>> 1 ^ -(u & 1); w[i * 6 + k] = v; } }
  for (let k = 0; k < 6; k++) { let v = 0; const c = at + (6 + k) * nv; for (let i = 0; i < nv; i++) { v = v + z[c + i] & 255; o[i * 12 + 6 + k] = v; } }
  let v = 0; const lo = at + 12 * nv, hi = lo + nt * 3; for (let i = 0; i < nt * 3; i++) { const u = z[lo + i] | z[hi + i] << 8; v += u >>> 1 ^ -(u & 1); ix[i] = v; }
  return o;
}
async function take(pack) {
  const z = new Uint8Array(await new Response(new Blob([Uint8Array.from(atob(pack.gz), c => c.charCodeAt(0))]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
  for (const [name, nv, nt, unit, data] of pack.index) {
    if (name === '@town') { lots = data.split(',').filter(Boolean).map(Number); continue; }
    // Whose head a man has, and where on him it goes (field/bake_men.cap): the place in hundredths of a millimetre, then three directions.
    if (name === '@heads') { const q = data.split(','), v = q.slice(1, 14).map(Number), u = [0, 1, 2].map(k => unit3(v.slice(4 + k * 3, 7 + k * 3))); wears[q[0]] = { of: 'head ' + v[0], hat: q[14] || '', at: v.slice(1, 4).map(a => a / 100 * MM), m: [0, 1, 2].map(i => u.map(a => a[i])) }; continue; }
    // And his hands (field/bake_hands.cap), left and then right.
    if (name === '@hands') { const q = data.split(','), v = q.slice(1).map(Number); grips[q[0]] = [0, 1].map(s => { const o = 1 + s * 13, u = [0, 1, 2].map(k => unit3(v.slice(o + 4 + k * 3, o + 7 + k * 3))); return { of: `hand ${v[o]} ${s}`, tone: v[0], at: v.slice(o + 1, o + 4).map(a => a / 100 * MM), m: [0, 1, 2].map(i => u.map(a => a[i])) }; }); continue; }
    // The piano's fall (field/bake_fall.cap): for each of its pieces at each step, where it is and which way up.
    if (name === '@fall bones') { fall = { of: data.split(',') }; continue; }
    if (name === '@fall') { const n = nv * nt * 6, w = new Int16Array(n), lo = data, hi = data + n; for (let c = 0, i = 0; c < nt * 6; c++) { let v = 0; for (let f = 0; f < nv; f++, i++) { const u = z[lo + i] | z[hi + i] << 8; v += u >>> 1 ^ -(u & 1); w[f * nt * 6 + c] = v; } } fall.at = w; fall.steps = nv; continue; }
    const b = unpacked(z, data, nv, nt), vao = gl.createVertexArray(), vb = gl.createBuffer(), ib = gl.createBuffer(), at = gl.createBuffer();
    gl.bindVertexArray(vao); gl.bindBuffer(gl.ARRAY_BUFFER, vb); gl.bufferData(gl.ARRAY_BUFFER, b.subarray(0, nv * 12), gl.STATIC_DRAW);
    [[0, 3, gl.SHORT, false, 0], [1, 2, gl.BYTE, true, 6], [2, 3, gl.UNSIGNED_BYTE, true, 8], [3, 1, gl.UNSIGNED_BYTE, false, 11]].forEach(([i, n, t, u, o]) => { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, n, t, u, 12, o); });
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, b.subarray(nv * 12, nv * 12 + nt * 6), gl.STATIC_DRAW);
    gl.bindBuffer(gl.ARRAY_BUFFER, at); for (const i of [4, 5]) { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, 4, gl.FLOAT, false, 32, (i - 4) * 16); gl.vertexAttribDivisor(i, 1); }
    models[name] = { folk: /^(hand |head |hat |rider|my |trooper|farrier|sentry|major|cairo officer|crowd|picket|gang|hurt|keeper|porter|woman|lead|medic|abed|mate|advance|down|server|layer|loader|mg|their|surrender|line|aim|run|charge|welsh|kiwi|digger|padre|guard|staff|household)/.test(name) ? 1 : 0, vao, at, n: nt * 3, unit: unit * MM * (/^fall/.test(name) ? .25 : 1), bends: /^own /.test(name) ? 2 : /^(herd|loose|of the twelve)/.test(name) ? 2 : 0, linear: /^(house|town|fall|aeroplane|hedge|olive|telegraph|breach|city|jaffa|citadel|round tower|stairs|terrace|bridge|staff|guard|hand |head |hat |dressing|water |dug |bivouac|mess |siding|rock|palm|spring|hare|mud|saltbush|barley|church|sand patch|tank|digger|padre|trench|spoil|white|welsh|kiwi|grass|pillar|sand cart|heliograph|forge|anvil|saddle stand|lamp|run|aim|rider|charge|my |trooper|farrier|sentry|major|cairo|crowd|picket|gang|hurt|keeper|porter|woman|lead|school|well|trough|flag|things|iron|lantern|medic|abed|residence|household|mate|maxim|krupp|thirteen|limber|line |advance|down|bags|server|layer|loader|mg|their|surrender|camel)/.test(name) ? 0 : 1, all: [] };
  }
  gl.bindVertexArray(null);
}
async function fetched(file, tell) {
  if (packs[file]) return; const r = await fetch(file); if (!r.ok) throw Error(file); const parts = [], rd = r.body.getReader(); let n = 0;
  for (;;) { const { done, value } = await rd.read(); if (done) break; parts.push(value); n += value.length; tell(n); }
  await take(JSON.parse(await new Blob(parts).text())); packs[file] = true;
}

// ---- matrices ----
const mul = (a, b) => { const o = new Float32Array(16); for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) for (let k = 0; k < 4; k++) o[i * 4 + j] += a[k * 4 + j] * b[i * 4 + k]; return o; };
const axes = (x, y, z) => new Float32Array([x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0, 0, 0, 0, 1]);
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], unit3 = a => { const l = Math.hypot(...a); return a.map(v => v / l); };
const lens = (f, w, n, far) => new Float32Array([f / w, 0, 0, 0, 0, f, 0, 0, 0, 0, (far + n) / (n - far), -1, 0, 0, 2 * far * n / (n - far), 0]);

function lay() {
  // The plain, on a grid that Capstan gives the height of. Finer where the ride is, and out to the sky beyond.
  const sand = E.f_get(0) >= 5, camp = E.f_get(0) >= 2, xs = [], zs = [], push = (l, a, b, s) => { for (let v = a; v < b; v += s) l.push(v); };
  if (sand) { push(xs, -4000, -600, 200); push(xs, -600, -260, 34); push(xs, -260, 260, 5); push(xs, 260, 600, 34); push(xs, 600, 4001, 200); push(zs, -4000, -1400, 200); push(zs, -1400, -1130, 30); push(zs, -1130, 340, 5); push(zs, 340, 700, 30); push(zs, 700, 4001, 200); }
  else if (camp) { push(xs, -4000, 4001, 500); push(zs, -4000, 4001, 500); } else { push(xs, -24000, -4000, 800); push(xs, -4000, -1600, 200); push(xs, -1600, -400, 50); push(xs, -400, 400, 20); push(xs, 400, 1600, 50); push(xs, 1600, 4000, 200); push(xs, 4000, 24001, 800); push(zs, -20000, -2000, 800); push(zs, -2000, 500, 100); push(zs, 500, 9200, 20); push(zs, 9200, 11000, 100); push(zs, 11000, 24001, 800); }
  const v = new Float32Array(xs.length * zs.length * 6), ix = []; const h = zs.map(z => xs.map(x => E.f_rise(x * 1000, z * 1000) * MM));
  zs.forEach((z, j) => xs.forEach((x, i) => { const o = (j * xs.length + i) * 6, i0 = Math.max(i - 1, 0), i1 = Math.min(i + 1, xs.length - 1), j0 = Math.max(j - 1, 0), j1 = Math.min(j + 1, zs.length - 1), n = unit3([-(h[j][i1] - h[j][i0]) / (xs[i1] - xs[i0]), 1, -(h[j1][i] - h[j0][i]) / (zs[j1] - zs[j0])]); v.set([x, h[j][i], z, ...n], o); if (i && j) { const a = j * xs.length + i, b = a - 1, c = a - xs.length, d = c - 1; ix.push(d, b, a, d, a, c); } }));
  if (!ground) { ground = { vao: gl.createVertexArray(), v: gl.createBuffer(), i: gl.createBuffer() }; }
  gl.bindVertexArray(ground.vao); gl.bindBuffer(gl.ARRAY_BUFFER, ground.v); gl.bufferData(gl.ARRAY_BUFFER, v, gl.STATIC_DRAW); for (const i of [0, 1]) { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, 3, gl.FLOAT, false, 24, i * 12); } gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ground.i); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint32Array(ix), gl.STATIC_DRAW); gl.bindVertexArray(null); ground.n = ix.length;
}

// ---- a frame ----
const chance = (a, b) => { let h = Math.imul(a, 374761393) + Math.imul(b, 668265263) | 0; h = Math.imul(h ^ h >>> 13, 1274126177); return ((h ^ h >>> 16) >>> 0) / 4294967296; };
function gather(eye, ahead) {
  for (const k in models) models[k].all.length = 0;
  const mem = new Int32Array(E.memory.buffer, E.f_scene(), 16384), n = mem[0];
  for (let i = 0; i < n; i++) { const o = 1 + i * 8, m = models[names[mem[o]] ??= say(12, mem[o])]; if (names[mem[o]] === 'the fall' && fall) { let q = Math.min(mem[o + 7], fall.steps - 1) * fall.of.length * 6; for (const k of fall.of) { const w = fall.at; if (w[q + 1] > -20000) models[k].all.push((mem[o + 1] + w[q]) * MM - eye[0], w[q + 1] * MM - eye[1], w[q + 2] * MM - eye[2], w[q + 5] * TURN, w[q + 3] * TURN, w[q + 4] * TURN, 0, 0); q += 6; } continue; } if (m) m.all.push(mem[o + 1] * MM - eye[0], mem[o + 2] * MM - eye[1], mem[o + 3] * MM - eye[2], mem[o + 4] * TURN, mem[o + 5] * TURN, mem[o + 6] * TURN, mem[o + 7], i === n - 1 || i === n - 2 ? 1 : 0); }
  const eve = E.f_get(0) === 4; if ((E.f_get(15) && E.f_get(0) === 1 || eve) && lots) for (let i = 0; i + 3 < lots.length; i += 4) {
    const kind = lots[i]; if (kind === 12 || eve && (kind === 14 || kind === 11)) continue; const x = lots[i + 1] * MM - eye[0], z = lots[i + 2] * MM - eye[2], d = Math.hypot(x, z); if (x * ahead[0] + z * ahead[2] < -60) continue;
    const m = models['town ' + ['house 0', 'house 1', 'house 2', 'house 3', 'house 4', 'house 5', 'house 6', 'house 7', 'shops', 'shops high', 'mosque', 'governor', '', 'saraya', 'school', 'station', 'tower'][kind] + (d < 130 ? '' : ' far')]; if (m) m.all.push(x, (eve ? 0 : E.f_rise(lots[i + 1], lots[i + 2]) * MM - .15) - eye[1], z, -lots[i + 3] * Math.PI / 2, 0, 0, 0, 0);
  }
  // Standing barley: thick about me, thinner as it goes off.
  if (models['barley 0'] && E.f_get(0) === 9 && E.f_get(23) < 3) { const S = 1.15, bx = Math.floor(eye[0] / S), bz = Math.floor(eye[2] / S), N = touch ? 30 : 46; for (let i = -N; i <= N; i++) for (let j = -N; j <= N; j++) { const q = i * i + j * j; if (q > N * N) continue; const a = bx + i, b = bz + j, c = chance(a, b); if (q > 500 && c > 1.25 - q / N / N) continue; const x = (a + chance(b, a)) * S, z = (b + chance(a + 9, b)) * S, dx = x - eye[0], dz = z - eye[2]; if (dx * ahead[0] + dz * ahead[2] < -1.5 || dx * dx + dz * dz < .5 || !E.f_crop(x * 1000 | 0, z * 1000 | 0)) continue; models[q > 130 ? 'barley far' : 'barley ' + (a + b & 1)].all.push(dx, E.f_rise(x * 1000 | 0, z * 1000 | 0) * MM - eye[1], dz, c * 60, Math.sin(E.f_get(10) / 900 + x * .3 + z * .2) * .05, 0, 0, 0); } }
  // Scrub and stones, always the same ones in the same places.
  const camp = E.f_get(0) === 2, cx = Math.floor(eye[0] / 2.6), cz = Math.floor(eye[2] / 2.6);
  if (models['scrub 0'] && (E.f_get(0) < 3 || E.f_get(0) >= 5)) for (let i = -22; i <= 22; i++) for (let j = -22; j <= 22; j++) {
    const a = cx + i, b = cz + j, r = chance(a, b); if (camp && (r < .72 || (a * 2.6 > -34 && a * 2.6 < 50 && b * 2.6 > -34 && b * 2.6 < 34))) continue; if (r < (E.f_get(0) >= 7 ? .12 : E.f_get(0) >= 5 ? .8 : .3)) continue; const x = (a + chance(b, a)) * 2.6, z = (b + chance(a + 9, b)) * 2.6, dx = x - eye[0], dz = z - eye[2]; if (dx * ahead[0] + dz * ahead[2] < -2 || (!camp && Math.abs(z - 1600) < 3 | Math.abs(z - 1540) < 3)) continue;
    if (E.f_get(0) === 11) { if (E.f_get(23) < 1 ? r < .9 : E.f_get(23) === 1 ? r < .86 : r < .42 || Math.abs(x) < 4 || z < -480) continue; if (E.f_get(23) === 1 && z < -697) continue; if (E.f_get(23) === 2) { if (r > .62) models['saltbush ' + (a + b & 1)]?.all.push(dx, E.f_rise(x * 1000 | 0, z * 1000 | 0) * MM - eye[1], dz, r * 60, 0, 0, 0, 0); continue; } } if (E.f_get(0) === 10) { if (E.f_get(23) > 1 && (r < .8 || Math.abs(x) < 5 || z < -545)) continue; if (r > .55 && r < .8) { models.stones?.all.push(dx, E.f_rise(x * 1000 | 0, z * 1000 | 0) * MM - eye[1], dz, r * 60, 0, 0, 0, 0); continue; } if (r < .72) continue; } if (E.f_get(0) === 9 && (E.f_get(23) < 3 || E.f_get(23) === 4 || r < .8 || (E.f_get(23) === 3 && Math.hypot(x - 150, z + 560) < 14))) continue; if (E.f_get(0) === 8 && (E.f_get(23) === 1 || E.f_get(23) === 4)) continue; if ((E.f_get(0) === 7 || E.f_get(0) === 8) && models['grass 0'] && (z < -78 + (chance(a, b + 5) - .5) * 30 || E.f_get(23) > 0 || E.f_get(0) === 8)) { const y = E.f_rise(x * 1000 | 0, z * 1000 | 0) * MM - eye[1]; models[r > .97 ? 'grass 2' : 'grass ' + (a + b & 1)].all.push(dx, y, dz, r * 60, 0, 0, 0, 0); const u = chance(a + 31, b), v = chance(a, b + 31); models['grass ' + (a & 1)].all.push(dx + u * 1.6 - .8, y, dz + v * 1.6 - .8, u * 40, 0, 0, 0, 0); continue; }
    models[r > .965 ? 'stones' : 'scrub ' + (a * 7 + b & 0x7fffffff) % 3].all.push(dx, E.f_rise(x * 1000 | 0, z * 1000 | 0) * MM - eye[1], dz, r * 60, 0, 0, 0, 0);
  }
}
// Heads are models of their own. One goes on every man near enough to have one, and whoever is standing about looks round at me when I am close.
const by3 = (A, v) => A.map(r => r[0] * v[0] + r[1] * v[1] + r[2] * v[2]), mul3 = (A, B) => A.map(r => [0, 1, 2].map(j => r[0] * B[0][j] + r[1] * B[1][j] + r[2] * B[2][j]));
const turned = (x, y, z, R, p, M, tone) => [x + p[0], y + p[1], z + p[2], Math.atan2(M[0][2], M[2][2]), Math.atan2(-M[1][0], M[1][1]), Math.asin(Math.max(-1, Math.min(1, -M[1][2]))), tone, 0];
const stands = m => { const [t, a, b] = m, ca = Math.cos(a), sa = Math.sin(a), cb = Math.cos(b), sb = Math.sin(b), ct = Math.cos(t), st = Math.sin(t), q = [[ca, sa, 0], [-sa * cb, ca * cb, -sb], [-sa * sb, ca * sb, cb]]; return [q[0].map((v, j) => v * ct + q[2][j] * st), q[1], q[2].map((v, j) => v * ct - q[0][j] * st)]; };
function hold() {
  for (const k in grips) { const m = models[k]; if (!m) continue; for (let i = 0; i < m.all.length; i += 8) { const [x, y, z] = m.all.slice(i, i + 3), R = stands(m.all.slice(i + 3, i + 6)); if (x * x + z * z > 900) continue;
    for (const g of grips[k]) { const p = by3(R, g.at), d = Math.hypot(x + p[0], y + p[1], z + p[2]), o = models[g.of + (d < 3 ? '' : ' mid')]; if (o) o.all.push(...turned(x, y, z, R, p, mul3(R, g.m), g.tone)); } } }
}
function crown() {
  for (const k in wears) {
    const m = models[k], w = wears[k], fine = models[w.of], plain = models[w.of + ' mid']; if (!m || !fine && !plain) continue; const idle = /halt|guard|crowd|trooper|sentry|picket|keeper|porter|padre|abed|major|welsh \d|kiwi 0/.test(k);
    for (let i = 0; i < m.all.length; i += 8) {
      const [x, y, z, t, a, b] = m.all.slice(i, i + 6), ca = Math.cos(a), sa = Math.sin(a), cb = Math.cos(b), sb = Math.sin(b), ct = Math.cos(t), st = Math.sin(t);
      const q = [[ca, sa, 0], [-sa * cb, ca * cb, -sb], [-sa * sb, ca * sb, cb]], R = [q[0].map((v, j) => v * ct + q[2][j] * st), q[1], q[2].map((v, j) => v * ct - q[0][j] * st)];
      let H = w.m, p = by3(R, w.at); const d = Math.hypot(x + p[0], y + p[1], z + p[2]);
      if (idle && d < 7) {
        // About the neck: turned by e towards the left, and tipped by up.
        const c = [0, 1, 2].map(j => -(R[0][j] * (x + p[0]) + R[1][j] * (y + p[1]) + R[2][j] * (z + p[2]))), g = Math.atan2(c[2], -c[0]), side = Math.abs(g), much = Math.min(1, (7 - d) / 2.5) * Math.min(1, Math.max(0, (2.5 - side) / .8)), e = Math.sign(g) * Math.min(side, .75) * much, up = Math.max(-.3, Math.min(.3, Math.atan2(c[1], Math.hypot(c[0], c[2])))) * much * .7;
        const ce = Math.cos(e), se = Math.sin(e), cu = Math.cos(up), su = Math.sin(up), K = mul3([[ce, 0, se], [0, 1, 0], [-se, 0, ce]], [[cu, su, 0], [-su, cu, 0], [0, 0, 1]]), N = [.040, -.125, 0], n = by3(K, N), o = by3(H, N.map((v, j) => v - n[j])); H = mul3(H, K); p = by3(R, w.at.map((v, j) => v + o[j]));
      }
      const M = mul3(R, H); for (const o of [fine && (d < 3.6 || !plain) ? fine : plain, models[w.hat]]) if (o) o.all.push(x + p[0], y + p[1], z + p[2], Math.atan2(M[0][2], M[2][2]), Math.atan2(-M[1][0], M[1][1]), Math.asin(Math.max(-1, Math.min(1, -M[1][2]))), 0, 0);
    }
  }
}
function draw(p, shadow) {
  for (const k in models) { const m = models[k]; if (!m.all.length || (shadow && / far$|canal|scrub/.test(k))) continue; gl.bindVertexArray(m.vao); gl.uniform1f(p.u.unit, m.unit); if (p.u.bends) gl.uniform1f(p.u.bends, m.bends); if (p.u.linear_) gl.uniform1f(p.u.linear_, m.linear); if (p.u.folk) gl.uniform1f(p.u.folk, m.folk); gl.drawElementsInstanced(gl.TRIANGLES, m.n, gl.UNSIGNED_SHORT, 0, m.all.length / 8); }
}
let shadowMap, shadowBox;
function picture() {
  const c = $('eyes'), w = Math.max(2, Math.round(c.clientWidth * size)), h = Math.max(2, Math.round(c.clientHeight * size)); if (c.width !== w || c.height !== h) { c.width = w; c.height = h; }
  const by = E.f_get(50), sand = E.f_get(0) >= 5, night = by < 0 ? sand && E.f_get(23) < 4 : by === 0, city = E.f_get(0) === 3, late = E.f_get(0) === 4 || night || by === 4 || by === 8 || by === 40, camp = E.f_get(0) >= 2 && !sand, eye = [0, 1, 2].map(i => window.CAM ? CAM[i] : E.f_eye(i) * MM), yaw = (window.CAM ? CAM[3] : E.f_eye(3)) * TURN, up = (window.CAM ? CAM[4] : E.f_eye(4)) * TURN, lean = E.f_eye(5) * TURN, clock = E.f_get(10) / 1000;
  const f = [-Math.cos(yaw) * Math.cos(up), Math.sin(up), Math.sin(yaw) * Math.cos(up)], r0 = unit3(cross(f, [0, 1, 0])), u0 = cross(r0, f), cl = Math.cos(lean), sl = Math.sin(lean), r = r0.map((v, i) => v * cl + u0[i] * sl), u = u0.map((v, i) => v * cl - r0[i] * sl);
  const sun = unit3(night ? [.05, -1, .02] : by === 1 ? [-.42, .10, -.90] : by === 2 ? [.12, .60, -.79] : by === 3 ? [.96, .25, -.10] : by === 4 ? [.11, .98, .18] : by === 5 ? [.83, .11, -.56] : by === 6 ? [-.49, .53, .69] : by === 7 ? [-.76, .16, -.64] : by === 8 ? [-.54, .33, -.77] : by === 10 ? [.10, .95, .20] : by === 11 ? [-.16, .79, .59] : by === 12 ? [.62, .47, -.62] : by === 13 ? [.78, .24, -.57] : by === 14 ? [.86, .085, -.50] : by === 21 ? [.30, .23, -.93] : by === 22 ? [-.30, .45, .84] : by === 23 ? [.82, .57, .06] : by === 24 ? [.10, .50, -.86] : by === 25 ? [.48, .86, -.15] : by === 30 ? [.60, .45, -.66] : by === 31 ? [.3, .8, -.5] : by === 32 ? [.65, .45, -.61] : by === 33 ? [.82, .57, -.06] : by === 40 ? [.32, .91, -.27] : by === 41 ? [.17, .09, -.98] : by === 42 ? [.87, .34, .36] : sand ? [.90, .115, -.36] : city ? [.25, .9, .35] : late ? [.62, .50, -.42] : camp ? [.55, .62, -.45] : E.f_get(15) ? [-.51, .075, -.86] : [-.80, .27, .36]), wide = w / h, zoom = (wide > 2 ? 1.72 : wide > 1.2 ? 1.42 : wide > .8 ? 1.2 : .92) * (1 + E.f_get(37) ** 2 / 1e6 * 7), look = axes(r, u, f.map(v => -v)), view = mul(lens(zoom, wide, E.f_get(15) && !camp ? .16 : .09, E.f_get(15) && !camp ? 45000 : 9000), look);
  // From April 1917 on, each part is on ground of its own.
  const part = E.f_get(0) * 10 + (E.f_get(0) >= 9 ? Math.max(2, E.f_get(23) + (E.f_get(0) > 9 ? 3 : 0)) : 0); if (part !== laid) { laid = part; lay(); }
  gather(eye, f); crown(); hold();
  // The sun's own view of what is about me.
  const s0 = unit3(cross(sun, [0, 1, 0])), s1 = cross(s0, sun), R = camp ? 48 : 40, cx = f[0] * R * .62, cz = f[2] * R * .62, L = axes(s0, s1, sun); const mid = [cx, -1.5, cz], light = new Float32Array(16); for (let i = 0; i < 4; i++) { light[i * 4] = L[i * 4] / R; light[i * 4 + 1] = L[i * 4 + 1] / R; light[i * 4 + 2] = -L[i * 4 + 2] / 110; } light[12] = -(s0[0] * mid[0] + s0[1] * mid[1] + s0[2] * mid[2]) / R; light[13] = -(s1[0] * mid[0] + s1[1] * mid[1] + s1[2] * mid[2]) / R; light[14] = (sun[0] * mid[0] + sun[1] * mid[1] + sun[2] * mid[2]) / 110; light[15] = 1;
  const set = p => { gl.useProgram(p.p); gl.uniform3fv(p.u.sun, night || E.f_get(54) > 0 ? [0, 0, 0] : sun); gl.uniform1f(p.u.clock, clock); if (p.u.clear) gl.uniform1f(p.u.clear, !camp && E.f_get(15) ? 1 : 0); if (p.u.dusk) gl.uniform1f(p.u.dusk, camp || night || by === 4 || by === 8 || by === 40 ? 0 : by === 31 ? -.55 : 1); if (p.u.mist) gl.uniform1f(p.u.mist, E.f_get(51) / 1000); if (p.u.eve) gl.uniform1f(p.u.eve, city ? 1 : late ? 2 : 0); if (p.u['fires[0]'] && late) { const q = i => [0, 1, 2].map(k => E.f_light(i, k) * MM - eye[k]).concat(E.f_light(i, 3) / 100 * (1 + Math.sin(clock * (11 + i * 3)) * .04)); gl.uniform4fv(p.u['fires[0]'], [...q(0), ...q(1)]); } else if (p.u['fires[0]']) { const k = city ? 5.2 + Math.sin(clock * 9) * .35 + Math.sin(clock * 23.7) * .3 : 0; const in_ = eye[2] < -3.6, room = eye[1] > 11 && eye[2] > -8.6, lamp = room || !in_ ? [-2, 13.7, -6.3] : [-4.9, [2.25, 6.45, 10.05, 13.65].reduce((a, b) => Math.abs(b - eye[1] - .3) < Math.abs(a - eye[1] - .3) ? b : a), eye[2] > -8.4 && eye[1] < 3 ? Math.max(-10.3, eye[2] - 1.2) : -10]; gl.uniform4fv(p.u['fires[0]'], [-8.2 - eye[0], 1.9 - eye[1], .9 - eye[2], in_ && !room ? k * Math.max(.04, 1 + (eye[2] + 3.6) / 4) : k, lamp[0] - eye[0], lamp[1] - eye[1], lamp[2] - eye[2], !city ? 0 : in_ ? 1.5 : 1.2]); } if (p.u.view) gl.uniformMatrix4fv(p.u.view, false, view); if (p.u.light) gl.uniformMatrix4fv(p.u.light, false, light); if (p.u.dark) gl.uniform1i(p.u.dark, 0); if (p.u.shadowed) gl.uniform1f(p.u.shadowed, 1); };
  gl.bindTexture(gl.TEXTURE_2D, null); gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.disable(gl.BLEND);
  for (const k in models) { const m = models[k]; if (m.all.length) { gl.bindVertexArray(m.vao); gl.bindBuffer(gl.ARRAY_BUFFER, m.at); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(m.all), gl.DYNAMIC_DRAW); } }
  gl.bindFramebuffer(gl.FRAMEBUFFER, shadowBox); gl.viewport(0, 0, 2048, 2048); gl.clear(gl.DEPTH_BUFFER_BIT); gl.useProgram(shade.p); gl.uniformMatrix4fv(shade.u.view, false, light); gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(1.5, 3); draw(shade, true); gl.disable(gl.POLYGON_OFFSET_FILL);
  gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, w, h); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.bindTexture(gl.TEXTURE_2D, shadowMap);
  set(prog); draw(prog, false);
  set(ground.prog); gl.uniform3fv(ground.prog.u.eye, eye); gl.uniform4f(ground.prog.u.cut, 1600, 1540, 0, !camp && E.f_get(14) > 0 ? 1 : 0); gl.uniform1f(ground.prog.u.camp, camp ? 1 : 0); gl.uniform2f(ground.prog.u.green, by >= 4 && by !== 11 && by !== 14 && by < 23 ? 1 : 0, by === 4 ? -78 : 9999); gl.uniform1f(ground.prog.u.dunes, E.f_get(0) === 5 || E.f_get(0) === 6 ? 1 : camp ? .25 : E.f_get(0) === 11 && E.f_get(23) === 0 ? .5 : .1); gl.uniform1f(ground.prog.u.sea, by === 11 || by === 24 || by === 41 ? -700 : 1); gl.bindVertexArray(ground.vao); gl.drawElements(gl.TRIANGLES, ground.n, gl.UNSIGNED_INT, 0);
  set(sky); const t = Math.tan, a = wide / zoom, b = 1 / zoom; gl.uniformMatrix4fv(sky.u.back, false, new Float32Array([r[0] * a, r[1] * a, r[2] * a, 0, u[0] * b, u[1] * b, u[2] * b, 0, 0, 0, 0, 0, f[0], f[1], f[2], 1])); gl.uniform1f(sky.u.pole, night && by < 0 ? 1 : 0); gl.uniform1f(sky.u.hills, city || sand ? 0 : late ? .5 : camp ? .25 : E.f_get(15) ? 0 : 1); c.style.opacity = 1 - E.f_get(36) / 1000; if (E.f_get(52) !== !bore?.hidden * 1) { if (!bore) { bore = document.createElement('div'); bore.style.cssText = 'position:absolute;inset:0;pointer-events:none;background:radial-gradient(circle at 50% 50%,transparent 0 25vmin,rgba(12,10,8,.55) 25.6vmin,#4a4238 26.4vmin,#1a1612 28vmin,#2c2620 29.5vmin,#120f0c 33vmin,#070605 46vmin)'; c.after(bore); } bore.hidden = !E.f_get(52); } gl.bindVertexArray(sky.vao); gl.depthFunc(gl.LEQUAL); gl.drawArrays(gl.TRIANGLES, 0, 3);
  if (E.f_get(54) > 0) { set(rain); gl.uniform3fv(rain.u.eye, eye); gl.bindVertexArray(sky.vao); gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false); gl.drawArrays(gl.LINES, 0, 6400); gl.depthMask(true); gl.disable(gl.BLEND); }
  // Dust and smoke.
  const at = E.f_puffs(), mem = new Int32Array(E.memory.buffer, at, 1100 * 7), ms = E.f_get(10), d = []; for (let i = 0; i < 1100; i++) { const o = i * 7, age = (ms - mem[o + 3]) / 1000; if (age >= 0 && age < 6.5 && mem[o + 4]) d.push([mem[o] * MM - eye[0], mem[o + 1] * MM + E.f_rise(mem[o], mem[o + 2]) * MM - eye[1], mem[o + 2] * MM - eye[2], mem[o + 6] * MM, age, mem[o + 4] * MM, mem[o + 5]]); }
  if (d.length) { d.sort((p, q) => Math.hypot(q[0], q[2]) - Math.hypot(p[0], p[2])); set(dust); gl.uniform3fv(dust.u.across, r); gl.bindVertexArray(dust.vao); gl.bindBuffer(gl.ARRAY_BUFFER, dust.at); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(d.flat()), gl.DYNAMIC_DRAW); gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, d.length); gl.depthMask(true); gl.disable(gl.BLEND); }
  gl.bindVertexArray(null);
}
function ready_() {
  if (gl) return true; gl = $('eyes').getContext('webgl2', { antialias: true, alpha: false, powerPreference: 'high-performance' }); if (!gl) return false;
  prog = build(VS, FS); shade = build(VS, HEAD + 'void main(){}'); sky = build(SVS, SFS); sky.vao = gl.createVertexArray(); dust = build(DVS, DFS); rain = build(RVS, RFS); ground = { vao: gl.createVertexArray(), v: gl.createBuffer(), i: gl.createBuffer(), prog: build(GVS, GFS) };
  dust.vao = gl.createVertexArray(); gl.bindVertexArray(dust.vao); const q = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, q); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0); dust.at = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, dust.at); [[1, 4, 0], [2, 3, 16]].forEach(([i, n, o]) => { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, n, gl.FLOAT, false, 28, o); gl.vertexAttribDivisor(i, 1); }); gl.bindVertexArray(null);
  shadowMap = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, shadowMap); gl.texImage2D(gl.TEXTURE_2D, 0, gl.DEPTH_COMPONENT24, 2048, 2048, 0, gl.DEPTH_COMPONENT, gl.UNSIGNED_INT, null); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE], [gl.TEXTURE_COMPARE_FUNC, gl.LEQUAL]]) gl.texParameteri(gl.TEXTURE_2D, k, v); shadowBox = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, shadowBox); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, shadowMap, 0); gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  $('eyes').addEventListener('webglcontextlost', e => { e.preventDefault(); stop('The graphics card let go of the picture. Reload the page to go on.'); });
  return true;
}

// ---- sound: made in Capstan by research/beersheba-sound, and set off here by what happens ----
let clips = null, loops = {};
function ears() {
  if (sound) { sound.c.resume?.(); return; } try {
    const c = new (window.AudioContext || window.webkitAudioContext)(), out = c.createDynamicsCompressor(), g = c.createGain(); g.gain.value = .74; out.threshold.value = -9; out.ratio.value = 5; out.connect(g).connect(c.destination); sound = { c, out, g, beat: 0 };
    Promise.all([fetch('sounds.mp3').then(r => r.arrayBuffer()).then(b => c.decodeAudioData(b)), fetch('sounds.json').then(r => r.json())]).then(([b, l]) => {
      sound.b = b; clips = {}; for (const [n, at, len] of l) { const [k, i] = n.split(' '); (clips[k] ??= {})[i] = [at / 48000, len / 48000]; }
      for (const [k, [at, len]] of Object.entries(clips.loop)) { const s = c.createBufferSource(), g = c.createGain(); s.buffer = b; s.loop = true; s.loopStart = at; s.loopEnd = at + len; g.gain.value = 0; s.connect(g).connect(out); s.start(0, at + Math.random() * len); loops[k] = g.gain; }
      // Recorded lines, if there are any, in a file of their own.
      Promise.all([fetch('voices.mp3').then(r => r.ok ? r.arrayBuffer() : Promise.reject()).then(b => c.decodeAudioData(b)), fetch('voices.json').then(r => r.json())]).then(([v, l]) => { clips.say = {}; for (const [n, at, len] of l) clips.say[n.slice(4)] = [at / 48000, len / 48000, v]; }).catch(() => {});
    }).catch(x => console.warn('no sound', x));
  } catch {}
}
// kind: one of them by name, or any of its kind. pan -1 left to 1 right; late in seconds.
function play(kind, vol, pan = 0, late = 0, which, rate = 1) {
  if (!clips || vol < .004 || quiet) return; const l = clips[kind]; if (!l) return; const ks = Object.keys(l), [at, len, own] = l[which ?? ks[Math.random() * ks.length | 0]], { c, b, out } = sound, s = c.createBufferSource(), g = c.createGain(), p = c.createStereoPanner?.(); s.buffer = own || b; s.playbackRate.value = rate; g.gain.value = Math.min(vol, 1.6); s.connect(g); if (p) { p.pan.value = pan * .85; g.connect(p).connect(out); } else g.connect(out); s.start(c.currentTime + late, at, len);
}
// What is said aloud, wherever somebody has recorded it: the clip has the caption's own number, and a second speaker's has a 2 after it.
// The depot, Cairo and the evening use low numbers over again, so theirs begin with the place: 4.11.
let spoken = 0;
// Two of them say "him", and two of the horses are mares: those wait for a take of their own, with an f after it.
const clip_of = w => { const l = clips?.say, at = E.f_get(0), k = (at >= 5 && w >= 60 ? '' : at + '.') + w + ([264, 270].includes(w) && [4, 9].includes(E.f_get(3)) ? 'f' : ''); return l?.[k] ? k : ''; };
function speak(w) { if (w === spoken) return; spoken = w; const l = clips?.say, k = clip_of(w); if (!k) return; play('say', 1.25, 0, 0, k); if (l[k + '2']) play('say', 1.25, .3, l[k][1] + .35, k + '2'); }
let quiet = false;
const level = (k, v) => loops[k]?.setTargetAtTime(quiet ? 0 : v, sound.c.currentTime, .25);
function hear() {
  const mem = new Int32Array(E.memory.buffer, E.f_heard(), 80), l = Array.from(mem.subarray(1, 1 + mem[0] * 3)); if (!clips) return; const ex = E.f_eye(0), ez = E.f_eye(2), yaw = E.f_eye(3) * TURN;
  for (let i = 0; i < l.length; i += 3) {
    const dx = (l[i + 1] - ex) / 1000, dz = (l[i + 2] - ez) / 1000, d = Math.hypot(dx, dz), v = Math.min(1.3, 60 / Math.max(d, 24)), side = d < 1 ? 0 : Math.max(-1, Math.min(1, (dx * -Math.sin(yaw) + dz * -Math.cos(yaw)) / d)), late = Math.min(d / 345, 3);
    switch (l[i]) {
      case 1: play('howl', .12 + .32 * v, side); break; case 2: play('burst', .14 + .72 * v, side, late); break; case 3: play('shot', .16 + .95 * v, side, late); break; case 4: play('maxim', .2 + .75 * v, side, late); break;
      case 5: play('hoof', .8, 0, 0, 0, .8); play('leather', .5); break; case 6: play('blown', .5); play('leather', .4); sound.land = true; break; case 7: play('neigh', .2 + .8 * v, side); play('hoof', v, side, .15, 1, .7); break; case 8: play('irons', .3); play('leather', .45); break;
      case 9: play('call', .5, -.2, .6, 'forward'); break; case 12: play('call', .5, -.25, 0, 'trot'); break; case 13: play('call', .55, -.25, 0, 'gallop'); break; case 14: play('call', .7, -.25, 0, 'charge'); play('call', .7, -.25, 2.4, 'charge'); break;
      case 10: play('snort', .12 + .6 * Math.min(1, 6 / Math.max(d, 4)), side); break; case 11: play(Math.random() < .25 ? 'rico' : 'crack', .3 + Math.random() * .4, Math.random() * 1.8 - .9); break;
      case 15: if (clip_of(E.f_get(55))) break; play(['coo', 'yell', 'yell', 'word', 'word'][Math.random() * 5 | 0], .16 + 1.05 * Math.min(1, 9 / Math.max(d, 5)), side); break; case 22: play('thud', 1.2 * Math.min(1, 9 / Math.max(d, 6)), side); break; case 23: play('piano', 1.6 * Math.min(1, 14 / Math.max(d, 9)), side, d / 345); break; case 24: play('roar', 1.1 * Math.min(1, 14 / Math.max(d, 10)), side); break; case 25: play('hymn', 1.2); break; case 27: play('blown', .5, side, 0, undefined, .62); play('leather', .16); break; case 26: play('neigh', .4, side); break; case 28: play('gun', Math.min(1.1, .1 + 34 / Math.max(d, 30)), side, late); break; case 19: play('trooper', 1.1); break; case 20: play('major', 1.2 * Math.min(1, 5 / Math.max(d, 4)), side); break; case 21: play('orders', 1.2 * Math.min(1, 5 / Math.max(d, 4)), side); break; case 18: play('sergeant', 1.6, side); break; case 16: play('neigh', .06 + .5 * Math.min(1, 8 / Math.max(d, 6)), side); break; case 17: play('far', .12 + Math.random() * .22, side); break;
    }
  }
}
// My own horse, foot by foot; those about me as a crowd; and the air past my ears.
function hoofs() {
  if (!clips) return; if (E.f_get(0) === 3) return street(); const v = E.f_get(7), m = E.f_get(2), p = E.f_get(16) / 65536, n = E.f_get(21) / 1000, u = E.f_get(20), camp = E.f_get(0) === 2, down = E.f_get(1), gone = camp ? 0 : Math.max(0, 1 - E.f_get(8) / 1450);
  level('walk', u > 300 && u < 3600 ? n * .5 : camp ? .05 : 0); level('trot', u >= 3600 && u < 9000 ? n * .85 : 0); level('gallop', u >= 9000 ? n * (1.1 + .9 * gone) : 0); level('thunder', u > 4000 ? n * Math.min(u / 12000, 1) * (.6 + .9 * gone) : 0); level('rush', m && !down ? Math.min(v / 13000, 1) ** 2 * .3 : 0); level('wind', camp ? .16 : .11);
  if (v < 300 || down || E.f_get(1) === 2) return; const lands = !m ? [0, .5] : v < 3600 ? [0, .25, .5, .75] : v < 9000 ? [0, .36, .4, .7] : [0, .135, .33, .48], was = sound.beat; sound.beat = p; const w = !m ? .1 : v < 3600 ? .34 : v < 9000 ? .5 : .66;
  lands.forEach((b, i) => { if ((was < b && p >= b) || (p < was && (b > was || b <= p))) { play('hoof', w * (.8 + Math.random() * .3) * (m && v > 9000 ? [.7, .85, 1, 1.3][i] : 1), (i % 2 - .5) * .3, 0, undefined, m ? .95 + Math.random() * .1 : 1.4); if (m && i === 0) { if (Math.random() < .6) play('irons', .1 + Math.random() * .1, .1); if (Math.random() < .4) play('leather', .1 + Math.random() * .1); if (v > 9000) play('blown', .16 + Math.random() * .12); } } });
}

// The street: the fire, the crowd's own noise, which stops dead when the piano lands, and my boots.
function street() {
  const x = E.f_eye(0) / 1000, z = E.f_eye(2) / 1000, up = E.f_get(24), act = E.f_get(23), t = E.f_get(26), d = Math.hypot(x + 8.2, z - .9), hush = act === 6 && t < 2100, p = E.f_get(16) / 65536;
  for (const k of ['walk', 'trot', 'gallop', 'thunder', 'rush', 'wind']) level(k, k === 'walk' && act === 6 && t > 16000 && t < 38000 ? .5 : 0); const in_ = z < -3.8; level('fire', up ? .1 : in_ ? .05 : Math.min(.75, 5 / Math.max(d, 5))); level('crowd', hush ? .02 : E.f_get(25) ? .1 : up ? .24 : in_ ? .13 : .5);
  const was = sound.beat; sound.beat = p; if (E.f_get(7) > 300 && !E.f_get(1)) [0, .5].forEach((b, i) => { if ((was < b && p >= b) || (p < was && (b > was || b <= p))) play('hoof', in_ ? .17 : .09, (i - .5) * .3, 0, undefined, 1.4); });
}
// ---- the page round it ----
const el = (t, props = {}, ...kids) => { const e = Object.assign(document.createElement(t), props); e.append(...kids.filter(k => k != null)); return e; };
let was_ = '', fits = '';
// How the horse is, and how I am: the numbers and the words are condition.cap's, and dial.cap draws the dial they go on. The card is drawn once and turned.
const GAUGES = [['Breath', 4], ['Water', 40], ['Feed', 41], ['Legs', 42], ['Water', 44], ['Bottle', 45], ['Rest', 46]]; let card_ = '', rung = 0;
function dial(id, what) { const c = $(id), n = c.clientWidth > 150 ? 392 : 248 /* twice over, and words only where they can be read */; if (c.width !== n) c.width = c.height = n; c.getContext('2d').putImageData(new ImageData(new Uint8ClampedArray(E.memory.buffer, E.f_dial(what, n), n * n * 4).slice(), n, n), 0, 0); }
function fitness() {
  const mode = E.f_get(0), his = mode !== 3 && E.f_get(3) >= 0 && !!(E.f_get(2) || mode === 4), town = E.f_get(49); $('dial').hidden = mode === 3; $('me').hidden = mode === 3; if (mode === 3) { $('hisword').textContent = $('myword').textContent = ''; return; }
  $('card').style.transform = `rotate(${(-E.f_get(48) * 360 / 65536).toFixed(1)}deg)`; const w = $('dial').clientWidth, k = [w, town < 0 ? town : town >> 8].join(); if (k !== card_) { card_ = k; dial('card', 1); }
  const v = GAUGES.map(([, g]) => E.f_get(g)), key = [w, mode, his, ...v.map(n => n / 14 | 0), ...v.map(n => n < 250), E.f_get(43) / 40 | 0, E.f_get(47) / 40 | 0].join(); if (key === fits || (fits && performance.now() - rung < 250)) return; fits = key; rung = performance.now(); dial('ring', 0);
  $('hisword').textContent = his ? say(15) : ''; $('myword').textContent = say(16);
  $('dial').setAttribute('aria-label', GAUGES.map(([n], i) => i > 3 || his ? `${i > 3 ? 'Your' : 'His'} ${n.toLowerCase()} ${Math.round(v[i] / 10)} percent` : '').filter(Boolean).join(', '));
}
function board() {
  fitness();
  const city = E.f_get(0) === 3, camp = E.f_get(0) >= 2, h = E.f_get(3), m = E.f_get(2); $('words').textContent = say(0); speak(E.f_get(55)); 
  const y = E.f_get(8), me = 3 - E.f_get(6), key = [h, m, me, E.f_get(5), camp, y ? Math.max(1, Math.round(y / 50)) : 0, E.f_get(18)].join();
  if (key === was_) return; was_ = key;
  $('mount').textContent = E.f_get(0) >= 5 && !m ? 'On foot' : E.f_get(0) === 4 ? (m ? say(6, h) : h >= 0 ? say(6, h) + ', at the water' : 'On foot') : city ? '9th Light Horse, town picket' : m ? say(6, h) : camp ? (h >= 0 ? say(6, h) + ' is on the lines at the front' : 'You have no horse') : h >= 0 ? 'On foot' : 'Your horse is down';
  $('hurts').textContent = camp && E.f_get(0) < 5 ? '' : [me ? `You are hit ${me === 1 ? 'once' : 'twice'}` : '', m && E.f_get(5) < 2 ? 'He is hit' : ''].filter(Boolean).join('. ');
  $('yards').textContent = camp ? '' : y > 0 ? `${Math.max(50, Math.round(y / 50) * 50).toLocaleString()} yards` : '';
  $('strike').hidden = !touch || camp; $('jump').hidden = !touch || E.f_get(0) >= 3;
}
const touch = matchMedia('(pointer:coarse)').matches;
const KEY = { KeyW: 1, ArrowUp: 1, KeyS: 2, ArrowDown: 2, KeyA: 4, ArrowLeft: 4, KeyD: 8, ArrowRight: 8, Space: 16, KeyF: 32, ShiftLeft: 64, ShiftRight: 64 };
function hands() {
  const c = $('eyes'), drag = new Map(); let bitten = 0;
  addEventListener('keydown', e => { if (!on) return; if (e.code === 'Escape' && !document.pointerLockElement) return; const k = KEY[e.code]; if (k && !(e.code === 'Space' && e.target.tagName === 'BUTTON')) { keys |= k; e.preventDefault(); } });
  addEventListener('keyup', e => { const k = KEY[e.code]; if (k) keys &= ~k; }); addEventListener('blur', () => { keys = 0; });
  c.addEventListener('pointerdown', e => { ears(); if (e.pointerType === 'mouse') { if (document.pointerLockElement === c) { keys |= 32; setTimeout(() => { keys &= ~32; }, 90); } else { drag.set(e.pointerId, { x: e.clientX, y: e.clientY, look: true }); try { c.requestPointerLock?.()?.catch?.(() => {}); } catch {} } } else { c.setPointerCapture?.(e.pointerId); drag.set(e.pointerId, { x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, look: e.clientX > c.clientWidth * .45 }); } });
  c.addEventListener('pointermove', e => { if (!on) return; if (document.pointerLockElement === c) { E.f_head(Math.round(-e.movementX * 16), Math.round(-e.movementY * 13)); return; } const d = drag.get(e.pointerId); if (!d) return; if (d.look) { E.f_head(Math.round(-(e.clientX - d.x) * 34), Math.round(-(e.clientY - d.y) * 26)); d.x = e.clientX; d.y = e.clientY; } else { const x = e.clientX - d.x0, y = e.clientY - d.y0; keys = keys & ~15 | (y < -18 ? 1 : 0) | (y > 26 ? 2 : 0) | (x < -24 ? 4 : 0) | (x > 24 ? 8 : 0); } });
  const up = e => { const d = drag.get(e.pointerId); if (d && !d.look) keys &= ~15; drag.delete(e.pointerId); }; c.addEventListener('pointerup', up); c.addEventListener('pointercancel', up);
  for (const [id, k] of [['jump', 16], ['strike', 32], ['stretch', 64]]) { $(id).onpointerdown = e => { e.preventDefault(); ears(); keys |= k; }; $(id).onpointerup = $(id).onpointercancel = $(id).onpointerleave = () => { keys &= ~k; }; }
  $('mute').onclick = () => { quiet = !quiet; $('mute').textContent = quiet ? 'Sound on' : 'Sound off'; if (sound) sound.g.gain.value = quiet ? 0 : .74; };
  $('away').onclick = () => { if (E.f_get(0) >= 2 || Date.now() - bitten < 4000) { bitten = 0; $('away').textContent = 'Leave'; leave(); } else { bitten = Date.now(); $('away').textContent = 'Leave the battle?'; setTimeout(() => { $('away').textContent = 'Leave'; }, 4000); } };
}
function leave() { stop(); const f = over; over = null; f?.(ending ? 'done' : 'left'); }
function stop(word) { on = false; keys = 0; document.exitPointerLock?.(); if (sound) for (const k in loops) level(k, 0); if (word) { $('loading').hidden = false; $('loading').textContent = word; } else { $('field').hidden = true; document.body.classList.remove('out'); } }
function finish() {
  ending = true; document.exitPointerLock?.(); const w = E.f_get(99), t = E.f_get(0) >= 3 ? say(14) : E.f_get(17) ? '31 light horsemen were killed at Beersheba and 36 wounded. About 70 horses were killed. The wells were taken.' : w > 0 ? `The brigade’s attack is stronger for it: ${w} parts in 100.` : w < 0 ? `The brigade’s attack is weaker for it: ${-w} parts in 100.` : '';
  $('closing').replaceChildren(el('h2', { textContent: say(4) }), el('p', { textContent: say(5) }), t ? el('p', { textContent: t }) : '', el('button', { type: 'button', className: 'main', textContent: 'Go on', onclick: leave })); $('closing').hidden = false; $('closing').querySelector('button').focus();
}
function loop(now) {
  if (!on) return; const dt = Math.min(now - last, 120); last = now; left += dt; let n = 0; while (left >= 20 && n++ < 6) { E.f_tick(keys); left -= 20; } if (n > 5) left = 0;
  hear(); hoofs(); picture(); if (!on) return; board();
  // On a slow machine, fewer pixels.
  slow = slow * .95 + dt * .05; if (++frames > 50 && slow > 30 && size > .5) { size *= .85; frames = 0; slow = 20; }
  if (E.f_get(0) === 2 && E.f_get(1) === 2 && E.f_get(11) > 2600) { leave(); return; }
  if (E.f_get(0) !== 2 && E.f_get(1) === 2 && E.f_get(11) > (E.f_get(0) >= 3 ? 300 : 2600) && $('closing').hidden) finish();
  requestAnimationFrame(loop);
}
let handed = false;
// set: starts the ride or the visit, in Capstan. files: the models it needs.
async function go(e, talk, set, files, done, later) {
  E = e; say = (w, a = 0) => talk(w, a); over = done; ending = false; was_ = fits = card_ = ''; $('field').hidden = false; document.body.classList.add('out'); $('closing').hidden = true; $('loading').hidden = false; $('loading').textContent = 'Saddling up…'; ears();
  try { if (!ready_()) { stop('This browser cannot draw the field. The maps and the war game still work.'); return; } let got = 0; for (const f of files) { const b = got; await fetched(f, n => { got = b + n; $('loading').textContent = `Saddling up… ${(got / 1e6).toFixed(1)} MB`; }); } }
  catch (x) { console.error(x); stop('The field could not be loaded. Try again in a moment.'); $('away').onclick = () => stop(); return; }
  if ($('field').hidden) return; if (!handed) { hands(); handed = true; }
  size = Math.min(devicePixelRatio || 1, touch ? 1.25 : 1.5); set(); laid = -1; $('loading').hidden = true; $('help').hidden = false; setTimeout(() => { $('help').hidden = true; }, 12000); $('help').textContent = touch ? 'Left thumb rides or walks. Right thumb looks about.' : E.f_get(0) >= 5 ? 'W, A, S and D to move, mouse to look. There is nothing to press: keep still and look at a man to fire, and go with the sergeant when he calls.' : E.f_get(0) === 4 && E.f_get(2) ? 'W to ride on, S to pull up, A and D to turn, mouse to look. There is nothing to press: go where you like, and stop where you want something.' : E.f_get(0) >= 2 ? 'W, A, S and D to walk, mouse to look, Shift to hurry. There is nothing to press: walk up to anybody, and stop where you want something.' : 'W and S for pace, A and D to turn, mouse to look, Space to jump, click or F to strike, Shift to stretch out.';
  $('jump').hidden = $('strike').hidden = $('stretch').hidden = !touch; // The finest faces come once the ride has begun; a phone does without them.
  (async () => { if (later) await fetched(later, () => {}); if (!touch) await fetched('faces.json', () => {}); })().catch(() => {}); $('eyes').focus(); on = true; last = performance.now(); left = 0; frames = 0; slow = 16; requestAnimationFrame(loop);
}
return { go, picture: () => picture(), step: (k, n) => { for (let i = 0; i < n; i++) { E.f_tick(k); hear(); hoofs(); } }, ears: () => sound && clips ? sound : null, pause: () => { on = false; }, resume: () => { on = true; last = performance.now(); requestAnimationFrame(loop); }, look: () => { board(); picture(); }, voice: () => speak(E.f_get(55)), rules: () => E };
})();
