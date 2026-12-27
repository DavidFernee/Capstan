// Light for any page drawn with WebGL 2: a sky of real air and cloud, the light that comes off it, the grain of ground, rock, iron and
// cloth, and the finish a camera gives. Nothing here knows of a game. Each part stands alone and asks only for a WebGL 2 context:
//
//   const card = Light.card(gl);                 what this graphics card can do
//   const sky = Light.sky(gl, card, size);       sky.paint({...}) works the sky out once; sky.map, sky.soft and Light.SKY use it in any shader
//   const grain = Light.grain(gl, card, size);   grain.look, grain.feel: tiling pictures of eight stuffs, and Light.GRAIN to read them
//   const cards = Light.leaves(gl, card);        pictures of leaves and grass for flat cards, and Light.LEAVES to read them
//   const film = Light.finish(gl, card);         film.open(w, h) before drawing, film.close([...]) after: hollows darkened, glow, film
//
// The sky and the finish were first written for the ship simulator (research/keel-k7/shaders) and are fitted here to small worlds.
const Light = (() => {
'use strict';
const TOP = `#version 300 es
precision highp float; precision highp int; precision highp sampler3D; precision highp sampler2DArray;
`;
const FULL = TOP + `out vec2 at; void main(){ at=vec2((gl_VertexID<<1)&2,gl_VertexID&2); gl_Position=vec4(at*2.-1.,0.,1.); }`;
// Noise that meets itself at the edges: per is how many cells go round. The hash is Jarzynski and Olano's pcg3d.
const NOISE = `
vec3 dice(ivec3 p,int per){ p=((p%per)+per)%per; uvec3 v=uvec3(p)*1664525u+1013904223u; v.x+=v.y*v.z; v.y+=v.z*v.x; v.z+=v.x*v.y; v^=v>>16u; v.x+=v.y*v.z; v.y+=v.z*v.x; v.z+=v.x*v.y; return vec3(v>>8u)/16777215.; }
float wave(vec3 x,int per){ x*=float(per); ivec3 i=ivec3(floor(x)); vec3 f=x-vec3(i),u=f*f*f*(f*(f*6.-15.)+10.); float o=0.; for(int k=0;k<8;k++){ ivec3 c=ivec3(k&1,k>>1&1,k>>2); vec3 g=dice(i+c,per)*2.-1.,w=mix(1.-u,u,vec3(c)); o+=dot(g,f-vec3(c))*w.x*w.y*w.z; } return o; }
float waves(vec3 x,int per,int n){ float s=0.,a=.5; for(int i=0;i<n;i++){ s+=a*wave(x,per); per*=2; a*=.5; x.z+=.37; } return s; }
float blobs(vec3 x,int per){ x*=float(per); ivec3 i=ivec3(floor(x)); vec3 f=x-vec3(i); float m=9.; for(int c=-1;c<=1;c++) for(int b=-1;b<=1;b++) for(int a=-1;a<=1;a++){ ivec3 g=ivec3(a,b,c); vec3 d=vec3(g)+dice(i+g,per)-f; m=min(m,dot(d,d)); } return sqrt(m); }`;

function card(gl) {
  const whole = gl.getExtension('EXT_color_buffer_float'), half = whole || gl.getExtension('EXT_color_buffer_half_float'), fine = gl.getExtension('EXT_texture_filter_anisotropic');
  const wide = half ? [gl.RGBA16F, gl.RGBA, gl.HALF_FLOAT] : [gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE], bare = whole ? [gl.R11F_G11F_B10F, gl.RGB, gl.HALF_FLOAT] : wide, samples = [...(gl.getInternalformatParameter(gl.RENDERBUFFER, bare[0], gl.SAMPLES) || [0])];
  return { wide, bare, bright: !!half, samples: Math.max(0, ...samples.filter(n => n <= 4)), fine, most: fine ? Math.min(8, gl.getParameter(fine.MAX_TEXTURE_MAX_ANISOTROPY_EXT)) : 1 };
}
function program(gl, frag, vert = FULL) {
  const p = gl.createProgram(); for (const [t, s] of [[gl.VERTEX_SHADER, vert], [gl.FRAGMENT_SHADER, frag]]) { const h = gl.createShader(t); gl.shaderSource(h, s); gl.compileShader(h); if (!gl.getShaderParameter(h, gl.COMPILE_STATUS) && !gl.isContextLost()) throw Error(gl.getShaderInfoLog(h)); gl.attachShader(p, h); }
  gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS) && !gl.isContextLost()) throw Error(gl.getProgramInfoLog(p)); const u = {}; for (let i = 0; i < gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i++) { const n = gl.getActiveUniform(p, i).name.replace('[0]', ''); u[n] = gl.getUniformLocation(p, n); }
  return { p, u, set(o) { for (const n in o) { const v = o[n]; if (u[n] === undefined) continue; if (typeof v === 'number') gl.uniform1f(u[n], v); else gl['uniform' + v.length + 'f'](u[n], ...v); } }, see(n, unit, kind, t) { if (u[n] === undefined) return; gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(kind, t); gl.uniform1i(u[n], unit); } };
}
const picture = (gl, w, h, [inside, fmt, type], mips, wrap) => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texStorage2D(gl.TEXTURE_2D, mips ? Math.floor(Math.log2(Math.max(w, h))) + 1 : 1, inside, w, h); for (const [a, b] of [[gl.TEXTURE_MIN_FILTER, mips ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, wrap || gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, a, b); return t; };
const onto = (gl, t) => { const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); return f; };
const plain = gl => { for (const k of [gl.DEPTH_TEST, gl.BLEND, gl.SCISSOR_TEST, gl.CULL_FACE, gl.SAMPLE_ALPHA_TO_COVERAGE]) gl.disable(k); gl.bindVertexArray(null); };

