centroid in vec3 vP,vN;centroid in vec2 vT;flat in vec3 vC;flat in int vM;in float vCov;centroid in vec3 vL;centroid in float vArm;centroid in vec3 vK;
uniform float uWay; // below nothing: seen in a glass, so that what turns left turns right
uniform int uPass;out vec4 o;
uniform sampler2D uSky;uniform sampler2DShadow uShadow,uShadow2;uniform sampler2D uAO,uDepth;
vec3 lin(vec3 c){return pow(c,vec3(2.2));}
vec3 env(vec3 d,float lod){
  vec3 up=textureLod(uSky,skyUV(vec3(d.x,max(d.y,.004),d.z)),lod).rgb;
  if(d.y>.15)return up;
  // Below the horizon the surroundings are sea.
  vec3 sea=uWater.rgb*.35*(textureLod(uSky,vec2(.5,.7),8.).rgb)+.12*textureLod(uSky,skyUV(vec3(d.x,.12,d.z)),max(lod,3.)).rgb;
  return mix(sea,up,smoothstep(-.12-lod*.03,.02+lod*.02,d.y));
}
vec3 irr(vec3 n){return env(normalize(n*vec3(1,.75,1)+vec3(0,.12,0)),7.)*.62+env(vec3(0,1,0),8.)*.38*(n.y*.5+.5);}
// Most places are wholly in the light or wholly out of it, and a few samples round the rim say which: only the edge of a shadow takes them all.
// Every shadow is sampled in a pattern that belongs to the shadow, never to the screen: noise that belongs to the screen crawls over the deck as she moves.
float wide(vec3 p,vec3 n,int N,float skip){ // buildings and bridges; skip: ignore casters nearer than this
  vec4 q=uSVP2*vec4(p+n*uSun.w*1.6,1.);vec3 s=q.xyz*.5+.5;if(s.x<0.||s.y<0.||s.x>1.||s.y>1.||s.z>1.)return 1.;
  float px=1./float(textureSize(uShadow2,0).x),r=0.,a=.7;
  int k=0;for(int i=N-1;i>=0;i--){float f=sqrt((float(i)+.5)/float(N))*1.7*px,g=a+float(i)*2.4;k++;r+=texture(uShadow2,vec3(s.xy+vec2(cos(g),sin(g))*f,s.z-.0004-skip*.125/(uSun.w*.5*float(textureSize(uShadow2,0).x))));if(k==3&&(r<.01||r>2.99))break;}
  float e=max(abs(s.x-.5),abs(s.y-.5))*2.;return mix(r/float(k),1.,smoothstep(.9,1.,e));}
float shade(vec3 p,vec3 n){
  int nw=uPass==1?3:8;
  vec4 q=uSVP*vec4(p+n*uUp.w*2.2,1.);vec3 s=q.xyz*.5+.5;
  if(s.x<0.||s.y<0.||s.x>1.||s.y>1.||s.z>1.)return wide(p,n,nw,0.);
  float px=1./float(textureSize(uShadow,0).x);float r=0.,a=.4;
  int N=uPass==1?4:22;
  // The sun is half a degree across, so a shadow is sharp at the foot of what throws it and soft far
  // from it. How far off the caster is, in metres, is found by asking again from nearer the sun. It must
  // grow and shrink evenly across a rope's shadow: taken as there or not, it left the shadow of a rope on a shirt a stripe with a ragged edge.
  float deep=uUp.w/px*3.,gap=0.;if(uPass==0){float last=0.;for(int k=0;k<5;k++){float m=.4*pow(2.4,float(k));vec2 j=vec2(cos(a+float(k)*2.4),sin(a+float(k)*2.4))*px*2.5;float z=s.z-.0006-m/deep;gap=max(gap,m*(1.-.5*texture(uShadow,vec3(s.xy+j,z))-.5*texture(uShadow,vec3(s.xy-j,z))));}}
  float soft_=clamp(gap*.0060/uUp.w,1.5,11.);
  int k=0;for(int i=N-1;i>=0;i--){float f=sqrt((float(i)+.5)/float(N))*soft_*px;float g=a+float(i)*2.39996;k++;
    r+=texture(uShadow,vec3(s.xy+vec2(cos(g),sin(g))*f,s.z-.0006-soft_*.00006));if(k==5&&(r<.01||(r>4.99&&gap==0.)))break;}
  float e=max(abs(s.x-.5),abs(s.y-.5))*2.;r=mix(r/float(k),1.,smoothstep(.92,1.,e));return r<.01?0.:min(r,wide(p,n,nw,28.));
}
// What stands close by and is too small for the shadow maps: a short march towards the sun through the
// depth already drawn. It is what sets feet on a deck and rope on a rail.
float contact(vec3 p,vec3 n,vec3 L,float dist){
#ifdef LOW
  return 1.; // the software tier does without contact shadows
#endif
  if(uPass!=0||dist>90.)return 1.;
  float len=clamp(dist*.028,.05,1.1),occ=0.,slope=fwidth(dot(p-uEye.xyz,uFwd.xyz))*1.5;vec3 q0=p+n*(.004+dist*.0011);vec4 c0=uVP*vec4(q0,1.),c1=uVP*vec4(L*len,0.);
  for(int i=0;i<12;i++){vec4 c=c0+c1*pow((float(i)+.7)/12.,1.6);vec2 u=c.xy/c.w*.5+.5;if(u.x<0.||u.y<0.||u.x>1.||u.y>1.)break;u=(floor(u*uRes.xy)+.5)*uRes.zw;
    float z=textureLod(uDepth,u,0.).r*2.-1.;z=2.*uClip.x*uClip.y/(uClip.y+uClip.x-z*(uClip.y-uClip.x));float d=c.w-z;if(d>.0015*c.w+slope&&d<len*.45+.02*c.w+slope){
      // Whatever was hit must stand clear of this surface: a floor does not shade itself.
      vec2 k=(u*2.-1.)*uFwd.w;vec3 Q=uEye.xyz+(uFwd.xyz+uRight.xyz*k.x*uRight.w+uUp.xyz*k.y)*z;if(dot(Q-p,n)<.010+.0022*dist)continue;occ=1.-float(i)/17.;break;}}
  return 1.-occ*smoothstep(90.,55.,dist);}
uniform bool uSkin;uniform float uFace[15];float gCov=1.;
// ---- evening cloth ----
// Prints for summer dresses, drawn here and nowhere else: q is the cloth laid flat, in metres; px a pixel's width on it.
float petals(vec2 p,float r){float a=atan(p.y,p.x);return length(p)-r*(.58+.42*abs(cos(a*2.5)));}
float leaf(vec2 p,vec2 d,float l){float x=dot(p,d),y=p.x*d.y-p.y*d.x;return x<0.||x>l?l:abs(y)-l*.24*(1.-pow(abs(x/l*2.-1.),2.));}
vec2 turned(vec2 p,float a){return vec2(p.x*cos(a)-p.y*sin(a),p.x*sin(a)+p.y*cos(a));}
vec3 spray(vec3 ground,vec2 q,float px){ // loose sprigs of five-petalled flowers and leaves in two blues, no two alike
  vec3 deep=vec3(.020,.060,.26),pale=vec3(.13,.29,.60),c=ground;const float w=.044;vec2 g=q/w,id0=floor(g);
  for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){vec2 id=id0+vec2(i,j);float a=h12(id+3.1),b=h12(id+11.7),e=h12(id+23.3);if(e<.10)continue;
    vec2 p=turned((g-id-.5-(vec2(a,b)-.5)*.62)*w,a*40.);float m=.72+.55*b;p/=m;float aa=px/m;
    vec3 one=b<.55?deep:pale,two=b<.55?pale:deep;
    float stem=max(abs(p.y-p.x*p.x*22.)-.00045,abs(p.x-.008)-.009);c=mix(c,deep,(1.-smoothstep(0.,aa+.0003,stem))*.8*(1.-smoothstep(.0006,.0018,px)));
    c=mix(c,two*.9,1.-smoothstep(-aa*.5,aa*.5+.0002,leaf(p-vec2(.005,.0006),normalize(vec2(.6,.8)),.0085)));
    c=mix(c,deep,1.-smoothstep(-aa*.5,aa*.5+.0002,leaf(p-vec2(.010,.0022),normalize(vec2(.75,-.66)),.0080)));
    float f=petals(p+vec2(.002,0.),.0078);c=mix(c,one*(.8+.5*smoothstep(-.006,0.,f)),1.-smoothstep(-aa*.5,aa*.5+.0002,f));c=mix(c,vec3(.80,.62,.25),1.-smoothstep(.0013,.0017+aa,length(p+vec2(.002,0.))));
    if(e>.45){vec2 k=p-vec2(.0175,.0062);float f2=petals(turned(k,2.),.0046);c=mix(c,two,1.-smoothstep(-aa*.5,aa*.5+.0002,f2));c=mix(c,ground,1.-smoothstep(.0008,.0011+aa,length(k)));}}
  return mix(c,ground*vec3(.72,.76,.86),smoothstep(.004,.014,px));}
vec3 sprig(vec3 ground,vec2 q,float px){ // small white sprigs, close together
  vec3 c=ground,wh=vec3(.72,.72,.66);const float w=.0185;vec2 g=q/w;g.x+=.5*mod(floor(g.y),2.);vec2 id0=floor(g);
  for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){vec2 id=id0+vec2(i,j);float a=h12(id+5.3),b=h12(id+17.9);if(h12(id+31.)<.12)continue;vec2 p=turned((g-id-.5-(vec2(a,b)-.5)*.5)*w,a*50.)/(.75+.5*b);
    float d=max(abs(p.y-p.x*p.x*30.)-.0003,abs(p.x)-.006);d=min(d,petals(p-vec2(-.0055,.0008),.0030));d=min(d,leaf(p,normalize(vec2(.6,.8)),.0050));d=min(d,leaf(p-vec2(.002,0.),normalize(vec2(.7,-.7)),.0045));d=min(d,length(p-vec2(.0062,.0015))-.0010);
    c=mix(c,wh,1.-smoothstep(-px*.5,px*.5+.0002,d));}
  return mix(c,mix(ground,wh,.17),smoothstep(.0025,.008,px));}
// ---- end of evening cloth ----
float line(float x,float w,float fw){float d=abs(fract(x-.5)-.5);return 1.-smoothstep(w,w+fw,d);}
float star(vec2 p,float n){float a=atan(p.x,p.y),k=PI/n;a=mod(a+k,2.*k)-k;vec2 q=length(p)*vec2(cos(a),abs(sin(a)));
  float ri=n>6.?.5:.4;vec2 A=vec2(1,0),B=ri*vec2(cos(k),sin(k));vec2 e=B-A;return (q.x-A.x)*e.y-(q.y-A.y)*e.x>0.?0.:1.;}
vec3 crown(vec3 c,vec2 p,float e){ // up is +y; about .15 wide
    // Crown: jewelled band, five points with pearls, arches and a cross.
    float band=1.-smoothstep(0.,e,max(abs(p.x)-.062,abs(p.y+.048)-.013));
    float teeth=1.-smoothstep(0.,e,max(abs(p.x)-.062,max(-.036-p.y,p.y-(-.012+.034*abs(fract(p.x/.031+.5)-.5)*2.))));
    vec2 ap=p-vec2(0.,-.02);float arch=1.-smoothstep(.0,e,abs(length(ap*vec2(1.,1.05))-.056)-.007);arch*=step(0.,ap.y);arch=max(arch,(1.-smoothstep(0.,e,abs(p.x)-.007))*step(-.02,p.y)*step(p.y,.04));
    float orb=1.-smoothstep(0.,e,length(p-vec2(0.,.046))-.011);orb=max(orb,1.-smoothstep(0.,e,min(max(abs(p.x)-.004,abs(p.y-.066)-.015),max(abs(p.x)-.012,abs(p.y-.069)-.004))));
    float cap=(1.-smoothstep(0.,e,length(ap*vec2(1.,1.05))-.050))*step(0.,ap.y);
    c=mix(c,vec3(.20,.006,.05),cap);c=mix(c,vec3(.72,.44,.05),max(max(band,teeth),max(arch,orb)));
    float gem=1.-smoothstep(0.,e,length(vec2((fract(p.x/.025+.5)-.5)*.025,p.y+.048))-.0055);c=mix(c,vec3(.02,.05,.30),gem*step(abs(p.x),.055));
    return c;}
vec3 flagArt(float id,vec2 u){
  vec3 red=vec3(.60,.012,.03),blue=vec3(.006,.022,.12),white=vec3(.80,.79,.75);float w=max(fwidth(u.x),1e-3);
  if(id>.5&&id<1.5){ // City of Melbourne: red cross on white, the crown at its centre; fleece, bull, whale, ship. Simplified.
    vec3 c=white;vec2 q=abs(u-.5);float e=fwidth(u.y)*1.5+.002;
    if(q.x<.055||q.y<.085)c=red;
    vec2 p=(u-.5)*vec2(1.55,-1.);                       // up is +y, in flag heights
    c=crown(c,p,e);
    // Charges, one to a quarter, about .30 of the flag's height.
    vec2 k=vec2(u.x<.5?.222:.778,u.y<.5?.205:.795);vec2 r=(u-k)*vec2(1.55,-1.)/.15;float m=0.;vec3 ink=vec3(.02);float s2=e/.15;
    if(u.x<.5&&u.y<.5){ // golden fleece, slung by the middle
      float b=length((r-vec2(0,-.15))*vec2(.95,1.5))-.62;b=min(b,length((r-vec2(-.62,-.42))*vec2(1.,.9))-.20);b=min(b,max(abs(abs(r.x)-.42)-.06,abs(r.y+.62)-.28));b=min(b,max(abs(r.x)-.03,abs(r.y-.5)-.28));m=1.-smoothstep(0.,s2,b+.05*sin(r.x*18.)*sin(r.y*17.));ink=vec3(.62,.36,.04);
    }else if(u.y<.5){ // black bull, standing on a hill
      float b=max(abs(r.x-.05)-.60,abs(r.y-.10)-.27)-.05;b=min(b,length(r-vec2(-.72,.30))-.20);b=min(b,max(abs(r.x+.74)-.24,abs(r.y-.52)-.03));b=min(b,max(abs(abs(abs(r.x-.05)-.44)-.10)-.045,abs(r.y+.38)-.30));m=1.-smoothstep(0.,s2,b);
      float hill=1.-smoothstep(0.,s2,length((r-vec2(0,-1.45))*vec2(.75,1.))-.80);c=mix(c,vec3(.05,.16,.04),hill);
    }else if(u.x<.5){ // whale, spouting
      float b=length((r-vec2(-.05,-.12))*vec2(.62,1.45))-.44;b=min(b,max(length((r-vec2(.78,.22))*vec2(.9,1.))-.24,.13-length(r-vec2(.78,.40))));b=min(b,max(abs(abs(r.x+.42)-.10-.12*(r.y-.4))-.03,abs(r.y-.55)-.24));m=1.-smoothstep(0.,s2,b);
      float w=1.-smoothstep(0.,s2,abs(r.y+.46+.05*sin(r.x*13.))-.045);c=mix(c,vec3(.04,.12,.32),w*step(abs(r.x),1.));
    }else{ // ship in full sail
      float b=max(abs(r.x)-.82+.3*max(-r.y-.4,0.)*2.,abs(r.y+.52)-.13);for(int i=-1;i<=1;i++){float x=r.x-float(i)*.48;b=min(b,max(abs(x)-.025,abs(r.y-.18)-.62));}
      m=1.-smoothstep(0.,s2,b);float t=9.;for(int i=-1;i<=1;i++){float x=r.x-float(i)*.48;t=min(t,max(abs(x)-.20-.05*step(r.y,.2),abs(abs(r.y-.20)-.27)-.20));}float sl=1.-smoothstep(0.,s2,t);c=mix(c,vec3(.40,.38,.33),sl);
      float w=1.-smoothstep(0.,s2,abs(r.y+.74+.05*sin(r.x*13.))-.045);c=mix(c,vec3(.04,.12,.32),w*step(abs(r.x),1.));
    }
    c=mix(c,ink,m*step(max(abs(r.x),abs(r.y)),1.15));
    return c;}
  if(id>4.5&&id<6.5){vec2 e=fwidth(u)*.75+.001;if(id<5.5){float a=smoothstep(.5-e.x,.5+e.x,u.x),b=smoothstep(.5-e.y,.5+e.y,u.y);return mix(red,white,a+b-2.*a*b);}vec2 q=.5-abs(u-.5);float d=min(q.x*1.2,q.y),f=max(e.x,e.y);return mix(mix(blue*2.,white,smoothstep(.18-f,.18+f,d)),red,smoothstep(.345-f,.345+f,d));} // U and W: I wish you a pleasant voyage
  if(id>2.5&&id<3.5){float e=fwidth(u.y)*.75+.001;vec3 c=mix(vec3(.004),vec3(.60,.008,.010),smoothstep(.5-e,.5+e,u.y));return mix(c,vec3(.88,.60,.012),1.-smoothstep(.3-e,.3+e,length((u-.5)*vec2(1.5,1.))));} // the Aboriginal flag, designed by Harold Thomas
  if(id>7.5){float e=fwidth(u.x)*.75;return mix(blue,mix(white,red,smoothstep(.6667-e,.6667+e,u.x)),smoothstep(.3333-e,.3333+e,u.x));} // the Tricolour, as it has been since 1794
  if(id>6.5){ // the White Ensign: St George's cross, and the Union in the canton
    if(u.x<.5&&u.y<.5&&max(abs(u.x-.5)*2.,abs(u.y-.5))>.085){vec2 p=u/vec2(.46,.44)-.5;p.x*=2.;vec3 c=blue;float d1=abs(p.x*.4472-p.y*.8944),d2=abs(p.x*.4472+p.y*.8944);
      if(min(d1,d2)<.10)c=white;if(min(d1,d2)<.035)c=red;if(abs(p.x)<.17||abs(p.y)<.17)c=white;if(abs(p.x)<.10||abs(p.y)<.10)c=red;return c;}
    return min(abs(u.x-.5)*2.,abs(u.y-.5))<.062?red:white;}
  // Australian Red Ensign, or the blue one, which is the Australian National Flag.
  vec3 c=id>1.5?blue:red;
  if(u.x<.5&&u.y<.5){vec2 q=u*vec2(2.,2.);c=blue;vec2 p=q-.5;p.x*=2.;
    float d1=abs(p.x*.4472-p.y*.8944),d2=abs(p.x*.4472+p.y*.8944);
    if(min(d1,d2)<.10)c=white;if(min(d1,d2)<.035)c=red;
    if(abs(p.x)<.17||abs(p.y)<.17)c=white;if(abs(p.x)<.10||abs(p.y)<.10)c=red;return c;}
  vec2 v=vec2(u.x*2.,-u.y);
  if(id>3.5){ // the State of Victoria: the Southern Cross under a crown, and no Commonwealth star
    float t=star((v-vec2(1.5,-.875))/.080,8.);t=max(t,star((v-vec2(1.285,-.560))/.078,7.));t=max(t,star((v-vec2(1.5,-.395))/.076,7.));t=max(t,star((v-vec2(1.700,-.480))/.072,6.));t=max(t,star((v-vec2(1.590,-.650))/.048,5.));
    return crown(mix(c,white,t),(v-vec2(1.5,-.200))/1.15,fwidth(u.y)*1.5+.002);}
  float s=star((v-vec2(.5,-.75))/.15,7.);s=max(s,star((v-vec2(1.5,-.833))/.072,7.));s=max(s,star((v-vec2(1.25,-.4375))/.072,7.));
  s=max(s,star((v-vec2(1.5,-.167))/.072,7.));s=max(s,star((v-vec2(1.722,-.371))/.072,7.));s=max(s,star((v-vec2(1.6,-.542))/.042,5.));
  return mix(c,white,s);
}
// Bump from a height in metres, by surface gradient (Mikkelsen 2010).
vec3 bump(vec3 n,float h,float k){
  vec3 a=dFdx(vP),b=dFdy(vP);vec3 r1=cross(b,n),r2=cross(n,a);float d=dot(a,r1);
  vec3 g=sign(d)*(dFdx(h)*r1+dFdy(h)*r2);float gl=length(g),gm=abs(d)*.85;if(gl>gm)g*=gm/gl; // no steeper than forty degrees: a jump from one plank or stone to the next is not a cliff
  return normalize(mix(n,normalize(abs(d)*n-g+1e-9*n),k));}
