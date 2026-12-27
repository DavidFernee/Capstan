layout(location=0) in vec3 aPos;
layout(location=1) in vec2 aOct;
layout(location=2) in vec2 aUV;
layout(location=3) in vec4 aCol;
uniform mat4 uModel;uniform float uLuff,uSpan;uniform vec4 uDrop;uniform vec3 uGaff;uniform bool uSkin;uniform vec3 uApp;uniform float uWay;uniform mat4 uBone[15];uniform float uPull[16];uniform int uPass; // 0 colour, 1 mirrored colour, 2 shadow, 3 depth, 4 wide shadow
centroid out vec3 vP,vN;centroid out vec2 vT;flat out vec3 vC;flat out int vM;centroid out vec3 vK;out float vCov;centroid out vec3 vL;centroid out float vArm;
invariant gl_Position; // the colour pass must land exactly on the depth laid down before it
uniform float uFace[15]; // the last two: how far each hand has closed. Before them, corners of the mouth, jaw, brows lifted, brows knit, eyes narrowed, lips gathered, jaw clenched, sneer on either side, lids wide, lips pressed, inner brows lifted
float near(vec3 p,vec2 c,float r){vec2 d=(vec2(abs(p.z),p.y)-c)/r;return exp(-dot(d,d));}
// The muscles of the face: each pulls the skin round one place, in its own direction. p is the rest pose, so the
// features painted there go along, and so does a beard.
// known: how high the place is on the face that the numbers below were found on; opens: whether the jaw may drop.
vec3 expression(vec3 p,bool hair,float known,float opens){
  if(p.y<1.50||p.x>.03)return p;vec3 was=p;p.y=known;float side=p.z<0.?-1.:1.,front=smoothstep(.03,-.03,p.x);vec3 d=vec3(0);
  float s=mix(uFace[1],uFace[0],smoothstep(-.007,.007,p.z)),c=near(p,vec2(.027,1.5885),.0140);
  d+=c*(s>0.?s*vec3(.0058,.0060,side*.0074):s*vec3(-.0010,.0046,side*.0004));d+=max(s,0.)*near(p,vec2(.045,1.612),.016)*vec3(-.0036,.0034,side*.0012);
  d+=max(s,0.)*(near(p,vec2(.040,1.6215),.0125)*vec3(-.0030,.0030,0.)+near(p,vec2(.052,1.590),.018)*vec3(-.0010,.0016,side*.0026)); // the cheek is pushed up into an apple, and widens above the jaw
  // Frontalis is one sheet up the forehead: it carries the skin between the brows and above them, less and less towards the hair.
  float sheet=smoothstep(1.658,1.670,p.y)*smoothstep(1.722,1.674,p.y)*smoothstep(.058,.036,abs(p.z));d+=uFace[3]*(.0058*sheet+.0014*near(p,vec2(.034,1.672),.015))*vec3(0,1,0);
  d+=uFace[4]*near(p,vec2(.016,1.668),.013)*vec3(-.0014,-.0046,-side*.0042);
  d+=uFace[5]*(near(p,vec2(.036,1.632),.012)*vec3(-.0016,.0030,0)+near(p,vec2(.034,1.666),.012)*vec3(0,-.0018,0));
  d+=uFace[6]*(near(p,vec2(.022,1.587),.012)*vec3(-.0010,0,-side*.0058)+near(p,vec2(0.,1.587),.016)*vec3(-.0046,0,0));
  float sn=mix(uFace[9],uFace[8],smoothstep(-.007,.007,p.z));d+=max(sn,0.)*(near(p,vec2(.0165,1.6085),.0095)*vec3(-.0014,.0044,side*.0012)+near(p,vec2(.012,1.592),.0085)*vec3(-.0016,.0046,0)+near(p,vec2(.006,1.640),.010)*vec3(-.0012,.0024,0)+near(p,vec2(.032,1.622),.013)*vec3(-.0028,.0030,0));
  d+=uFace[12]*(near(p,vec2(.011,1.670),.010)*vec3(-.0006,.0074,-side*.0020)+.0024*sheet*smoothstep(.034,.012,abs(p.z))*vec3(0,1,0)-near(p,vec2(.046,1.668),.012)*vec3(0,.0040,0)); // the inner ends rise with the middle of the forehead, and the outer ends droop
  {float lp=p.y-(1.5869+p.z*p.z*2.6),a_=smoothstep(.026,.016,abs(p.z))*max(uFace[11],0.);d+=a_*(smoothstep(.0002,.003,lp)*exp(-pow((lp-.0045)/.0045,2.))*vec3(.0022,-.0030,0)+smoothstep(-.0002,-.003,lp)*exp(-pow((lp+.0050)/.0050,2.))*vec3(.0024,.0034,0));} // the red of the lips rolls in
  d+=uFace[7]*near(p,vec2(.060,1.572),.0225)*vec3(-.0006,0,side*.0036)*step(p.x,.02);
  // The jaw turns about a place before the ear, and takes with it all that lies below the line between the lips.
  // Between the lips it parts at once; towards the corners, where they are joined, the cheek stretches instead. A moustache stays above.
  // Between the lips it parts at once, and opens round; towards the corners, where they are joined, the cheek stretches instead. A moustache stays above.
  float az=abs(p.z),lp=p.y-(1.5869+p.z*p.z*2.6)+(hair?.0085:0.),part=sqrt(max(1.-pow(az/.0255,2.),0.)),low=lp<-.00004?max(part,smoothstep(0.,-mix(.004,.034,smoothstep(.011,.027,az)),lp)):0.;
  low*=smoothstep(1.508,1.538,p.y)*smoothstep(.020,-.022,p.x);float a=max(uFace[2],0.)*.17*opens;vec2 q=vec2(p.x-.012,p.y-1.622);
  // A smile draws the lips thin across the teeth: the upper one lifts off most of the front teeth, the lower one flattens.
  float bow=max(1.-az*az/.00069,0.),wd=max(s-.40,0.)*1.7;if(lp>0.)d+=wd*sqrt(bow)*exp(-pow(lp/.012,2.))*vec3(.0022,.0060,0.);else d+=wd*bow*exp(-pow(lp/.012,2.))*vec3(.0016,-.0018,0.);
  d+=low*vec3(q.x*cos(a)-q.y*sin(a)-q.x,q.x*sin(a)+q.y*cos(a)-q.y,0.);
  return was+d*mix(front,1.,low);}