// ---- the sky ----
// The map holds the upper half of the sky, round by height, closest together near the horizon where most is seen.
const SKYMAP = `
vec2 sky_at(vec3 d){ return vec2(atan(d.z,d.x)*.15915494+.5,sqrt(clamp(asin(clamp(d.y,0.,1.))*.63661977,0.,1.))); }
vec3 sky_way(vec2 u){ float a=(u.x-.5)*6.2831853,e=u.y*u.y*1.5707963; return vec3(cos(a)*cos(e),sin(e),sin(a)*cos(e)); }`;
// What a shader needs in order to be lit by the sky: bolt is lightning, 0 to 1 and over.
const SKY = `
uniform sampler2D skymap,skysoft; uniform float bolt;` + SKYMAP + `
const vec3 BOLT=vec3(.62,.74,1.);
vec3 sky_seen(vec3 d,float blur){ vec4 s=textureLod(skymap,sky_at(d),blur); return s.rgb*(1.+bolt*1.5)+BOLT*bolt*.28*(1.-s.a*.7); }
vec3 sky_light(vec3 n){ return textureLod(skysoft,vec2(atan(n.z,n.x)*.15915494+.5,n.y*.5+.5),0.).rgb*(1.+bolt*1.5)+BOLT*bolt*.22*(.6+.4*n.y); }`;
// Light scattered once by air, and cloud between 900 and 2,400 metres walked through a step at a time. Alpha is how much gets through the cloud.
const BAKE = TOP + SKYMAP + `
in vec2 at; out vec4 o; uniform sampler3D puffs; uniform vec3 sun,sunlight,lift; uniform float cover,storm,dust,under,gap,strength,drift;
const float PI=3.14159265,RG=6360e3,RT=6420e3; const vec3 BR=vec3(5.8e-6,13.5e-6,33.1e-6),BO=vec3(.65e-6,1.881e-6,.085e-6);
float r2(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
vec2 meet(vec3 p,vec3 d,float r){ float b=dot(p,d),h=b*b-dot(p,p)+r*r; if(h<0.) return vec2(-1.); h=sqrt(h); return vec2(-b-h,-b+h); }
vec3 thickness(vec3 p){ float h=max(length(p)-RG,0.); return vec3(exp(-h/8000.),exp(-h/1200.),max(0.,1.-abs(h-25000.)/15000.)); }
float mist(){ return mix(3e-6,3.2e-5,dust*dust); }
vec3 through(vec3 q){ return exp(-(BR*q.x+mist()*1.1*q.y+BO*q.z)); }
vec3 to_sun(vec3 p,vec3 l){ float t=meet(p,l,RT).y/8.; vec3 q=vec3(0.); for(int i=0;i<8;i++) q+=thickness(p+l*(float(i)+.5)*t)*t; return q; }
float lobe(float c,float g){ return (1.-g*g)/(4.*PI*pow(1.+g*g-2.*g*c,1.5)); }
vec3 air(vec3 d,vec3 l){ vec3 p=vec3(0.,RG+30.,0.); float t=meet(p,d,RT).y,c=dot(d,l),m=mist(),pr=3./(16.*PI)*(1.+c*c),pm=.75*lobe(c,.76)+.25*lobe(c,-.1); vec3 q=vec3(0.),s=vec3(0.); float last=0.;
 for(int i=0;i<24;i++){ float f=(float(i)+1.)/24.,x=t*f*f,dt=x-last; vec3 r=p+d*(last+.5*dt); last=x; vec3 e=thickness(r); q+=e*dt; vec3 a=through(q+to_sun(r,l)); s+=a*dt*(e.x*BR*pr+e.y*m*pm)+through(q)*dt*(e.x*BR+e.y*m)*.022*(.25+.75*smoothstep(-.05,.4,l.y)); } return 22.*s*strength; }
// How much cloud at a place. Out towards the sun the deck can break, and let the light in under it.
float shape(vec3 p,bool close){ float h=(p.y-900.)/1500.; if(h<0.||h>1.) return 0.; p.xz+=drift; vec3 w=p/vec3(7600.,5200.,7600.); float base=texture(puffs,w+vec3(.13,0.,.37)).r,wide=texture(puffs,w*.27+vec3(.61,.2,.11)).r;
 float prof=smoothstep(0.,.12,h)*(1.-smoothstep(mix(.35,.62,storm),1.,h)),far_=dot(p.xz-drift,normalize(sun.xz)),open_=gap*smoothstep(4500.,13000.,far_); float d=(base*.62+wide*.55)*prof-mix(.72,.18,cover)-open_*.42; if(d<=0.) return 0.;
 if(close) d-=(texture(puffs,p/1150.).g*.5+texture(puffs,p/390.).g*.3+texture(puffs,p/137.).g*.2)*.26*(1.-.45*h); return clamp(d*6.5,0.,1.); }
void main(){ vec3 d=sky_way(at),l=normalize(sun),clear_=air(d,l),zen=air(vec3(0.,1.,0.),l),hor=air(normalize(vec3(l.x,.12,l.z)),l); float c=dot(d,l),T=1.,mean=0.,mw=0.; vec3 S=vec3(0.),L=sunlight;
 // A low sun lights the deck from beneath: under tips the way the light is followed until it leaves through the bottom.
 vec3 lu=normalize(l-vec3(0.,under,0.)); float y=max(d.y,.012),t0=sqrt(RG*RG*y*y+2.*RG*900.)-RG*y,t1=sqrt(RG*RG*y*y+2.*RG*2400.)-RG*y,ph=mix(lobe(c,.62),lobe(c,-.2),.35)+.35*min(lobe(c,.86),3.)*.16,sigma=mix(.0042,.0085,storm),j=r2(gl_FragCoord.xy); const int N=88; float dt=(t1-t0)/float(N);
 for(int i=0;i<N;i++){ float f=(float(i)+j)/float(N),t=mix(t0,t1,f); vec3 p=d*t; p.y=mix(900.,2400.,f); float q=shape(p,true); if(q<.001) continue; float od=0.,s=70.; vec3 r=p; for(int k=0;k<5;k++){ r+=lu*s; od+=shape(r,k<2)*s; s*=1.75; } float h=(p.y-900.)/1500.,beer=exp(-od*sigma)+.42*exp(-od*sigma*.22)+.16*exp(-od*sigma*.05);
  vec3 grey=vec3(dot(zen,vec3(.33)))*1.5,amb=mix(mix(grey,hor*.4,.35),mix(zen,grey,.6)*1.5,h)*mix(1.45,.55,storm)*(.45+.55*h)+lift; vec3 lit=L*beer*ph*2.6*(1.-.55*exp(-q*3.5))+amb; float a=exp(-q*sigma*dt*.9); S+=T*(1.-a)*lit; mean+=T*(1.-a)*t; mw+=T*(1.-a); T*=a; if(T<.01) break; }
 float low=smoothstep(.004,.034,d.y); S*=low; T=mix(1.,T,low); float dist=mw>0.?mean/mw:0.,haze_=1.-exp(-dist*mix(1.1e-5,4.4e-5,dust)); S=mix(S,clear_*(1.-T),haze_);
 // Torn rags of low cloud drag beneath a storm, darker than the deck.
 if(storm>0.){ vec2 u=d.xz/(y+.05); float a=texture(puffs,vec3(u*.055+.2,.31)).r*.6+texture(puffs,vec3(u*.021+.6,.71)).r*.75+(texture(puffs,vec3(u*.19,.5)).g-.5)*.22,k=smoothstep(.60,.86,a)*storm*smoothstep(.02,.12,d.y)*.72; vec3 rag=(vec3(dot(zen,vec3(.33)))*.55+lift)*vec3(.80,.95,1.12)+L*.035*(1.+c)*.5; S=mix(S,rag,k); T*=1.-k; } o=vec4(min(clear_*T+S,vec3(60.)),mix(T,1.,haze_*.5)); }`;
