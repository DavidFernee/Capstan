in vec3 vP,vN;in vec2 vT;flat in vec3 vC;flat in int vM;in float vCov;in vec3 vL;
uniform int uPass;out vec4 o;
uniform sampler2D uSky;uniform sampler2DShadow uShadow,uShadow2;uniform sampler2D uAO;
vec3 lin(vec3 c){return pow(c,vec3(2.2));}
vec3 env(vec3 d,float lod){
  vec3 up=textureLod(uSky,skyUV(vec3(d.x,max(d.y,.004),d.z)),lod).rgb;
  if(d.y>.15)return up;
  // Below the horizon the surroundings are sea.
  vec3 sea=uWater.rgb*.35*(textureLod(uSky,vec2(.5,.7),8.).rgb)+.12*textureLod(uSky,skyUV(vec3(d.x,.12,d.z)),max(lod,3.)).rgb;
  return mix(sea,up,smoothstep(-.12-lod*.03,.02+lod*.02,d.y));
}
vec3 irr(vec3 n){return env(normalize(n*vec3(1,.75,1)+vec3(0,.12,0)),7.)*.62+env(vec3(0,1,0),8.)*.38*(n.y*.5+.5);}
float wide(vec3 p,vec3 n,int N,float skip){ // buildings and bridges; skip: ignore casters nearer than this
  vec4 q=uSVP2*vec4(p+n*uSun.w*1.6,1.);vec3 s=q.xyz*.5+.5;if(s.x<0.||s.y<0.||s.x>1.||s.y>1.||s.z>1.)return 1.;
  float px=1./float(textureSize(uShadow2,0).x),r=0.,a=h12(gl_FragCoord.xy+3.)*6.283;
  for(int i=0;i<N;i++){float f=sqrt((float(i)+.5)/float(N))*1.7*px,g=a+float(i)*2.4;r+=texture(uShadow2,vec3(s.xy+vec2(cos(g),sin(g))*f,s.z-.0004-skip*.125/(uSun.w*.5*float(textureSize(uShadow2,0).x))));}
  float e=max(abs(s.x-.5),abs(s.y-.5))*2.;return mix(r/float(N),1.,smoothstep(.9,1.,e));}
float shade(vec3 p,vec3 n){
  int nw=uPass==1?3:6;
  vec4 q=uSVP*vec4(p+n*uUp.w*2.2,1.);vec3 s=q.xyz*.5+.5;
  if(s.x<0.||s.y<0.||s.x>1.||s.y>1.||s.z>1.)return wide(p,n,nw,0.);
  float w=wide(p,n,nw,28.);float px=1./float(textureSize(uShadow,0).x);float r=0.;float a=h12(gl_FragCoord.xy)*6.283;
  int N=uPass==1?4:9;
  for(int i=0;i<N;i++){float f=sqrt((float(i)+.5)/float(N))*2.3*px;float g=a+float(i)*2.39996;
    r+=texture(uShadow,vec3(s.xy+vec2(cos(g),sin(g))*f,s.z-.0006));}
  float e=max(abs(s.x-.5),abs(s.y-.5))*2.;return min(mix(r/float(N),1.,smoothstep(.92,1.,e)),w);
}
float line(float x,float w,float fw){float d=abs(fract(x-.5)-.5);return 1.-smoothstep(w,w+fw,d);}
float star(vec2 p,float n){float a=atan(p.x,p.y),k=PI/n;a=mod(a+k,2.*k)-k;vec2 q=length(p)*vec2(cos(a),abs(sin(a)));
  float ri=n>6.?.5:.4;vec2 A=vec2(1,0),B=ri*vec2(cos(k),sin(k));vec2 e=B-A;return (q.x-A.x)*e.y-(q.y-A.y)*e.x>0.?0.:1.;}