// The lids slide over the eye as it blinks, narrows or widens, and the lashes go with them. step: how far apart these eyes are.
vec3 lids(vec3 p,float step_,float id,bool lash,float known){
  float up_=p.y-known;p.y-=up_;  float sd=p.z<0.?-1.:1.,z=abs(p.z)-.0290-step_*.0004;vec3 q=vec3(p.x+.0714,p.y-1.6510-z*.06,z);float r=length(q),x=z/.0150,arch=max(1.-x*x,0.);
  float reach=lash?1.:smoothstep(.0205,.0150,r)*step(p.x,-.070);if(reach<=0.||abs(x)>1.25){p.y+=up_;return p;}
  float bk=fract(uEye.w*(.21+.09*id)+id*7.),shut=smoothstep(.0,.012,bk)*(1.-smoothstep(.020,.045,bk)),sq=max(uFace[5],0.),gr=smoothstep(.25,1.,p.z>0.?uFace[0]:uFace[1]),h=length(q.xy),f=atan(q.y,-q.x);bool up=q.y>0.;
  float gap=.62*arch,m=up?.32*arch:-.32*arch,w=lash?1.:(up?1.-smoothstep(m,.95,f):1.-smoothstep(m,-.95,f));
  float go=up?-gap*(shut*.90+(1.-shut)*(sq*.22+gr*.05-.31*max(uFace[10],0.))):gap*(shut*.08+(1.-shut)*(sq*.24+gr*.12));f+=go*w*reach;
  return vec3(p.x-q.x-h*cos(f),p.y-q.y+h*sin(f)+up_,p.z);}