// The light a surface gets from the whole sky, one dot for each way it may face; from below comes light off the ground.
const SOFT = TOP + SKYMAP + `
in vec2 at; out vec4 o; uniform sampler2D skymap; uniform vec3 sun,sunlight,ground; uniform float level;
void main(){ float a=(at.x-.5)*6.2831853,y=at.y*2.-1.,r=sqrt(max(1.-y*y,0.)); vec3 n=vec3(cos(a)*r,y,sin(a)*r),s=vec3(0.),all=vec3(0.); float w=0.,w2=0.;
 for(int j=0;j<12;j++) for(int i=0;i<24;i++){ vec2 u=vec2((float(i)+.5)/24.,(float(j)+.5)/12.); vec3 d=sky_way(vec2(u.x,sqrt(asin(u.y)*.63661977))); vec3 c=textureLod(skymap,sky_at(d),level).rgb; all+=c*d.y; w2+=d.y; float k=max(dot(n,d),0.); s+=c*k; w+=k; vec3 e=vec3(d.x,-d.y,d.z); w+=max(dot(n,e),0.); }
 vec3 off=ground*(all/w2+sunlight*max(normalize(sun).y,0.)*.8); for(int j=0;j<12;j++) for(int i=0;i<24;i++){ vec3 d=sky_way(vec2((float(i)+.5)/24.,sqrt(asin((float(j)+.5)/12.)*.63661977))); d.y=-d.y; s+=off*max(dot(n,d),0.); } o=vec4(s/max(w,1e-3),1.); }`;
const PUFFS = TOP + NOISE + `in vec2 at; out vec4 o; uniform float slice; float turned(vec3 p,int per){ return 1.-min(blobs(p,per),1.); }
void main(){ vec3 p=vec3(at,slice); float w=turned(p,4)*.625+turned(p,8)*.25+turned(p,16)*.125,n=waves(p,4,4)*1.25+.5; o=vec4(clamp((n-(w-1.)*.75)/(1.75-w)*.62+w*.38-.08,0.,1.),turned(p,5)*.625+turned(p,10)*.25+turned(p,20)*.125,0.,1.); }`;
function sky(gl, card, size = 1024) {
  const N = 64, puffs = gl.createTexture(), f = gl.createFramebuffer(), make = program(gl, PUFFS), bake = program(gl, BAKE), soften = program(gl, SOFT); plain(gl); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_3D, puffs); gl.texStorage3D(gl.TEXTURE_3D, 7, gl.RGBA8, N, N, N); gl.texParameteri(gl.TEXTURE_3D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.viewport(0, 0, N, N); gl.useProgram(make.p);
  for (let k = 0; k < N; k++) { gl.framebufferTextureLayer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, puffs, 0, k); make.set({ slice: (k + .5) / N }); gl.drawArrays(gl.TRIANGLES, 0, 3); }
  gl.bindTexture(gl.TEXTURE_2D, null); const high = size / 2, map = picture(gl, size, high, card.wide, true, gl.REPEAT), soft = picture(gl, 32, 16, card.wide, false, gl.REPEAT), fm = onto(gl, map), fs = onto(gl, soft); gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  return { map, soft, paint(s) {
    const q = Object.assign({ sun: [0, 1, 0], sunlight: [2.9, 2.6, 2.2], cover: .4, storm: 0, dust: .4, under: 0, gap: 0, strength: 1, drift: 0, lift: [0, 0, 0], ground: [.20, .10, .06] }, s); plain(gl); gl.useProgram(bake.p); bake.set(q); bake.see('puffs', 0, gl.TEXTURE_3D, puffs); gl.bindFramebuffer(gl.FRAMEBUFFER, fm); gl.viewport(0, 0, size, high); gl.enable(gl.SCISSOR_TEST);
    // In strips, so that a slow card is never held long enough for the browser to give up on it.
    for (let y = 0; y < high; y += 32) { gl.scissor(0, y, size, 32); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.flush(); } gl.disable(gl.SCISSOR_TEST); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_3D, null); gl.bindTexture(gl.TEXTURE_2D, map); gl.generateMipmap(gl.TEXTURE_2D);
    gl.useProgram(soften.p); soften.set(Object.assign({ level: Math.log2(size / 32) }, q)); soften.see('skymap', 0, gl.TEXTURE_2D, map); gl.bindFramebuffer(gl.FRAMEBUFFER, fs); gl.viewport(0, 0, 32, 16); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.bindFramebuffer(gl.FRAMEBUFFER, null); } };
}