vec3 flagArt(float id,vec2 u){
  vec3 red=vec3(.60,.012,.03),blue=vec3(.006,.022,.12),white=vec3(.80,.79,.75);float w=max(fwidth(u.x),1e-3);
  if(id>.5&&id<1.5){ // City of Melbourne: red cross on white, the crown at its centre; fleece, bull, whale, ship. Simplified.
    vec3 c=white;vec2 q=abs(u-.5);float e=fwidth(u.y)*1.5+.002;
    if(q.x<.055||q.y<.085)c=red;
    vec2 p=(u-.5)*vec2(1.55,-1.);                       // up is +y, in flag heights
    // Crown: jewelled band, five points with pearls, arches and a cross.
    float band=1.-smoothstep(0.,e,max(abs(p.x)-.062,abs(p.y+.048)-.013));
    float teeth=1.-smoothstep(0.,e,max(abs(p.x)-.062,max(-.036-p.y,p.y-(-.012+.034*abs(fract(p.x/.031+.5)-.5)*2.))));
    vec2 ap=p-vec2(0.,-.02);float arch=1.-smoothstep(.0,e,abs(length(ap*vec2(1.,1.05))-.056)-.007);arch*=step(0.,ap.y);arch=max(arch,(1.-smoothstep(0.,e,abs(p.x)-.007))*step(-.02,p.y)*step(p.y,.04));
    float orb=1.-smoothstep(0.,e,length(p-vec2(0.,.046))-.011);orb=max(orb,1.-smoothstep(0.,e,min(max(abs(p.x)-.004,abs(p.y-.066)-.015),max(abs(p.x)-.012,abs(p.y-.069)-.004))));
    float cap=(1.-smoothstep(0.,e,length(ap*vec2(1.,1.05))-.050))*step(0.,ap.y);
    c=mix(c,vec3(.20,.006,.05),cap);c=mix(c,vec3(.72,.44,.05),max(max(band,teeth),max(arch,orb)));
    float gem=1.-smoothstep(0.,e,length(vec2((fract(p.x/.025+.5)-.5)*.025,p.y+.048))-.0055);c=mix(c,vec3(.02,.05,.30),gem*step(abs(p.x),.055));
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
  // Australian Red Ensign, or the blue one.
  vec3 c=id>1.5?blue:red;
  if(u.x<.5&&u.y<.5){vec2 q=u*vec2(2.,2.);c=blue;vec2 p=q-.5;p.x*=2.;
    float d1=abs(p.x*.4472-p.y*.8944),d2=abs(p.x*.4472+p.y*.8944);
    if(min(d1,d2)<.10)c=white;if(min(d1,d2)<.035)c=red;
    if(abs(p.x)<.17||abs(p.y)<.17)c=white;if(abs(p.x)<.10||abs(p.y)<.10)c=red;return c;}
  vec2 a=vec2(2.,1.);vec2 v=vec2(u.x*2.,-u.y);
  float s=star((v-vec2(.5,-.75))/.15,7.);s=max(s,star((v-vec2(1.5,-.833))/.072,7.));s=max(s,star((v-vec2(1.25,-.4375))/.072,7.));
  s=max(s,star((v-vec2(1.5,-.167))/.072,7.));s=max(s,star((v-vec2(1.722,-.371))/.072,7.));s=max(s,star((v-vec2(1.6,-.542))/.042,5.));
  return mix(c,white,s);
}
// Bump from a height in metres, by surface gradient (Mikkelsen 2010).
vec3 bump(vec3 n,float h,float k){
  vec3 a=dFdx(vP),b=dFdy(vP);vec3 r1=cross(b,n),r2=cross(n,a);float d=dot(a,r1);
  vec3 g=sign(d)*(dFdx(h)*r1+dFdy(h)*r2);return normalize(mix(n,normalize(abs(d)*n-g+1e-9*n),k));}
void main(){
  if(uPass==1&&vP.y<-.05)discard;
  vec3 V=normalize(uEye.xyz-vP);if(uPass==1)V=normalize(vec3(uEye.x,-uEye.y,uEye.z)-vP);
  bool front=gl_FrontFacing;if(uPass==1)front=!front;
  vec3 N=normalize(vN);if(!front)N=-N;
  vec3 L=uSun.xyz;vec3 alb=lin(vC);float rough=.6,metal=0.,trans=0.,spec=1.,cavity=1.;
  float dist=length(uEye.xyz-vP);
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
    float ring=length(w)*13.,rf=fract(ring),fw=fwidth(ring);float late=smoothstep(.35,.93,rf)*smoothstep(1.,.955,rf);late=mix(late,.42,smoothstep(.35,.9,fw));
    float tone=n12(vec2(floor(ring)*.73,id)),streak=n12(vec2(dir.x*31.+y*.10,dir.y*31.))*.55+n12(vec2(dir.x*83.,dir.y*83.+y*.22))*.45;
    alb*=mix(1.,(1.30-.78*late)*(.84+.30*tone),mid)*mix(1.,.74+.50*streak,mid);
    float pore=smoothstep(.70,.86,n12(vec2(dir.x*230.+dir.y*190.,y*26.)))*near;alb*=1.-.34*pore;
    float knot=(1.-smoothstep(kz*.75,kz,kd))*kn;alb=mix(alb,alb*vec3(.40,.31,.26)*(.8+.5*sin(kd*900.)*near),knot*mid);
    float c1=n12(vec2(dir.x*9.+1.3*n12(vec2(y*.6,1.)),dir.y*9.+y*.13));float crack=(1.-smoothstep(.0,.020,abs(c1-.5)))*smoothstep(.46,.62,n12(vec2(dir.x*2.+dir.y*3.,y*.9+id)))*(1.-knot)*mid;
    float worn=smoothstep(.54,.80,fbm(vec2(dir.x*1.7+dir.y*1.1+id,y*.85)))*far;alb=mix(alb,alb*vec3(1.42,1.40,1.28)+.010,worn*.55);
    float grime=smoothstep(.45,.85,fbm(vec2(dir.y*2.3+4.,y*.33+id)))*far;alb*=1.-.34*grime;
    alb*=1.-.86*crack;cavity=1.-.75*crack;rough=mix(.27+.10*streak,.60,max(max(worn*.75,crack),grime*.6));N=bump(N,-late*.00020-pore*.00022-crack*.0016,mid*.9);
  }else if(vM==5){
    // Three strands: rounded backs, dark grooves, fine yarns across the lay.
    bool band=vT.y>900.;float ph=band?vT.x*.0061+vL.y*90.:vT.x/128.;float fw=fwidth(ph);float k=1.-smoothstep(.22,.6,fw);
    float f=fract(ph)-.5;float back=sqrt(max(1.-3.6*f*f,0.));float rr=min(vT.y/16.*.001,.02);
    float yarn=sin(ph*44.)*(1.-smoothstep(.01,.04,fw));
    alb*=mix(.86,(.26+.92*back)*(1.+.14*yarn)*(.8+.4*n12(vec2(ph*1.7,3.))),k);N=bump(N,back*rr*.42,k*.9);cavity=mix(1.,.45+.55*back,k);rough=.82;if(vC.r>vC.b*2.){rough=.50;alb*=.80+.35*n12(vec2(ph*.31,vT.x*.02));}
  }else if(vM==1){
    vec2 u=vT/65535.;float W=vC.r*25.5,H=vC.g*25.5;float hb=floor(vC.b*255.+.5);bool sq=mod(hb,2.)>.5;float hr=floor(hb*.5)/64.;float Wv=W*mix(hr,1.,u.y);
    if(vC.r<.09){alb=vec3(.16,.15,.11);rough=.9;}
    else{
      vec2 m=vec2(sq?(u.x-.5)*Wv+W:(1.-u.x)*Wv,u.y*H);float fw=fwidth(m.x);
      float cl=m.x/.61;float seam=line(cl,.030,max(fwidth(cl),.004));
      float stitch=line(cl,.05,max(fwidth(cl),.004));
      float tone=h11(floor(cl)*1.7+W);float dirt=fbm(m*.42+W)*.6+fbm(m*2.1)*.4;
      alb=vec3(.70,.668,.600)*(.86+.12*tone)*(.70+.48*dirt);
      float edge=min(min(u.x,1.-u.x)*Wv,min(m.y,H-m.y));float tab=smoothstep(.13,.11,edge);
      float thick=max(max(seam,tab),0.);
      // Reef bands with their points.
      int nb=W>6.5?(H>9.4?3:2):2;for(int i=1;i<=nb;i++){float y=(H-m.y)-float(i)*.95;if(H<4.||hr<.2||sq)break;thick=max(thick,1.-smoothstep(.07,.09,abs(y)));}
      alb*=1.-.10*stitch-.05*thick;trans=.42*(1.-.62*thick);
      // Creases radiating from the corners under load.
      vec2 c=vec2(1.-u.x,1.-u.y);float an=atan(c.y*H,c.x*Wv);float cr=sin(an*34.)*exp(-length(c*vec2(Wv,H))*.42);
      float wr=(n12(m*vec2(1.6,.55))-.5)*.34+(n12(m*vec2(5.,2.))-.5)*.10;
      vec3 T=normalize(cross(vec3(0,1,0),N));N=normalize(N+T*(wr+cr*.30)+vec3(0,1,0)*cr*.12);rough=.88;
    }
  }else if(vM==4){alb=flagArt(floor(vC.b*255.+.5),vT/65535.);trans=.35;rough=.8;}
  else if(vM==3){
    float far=1.-smoothstep(150.,900.,dist);vec2 q=abs(vN.y)>.7?vP.xz:vec2(vP.x+vP.z,vP.y);
    float s=fbm(q*.12)*.5+fbm(vec2(q.x*.9,q.y*.05))*.5;alb*=.62+.62*s;
    float j=max(line(q.y/3.6,.006,fwidth(q.y/3.6)),line(q.x/12.,.002,fwidth(q.x/12.)))*far;alb*=1.-.35*j;
    float near=1.-smoothstep(12.,60.,dist);if(near>0.){float pore=n12(q*23.)*.5+n12(q*61.)*.5;alb*=mix(1.,.84+.32*pore,near);
      float ck=abs(fbm(q*.55+3.)-.5);alb*=1.-.35*near*(1.-smoothstep(.0,.006+fwidth(ck),ck))*step(.55,n12(q*.13));
      if(vN.y>.7){vec2 g=q/vec2(1.2,.6);g.x+=.5*mod(floor(g.y),2.);float jt=max(line(g.x,.006,fwidth(g.x)),line(g.y,.012,fwidth(g.y)));alb*=(.90+.2*h12(floor(g)))*(1.-.45*jt*near);}
      N=bump(N,pore*.0016,near*.8);}
    float tide=smoothstep(2.2,.4,vP.y+n12(q*.6));alb=mix(alb,vec3(.045,.05,.032),tide*.85);rough=mix(.82,.35,tide);
  }else if(vM==9){
    if(vC.b<.35){
      float x=(vT.x-1867.)*.01;float a=abs(x);float far=fwidth(a);
      alb=vec3(.045,.046,.048)*(.8+.5*fbm(vP.xz*.5))*(1.+.25*sin(a*1.85)*.3);
      float dash=smoothstep(.0,.02,.27-abs(fract(vP.x/12.)-.3));
      float mk=0.;for(int i=1;i<5;i++)mk=max(mk,(1.-smoothstep(.07,.07+far,abs(a-float(i)*3.4-.2)))*dash);
      mk=max(mk,1.-smoothstep(.07,.07+far,abs(a-.75)));mk=max(mk,1.-smoothstep(.07,.07+far,abs(a-17.4)));
      alb=mix(alb,vec3(.62),mk*.8);rough=.78;
    }else{alb*=.86+.25*fbm(vec2(vP.x+vP.z,vP.y*.25)*.3);rough=.48;}
  }else if(vM==6){metal=vC.r>.4&&vC.b<.4?1.:.0;rough=metal>.5?.28:.5;}
  else if(vM==8){alb=vec3(.012,.016,.018);rough=.06;}
  else if(vM==10){rough=.22;
    if(abs(vC.r-.549)<.012&&abs(vC.g-.580)<.012){ // naval grey: plates, weld lines, rust weeping from the edges, scuffs
      vec2 q=vec2(abs(vN.y)>.7?vP.x:dot(vP.xz,vec2(.515,-.857)),vP.y);vec2 g=q/vec2(5.4,1.55);g.x+=.5*mod(floor(g.y),2.);float s=max(line(g.x,.0016,fwidth(g.x)),line(g.y,.006,fwidth(g.y)))*(1.-smoothstep(60.,200.,dist));
      alb=vec3(.205,.226,.238)*(.90+.12*h12(floor(g)))*(.80+.36*fbm(q*vec2(.7,.16)))*(1.-.30*s);
      float run=smoothstep(.60,.86,fbm(vec2(q.x*2.6,q.y*.22+4.)))*smoothstep(.0,.55,fract(g.y));alb=mix(alb,vec3(.17,.065,.022),run*.55);
      alb=mix(alb,vec3(.10,.075,.05),smoothstep(1.3,.3,q.y+.4*n12(q*1.4))*.6);N=bump(N,n12(q*vec2(.28,.65))*.010,.5);rough=.42+.2*run;}
    else alb*=.93+.12*fbm(vP.xz*.8+vP.y*.7);}
  else if(vM==11){ // ground: scrub, dry grass and roofs too small to resolve
    float a=fbm(vP.xz*.012),b=fbm(vP.xz*.09);alb*=.55+.5*a+.45*b;alb=mix(alb,alb*vec3(1.15,1.02,.8),smoothstep(.4,.7,n12(vP.xz*.004)));rough=.95;
    if(vC.r<.5&&vP.y<130.){ // built-up land: street grid, roofs, gardens, now and then a park
      vec2 q=mat2(.985,-.174,.174,.985)*vP.xz;vec2 cell=q/vec2(17.,26.);vec2 id2=floor(cell),f=fract(cell)-.5;float fw=max(fwidth(cell.x),fwidth(cell.y));float k=1.-smoothstep(.4,1.6,fw);
      float park=smoothstep(.70,.76,n12(q*.0031+4.));float r=h12(id2),e=h12(id2+31.);
      vec3 roof=e<.42?vec3(.25,.085,.05):e<.70?vec3(.16,.17,.18):e<.88?vec3(.34,.34,.33):vec3(.09,.10,.12);
      float in_=step(abs(f.x),.33+.1*r)*step(abs(f.y),.30+.12*e)*step(.10,r);
      vec3 yard=mix(vec3(.065,.085,.035),vec3(.16,.145,.10),n12(q*.21));yard*=.55+.75*n12(q*.55);
      vec3 mean=vec3(.135,.118,.092);vec3 town=mix(mean,mix(yard,roof*(.8+.4*step(0.,f.x)),in_),k);
      vec2 st=abs(fract(q/vec2(102.,208.))-.5)*vec2(102.,208.);float sw=length(fwidth(q));float road=max(1.-smoothstep(4.,5.+sw,51.-st.x),1.-smoothstep(4.,5.+sw,104.-st.y));town=mix(town,vec3(.085,.085,.088),road*.85*(1.-smoothstep(8.,40.,sw)));
      alb=mix(town,vec3(.06,.085,.03)*(.6+.8*n12(q*.08)),park);}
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
    alb=mix(alb,inside,glass);rough=mix(.70,.07,glass*far+glass*(1.-far)*.8);
    // No two panes hang quite true: the sky breaks up from one to the next.
    vec2 tilt=(vec2(h12(id+3.),h12(id+17.))-.5)*.030*far*glass;N=normalize(N+vec3(t.x,0.,t.y)*tilt.x+vec3(0,1,0)*tilt.y);
  }else if(vM==13){
    if(leafGap(vP,abs(dot(normalize(vN),V)),dist))discard;
    float a=n12(vP.xz*1.7+vP.y*2.1),b=n12(vP.zy*6.1+vP.x*4.);alb*=.42+.75*a+.45*b;alb=mix(alb,alb*vec3(1.35,1.15,.7),b*.5);
    N=normalize(N+(vec3(n12(vP.xy*5.),n12(vP.yz*5.+3.),n12(vP.zx*5.+7.))-.5)*.9);trans=.30;rough=.8;cavity=.55+.45*b;
  }else if(vM==14){ // armour stone: tumbled basalt, weed and wet below the tide mark
    vec2 q=vP.xz+vP.y*vec2(.55,-.35);vec2 id;float e;cells(q*1.75,id,e);float k=1.-smoothstep(.25,1.1,fwidth(q.x)+fwidth(q.y));
    float r=h12(id),g=fbm(q*3.3);float face=smoothstep(.0,.20,e);
    alb=mix(vec3(.105,.098,.084),mix(vec3(.075,.074,.070),vec3(.235,.205,.155),r)*(.62+.75*g),k);alb*=mix(1.,.16+.84*face,k);cavity=mix(1.,.3+.7*face,k);
    vec3 tilt=vec3(h12(id+5.)-.5,.35,h12(id+9.)-.5);N=normalize(mix(N,normalize(N+tilt*1.15),k));N=bump(N,g*.03+face*.06,k*.7);
    float wet=smoothstep(.75,.05,vP.y+.25*n12(q*.7));alb=mix(alb,vec3(.022,.026,.014)*(1.+g),wet*.8);rough=mix(.88,.22,wet);
  }else if(vM==17){ // cloth, skin and hair on people: matt, with a soft fold and weave
    float a=n12(vL.xy*vec2(17.,9.)+vL.z*13.),b=n12(vL.zy*vec2(61.,37.)+vL.x*29.);alb*=.80+.28*a+.12*b;rough=.95;trans=.06;
    float cn=1.-smoothstep(2.5,11.,dist);vec2 cq=vec2(atan(vL.z,-vL.x)*.16+vL.x*.3,vL.y);float wv=sin(cq.x*3600.)*sin(cq.y*3600.)*(1.-smoothstep(.6,2.2,length(fwidth(cq))*3600.));
    float cr=fbm(vec2(vL.y*26.+vL.x*9.,vL.z*13.+vL.y*7.));float cr2=fbm(vec2(vL.y*60.-vL.z*22.,vL.x*31.+vL.z*18.));alb*=1.-.16*cn*(1.-smoothstep(.30,.5,cr));alb*=1.+.10*wv*cn;
    N=bump(N,(cr*.0036+cr2*.0010)+wv*.00004,.9);cavity=.72+.28*smoothstep(.25,.55,cr);
  }else if(vM==20){ // skin. vL is the rest pose, so the face can be painted where it belongs
    float a=n12(vL.xy*430.+vL.z*310.),b=fbm(vL.zy*vec2(30.,24.)+vL.x*11.),near=1.-smoothstep(2.,9.,dist),id=fract(vC.r*37.+vC.g*11.);
    alb*=.90+.14*b;alb=mix(alb,alb*vec3(1.15,.84,.78),smoothstep(.42,.72,b)*.45);rough=.46+.10*b;trans=.10;
    N=bump(N,(a*.6+n12(vL.zy*900.)*.4)*.00009,near);alb*=1.-.05*near*a;
    if(vL.y>1.505&&vL.x<-.02){vec2 q=vec2(abs(vL.z),vL.y);float asym=sign(vL.z)*.0004;
      // Warmer over the nose, cheeks and ears, where the blood is near the surface.
      alb=mix(alb,alb*vec3(1.13,.80,.74),(.55*exp(-dot(q-vec2(.047,1.622),q-vec2(.047,1.622))*1500.)+.60*exp(-dot(q-vec2(0.,1.613),q-vec2(0.,1.613))*2600.)));
      vec2 e=q-vec2(.0315,1.6510+asym);float bk=fract(uEye.w*(.21+.09*id)+id*7.);float shut=smoothstep(.0,.012,bk)*(1.-smoothstep(.020,.045,bk));
      // The opening: a curve above, a flatter one below, the outer corner a little higher.
      float x=e.x/.0142,up=(.0047+asym)*(1.-shut*1.6)*(1.-x*x*.92),lo=-.0048*(1.-x*x*.96),tilt=e.x*.10;float y=e.y-tilt;float in_=min(up-y,y-lo);float open=smoothstep(-.0002,.0005,in_)*step(abs(x),1.);
      alb*=1.-.30*exp(-dot(e-vec2(0.,.002),e-vec2(0.,.002))*2300.)*(1.-open);
      float crease=(y-(.0098-.0042*x*x));alb*=1.-.38*exp(-pow(crease/.0011,2.))*smoothstep(1.25,.7,abs(x))*(1.-shut);
      vec2 ic=e-vec2(-.0006+.0016*sin(floor(uEye.w*.37+id*9.)*2.4)*sign(vL.z),.0004);float ir=length(ic);vec3 eye=vec3(.31,.285,.265)*(1.-.35*smoothstep(.55,1.,abs(x)));eye=mix(eye,vec3(.42,.20,.17),smoothstep(.72,1.,-x)*.7);
      vec3 irs=mix(vec3(.085,.045,.020),mix(vec3(.12,.17,.19),vec3(.14,.13,.06),step(.8,id)),step(.62,id)*step(.3,vC.g));irs*=.40+.45*n12(vec2(atan(ic.y,ic.x)*9.,ir*300.));
      eye=mix(eye,irs*(1.-.7*smoothstep(.0045,.0059,ir)),1.-smoothstep(.0056,.0062,ir));eye=mix(eye,vec3(.003),1.-smoothstep(.0021,.0026,ir));eye*=1.-.55*smoothstep(.0030,.0,up-y);
      alb=mix(alb,eye,open);rough=mix(rough,.06,open);if(open>.5)N=normalize(mix(N,normalize(N+vec3(0.)),1.));
      // Lashes and the wet edge of the lids.
      float lash=exp(-pow((y-up)/.00085,2.))*step(abs(x),1.06);alb*=1.-.86*lash;alb*=1.-.40*exp(-pow((y-lo)/.0007,2.))*step(abs(x),1.);
      // Brows of single hairs, thick inside and thin outside.
      vec2 w=q-vec2(.0325,1.6705);float bx=w.x/.0215,arc=w.y+w.x*w.x*7.-w.x*.05;float strand=n12(vec2((w.x*.75+w.y*1.1)*2300.,(w.y-w.x*.35)*240.));
      float brow=smoothstep(.0050-.0024*bx,.0010,abs(arc))*smoothstep(1.05,.75,abs(bx))*smoothstep(.22,.55,strand);alb=mix(alb,alb*.13,brow*.86);
      // Lips: colour with a soft border, fine creases, a dark line between.
      vec2 l=q-vec2(0.,1.5869);float bow=.0066*(1.-pow(l.x/.0245,2.))-.0016*exp(-pow(l.x/.0040,2.));float lipu=smoothstep(.0014,-.0010,l.y-bow)*step(0.,l.y),lipl=smoothstep(.0016,-.0012,-l.y-.0083*(1.-pow(l.x/.0225,2.)))*step(l.y,0.);float lip=max(lipu,lipl)*step(l.x,.0245);
      alb=mix(alb,alb*vec3(.88,.52,.50)*(.92+.16*n12(vec2(q.x*1600.,q.y*90.))),lip*.85);rough=mix(rough,.34,lip);
      alb*=1.-.80*exp(-pow((l.y+q.x*q.x*1.5)/.00085,2.))*smoothstep(.0262,.020,q.x);
      vec2 no=(q-vec2(.0098,1.6052))/vec2(.0052,.0030);alb*=1.-.85*smoothstep(1.25,.45,length(no));
      alb*=1.-.22*exp(-pow((q.x-.0225-(1.612-q.y)*.33)/.0022,2.))*smoothstep(1.585,1.595,q.y)*smoothstep(1.616,1.606,q.y);
      alb*=1.-.35*near*smoothstep(.80,.88,n12(vL.zy*vec2(520.,520.)))*step(.72,fract(vC.b*41.))*exp(-dot(q-vec2(.03,1.63),q-vec2(.03,1.63))*900.);}
    else if(vL.y<1.0){ // hands: knuckles and nails
      alb*=mix(1.,.86+.2*n12(vL.xy*vec2(120.,330.)),near);}
  }else if(vM==21){ // hair
    if(hairGap(vT,vC,dist))discard;float s=vT.x*9.,r=h12(vec2(floor(s)*3.7,dot(vC,vec3(311.,173.,97.))));alb*=(.80+.40*r)*mix(.78,1.10,smoothstep(0.,.5,vT.y));rough=.92;trans=.22;cavity=mix(.55,1.,smoothstep(0.,.6,vT.y));
  }else if(vM==19){ // sprays of leaves cut from a card: 0 1 hanging gum leaves, 2 pine
    float kd=floor(vT.x/16384.);vec2 q=vec2(fract(vT.x/16384.)*16384./16000.,vT.y/65535.);float d;if(sprayGap(q,kd,vP,length(uEye.xyz-vP),d))discard;
    float t2=h12(floor(vP.xz*2.3)+floor(vP.y*1.7));alb*=(.55+.75*d)*(.78+.44*t2);alb=mix(alb,alb*vec3(1.5,1.18,.72),step(.86,h12(floor(q*7.)+floor(vP.xz))));rough=.52;trans=.55;cavity=.75+.25*d;
    N=normalize(mix(N,vec3(0,1,0),.35));
  }else if(vM==18){ // wet skin: dark cape, pale flank and belly, scratches
    float h=vN.y;float c=smoothstep(-.35,.10,h+.10*sin(vL.x*2.6+.8)),d=smoothstep(.30,.62,h+.16*sin(vL.x*1.9+2.2));
    vec3 dark=vec3(.040,.050,.058),mid=vec3(.135,.155,.168),pale=vec3(.50,.49,.46);vec3 k=mix(mix(pale,mid,c),dark,d);alb=vC.r<.3?dark:k;
    float ln=abs(vL.y+.066-.02*smoothstep(-1.2,-1.08,vL.x));alb*=1.-.8*smoothstep(.006,.002,ln)*step(vL.x,-1.075);
    alb*=.88+.2*fbm(vL.xz*vec2(3.,14.))+.10*n12(vL.xy*vec2(40.,6.));rough=.17;
  }else if(vM==16){ // plumage. Wings carry span and chord in permille: flight feathers aft, coverts forward
    float s=vT.x*.001,c=vT.y*.001;bool wing=abs(vL.z)>.125;rough=.72;trans=.22;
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
  }else if(vM==15){ // rough mown grass, worn in patches
    float a=fbm(vP.xz*.16),b=n12(vP.xz*2.7),d=n12(vP.xz*11.);alb=mix(vec3(.085,.125,.034),vec3(.23,.20,.095),smoothstep(.42,.72,a))*(.62+.45*b+.3*d);rough=.95;
    float nr=1.-smoothstep(5.,45.,dist);if(nr>0.){vec2 g=vP.xz;float bl=n12(g*vec2(190.,46.)+n12(g*3.)*9.)*.55+n12(g*vec2(52.,210.)+4.)*.45;float cl=n12(g*6.5);alb*=mix(1.,(.52+.95*bl)*(.75+.5*cl),nr);alb=mix(alb,vec3(.33,.29,.15),smoothstep(.72,.88,bl)*.35*nr);N=bump(N,bl*.016+cl*.03,nr*.85);cavity=mix(1.,.55+.6*bl,nr);}
  }
  float ao=uPass==0?texture(uAO,gl_FragCoord.xy*uRes.zw).r:.85;ao*=mix(1.,cavity,.5);
  float sh=shade(vM==20||vM==21?vP+N*.007:vM==1?vP+N*sign(dot(N,L)+1e-4)*.09:vP,N*(trans>0.?sign(dot(N,L)+1e-4):1.));
  vec3 H=normalize(V+L);float nl=dot(N,L),nv=max(dot(N,V),.02),nh=max(dot(N,H),0.),vh=max(dot(V,H),0.);
  // Geometric specular antialiasing keeps rope and rail glints steady.
  vec3 dn=fwidth(N);float a=min(rough*rough+min(dot(dn,dn)*.35,.35),1.);if(vM==12)a=max(a,.02+.10*smoothstep(150.,900.,dist));float a2=a*a;
  float D=a2/(PI*pow(nh*nh*(a2-1.)+1.,2.));float k=a*.5;
  float G=1./((nv*(1.-k)+k)*(max(nl,0.)*(1.-k)+k)*4.);
  vec3 F0=mix(vec3(vM==12&&rough<.5?.11:vM==8?.07:.04),alb,metal);vec3 F=F0+(1.-F0)*pow(1.-vh,5.);
  vec3 dif=alb*(1.-metal);
  vec3 c=(dif*(1.-F)/PI+D*G*F)*max(nl,0.)*uSunCol.rgb*sh;
  // Sunlight through canvas, warmed by the cloth.
  if(trans>0.){c+=dif*vec3(1.,.86,.62)*trans*max(-nl,0.)*uSunCol.rgb*sh/PI*1.25;c+=dif*trans*.35*irr(-N)*ao;}
  c+=dif*irr(N)*ao*(trans>0.?.8:1.);
  vec3 R=reflect(-V,N);vec3 Fr=F0+(max(vec3(1.-rough),F0)-F0)*pow(1.-nv,5.);
  c+=env(R,rough*7.5)*Fr*mix(ao,1.,.2)*(rough<.7?1.:.45);
  if(vM==20){ // light that enters skin and leaves it redder, past the edge of the shadow
    float w=max((nl+.32)/1.32,0.);c+=alb*vec3(.62,.17,.085)*max(w*w-max(nl,0.),0.)*uSunCol.rgb*mix(sh,1.,.12)/PI*1.5;}
  if(vM==21){ // highlights run round a strand, not over it: one white, one tinted by the hair
    vec3 dx=dFdx(vP),dy=dFdy(vP);float vx=dFdx(vT.y),vy=dFdy(vT.y);vec3 T=dx*vy-dy*vx;T=normalize(T+vec3(0.,1e-7,0.));float sft=(h12(vec2(floor(vT.x*9.),vC.g*91.))-.5)*.22;
    float t1=dot(normalize(T+N*(.10+sft)),H),t2=dot(normalize(T-N*(.14-sft)),H);float s1=pow(max(1.-t1*t1,0.),70.),s2=pow(max(1.-t2*t2,0.),16.);
    c+=(vec3(.055)*s1+alb*.55*s2)*uSunCol.rgb*sh*smoothstep(-.35,.35,nl);}
  // Light bounced off the sea onto the undersides.
  c+=dif*uWater.rgb*uSunCol.rgb*.055*max(-N.y*.6+.4,0.)*exp(-max(vP.y,0.)*.12)*max(L.y,0.)*ao;
  float fog=1.-exp(-dist*mix(6e-6,1.6e-4,uCfg.y*uCfg.y));
  c=mix(c,env(normalize(vec3(-V.x,.03,-V.z)),3.),fog);
  o=vec4(min(c,vec3(60.)),vM==5?vCov:1.);
}
