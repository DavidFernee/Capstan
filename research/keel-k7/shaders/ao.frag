// Half-resolution horizon-based ambient occlusion from the depth pre-pass, at two scales.
in vec2 vUV;out vec4 o;uniform sampler2D uDepth;uniform vec2 uNF;
float lin(vec2 u){float z=textureLod(uDepth,u,0.).r*2.-1.;return 2.*uNF.x*uNF.y/(uNF.y+uNF.x-z*(uNF.y-uNF.x));}
vec3 pos(vec2 u){u=(floor(u*uRes.xy)+.5)*uRes.zw;float z=lin(u);vec2 q=u*2.-1.;return vec3(q.x*uRight.w*uFwd.w*z,q.y*uFwd.w*z,z);}
#ifdef LOW
const int SLICES=2,STEPS=4;
#else
const int SLICES=4,STEPS=7;
#endif
void main(){
  float z=lin(vUV);if(z>uNF.y*.5){o=vec4(1.);return;}
  vec3 p=pos(vUV);vec2 e=uRes.zw*2.;
  vec3 dx=pos(vUV+vec2(e.x,0))-p,dX=p-pos(vUV-vec2(e.x,0)),dy=pos(vUV+vec2(0,e.y))-p,dY=p-pos(vUV-vec2(0,e.y));
  if(abs(dX.z)<abs(dx.z))dx=dX;if(abs(dY.z)<abs(dy.z))dy=dY;
  vec3 n=normalize(cross(dy,dx));if(dot(n,p)>0.)n=-n;
  // Slices through the view direction. In each, the horizon on either side bounds the visible arc, and
  // the arc is weighted by the cosine to the normal. A near radius catches joints and creases, a far
  // one the shade under decks, bridges and trees.
  vec3 V=normalize(-p);vec2 tile=mod(floor(gl_FragCoord.xy),2.);float ign=(tile.x*2.+mod(tile.x+tile.y,2.)+.5)*.25; // four kinds of pixel, which the four samples taken of this map average away
  float open=0.;
  float r1=clamp(z*.02,.18,2.5),r2=clamp(z*.11,1.6,16.);
  for(int k=0;k<SLICES;k++){float g=(float(k)+ign)*PI/float(SLICES);vec2 d=vec2(cos(g),sin(g));
    vec3 D=vec3(d,0.),T=normalize(D-V*dot(D,V)),B=normalize(cross(T,V));vec3 nn=n-B*dot(n,B);float ln=length(nn);nn/=max(ln,1e-4);
    float gam=acos(clamp(dot(nn,V),-1.,1.))*sign(dot(nn,T));float h[2];
    for(int q=0;q<2;q++){float sg=q==0?-1.:1.,best=-1.;
      for(int i=0;i<STEPS;i++){float f=(float(i)+fract(ign*7.+float(k)*.37))/float(STEPS);bool near=i<(STEPS+1)/2;float r=near?r1*(float(i)+.35+ign*.5)/4.:mix(r1,r2,f*f);float scr=min(r/(z*uFwd.w)*.5,.30);
        vec2 u=vUV+sg*d*vec2(1./uRight.w,1.)*scr;if(u.x<0.||u.y<0.||u.x>1.||u.y>1.)break;vec3 v=pos(u)-p;float l=length(v);float c=dot(v,V)/max(l,1e-4);best=max(best,mix(-1.,c,smoothstep(r2*1.1,r2*.35,l)));}
      h[q]=sg*acos(clamp(best,-1.,1.));}
    float a0=gam+max(h[0]-gam,-PI*.5),a1=gam+min(h[1]-gam,PI*.5);
    open+=ln*.25*(-cos(2.*a0-gam)+cos(gam)+2.*a0*sin(gam)-cos(2.*a1-gam)+cos(gam)+2.*a1*sin(gam));}
  o=vec4(clamp(open/float(SLICES),0.,1.));
}