// ---- grain: what stuffs look like from close to ----
// look: colour, half being the stuff's own colour unchanged, and how high each dot stands. feel: which way it leans, how rough, how deep in a hollow.
const STUFFS = ['dirt', 'mud', 'litter', 'rock', 'concrete', 'iron', 'cloth', 'wood'];
const GRAIN = `
uniform sampler2DArray look,feel;
struct Grain{ vec3 tint; float high; vec2 lean; float rough,hollow; };
Grain grain(vec2 u,float k){ vec4 a=texture(look,vec3(u,k)),b=texture(feel,vec3(u,k)); return Grain(a.rgb*2.,a.a,(b.xy*2.-1.),b.z,b.w); }
Grain grain_by(vec2 u,vec2 x,vec2 y,float k){ vec4 a=textureGrad(look,vec3(u,k),x,y),b=textureGrad(feel,vec3(u,k),x,y); return Grain(a.rgb*2.,a.a,(b.xy*2.-1.),b.z,b.w); }
// Laid on a solid from the side it faces most: q the place on it, m the way it faces, both its own; size, metres to a tile. The lean comes back turned to suit n, the way it faces in the world, p being the place there.
Grain wrapped(vec3 q,vec3 m,float size,float k,vec3 p,inout vec3 n,float deep){ vec3 a=abs(m); vec3 qx=dFdx(q)/size,qy=dFdy(q)/size; q/=size; vec2 u=q.zy,x=qx.zy,y=qy.zy; if(a.y>a.x&&a.y>a.z){ u=q.xz; x=qx.xz; y=qy.xz; } else if(a.z>a.x){ u=q.xy; x=qx.xy; y=qy.xy; }
 Grain g=grain_by(u,x,y,k); vec3 px=dFdx(p),py=dFdy(p),c1=cross(py,n),c2=cross(n,px),t=c1*x.x+c2*y.x,b=c1*x.y+c2*y.y; float l=max(dot(t,t),dot(b,b)); if(l>0.) n=normalize(n+(t*g.lean.x+b*g.lean.y)*deep/sqrt(l)); return g; }
Grain blend(Grain a,Grain b,float k){ return Grain(mix(a.tint,b.tint,k),mix(a.high,b.high,k),mix(a.lean,b.lean,k),mix(a.rough,b.rough,k),mix(a.hollow,b.hollow,k)); }
// The one that stands higher shows through first, so that sand fills between stones and grass comes up out of dirt.
Grain over(Grain a,Grain b,float k){ float t=clamp((k*2.-1.+b.high-a.high)*3.+.5,0.,1.); return blend(a,b,mix(t,k,step(k,.001)+step(.999,k))); }`;
const LOOK = TOP + NOISE + `
in vec2 at; out vec4 o; uniform float kind;
float down(float hi,float lo,float x){ return 1.-smoothstep(lo,hi,x); } float ws(vec2 u,int per,int n,float z){ return waves(vec3(u,z),per,n); }
// Stones thrown about: how high, and which one.
float stones(vec2 u,int per,float share,float z,out vec3 id){ vec2 x=u*float(per); ivec2 i=ivec2(floor(x)); vec2 f=x-vec2(i); float h=0.; id=vec3(.5); for(int b=-1;b<=1;b++) for(int a=-1;a<=1;a++){ ivec2 g=ivec2(a,b); vec3 r=dice(ivec3(i+g,int(z)),per),s=dice(ivec3(i+g,int(z)+7),per); if(s.x>share) continue; vec2 d=vec2(g)+r.xy-f; float t=s.y*6.28; d=mat2(cos(t),sin(t),-sin(t),cos(t))*d*vec2(1.,1.+r.z*.7); float size=.16+.34*s.z*s.z,q=pow(pow(abs(d.x),2.6)+pow(abs(d.y),2.6),1./2.6)/size,e=q<1.?sqrt(1.-q*q)*size*2.2:0.; if(e>h){ h=e; id=vec3(r.z,s.y,s.z); } } return h; }
// Straws lying across one another.
float straws(vec2 u,int per,float thin,float z,out float id){ vec2 x=u*float(per); ivec2 i=ivec2(floor(x)); vec2 f=x-vec2(i); float h=0.; id=.5; for(int b=-2;b<=2;b++) for(int a=-2;a<=2;a++){ ivec2 g=ivec2(a,b); vec3 r=dice(ivec3(i+g,int(z)),per),s=dice(ivec3(i+g,int(z)+3),per); vec2 d=f-vec2(g)-r.xy; float t=r.z*6.28; vec2 w=vec2(cos(t),sin(t)); float l=dot(d,w),c=dot(d,vec2(-w.y,w.x))+l*l*(s.x-.5)*.35,k=1.-abs(l)/(.7+1.1*s.y),e=k>0.?(1.-abs(c)/(thin*(.35+.65*k))):-1.; if(e>0.){ e=sqrt(e)*(.35+.65*s.z); if(e>h){ h=e; id=s.y; } } } return h; }
float crack(vec2 u,int per,float z){ vec2 x=u*float(per); ivec2 i=ivec2(floor(x)); vec2 f=x-vec2(i); float m=9.,n=9.; for(int b=-1;b<=1;b++) for(int a=-1;a<=1;a++){ ivec2 g=ivec2(a,b); float d=length(vec2(g)+dice(ivec3(i+g,int(z)),per).xy-f); if(d<m){ n=m; m=d; } else if(d<n) n=d; } return n-m; }
void main(){ vec2 u=at; vec3 c=vec3(1.); float h=.5; int k=int(kind+.5); vec3 a,b; float i,j; vec2 bent=u+vec2(ws(u,4,4,.3),ws(u,4,4,.7))*.06;
 if(k==0){ float big=ws(u,3,5,.1),fine=ws(u,48,3,.4),s1=stones(u,9,.30,2.,a),s2=stones(u,30,.50,5.,b),s3=stones(u,80,.75,9.,b); h=.30+big*.42+fine*.10; c=vec3(1.)+big*vec3(.30,.36,.40)+fine*vec3(.55,.6,.6); c*=mix(.80,1.,smoothstep(-.3,.3,big)); if(s3*.07>.02){ h+=s3*.07; c=mix(c,vec3(1.12,1.22,1.30)*(.62+.8*b.x),.55); } if(s2*.16>.05){ h=max(h,.27+big*.42+s2*.17); c=mix(vec3(.80,.86,.92),vec3(1.35,1.55,1.72),b.x)*(.8+.3*b.y+fine*.3); } if(s1>.12){ h=max(h,.20+big*.4+s1*.34); c=mix(vec3(.62,.70,.78),vec3(1.25,1.60,1.85),a.x*a.x)*(.85+.25*a.y+fine*.5+ws(u,20,3,.9)*.5); } }
 if(k==1){ float big=ws(u,3,4,.2),cr=crack(bent,6,3.),soft=smoothstep(.0,.16,cr); h=.42+big*.5+ws(u,16,4,.3)*.20-(1.-soft)*.16*smoothstep(-.1,.2,big); c=vec3(1.)+big*.45+ws(u,40,3,.5)*.35; c*=mix(.72,1.,soft); }
 if(k==2){ float g=0.; c=vec3(.42,.40,.36)*(1.+ws(u,24,3,.2)); h=.12+ws(u,6,3,.1)*.2; for(int q=0;q<4;q++){ float s=straws(u,13+q*4,.055,float(q*5+1),i); if(s>.08){ float t=.16+float(q)*.15+s*.26; if(t>h){ h=t; vec3 dry=mix(vec3(1.05,1.0,.70),vec3(1.85,1.66,1.16),fract(i*7.3)),live=mix(vec3(.62,.95,.42),vec3(.95,1.30,.58),fract(i*3.1)); c=mix(live,dry,step(.50,fract(i*13.7)))*(.55+.5*s)*(.55+.16*float(q)); } } } }
 if(k==3){ float big=ws(bent,3,5,.5),bed=ws(bent,4,3,.2),lay=wave(vec3(bent.y,0.,.3),14); float cr=min(crack(bent,3,4.),crack(bent+.5,7,8.)*1.6); h=.5+big*.55+bed*.25+lay*.16+ws(u,40,3,.8)*.10-.30*(1.-smoothstep(0.,.05,cr)); c=(vec3(1.)+big*vec3(.45,.5,.55)+lay*vec3(.45,.36,.30)+ws(u,60,3,.3)*.4)*mix(.45,1.,smoothstep(0.,.07,cr)); c=mix(c,vec3(.42,.46,.50),smoothstep(.10,.34,ws(u,5,4,.9))*.55); }
 if(k==4){ float big=ws(u,2,5,.6),st=ws(u,5,4,.2),pore=stones(u,70,.35,3.,a),cr=crack(bent,2,6.); float line=down(.008,0.,cr)*smoothstep(.10,.34,ws(u,2,3,.77))*.55; h=.62+big*.10+ws(u,90,2,.1)*.12-(pore>.1?.18:0.)-line*.35; c=vec3(1.)+big*.42+st*.25+ws(u,120,2,.3)*.35; c*=1.-line*.45; if(pore>.1) c*=.72; }
 if(k==5){ float rib=cos(u.x*6.2831853*10.),rust=ws(u,6,5,.4)+.5*ws(vec2(u.x,.3),22,2,.8); h=.5+rib*.40; float r=smoothstep(.10,.42,rust); c=mix(vec3(1.)+ws(u,3,4,.1)*.35+ws(u,80,2,.6)*.10,vec3(1.05,.52,.27)*(.8+ws(u,40,3,.2)),r*.85); float row=abs(fract(u.y*2.)-.5); vec2 nail=vec2((fract(u.x*5.)-.5)*.2,(fract(u.y*2.+.5)-.5)*.5); float n=length(nail); if(n<.012){ h+=.2; c=vec3(.7); } c*=1.-.30*down(.03,0.,abs(nail.x))*smoothstep(0.,-.02,nail.y)*smoothstep(-.25,-.05,nail.y); c*=.90+.10*rib; }
 if(k==6){ vec2 t=u*96.; float x=sin(t.x*6.2831853),y=sin(t.y*6.2831853),on=step(.5,fract((floor(t.x)+floor(t.y))*.5)); float th=mix(abs(x),abs(y),on),fold=ws(bent,4,4,.3); h=.40+th*.10+fold*.9; c=vec3(.86+.24*th)+fold*.35+ws(u,24,3,.5)*.28; }
 if(k==7){ float g=waves(vec3(u.x,.2,.1),24,3)+wave(vec3(bent,.6),8)*.4+ws(bent,32,2,.3)*.3,cr=smoothstep(.02,.20,abs(wave(vec3(bent.x,.1,.9),18))); h=.5+g*.5-(1.-cr)*.25; c=vec3(1.)+g*vec3(.55,.5,.45); c*=mix(.55,1.,cr); }
 o=vec4(clamp(c*.5,0.,1.),clamp(h,0.,1.)); }`;
