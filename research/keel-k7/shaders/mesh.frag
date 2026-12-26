in vec3 vP,vN;in vec2 vT;flat in vec3 vC;flat in int vM;in float vCov;in vec3 vL;
uniform int uPass;out vec4 o;
uniform sampler2D uSky;uniform sampler2DShadow uShadow;uniform sampler2D uAO;
vec3 lin(vec3 c){return pow(c,vec3(2.2));}
vec3 env(vec3 d,float lod){
  vec3 up=textureLod(uSky,skyUV(vec3(d.x,max(d.y,.004),d.z)),lod).rgb;
  if(d.y>.15)return up;
  // Below the horizon the surroundings are sea.
  vec3 sea=uWater.rgb*.35*(textureLod(uSky,vec2(.5,.7),8.).rgb)+.12*textureLod(uSky,skyUV(vec3(d.x,.12,d.z)),max(lod,3.)).rgb;
  return mix(sea,up,smoothstep(-.12-lod*.03,.02+lod*.02,d.y));
}
vec3 irr(vec3 n){return env(normalize(n*vec3(1,.75,1)+vec3(0,.12,0)),7.)*.62+env(vec3(0,1,0),8.)*.38*(n.y*.5+.5);}
float shade(vec3 p,vec3 n){
  vec4 q=uSVP*vec4(p+n*uUp.w*2.2,1.);vec3 s=q.xyz*.5+.5;
  if(s.x<0.||s.y<0.||s.x>1.||s.y>1.||s.z>1.)return 1.;
  float px=1./float(textureSize(uShadow,0).x);float r=0.;float a=h12(gl_FragCoord.xy)*6.283;
  int N=uPass==1?4:9;
  for(int i=0;i<N;i++){float f=sqrt((float(i)+.5)/float(N))*2.3*px;float g=a+float(i)*2.39996;
    r+=texture(uShadow,vec3(s.xy+vec2(cos(g),sin(g))*f,s.z-.0006));}
  return r/float(N);
}
float line(float x,float w,float fw){float d=abs(fract(x-.5)-.5);return 1.-smoothstep(w,w+fw,d);}
float star(vec2 p,float n){float a=atan(p.x,p.y),k=PI/n;a=mod(a+k,2.*k)-k;vec2 q=length(p)*vec2(cos(a),abs(sin(a)));
  float ri=n>6.?.5:.4;vec2 A=vec2(1,0),B=ri*vec2(cos(k),sin(k));vec2 e=B-A;return (q.x-A.x)*e.y-(q.y-A.y)*e.x>0.?0.:1.;}
