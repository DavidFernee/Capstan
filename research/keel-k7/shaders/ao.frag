// Half-resolution horizon-style ambient occlusion from the depth pre-pass.
in vec2 vUV;out vec4 o;uniform sampler2D uDepth;uniform vec2 uNF;
float lin(vec2 u){float z=textureLod(uDepth,u,0.).r*2.-1.;return 2.*uNF.x*uNF.y/(uNF.y+uNF.x-z*(uNF.y-uNF.x));}
vec3 pos(vec2 u){float z=lin(u);vec2 q=u*2.-1.;return vec3(q.x*uRight.w*uFwd.w*z,q.y*uFwd.w*z,z);}
void main(){
  float z=lin(vUV);if(z>uNF.y*.5){o=vec4(1.);return;}
  vec3 p=pos(vUV);vec2 e=uRes.zw*2.;
  vec3 dx=pos(vUV+vec2(e.x,0))-p,dX=p-pos(vUV-vec2(e.x,0)),dy=pos(vUV+vec2(0,e.y))-p,dY=p-pos(vUV-vec2(0,e.y));
  if(abs(dX.z)<abs(dx.z))dx=dX;if(abs(dY.z)<abs(dy.z))dy=dY;
  vec3 n=normalize(cross(dy,dx));if(n.z>0.)n=-n;
  float rad=clamp(z*.03,.35,6.);float scr=min(rad/(z*uFwd.w)*.5,.12);
  float a=h12(gl_FragCoord.xy)*6.283,s=0.;const int N=12;
  for(int i=0;i<N;i++){float f=(float(i)+.5)/float(N);float g=a+float(i)*2.39996;
    vec2 u=vUV+vec2(cos(g)/uRight.w,sin(g))*scr*sqrt(f);vec3 v=pos(u)-p;float d=length(v);
    s+=max(0.,dot(v,n)/(d+1e-4)-.08)*smoothstep(rad*1.6,rad*.4,d);}
  o=vec4(pow(clamp(1.-s*1.9/float(N),0.,1.),1.3));
}