const FEEL = TOP + `
in vec2 at; out vec4 o; uniform sampler2DArray look; uniform float kind,steep; float hi(ivec2 p,int l){ int n=textureSize(look,l).x; return texelFetch(look,ivec3(((p%n)+n)%n,int(kind+.5)),l).a; }
void main(){ int n=textureSize(look,0).x; ivec2 p=ivec2(gl_FragCoord.xy); float h=hi(p,0),dx=hi(p+ivec2(1,0),0)-hi(p-ivec2(1,0),0),dy=hi(p+ivec2(0,1),0)-hi(p-ivec2(0,1),0); vec2 g=-vec2(dx,dy)*float(n)*.5*steep; g/=sqrt(1.+dot(g,g)); float around=0.; for(int l=2;l<6;l++) around+=textureLod(look,vec3(at,kind),float(l)).a-h; int k=int(kind+.5); float rough=k==5?mix(.42,.9,1.-smoothstep(.45,.75,textureLod(look,vec3(at,kind),0.).b)):k==4?.86:k==6?.95:.93; o=vec4(g*.5+.5,rough-clamp(h-.6,0.,.3)*.3,clamp(1.-around*.55,.25,1.)); }`;
function grain(gl, card, size = 1024) {
  const n = STUFFS.length, make = program(gl, LOOK), lean = program(gl, FEEL), f = gl.createFramebuffer(), sheet = () => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D_ARRAY, t); gl.texStorage3D(gl.TEXTURE_2D_ARRAY, Math.log2(size) + 1, gl.RGBA8, size, size, n); gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); if (card.fine) gl.texParameterf(gl.TEXTURE_2D_ARRAY, card.fine.TEXTURE_MAX_ANISOTROPY_EXT, card.most); return t; };
  plain(gl); gl.activeTexture(gl.TEXTURE0); const look = sheet(), feel = sheet(), over = (p, t, each) => { gl.useProgram(p.p); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.viewport(0, 0, size, size); gl.enable(gl.SCISSOR_TEST); for (let k = 0; k < n; k++) { gl.framebufferTextureLayer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, t, 0, k); each(k); for (let y = 0; y < size; y += 256) { gl.scissor(0, y, size, 256); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.flush(); } } gl.disable(gl.SCISSOR_TEST); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.bindTexture(gl.TEXTURE_2D_ARRAY, t); gl.generateMipmap(gl.TEXTURE_2D_ARRAY); };
  // How steep each is: the height of its tallest part over how wide one tile is.
  const STEEP = [.085, .07, .05, .16, .012, .035, .022, .05]; gl.bindTexture(gl.TEXTURE_2D_ARRAY, null); over(make, look, k => make.set({ kind: k })); over(lean, feel, k => { lean.see('look', 0, gl.TEXTURE_2D_ARRAY, look); lean.set({ kind: k, steep: STEEP[k] }); });
  gl.deleteFramebuffer(f); gl.bindTexture(gl.TEXTURE_2D_ARRAY, null); return { look, feel, kinds: STUFFS };
}