// What sun and years have done to a face, never evenly and never the same twice. who is the person's own skin colour.
// What part of the light skin gives back, red, green and blue: mel, the part of its outer layer that is melanosomes; blood, the part of what
// lies under it that is blood. Light is scattered 46 (wavelength/500)^-1.421 times a cm (Jacques, Phys. Med. Biol. 58, 2013, R37, table 2); blood
// drinks it as Prahl's table has it (omlc.org), pigment and bloodless flesh as J. Biomed. Opt. 25, 2020, 085003, table 1; what comes back out
// is the diffusion term of Jensen and others, 2001. How much blood lies where on a face is judged by eye. Not medical.
vec3 flesh(float mel,float blood){vec3 s=vec3(34.7,40.2,51.),a=vec3(.33,.46,1.02)+vec3(8.92,178.,161.)*blood,w=a/(s+a),r=sqrt(3.*w);return (1.-w)*.675*(1.+exp(-4.33*r))*exp(-r-vec3(6.3,8.89,15.57)*mel);}
void weathered(vec3 who,float near,inout vec3 alb){
  float a=fract(who.r*37.+who.g*11.),b=fract(who.g*53.+who.b*29.),c=fract(who.b*41.+who.r*17.),fair=smoothstep(.12,.45,who.g);vec2 z=vec2(vL.z,vL.y);
  // Most on the forehead, the nose, the cheekbones; a little more on whichever side this person turns to the sun; in patches.
  float az=abs(z.x),met=.75*exp(-pow((z.y-1.698)/.018,2.))+exp(-pow(az/.012,2.)-pow((z.y-1.630)/.022,2.))+.85*exp(-pow((az-.046)/.015,2.)-pow((z.y-1.633)/.012,2.));
  met*=1.+(b-.5)*1.1*sign(z.x)*smoothstep(0.,.02,az);float patchy=smoothstep(.34,.70,fbm(vec2(vL.z*34.+a*50.,vL.y*42.-b*30.))),burn=met*mix(.25,1.,patchy)*(.25+.95*a);
  alb=mix(alb,alb*mix(vec3(.93,.88,.86),vec3(1.02,.80,.74),fair),clamp(burn,0.,1.)*.62);
  float blot=smoothstep(.62,.74,n12(vec2(vL.z*150.+b*40.,vL.y*170.+c*25.)))*met*patchy;alb*=1.-vec3(.16,.24,.30)*blot*step(.55,b)*fair;            // older sun: soft brown patches, on some
  // One, two or three marks, on most people; none on others.
  int many=c<.22?0:c<.52?1:c<.80?2:3;for(int i=0;i<many;i++){float f=float(i)*7.3+c*91.;vec2 at=vec2((h11(f)-.5)*.105,1.568+h11(f+1.7)*.118);float r=mix(.0006,.0015,h11(f+3.1));alb*=1.-vec3(.52,.62,.68)*smoothstep(r,r*.55,length((z-at)*vec2(1.,.9+.3*h11(f+5.))))*(.45+.55*h11(f+4.4));}
  // Freckles, on one fair person in six or so: loose over the nose and the tops of the cheeks, each its own size and strength.
  if(fract(c*7.3+b)>.82){vec2 g=z/.0034,ic=floor(g);float d=exp(-pow(az/.050,2.)-pow((z.y-1.632)/.017,2.));for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){vec2 o=ic+vec2(x,y);float h=h12(o+a*31.);if(h>.62*d)continue;vec2 w=o+vec2(h12(o+3.1),h12(o+8.7));float r=.10+.24*h12(o+5.5);alb*=1.-vec3(.20,.32,.40)*smoothstep(r,r*.3,length(g-w))*(.35+.65*h12(o+1.9))*fair*mix(.4,1.,near);}}
}
void main(){
  if(uPass==0&&hidden(uDepth,gl_FragCoord)){ // whatever the depth pass has shown to be hidden is not worth shading
    if(vM==5||vM==13||vM==19||vM==21||vM==26||vM==27)discard;o=vec4(vC.rgb*.004,1.);return;} // but a hairline between two planks must show the dark inside, not the sky
  if(uPass==1&&vP.y<-.05)discard;
  if(vCov<.04&&vM!=5&&vM!=26)discard; // under a jacket (mesh.vert)
  vec3 V=normalize(uEye.xyz-vP);if(uPass==1)V=normalize(vec3(uEye.x,-uEye.y,uEye.z)-vP);
  bool front=gl_FrontFacing;if(uPass==1)front=!front;if(uWay<0.)front=!front;
  vec3 N=normalize(vN);if(!front)N=-N;
  if(vM==33&&dot(N,V)<.35){vec3 G=cross(dFdx(vP),dFdy(vP));float g=length(G);if(g>1e-12){G*=(dot(G,V)<0.?-1.:1.)/g;N=normalize(mix(G,N,smoothstep(.0,.6,dot(N,G))));}} // where a hood is crumpled its corners say little of how its triangles lie
  if((vM==5||vM==26)&&!uSkin)N=normalize(mix(N,V,smoothstep(0.,.45,vArm))); // a rope thinner than a pixel is lit as a whole, not by whichever of its sides the pixel happens to fall on
  vec3 L=uSun.xyz;vec3 alb=lin(vC);vec4 fin=FINISH[vM]*.001,det=DETAIL[vM]*.001;float rough=fin.x,spec=fin.y,trans=fin.z,metal=fin.w,cavity=1.; // what Capstan says of this material
  float dist=length(uEye.xyz-vP);
  // For a telephone this is made twice, each time without what the other draws: FOLK for whatever has bones, THINGS for the rest.
#ifdef FOLK
  if(false){
#else
  if(vM==0||vM==7){
    // Planked timber: seams, butts, tone from plank to plank, grain.
    vec2 q=vM==0?vec2(vT.x,vT.y/256.):vec2(vL.x*100.,vL.z*7.4);
    float id=floor(q.y);float fw=fwidth(q.y);float far=1.-smoothstep(.15,.7,fw);
    float len=q.x/540.+h11(id+3.);float pid=h12(vec2(id,floor(len)));
    float g=n12(vec2(q.x*.09,q.y*22.))*.6+n12(vec2(q.x*.35,q.y*60.))*.4;
    alb*=mix(1.,(vM==0?.90:.80)+(vM==0?.20:.40)*pid,.75*far)*mix(1.,.80+.40*g,far*.8);
    float seam=line(q.y,.035,max(fw,.02))*far;float butt=line(len,.0016,max(fwidth(len),.001))*far;
    cavity=1.-(vM==0?.30:.5)*max(seam,butt);alb*=cavity;
    if(vM==7&&max(abs(vL.x),abs(vL.z))>60.){ // decking laid in the scene itself: heavy, silvered planks
      vec2 w=mat2(.342,.940,-.940,.342)*vP.xz;q=vec2(w.x*100.,w.y*4.6);id=floor(q.y);fw=fwidth(q.y);far=1.-smoothstep(.15,.7,fw);len=q.x/480.+h11(id+3.);pid=h12(vec2(id,floor(len)));
      float g=n12(vec2(q.x*.05,q.y*26.))*.55+n12(vec2(q.x*.22,q.y*70.))*.45;vec3 grey=mix(vec3(.205,.190,.165),vec3(.300,.255,.190),pid*pid);alb=grey*mix(1.,.62+.72*g,far);
      float gap=line(q.y,.030,max(fw,.012))*far,bt=line(len,.0012,max(fwidth(len),.0008))*far;cavity=1.-.82*max(gap,bt);alb*=cavity;
      vec2 nl=vec2(fract(len*4.)-.5,abs(fract(q.y)-.5)-.27);float nail=1.-smoothstep(.006,.011,length(nl*vec2(1.2,.217)));alb*=1.-.75*nail*far;
      float oil=smoothstep(.56,.80,fbm(vP.xz*.42));alb*=1.-.45*oil;alb*=.84+.30*fbm(vP.xz*.09);
      N=normalize(N+vec3(-.940,0.,.342)*(fract(q.y)-.5)*.07*far);N=bump(N,g*.0022,far*.9);seam=0.;butt=0.;}
    float streak=fbm(vec2(vL.x*1.7,vL.y*.35+vL.z*.2));
    alb*=.70+.52*streak;if(vM==0){float run=fbm(vec2(vL.x*7.,vL.y*.55));alb*=.72+.50*run;alb=mix(alb,alb*vec3(.62,.70,.80),smoothstep(.55,.8,fbm(vL.xy*vec2(.9,2.2)+9.))*.6);}
    rough=vM==0?(vC.r<.25?.64:.44)+.26*streak:.80;
    if(vM==0){float f=fract(q.y)-.5;N=normalize(N+vec3(0,1,0)*f*.05*far);
      // Wet and weed-stained at the waterline.
      float wet=smoothstep(.75,.05,vP.y+.22*n12(vL.xz*2.3));alb*=mix(1.,.45,wet);rough=mix(rough,.16,wet);}
  }else if(vM==2){
    // Solid timber: growth rings about a pith that wanders, cut by the surface, so the grain runs in long
    // lines and opens into arches; knots, open pores, drying checks, and varnish worn thin.
    float th=vT.x*.00153398,y=vT.y*.01;vec2 dir=vec2(cos(th),sin(th));float px=length(fwidth(vP));float id=vC.r*31.+vC.g*17.;
    float far=1.-smoothstep(.004,.03,px),mid=1.-smoothstep(.0012,.007,px),near=1.-smoothstep(.0004,.0022,px);
    vec2 pith=vec2(n12(vec2(y*.42,id)),n12(vec2(y*.37,id+9.)))*.62-.31;vec2 w=dir-pith;w+=(vec2(n12(vec2(dir.x*3.+7.,y*1.1)),n12(vec2(dir.y*3.+3.,y*1.3)))-.5)*.10;
    // A knot now and then: the rings bend round it.
    float cell=floor(y/1.35),kr=h12(vec2(cell,id*3.1)),ka=h12(vec2(cell+5.,id))*6.2832;vec2 kp=vec2(atan(sin(th-ka),cos(th-ka))*.17,(y-(cell+.3+.4*h12(vec2(cell,id+2.)))*1.35)*.62);float kd=length(kp),kz=.017+.012*kr;float kn=step(.45,kr);
    w+=normalize(kp+1e-5)*.085*exp(-kd*kd/(kz*kz*5.))*kn;
    float ring=length(w)*det.x,rf=fract(ring),fw=fwidth(ring);float late=smoothstep(.35,.93,rf)*smoothstep(1.,.955,rf);late=mix(late,.42,smoothstep(.35,.9,fw));
    float tone=n12(vec2(floor(ring)*.73,id)),streak=n12(vec2(dir.x*31.+y*.10,dir.y*31.))*.55+n12(vec2(dir.x*83.,dir.y*83.+y*.22))*.45;
    // Each scale of figure fades only when it is itself too fine to see, so a long spar keeps its grain at a distance.
    float sa=1.-smoothstep(.30,1.1,fwidth(dir.x*31.)+fwidth(dir.y*31.));float broad=n12(vec2(dir.x*5.+y*.05,dir.y*5.+id))*.6+n12(vec2(dir.x*13.+id,dir.y*13.+y*.12))*.4;
    alb*=(1.34-.86*late)*(.80+.38*tone)*mix(1.,1.-det.y*.515+det.y*streak,sa)*(.72+.44*broad);
    float pore=smoothstep(.70,.86,n12(vec2(dir.x*230.+dir.y*190.,y*26.)))*near;alb*=1.-.34*pore;
    float knot=(1.-smoothstep(kz*.75,kz,kd))*kn;alb=mix(alb,alb*vec3(.40,.31,.26)*(.8+.5*sin(kd*900.)*near),knot*mid);
    float c1=n12(vec2(dir.x*9.+1.3*n12(vec2(y*.6,1.)),dir.y*9.+y*.13));float crack=(1.-smoothstep(.0,max(.020,fwidth(c1)*1.6),abs(c1-.5)))*min(.020/max(fwidth(c1)*1.6,1e-4),1.)*smoothstep(.46,.62,n12(vec2(dir.x*2.+dir.y*3.,y*.9+id)))*(1.-knot)*mid;
    float worn=smoothstep(.54,.80,fbm(vec2(dir.x*1.7+dir.y*1.1+id,y*.85)))*far;alb=mix(alb,alb*vec3(1.42,1.40,1.28)+.010,worn*det.z);
    float grime=smoothstep(.45,.85,fbm(vec2(dir.y*2.3+4.,y*.33+id)))*far;alb*=1.-det.w*grime;
    alb*=1.-.86*crack;cavity=1.-.75*crack;rough=mix(rough+.16*streak+.08*late,.66,max(max(worn*.75,crack),grime*.6));N=bump(N,-late*.00020-pore*.00022-crack*.0016,mid*.9);
  }else if(vM==5){
    // Three strands: rounded backs, dark grooves, fine yarns across the lay.
    bool band=vT.y>900.;float ph=band?vT.x*.0061+vL.y*90.:vT.x/128.;float fw=fwidth(ph);float k=1.-smoothstep(.22,.6,fw);
    float f=fract(ph)-.5;float back=sqrt(max(1.-det.x*f*f,0.));float rr=min(vT.y/16.*.001,.02);
    float yarn=sin(ph*44.)*(1.-smoothstep(.01,.04,fw));
    alb*=mix(.86,(.26+.92*back)*(1.+det.z*yarn)*(.8+.4*n12(vec2(ph*1.7,3.))),k);N=bump(N,back*rr*det.y,k*.9);cavity=mix(1.,.45+.55*back,k);if(vC.r>vC.b*2.){rough=.50;alb*=.80+.35*n12(vec2(ph*.31,vT.x*.02));}
  }else if(vM==1){
    vec2 u=vT/65535.;float W=vC.r*25.5,H=vC.g*25.5;float hb=floor(vC.b*255.+.5);bool sq=mod(hb,2.)>.5;float hr=floor(hb*.5)/64.;float Wv=W*mix(hr,1.,u.y);
    if(vC.r<.09){alb=vec3(.16,.15,.11);rough=.9;}
    else{
      vec2 m=vec2(sq?(u.x-.5)*Wv+W:(1.-u.x)*Wv,u.y*H);float fw=fwidth(m.x);
      float cl=m.x/.61;float seam=line(cl,.030,max(fwidth(cl),.004));
      float stitch=line(cl,.05,max(fwidth(cl),.004));
      float tone=h11(floor(cl)*1.7+W);float dirt=fbm(m*.42+W)*.6+fbm(m*2.1)*.4;
      float age=h11(W*3.1+H*7.3);alb=mix(vec3(.80,.775,.715),vec3(.74,.695,.60),age*.7)*(.93+.07*tone)*(.84+.24*dirt); // some of her sails are older than others
      float edge=min(min(u.x,1.-u.x)*Wv,min(m.y,H-m.y));float tab=smoothstep(.13,.11,edge);
      float thick=max(max(seam,tab),0.);
      // Reef bands with their points.
      int nb=W>6.5?(H>9.4?3:2):2;for(int i=1;i<=nb;i++){float y=(H-m.y)-float(i)*.95;if(H<4.||hr<.2||sq)break;thick=max(thick,1.-smoothstep(.07,.09,abs(y)));}
      alb*=1.-.07*stitch-.03*thick;trans=.50*(1.-.36*thick);
      // Creases radiating from the corners under load.
      vec2 c=vec2(1.-u.x,1.-u.y);float an=atan(c.y*H,c.x*Wv);float away=length(c*vec2(Wv,H)),cr=((n12(vec2(an*17.,away*.35+W))-.5)*1.5+(n12(vec2(an*41.,away*.5+H))-.5)*.7)*exp(-away*.30);float pucker=(n12(vec2(cl*2.,m.y*3.1))-.5)*exp(-pow((fract(cl+.5)-.5)/.16,2.));
      float wr=(n12(m*vec2(1.6,.55))-.5)*.34+(n12(m*vec2(5.,2.))-.5)*.10;
      vec3 T=normalize(cross(vec3(0,1,0),N));N=normalize(N+T*(wr*.8+cr*.30)+vec3(0,1,0)*(cr*.12+pucker*.16));rough=.88;
    }
  }else if(vM==30){ // bare aluminium plate: rolled one way, clouded by salt and weather, brighter where it has been rubbed, with a seam here and there
    vec3 a=abs(normalize(cross(dFdx(vL),dFdy(vL))));vec2 q=a.y>.7?vL.xz:a.x>.7?vL.zy:vL.xy;float near=1.-smoothstep(.0008,.006,fwidth(q.x)),cloud=fbm(q*vec2(.9,1.7)),fine=fbm(q*vec2(3.1,9.));
    float roll=n12(vec2(q.x*9.,q.y*900.));alb*=.80+.34*cloud+.08*fine;alb*=mix(1.,.94+.12*roll,near);alb=mix(alb,alb*vec3(.86,.85,.82),smoothstep(.55,.75,fine)*.5);
    rough=clamp(.36+.34*cloud+.08*(roll-.5)*near,.3,.75);metal=.52; // the dull skin that grows on it scatters half the lightN=normalize(N+(vec3(fbm(q*2.3),fbm(q*2.3+7.),fbm(q*2.3+13.))-.5)*.055);
  }else if(vM==29){ // a laminate or polyester sail: panels across it, threads that fan out from its corners, and light through it
    vec2 u=vT/65535.;float seam=line(vL.y/1.35+u.x*.5,.010,max(fwidth(vL.y/1.35+u.x*.5),.002));vec2 c=vec2(1.-u.x,1.-u.y);float an=atan(c.y*3.,c.x),fan=n12(vec2(an*60.,length(c)*2.));
    alb*=.93+.12*fbm(vL.zy*vec2(1.3,.9)+vL.x);alb*=1.-.10*seam;alb*=1.-.07*smoothstep(.45,.8,fan)*(1.-smoothstep(.0,.9,length(c)));trans=dot(vC,vec3(.33))>.3?.42:.10;rough=.46;
    vec3 T=normalize(cross(vec3(0,1,0),N));N=normalize(N+T*(n12(vL.zy*vec2(1.1,.35)+vL.x)-.5)*.10);
  }else if(vM==4){alb=flagArt(floor(vC.b*255.+.5),vT/65535.);}
  else if(vM==3){
    float far=1.-smoothstep(150.,900.,dist);vec2 q=abs(vN.y)>.7?vP.xz:vec2(vP.x+vP.z,vP.y);
    float s=fbm(q*.12)*.5+fbm(vec2(q.x*.9,q.y*.05))*.5;alb*=.62+.62*s;
    float j=max(line(q.y/3.6,.006,fwidth(q.y/3.6)),line(q.x/12.,.002,fwidth(q.x/12.)))*far;alb*=1.-.35*j;
    if(abs(vN.y)<.5&&vP.y<2.6){float g=fbm(q*vec2(1.1,2.3)),run=fbm(vec2(q.x*2.7,q.y*.2));alb*=1.-.5*smoothstep(.50,.72,run);alb=mix(alb,vec3(.026,.032,.018)*(.6+1.1*g),smoothstep(1.10,.60,vP.y+.4*(g-.5)));} // the marks of the tide
    float near=1.-smoothstep(12.,60.,dist);if(near>0.){float pore=n12(q*23.)*.5+n12(q*61.)*.5;alb*=mix(1.,.84+.32*pore,near);
      float ck=abs(fbm(q*.55+3.)-.5);alb*=1.-.35*near*(1.-smoothstep(.0,.006+fwidth(ck),ck))*step(.55,n12(q*.13));
      bool yard_=vN.y>.7&&vP.y<4.&&-vP.z>1340.&&vP.x<1500.&&(vP.x<-420.||-vP.z>2700.); // hardstanding along the river: asphalt with bay lines, tyre marks, oil and patched slabs
      if(yard_){alb=vec3(.085,.084,.082)*(.70+.62*fbm(q*.35))*(.88+.22*n12(q*31.));}
      if(vN.y>.7&&!yard_){vec2 g=q/vec2(1.2,.6);g.x+=.5*mod(floor(g.y),2.);float jt=max(line(g.x,.006,fwidth(g.x)),line(g.y,.012,fwidth(g.y)));alb*=(.90+.2*h12(floor(g)))*(1.-.45*jt*near);}
      N=bump(N,pore*.0016,near*.8);}
    if(vN.y>.7&&vP.y<4.&&-vP.z>1340.&&vP.x<1500.&&(vP.x<-420.||-vP.z>2700.)){float cs=cos(1.687),sn_=sin(1.687);vec2 g=vec2(vP.x*cs+vP.z*sn_,-vP.x*sn_+vP.z*cs);float fw=length(fwidth(g));
      vec3 tar=vec3(.080,.079,.077)*(.66+.70*fbm(vP.xz*.05))*(.86+.3*fbm(vP.xz*.6));alb=tar;
      vec2 b=abs(fract(g/vec2(5.6,2.9))-.5)*vec2(5.6,2.9);float ln=max(1.-smoothstep(.05,.05+fw,2.8-b.x),1.-smoothstep(.04,.04+fw,1.45-b.y))*step(.66,h12(floor(g/vec2(44.8,31.9))))*(1.-smoothstep(.10,.9,fw));alb=mix(alb,vec3(.42,.41,.37),ln*.55*step(.3,n12(g*1.9)));
      float ty=smoothstep(.62,.80,fbm(vec2(g.x*.05,g.y*1.4)));alb*=1.-.38*ty;alb*=1.-.6*smoothstep(.72,.80,fbm(vP.xz*.55+9.));float pat=step(.86,h12(floor(g/vec2(7.,4.))));alb*=1.-.22*pat;rough=.86-.25*smoothstep(.66,.8,fbm(vP.xz*.09));}
    float tide=smoothstep(2.2,.4,vP.y+n12(q*.6));alb=mix(alb,vec3(.045,.05,.032),tide*.85);rough=mix(.82,.35,tide);
  }else if(vM==9){
    if(vC.b<.35){
      float x=(vT.x-1867.)*.01;float a=abs(x);float far=fwidth(a);
      alb=vec3(.045,.046,.048)*(.8+.5*fbm(vP.xz*.5))*(1.+.25*sin(a*1.85)*.3);
      float dash=smoothstep(.0,.02,.27-abs(fract(vP.x/12.)-.3));
      float mk=0.;for(int i=1;i<5;i++)mk=max(mk,(1.-smoothstep(.07,.07+far,abs(a-float(i)*3.4-.2)))*dash);
      mk=max(mk,1.-smoothstep(.07,.07+far,abs(a-.75)));mk=max(mk,1.-smoothstep(.07,.07+far,abs(a-17.4)));
      alb=mix(alb,vec3(.62),mk*.8);rough=.78;
    }else{ // iron and steel sheet: corrugations down the wall or the roof, a joint at every sheet, rain marks, rust at the laps and the foot, and here and there a sheet that lets light in
      vec2 t=abs(vN.y)>.985?vec2(1.,0.):normalize(vec2(-vN.z,vN.x));float u=dot(vP.xz,t),k=1.-smoothstep(.10,.50,fwidth(u)*5.),sheet=floor(u/3.),r=h11(sheet+floor(vC.r*60.)*7.),up=step(.2,vN.y);
      float rib=.5+.5*sin(u*31.4159),dirt=fbm(vec2(u*1.1,(vP.y+vP.z*up)*.09)+r*5.);
      alb*=(.74+.40*dirt)*(.90+.18*r)*mix(1.,.80+.26*rib,k);alb*=1.-.40*line(u/3.,.006,fwidth(u/3.))*(1.-smoothstep(.2,1.,fwidth(u)));
      float ru=smoothstep(.63,.84,fbm(vec2(u*1.7+r*31.,vP.y*(.35+1.4*up)+vP.z*up*.3)));alb=mix(alb,vec3(.125,.052,.022),ru*(.22+.25*step(.8,r)));alb=mix(alb,alb*.55,(1.-up)*smoothstep(3.6,2.4,vP.y)*.6*dirt*1.6);
      alb=mix(alb,vec3(.40,.43,.42),up*step(.90,h11(sheet*3.7+2.))*.6);
      N=normalize(N+vec3(t.x,0.,t.y)*cos(u*31.4159)*-.22*k);rough=.46+.25*ru;}
#endif
  }else if(vM==6){metal=vC.r>.4&&vC.b<.4?1.:.0;rough=metal>.5?.28:.5;}
  else if(vM==8){alb=vec3(.012,.016,.018);}
  else if(vM==10){
    if(abs(vC.r-.549)<.012&&abs(vC.g-.580)<.012){ // naval grey: plates, weld lines, rust weeping from the edges, scuffs
      vec2 q=vec2(abs(vN.y)>.7?vP.x:dot(vP.xz,vec2(.515,-.857)),vP.y);vec2 g=q/vec2(5.4,1.55);g.x+=.5*mod(floor(g.y),2.);float s=max(line(g.x,.0016,fwidth(g.x)),line(g.y,.006,fwidth(g.y)))*(1.-smoothstep(60.,200.,dist));
      alb=vec3(.205,.226,.238)*(.90+.12*h12(floor(g)))*(.80+.36*fbm(q*vec2(.7,.16)))*(1.-.30*s);
      float run=smoothstep(.60,.86,fbm(vec2(q.x*2.6,q.y*.22+4.)))*smoothstep(.0,.55,fract(g.y));alb=mix(alb,vec3(.17,.065,.022),run*.55);
      alb=mix(alb,vec3(.10,.075,.05),smoothstep(1.3,.3,q.y+.4*n12(q*1.4))*.6);N=bump(N,n12(q*vec2(.28,.65))*.010,.5);rough=.42+.2*run;}
    else alb*=.93+.12*fbm(vP.xz*.8+vP.y*.7);}
#ifdef FOLK
  else if(false){
#else
  else if(vM==11){ // ground: scrub, dry grass and roofs too small to resolve
    float a=fbm(vP.xz*.012),b=fbm(vP.xz*.09);alb*=.55+.5*a+.45*b;alb=mix(alb,alb*vec3(1.15,1.02,.8),smoothstep(.4,.7,n12(vP.xz*.004)));rough=.95;
    if(vC.r<.5&&vP.y<130.){ // built-up land: street grid, roofs, gardens, now and then a park
      vec2 q=mat2(.985,-.174,.174,.985)*vP.xz;vec2 cell=q/vec2(17.,26.);vec2 id2=floor(cell),f=fract(cell)-.5;float fw=max(fwidth(cell.x),fwidth(cell.y));float k=1.-smoothstep(.4,1.6,fw);
      float park=smoothstep(.70,.76,n12(q*.0031+4.));float r=h12(id2),e=h12(id2+31.);
      vec3 roof=e<.42?vec3(.185,.098,.074):e<.70?vec3(.16,.17,.18):e<.88?vec3(.34,.34,.33):vec3(.09,.10,.12);
      float in_=step(abs(f.x),.33+.1*r)*step(abs(f.y),.30+.12*e)*step(.10,r);
      vec3 yard=mix(vec3(.065,.085,.035),vec3(.16,.145,.10),n12(q*.21));yard*=.55+.75*n12(q*.55);
      float can=smoothstep(.50,.66,n12(q*.105)*.65+n12(q*.31)*.35);vec3 leaf=vec3(.040,.060,.024)*(.55+.9*n12(q*1.3));
      vec3 mean=mix(vec3(.128,.108,.082),vec3(.050,.066,.030),.42);vec3 town=mix(mean,mix(mix(yard,roof*(.8+.4*step(0.,f.x)),in_),leaf,can*.85),k);
      vec2 st=abs(fract(q/vec2(102.,208.))-.5)*vec2(102.,208.);float sw=length(fwidth(q));float road=max(1.-smoothstep(4.,5.+sw,51.-st.x),1.-smoothstep(4.,5.+sw,104.-st.y));town=mix(town,vec3(.085,.085,.088),road*.85*(1.-smoothstep(8.,40.,sw)));
      alb=mix(town,vec3(.06,.085,.03)*(.6+.8*n12(q*.08)),park);
      float north=-vP.z;bool works=(vP.x<-500.&&vP.x>-2120.&&north>900.)||(vP.x>-2100.&&vP.x<1300.&&north>1250.); // port and refinery land: yards, gravel, rank grass
      if(vP.x>1250.&&vP.x<4700.&&north>3950.&&north<5750.){float w1=fbm(q*.013+7.);vec3 tar=vec3(.072,.071,.070)*(.75+.5*fbm(q*.4)),pave=vec3(.235,.225,.205)*(.8+.35*n12(q*.9)),lawn=vec3(.062,.088,.032)*(.6+.8*n12(q*1.1)); // the city: bitumen, paving and small lawns, not back gardens
        alb=mix(mix(tar,pave,smoothstep(.44,.47,w1)),lawn,smoothstep(.60,.63,w1));alb=mix(alb,vec3(.070),road*.9*(1.-smoothstep(8.,40.,sw)));}
      if(works){float w1=fbm(q*.010+3.),w2=fbm(q*.13);vec3 tar=vec3(.062,.062,.063)*(.65+.8*w2),grit=vec3(.155,.140,.112)*(.6+.8*w2),weed=mix(vec3(.060,.080,.028),vec3(.17,.145,.075),n12(q*.06))*(.5+.9*n12(q*.9));
        alb=mix(mix(tar,grit,smoothstep(.42,.55,w1)),weed,smoothstep(.55,.66,w1));alb=mix(alb,vec3(.075),road*.8*(1.-smoothstep(8.,40.,sw)));}}
    float wet=smoothstep(.7,.1,vP.y);alb*=1.-.5*wet;
  }else if(vM==12){ // façades: three kinds, by the building's own colour; storeys of 3.6 m
    vec2 t=normalize(vec2(-vN.z,vN.x)+1e-5);float x=dot(vP.xz,t),y=vP.y;float key=h12(floor(vC.rg*90.)+vC.b*13.);
    float bay=key<.40?1.5:key<.72?3.:4.5;vec2 q=vec2(x/bay,y/3.6),fw=fwidth(q);float far=1.-smoothstep(.30,1.,max(fw.x,fw.y));
    vec2 f=fract(q)-.5,id=floor(q),c=abs(f);
    float gx=key<.40?.47:key<.72?.36:.485,gy=key<.40?.40:key<.72?.30:.27;
    float win=(1.-smoothstep(gx,gx+fw.x+.004,c.x))*(1.-smoothstep(gy,gy+fw.y+.004,c.y));
    float glass=mix(key<.40?.76:key<.72?.45:.52,win,far);
    float r=h12(id+floor(vC.rg*90.)),mech=step(.94,h11(floor(y/14.4)+vC.b*50.));glass*=1.-.8*mech;
    // Wall: panel joints, rain streaks under the sills, a plinth of grime.
    float panel=max(line(q.x,.008,fw.x),line(q.y,.010,fw.y))*far;float streak=fbm(vec2(x*.9,y*.06));
    alb*=(.80+.34*streak)*(1.-.35*panel)*(.90+.2*h11(floor(x/18.)+vC.r*70.));alb*=mix(.72,1.,smoothstep(0.,9.,y));
    if(key<.40)alb=mix(alb*.55,alb,.35); // spandrel glass and metal
    // Behind the pane: a room, seen in perspective, with blinds drawn to different heights.
    vec3 I=-V;float cx=dot(I.xz,t);vec2 slope=vec2(cx,I.y)/max(abs(dot(I,N)),.12);vec2 in_=f*vec2(bay,3.6)+slope*3.2;
    float room=h12(floor(in_/vec2(bay*2.,3.6)+id*7.));float blind=step(.62-r*.62,f.y)*step(.60,r);
    vec3 inside=mix(vec3(.010,.012,.014),vec3(.075,.066,.052),room*room)*(1.+1.4*smoothstep(1.,1.6,in_.y));inside=mix(inside,vec3(.17,.165,.15),blind*.6*far);
    float lit=step(.93,h12(id+91.))*far;inside+=vec3(.42,.31,.17)*lit*(1.-blind);
    alb=mix(alb,inside,glass);rough=mix(.70,mix(.36,.07,far),glass); // panes a long way off, each hung a little differently, do not make one mirror
    // No two panes hang quite true: the sky breaks up from one to the next.
    vec2 tilt=(vec2(h12(id+3.),h12(id+17.))-.5)*.030*far*glass;N=normalize(N+vec3(t.x,0.,t.y)*tilt.x+vec3(0,1,0)*tilt.y);
  }else if(vM==13){
    if(leafGap(vP,abs(dot(normalize(vN),V)),dist))discard;
    float a=n12(vP.xz*1.7+vP.y*2.1),b=n12(vP.zy*6.1+vP.x*4.);alb*=.42+.75*a+.45*b;alb=mix(alb,alb*vec3(1.35,1.15,.7),b*.5);
    N=normalize(N+(vec3(n12(vP.xy*5.),n12(vP.yz*5.+3.),n12(vP.zx*5.+7.))-.5)*.9);trans=.30;rough=.8;cavity=.55+.45*b;
  }else if(vM==14){ // armour stone: tumbled basalt, weed and wet below the tide mark
    vec2 q=vP.xz+vP.y*vec2(.55,-.35);vec2 id;float e;cells(q*1.75,id,e);float k=1.-smoothstep(.25,1.1,fwidth(q.x)+fwidth(q.y));
    float r=h12(id),g=fbm(q*3.3);float face=smoothstep(.0,.20,e);if(vT.x>.5){face=1.;vec3 fn=normalize(cross(dFdx(vP),dFdy(vP)));N=normalize(mix(N,fn*sign(dot(fn,V)+1e-6),.72));float ga=fbm(vP.xz*2.3+vP.y*1.1),gb=fbm(vP.zy*vec2(2.6,2.9)+vP.x*1.3);g=(ga+gb)*.5;N=bump(N,(ga+gb)*.055+n12(vP.xz*9.+vP.yz*7.)*.008,k);id=floor(vC.rg*400.);r=fract(vC.g*37.);}
    alb=mix(vec3(.105,.098,.084),mix(vec3(.075,.074,.070),vec3(.235,.205,.155),r)*(.62+.75*g),k);alb*=mix(1.,.34+.66*face,k);cavity=mix(1.,.3+.7*face,k);
    vec3 tilt=vec3(h12(id+5.)-.5,.35,h12(id+9.)-.5);N=normalize(mix(N,normalize(N+tilt*(vT.x>.5?.12:1.15)),k));N=bump(N,g*.03+face*.06,k*.7);
    float wet=smoothstep(.75,.05,vP.y+.25*n12(q*.7));alb=mix(alb,vec3(.022,.026,.014)*(1.+g),wet*.8);rough=mix(.88,.22,wet);
#endif
#if !defined(FOLK)&&!defined(THINGS)
  }else if(vM==17&&uSkin&&(int(vC.b*255.+.5)&3)==3){ // evening cloth: which one is in the last bits of green and red (see lib/people/guests)
    int kind=(int(vC.g*255.+.5)&3)+4*(int(vC.r*255.+.5)&3);bool hung=vL.y>1.9;float y=hung?vL.y-2.:vL.y;float th=atan(vL.z,-vL.x),gore=floor(th/(PI/4.)+.5);vec2 q=hung?vec2((th-gore*PI/4.)*length(vL.xz)*(1.+.55*clamp(.90-y,0.,.5))+gore*.371,y):y<1.42?vec2(th*.15,y):vec2(vL.z,y+vL.x*.4);   // a skirt is cut in eight gores, and its print runs straight down each
    float px=length(fwidth(vP)),nr=1.-smoothstep(.0005,.0022,px),md=1.-smoothstep(.0020,.009,px);
    float zip=y>1.30&&!hung?1.:smoothstep(.0008,.0030+px,(PI-abs(atan(vL.z,-vL.x)))*.15);nr*=zip;md*=zip;spec=1.;trans=0.;cavity=1.;
    if(kind==0){ // velvet: the pile swallows light looked straight into, and catches it at the edge
      float pile=fbm(q*vec2(16.,9.)+vL.x*3.);float edge=pow(1.-abs(dot(N,V)),2.6);alb*=.42+.26*pile+1.2*edge;N=bump(N,pile*.0018,md);rough=.95;spec=.4;
    }else if(kind==1){ // satin: long floats of thread, a broad soft light, no hard one
      float slub=n12(vec2(q.x*1400.,q.y*90.));alb*=.90+.14*fbm(q*vec2(26.,7.));alb*=mix(1.,.95+.10*slub,nr);N=bump(N,slub*.00003*nr+fbm(q*vec2(22.,5.)+vL.x*2.)*.0011,.9*zip);rough=.50;metal=.26;alb*=1.05;
    }else if(kind==2){ // sequins: small overlapping discs, each lying a little its own way
      vec2 g=q/vec2(.0050,.0040);g.x+=.5*mod(floor(g.y),2.);vec2 id=floor(g),f=fract(g)-.5;float a=h12(id+1.7),b=h12(id+8.9),r=length(f*vec2(1.,.9)+vec2(0.,.05));float sq=1.-smoothstep(.0012,.0045,px);
      N=normalize(N+(vec3(a,b,h12(id+15.))-.5)*mix(.16,.50,sq));alb*=mix(1.,(.45+.75*smoothstep(.56,.44,r))*(1.-.4*smoothstep(.07,.04,length(f-vec2(0.,.30)))),sq);rough=mix(.42,.24,sq);metal=.75;alb=alb*1.5+.02;
    }else if(kind>=11){ // what is worn with it: 11 polished gold or silver, 12 pearl, 13 a cut stone
      if(kind==11){metal=1.;rough=.17;alb*=1.05;}
      else if(kind==12){float rim=pow(1.-abs(dot(N,V)),2.);alb=mix(alb,vec3(.78,.66,.70),rim*.5);alb=mix(alb,vec3(.70,.78,.74),.15*N.y);rough=.20;}
      else{vec3 k=floor(N*3.2+.5);N=normalize(k+N*.35+1e-4);alb*=.35+1.5*pow(abs(dot(N,V)),3.);rough=.05;spec=1.6;}
    }else if(kind>=8){ // tailoring: 8 worsted, 9 linen, 10 the poplin of a shirt
      float soft_=fbm(vL.zy*vec2(9.,7.)+vL.x*8.),fold=fbm(vL.zy*vec2(24.,15.)-vL.x*17.);
      if(kind==8){float tw=.5+.5*sin((q.x+q.y*1.3)*3900.),hair_=n12(q*vec2(900.,700.));alb*=.95+.09*soft_;alb*=mix(1.,.90+.12*tw+.10*hair_,nr);N=bump(N,soft_*.0022+fold*.0006,.9*zip);rough=.80;spec=.55;}
      else if(kind==9){float w1=n12(vec2(q.x*1100.,q.y*60.)),w2=n12(vec2(q.x*60.,q.y*1100.));alb*=.94+.10*soft_;alb*=mix(1.,.80+.22*w1+.20*w2,1.-smoothstep(.0006,.0026,px));N=bump(N,fold*.0024+soft_*.0024+(w1+w2)*.00005*nr,.9*zip);rough=.90;spec=.4;trans=.06;}
      else{float w=n12(q*2100.);alb*=.97+.05*soft_;alb*=mix(1.,.95+.07*w,nr);N=bump(N,fold*.0011+soft_*.0026,.9*zip);rough=.78;spec=.5;trans=.10;}
    }else{
      float cr=0.;
      if(kind==3||kind==7){ // crepe: matt and heavy, a pebbled face
        if(kind==7){vec2 g=q/.026;g.x+=.5*mod(floor(g.y),2.);alb=mix(alb,vec3(.74,.73,.69),1.-smoothstep(-px*18.,px*18.+.01,length(fract(g)-.5)-.18));}cr=n12(q*1500.)*.6+n12(q*700.+9.)*.4;N=bump(N,cr*.00006*nr+fbm(q*vec2(14.,5.)+vL.x*3.)*.0012,.9*zip);alb*=mix(1.,.86+.26*cr,nr);rough=.86;
      }else{ // light woven viscose and cotton: crinkled across, letting a little light through
        float w1=n12(vec2(q.x*90.,q.y*620.)),w2=n12(vec2(q.x*210.+7.,q.y*1150.)),big=fbm(vec2(q.x*30.,q.y*85.)+vL.x*5.);cr=w1*.6+w2*.4;float deep=kind==4?1.:.30;
        if(kind==5)alb=spray(alb,q,px);if(kind==6)alb=sprig(alb,q*.72,px*.72);
        alb*=mix(1.,1.-.30*deep+.52*deep*cr,1.-smoothstep(.0008,.0034,px));alb*=1.-.10*deep+.20*deep*big;N=bump(N,cr*.00042*deep*(1.-smoothstep(.0008,.0030,px))+big*.0016*deep,.9*zip);rough=.88;trans=hung?.22+.18*smoothstep(.72,.60,y):.10;
      }}
#endif
  }else if(vM==17){ // cloth, skin and hair on people: matt, with a soft fold and weave
    vec3 plain=alb,flat_=N;float a=n12(vL.xy*vec2(17.,9.)+vL.z*13.),b=n12(vL.zy*vec2(61.,37.)+vL.x*29.);alb*=.80+.28*a+.12*b;
    float cn=1.-smoothstep(2.5,11.,dist);vec2 cq=vec2(atan(vL.z,-vL.x)*.16+vL.x*.3,vL.y);float wv=sin(cq.x*3600.)*sin(cq.y*3600.)*(1.-smoothstep(.6,2.2,length(fwidth(cq))*3600.));
    float cr=fbm(vec2(vL.y*26.+vL.x*9.,vL.z*13.+vL.y*7.));float cr2=fbm(vec2(vL.y*60.-vL.z*22.,vL.x*31.+vL.z*18.));alb*=1.-.16*cn*(1.-smoothstep(.30,.5,cr));alb*=1.+.10*wv*cn;
    N=bump(N,(cr*.0036+cr2*.0010)+wv*.00004,.9);cavity=.72+.28*smoothstep(.25,.55,cr);
    if(uSkin&&vL.y<=.115){ // sea boots and shoes: waxed leather on a rubber sole, creased where the foot bends, scuffed at the toe
      float sd=vL.z<0.?-1.:1.,px=length(fwidth(vP)),md=1.-smoothstep(.0015,.008,px),nr=1.-smoothstep(.0006,.0028,px);vec2 q=vec2(vL.x,vL.z-sd*.112);
      if(vL.y<.0235){alb=vec3(.022,.020,.018)*(.8+.5*n12(q*160.));float lug=step(.5,fract(q.x*95.));N=bump(N,lug*.0012,nr);rough=.86;alb+=vec3(.030,.027,.022)*smoothstep(.45,.8,fbm(q*40.));}
      else{
        float grainy=n12(vec2(vL.x,vL.z)*520.+vL.y*380.)*.6+n12(vec2(vL.x,vL.z)*1150.+vL.y*900.)*.4;alb=mix(alb,alb*vec3(1.25,1.02,.82),.5)*(.78+.34*fbm(q*26.+vL.y*31.));alb*=mix(1.,.88+.24*grainy,nr);
        // Creases across the vamp; a toe cap, a counter at the heel and the welt, each with its line of stitching.
        float bend_=exp(-pow((q.x+.085)/.032,2.));float cr3=sin(q.x*430.+4.*n12(q*vec2(30.,60.)));alb*=1.-.30*bend_*smoothstep(.45,.95,cr3)*md;N=bump(N,cr3*.0009*bend_+grainy*.00012,.9);
        float cap=abs(q.x+.150+q.y*q.y*5.),heel=abs(q.x-.030-(vL.y-.05)*.30),welt=abs(vL.y-.0275);
        alb*=1.-.55*(1.-smoothstep(.0007,.0024+px,min(cap,heel)))*md;alb*=1.-.50*(1.-smoothstep(.0008,.0026+px,abs(vL.y-.0245)))*md;
        float dash=smoothstep(.30,.42,abs(fract((q.x+q.y*1.3)*260.)-.5)*2.),dash2=smoothstep(.30,.42,abs(fract(q.y*260.)-.5)*2.);float st=(1.-smoothstep(.0005,.0012+px*.6,welt))*dash;st=max(st,(1.-smoothstep(.0005,.0012+px*.6,abs(min(cap,heel)-.0042)))*dash2);alb=mix(alb,vec3(.33,.24,.13),st*.75*nr);
        float scuff=smoothstep(.50,.78,fbm(vec2(q.x*31.,q.y*47.)+vL.y*60.+sd))*smoothstep(-.10,-.19,q.x);scuff=max(scuff,.6*smoothstep(.58,.82,fbm(q*61.+vL.y*77.)));alb=mix(alb,alb*1.7+vec3(.040,.032,.024),scuff*.45);
        rough=.42+.30*scuff+.08*grainy;spec=1.;trans=0.;cavity=.85;}
    }
    if(uSkin&&vL.y<1.52&&vL.y>.115){ // what the crew wear. vL is the rest pose, so each garment can be laid out on the body
      float y=vL.y,sd=vL.z<0.?-1.:1.;bool hung=(int(vC.b*255.+.5)&3)==2&&(int(vC.g*255.+.5)&3)==3; // a polo cut by the fashions library, tail and all
      bool leg=y<.975&&abs(vL.z)<.235&&!(hung&&y>.70),arm=!leg&&abs(vL.z)>.205&&y>.90&&y<1.38&&vArm>.5; // broad ribs reach as far out as a sleeve, but no arm holds them
      float cz=leg?sd*.106:arm?sd*(.185+(1.43-y)*.38):0.,R=leg?.062:arm?.051:.150,an=atan(vL.z-cz,-vL.x);vec2 g=vec2(an*R,y);float px=length(fwidth(vP));
      float nr=1.-smoothstep(.0007,.0030,px),md=1.-smoothstep(.0025,.011,px);
      // Creases gather where a limb bends and where cloth is tucked in.
      float zone=leg?exp(-pow((y-.50)/.085,2.))+.8*exp(-pow((y-.17)/.05,2.))+.7*exp(-pow((y-.90)/.05,2.)):arm?exp(-pow((y-1.17)/.075,2.))+.5*exp(-pow((y-.99)/.04,2.)):.9*exp(-pow((y-1.05)/.05,2.));
      float fold=fbm(vec2(g.x*11.+sd*5.,y*44.+sin(an*1.3)*1.6));alb*=1.-.26*zone*(1.-smoothstep(.30,.52,fold));N=bump(N,fold*.0075*zone,.9);
      vec3 col=vC;bool blue=col.b>col.r*1.12,vest=!leg&&!arm&&((col.r>.40&&col.g<.16)||(col.b>.24&&col.r<.13&&col.b>col.g*1.5));float lum=dot(col,vec3(.33));
      float side_=abs(an*sd-1.571)*R,front=smoothstep(.02,-.05,vL.x);
      if(leg){
        if(blue){float tw=sin((g.x+g.y)*2618.),fl=n12(g*vec2(900.,420.));alb*=mix(1.,.84+.18*tw+.22*fl,nr);float wear=front*(exp(-pow((y-.74)/.13,2.))+.8*exp(-pow((y-.49)/.07,2.)))*(.5+.8*fbm(g*vec2(30.,12.)));alb=mix(alb,alb*2.1+vec3(.016,.020,.028),clamp(wear*.42,0.,.6));}
        else{float wv2=sin(g.x*3300.)*sin(g.y*3300.);alb*=mix(1.,.94+.16*wv2+.10*n12(g*600.),nr);alb*=.90+.20*fbm(g*vec2(17.,9.));}
        // Outer seam with its two rows of stitching, a turned hem, and a patch pocket behind.
        vec3 thread=blue?vec3(.42,.27,.11):alb*1.7;float dash=smoothstep(.30,.42,abs(fract(y*230.)-.5)*2.);
        float seam=1.-smoothstep(.0008,.0024+px,side_);alb*=1.-.45*seam*md;float st=(1.-smoothstep(.0005,.0012+px*.6,abs(side_-.0052)))*dash*nr;
        float hem=abs(y-.150);st=max(st,(1.-smoothstep(.0005,.0012+px*.6,hem))*smoothstep(.30,.42,abs(fract(g.x*230.)-.5)*2.)*nr);alb*=1.-.35*(1.-smoothstep(.001,.003+px,abs(y-.128)))*md;
        if(vL.x>.02){vec2 q=vec2(vL.z-sd*.088,y-.862);float b=max(abs(q.x)-.060,max(q.y-.066,-q.y-.070+abs(q.x)*.30));alb*=1.-.40*(1.-smoothstep(.0008,.0026+px,abs(b)))*md;st=max(st,(1.-smoothstep(.0005,.0012+px*.6,abs(b+.0045)))*smoothstep(.30,.42,abs(fract((q.x+q.y)*230.)-.5)*2.)*nr);N=bump(N,smoothstep(.001,-.002,b)*.0010,md);}
        alb=mix(alb,thread,st*.75);
      }else if(vest){ // nylon over foam: a slight sheen, channels sewn across
        float ch=abs(fract(y/.074)-.5)*2.;alb*=.90+.16*ch;alb*=1.-.45*(smoothstep(.93,.985,ch))*md;N=bump(N,sqrt(max(1.-ch*ch,0.))*.0060,.9);alb*=mix(1.,.93+.10*sin(g.x*4200.)*sin(g.y*4200.),nr);rough=.52;trans=0.;
      }else if((int(vC.b*255.+.5)&3)==1){ // a cotton T-shirt: fine rows, soft folds from the shoulder, a doubled hem
        alb*=mix(1.,.93+.10*sin(g.x*3900.)*(.6+.4*sin(g.y*2600.)),nr);float pull=exp(-pow((y-1.33)/.05,2.))*smoothstep(.10,.17,abs(vL.z)),hang=fbm(vec2(vL.z*9.+vL.x*5.,y*3.1+vL.x*4.)),crease=fbm(vec2(vL.z*7.*sd+y*24.,vL.x*17.-y*9.+vL.z*sd*22.));N=bump(N,hang*.010+crease*.006*(pull+.6*exp(-pow((y-1.02)/.05,2.))),.9);alb*=.95+.08*hang;rough=.86;
      }else if(hung){ // the crew's own polo: its collar, placket, buttons and edges are sewn, so only the knit and the folds are added here
        alb=plain;N=flat_;float up=1.-smoothstep(1.22,1.34,y),w=abs(vL.z);vec2 k=g/vec2(.0021,.0018);k.x+=.5*mod(floor(k.y),2.);float cell=smoothstep(.16,.44,length(fract(k)-.5)),knit=1.-smoothstep(.00035,.0011,px);
        // It hangs in soft flutes from the chest, is drawn from the armpit towards the far hip, and crumples where the body bends.
        float flute=n12(vec2(vL.x*21.+y*1.7,vL.z*23.-y*1.3)),drag=n12(vec2((y-w*1.15)*21.+sd*4.,(y+w)*3.4+vL.x*9.)),bent=n12(vec2(y*27.+vL.z*7.+vL.x*5.,vL.x*11.-vL.z*9.));
        float pit=smoothstep(.05,.13,w)*smoothstep(1.08,1.22,y)*smoothstep(1.42,1.36,y),waist=exp(-pow((y-1.07)/.055,2.));
        float h=arm?n12(vec2(sin(an)*1.3+sd*5.,y*26.+cos(an)*1.1))*.0060:flute*.026*up+drag*.0095*pit+bent*.0065*waist;
        N=bump(N,h,1.);N=bump(N,cell*.00022,knit);alb*=mix(1.,.84+.18*cell,knit);cavity=mix(1.,.80+.24*(arm?h/.006:mix(mix(flute,bent,waist),drag,pit)),.75);
        alb+=alb*.22*pow(1.-abs(dot(N,V)),2.5);rough=.92;spec=.35;trans=.06; // the loose fibres of cotton catch the light at the edges
      }else if((int(vC.b*255.+.5)&3)==2){ // a polo: honeycomb pique, a placket to the third button. The crew's is tipped in gold and white
        bool crew=(int(vC.g*255.+.5)&3)==1;
        vec2 k=g/vec2(.0021,.0018);k.x+=.5*mod(floor(k.y),2.);vec2 f=fract(k)-.5;float cell=smoothstep(.16,.44,length(f));alb*=mix(1.,.80+.24*cell,nr);N=bump(N,cell*.00030*nr,1.);float hang=fbm(vec2(vL.z*9.+vL.x*5.,y*3.1+vL.x*4.)+4.);N=bump(N,hang*.010,.9);alb*=.95+.08*hang;
        if(!arm&&vL.x<0.&&y>1.355){float pl=abs(abs(vL.z)-.0165);alb*=1.-.45*(1.-smoothstep(.0006,.0022+px,pl))*md;float bt=min(min(abs(y-1.448),abs(y-1.410)),abs(y-1.372));alb=mix(alb,crew?vec3(.03,.032,.05):vec3(.62,.60,.54),(1.-smoothstep(.0050,.0058+px,length(vec2(vL.z,bt))))*md);
          if(crew)alb=mix(alb,vec3(.58,.36,.035),1.-smoothstep(.0012,.0017+px*.6,abs(vL.z-.0165)));}rough=.82;
        if(crew){vec3 gilt=vec3(.58,.36,.035),pale=vec3(.55,.50,.40);
          if(arm){alb=mix(alb,gilt,1.-smoothstep(.0019,.0024+px*.6,abs(y-1.2468)));alb=mix(alb,pale,1.-smoothstep(.0008,.0012+px*.6,abs(y-1.2520)));}
          else if(y>1.44&&int(vT.x+.5)==257&&vT.y>100.){float v=vT.y/65535.,w=fwidth(v);alb=mix(alb,gilt,1.-smoothstep(.055,.065+w*.6,abs(v-.86)));alb=mix(alb,pale,1.-smoothstep(.024,.030+w*.6,abs(v-.70)));}}
      }else if(lum>.52||(blue&&lum<.24)){ // a knitted jersey: columns of little Vs, ribbed at the hem and cuffs
        float kn=1.-smoothstep(.0013,.0050,px);bool rib=arm?y<.985:y<1.075;vec2 k=vec2(g.x/.0078,y/.0060);float f=fract(k.x)-.5,v=abs(f);float ph=fract(k.y+v*1.5);float h=sqrt(max(1.-pow(ph*2.-1.,2.),0.))*(1.-smoothstep(.30,.50,abs(v-.25)*2.));
        float cable=.5+.5*cos(g.x/.052*6.283);float ribs=rib?.5+.5*cos(k.x*3.1416):cable*.6+.4;alb*=mix(.92,(.50+.62*h)*(.72+.30*ribs),kn);N=bump(N,h*.0013*kn+ribs*(rib?.0030:.0042),.9);
        alb+=alb*.35*pow(1.-abs(dot(N,V)),2.);
      }else if(col.r<.62){ // brushed cotton in a quiet check, with seams at the side and the sleeve
        vec2 c=g/vec2(.062,.062);float a1=smoothstep(.46,.50,abs(fract(c.x)-.5)*1.)+step(.25,abs(fract(c.x)-.5)),b1=step(.25,abs(fract(c.y)-.5));float l1=max(line(c.x+.12,.022,fwidth(c.x)),line(c.y+.12,.022,fwidth(c.y)));
        alb*=.62+.24*min(a1,1.)+.24*b1;alb=mix(alb,alb*1.4+vec3(.050,.045,.032),l1*.55*md);alb*=mix(1.,.90+.12*sin((g.x+g.y)*2300.)+.10*n12(g*800.),nr);alb*=1.-.35*(1.-smoothstep(.0008,.0026+px,side_))*md;
      }else{alb*=mix(1.,.93+.12*sin(g.x*3600.)*sin(g.y*3600.),nr);alb*=1.-.30*(1.-smoothstep(.0008,.0026+px,side_))*md;rough=.80;}
    }
#ifndef FOLK
  }else if(vM==28){ // the sawn end of a timber: rings about an off-centre heart, checks running out from it, darker than the sides
    vec2 q=(vT-30000.)*.0001;float px=length(fwidth(q)),id=vC.r*31.+vC.g*17.;vec2 h=q-(vec2(h11(id),h11(id+4.))-.5)*.035;h+=(vec2(n12(q*21.+id),n12(q*21.+id+9.))-.5)*.010;
    float an=atan(h.y,h.x),r=length(h);float ring=r/(det.x*.001)+n12(vec2(an*2.,id))*1.2,rf=fract(ring),fw=fwidth(ring);float late=smoothstep(.30,.92,rf)*smoothstep(1.,.95,rf);late=mix(late,.42,smoothstep(.4,1.1,fw));
    float mid=1.-smoothstep(.003,.012,px);alb*=.74*mix(1.,1.34-det.y*late,mid)*(.86+.24*n12(vec2(floor(ring)*.7,id)));alb*=mix(1.,.80+.36*n12(q*900.),1.-smoothstep(.0004,.002,px));
    alb*=mix(.70,1.,smoothstep(.0,.05,r));float ck=abs(fract(an*1.114+h11(id+7.)+n12(vec2(r*60.,id))*.05)-.5)*r*.9;float len=n12(vec2(floor(an*1.114+h11(id+7.)+.0)*3.1,id))*.16+.02;
    float crack=(1.-smoothstep(.0004,.0012+px,ck))*smoothstep(len,len*.5,r)*mid;alb*=1.-det.z*crack;cavity=1.-.5*crack;N=bump(N,-crack*.0014-late*.00018,mid);
  }else if(vM==27){ // one engraved stroke: its true shape is in the coordinates, in hundredths of a millimetre
    vec2 q=(vT-30000.)*.01;float L=vC.g*51.,hw=vC.r*2.55;float d=length(vec2(q.x-clamp(q.x,0.,L),q.y))-hw;gCov=clamp(.5-d/max(fwidth(d),.001),0.,1.);
    alb=vec3(.030,.020,.012);
  }else if(vM==26){ // braided polyester: twelve plaits of three yarns crossing over and under. Matt, a little furred, dusty with use
    float al=vT.x*.001,t=vT.y/65535.;vec2 g=vec2(t*det.x,al*det.y);float fw=max(fwidth(g.x),fwidth(g.y));float k=1.-smoothstep(.22,.75,fw);
    g.y+=(n12(vec2(al*9.,t*3.))-.5)*.35;float p=g.x+g.y,q=g.x-g.y;vec2 f=fract(vec2(p,q))-.5,id=floor(vec2(p,q));bool over=mod(id.x+id.y,2.)<.5;float u=over?f.x:f.y,w=over?f.y:f.x;
    // The plait on top is a flat ribbon that dives at either end; within it lie three round yarns, each of fine filaments.
    float dive=1.-smoothstep(.18,.52,abs(w)),edge=1.-smoothstep(.36,.50,abs(u));float y3=fract(u*det.z+.5)-.5;float yn=sqrt(max(1.-3.4*y3*y3,0.));
    float h=dive*edge*(.62+.38*yn);float fil=n12(vec2(u*70.,w*7.+h12(id)*40.));float tone=.82+.36*h12(id+3.);
    vec3 base=vec3(.0165,.0170,.0185);vec3 near_=base*(.10+1.25*h)*(.70+.60*fil)*tone;alb=mix(base*.82,near_,k);
    // Salt and dust catch on the crowns, and stray filaments lighten the outline.
    float worn=smoothstep(.40,.80,fbm(vec2(al*2.3,t*2.)+7.));alb+=vec3(1.,.97,.91)*det.w*(.2+worn)*mix(.55,h*fil*1.3,k);float graze=1.-abs(dot(N,V));alb+=vec3(.011)*pow(graze,3.)*(.5+fil);
    N=bump(N,h*.0030+yn*.0004,k*.95);cavity=mix(.85,.22+.78*h,k);
  }else if(vM==25){ // cast and turned brass, cleaned by hand: bright where the rag reaches, brown where it does not
    vec2 q=vT*.01;float ang=vT.x*.05,y=vT.y;float near=1.-smoothstep(3.,14.,dist);
    float blot=fbm(vP.xz*0.+vec2(ang*.21,y*.021)+vec2(3.,7.)),fine=n12(vec2(ang*2.3,y*.9)),rubbed=fbm(vec2(ang*.9,y*.05)+11.);
    // Tarnish gathers under the crown and above the lip; the shoulder and the lip itself stay bright.
    float brown=clamp(smoothstep(110.,10.,y)*.55+smoothstep(.46,.72,blot)*.55+smoothstep(250.,300.,y)*.15,0.,1.);
    alb=mix(vec3(.82,.54,.20),vec3(.34,.175,.060),brown*det.x)*(.90+.16*rubbed);alb=mix(alb,vec3(.10,.16,.12),smoothstep(.74,.9,fbm(vec2(ang*.6,y*.06)+31.))*smoothstep(50.,0.,y)*.5);
rough=rough+.20*brown+.06*rubbed+.03*fine;N=bump(N,blot*.0010+rubbed*.0005,near*.8);
    // Pairs of raised lines above and below the name.
    float li=min(min(abs(y-108.),abs(y-118.)),min(abs(y-226.),abs(y-236.)));N=bump(N,smoothstep(4.,1.,li)*.0016,near);cavity=1.-.25*smoothstep(3.,5.,li)*smoothstep(8.,5.,li)*near;
  }else if(vM==24){ // a container: pressed sides, doors at the end, a frame, dents, rust and road dirt
    vec2 q=vT*.01;bool end=vT.x>15000.,top=vT.y>25000.;if(end)q.x-=200.;if(top)q.y-=300.;float W=end||top&&false?2.438:12.19,H=2.59;float far=1.-smoothstep(.05,.40,fwidth(q.x)*3.6),id=h12(floor(vL.xz*.08)+floor(vL.y*.38)*3.1);
    float rib=0.;if(!end){float f=abs(fract(q.x*3.6)-.5)*2.;rib=smoothstep(.28,.42,f)-smoothstep(.62,.99,f)*0.;}
    float fr=max(max(1.-smoothstep(.10,.13,q.x),1.-smoothstep(.10,.13,W-q.x)),max(1.-smoothstep(.10,.14,top?q.y:q.y),1.-smoothstep(.08,.12,(top?2.438:H)-q.y)));
    if(end){float bar=0.;for(int i=0;i<4;i++){float x=.42+float(i)*.53;bar=max(bar,1.-smoothstep(.018,.030,abs(q.x-x)));}alb=mix(alb,vec3(.30),bar*.7*far);alb*=1.-.6*far*(1.-smoothstep(.006,.016,abs(q.x-1.219)));}
    alb*=mix(1.,.80+.22*rib,far*(1.-fr));float dirt=fbm(vL.xy*vec2(.5,1.3)+id*9.);alb*=.74+.42*dirt;alb=mix(alb,vec3(dot(alb,vec3(.33))),.16+.20*id);
    float ru=smoothstep(.62,.82,fbm(vec2(q.x*1.9+id*40.,q.y*2.7)))*(.35+.65*fr);alb=mix(alb,vec3(.115,.045,.018),ru*.75);rough=.52+.25*ru;cavity=mix(1.,.72+.28*rib,far*(1.-fr));
    // A plain pale number panel, too small to read, as every box carries.
    if(!top){vec2 p=q-vec2(end?1.62:11.2,2.18);float t=(1.-smoothstep(.0,.02,max(abs(p.x)-(end?.42:.62),abs(p.y)-.09)))*step(.45,n12(vec2(q.x*26.,floor(q.y*9.))));alb=mix(alb,vec3(.62),t*.7*far);}
    N=bump(N,rib*.020,far*.8*(1.-fr));
  }else if(vM==23){ // painted ship's steel: plates, welds, frames showing through, streaks from the scuppers
    vec2 q=vT*.01;float far=1.-smoothstep(.02,.22,fwidth(q.x)+fwidth(q.y));vec2 g=q/vec2(11.5,2.6);g.x+=.5*mod(floor(g.y),2.);float s=max(line(g.x,.0012,fwidth(g.x)),line(g.y,.005,fwidth(g.y)))*far;
    alb*=(.93+.10*h12(floor(g)))*(1.-.22*s);float fade=fbm(q*vec2(.05,.35));alb*=.80+.34*fade;alb=mix(alb,vec3(dot(alb,vec3(.33)))*1.15,.12+.16*fade);
    float src=h11(floor(q.x/3.1)+3.),sx=fract(q.x/3.1)-.5-(src-.5)*.6,len2=2.+9.*h11(floor(q.x/3.1)+17.),top=12.6-3.*step(.7,src),dn=(top-vL.y)/len2;float run=step(.72,h11(floor(q.x/3.1)+41.))*step(0.,dn)*exp(-dn*2.2)*exp(-pow(sx*3.1/(.10+.16*dn),2.))*(.4+.9*n12(vec2(q.x*9.,q.y*.5)));run=max(run,.5*smoothstep(.66,.9,fbm(vec2(q.x*2.9,q.y*.13+3.)))*(1.-smoothstep(5.,9.,vL.y)));alb=mix(alb,vec3(.095,.040,.018),clamp(run,0.,1.)*.62);
    if(vL.y<1.6){float wd=smoothstep(1.3,.1,vL.y+.35*n12(q*.9));alb=mix(alb,vec3(.045,.05,.032),wd*.7);}
    float scar=smoothstep(.70,.80,fbm(vec2(q.x*.12,q.y*2.1)))*step(2.,vL.y)*step(vL.y,8.);alb=mix(alb,alb*.55+vec3(.02),scar*.5);
    rough=.38+.25*run;N=bump(N,(n12(q*vec2(.42,.55))*.9+n12(q*vec2(1.35,.4))*.3)*.013,far*.7);
  }else if(vM==22||vM==31){ // one plank: flat-sawn grain along it, wear at its edges, caulking beside it, fastenings through it
    float a=vT.y/65535.,w=fwidth(a),far=1.-smoothstep(.10,.55,w),mid=1.-smoothstep(.02,.16,w),near=1.-smoothstep(.004,.030,w);float along=vT.x*.01,id=fract(vC.r*61.+vC.g*37.+vC.b*23.);
    // Rings cut on the flat: long arches down the middle, straight lines towards the edges.
    float c=(a-.5)*.15,heart=.045+.05*id,rise=(n12(vec2(along*.31,id*57.))-.5)*.10+(n12(vec2(along*1.1,id*31.+4.))-.5)*.020;float dep=heart+rise;float ring=sqrt(c*c+dep*dep)*det.x+n12(vec2(along*3.,a*6.+id*9.))*.5;
    float rf=fract(ring),fw=fwidth(ring);float late=smoothstep(.30,.92,rf)*smoothstep(1.,.95,rf);late=mix(late,.42,smoothstep(.4,1.,fw));
    float fibre=n12(vec2(along*3.1,a*46.+id*90.))*.6+n12(vec2(along*9.,a*130.+id*50.))*.4;alb*=mix(1.,(1.22-det.y*late)*(.80+.40*fibre),mid);
    float pale=smoothstep(.50,.78,fbm(vec2(along*.7+id*40.,a*1.3+vL.y*.8)));bool deck=abs(vN.y)>.8&&vL.y>.6;bool gloss=vC.r>det.w;
    if(deck){alb=mix(alb,vec3(dot(alb,vec3(.4)))*vec3(1.10,1.02,.90)*1.05,.45+.3*pale);rough=.80;}
    else{alb=mix(alb,alb*vec3(1.35,1.30,1.22)+.006,pale*.40);rough=(gloss?.30:rough)+.22*pale;
      float run=fbm(vec2(vL.x*5.,vL.y*.5));alb*=.80+.34*run;}
    // Worn arrises, then the seam itself.
    float ed=min(a,1.-a);alb*=1.+(deck?.22:.08)*near*smoothstep(.135,.095,ed)*smoothstep(.055,.095,ed);float seam=deck?1.-smoothstep(.035,.035+max(.05,w*1.4),ed):(1.-smoothstep(.012,.012+max(.022,w*1.2),ed))*min(.034/max(w,.02),1.); // a side is payed almost flush: a hairline, and from afar next to nothing
    alb=mix(alb,deck?vec3(.012,.011,.010):alb*.24,seam*mix(.35,1.,far));cavity=1.-.72*seam;rough=mix(rough,.55,seam);
    // Pairs of fastenings at every frame, bunged with timber across the grain.
    float fr=along/.46,fc=(fract(fr)-.5)*.46;float fy=(abs(a-.5)-.24)*.15;float r=length(vec2(fc,fy+(mod(floor(fr),2.)<.5?.004:-.004)));float bung=1.-smoothstep(.0085,.0105,r);float ringd=exp(-pow((r-.0095)/.0014,2.));
    alb=mix(alb,alb*(.74+.4*n12(vec2(along*160.,floor(fr)))),bung*near);alb*=1.-.5*ringd*near;
    float ck=n12(vec2(along*1.3+id*70.,a*9.));float crack=(1.-smoothstep(.0,max(.018,fwidth(ck)*1.6),abs(ck-.5)))*min(.018/max(fwidth(ck)*1.6,1e-4),1.)*smoothstep(.60,.72,n12(vec2(along*.9,id*88.+a*3.)))*mid*(1.-seam);alb*=1.-.75*crack;cavity*=1.-.5*crack;
    if(!deck){float wet=smoothstep(.62,.05,vP.y+.18*n12(vL.xz*2.3));alb*=mix(1.,.42,wet);rough=mix(rough,.14,wet);float weed=smoothstep(.30,.02,vP.y+.10*n12(vL.xz*7.));alb=mix(alb,vec3(.020,.028,.012),weed*.6);
      float salt=smoothstep(.55,.85,fbm(vL.xy*vec2(1.1,2.7)+4.))*smoothstep(2.4,.7,vP.y);alb=mix(alb,vec3(.30,.29,.27),salt*.10);}
    // Years at sea on oiled timber, outside only: hardly two planks quite alike, silver where sun and rain reach it, runs
    // below whatever is bolted on, iron weeping from the fastenings, old oil gone black low down, and the salt of the last passage.
    if(!deck&&vC.r>vC.g*1.35&&vC.r<.45&&dot(vN.xz,vP.xz-uShip.xy)>0.&&vL.y<4.6){
      float h=vP.y,up=smoothstep(.7,2.6,h),old=h11(id*91.+3.),cloud=fbm(vL.xy*vec2(.55,1.1)+id*3.),fleck=fbm(vL.xy*vec2(5.,9.));
      vec3 dark=alb*vec3(.44,.52,.58);alb=mix(alb,dark,.24+.14*(old-.5));
      float grey=dot(alb,vec3(.33)),silver=clamp((.20+.75*up)*smoothstep(.36,.72,cloud*.95+old*.10)*(.55+.75*fleck),0.,1.);alb=mix(alb,vec3(grey)*vec3(1.45,1.22,1.05)+.006,silver*.34);
      alb*=mix(.70,1.,smoothstep(.25,1.5,h+.35*(cloud-.5)));                                                                     // blackened towards the water
      float lane=vL.x*1.35+.12*n12(vec2(vL.x*3.,h*.8)),cell=floor(lane),off_=fract(lane)-.3-.4*h11(cell+7.),from=1.5+1.7*h11(cell+19.),fall=(from-h)/(.5+1.3*h11(cell+31.));
      float run2=step(.35,h11(cell+43.))*smoothstep(0.,.06,fall)*exp(-fall*1.7)*exp(-pow(off_/(.045+.05*max(fall,0.)),2.))*(.5+.9*n12(vec2(vL.x*38.,h*1.2)));alb=mix(alb,mix(vec3(.012,.009,.008),vec3(.115,.105,.090),step(.68,h11(cell+57.))),clamp(run2,0.,1.)*.80);
      float weep=step(.62,h11(floor(fr)*7.+id*53.))*exp(-pow(fc/.012,2.))*smoothstep(.5,.0,a)*(1.-seam);alb=mix(alb,vec3(.075,.026,.010),weep*.55*mid);      // rust below a fastening
      float scrape=smoothstep(.70,.80,fbm(vec2(vL.x*.8,h*13.)))*smoothstep(.9,1.4,h)*smoothstep(2.7,2.0,h);alb=mix(alb,alb*1.7+vec3(.018,.013,.009),scrape*.45);  // where fenders and quays have rubbed
      float tide=h-.62-.10*n12(vL.xz*1.7)-.05*n12(vL.xz*9.);alb=mix(alb,vec3(.24,.23,.21),exp(-pow(tide/.055,2.))*(.30+.4*fleck)*.55);
      rough=mix(rough,.86,.45+.5*silver);cavity*=1.-.25*clamp(run2,0.,1.);}
    N=bump(N,-late*.00022*(gloss?.5:1.)-crack*.0014-bung*.0002+fibre*.00012,mid*.9);
    if(vM==31){ // Years at sea. Everything here is in the ship's own axes, and heights follow the sheer that lib/ships/first_rate gives her.
      float x=vL.x,sx=(x-2.)/30.,h=vL.y-(x<2.?.70:1.55)*sx*sx*clamp((vL.y+3.5)/3.5,0.,1.),lum=dot(alb,vec3(.3,.6,.1)),n1=fbm(vL.xy*vec2(.8,1.9)+3.),n2=fbm(vL.xy*vec2(6.,9.)),fr2=1.-smoothstep(.02,.10,length(fwidth(vP)));
      float thin=fbm(vec2(x*8.,h*.42)),fine=mix(.5,n12(vec2(x*31.,h*1.1)),fr2);
      if(h>-.10){
        bool pale_=vC.r>.4;
        // Paint chalks in the sun, unevenly, and is worn to the wood along the plank edges.
        alb=mix(alb,pale_?vec3(lum)*vec3(1.12,1.05,.90):vec3(.052,.050,.046),(.22+.50*smoothstep(.35,.75,n1))*(pale_?.52:.75));if(pale_)alb*=1.10;
        alb=mix(alb,vec3(.105,.082,.058)*(.7+.6*fibre),smoothstep(.60,.80,n2*.55+n1*.45+.22*(1.-smoothstep(.05,.16,ed)))*.55);
        // What runs down her: from the sills of three tiers of ports, the channels, and the scuppers.
        float run2=0.,rust=0.,soot=0.;for(int i=0;i<3;i++){float c=i==0?2.05:i==1?4.25:6.5,o=i==0?23.3:i==1?21.6:23.5,px=(fract((x+o)/3.4+.5)-.5)*3.4,d=c-.45-h,long_=.55+1.5*n12(vec2(floor(x*9.),float(i)*7.));
          float under=step(0.,d)*exp(-max(d,0.)/long_);run2+=under*smoothstep(.75,.25,abs(px))*smoothstep(.40,.66,thin*.6+fine*.4);
          rust+=step(-.95,d)*exp(-max(d,0.)/(.35+.7*long_))*exp(-pow((abs(px)-.40)/.055,2.))*smoothstep(.30,.60,fine)*.9;
          soot+=exp(-dot(vec2(px*.95,(h-c-.18)*1.05),vec2(px*.95,(h-c-.18)*1.05))*1.5);}
        float ch=7.33-h,sh_=(smoothstep(-20.6,-19.8,x)*smoothstep(-12.6,-13.4,x)+smoothstep(3.,3.8,x)*smoothstep(12.2,11.4,x)+smoothstep(18.6,19.4,x)*smoothstep(26.,25.2,x));
        rust+=sh_*step(0.,ch)*exp(-ch/1.6)*smoothstep(.52,.74,thin*.45+fine*.55);
        alb*=1.-.55*clamp(run2,0.,1.);alb=mix(alb,alb*vec3(.34,.32,.32),clamp(soot*(.55+.5*n2),0.,1.)*.72);
        alb=mix(alb,vec3(.155,.052,.016)*(.6+.9*fine),clamp(rust,0.,1.)*.72);
        // Salt dries white above the water; weed grows at it.
        float line2=h+.35*n12(vec2(x*.7,2.))-.17;float salt2=smoothstep(.15,.45,line2)*smoothstep(1.9,.5,line2)*smoothstep(.38,.70,fbm(vL.xy*vec2(1.7,3.9)+7.));alb=mix(alb,vec3(.33,.33,.31),salt2*.42);
        float weed2=smoothstep(.34,.05,line2+.12*n2);alb=mix(alb,vec3(.028,.046,.017)*(.6+.8*n2),weed2*.85);rough=mix(mix(.62,.86,n1),.30,weed2);
      }else{ // Copper sheets, 1.2 m by .35, lapped and nailed: brown where the water scours them, green where it does not.
        vec2 q=vec2(x/1.22+.5*mod(floor(h/.36),2.),h/.36);vec2 g=fract(q);float lap=min(min(g.x,1.-g.x)*1.22,min(g.y,1.-g.y)*.36);float each=h12(floor(q));float green=smoothstep(.30,.72,n1*.6+n2*.3+each*.25);
        alb=mix(vec3(.23,.105,.055)*(.55+.6*each),vec3(.085,.215,.165)*(.7+.5*n2),green);alb*=mix(1.,.5,(1.-smoothstep(.004,.018,lap))*fr2);metal=.30*(1.-green);rough=mix(.42,.80,green);float wet=smoothstep(.3,-.1,vP.y);rough=mix(rough,.20,wet*.7);}
    }
#endif
#ifndef THINGS
  }else if(vM==20&&uSkin&&vL.y>1.505&&(int(vT.x+.5)&3855)==514&&((int(vT.x+.5)>>4)&15)>0&&((int(vT.x+.5)>>4)&15)!=3){ // the parts of a head that are not its skin: lib/people/face names them
    int hk=int(vT.x+.5),what=(hk>>4)&15;float st=float(hk>>12),v=vT.y/65535.,id=fract(vC.r*37.+vC.g*11.),sd=sign(vL.z);
    if(what==1){ // an eye: white, iris and pupil, turned to where it looks. The iris lies behind a clear dome, so it shifts as you pass and is lit from the far side
      vec3 q=vec3(vL.x+.0714,vL.y-1.6510,abs(vL.z)-.0290-st*.0004);float look=.10*sin(floor(uEye.w*.37+id*9.)*2.4),tip=.05*sin(floor(uEye.w*.29+id*5.)*3.1)-.03;vec3 d=normalize(q),f=normalize(vec3(-1.,tip,look*sd));
      vec3 e1=normalize(cross(f,vec3(0.,1.,0.))),e2=cross(e1,f);vec2 ic=vec2(dot(d,e1),dot(d,e2));float ir=length(ic),px=max(fwidth(ir),1e-4);
      float an=atan(ic.y,ic.x),vein=smoothstep(.60,.80,fbm(vec2(an*5.+id*20.,ir*4.)))*smoothstep(.45,.85,ir);
      vec3 white=mix(vec3(.40,.36,.33),vec3(.42,.24,.20),.28*smoothstep(.55,.95,ir)+.28*vein);
      vec3 irs=id<.62?mix(vec3(.075,.036,.016),vec3(.15,.085,.036),fract(id*9.)):id<.82?vec3(.115,.165,.205):vec3(.074,.068,.040);
      if(vC.g<.42)irs=mix(vec3(.030,.014,.007),vec3(.070,.034,.016),fract(id*9.));
      float fib=n12(vec2(an*17.,ir*9.+id*7.))*.6+n12(vec2(an*41.,ir*16.))*.4,R0=.478,pup=.165+.03*fract(id*5.);irs*=.45+1.05*fib;irs*=1.+.55*exp(-pow((ir-pup-.07)/.045,2.));
      irs*=.70+.9*max(dot(normalize(vec3(0.,ic.y,ic.x*.0)+1e-4),vec3(0.,-uSun.y,0.)),0.)*smoothstep(.1,.45,ir);irs*=1.-.72*smoothstep(R0-.105,R0-.01,ir);
      alb=mix(irs,white,smoothstep(R0-.028,R0+.022+px,ir));alb=mix(vec3(.004),alb,smoothstep(pup-.012-px,pup+.012+px,ir));
      // Under the upper lid the ball lies in its shadow, and a little at either corner.
      float x=q.z/.0150,arch=max(1.-x*x,0.),up=.0040*arch+q.z*.06,lo=-.0039*arch+q.z*.06;float shadow=smoothstep(.0002,.0032,up-q.y)*smoothstep(-.0004,.0014,q.y-lo);alb*=.30+.70*shadow;cavity=.45+.55*shadow;rough=.045;}
    else if(what==2){alb=mix(vec3(.018,.012,.009),alb*.06,.35);rough=1.;N=normalize(mix(N,V,.85));cavity=.25;}
    else if(what==9){alb=mix(alb*vec3(.98,.62,.56),vec3(.44,.20,.165),v);rough=mix(.38,.16,v);}
    else if(what==6){alb*=mix(vec3(1.),vec3(.07,.026,.020),smoothstep(.12,.62,v));rough=.6;cavity=1.-.9*smoothstep(.05,.6,v);trans=0.;}
    else if(what==10){rough=.95;alb*=.70;N=normalize(mix(N,V,.6));cavity=.5;}
    else if(what==4||what==5){float edge=smoothstep(.80,1.,v),neck=smoothstep(.22,.0,v);alb=vec3(.66,.605,.50)*mix(1.,.88,h11(id*7.))*mix(vec3(1.),vec3(.86,.90,.98),edge*.6)*mix(vec3(1.),vec3(.90,.76,.55),neck*.7)*(.94+.10*n12(vL.zy*vec2(900.,260.)));
      rough=.14;float deep=smoothstep(.000,.020,vL.x+.0905+.0*st);alb*=1.-.75*deep;cavity=1.-.55*deep;}
    else if(what==7||what==8){alb=mix(vec3(.42,.145,.125),vec3(.30,.080,.070),v)*(.86+.24*n12(vL.zy*700.));rough=.22;cavity=.45;alb*=1.-.6*smoothstep(.0,.025,vL.x+.088);}
  }else if(vM==33){ // a sailing jacket: close-woven cloth with a coat on it. What a corner's colour means here: lib/people/jacket_from
    float cut=(vK.r*255.*96.-19200.)/32000.,piece=floor(vC.g*255./40.+.5),px=length(fwidth(vL)),aa=max(fwidth(cut),.0004)*.7;bool arm=vArm>.5;
    float sd=vL.z<0.?-1.:1.,cz=arm?sd*(.185+(1.43-vL.y)*.38):0.;vec2 g=vec2(atan(vL.z-cz,-vL.x)*(arm?.062:.165),vL.y);
    float yoke=piece==1.?0.:piece==2.||piece==3.?1.:smoothstep(-aa,aa,cut+.150),band=piece==5.?smoothstep(-aa,aa,cut+.245)*(1.-smoothstep(-aa,aa,cut+.205)):0.;
    vec3 red=vec3(.578,.032,.013),navy=vec3(.0110,.0232,.0578);if(arm&&vL.y<1.1){float c=vK.g*255./40.-4.5;yoke=1.-smoothstep(-.7,.7,c/max(fwidth(c),.01));}alb=mix(red,navy,yoke);
    // The coat takes the light evenly; the weave shows only close to. Crumples are small and sharp, for the cloth is stiff, and gather at the elbow and under the arm.
    float nr=1.-smoothstep(.0006,.0024,px),md=1.-smoothstep(.003,.014,px),crumple=abs(fbm(g*vec2(13.,8.)+sd*3.)-.5)+.5*abs(fbm(g*vec2(31.,23.)+7.)-.5),at_elbow=arm?exp(-pow((vL.y-1.17)/.09,2.)):.35;
    alb*=mix(1.,.94+.09*sin(g.x*2900.)*sin(g.y*2900.),nr);N=bump(N,-crumple*(.010+.010*at_elbow),.9);cavity=.80+.20*smoothstep(.0,.16,crumple);
    // Seams, taped inside and stitched twice outside: under the yoke, at the edge of the flap, and round the cuffs.
    float seam=min(abs(cut+.153),piece==1.||arm?1.:abs(abs(vL.z)-.021)+step(0.,vL.x)),dash=smoothstep(.30,.42,abs(fract((g.x+g.y*.7)*210.)-.5)*2.);alb*=1.-.40*(1.-smoothstep(.0006,.0022+px,seam))*md;alb=mix(alb,alb*1.8+.02,(1.-smoothstep(.0004,.0011+px*.6,abs(seam-.004)))*dash*nr*.7);
    if(piece==4.){float strap=abs(vL.y-.895);alb*=1.-.30*(1.-smoothstep(.0,.004+px,abs(strap-.013)))*md;}
    if(band>0.){vec2 c=g/.0022;c.x+=.5*mod(floor(c.y),2.);float cell=smoothstep(.20,.48,length(fract(c)-.5));vec3 pale=vec3(.60,.62,.60)*mix(1.,.84+.22*cell,nr);alb=mix(alb,pale,band);rough=mix(rough,.34,band);} // glass beads that send light back
    if(!front){alb=mix(alb,vec3(.10,.105,.115),.75);cavity*=.6;} // the lining
    // Rain does not soak in: it stands in beads, which grow until they are too heavy for the slope they are on and run down it, and take up what is in their way.
    float wet=front?wetted()*smoothstep(.02,.6,vK.b*1.02):0.;if(wet>0.&&dist<14.){
      float lift=0.,beads=0.,steep=1.-smoothstep(.55,.9,abs(N.y)),t=uEye.w;vec2 rp=g/vec2(.030,.21);float col_=floor(rp.x),h1=h12(vec2(col_,sd*3.+(arm?9.:2.))),go=t*(.05+.16*h1)*steep+h1*7.;
      float along=fract(rp.y+go),id=floor(rp.y+go),wob=(n12(vec2(g.y*46.,col_*7.3))-.5)*.42,off=(fract(rp.x)-.5-wob)*.030,runs=step(h12(vec2(col_,id)),.42*wet)*steep;
      float head_=length(vec2(off,(along-.06)*.21))/.0034,trail=(1.-smoothstep(.0009,.0021,abs(off)))*step(.06,along)*(1.-smoothstep(.10,.85,along));
      float swept=(1.-smoothstep(.0022,.0040,abs(off)))*step(.05,along)*runs*(1.-smoothstep(.5,.95,along));
      for(int k=0;k<3;k++){float s=k==0?.0105:k==1?.0062:.0036;vec2 q=g/s+float(k)*vec2(3.7,9.1),i=floor(q),f=fract(q)-.5;float h=h12(i+float(k)*31.);if(h>wet*(k==0?.42:.66))continue;
        vec2 c=(vec2(h12(i+7.3),h12(i+13.9))-.5)*.44;float r=.13+.17*h12(i+3.1),l=length((f-c)*vec2(1.,.86))/r;if(l<1.){lift=max(lift,sqrt(1.-l*l)*r*s*.62);beads=1.;}}
      lift*=1.-swept;beads*=1.-swept;if(head_<1.&&runs>0.){lift=sqrt(1.-head_*head_)*.0020;beads=1.;}lift=max(lift,trail*runs*.0004);
      float see=1.-smoothstep(.0009,.0032,px);N=bump(N,lift*1.6,.95*see);rough=mix(rough,.06,max(beads,trail*runs)*see*.95);alb*=1.-.22*beads*see;}
    rough=mix(rough,.30,wet*.75*(1.-step(rough,.10)));
  }else if(vM==32){ // skin made by Keel's athletes, painted corner by corner where it was made: here it has only its pores
    int hk=int(vT.x+.5),what=(hk&3855)==514?(hk>>4)&15:0;float st=float(hk>>12);alb=lin(vK);
    if(what==1){float id=.37,sd=sign(vL.z);vec3 own=alb;
      vec3 q=vec3(vL.x+.0714,vL.y-1.6510,abs(vL.z)-.0290-st*.0004);float look=.10*sin(floor(uEye.w*.37+id*9.)*2.4),tip=.05*sin(floor(uEye.w*.29+id*5.)*3.1)-.03;vec3 d=normalize(q),f=normalize(vec3(-1.,tip,look*sd));
      vec3 e1=normalize(cross(f,vec3(0.,1.,0.))),e2=cross(e1,f);vec2 ic=vec2(dot(d,e1),dot(d,e2));float ir=length(ic),px=max(fwidth(ir),1e-4);
      float an=atan(ic.y,ic.x),vein=smoothstep(.60,.80,fbm(vec2(an*5.+id*20.,ir*4.)))*smoothstep(.45,.85,ir);
      vec3 white=mix(vec3(.40,.36,.33),vec3(.42,.24,.20),.28*smoothstep(.55,.95,ir)+.28*vein);
      vec3 irs=own*.8;
      float fib=n12(vec2(an*17.,ir*9.+id*7.))*.6+n12(vec2(an*41.,ir*16.))*.4,R0=.478,pup=.165+.03*fract(id*5.);irs*=.45+1.05*fib;irs*=1.+.55*exp(-pow((ir-pup-.07)/.045,2.));
      irs*=.70+.9*max(dot(normalize(vec3(0.,ic.y,ic.x*.0)+1e-4),vec3(0.,-uSun.y,0.)),0.)*smoothstep(.1,.45,ir);irs*=1.-.72*smoothstep(R0-.105,R0-.01,ir);
      alb=mix(irs,white,smoothstep(R0-.028,R0+.022+px,ir));alb=mix(vec3(.004),alb,smoothstep(pup-.012-px,pup+.012+px,ir));
      // Under the upper lid the ball lies in its shadow, and a little at either corner.
      float x=q.z/.0150,arch=max(1.-x*x,0.),up=.0040*arch+q.z*.06,lo=-.0039*arch+q.z*.06;float shadow=smoothstep(.0002,.0032,up-q.y)*smoothstep(-.0004,.0014,q.y-lo);alb*=.30+.70*shadow;cavity=.45+.55*shadow;rough=.045;}
    else if(what==4){rough=.16;}
    else{vec2 sk=vL.y>1.505?vec2(atan(vL.z,-vL.x)*.085,vL.y):vec2(vL.z+vL.x*.7,vL.y);float near=1.-smoothstep(2.,9.,dist),px=length(fwidth(vL)),nr=1.-smoothstep(.00025,.0011,px),a=n12(sk*620.),pore=n12(sk*vec2(1650.,1500.)),fine=n12(sk*vec2(3300.,3100.));
      rough=(vL.y>1.505?.53:.60)+.10*(pore-.5)*near;trans=.10;N=bump(N,(a*.30+pore*.40)*.00008+fine*.00005*nr,near);alb*=1.-.05*near*a;alb*=1.-.12*nr*smoothstep(.66,.86,pore);
      if(!gl_FrontFacing&&vL.y>1.55&&vL.x<-.05){alb=vec3(.030,.010,.008);cavity=.15;rough=.9;}   // the inside of a nostril, or of a lip
      if((hk&4095)!=514){float ch=smoothstep(1.470,1.530,vL.y)*smoothstep(1.590,1.550,vL.y)*smoothstep(.030,-.035,vL.x);cavity*=1.-.40*ch;}}
  }else if(vM==20){ // skin. vL is the rest pose, so the face can be painted where it belongs
    bool ear=uSkin&&int(vT.x+.5)==514&&vL.y>1.55&&vL.x>-.04&&abs(vL.z)>.056;   // an ear stands out from the head, and has its own way round
    vec2 sk=ear?vL.xy:vL.y>1.505?vec2(atan(vL.z,-vL.x-.0)*.085,vL.y):vec2(vL.z+vL.x*.7,vL.y);float a=n12(sk*620.),b=fbm(sk*vec2(30.,24.)),near=1.-smoothstep(2.,9.,dist),id=fract(vC.r*37.+vC.g*11.);
    alb*=vec3(.90,1.,1.20);alb*=.90+.14*b;alb=mix(alb,alb*vec3(1.15,.84,.78),smoothstep(.42,.72,b)*.45);rough=(vL.y>1.505?.53:.60)+.10*b;trans=.10;
    float pore=n12(sk*vec2(1650.,1500.)),fine=n12(sk*vec2(3300.,3100.)),px=length(fwidth(vL)),nr=1.-smoothstep(.00025,.0011,px);
    N=bump(N,(a*.40+pore*.40)*.00009+fine*.00005*nr,near);alb*=1.-.05*near*a;alb*=1.-.16*nr*smoothstep(.66,.86,pore);rough+=.10*(pore-.5)*near;
    if(uSkin&&(int(vT.x+.5)&4095)!=514){float ch=smoothstep(1.470,1.530,vL.y)*smoothstep(1.590,1.550,vL.y)*smoothstep(.030,-.035,vL.x);cavity*=1.-.55*ch;alb*=mix(vec3(1.),vec3(.80,.70,.66),ch*.7);}   // under the chin the sky is shut out
    // Blood and pigment lie in patches under the skin: a little red here, a little olive there.
    float m1=fbm(vL.zy*vec2(62.,55.)+vL.x*30.+7.),m2=fbm(vL.zy*vec2(150.,170.)-vL.x*70.);float blood=.0058+.0036*(m1-.5)+.0020*(m2-.5),much=1.+.12*(m2-.5)-.09*(m1-.5),hide=0.;
    int hk=int(vT.x+.5);bool head=uSkin&&vL.y>1.505&&(hk&4095)==514&&hk>=4096,lipin=uSkin&&vL.y>1.505&&(hk&4095)==562;float old=head?smoothstep(26.,74.,float(hk>>12)*6.):.3;
    if(head){ // under hair: roots by the thousand, thinning out at the hairline. The tone is in sixteenths of vT.y, the thickness in what is left
      float w=vT.y/4096.,tone=floor(w)/15.,den=clamp((w-floor(w)-.0235)*1.08,0.,1.);float follicle=n12(sk*vec2(1500.,1150.))*.55+n12(sk.yx*vec2(1900.,2100.)+7.)*.45;
      vec3 root=mix(vec3(.010,.007,.005),vec3(.235,.135,.050),tone*tone);float sc=clamp(smoothstep(.02,.62,den+(follicle-.5)*.34*(1.-abs(den*2.-1.)))*.94+den*.10,0.,.90);sc=mix(sc,den*.80,smoothstep(1.5,5.,dist));if(vL.x<-.018&&vL.y>1.6180&&vL.y<1.6790&&abs(vL.z)<.0530)sc=0.;sc=max(sc,.90*smoothstep(.30,.65,den)*step(-.075,vL.x)*max(smoothstep(.052,.060,abs(vL.z)),smoothstep(1.690,1.705,vL.y)));alb=mix(alb,root+alb*.05,sc);hide=sc;rough=mix(rough,.85,sc);float under=sc*smoothstep(.45,.85,den);alb*=1.-.62*under;cavity=1.-.65*under;}   // the hair over it keeps the light off
    if(uSkin&&vL.y>1.55&&hk==514&&vL.x>-.04&&abs(vL.z)>.056){float dk=vT.y/65535.;alb*=mix(vec3(1.10,.80,.76),vec3(.52,.24,.20),dk);cavity=1.-.6*dk;}   // the folds of the ear
    if(lipin){alb=mix(alb*vec3(.80,.40,.38),vec3(.020,.006,.005),smoothstep(0.,.45,vT.y/65535.));rough=.55;cavity=.35;}
    if(vL.y>1.505&&vL.x<-.02&&!lipin){vec2 q=vec2(abs(vL.z),vL.y);float asym=sign(vL.z)*.0004;
      // Warmer over the nose, cheeks and ears, where the blood is near the surface.
      vec2 e=q-vec2(.0318,1.6510),ch_=q-vec2(.047,1.620),no_=q-vec2(0.,1.613),cn=q-vec2(0.,1.542),bg=q-vec2(.0318,1.6370);float lid_=exp(-dot(e,e)*4400.);
      blood+=.0036*exp(-dot(ch_,ch_)*1300.)+.0056*exp(-dot(no_,no_)*3600.)+.0034*exp(-dot(cn,cn)*4400.)+.0062*lid_-.0016*smoothstep(1.676,1.705,vL.y);much+=.21*lid_+.11*exp(-dot(bg,bg)*8200.);
      // Brows of single hairs, thick inside and thin outside.
      vec2 w=q-vec2(.0325,1.6705);float bx=w.x/.0215,arc=w.y+w.x*w.x*7.-w.x*.05;float strand=n12(vec2((w.x*.75+w.y*1.1)*2300.,(w.y-w.x*.35)*240.));
      float brow=smoothstep(.0050-.0024*bx,.0010,abs(arc))*smoothstep(1.05,.75,abs(bx))*smoothstep(.22,.55,strand);alb=mix(alb,alb*.20,brow*mix(.22,.75,smoothstep(.9,2.6,dist)));
      // Lips: colour with a soft border, fine creases, a dark line between.
      vec2 l=q-vec2(0.,1.5869+q.x*q.x*2.6);float bow=.0052*(1.-pow(l.x/.0266,2.))-.0016*exp(-pow(l.x/.0040,2.));float lipu=smoothstep(.0014,-.0010,l.y-bow)*step(0.,l.y),lipl=smoothstep(.0016,-.0012,-l.y-.0076*(1.-pow(l.x/.0258,2.)))*step(l.y,0.);float lip=max(lipu,lipl)*step(l.x,.0266);
      float crs=n12(vec2(q.x*sign(vL.z)*1500.+sin(q.y*700.)*.4,q.y*120.)),pout=smoothstep(.0,.55,lip);blood+=.0250*lip;much-=.43*lip;alb*=mix(vec3(1.),vec3(1.,.94,.94)*(.88+.24*crs),lip);rough=mix(rough,.27+.16*crs,pout);N=bump(N,-(1.-smoothstep(.10,.42,crs))*.00016*pout,near);
      alb*=1.-.22*exp(-pow((q.x-.0225-(1.612-q.y)*.33)/.0022,2.))*smoothstep(1.585,1.595,q.y)*smoothstep(1.616,1.606,q.y);
      // Lines: the ones years leave, and the ones a muscle folds as it pulls. Each is wavy, and stops short on one side.
      float wob=(n12(vec2(vL.z*70.,vL.y*30.))-.5)*.0042,az=abs(vL.z),h=0.;
      float lift=max(uFace[3],0.),fore=smoothstep(1.677,1.686,vL.y)*smoothstep(1.728,1.712,vL.y)*smoothstep(.056,.034,az+(n12(vec2(vL.y*900.,1.))-.5)*.022);
      float fl=abs(fract((vL.y+wob+az*az*1.3)/.0092+id)-.5)*2.;h+=(1.-smoothstep(.0,.34,1.-fl))*0.+smoothstep(.72,1.,fl)*fore*clamp(old*.75+lift*(.40+.5*old),0.,1.);
      vec2 cf=vec2(az-.047,vL.y-1.6515);float ca=atan(cf.y,cf.x+.003),cr=length(cf);float fan=smoothstep(.55,1.,abs(sin(ca*4.6+wob*300.+id*3.)))*smoothstep(.0,.005,cf.x)*smoothstep(.024,.007,cr)*smoothstep(1.25,.75,abs(ca));
      h+=fan*clamp(old*.8+max(uFace[5],0.)*.75+max(max(uFace[0],uFace[1]),0.)*.35,0.,1.);
      float sm=max(vL.z>0.?uFace[0]:uFace[1],0.),nl=az-(.0225+(1.608-vL.y)*.62)-.0015*sin(vL.y*260.);h+=1.1*exp(-pow(nl/.0013,2.))*smoothstep(1.578,1.590,vL.y)*smoothstep(1.614,1.604,vL.y)*clamp(.16+old*.55+sm*.6,0.,1.);
      vec2 ue=vec2(az-.032,vL.y-(1.6395+(az-.032)*(az-.032)*9.));h+=.55*(exp(-pow(ue.y/.0010,2.))+.7*exp(-pow((ue.y+.0042)/.0011,2.)))*smoothstep(.019,.010,abs(ue.x))*clamp(.02+old*.8+max(uFace[5],0.)*.4,0.,1.);
      h+=.8*exp(-pow((az-.0062-(vL.y-1.668)*.10)/.0010,2.))*smoothstep(.010,.004,abs(vL.y-1.6695))*clamp(old*.5+uFace[4]*.8,0.,1.);
      float sn=max(vL.z>0.?uFace[8]:uFace[9],0.);for(int i=0;i<3;i++){float ny=vL.y-(1.6385+float(i)*.0044)-az*.42;h+=.75*sn*exp(-pow(ny/.00085,2.))*smoothstep(.0135,.0060,az)*smoothstep(.0,.0018,az+.0006);}   // the bridge of the nose wrinkles
      h+=.9*sn*exp(-pow((nl+.0010)/.0016,2.))*smoothstep(1.586,1.596,vL.y)*smoothstep(1.618,1.608,vL.y);
      h+=.8*uFace[12]*smoothstep(.75,1.,fl)*fore*smoothstep(.026,.014,az);   // short lines in the middle of the forehead
      h+=.7*max(-min(uFace[0],uFace[1]),0.)*exp(-pow((az-.0265-(1.584-vL.y)*.25)/.0014,2.))*smoothstep(1.566,1.573,vL.y)*smoothstep(1.588,1.582,vL.y);
      h+=.7*exp(-pow((az-.0275-(1.580-vL.y)*.18)/.0012,2.))*smoothstep(1.553,1.562,vL.y)*smoothstep(1.584,1.577,vL.y)*old;
      h=min(h,1.2)*(1.-smoothstep(.0012,.0040,px));alb*=1.-vec3(.20,.27,.28)*h;N=bump(N,-h*.00055,1.);cavity*=1.-.30*h;
      weathered(vC,near,alb);
      if(front&&vL.y>1.560&&vL.y<1.615&&vL.x<-.050&&abs(vL.z)<.046){alb=vec3(.045,.013,.011);cavity=.25;rough=.6;hide=1.;}   // a cheek or a lip seen from within the mouth is dark and wet, not skin
      }
    else if(vL.y<1.0&&!lipin){blood+=.0034; // hands: knuckles and nails
      alb*=mix(1.,.86+.2*n12(vL.xy*vec2(120.,330.)),near);}
    // How much blood and pigment there is here, against this person's usual: the colour follows from that.
    {float mel=clamp(-log(max(vC.g,.004)/flesh(0.,.006).g)/8.89,.004,.46);vec3 is=flesh(mel*much,clamp(blood,.001,.047))/flesh(mel,.006);if(!lipin)alb*=mix(is,vec3(1.),hide);}
  }else if(vM==21){ // hair
    float r;gCov=hairCov(vT,vC,fwidth(vT.x)*hairs(vT.x),r);if(gCov<.06)discard;float seed=dot(vC,vec3(311.,173.,97.)),lk=h11(floor(seed*7.));
    // Strand by strand a little lighter or darker, a warmer lock here and there, bleached towards the ends by sun and salt.
    float ux=vT.x>1.5?vT.x-2.:vT.x;float fs=1.-smoothstep(.25,.9,fwidth(vT.x)*hairs(vT.x)),k1=1.-smoothstep(.25,.9,fwidth(vT.x)*9.),k2=1.-smoothstep(.25,.9,fwidth(vT.x)*21.);alb*=mix(1.,.76+.48*r,fs)*(.90+.18*lk);alb*=mix(1.,.72+.56*n12(vec2(ux*9.,seed*.7+vT.y*1.5)),k1)*mix(1.,.78+.44*n12(vec2(ux*21.,seed*1.9+vT.y*2.)),k2);alb*=mix(.80,1.,smoothstep(.0,.42,vT.y));alb=mix(alb,alb*vec3(1.30,1.17,1.02)+vec3(.004,.003,.001),smoothstep(.45,1.,vT.y)*(vT.x>1.5?.08:.20));
    // Each strand is round, and the lock itself is a rounded ribbon: without this it reads as cut paper.
    float across=(fract(vT.x*hairs(vT.x))-.5)*2.*fs+(fract(vT.x*.5)*2.-.5)*1.5;vec3 du=dFdx(vP)*dFdy(vT.y)-dFdy(vP)*dFdx(vT.y);float dl=length(du);if(dl>1e-9)N=normalize(N+du/dl*across*.34*sign(dFdx(vT.x)*dFdy(vT.y)-dFdy(vT.x)*dFdx(vT.y)));
    cavity=mix(.58,1.,smoothstep(0.,.55,vT.y));
#endif
#ifndef FOLK
  }else if(vM==19){ // sprays of leaves cut from a card: 0 1 hanging gum leaves, 2 pine
    float kd=floor(vT.x/16384.);vec2 q=vec2(fract(vT.x/16384.)*16384./16000.,vT.y/65535.);float d;if(sprayGap(q,kd,vP,length(uEye.xyz-vP),d))discard;
    float t2=h12(floor(vP.xz*2.3)+floor(vP.y*1.7));alb*=(.55+.75*d)*(.78+.44*t2);alb=mix(alb,alb*vec3(1.5,1.18,.72),step(.86,h12(floor(q*7.)+floor(vP.xz))));rough=.66;trans=.55;cavity=.75+.25*d;
    N=normalize(mix(N,vec3(0,1,0),.35));
#endif
#ifndef THINGS
  }else if(vM==18){ // wet skin: dark cape, pale flank and belly, scratches
    float h=vN.y;float c=smoothstep(-.35,.10,h+.10*sin(vL.x*2.6+.8)),d=smoothstep(.30,.62,h+.16*sin(vL.x*1.9+2.2));
    vec3 dark=vec3(.040,.050,.058),mid=vec3(.135,.155,.168),pale=vec3(.50,.49,.46);vec3 k=mix(mix(pale,mid,c),dark,d);alb=vC.r<.3?dark:k;
    float ln=abs(vL.y+.066-.02*smoothstep(-1.2,-1.08,vL.x));alb*=1.-.8*smoothstep(.006,.002,ln)*step(vL.x,-1.075);
    alb*=.88+.2*fbm(vL.xz*vec2(3.,14.))+.10*n12(vL.xy*vec2(40.,6.));rough=.17;
  }else if(vM==16){ // plumage. Wings carry span and chord in permille: flight feathers aft, coverts forward
    // Span and chord, from where the feather lies at rest (lib/wildlife: albatross).
    float s=clamp((abs(vL.z)-.056)/1.165,0.,1.),q_=max(s-.45,0.),lead=s<.45?-.150-s*.3333:-.300+q_*q_*1.851,chord=s<.45?.250-s*.0756:.216-q_*.2182;if(s>.85)chord*=(1.04-s)/.19;float c=clamp((vL.x-lead)/max(chord,.01),0.,1.);bool wing=abs(vL.z)>.125;rough=.72;trans=.22;
    alb*=.88+.2*n12(vL.xz*vec2(26.,90.));
    if(wing){float z=abs(vL.z);float fan=(z-.1)*(1.+.35*s*(c-.4));float f=fan*34.;float fw=fwidth(f);float k=1.-smoothstep(.2,.7,fw);
      float aft=smoothstep(.40,.48,c+.03*sin(f*6.283));float ed=smoothstep(.0,.16,abs(fract(f)-.5));
      alb*=mix(1.,mix(1.,.70+.36*ed,aft),k);
      float rowx=c*16.;alb*=1.-.10*(1.-aft)*k*smoothstep(.25,.0,abs(fract(rowx+.5*floor(f))-.5));
      if(vC.r>.5){ // below: white, with a narrow dark rim and dark tips
        float rim=max(smoothstep(.93,.97,c),max(smoothstep(.09,.05,c),smoothstep(.86,.93,s)));alb=mix(alb,vec3(.028,.028,.031),rim*.94);trans=mix(.34,.05,rim);}
      else{alb=mix(alb,vec3(.022,.021,.023),smoothstep(.55,.95,s));trans=.04;}
    }else if(vC.r>.5){float cheek=smoothstep(-.30,-.37,vL.x)*smoothstep(.075,.03,vL.y);alb=mix(alb,vec3(.42,.44,.47),cheek*.55);
      float back=smoothstep(.045,.07,vL.y)*smoothstep(-.20,-.12,vL.x);alb=mix(alb,vec3(.045,.045,.05),back*.9);
      vec2 b=(vL.xy-vec2(-.408,.052))/vec2(.034,.010);alb=mix(alb,vec3(.02),smoothstep(1.3,.6,length(b))*step(vL.x,-.36)*.85);}
#endif
#ifndef FOLK
  }else if(vM==15){ // rough mown grass, worn in patches
    if(N.y<0.)N=-N;float a=fbm(vP.xz*.16)*.62+fbm(vP.xz*.021+5.)*.38,b=n12(vP.xz*2.7),d=n12(vP.xz*11.);alb=mix(vec3(.078,.100,.036),vec3(.205,.172,.088),smoothstep(.34,.66,a))*(.62+.45*b+.3*d);rough=.95;
    float nr=1.-smoothstep(5.,45.,dist);if(nr>0.){vec2 g=vP.xz;float bl=n12(g*vec2(190.,46.)+n12(g*3.)*9.)*.55+n12(g*vec2(52.,210.)+4.)*.45;float cl=n12(g*6.5);alb*=mix(1.,(.52+.95*bl)*(.75+.5*cl),nr);alb=mix(alb,vec3(.33,.29,.15),smoothstep(.72,.88,bl)*.35*nr);N=bump(N,bl*.016+cl*.03,nr*.85);cavity=mix(1.,.55+.6*bl,nr);}
#endif
  }
  // Fresh white gloss on a well-kept ship: smooth, bright, the plank seams only just showing through the paint.
  if((vM==22||vM==0)&&min(vC.r,min(vC.g,vC.b))>.70){
    float seam=vM==22?min(vT.y/65535.,1.-vT.y/65535.):.5;float w=vM==22?fwidth(vT.y/65535.):1.;float line_=(1.-smoothstep(.030,.030+max(.035,w*1.3),seam))*mix(.45,1.,1.-smoothstep(.10,.6,w))*(1.-smoothstep(.6,1.4,w));float id=fract(vC.r*331.+vC.g*197.);
    alb=vec3(.86,.86,.845)*(1.-.42*line_)*(.965+.045*id)*(.985+.03*fbm(vL.xy*vec2(.5,1.6)));rough=.20+.07*id+.08*n12(vL.xy*vec2(1.7,5.));cavity=1.-.25*line_;
    float wet=smoothstep(.40,.02,vP.y+.10*n12(vL.xz*2.3));alb*=1.-.22*wet;N=normalize(mix(normalize(vN)*sign(dot(vN,N)),N,.55));}
  // Wet through or wet over. Water fills the pores of cloth, rope, stone and bare timber and darkens them; on paint and metal it lies as a film, which mirrors.
  if(uHull2.w>.05&&dist<4000.&&vM!=33){float wet=wetted(),open=smoothstep(-.35,.45,N.y+.25*n12(vL.xz*3.1)),flat_=smoothstep(.80,.97,N.y);bool cloth=vM==1||vM==29||vM==4||vM==17,skin=vM==20||vM==32||vM==21;
    if(flat_>.5)N=normalize(mix(N,vec3(0,1,0),.6*wet)); /* water lies level over the grain */
    float k=wet*(cloth?.9:skin?.35:mix(.35,1.,open));
    if(skin){rough=mix(rough,rough*.6,k);}else if(cloth){alb*=mix(1.,.66+.12*fbm(vL.xy*.9+vL.z),k);trans*=mix(1.,.75,k);rough=mix(rough,.55,k);}
    else{float drink=flat_>.5&&metal<.5&&dot(alb,vec3(.33))>.03?.74:vM==2||vM==7||vM==3||vM==5||vM==15?.46:.20;alb*=1.-drink*k;alb=mix(alb,alb*alb*1.35,.25*k*step(.3,drink));rough=mix(rough,mix(.30,.07,flat_*smoothstep(.36,.60,fbm(vL.xz*vec2(.8,2.1)))),k*.92);
      if(flat_>0.&&dist<26.){vec2 g=drops(vL.xz,.13,uEye.w,clamp(.10+uHull2.w*.03,0.,.9))*(1.-smoothstep(8.,26.,dist))*flat_*wet;N=normalize(N+vec3(-g.x,0.,-g.y)*.22);}}}
  float ao=.85;if(uPass==0){vec2 u=gl_FragCoord.xy*uRes.zw,e=uRes.zw*2.;ao=(texture(uAO,u+e*vec2(-.75,-.75)).r+texture(uAO,u+e*vec2(.75,-.75)).r+texture(uAO,u+e*vec2(-.75,.75)).r+texture(uAO,u+e*vec2(.75,.75)).r)*.25;}ao*=mix(1.,cavity,.5);
  // Light that has bounced in a hollow takes the colour of its walls, so pale things are never shaded grey.
  vec3 al=clamp(alb,0.,.9);vec3 aoc=max(vec3(ao),((ao*(2.0404*al-.3324)+(-4.7951*al+.6417))*ao+(2.7552*al+.6903))*ao);
  // What lies below: the deck when aboard, paving under anyone ashore, otherwise the sea.
  vec2 sr=vP.xz-uShip.xy;vec2 sl=vec2(sr.x*uShip.z+sr.y*uShip.w,-sr.x*uShip.w+sr.y*uShip.z);
  float aboard=(1.-smoothstep(uHull.x*1.02,uHull.x*1.25,abs(sl.x)))*(1.-smoothstep(uHull.y*1.02,uHull.y*1.5,abs(sl.y)))*smoothstep(1.2,1.9,vP.y)*(1.-.7*smoothstep(4.,16.,vP.y));
  float ground_=max(aboard,vM==17||vM==33||(vM==20||vM==32)||vM==21?.9:0.);vec3 floor_=mix(vec3(.30,.215,.125),vec3(.24,.22,.19),step(aboard,.01))*(uSunCol.rgb*max(L.y,0.)/PI*.62+textureLod(uSky,vec2(.5,.7),8.).rgb*.8);
  float down=clamp(.5-.5*N.y,0.,1.);
  // A face turned from the sun needs no shadow: whatever it was would be multiplied by nothing.
  float sh=0.;if(dot(N,L)>0.||trans>0.||(vM==20||vM==32)||vM==21){sh=shade((vM==20||vM==32)?vP+normalize(vN)*sign(dot(vN,N))*.007:vM==21?vP+N*.007:vM==1?vP+N*sign(dot(N,L)+1e-4)*.09:vP,N*(trans>0.?sign(dot(N,L)+1e-4):1.));
    if(sh>.01&&vM!=19&&vM!=13&&vM!=21&&vM!=5)sh*=contact(vP,normalize(vN)*sign(dot(vN,N)),L,dist);}
  vec3 H=normalize(V+L);float nl=dot(N,L),nv=clamp(dot(N,V),.02,1.),nh=max(dot(N,H),0.),vh=max(dot(V,H),0.);
  // Geometric specular antialiasing keeps rope and rail glints steady.
  vec3 dn=fwidth(N);float a=min(rough*rough+min(dot(dn,dn)*.35,.35),1.);if(vM==12)a=max(a,.02+.10*smoothstep(150.,900.,dist));float a2=a*a;
  float D=a2/(PI*pow(nh*nh*(a2-1.)+1.,2.));float k=a*.5;
  float G=1./((nv*(1.-k)+k)*(max(nl,0.)*(1.-k)+k)*4.);
  vec3 F0=mix(vec3(vM==12&&rough<.5?.11:vM==8?.07:.04),alb,metal);vec3 F=F0+(1.-F0)*pow(1.-vh,5.);
  vec3 dif=alb*(1.-metal);
  vec3 c=(dif*(1.-F)/PI+D*G*F*(vM==17||vM==19||vM==13?spec:1.))*max(nl,0.)*uSunCol.rgb*sh;
  if((vM==20||vM==32)){ // Skin. Light goes in, is scattered, and comes out a little way off: red travels furthest, so the pores and the edge of a
    // shadow are soft and warm in red and still crisp in blue. The oil on top shines twice, once broad and once tight.
    vec3 Ns=normalize(vN)*sign(dot(vN,N)),nc=vec3(dot(normalize(mix(N,Ns,.85)),L),dot(normalize(mix(N,Ns,.55)),L),dot(normalize(mix(N,Ns,.30)),L)),wr=vec3(.30,.10,.05),dl=clamp((nc+wr)/(1.+wr),0.,1.);dl=pow(dl,1.+wr*2.2);
    vec3 ss=vec3(pow(sh,.55),pow(sh,.88),sh);float at=max(a*.42,.03),at2=at*at,Dt=at2/(PI*pow(nh*nh*(at2-1.)+1.,2.));
    c=(dif*(1.-F)/PI*dl*ss+vec3(D*.87+Dt*.13)*G*F*.66*max(nl,0.)*sh)*uSunCol.rgb;}
  // Sunlight through canvas, warmed by the cloth.
  if(trans>0.){c+=dif*vec3(1.,.86,.62)*trans*max(-nl,0.)*uSunCol.rgb*sh/PI*1.25;c+=dif*trans*.35*irr(-N)*ao;}
  c+=dif*mix(irr(N),mix(irr(normalize(vec3(N.x,abs(N.y)+.2,N.z))),floor_,down),ground_)*aoc*(trans>0.?.8:1.);
  vec3 R=reflect(-V,N);vec3 Fr=F0+(max(vec3(1.-rough),F0)-F0)*pow(1.-nv,5.);
  float gloss=vM==19||vM==13?.35:1.; // leaves shade one another from most of the sky they would mirror
  if(vM==17||(vM==20||vM==32)){ // Wool, linen and skin are rough all through: at a glance along them they darken their own reflection (after Karis, 2014), and the threads hide each other from the sky.
    vec4 kr=rough*vec4(-1.,-.0275,-.572,.022)+vec4(1.,.0425,1.04,-.04);float ka=min(kr.x*kr.x,exp2(-9.28*nv))*kr.x+kr.y;Fr=F0*(-1.04*ka+kr.z)+(1.04*ka+kr.w);gloss=(vM==20||vM==32)?.55:metal>.2||rough<.3?1.:.40*spec;}
  c+=env(R,rough*7.5)*Fr*mix(ao,1.,.2)*(rough<.7?1.:.45)*gloss;
  if(vM==21){ // highlights run round a strand, not over it: one white, one tinted by the hair
    vec3 dx=dFdx(vP),dy=dFdy(vP);float vx=dFdx(vT.y),vy=dFdy(vT.y);vec3 T=dx*vy-dy*vx;T=normalize(T+vec3(0.,1e-7,0.));float sft=(h12(vec2(floor(vT.x*16.),vC.g*91.))-.5)*.22;
    float t1=dot(normalize(T+N*(.10+sft)),H),t2=dot(normalize(T-N*(.14-sft)),H);float s1=pow(max(1.-t1*t1,0.),70.),s2=pow(max(1.-t2*t2,0.),16.);
    c+=(vec3(.014)*s1+alb*.38*s2)*uSunCol.rgb*sh*smoothstep(-.35,.35,nl);}
  // Light bounced off the sea onto the undersides.
  c+=dif*uWater.rgb*uSunCol.rgb*.055*max(-N.y*.6+.4,0.)*exp(-max(vP.y,0.)*.12)*max(L.y,0.)*ao;
  float fog=1.-exp(-dist*(mix(6e-6,1.6e-4,uCfg.y*uCfg.y)+rainVeil()));
  c=mix(c,env(normalize(vec3(-V.x,.03,-V.z)),3.),fog);
  o=vec4(min(c,vec3(60.)),vM==27||vM==21?gCov:vM==5||vM==26?vCov:1.);
}
