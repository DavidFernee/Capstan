in vec2 vUV;flat in float vExposure;out vec4 o;uniform sampler2D uHDR,uB0,uB1,uB2;uniform float uFlip;
float lum(vec3 c){return dot(c,vec3(.2126,.7152,.0722));}
// Film response of our own: middle grey stays put, shadows keep detail, highlights roll off over six stops.
vec3 film(vec3 x){vec3 e=log2(max(x,1e-6)/.18);vec3 t=e/(1.+pow(abs(e)*mix(vec3(.150),vec3(.215),step(0.,e)),vec3(1.55)));return .18*exp2(t*1.10);}
void main(){
  vec2 u=vUV;if(uFlip>.5)u.y=1.-u.y;vec2 e=uRes.zw;
  vec3 c=textureLod(uHDR,u,0.).rgb;
  // Falling rain, seen as streaks: sheets of drops at a few distances, blown along with the wind and seen from a moving ship; each lit by the whole sky behind it.
  if(uHull2.w>.05){vec2 a=(u*2.-1.);vec3 d=normalize(uFwd.xyz+uRight.xyz*a.x*uRight.w*uFwd.w+uUp.xyz*a.y*uFwd.w);float R=uHull2.w,sum=0.;
    vec3 fall=vec3(cos(uCfg.w)*uWater.w*.75,-7.5,sin(uCfg.w)*uWater.w*.75);vec3 fx=normalize(cross(vec3(uFwd.x,0.,uFwd.z)+1e-4,vec3(0,1,0)));vec3 fz=normalize(vec3(uFwd.x,0.,uFwd.z));
    float len=max(dot(d,fz),.12);
    for(int i=0;i<7;i++){float D=1.6*pow(1.62,float(i));vec3 p=uEye.xyz+d*(D/len);vec2 q=vec2(dot(p,fx),p.y),v=vec2(dot(fall,fx),fall.y);vec2 n=normalize(v);
      vec2 w=vec2(q.x*-n.y+q.y*n.x,dot(q,n)-length(v)*uEye.w);float cw=.055+.018*float(i),cl=.62+.17*float(i);vec2 g=vec2(w.x/cw,w.y/cl+h11(floor(w.x/cw)+float(i)*31.)*7.);vec2 id=floor(g),f=fract(g);
      float px=2.*uFwd.w*D/len*uRes.w,hw=.0011+px*.55,on=step(1.-min(.045*pow(R,.62),.85),h12(id+float(i)*13.7));
      float x=abs(f.x-.5-.35*(h12(id+3.3)-.5))*cw,st=length(v)/50./cl;float along=smoothstep(0.,st*.4,f.y-.2)*smoothstep(st*1.4+.02,st,f.y-.2);
      sum+=on*along*smoothstep(hw,hw*.25,x)*min(.0022/hw,1.);}
    vec3 back=textureLod(uB2,vec2(u.x,min(u.y+.25,.9)),0.).rgb;c=mix(c,max(back*1.15,c*1.12),clamp(sum*.55,0.,.6));}
  // A lens resolves edges a little better than four samples do: sharpen, but never past the neighbours.
  vec3 n0=textureLod(uHDR,u+vec2(e.x,0.),0.).rgb,n1=textureLod(uHDR,u-vec2(e.x,0.),0.).rgb,n2=textureLod(uHDR,u+vec2(0.,e.y),0.).rgb,n3=textureLod(uHDR,u-vec2(0.,e.y),0.).rgb;
  vec3 lo=min(c,min(min(n0,n1),min(n2,n3))),hi=max(c,max(max(n0,n1),max(n2,n3)));c=clamp(c+(c*4.-n0-n1-n2-n3)*.16/(1.+lum(c)*.6),lo,hi);
  vec3 b=textureLod(uB0,u,0.).rgb*.5+textureLod(uB1,u,0.).rgb*.3+textureLod(uB2,u,0.).rgb*.2;
  c=mix(c,b,.045);
  vec2 q=(u-.5)*vec2(uRight.w,1.);c*=1.-.14*dot(q,q);
  c*=vExposure;
  // Strong colours lose their purity as they brighten, as they do on film and to the eye.
  float l=lum(c);c=mix(c,vec3(l),.35*smoothstep(1.,9.,l)+.03);
  vec3 f=film(c);float fl=film(vec3(lum(c))).x;c=mix(f,c*fl/max(lum(c),1e-5),.35);
  c=clamp(c,0.,1.);c=mix(12.92*c,1.055*pow(c,vec3(1./2.4))-.055,step(.0031308,c));
  c+=(h12(gl_FragCoord.xy+fract(uEye.w)*61.)-.5)*(1.6/255.);
  o=vec4(clamp(c,0.,1.),1.);
}