// ---- leaves: four flat cards to hang on boughs or stand in the ground ----
// 0 a gum's long hanging leaves, 1 a boab's hands of leaflets, 2 a small-leaved bush, 3 a clump of grass. Red is light and shade within the card, green how dry, alpha whether there is leaf there.
const LEAVES = `
uniform sampler2DArray leaves;
// How much of the dot the leaf covers, crisp from near by and not thinning to nothing far off.
float leaf(vec2 u,float k,out vec2 tone){ vec4 a=texture(leaves,vec3(u,k)); tone=a.rg; vec2 z=fwidth(u)*float(textureSize(leaves,0).x); float l=max(log2(max(z.x,z.y)),0.),c=a.a*(1.+l*.28); return clamp((c-.5)/max(fwidth(c),1e-3)+.5,0.,1.); }`;
const CARDS = TOP + NOISE + `
in vec2 at; out vec4 o; uniform float kind; vec4 best=vec4(.45,.4,0.,0.); vec3 die(int i,int j){ return dice(ivec3(i,j,int(kind+.5)*31+5),997); }
// One leaf from a, heading w, so long and so wide, bent like a sickle.
void blade(vec2 a,vec2 w,float len,float wide,float bend,float tone,float dry,float fat){ vec2 d=at-a; float x=dot(d,w)/len,y=dot(d,vec2(-w.y,w.x))/len-bend*x*x; if(x<-.02||x>1.02) return; float q=clamp(x,0.,1.),h=wide/len*pow(sin(3.14159*pow(q,fat)),.8),e=h-abs(y),soft=1.6/512./len; float c=smoothstep(-soft,soft,e); if(c<=0.||h<=0.) return; float rib=.65+.35*smoothstep(0.,h*.14,abs(y)),t=tone*(.78+.34*y/h)*rib*(.8+.3*q); best=mix(best,vec4(t,dry,0.,1.),c); best.a=max(best.a,c); }
void main(){ int k=int(kind+.5);
 if(k==0){ blade(vec2(.5,.0),vec2(0.,1.),.95,.008,.08,.35,1.,.5); for(int i=0;i<30;i++){ vec3 a=die(i,1),b=die(i,2); float f=float(i)/30.,side=i%2==0?1.:-1.; vec2 w=normalize(vec2(side*(.35+.9*a.x),.65-1.1*a.y)); blade(vec2(.5+.08*f*f,.06+f*.86),w,.24+.20*a.z,.017+.010*b.x,side*(.25*b.y),.40+.55*b.z,b.x*b.x,.8); } }
 if(k==1){ blade(vec2(.5,.0),vec2(0.,1.),.9,.012,.05,.35,1.,.5); for(int i=0;i<9;i++){ vec3 a=die(i,3); float f=float(i)/9.,side=i%2==0?1.:-1.; vec2 c=vec2(.5+side*(.12+.20*a.x),.14+f*.72); float turn=atan(c.x-.5,c.y-.2)*1.; for(int j=0;j<6;j++){ vec3 b=die(i*7+j,4); float t=turn+(float(j)-2.5)*.62; blade(c,vec2(sin(t),cos(t)),.13+.05*b.x,.027,0.,.45+.5*b.y,b.z*b.z*.6,1.15); } } }
 if(k==2){ for(int i=0;i<170;i++){ vec3 a=die(i,5),b=die(i,6); float t=a.x*6.2832,d=sqrt(a.y)*.40; vec2 c=vec2(.5)+vec2(cos(t),sin(t))*d; t+=(b.x-.5)*2.; blade(c,vec2(cos(t),sin(t)),.10+.05*b.y,.017,0.,.35+.6*b.z,a.z*a.z,1.); } }
 if(k==3){ for(int i=0;i<46;i++){ vec3 a=die(i,7),b=die(i,8); float x=a.x-.5,tall=(.42+.55*a.y)*(1.-.5*x*x*4.),lean=x*.5+(b.x-.5)*.35; vec2 w=normalize(vec2(lean,1.)); float dry=step(.62,b.z)*.8+.2*a.z; blade(vec2(.5+x*.62,-.03),w,tall,.0065+.006*b.y,(b.x-.5)*-.45,.50+.5*a.z,dry,.42); if(b.y>.80){ vec2 tip=vec2(.5+x*.62,-.03)+w*tall*.86+vec2(-w.y,w.x)*(b.x-.5)*-.45*tall*.74; for(int j=0;j<5;j++) blade(tip+w*float(j)*.018,normalize(w+vec2(j%2==0?.6:-.6,.2)),.045,.006,0.,.95,1.,.8); } } best.r*=.45+.55*smoothstep(0.,.45,at.y); }
 vec2 e=min(at,1.-at); if(k==3) e.y=1.-at.y; best.a*=smoothstep(0.,.012,min(e.x,e.y)); o=vec4(clamp(best.rg,0.,1.),0.,best.a); }`;
function leaves(gl, card, size = 512) {
  const make = program(gl, CARDS), f = gl.createFramebuffer(), t = gl.createTexture(); plain(gl); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D_ARRAY, t); gl.texStorage3D(gl.TEXTURE_2D_ARRAY, Math.log2(size) + 1, gl.RGBA8, size, size, 4); for (const [a, b] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D_ARRAY, a, b);
  gl.useProgram(make.p); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.viewport(0, 0, size, size); for (let k = 0; k < 4; k++) { gl.framebufferTextureLayer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, t, 0, k); make.set({ kind: k }); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.flush(); } gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.deleteFramebuffer(f); gl.generateMipmap(gl.TEXTURE_2D_ARRAY); gl.bindTexture(gl.TEXTURE_2D_ARRAY, null); return t;
}

