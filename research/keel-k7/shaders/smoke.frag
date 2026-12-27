// One soft body of smoke, flame, dust or spray: a short march through it, thinned by noise, lit by the sun through itself, by the sky, and at first by the flame.
in vec2 vQ;flat in vec4 vBall,vHow,vLong;out vec4 o;
uniform highp sampler3D uNoise;uniform sampler2D uSky,uDepth;
const int N=7;
float n3(vec3 p){return textureLod(uNoise,p,0.).r;}
void main(){
  float R=vBall.w,s=vLong.w,kind=floor(vHow.w/1000.);vec3 A=vLong.xyz;
  vec2 fc=(gl_FragCoord.xy*uRes.zw*2.-1.)*uFwd.w;vec3 V=normalize(uFwd.xyz+uRight.xyz*fc.x*uRight.w+uUp.xyz*fc.y);
  // Pressed back to a ball along its axis, the ray meets it as it would a ball.
  vec3 e=uEye.xyz-vBall.xyz,E=e+A*dot(e,A)*(1./s-1.),D=V+A*dot(V,A)*(1./s-1.);float a2=dot(D,D),b2=dot(E,D),c2=dot(E,E)-R*R*1.1,h=b2*b2-a2*c2;if(h<=0.)discard;h=sqrt(h);
  float z=metres(textureLod(uDepth,gl_FragCoord.xy*uRes.zw,0.).r)/dot(V,uFwd.xyz);if(V.y<-1e-4)z=min(z,(.03-uEye.y)/V.y);
  float a=max((-b2-h)/a2,.15),b=min((-b2+h)/a2,z);if(b<=a)discard;float dt=(b-a)/float(N),j=h12(gl_FragCoord.xy+vHow.w*7.+floor(vHow.z*24.));
  vec3 L=uSun.xyz,sky=textureLod(uSky,vec2(.5,.72),8.).rgb,sum=vec3(0);float T=1.,seed=fract(vHow.w*.137),t=vHow.z,soft_=smoothstep(0.,R*.35+.05,z-a),thick=2.*R*max(min(s,1.),.3);
  float g=dot(V,L),phase=.62+.55*pow(max(g,0.),6.)+.12*g;                                       // smoke passes light forward: bright round the edges against the sun
  // The noise belongs to the cloud and not to the body, so that one billow runs through many of them and none keeps its own outline.
  vec3 wind=vec3(cos(uCfg.w),0.,sin(uCfg.w))*uWater.w,flow=kind==0.?wind*.82*uEye.w-vec3(0.,.25*uEye.w,0.):vec3(0.);bool water=kind==1.||kind==4.;
  if(kind==3.){ // flame gives light and stops none
    for(int i=0;i<N;i++){vec3 p=e+V*(a+dt*(float(i)+j)),q=(p+A*dot(p,A)*(1./s-1.))/R;float rr=dot(q,q),n=n3((p*vec3(.35)+seed*9.)*.9+vec3(0.,-t*3.,0.)),d=smoothstep(1.,0.,rr)*smoothstep(.25,.75,n+.35*(1.-rr));if(vHow.y<.05)d=pow(max(1.-rr,0.),2.);sum+=mix(vec3(30.,8.5,1.5),vec3(46.,30.,14.),smoothstep(.55,0.,rr))*d*vHow.y*dt/thick*2.2;}
    o=vec4(min(sum,vec3(60.))*soft_,0.);return;}
  if(kind==2.&&s>1.001||kind==2.&&vHow.x>1.){ // a chip of oak: too small to see into
    float lit=.30+.70*fract(vHow.w*3.7+vHow.z*.0),al=1.-exp(-vHow.x*sqrt(max(1.-dot(vQ,vQ),0.)));vec3 c=mix(vec3(.05,.032,.018),vec3(.22,.145,.08),fract(vHow.w*1.93))*(uSunCol.rgb*lit*.30+sky*.55);o=vec4((c+vec3(20.,7.,1.4)*vHow.y)*al,al);return;}
  for(int i=0;i<N;i++){vec3 r=e+V*(a+dt*(float(i)+j)),p=r+vBall.xyz,q=(r+A*dot(r,A)*(1./s-1.))/R;float den,n,lit;vec3 w;
    if(kind==5.){ // rolling fire and its smoke: billows on every scale, brightest in the folds, dark where the fire has gone out
      w=(p-vBall.xyz)/R*.30+vec3(seed*3.,-t*.045,seed*5.);vec3 g=(p-wind*.55*t)*.011-vec3(0.,t*.05,0.);float edge=smoothstep(1.02,.72,dot(q,q)),n0=n3(w*.9),n1=n3(g*1.3+.41),n2=n3(g*3.1+.7),n4=n3(g*7.3+.2);n=n0*.30+n1*.30+n2*.25+n4*.15;q+=(vec3(n1,n0,n3(w*1.9+.83))-.45)*1.0;float rr=dot(q,q);if(rr>1.25)continue;
      float fall=1.-rr*.80;den=edge*fall*smoothstep(0.,.35,fall)*smoothstep(.30,.60,n+fall*.26);lit=clamp(.42+(n-.44)*2.6+dot(q,L)*.30+.12*q.y,0.,1.);
      if(vHow.y>.01){float hot=clamp(vHow.y*1.10-abs(n-.46)*4.2*(1.25-min(vHow.y,1.)),0.,1.2);vec3 f=mix(vec3(2.6,.42,.04),vec3(13.,6.2,1.9),clamp(hot*1.35-.35,0.,1.))*hot;float al=1.-exp(-den*vHow.x/thick*1.6*soft_*dt);sum+=T*al*f;}
    }else if(water){ // threads and drops, drawn out up and down where it is thrown up, and lace where it lies flat
      w=(p-vec3(0.,0.,0.))*(s>1.2?vec3(.50,.085,.50):vec3(.42,.3,.42))+vec3(seed,seed*3.-t*.10*step(1.2,s),seed*7.);n=n3(w)*.5+n3(w*2.7+.3)*.5;float rr=dot(q,q);den=smoothstep(.30,.85,(1.-rr)*.62+(n-.40)*1.5);lit=.80+.35*(n-.5);
    }else{
      w=(p-flow)*.050;float edge=smoothstep(1.06,.80,dot(q,q)),n0=n3(w*.8+.17),n1=n3(w*2.1+.41),n2=n3(w*5.3+.7),n4=n3(w*13.+.2);n=n0*.36+n1*.32+n2*.20+n4*.12;
      q+=(vec3(n1,n0,n3(w*1.9+.83))-.45)*.85;float rr=dot(q,q);if(rr>1.35)continue;
      // Thick in the middle, drawn out in wisps at the edge: never a hard rim.
      float fall=1.-rr*.80;den=max(fall,0.);den=edge*den*den*smoothstep(.34,.80,n+fall*.26);
      float m=n3((p-flow+L*(.5+R*.30))*.050*.8+.17)*.45+n3((p-flow+L*(.4+R*.16))*.050*2.1+.41)*.35+n2*.20;lit=clamp(.60+(n-m)*.85+dot(q,L)*.16,0.,1.);}
    if(den<=0.)continue;float ds=den*vHow.x/thick*1.6*soft_;
    vec3 c=uSunCol.rgb*(lit*.60+.26*(.45+.55*lit))*phase*.32*exp(-min(vHow.x,5.)*.05)+sky*(.52+.32*lit+.16*q.y)*1.12;
    c*=water?vec3(.62,.66,.69):kind==2.?vec3(.52,.46,.39):kind==5.?mix(vec3(.16,.145,.13),vec3(.50,.475,.45),smoothstep(1.5,9.,t)):vec3(.80,.775,.735);if(kind!=5.)c+=vec3(34.,12.5,2.8)*vHow.y*max(1.1-dot(q,q),0.);
    float al=1.-exp(-ds*dt);sum+=T*al*c;T*=1.-al;if(T<.02)break;}
  float mid=.5*(a+b),fog=1.-exp(-mid*(mix(6e-6,1.6e-4,uCfg.y*uCfg.y)+rainVeil()));sum=mix(sum,textureLod(uSky,skyUV(normalize(vec3(V.x,.03,V.z))),3.).rgb*(1.-T),fog);o=vec4(min(sum,vec3(60.)),1.-T);
}