vec3 flagArt(float id,vec2 u){
  vec3 red=vec3(.60,.012,.03),blue=vec3(.006,.022,.12),white=vec3(.80,.79,.75);float w=max(fwidth(u.x),1e-3);
  if(id>.5){ // City of Melbourne: red cross on white; charges simplified.
    vec3 c=white;vec2 q=abs(u-.5);
    if(q.x<.055||q.y<.085)c=red;
    vec2 e=fract(u*2.)-.5;float b=length(e*vec2(1.,1.2)+vec2(.04*sin(e.y*30.),0.));
    if(q.x>.09&&q.y>.12&&b<.17+.05*sin(atan(e.y,e.x)*5.+floor(u.x*2.)*2.+floor(u.y*2.)))
      c=u.x<.5?(u.y<.5?vec3(.03):vec3(.02)):(u.y<.5?vec3(.55,.36,.05):vec3(.10,.05,.03));
    return c;}
  // Australian Red Ensign.
  vec3 c=red;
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
    float streak=fbm(vec2(vL.x*1.7,vL.y*.35+vL.z*.2));
    alb*=.70+.52*streak;if(vM==0){float run=fbm(vec2(vL.x*7.,vL.y*.55));alb*=.72+.50*run;alb=mix(alb,alb*vec3(.62,.70,.80),smoothstep(.55,.8,fbm(vL.xy*vec2(.9,2.2)+9.))*.6);}
    rough=vM==0?(vC.r<.25?.64:.44)+.26*streak:.72;
    if(vM==0){float f=fract(q.y)-.5;N=normalize(N+vec3(0,1,0)*f*.05*far);
      // Wet and weed-stained at the waterline.
      float wet=smoothstep(.75,.05,vP.y+.22*n12(vL.xz*2.3));alb*=mix(1.,.45,wet);rough=mix(rough,.16,wet);}
  }else if(vM==2){
    float g=n12(vec2(vT.x*.010,vT.y*.035))*.55+n12(vec2(vT.x*.034,vT.y*.16))*.45;float far=1.-smoothstep(20.,60.,dist);
    alb*=mix(1.,.58+.84*g,.35+.65*far);rough=.30+.25*g;
    // Drying checks along the grain, varnish worn pale in patches.
    float near=1.-smoothstep(6.,26.,dist);float c1=n12(vec2(vT.x*.0085+3.*n12(vec2(vT.y*.006,1.)),vT.y*.0045));
    float crack=(1.-smoothstep(.0,.028,abs(c1-.5)))*smoothstep(.42,.62,n12(vec2(vT.x*.004,vT.y*.013+7.)))*near;
    float worn=smoothstep(.56,.82,fbm(vec2(vT.x*.0016,vT.y*.011)))*near;
    alb=mix(alb,alb*vec3(1.75,1.7,1.5)+.012,worn*.55);alb*=1.-.8*crack;cavity=1.-.7*crack;rough=mix(rough,.62,max(worn*.7,crack));
    
  }else if(vM==5){
    // Three strands: rounded backs, dark grooves, fine yarns across the lay.
    bool band=vT.y>900.;float ph=band?vT.x*.0061+vL.y*90.:vT.x/128.;float fw=fwidth(ph);float k=1.-smoothstep(.22,.6,fw);
    float f=fract(ph)-.5;float back=sqrt(max(1.-3.6*f*f,0.));float rr=min(vT.y/16.*.001,.02);
    float yarn=sin(ph*44.)*(1.-smoothstep(.01,.04,fw));
    alb*=mix(.86,(.26+.92*back)*(1.+.14*yarn)*(.8+.4*n12(vec2(ph*1.7,3.))),k);N=bump(N,back*rr*.42,k*.9);cavity=mix(1.,.45+.55*back,k);rough=.82;
  }else if(vM==1){
    vec2 u=vT/65535.;float W=vC.r*25.5,H=vC.g*25.5;float hb=floor(vC.b*255.+.5);bool sq=mod(hb,2.)>.5;float hr=floor(hb*.5)/64.;float Wv=W*mix(hr,1.,u.y);
    if(vC.r<.09){alb=vec3(.16,.15,.11);rough=.9;}
    else{
      vec2 m=vec2(sq?(u.x-.5)*Wv+W:(1.-u.x)*Wv,u.y*H);float fw=fwidth(m.x);
      float cl=m.x/.61;float seam=line(cl,.030,max(fwidth(cl),.004));
      float stitch=line(cl,.05,max(fwidth(cl),.004));
      float tone=h11(floor(cl)*1.7+W);float dirt=fbm(m*.42+W)*.6+fbm(m*2.1)*.4;
      alb=vec3(.72,.665,.545)*(.86+.12*tone)*(.70+.48*dirt);
      float edge=min(min(u.x,1.-u.x)*Wv,min(m.y,H-m.y));float tab=smoothstep(.13,.11,edge);
      float thick=max(max(seam,tab),0.);
      // Reef bands with their points.
      for(int i=1;i<3;i++){float y=sq?m.y-float(i)*.9:(H-m.y)-float(i)*1.15;if(H<4.||hr<.2)break;
        float b=1.-smoothstep(.07,.09,abs(y));thick=max(thick,b);
        float px=abs(fract(m.x/.55)-.5)*.55;float pt=(1.-smoothstep(.008,.008+fw,px))*step(-.32,sq?-y:y)*step(sq?-y:y,.02);alb*=1.-.45*pt;}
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
  else if(vM==10){rough=.22;}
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
  }else if(vM==12){ // towers: storeys of 3.6 m, bays of 3 m, glass that mirrors the sky
    vec2 t=normalize(vec2(-vN.z,vN.x)+1e-5);float x=dot(vP.xz,t),y=vP.y;vec2 q=vec2(x/3.,y/3.6),fw=fwidth(q);
    float far=1.-smoothstep(.35,1.1,max(fw.x,fw.y));vec2 c=abs(fract(q)-.5);
    float glass=mix(.62,(1.-smoothstep(.34,.36+fw.x,c.x))*(1.-smoothstep(.30,.32+fw.y,c.y)),far);
    float id=h12(floor(q)+floor(vC.rg*90.));float mech=step(.93,h11(floor(y/14.4)+vC.b*50.));glass*=1.-.75*mech;
    float broad=.86+.28*h11(floor(x/12.)+vC.r*70.);alb*=broad;
    alb=mix(alb*1.12,vec3(.018,.026,.032)*(1.+id*far),glass);rough=mix(.72,.13+.10*id*far,glass);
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
  }else if(vM==16){rough=.75;trans=.25;alb*=.85+.3*n12(vL.xz*vec2(9.,70.));
  }else if(vM==15){ // rough mown grass, worn in patches
    float a=fbm(vP.xz*.16),b=n12(vP.xz*2.7),d=n12(vP.xz*11.);alb=mix(vec3(.085,.125,.034),vec3(.23,.20,.095),smoothstep(.42,.72,a))*(.62+.45*b+.3*d);rough=.95;
  }
  float ao=uPass==0?texture(uAO,gl_FragCoord.xy*uRes.zw).r:.85;ao*=mix(1.,cavity,.5);
  float sh=shade(vP,N*(trans>0.?sign(dot(N,L)+1e-4):1.));
  vec3 H=normalize(V+L);float nl=dot(N,L),nv=max(dot(N,V),.02),nh=max(dot(N,H),0.),vh=max(dot(V,H),0.);
  // Geometric specular antialiasing keeps rope and rail glints steady.
  vec3 dn=fwidth(N);float a=min(rough*rough+min(dot(dn,dn)*.35,.35),1.);if(vM==12)a=max(a,.12);float a2=a*a;
  float D=a2/(PI*pow(nh*nh*(a2-1.)+1.,2.));float k=a*.5;
  float G=1./((nv*(1.-k)+k)*(max(nl,0.)*(1.-k)+k)*4.);
  vec3 F0=mix(vec3(vM==12&&rough<.5?.09:.04),alb,metal);vec3 F=F0+(1.-F0)*pow(1.-vh,5.);
  vec3 dif=alb*(1.-metal);
  vec3 c=(dif*(1.-F)/PI+D*G*F)*max(nl,0.)*uSunCol.rgb*sh;
  // Sunlight through canvas, warmed by the cloth.
  if(trans>0.){c+=dif*vec3(1.,.86,.62)*trans*max(-nl,0.)*uSunCol.rgb*sh/PI*1.25;c+=dif*trans*.35*irr(-N)*ao;}
  c+=dif*irr(N)*ao*(trans>0.?.8:1.);
  vec3 R=reflect(-V,N);vec3 Fr=F0+(max(vec3(1.-rough),F0)-F0)*pow(1.-nv,5.);
  c+=env(R,rough*7.5)*Fr*mix(ao,1.,.2)*(rough<.7?1.:.45);
  // Light bounced off the sea onto the undersides.
  c+=dif*uWater.rgb*uSunCol.rgb*.055*max(-N.y*.6+.4,0.)*exp(-max(vP.y,0.)*.12)*max(L.y,0.)*ao;
  float fog=1.-exp(-dist*mix(6e-6,1.6e-4,uCfg.y*uCfg.y));
  c=mix(c,env(normalize(vec3(-V.x,.03,-V.z)),3.),fog);
  o=vec4(min(c,vec3(60.)),vM==5?vCov:1.);
}