// A hand that takes hold. It is modelled hanging, with its fingers a little curled; to close, they wind up round what is in the
// palm, and the thumb comes over to meet them. at: along the hand from the wrist, out of the palm, towards the thumb.
const vec3 HD=vec3(0.,-.95242,.30478),HA=vec3(-.98540,.05189,.16215),HM=vec3(-.17025,-.30033,-.93852);
// part: 1 the thumb, 2 a finger, 0 the rest of it; t: how far along that finger, as people/anatomy marks them.
// g: 0 as a hand hangs, 1 shut on something, -1 thrown open.
vec3 closing(vec3 p,inout vec3 n,float sd,float g,int part,float t,out float u){
  vec3 s=vec3(1.,1.,sd),q=(p-vec3(0.,.920,.370*sd))*s,m=n*s;vec3 at=vec3(dot(q,HD),dot(q,HM),dot(q,HA)),b=vec3(dot(m,HD),dot(m,HM),dot(m,HA));u=at.x;
  float r0=.042,r1=g<0.?r0/(1.+.88*g):mix(r0,.0285,g),a=atan(at.x-.080,r0-at.y);if(a<-1.6&&t>.35)a+=6.2832; // a tip already curled past the square
  if(part==2&&a>0.){float r=length(vec2(at.x-.080,r0-at.y)),k=a*(r0/r1-1.),R=max(r1+r-r0,.004),c=cos(k),d=sin(k);at.x=.080+R*sin(a+k);at.y=r1-R*cos(a+k);b.xy=vec2(b.x*c-b.y*d,b.x*d+b.y*c);}
  else if(part==1){float k=smoothstep(0.,.45,t)*g*(g<0.?.42:1.05),c=cos(k),d=sin(k),z=at.z-.026;at.z=.026+z*c-at.y*d;at.y=z*d+at.y*c;b.zy=vec2(b.z*c-b.y*d,b.z*d+b.y*c);}
  n=(HD*b.x+HM*b.y+HA*b.z)*s;return (HD*at.x+HM*at.y+HA*at.z)*s+vec3(0.,.920,.370*sd);
}
// Ropes that somebody holds or stands on: lib/ships/touch has the same rule, and says what each number is.
uniform vec4 uPress[60];uniform int uPressed;
vec3 pressed(vec3 p){vec3 o=vec3(0.);for(int i=0;i<uPressed;i++){vec4 a=uPress[i*3],b=uPress[i*3+1],c=uPress[i*3+2];vec3 v=p-a.xyz;float s=dot(v,b.xyz),w=s>0.?1.-s/b.w:1.+s/a.w;if(w<=0.)continue;
  float arc=floor(c.w/262144.),t=(s+a.w)/(a.w+b.w);float core=floor((c.w-arc*262144.)/4096.)*.001,reach=mod(c.w,4096.)*.001,r=length(v-b.xyz*s);o+=c.xyz*w*clamp((reach-r)/(reach-core),0.,1.);o.y+=arc*.001*4.*t*(1.-t);}return o;}
