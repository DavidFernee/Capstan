// Single-scattering atmosphere plus a ray-marched cloud layer. Run once per
// change of lighting, never per frame. Alpha holds cloud transmittance.
in vec2 vUV;out vec4 o;
uniform sampler3D uNoise;
const float RG=6360e3,RT=6420e3;
const vec3 BR=vec3(5.8e-6,13.5e-6,33.1e-6);const vec3 BO=vec3(.65e-6,1.881e-6,.085e-6);
vec2 hit(vec3 p,vec3 d,float r){float b=dot(p,d),c=dot(p,p)-r*r,h=b*b-c;if(h<0.)return vec2(-1.);h=sqrt(h);return vec2(-b-h,-b+h);}
vec3 dens(vec3 p){float h=max(length(p)-RG,0.);return vec3(exp(-h/8000.),exp(-h/1200.),max(0.,1.-abs(h-25000.)/15000.));}
vec3 ext(vec3 q){float m=mix(3e-6,3.2e-5,uCfg.y*uCfg.y);return exp(-(BR*q.x+m*1.1*q.y+BO*q.z));}
vec3 toSun(vec3 p,vec3 l){float t=hit(p,l,RT).y/8.;vec3 q=vec3(0);for(int i=0;i<8;i++)q+=dens(p+l*(float(i)+.5)*t)*t;return q;}
float hg(float c,float g){return (1.-g*g)/(4.*PI*pow(1.+g*g-2.*g*c,1.5));}
vec3 atmosphere(vec3 d,vec3 l,float maxd){
  vec3 p=vec3(0,RG+30.,0);float t=min(hit(p,d,RT).y,maxd);float c=dot(d,l);
  float m=mix(3e-6,3.2e-5,uCfg.y*uCfg.y);
  float pr=3./(16.*PI)*(1.+c*c),pm=.75*hg(c,.76)+.25*hg(c,-.1);
  vec3 q=vec3(0),s=vec3(0);float last=0.;
  for(int i=0;i<24;i++){float f=(float(i)+1.)/24.;float x=t*f*f;float dt=x-last;vec3 r=p+d*(last+.5*dt);last=x;
    vec3 e=dens(r);q+=e*dt;vec3 a=ext(q+toSun(r,l));
    // The second term stands in for multiple scattering.
    s+=a*dt*(e.x*BR*pr+e.y*m*pm)+ext(q)*dt*(e.x*BR+e.y*m)*.022*(.25+.75*smoothstep(-.05,.4,l.y));}
  return 22.*s;
}
float shape(vec3 p,float lod){
  float h=(p.y-900.)/1500.;if(h<0.||h>1.)return 0.;
  vec3 w=p/vec3(7600.,5200.,7600.);
  float base=texture(uNoise,w+vec3(.13,.0,.37)).r;
  float wide=texture(uNoise,w*.27+vec3(.61,.2,.11)).r;
  float prof=smoothstep(0.,.12,h)*smoothstep(1.,mix(.35,.55,uHull.w),h);
  float cover=mix(.72,.30,uCfg.x);
  float d=(base*.62+wide*.55)*prof-cover;
  if(d<=0.)return 0.;
  if(lod<.5){float e=texture(uNoise,p/1150.).g*.5+texture(uNoise,p/390.).g*.3+texture(uNoise,p/137.).g*.2;d-=e*.24*(1.-.45*h);}
  return clamp(d*6.5,0.,1.);
}
void main(){
  vec3 d=skyDir(vUV),l=normalize(uSun.xyz);
  vec3 sky=atmosphere(d,l,1e9);
  vec3 L=uSunCol.rgb;float c=dot(d,l);
  vec3 zen=atmosphere(vec3(0,1,0),l,1e9),hor=atmosphere(normalize(vec3(l.x,.12,l.z)),l,1e9);
  float T=1.;vec3 S=vec3(0);
  float y=max(d.y,.012);float R=6360e3;
  float t0=(sqrt(R*R*y*y+2.*R*900.)-R*y),t1=(sqrt(R*R*y*y+2.*R*2400.)-R*y);
  float ph=mix(hg(c,.62),hg(c,-.2),.35)+.35*min(hg(c,.86),3.)*.16;
  const int N=96;float dt=(t1-t0)/float(N);float mean=0.,mw=0.;
  float j=h12(gl_FragCoord.xy);
  float sigma=mix(.0042,.0085,uHull.w);
  for(int i=0;i<N;i++){
    float t=t0+(float(i)+j)*dt;vec3 p=d*t;p.y=mix(900.,2400.,(float(i)+j)/float(N));
    float q=shape(p,0.);
    if(q>.001){
      float od=0.;float s=70.;vec3 r=p;for(int k=0;k<5;k++){r+=l*s;od+=shape(r,k>1?1.:0.)*s;s*=1.75;}
      float h=(p.y-900.)/1500.;
      // Two exponentials: direct light and a slow multiple-scattering tail.
      float beer=exp(-od*sigma)+.42*exp(-od*sigma*.22)+.16*exp(-od*sigma*.05);
      vec3 grey=vec3(dot(zen,vec3(.33)))*1.5;vec3 amb=mix(mix(grey,hor*.4,.35),mix(zen,grey,.6)*1.5,h)*mix(1.45,.50,uHull.w)*(.45+.55*h);
      vec3 lit=L*beer*ph*2.6*(1.-.55*exp(-q*3.5))+amb;
      float a=exp(-q*sigma*dt*.9);S+=T*(1.-a)*lit;mean+=T*(1.-a)*t;mw+=T*(1.-a);T*=a;if(T<.01)break;
    }
  }
  // Below about two degrees the slab model degenerates into streaks: let haze win.
  float low=smoothstep(.006,.042,d.y);S*=low;T=mix(1.,T,low);
  // Thin high cloud, drawn out along the wind.
  vec2 ci=d.xz/(d.y+.12);float w=uCfg.w;ci=mat2(cos(w),-sin(w),sin(w),cos(w))*ci;
  float hi=smoothstep(.45,.95,fbm(ci*vec2(1.1,3.6)+3.)*.75+.35*fbm(ci*7.))*smoothstep(.02,.25,d.y)*.42*(.4+uCfg.x);
  sky=mix(sky,L*(.055+.35*hg(c,.7))+zen*.5,hi);
  float dist=mw>0.?mean/mw:0.;float air=1.-exp(-dist*mix(1.1e-5,4.4e-5,uCfg.y));
  S=mix(S,sky*(1.-T),air);
  sky=sky*T+S;float see=mix(T,1.,air*.5)*(1.-hi*.6);
  // A solid overcast: three times as bright overhead as at the horizon (the standard overcast sky, CIE), ragged underneath where rain hangs from it.
  float ov=overcast();if(ov>0.){vec2 b=d.xz/(d.y+.16);float rag=fbm(b*.55+2.)*.6+fbm(b*1.7+vec2(5.,1.))*.4,dark=fbm(b*vec2(.23,.31)+7.);
    float up=(1.+2.*max(d.y,0.))/3.,lay=smoothstep(.0,.10,d.y);float I=dot(L,vec3(.2126,.7152,.0722))/((1.-.45*uHull.w)*(1.-.985*ov))*max(l.y,.05)*mix(.085,.055,smoothstep(.8,1.,uHull.w));
    vec3 g=I*up*vec3(.93,.98,1.06)*mix(1.,mix(.50,1.28,smoothstep(.28,.72,rag))*mix(.62,1.18,smoothstep(.3,.7,dark)),lay);sky=mix(sky,g,ov);see*=1.-ov;}
  o=vec4(sky,see);
}
