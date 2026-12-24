// One ball of smoke or spray: a short march through it, thinned by noise, lit by the sun through itself, by the sky, and at first by the flame.
in vec2 vQ;flat in vec4 vBall,vHow;out vec4 o;
uniform highp sampler3D uNoise;uniform sampler2D uSky,uDepth;
const int N=6;
void main(){
  float d2=dot(vQ,vQ);if(d2>1.)discard;float R=vBall.w;vec3 at_=vBall.xyz+(uRight.xyz*vQ.x+uUp.xyz*vQ.y)*R,V=normalize(at_-uEye.xyz);float mid=dot(at_-uEye.xyz,uFwd.xyz)/dot(V,uFwd.xyz),half_=sqrt(1.-d2)*R;
  // It ends at whatever stands in it, and at the sea.
  float z=metres(textureLod(uDepth,gl_FragCoord.xy*uRes.zw,0.).r)/dot(V,uFwd.xyz);if(V.y<-1e-4)z=min(z,(.05-uEye.y)/V.y);
  float a=max(mid-half_,.15),b=min(mid+half_,z);if(b<=a)discard;float dt=(b-a)/float(N),j=h12(gl_FragCoord.xy+vHow.w*7.);bool water=vHow.w>=900.&&vHow.w<1900.;
  vec3 L=uSun.xyz,sky=textureLod(uSky,vec2(.5,.72),8.).rgb,sum=vec3(0);float T=1.,seed=vHow.w*.137,t=vHow.z,soft_=smoothstep(0.,R*.30+.2,z-a);
  float g=dot(V,L),phase=.62+.55*pow(max(g,0.),6.)+.12*g;                                       // smoke passes light forward: bright round the edges against the sun
  // The noise belongs to the cloud and not to the ball, so that one billow runs through many of them and no ball keeps its own outline.
  float grain=1./(3.2+1.9*R);vec3 flow=vec3(cos(uCfg.w),0.,sin(uCfg.w))*uWater.w*.82*uEye.w-vec3(0.,.25*uEye.w,0.);
  for(int i=0;i<N;i++){vec3 p=uEye.xyz+V*(a+dt*(float(i)+j)),q=(p-vBall.xyz)/R,w=(p-(water?vec3(0.):flow))*.055;
    float n0=textureLod(uNoise,w*.9+.17,0.).r,n1=textureLod(uNoise,w*2.3+.41,0.).r,n2=textureLod(uNoise,w*5.9+vec3(seed*.01),0.).g,n3=textureLod(uNoise,w*14.+.7,0.).g;
    q+=(vec3(n1,n0,textureLod(uNoise,w*2.1+.83,0.).r)-.42)*.95+(vec3(n2,n3,n1)-.5)*.30;float rr=dot(q,q)*1.75;if(rr>1.3)continue;
    float n=n0*.34+n1*.38+n2*.19+n3*.09,den=smoothstep(.0,.62,(1.-rr)*.75+(n-.42)*1.35);if(den<=0.)continue;float ds=den*vHow.x/(2.*R)*1.5*soft_;
    // Towards the sun: thinner there, and this place is lit; thicker, and it is a hollow.
    vec3 k=w+L*.055*R*.42;float m=textureLod(uNoise,k*.9+.17,0.).r*.40+textureLod(uNoise,k*2.3+.41,0.).r*.40+textureLod(uNoise,k*5.9+vec3(seed*.01),0.).g*.20,face_=clamp(.52+(n-m)*1.6+dot(q,L)*.30,0.,1.);
    float lit=face_*exp(-min(vHow.x,5.)*.05),many=.30+.45*face_;vec3 c=uSunCol.rgb*(lit*.60+many*.26)*phase*.32+sky*(.42+.45*face_+.22*q.y)*1.15;
    c*=water?vec3(.93,.96,.97):vHow.w>=1900.?vec3(.66,.55,.40):vec3(.80,.775,.735);
    c+=vec3(34.,12.5,2.8)*vHow.y*max(1.2-rr,0.);float A=1.-exp(-ds*dt);sum+=T*A*c;T*=1.-A;if(T<.02)break;}
  float fog=1.-exp(-mid*mix(6e-6,1.6e-4,uCfg.y*uCfg.y));sum=mix(sum,textureLod(uSky,skyUV(normalize(vec3(V.x,.03,V.z))),3.).rgb*(1.-T),fog);o=vec4(min(sum,vec3(60.)),1.-T);
}