// ---- the finish ----
// Hollows, worked out from depth alone at half size: how much of the sky each dot could see past what stands close about it, near and far.
const HOLLOW = TOP + `
in vec2 at; out vec4 o; uniform highp sampler2D depth; uniform vec4 pane,lens; uniform vec2 one,held; uniform float front,logs; const float PI=3.14159265;
bool mine(float d){ return d<front; } float away(float d){ vec2 l=d<front&&held.y>0.?held:lens.xy; if(d<front) d/=front; if(logs>0.) return exp2(d/logs)-1.; float z=d*2.-1.; return 2.*l.x*l.y/(l.y+l.x-z*(l.y-l.x)); }
vec3 spot(vec2 u,bool me){ float d=textureLod(depth,pane.xy+u*pane.zw,0.).r; if(mine(d)!=me) return vec3(0.,0.,1e6); float z=away(d); return vec3((u*2.-1.)*lens.zw*z,z); }
void main(){ float d0=textureLod(depth,pane.xy+at*pane.zw,0.).r,z=away(d0); if(d0>=1.||z>400.){ o=vec4(1.); return; } bool me=mine(d0); vec3 p=spot(at,me); vec2 e=one/pane.zw*2.; vec3 dx=spot(at+vec2(e.x,0.),me)-p,dX=p-spot(at-vec2(e.x,0.),me),dy=spot(at+vec2(0.,e.y),me)-p,dY=p-spot(at-vec2(0.,e.y),me); if(abs(dX.z)<abs(dx.z)) dx=dX; if(abs(dY.z)<abs(dy.z)) dy=dY; vec3 n=normalize(cross(dy,dx)); if(dot(n,p)>0.) n=-n;
 vec3 V=normalize(-p); vec2 t=mod(floor(gl_FragCoord.xy),2.); float j=(t.x*2.+mod(t.x+t.y,2.)+.5)*.25,open=0.,r1=me?.08:clamp(z*.03,.18,2.5),r2=me?.25:clamp(z*.14,1.4,14.);
 for(int k=0;k<SLICES;k++){ float g=(float(k)+j)*PI/float(SLICES); vec2 d=vec2(cos(g),sin(g)); vec3 D=vec3(d,0.),T=normalize(D-V*dot(D,V)),B=normalize(cross(T,V)),m=n-B*dot(n,B); float ln=length(m); m/=max(ln,1e-4); float gam=acos(clamp(dot(m,V),-1.,1.))*sign(dot(m,T)); float h[2];
  for(int q=0;q<2;q++){ float sg=q==0?-1.:1.,best=-1.; for(int i=0;i<STEPS;i++){ float f=(float(i)+fract(j*7.+float(k)*.37))/float(STEPS); bool near=i<(STEPS+1)/2; float r=near?r1*(float(i)+.35+j*.5)/3.:mix(r1,r2,f*f),scr=min(r/z*.5,.30); vec2 u=at+sg*d*scr/lens.zw; if(u.x<0.||u.y<0.||u.x>1.||u.y>1.) break; vec3 v=spot(u,me)-p; float l=length(v),c=dot(v,V)/max(l,1e-4); best=max(best,mix(-1.,c,1.-smoothstep(r2*.35,r2*1.1,l))); } h[q]=sg*acos(clamp(best,-1.,1.)); }
  float a0=gam+max(h[0]-gam,-PI*.5),a1=gam+min(h[1]-gam,PI*.5); open+=ln*.25*(-cos(2.*a0-gam)+cos(gam)+2.*a0*sin(gam)-cos(2.*a1-gam)+cos(gam)+2.*a1*sin(gam)); }
 o=vec4(mix(clamp(open/float(SLICES),0.,1.),1.,smoothstep(120.,400.,z))); }`;
const SHRINK = TOP + `
in vec2 at; out vec4 o; uniform sampler2D from; uniform vec2 one; uniform float first; void main(){ vec3 c=vec3(0.); for(int y=-1;y<=1;y++) for(int x=-1;x<=1;x++){ float w=(x==0?2.:1.)*(y==0?2.:1.); vec3 t=textureLod(from,at+vec2(x,y)*one*1.3,0.).rgb; if(!(t.r+t.g+t.b<1e5&&t.r+t.g+t.b>-1e-3)) t=vec3(0.); if(first>.5) t=t/(1.+max(t.r,max(t.g,t.b))*.05); c+=w*t; } o=vec4(c/16.,1.); }`;
const FILM = TOP + `
in vec2 at; out vec4 o; uniform sampler2D colour,hollow,b0,b1,b2,b3; uniform highp sampler2D depth; uniform vec2 one; uniform float exposure,glow,grainy,contrast; uniform vec3 warm;
float lum(vec3 c){ return dot(c,vec3(.2126,.7152,.0722)); } float r2(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
vec3 film(vec3 x){ vec3 e=log2(max(x,1e-6)/.18),t=e/(1.+pow(abs(e)*mix(vec3(.150),vec3(.215),step(0.,e)),vec3(1.55))); return .18*exp2(t*contrast); }
// The hollows are at half size: the four about each dot are taken by how near their depth is to its own.
float shut(vec2 u){ float d=textureLod(depth,u,0.).r,s=0.,w=0.; if(d>=1.) return 1.; for(int i=0;i<4;i++){ vec2 v=u+(vec2(float(i&1),float(i>>1))*2.-1.)*one; float k=1./(1e-5+abs(1./(1.00001-textureLod(depth,v,0.).r)-1./(1.00001-d))*(1.00001-d)); s+=textureLod(hollow,v,0.).r*k; w+=k; } return s/w; }
void main(){ vec3 c=textureLod(colour,at,0.).rgb,n0=textureLod(colour,at+vec2(one.x,0.),0.).rgb,n1=textureLod(colour,at-vec2(one.x,0.),0.).rgb,n2=textureLod(colour,at+vec2(0.,one.y),0.).rgb,n3=textureLod(colour,at-vec2(0.,one.y),0.).rgb,lo=min(c,min(min(n0,n1),min(n2,n3))),hi=max(c,max(max(n0,n1),max(n2,n3))); c=clamp(c+(c*4.-n0-n1-n2-n3)*.14/(1.+lum(c)*.6),lo,hi);
 float a=shut(at); c*=mix(vec3(a),vec3(1.),clamp(lum(c)*.10,0.,.45)*(1.-a))*mix(vec3(1.05,.99,.95),vec3(1.),a);
 vec3 b=textureLod(b0,at,0.).rgb*.34+textureLod(b1,at,0.).rgb*.28+textureLod(b2,at,0.).rgb*.22+textureLod(b3,at,0.).rgb*.16; c=mix(c,b,glow); vec2 q=at-.5; c*=1.-.30*dot(q,q); c*=exposure*warm;
 float l=lum(c); c=mix(c,vec3(l),.35*smoothstep(1.,9.,l)+.02); vec3 f=film(c); float fl=film(vec3(lum(c))).x; c=mix(f,c*fl/max(lum(c),1e-5),.35); c=clamp(c,0.,1.); c=mix(12.92*c,1.055*pow(c,vec3(1./2.4))-.055,step(.0031308,c)); c+=(r2(gl_FragCoord.xy+fract(grainy)*61.)-.5)*(2.2/255.); o=vec4(clamp(c,0.,1.),1.); }`;