void main(){
  vec2 e=aOct;vec3 n=vec3(e.x,1.-abs(e.x)-abs(e.y),e.y);
  if(n.y<0.)n.xz=(1.-abs(n.zx))*vec2(n.x>=0.?1.:-1.,n.z>=0.?1.:-1.);
  n=normalize(n);vec3 p=aPos*(uSkin?.000025:.001);int m=int(aCol.a*255.+.5);vCov=1.;vL=p;vK=aCol.rgb;if(uSkin&&(m==20||m==21)&&p.y>1.588)vL.y=at_rest(p.y);
  float t=uEye.w;
  vArm=0.;if(uSkin){int k=int(aUV.x*65535.+.5),i=k&15,j=(k>>8)&15;vArm=(i>2&&i<7?1.-aUV.y:0.)+(j>2&&j<7?aUV.y:0.);} // how much of it an arm holds: fragment, clothes
  // Somebody with a jacket on (uPull[0]; no muscle has that number). Fifteen where a muscle would be says that a piece is worn over the rest: a jacket, and a harness
  // over it. All that lies under is drawn in towards the body by as much as the jacket was cut to stand off it, except the skin of the neck and the hands, where it shows.
  // What is under it altogether is not drawn at all, nor the lifejacket that is over the shirt, which the jacket has another of.
  if(uSkin){int k=int(aUV.x*65535.+.5),what=(k>>4)&15;if(what==15){if(m==32)m=33;}else if(uPull[0]>0.&&m!=21){float arm=smoothstep(.40,.60,vArm),y=p.y;
    float in_=mix(smoothstep(.80,.845,y)*max(1.-smoothstep(1.41,1.465,y),m==17?step(y,1.54):step(y,1.5)*smoothstep(.095,.115,length(p.xz-vec2(.02,0.)))),smoothstep(.945,.985,y),arm);p-=n*in_*uPull[0]*(m==17?mix(.030,.022,arm):.012);vCov=what==14&&(k&3855)!=514?0.:1.-in_;}}
  if(uSkin&&m==32&&(int(aUV.x*65535.+.5)&3855)==514){ // the head of somebody that Keel's athletes made: lib/people/made
    int k=int(aUV.x*65535.+.5),what=(k>>4)&15;if(what==0||what==2){float y=1.45+aUV.y*.4,s_=float(k>>12);p=lids(p,s_,.37,what==2,y);p=expression(p,false,y,1.);}
    p=(uBone[2]*vec4(p,1.)).xyz;n=normalize(mat3(uBone[2])*n);}
  else if(uSkin){int k=int(aUV.x*65535.+.5);float w=aUV.y;bool bit=m==20&&p.y>1.505&&(k&3855)==514;int what=bit?(k>>4)&15:0;if(m!=21&&!bit&&((k>>4)&15)>0)p+=n*float(k>>12)*uPull[(k>>4)&15]; // a muscle at work stands up under the skin and the sleeve
    if(bit&&what!=1&&what!=4&&what!=7){ // what the piece is: lib/people/face
      if(what==0||what==2||what==9){float id=fract(aCol.r*37.+aCol.g*11.);p=lids(p,what==0?floor((aUV.y*65535.+.5)/4096.):float(k>>12),id,what==2,at_rest(p.y));}
      if(what==5||what==8){float a=max(uFace[2],0.)*.17;vec2 q=vec2(p.x-.012,p.y-1.622);p.xy=vec2(.012,1.622)+vec2(q.x*cos(a)-q.y*sin(a),q.x*sin(a)+q.y*cos(a));}
      else p=expression(p,false,at_rest(p.y),1.);
      if(what==0&&p.x<-.05){vec3 q=vec3(p.x+.0714,p.y-1.6572,(abs(p.z)-.0290-floor((aUV.y*65535.+.5)/4096.)*.0004)/1.22);float l=length(q);if(l<.0134&&abs(q.y)<.0125){q*=.0134/max(l,.004);p=vec3(q.x-.0714,q.y+1.6572,p.z);}}   // no lid passes into the eye
      w=0.;}
    else if(!bit&&(m==20||m==21))p=expression(p,m==21,at_rest(p.y),1.);if(bit)w=0.;int b0=min(k&15,12);mat4 B0=uBone[b0];
    bool sole=((k>>8)&15)==b0;if(sole)w=0.;if(!bit&&(b0==4||b0==6)&&(sole||w<.5)){int h=b0==4?0:1;float g=uFace[13+h],u=0.;if(g!=0.){p=closing(p,n,h==0?1.:-1.,g,sole&&((k>>4)&15)==0?k>>12:0,aUV.y,u);float to=smoothstep(-.060,.016,u);B0=B0*(1.-to)+uBone[13+h]*to;}}
    mat4 B=B0*(1.-w)+uBone[min((k>>8)&15,12)]*w;if(m==21)B=uBone[2];
    if(m==17&&p.y>1.9){ // a skirt: cloth held by one edge, as a sail is by its yard, and it moves as one
      vec3 r=p;float y=p.y-2.,u=atan(p.z,-p.x),low=max(.90-y,0.),s=min(low/.55,1.25),U=length(uApp),wind=.30+.70*smoothstep(0.,8.,U),id=aCol.r*61.+aCol.b*37.;
      // Past the knee nothing holds it out, and it drops straight.
      float past=max(low-.30,0.)*.80;p.y+=past;p=(B*vec4(p,1.)).xyz;p.y-=past;
      // Slow breathing round the whole of it; a ripple that runs down and round to the hem; and, where the wind spills out of it, a flogging. Never inwards, where the legs are.
      float e1=u+t*.35,e2=5.*u+low*8.-t*5.2+id,e3=11.*u+low*17.-t*10.5+id*3.,a1=.030*s*s,a2=.016*s*s,a3=.0065*s*s*s,g=.75+.25*sin(t*1.3+id);
      float w=wind*g*(a1*(1.+sin(2.*e1+sin(t*1.1+id)))+a2*(1.+sin(e2))+a3*sin(e3)),du=wind*g*(2.*a1*cos(2.*e1+sin(t*1.1+id))+5.*a2*cos(e2)+11.*a3*cos(e3)),dy=-wind*g*(8.*a2*cos(e2)+17.*a3*cos(e3));
      vec3 o=normalize(vec3(r.x,0.,r.z)),O=normalize(mat3(B)*o),T=normalize(cross(O,vec3(0.,1.,0.)));p+=O*w;vec3 W=U>.01?transpose(mat3(uModel))*uApp/U:vec3(0.);W.y=0.;p+=W*max(dot(W,O),0.)*s*s*.085*min(U/7.,1.4);
      n=normalize(mat3(B)*n);n=normalize(n-T*(du/max(length(r.xz),.12))-vec3(0.,1.,0.)*dy);
    }else{p=(B*vec4(p,1.)).xyz;n=normalize(mat3(B)*n);}}
  if(m==5&&uPressed>0&&!uSkin)p+=pressed(p);
  if((uDrop.x!=0.||uGaff.x>0.)&&!uSkin){ // a sail part way up (or, below nought, a course part way clewed up, whose foot is what moves): its head and all that goes with it is lower, its foot is not, and the cloth between hangs in bights
    // uGaff: how far the slope of the gaff is from what it is when the sail is up, that slope, and where the mast is. The peak
    // droops until the gaff is level with its throat, and reaches further out as it does, for it is no shorter.
    vec2 off=vec2(p.x-uGaff.z-uDrop.w*p.y,p.z);float s_=uGaff.y>0.?length(off):0.,top=uDrop.z+uGaff.y*max(s_-.45,0.);
    float k=clamp((p.y-uDrop.y)/(top-uDrop.y),0.,1.),slack=uDrop.x/(uDrop.z-uDrop.y);
    if(uGaff.x>0.){float now=uGaff.y-uGaff.x;p.y-=uGaff.x*max(s_-.45,0.)*k;p.xz+=off*(sqrt((1.+uGaff.y*uGaff.y)/(1.+now*now))-1.)*k;}
    p-=vec3(uDrop.w,1.,0.)*uDrop.x*k;
    if(m==1){float w=k*34.+aUV.x*5.;p+=n*slack*slack*4.*k*(1.-k)*(.16*sin(w)+.07*sin(w*2.3+aUV.x*9.));n=normalize(n+vec3(0.,1.,0.)*slack*slack*.9*cos(w)*4.*k*(1.-k));}}
  if(m==1&&abs(n.y)<.98){ // hatch tarpaulins lie flat and do not fly
    // Sail: slow breathing over the whole cloth, quick flutter at the leech.
    float u=aUV.x,v=aUV.y;float size=aCol.r*25.5*.02;float ph=p.x*.7+p.y*.3;
    float a=size*(.055*u*(1.-u)*4.*v*(sin(t*.83+ph*.2)+.5*sin(t*1.71+ph))
      +.018*pow(u,5.)*v*sin(t*9.+v*21.)*(.6+.4*sin(t*1.3)));
    a+=uLuff*size*(.16*sin(t*11.+v*5.-u*9.)*u*(1.-.4*v)+.07*sin(t*17.+u*23.));
    p+=n*a;
    vec3 T=normalize(cross(vec3(0,1,0),n));n=normalize(n+vec3(0,1,0)*.045*pow(u,4.)*cos(t*9.+v*21.)+T*.02*cos(t*1.71+ph)*(1.-2.*u));
  }else if(m==29){ // a hard sail hardly stirs: a slow breath, and a quiver along the leech
    float u=aUV.x,v=aUV.y;p+=n*(.030*u*(1.-u)*4.*sin(t*.9+v*3.)+.012*pow(u,6.)*sin(t*13.+v*31.));
  }else if(m==4){
    if(uWay>.5){ // Enterprize's own three, built streaming one way: turned about their halyards to go down the wind that is felt aboard, but never through the mast they fly from
      bool low=int(aCol.b*255.+.5)==4;float hz=low?.33:0.,far=(p.z-hz)/.925;vec2 h=vec2(p.x-far*.38,hz),d=(transpose(mat3(uModel))*uApp).xz,no=vec2(low?-1.:1.,0.);
      float off=atan(no.x*d.y,no.x*d.x),a=abs(off);a=max(a,.55*smoothstep(0.,.035,a));off=off<0.?-a:a;d=no.x*vec2(cos(off),sin(off));p.xz=h+d*far;n=vec3(-d.y,0.,d.x);}
    float u=aUV.x,v=aUV.y;float w=6.8*u-t*7.5+v*1.3;float g=u*(1.05-.25*u);
    p+=n*.17*g*sin(w)+vec3(0,1,0)*.05*g*sin(w*.5+1.);
    vec3 T=normalize(cross(n,vec3(0,1,0)));float s=dot(T,vec3(1,0,0))>0.?1.:-1.;
    n=normalize(n-T*s*.72*g*cos(w));
  }
  vec3 P=(uModel*vec4(p,1.)).xyz;vec3 N=mat3(uModel)*n;
  if(uSpan>=0.){ // a line between ship and shore: X runs its length, and it hangs
    P=uModel[3].xyz+uModel[0].xyz*p.x+uModel[1].xyz*p.y+uModel[2].xyz*p.z;P.y-=uSpan*4.*p.x*(1.-p.x);N=normalize(uModel[1].xyz*n.y+uModel[2].xyz*n.z);}
  if(m==5||m==26){
    // Ropes never fall below one pixel: hold the width, fade the coverage.
    float r=m==26?.016:uSkin?.005:aUV.y*65535./16.*.001;float body=max(r,.010);
    float px=uPass==2?uUp.w*.6:dot(P-uEye.xyz,uFwd.xyz)*uFwd.w*uRes.w*2.;
    float R=max(r,px);P+=N*(R-body);vArm=1.-clamp(r/R,.0,1.);vCov=max(pow(clamp(r/R,.0,1.),.35),uPass==2||m==26?0.:mix(.60,.94,smoothstep(.004,.0068,r)));
  }
  vT=aUV*65535.;if(m==26&&uSpan>=0.)vT.x*=length(uModel[0].xyz); // the plait keeps its size however long the line
  if(uSkin&&(m==5||m==26)){int k=int(aUV.x*65535.+.5);if((k>>12)==1){float a=float((k>>4)&15),y=aPos.y*.025;vT=m==26?vec2(y,a*8191.8):vec2(y*3.66+a*48.,80.);}} // slack rope, whose corners say which bones they hang from: physics/bight
  if(m==21){ // hair. Each lock is a light cantilever in the apparent wind: drag grows with the square of
    // the speed, stiffness and weight hold it, and the head shelters whatever lies against it.
    int k=int(vT.x+.5);float v=aUV.y,L=float(k>>12)*.02+.015,hold=1.6+float((k>>5)&7)*1.05;bool coarse=((k>>8)&15)==3;vT=vec2(float((k>>4)&1)+(coarse?2.:0.),v);if(coarse)hold*=2.2;
    float U=length(uApp);vec3 W=uApp/max(U,.01),C=(uModel*uBone[2]*vec4(-.008,1.655,0.,1.)).xyz,O=normalize(P-C);
    float ph=aCol.r*611.+aCol.g*377.+aCol.b*150.,gust=.78+.22*sin(t*1.3+C.x*.4)+.16*sin(t*3.1+ph*.05),Ug=U*gust,s=Ug*Ug/(Ug*Ug+hold*hold);
    vec3 X=normalize(cross(W,vec3(0.,1.,0.))+vec3(1e-4,0.,0.));float w=t*(5.+U*1.4)-v*4.5;
    vec3 q=W*s+s*(1.05-s)*(X*.42*sin(w+ph)+vec3(0.,1.,0.)*.30*sin(w*1.27+ph*1.7))+vec3(0.,.30*s*s,0.);
    q-=O*min(dot(q,O),0.);P+=q*L*v*v*.95;N=normalize(mix(N*(dot(N,O)<0.?-.35:.35)+O,N,smoothstep(.150,.215,length(P-C)))); // on the head it is lit as the head is; a plait or a tail as itself
  }
  vP=P;vN=N;vC=aCol.rgb;vM=m;
  if(uPass==1)P.y=-P.y;
  gl_Position=(uPass==2?uSVP:uPass==4?uSVP2:uVP)*vec4(P,1.);if(uPass==4&&(m==5||m==26))gl_Position=vec4(0.,0.,-9.,1.);
  // The map of the land, from straight above: how high it stands, and nothing that stands on it.
  if(uPass==5)gl_Position=vec4((P.xz-uLand.xy)/uLand.z,clamp(-P.y/200.,-1.,1.),1.);if(uPass==5&&m!=11&&m!=15)gl_Position=vec4(0.,0.,-9.,1.);
  // Cloth lies over skin, always. The rule is kept where clothes are cut (lib/people/covered); here it is kept again, whatever the
  // pose: below the jaw skin takes its place in depth six millimetres further off than it is, so cloth that near is what is seen.
  if(uSkin&&(m==20||m==32)&&(uPass==0||uPass==1||uPass==3)){vec3 r_=aPos*.000025;float under=(.006+.008*smoothstep(1.10,1.20,r_.y)*smoothstep(.17,.22,abs(r_.z)))*(1.-smoothstep(1.50,1.56,r_.y))*(abs(r_.z)>.28?smoothstep(.93,1.02,r_.y):1.);vec4 far=uVP*vec4(vec3(P.x,uPass==1?-P.y:P.y,P.z)+normalize(vec3(P.x,uPass==1?-P.y:P.y,P.z)-uEye.xyz)*under,1.);gl_Position.z=far.z/far.w*gl_Position.w;}
}
