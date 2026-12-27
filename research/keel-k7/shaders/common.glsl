precision highp float;
precision highp int;
precision highp sampler2D;
precision highp sampler3D;
precision highp sampler2DArray;
precision highp sampler2DShadow;
layout(std140) uniform Frame {
  mat4 uVP;          // camera
  mat4 uSVP;         // sun shadow, close
  mat4 uSVP2;        // sun shadow, wide
  vec4 uEye;         // xyz metres, w seconds
  vec4 uFwd;         // w tan(half vertical fov)
  vec4 uRight;       // w aspect
  vec4 uUp;          // w shadow texel in metres
  vec4 uSun;         // direction to the sun, w wide shadow texel in metres
  vec4 uSunCol;      // radiance at the sea, w exposure
  vec4 uWater;       // body colour, w wind m/s
  vec4 uShip;        // x z of the hull centre, cos and sin of heading
  vec4 uHull;        // half length, half beam, speed m/s, storm 0..1
  vec4 uCfg;         // cloud, haze, shoreline, wind azimuth
  vec4 uRes;         // w h 1/w 1/h
  vec4 uCasc;        // cascade tile sizes in metres
  vec4 uShip2;       // the same as uShip for the largest other vessel under way
  vec4 uHull2;       // half length, half beam, speed m/s, rain mm an hour
  vec4 uClip;        // nearest and farthest that is drawn, metres
  vec4 uLand;        // the map of the land: its middle (x, z), half its side, one over its texels
  vec4 uSwell;       // the map of what has been thrown into the sea: its middle (x, z), half its side or nought, one over its texels
};
const float PI=3.14159265;
// Rain between the eye and what it sees: light lost over a metre, 1.076 R^0.67 decibels a kilometre (Carbonneau and Wisely, 1998; ITU-R P.1814).
float rainVeil(){return uHull2.w>0.?.000248*pow(uHull2.w,.67):0.;}
float wetted(){return smoothstep(.1,2.5,uHull2.w);}      // how wet whatever lies open to the sky is
float overcast(){return smoothstep(.45,.95,uHull.w);}
float h11(float p){p=fract(p*.1031);p*=p+33.33;p*=p+p;return fract(p);}
float h12(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float n12(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
  return mix(mix(h12(i),h12(i+vec2(1,0)),f.x),mix(h12(i+vec2(0,1)),h12(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){float s=0.,a=.5;for(int i=0;i<4;i++){s+=a*n12(p);p=mat2(1.6,1.2,-1.2,1.6)*p+7.3;a*=.5;}return s/.9375;}
// Leaf clusters: holes and ragged edges cut from a smooth crown.
// Nothing here may change all at once with distance: the finest holes close as they grow too small to see, then the rest.
bool leafGap(vec3 p,float facing,float dist){if(dist>2400.)return false;
  float a=n12(p.xz*2.1+p.y*1.3),b=n12(p.zy*4.7+p.x*2.9);float k=1.-smoothstep(70.,240.,dist),c=k>0.?mix(.5,n12(p.xz*13.+p.y*9.),k):.5;return a*.42+b*.46+c*.24>facing*.95+.33+.8*smoothstep(900.,2400.,dist);}
// One lock of hair: sixteen strands, close together for most of their length and parting towards the tips, each with
// its own length and a slight wave. fw is how many strands a pixel spans. Returns coverage, softened by how fine a pixel is, so that hair never sparkles.
// Single hairs across one lock: forty fine ones on the head, twelve thick ones in a beard, whose locks count across from 2.
float hairs(float x){return x>1.5?12.:40.;}
float hairCov(vec2 u,vec3 id,float fw,out float strand){
  float seed=dot(id,vec3(311.,173.,97.)),HAIRS=hairs(u.x);bool thick=u.x>1.5;if(thick)u.x-=2.;u.x+=.035*sin(u.y*7.+seed)*u.y;float s=u.x*HAIRS,c=floor(s);strand=h12(vec2(c*3.7,seed));
  // Hairs keep company in wisps: seven or so to a lock, each its own length, drawing to a point; the lock is widest in the middle.
  float wisp=thick?strand:n12(vec2(u.x*7.3,seed*3.1)),len=(thick?.72:.42)+(thick?.28:.60)*wisp*(1.-.35*abs(u.x*2.-1.)),tip=1.-smoothstep(len-.22,len,u.y+(strand-.5)*.16),w=mix(.62,.20,smoothstep(.42,1.,u.y/len)),e=abs(fract(s)-.5),aa=clamp(fw*.75,.02,4.);
  float one=1.-smoothstep(w-aa,w+aa,e);float cov=mix(one,min(w*2.,1.),smoothstep(.45,1.1,aa));
  float from=.26*h12(vec2(c*5.1,seed+3.));from*=from*3.2;cov*=smoothstep(from,from+.10,u.y+.02);  // no two leave the skin in quite the same place
  return cov*tip*smoothstep(.0,.05,u.x)*smoothstep(1.,.95,u.x);}
bool hairGap(vec2 u,vec3 id,float fw){float s;return hairCov(u,id,fw,s)<.5;}
// One card of foliage. q across and along; d comes back as light and shade within it.
// Far off, a card is drawn more simply; each has its own distance for that, so that a wood never changes along a line.
bool sprayGap(vec2 q,float kind,vec3 P,float dist,out float d){d=.5;float hit=0.;vec2 s=floor(P.xz*.37)+kind;
  if(dist>300.+260.*h12(s+3.7)){float n=n12(q*vec2(9.,7.)+s);d=n;return n<.36+.25*length(q-.5);}
  int N=kind>1.5?20:15;for(int i=0;i<N;i++){float f=(float(i)+.5)/float(N);float side=mod(float(i),2.)*2.-1.;float r=h12(vec2(float(i)*3.1,kind+1.)),r2=h12(vec2(float(i)*7.7,kind+5.));
    vec2 o=vec2(.5+side*.02,f*.86);vec2 dir=kind>1.5?normalize(vec2(side*1.,.55)):normalize(vec2(side*(.35+.75*r),.45+.6*r2));float len=(kind>1.5?.40*(1.-f*.55):.26+.17*r)*(1.-.25*f);
    vec2 p=q-o;float a=dot(p,dir)/len;if(a<0.||a>1.)continue;float w=(kind>1.5?.020:.040+.012*r2)*sin(min(a*1.25+.12,1.)*3.14159*.86);float b=dot(p,vec2(-dir.y,dir.x))+.05*a*a*side*(1.-step(1.5,kind));
    if(abs(b)<w){hit=1.;d=.30+.45*r+.35*(b/w)*side;}}
  if(abs(q.x-.5)<.008&&q.y<.9){hit=1.;d=.15;}return hit<.5;}
float cells(vec2 p,out vec2 id,out float edge){vec2 i=floor(p),f=fract(p);float m=9.,n=9.;id=i;
  for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){vec2 g=vec2(x,y),o=vec2(h12(i+g),h12(i+g+71.));float d=length(g+o-f);if(d<m){n=m;m=d;id=i+g;}else if(d<n)n=d;}
  edge=n-m;return m;}
// Upper-hemisphere sky map: texels are dense near the horizon.
vec2 skyUV(vec3 d){return vec2(atan(d.z,d.x)/(2.*PI)+.5,sqrt(clamp(asin(clamp(d.y,0.,1.))/(.5*PI),0.,1.)));}
vec3 skyDir(vec2 uv){float a=(uv.x-.5)*2.*PI,e=uv.y*uv.y*.5*PI;return vec3(cos(a)*cos(e),sin(e),sin(a)*cos(e));}
float metres(float z){return 2.*uClip.x*uClip.y/(uClip.y+uClip.x-(z*2.-1.)*(uClip.y-uClip.x));} // from a depth in the buffer
// Drops striking a film of water: rings that open and fade, in cells of size s metres. Returns the slope they make. few: how many cells have one, 0 to 1.
vec2 drops(vec2 p,float s,float t,float few){
  vec2 g=vec2(0);for(int k=0;k<2;k++){vec2 q=p/s+float(k)*vec2(3.7,8.1),i=floor(q),f=fract(q)-.5;float a=h12(i+float(k)*17.),T=t*1.9+a*9.,n=floor(T),u=T-n;if(h12(i*1.7+n)>few)continue;
    vec2 c=(vec2(h12(i+n*3.1),h12(i+n*5.3+9.))-.5)*.5,d=f-c;float r=length(d)+1e-4,R=u*.42,w=(r-R)*30.;g+=d/r*sin(w)*exp(-w*w*.10)*(1.-u)*(1.-u)*step(r,.5);}
  return g;}
// Is a fragment behind everything the depth pass laid down? The neighbours are asked too, so that the edges of nearer things keep all their samples.
bool hidden(sampler2D d,vec4 f){
  vec2 u=f.xy*uRes.zw,e=uRes.zw;float z=max(max(textureLod(d,u+e,0.).r,textureLod(d,u-e,0.).r),max(textureLod(d,u+vec2(e.x,-e.y),0.).r,textureLod(d,u+vec2(-e.x,e.y),0.).r));
  return metres(f.z)>metres(max(z,textureLod(d,u,0.).r))*1.004+.05;}

// Where a place on a head was before its features were raised: lib/people/face, raised.
float at_rest(float y){float r=y;for(int i=0;i<6;i++){float t=clamp((r-1.5880)/.0240,0.,1.);r=y-.0062*t*t*(3.-2.*t)+max(r-1.6950,0.)*.13576;}return r;}
