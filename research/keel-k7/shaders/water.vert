layout(location=0) in vec2 aGrid;
uniform sampler2DArray uD;uniform sampler2D uSwellMap;uniform vec4 uGridBox; // ndc x half width, bottom, horizon
out vec3 vP;out vec2 vQ;
float hullW(float s){return uHull.y*clamp(1.-pow(abs(s*1.03-.02),3.4),0.,1.);}
void main(){
  float y=mix(uGridBox.y,uGridBox.z,1.-pow(1.-aGrid.y,1.35));
  vec3 d=uFwd.xyz+uRight.xyz*aGrid.x*uGridBox.x*uRight.w*uFwd.w+uUp.xyz*y*uFwd.w;
  float t=min(uEye.y/max(-d.y,1e-6),80000.);vec3 p=uEye.xyz+d*t;vQ=p.xz;
  float cell=t*uFwd.w*2.4/160.;
  vec3 D=vec3(0);for(int i=0;i<3;i++){float L=uCasc[i];float lod=log2(max(cell/L*256.,1.));D+=textureLod(uD,vec3(p.xz/L,float(i)),lod).xyz;}
  vec3 P=vec3(p.x+D.x,D.y,p.z+D.z);
  if(uHull.x>0.){
    vec2 r=P.xz-uShip.xy;vec2 s=vec2(r.x*uShip.z+r.y*uShip.w,-r.x*uShip.w+r.y*uShip.z);
    float a=clamp(s.x/uHull.x,-6.,80.);float out_=abs(s.y)-hullW(a);
    // Bow wave, hollow amidships and the diverging crests.
    float v=min(uHull.z/3.,1.4);float bow=exp(-pow((a+.94)*uHull.x*.85,2.))*exp(-max(out_,0.)*1.6);
    float arm=abs(s.y)-uHull.y*.3-(s.x+uHull.x)*.34;
    float behind=smoothstep(-1.,-.8,a)*exp(-(a+1.)*.5);
    P.y+=v*(.34*bow+.13*exp(-arm*arm*1.1)*behind-.08*exp(-max(out_,0.)*.8)*smoothstep(1.,.2,abs(a)));
  }
  if(uSwell.z>0.){vec2 m=(P.xz-uSwell.xy)/uSwell.z*.5+.5;float e=min(min(m.x,m.y),1.-max(m.x,m.y));if(e>0.)P.y+=textureLod(uSwellMap,m,0.).r*smoothstep(0.,.08,e);}
  vP=P;gl_Position=uVP*vec4(P,1.);
}
