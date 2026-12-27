in vec3 vP;in vec2 vQ;out vec4 o;
uniform sampler2DArray uD,uS;uniform sampler2D uSky,uRefl,uDepth;uniform highp sampler2D uLandMap;uniform highp sampler2D uSwellMap;uniform sampler2DShadow uShadow,uShadow2;
float hullW(float s){return uHull.y*clamp(1.-pow(abs(s*1.03-.02),3.4),0.,1.);}
float wide(vec3 p,vec3 n,int N,float skip){ // buildings and bridges; skip: ignore casters nearer than this
  vec4 q=uSVP2*vec4(p+n*uSun.w*1.6,1.);vec3 s=q.xyz*.5+.5;if(s.x<0.||s.y<0.||s.x>1.||s.y>1.||s.z>1.)return 1.;
  float px=1./float(textureSize(uShadow2,0).x),r=0.,a=.7;
  int k=0;for(int i=N-1;i>=0;i--){float f=sqrt((float(i)+.5)/float(N))*1.7*px,g=a+float(i)*2.4;k++;r+=texture(uShadow2,vec3(s.xy+vec2(cos(g),sin(g))*f,s.z-.0004-skip*.125/(uSun.w*.5*float(textureSize(uShadow2,0).x))));if(k==3&&(r<.01||r>2.99))break;}
  float e=max(abs(s.x-.5),abs(s.y-.5))*2.;return mix(r/float(k),1.,smoothstep(.9,1.,e));}
float shade(vec3 p){vec4 q=uSVP*vec4(p,1.);vec3 s=q.xyz*.5+.5;if(s.x<0.||s.y<0.||s.x>1.||s.y>1.||s.z>1.)return wide(p,vec3(0,1,0),4,0.);
  float px=1./float(textureSize(uShadow,0).x),r=0.,a=.4;
  int k=0;for(int i=9;i>=0;i--){float f=sqrt((float(i)+.5)/10.)*5.*px,g=a+float(i)*2.4;k++;r+=texture(uShadow,vec3(s.xy+vec2(cos(g),sin(g))*f,s.z-.0005));if(k==5&&(r<.01||r>4.99))break;}return r<.01?0.:min(r/float(k),wide(p,vec3(0,1,0),4,28.));}