function finish(gl, card, set = {}) {
  const low = set.low, hollow = program(gl, HOLLOW.replace('const float PI', `const int SLICES=${low ? 2 : 3},STEPS=${low ? 4 : 6}; const float PI`)), shrink = program(gl, SHRINK), film = program(gl, FILM), samples = Math.min(set.samples === undefined ? 4 : set.samples, card.samples);
  let W = 0, H = 0, made = null; const drop = m => { for (const t of m.tex) gl.deleteTexture(t); for (const f of m.fbo) gl.deleteFramebuffer(f); for (const r of m.rb) gl.deleteRenderbuffer(r); };
  function size(w, h) { if (made && w === W && h === H) return; if (made) drop(made); W = w; H = h; gl.activeTexture(gl.TEXTURE0); const m = made = { tex: [], fbo: [], rb: [], b: [] }, tex = (a, b, f) => { const t = picture(gl, Math.max(1, a), Math.max(1, b), f); m.tex.push(t); return t; }, fb = t => { const f = onto(gl, t); m.fbo.push(f); return f; };
    m.colour = tex(w, h, card.bare); m.depth = gl.createTexture(); m.tex.push(m.depth); gl.bindTexture(gl.TEXTURE_2D, m.depth); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.DEPTH_COMPONENT24, w, h); for (const [a, b] of [[gl.TEXTURE_MIN_FILTER, gl.NEAREST], [gl.TEXTURE_MAG_FILTER, gl.NEAREST], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, a, b);
    m.out = fb(m.colour); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, m.depth, 0); m.in = m.out; if (samples > 1) { m.in = gl.createFramebuffer(); m.fbo.push(m.in); gl.bindFramebuffer(gl.FRAMEBUFFER, m.in); for (const [f, a] of [[card.bare[0], gl.COLOR_ATTACHMENT0], [gl.DEPTH_COMPONENT24, gl.DEPTH_ATTACHMENT]]) { const r = gl.createRenderbuffer(); m.rb.push(r); gl.bindRenderbuffer(gl.RENDERBUFFER, r); gl.renderbufferStorageMultisample(gl.RENDERBUFFER, samples, f, w, h); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, a, gl.RENDERBUFFER, r); } }
    m.hollow = tex(w >> 1, h >> 1, [gl.R8, gl.RED, gl.UNSIGNED_BYTE]); m.fh = fb(m.hollow); for (let i = 1; i < 6; i++) { const a = Math.max(1, w >> i), b = Math.max(1, h >> i), t = tex(a, b, card.bare); m.b.push({ t, a, b, f: fb(t) }); } }
  return { samples, get target() { return made.in; }, open(w, h) { size(w, h); gl.bindFramebuffer(gl.FRAMEBUFFER, made.in); return made.in; },
    // What has been drawn so far, to be looked into by a shader that mirrors it; nothing where the target is not a multisampled one.
    peek() { const m = made; if (m.in === m.out) return null; gl.bindFramebuffer(gl.READ_FRAMEBUFFER, m.in); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, m.out); gl.blitFramebuffer(0, 0, W, H, 0, 0, W, H, gl.COLOR_BUFFER_BIT, gl.NEAREST); gl.blitFramebuffer(0, 0, W, H, 0, 0, W, H, gl.DEPTH_BUFFER_BIT, gl.NEAREST); gl.bindFramebuffer(gl.FRAMEBUFFER, m.in); return m; },
    // panes: for each eye {at:[x, y, w, h], lens:[near, far, half width, half height over distance]}. front: depths under this are things held close, drawn in a slice of their own; held: [near, far] of their lens, if it is not the pane's.
    close(panes, look = {}) { const m = made; plain(gl); if (m.in !== m.out) { gl.bindFramebuffer(gl.READ_FRAMEBUFFER, m.in); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, m.out); gl.blitFramebuffer(0, 0, W, H, 0, 0, W, H, gl.COLOR_BUFFER_BIT, gl.NEAREST); gl.blitFramebuffer(0, 0, W, H, 0, 0, W, H, gl.DEPTH_BUFFER_BIT, gl.NEAREST); gl.invalidateFramebuffer(gl.READ_FRAMEBUFFER, [gl.COLOR_ATTACHMENT0, gl.DEPTH_ATTACHMENT]); }
      const one = [1 / W, 1 / H]; gl.bindFramebuffer(gl.FRAMEBUFFER, m.fh); gl.useProgram(hollow.p); hollow.see('depth', 0, gl.TEXTURE_2D, m.depth); for (const p of panes) { const [x, y, w, h] = p.at; gl.viewport(x >> 1, y >> 1, w >> 1, h >> 1); hollow.set({ pane: [x / W, y / H, w / W, h / H], lens: p.lens, one, front: look.front || 0, held: look.held || [0, 0], logs: look.logs || 0 }); gl.drawArrays(gl.TRIANGLES, 0, 3); }
      gl.useProgram(shrink.p); let from = { t: m.colour, a: W, b: H }; for (const b of m.b) { gl.bindFramebuffer(gl.FRAMEBUFFER, b.f); gl.viewport(0, 0, b.a, b.b); shrink.see('from', 0, gl.TEXTURE_2D, from.t); shrink.set({ one: [1 / from.a, 1 / from.b], first: from.t === m.colour ? 1 : 0 }); gl.drawArrays(gl.TRIANGLES, 0, 3); from = b; }
      gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, W, H); gl.useProgram(film.p); [['colour', m.colour], ['hollow', m.hollow], ['depth', m.depth], ['b0', m.b[1].t], ['b1', m.b[2].t], ['b2', m.b[3].t], ['b3', m.b[4].t]].forEach(([n, t], i) => film.see(n, i, gl.TEXTURE_2D, t)); film.set(Object.assign({ one, exposure: 1, glow: .06, grainy: 0, contrast: 1.12, warm: [1, 1, 1] }, look)); gl.drawArrays(gl.TRIANGLES, 0, 3); for (let i = 0; i < 7; i++) { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, null); } } };
}
return { card, program, sky, grain, leaves, finish, SKY, GRAIN, LEAVES, STUFFS };
})();
