precision highp float;
precision highp int;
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
};
const float PI=3.14159265;
float h11(float p){p=fract(p*.1031);p*=p+33.33;p*=p+p;return fract(p);}
float h12(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float n12(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
  return mix(mix(h12(i),h12(i+vec2(1,0)),f.x),mix(h12(i+vec2(0,1)),h12(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){float s=0.,a=.5;for(int i=0;i<4;i++){s+=a*n12(p);p=mat2(1.6,1.2,-1.2,1.6)*p+7.3;a*=.5;}return s/.9375;}
// Leaf clusters: holes and ragged edges cut from a smooth crown.
bool leafGap(vec3 p,float facing,float dist){if(dist>1800.)return false;
  float a=n12(p.xz*2.1+p.y*1.3),b=n12(p.zy*4.7+p.x*2.9);float c=dist<160.?n12(p.xz*13.+p.y*9.):.5;return a*.42+b*.46+c*.24>facing*.95+.33;}
float cells(vec2 p,out vec2 id,out float edge){vec2 i=floor(p),f=fract(p);float m=9.,n=9.;id=i;
  for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){vec2 g=vec2(x,y),o=vec2(h12(i+g),h12(i+g+71.));float d=length(g+o-f);if(d<m){n=m;m=d;id=i+g;}else if(d<n)n=d;}
  edge=n-m;return m;}
// Upper-hemisphere sky map: texels are dense near the horizon.
vec2 skyUV(vec3 d){return vec2(atan(d.z,d.x)/(2.*PI)+.5,sqrt(clamp(asin(clamp(d.y,0.,1.))/(.5*PI),0.,1.)));}
vec3 skyDir(vec2 uv){float a=(uv.x-.5)*2.*PI,e=uv.y*uv.y*.5*PI;return vec3(cos(a)*cos(e),sin(e),sin(a)*cos(e));}