void main(){
  if(hidden(uDepth,gl_FragCoord))discard; // the sea behind the ship and the quay
  // The sea ends at the shore. Where the map of the land has it standing out of the water, and all round about too, there is no sea, whatever is or is not drawn there.
  if(uLand.w>0.){vec2 m=(vP.xz-uLand.xy)/uLand.z*.5+.5;if(m.x>.01&&m.y>.01&&m.x<.99&&m.y<.99){float e=uLand.w*1.5,h=max(max(texture(uLandMap,m+vec2(e,e)).r,texture(uLandMap,m+vec2(-e,e)).r),max(texture(uLandMap,m+vec2(e,-e)).r,texture(uLandMap,m+vec2(-e,-e)).r));if(200.-400.*h>.45)discard;}}
  vec3 V=uEye.xyz-vP;float dist=length(V);V/=dist;
  // Sum the cascades; what the mip maps averaged away is returned as variance.
  vec2 s=vec2(0);float var=0.,fold=1.,h=0.;
  for(int i=0;i<4;i++){vec3 c=vec3(vQ/uCasc[i],float(i));vec4 a=texture(uS,c);s+=a.xy;var+=max(a.z-dot(a.xy,a.xy),0.);
    if(i<3){vec4 d=texture(uD,c);fold+=d.w-1.;h+=d.y;}}
  if(!(abs(s.x+s.y+var+fold+h)<1e4)){s=vec2(0);var=.002;fold=1.;h=0.;} // a sample with no footprint has no answer: call it calm
  // Gusts darken and lighten the surface over tens of metres.
  float gust=.72+.56*fbm(vQ*.021+uEye.w*.03);s*=mix(1.,gust,.6);var*=gust;
  float foam=0.,near=0.;vec2 sp=vec2(0);float a=9.,out_=99.;
  if(uHull.x>0.){
    vec2 r=vP.xz-uShip.xy;sp=vec2(r.x*uShip.z+r.y*uShip.w,-r.x*uShip.w+r.y*uShip.z);a=clamp(sp.x/uHull.x,-6.,80.);out_=abs(sp.y)-hullW(a);
    float v=min(uHull.z/3.,1.4);
    vec2 m=vec2(sp.x-uEye.w*uHull.z,sp.y);
    float skirt=exp(-max(out_,0.)*mix(2.1,4.5,smoothstep(-1.,-.2,a)))*step(abs(a),1.02);
    float bow=exp(-pow((a+.88)*uHull.x*.40,2.))*exp(-max(out_,0.)*1.15);
    float arm=abs(sp.y)-uHull.y*.35-(sp.x+uHull.x)*.33;float crest=exp(-arm*arm*2.2)*smoothstep(-1.02,-.9,a)*exp(-(a+1.)*1.1);
    float trail=step(.95,a)*exp(-(a-1.)*.38)*exp(-pow(sp.y/(uHull.y*(.75+.16*(a-1.))),2.)*1.6);
    foam=max(max(skirt*.62*v,bow*1.25*v),max(crest*.72*v,trail*.85*v));
    if(foam>.02){float tex=fbm(m*vec2(1.3,2.6))*.6+fbm(m*5.3)*.4;foam=smoothstep(.40,.86,foam*.75+tex*.62-.12)*smoothstep(.02,.18,foam);}else foam=0.; // the sea is mostly clear of her, and pays nothing for her
    near=trail*v;s*=1.-.55*near;var+=near*.012;
  }
  if(uHull2.x>0.&&uHull2.z>.05){ // another vessel's wake: a broad flat road astern, edges of foam, a low bow wave
    vec2 r=vP.xz-uShip2.xy;vec2 p=vec2(r.x*uShip2.z+r.y*uShip2.w,-r.x*uShip2.w+r.y*uShip2.z);float b=p.x/uHull2.x;float v=min(uHull2.z/4.5,1.3);
    float half_=uHull2.y*clamp(1.-pow(min(abs(b*1.01),1.),b<0.?9.:14.),0.,1.);float o=abs(p.y)-half_;vec2 m=vec2(p.x-uEye.w*uHull2.z,p.y);
    float side=exp(-max(o,0.)*.75)*step(abs(b),1.);float bow2=exp(-pow((b+.965)*uHull2.x*.10,2.))*exp(-max(o,0.)*.30);
    float aft=max(p.x-uHull2.x*.97,0.),wd=uHull2.y*(.62+aft*.0035);float road=step(.97,b)*exp(-pow(p.y/wd,4.))*exp(-aft/520.);float churn=step(.97,b)*exp(-pow(p.y/(uHull2.y*(.34+aft*.004)),2.))*exp(-aft/95.);
    float arm2=abs(p.y)-uHull2.y*.7-(p.x+uHull2.x)*.30;float crest2=exp(-arm2*arm2*.05)*smoothstep(-1.02,-.97,b)*exp(-(b+1.)*1.7);
    float f2=max(max(side*.50,bow2*1.05),max(churn*1.0,crest2*.42))*v;if(f2>.02){float tx=fbm(m*vec2(.35,.8))*.55+fbm(m*2.1)*.45;foam=max(foam,smoothstep(.40,.88,f2*.80+tx*.62-.14)*smoothstep(.02,.2,f2));}
    s*=1.-.62*road*v;var+=(road*.004+churn*.016)*v;near=max(near,churn*v);
  }
  if(uSwell.z>0.){ // rings from what fell in, and the broken water where it did
    vec2 m=(vP.xz-uSwell.xy)/uSwell.z*.5+.5;float e=min(min(m.x,m.y),1.-max(m.x,m.y));
    if(e>.01){float k=smoothstep(0.,.08,e),t=uSwell.w;vec2 q=textureLod(uSwellMap,m,0.).rg;vec2 g=vec2(textureLod(uSwellMap,m+vec2(t,0),0.).r-textureLod(uSwellMap,m-vec2(t,0),0.).r,textureLod(uSwellMap,m+vec2(0,t),0.).r-textureLod(uSwellMap,m-vec2(0,t),0.).r)/(4.*uSwell.z*t);
      s+=g*k;h+=q.r*k;float w=q.g*k;if(w>.02){float tx=fbm(vQ*1.1)*.5+fbm(vQ*3.9+7.)*.5;foam=max(foam,smoothstep(.30,.80,w*.95+tx*.62-.22)*smoothstep(.02,.16,w));near=max(near,w*.8);var+=w*.010;}}
  }
  float brk=mix(.40,.02,clamp((uWater.w-4.)/9.,0.,1.))+.70*smoothstep(7.,17.,uWater.w);if(fold-.1<brk){float cap=smoothstep(brk,-.25,fold+.22*fbm(vQ*2.2)-.1);
    if(cap>0.)foam=max(foam,cap*.8*smoothstep(.42,.62,fbm(vQ*3.4)));}
  // White horses: in more than a fresh breeze the tops of the higher seas spill, here and there, and leave a thin patch behind them.
  if(uWater.w>7.5){float big=.072*uWater.w*.42,w=smoothstep(7.5,17.,uWater.w),top_=h/big+(fbm(vQ*.42+3.)-.5)*2.6;float cap=smoothstep(1.85-.65*w,2.35-.6*w,top_)*smoothstep(.36,.66,fbm(vQ*vec2(1.6,1.9))+.25*w*smoothstep(.9,2.,top_));
    foam=max(foam,cap*.80);}
  // Rain: rings where the drops fall, a stipple of small splashes, and, further off, a surface too broken to mirror anything. It beats the smallest waves flat.
  if(uHull2.w>.05){float R=uHull2.w,few=clamp(.10+R*.035,0.,.95),nr=1.-smoothstep(9.,34.,dist);
    if(nr>0.){s+=(drops(vP.xz,.16,uEye.w,few)*.34+drops(vP.xz+31.,.29,uEye.w*.83,few)*.22)*nr;}
    var+=.0035*min(R/12.,1.6);float n=uEye.w*11.,sp_=h12(floor(vP.xz*7.)+floor(n)*vec2(3.7,9.1));vec2 cf=fract(vP.xz*7.)-.5;float hit=step(1.-min(R*.0016,.07),sp_)*smoothstep(.20,.05,length(cf));foam=max(foam,hit*.30*(1.-smoothstep(3.,11.,dist)));
    foam=max(foam,.10*min(R/30.,1.)*smoothstep(.45,.8,fbm(vQ*.23+uEye.w*.4))*smoothstep(20.,70.,dist));}
  // The shore, and anything else that stands in the water. The depth pass knows what the line of sight meets next:
  // from that come how much water it goes through, how deep it is there and how far off the edge lies.
  float tr=0.,silt=0.;if(dist<900.){
    vec2 su=gl_FragCoord.xy*uRes.zw;float zw=metres(gl_FragCoord.z),zs=metres(textureLod(uDepth,su+s*vec2(.5,-.5)*uFwd.w*min(.5/zw,.02),0.).r);
    if(zs<zw)zs=metres(textureLod(uDepth,su,0.).r);
    if(zs<zw*.998)zs=zw+80.; // something stands before the water here (a strand of hair, a rope): it says nothing of the bottom
    float path=max(zs-zw,0.)*dist/zw,deep=path*V.y,off=path*sqrt(max(1.-V.y*V.y,0.)),fade=1.-smoothstep(450.,900.,dist);
    if(path<60.){
      float edge=max(deep*2.4,off),n1=fbm(vQ*.33),t=uEye.w,wv=clamp(uWater.w/7.,.35,1.6);
      // It laps: runs up, spreads, drains back, each few metres of shore in its own time.
      float beat=.5+.5*sin(t*1.05+n1*17.),run=(.16+.30*beat*beat)*wv,rag=fbm(vQ*2.7+vec2(t*.05,0.)),line=1.-smoothstep(run*.35,run*1.25,edge+(rag-.5)*.55*wv);
      // Old foam hangs about in strings a little way out.
      float str_=smoothstep(.56,.70,fbm(vQ*vec2(1.5,1.7)+n1*3.+t*.03))*(1.-smoothstep(.3,2.6*wv,edge))*.62;
      foam=max(foam,max(line*.9,str_)*fade);
      tr=exp(-path*mix(1.9,.75,smoothstep(.02,.10,uWater.g)))*fade;silt=exp(-edge*.30)*fade;s*=mix(.45,1.,smoothstep(0.,1.6,edge));}}
  vec3 N=normalize(vec3(-s.x,1.,-s.y));float nv=dot(N,V);
  if(nv<.02)N=normalize(N+V*(.02-nv));nv=max(dot(N,V),.02);
  float sg=sqrt(var+.00025);
  float F=.02+.98*pow(1.-nv,5.*exp(-2.69*sg))/(1.+22.7*pow(sg,1.5));
  vec3 R=reflect(-V,N);R.y=abs(R.y);
  // Rough water at a grazing angle reflects higher sky than a mirror would.
  R=normalize(R+vec3(0,sg*1.15,0));
  float lod=clamp(log2(sg*150.)*1.05,0.,6.);
  vec3 sky=textureLod(uSky,skyUV(R),lod).rgb;
  // Planar reflection: follow the reflected ray to about the ship's distance,
  // then read the mirrored image where that point would appear.
  vec3 ref=sky;
#ifndef SPARE
  {
    float reach=uHull.x>0.?clamp(length(uShip.xy-vP.xz)-uHull.y,1.5,80.):clamp(dist*.8,20.,900.);
    vec3 acc=vec3(0);float w=0.;float j=h12(gl_FragCoord.xy);
    for(int i=0;i<8;i++){
      vec3 q=R;q.y=max(q.y+(float(i)+j-4.)/4.*sg*.9,.01);q.xz+=(h12(gl_FragCoord.xy+float(i)*7.)-.5)*sg*.5;q=normalize(q);
      vec3 T=vP+q*reach;T.y=-T.y;vec4 c=uVP*vec4(T,1.);vec2 u=c.xy/c.w*.5+.5;
      if(c.w>0.&&u.x>0.&&u.x<1.&&u.y>0.&&u.y<1.){vec4 t=textureLod(uRefl,u,0.);acc+=t.rgb;w+=t.a;}
    }
    ref=acc/8.+sky*(1.-w/8.);
  }
#endif
  float sh=shade(vP);
  vec3 L=uSun.xyz,H=normalize(V+L);
  // Sun glitter: Gaussian slope lobe with the unresolved variance.
  float hy=max(dot(H,N),1e-3);float t2=(1.-hy*hy)/(hy*hy);float vv=var+.0011;
  float D=exp(-t2/(vv))/(PI*vv*hy*hy*hy*hy);float Fh=.02+.98*pow(1.-max(dot(H,V),0.),5.);
  vec3 glint=uSunCol.rgb*sh*.42*min(Fh*D/(4.*max(nv,.12)),40.)*smoothstep(-.02,.04,L.y);
  vec3 amb=textureLod(uSky,vec2(.5,.72),8.).rgb;
  // Light scattered back out of the water, stronger through thin crests.
  float crest=clamp(h*.9+.35,0.,1.4);
  float thru=pow(max(dot(-V,normalize(L*vec3(1,.35,1)+N*.45)),0.),3.);
  vec3 body=uWater.rgb*(amb*1.05+uSunCol.rgb*max(L.y,0.)*.10*mix(.35,1.,sh))*(.62+.5*crest);
  body+=uWater.rgb*vec3(.9,1.3,1.)*uSunCol.rgb*thru*crest*.10*mix(.3,1.,sh);
  body+=near*vec3(.35,.6,.58)*amb*.10;
  body+=silt*vec3(.050,.052,.030)*(amb*.9+uSunCol.rgb*max(L.y,0.)*.16*mix(.35,1.,sh)); // stirred up by the lapping
  vec3 c=mix(body*(1.-tr),ref,F)+glint;
  vec3 fo=vec3(.80,.83,.84)*(amb*1.75+uSunCol.rgb*max(dot(N,L),0.)*sh/PI*.95);
  // Foam in the shade of the ship is lit by the whole sky and by the foam round it, and stays pale.
  // Foam is bubbles and holes, not paint: lace at its edges, brighter where it is thick, thinned by the water showing through.
  if(foam>.01){vec2 fq=vQ-(uHull.x>0.?vec2(0.):vec2(0.));float b1=fbm(fq*4.1+3.),b2=n12(fq*19.),b3=n12(fq*47.);float nr=1.-smoothstep(15.,70.,dist);
    float lace=smoothstep(.34,.62,b1*.62+b2*.26*nr+b3*.12*nr+.13*(1.-nr)+foam*.24-.06);fo*=mix(.92,.62+.30*b2+.22*b3,nr);foam*=mix(.78,.30+.70*lace,.35+.65*nr);}
  foam=clamp(foam,0.,.94);c=mix(c,fo,foam);float see=tr*(1.-F)*(1.-foam);
  float fog=1.-exp(-dist*(mix(1.2e-5,1.9e-4,uCfg.y*uCfg.y)+rainVeil()));
  c=mix(c,textureLod(uSky,skyUV(normalize(vec3(-V.x,.012,-V.z))),2.).rgb,fog);
  o=vec4(min(c,vec3(120.)),1.-clamp(see,0.,1.)); // the bottom shows through what is left
}
