// Powder smoke and thrown water. A pack of small squares; each is one puff, and its colour says what it is: red a number of its own, green which
// puff of its gun (0 to 15), 64 and more for dust and splinters off a ship's side, or 128 and more for a jet of water, blue when it begins, fiftieths of a second after the first gun.
// Everything it does follows from its age, so that a frame needs no memory of the one before.
layout(location=0) in vec3 aPos;
layout(location=2) in vec2 aUV;
layout(location=3) in vec4 aCol;
uniform mat4 uModel;uniform float uAge;
out vec2 vQ;flat out vec4 vBall;flat out vec4 vHow; // middle and radius; optical depth through the middle, fire, age, number
void main(){
  float id=floor(aCol.r*255.+.5),k=floor(aCol.g*255.+.5),t=uAge-floor(aCol.b*255.+.5)*.02;bool water=k>127.;if(water)k-=128.;bool chips=k>63.;if(chips)k-=64.;
  vec3 r=vec3(h11(id*1.7+k*3.1),h11(id*2.3+k*5.7+1.),h11(id*4.1+k*1.3+2.))-.5;
  vec3 m=(uModel*vec4(aPos*.001,1.)).xyz;vec3 out_=normalize(mat3(uModel)*vec3(r.x*.16,.02+r.y*.10,aPos.z<0.?-1.:1.));
  vec3 wind=vec3(cos(uCfg.w),0.,sin(uCfg.w))*uWater.w;vec3 c=m;float R=0.,deep=0.,fire=0.;
  if(t>0.){
    if(water){ // each part of the column is thrown up at its own speed and falls back; what is fine hangs a little and goes with the wind
      float v=(3.5+k*.95)*(.80+.4*(r.x+.5)),y=v*t-4.905*t*t;float mist=smoothstep(.9,2.2,t);c=m+vec3(r.x,0.,r.z)*(.5+1.7*t)+wind*.5*mist*t*.5;c.y=max(y,.15+mist*(.8+k*.10)*exp(-max(t-2.,0.)*.4));R=(.42+.05*k+.62*t)*1.4;deep=5.2*exp(-t*.55)*smoothstep(6.5,3.,t)/(R*.8);
    }else if(chips){ // a cone of dust thrown back out of the hole, that hangs and drifts
      float go=1.-exp(-t/.16);c=m+(out_*(.5+k*.75)+r*vec3(1.4,1.2,1.0)*(.5+k*.3))*go+vec3(0.,-.25*t,0.)+wind*.7*max(t-.5,0.);R=.30+.10*k+.75*go+.35*t;deep=2.6*exp(-t*.75)/(R*.8+.3)*smoothstep(0.,.03,t);
    }else{
      // Out of the muzzle at some hundreds of metres a second, and stopped by the air within a dozen or two; then it swells, rises a little and goes with the wind.
      float far=(1.2+k*1.35)*(.85+.5*(r.y+.5)),go=1.-exp(-t/(.05+.035*k)),lag=1.1;
      R=(.38+.105*far*go+.78*sqrt(t)*(1.+.7*r.z)+.09*t)*1.38;c=m+out_*(far*go+.25)+r*vec3(1.1,.8,1.1)*sqrt(t)*1.6+vec3(0.,.42*t/(1.+.10*t),0.)+wind*.82*(t-lag*(1.-exp(-t/lag)));
      deep=7.5/(R*R+1.6)*smoothstep(0.,.03,t)*exp(-t*.17);                                                    // the same smoke in a bigger ball stops less light
      fire=exp(-pow(t/.050,2.))*smoothstep(11.,1.,k)*1.0+.10*exp(-t/.11)*smoothstep(9.,0.,k);}
    if(deep<.015)R=0.;}
  vec2 q=aUV*2.-1.;vQ=q*1.12;vBall=vec4(c,R);vHow=vec4(deep,fire,t,id+k*.37+(water?1000.:chips?2000.:0.));
  vec3 p=c+(uRight.xyz*q.x+uUp.xyz*q.y)*R*1.12;gl_Position=R>0.?uVP*vec4(p,1.):vec4(0.,0.,-9.,1.);
}
