// Powder smoke, flame, thrown water and dust. A pack of small squares; each is one soft body, and its colour says what it is: red a number of its own,
// green which, blue when it begins, fiftieths of a second after the first gun. Which: 0 to 15 the smoke of a gun, near the muzzle to far; 16 to 18 its flame;
// 32 to 35 what an oar throws up; 64 to 109 chips off a ship's side, and 110 the dust behind them; 128 and more the column a shot raises from the sea; 140 to 154 what a ship throws up as she goes down.
// Everything it does follows from its age, so that a frame needs no memory of the one before. Each is a ball drawn out along an axis of its own.
layout(location=0) in vec3 aPos;
layout(location=2) in vec2 aUV;
layout(location=3) in vec4 aCol;
uniform mat4 uModel;uniform float uAge;
out vec2 vQ;flat out vec4 vBall;flat out vec4 vHow;flat out vec4 vLong; // middle and radius; optical depth through the middle, fire, age, number; axis, and how many times longer it is that way
void main(){
  float id=floor(aCol.r*255.+.5),k=floor(aCol.g*255.+.5),t=uAge-floor(aCol.b*255.+.5)*.02;float kind=0.;
  if(k>191.){kind=6.;k-=192.;}else if(k>159.){kind=5.;k-=160.;}else if(k>127.){kind=1.;k-=128.;}else if(k>63.){kind=2.;k-=64.;}else if(k>36.){kind=7.;k-=37.;}else if(k>31.){kind=4.;k-=32.;}else if(k>15.){kind=3.;k-=16.;}
  vec3 r=vec3(h11(id*1.7+k*3.1),h11(id*2.3+k*5.7+1.),h11(id*4.1+k*1.3+2.))-.5,own=vec3(h11(id*7.3),h11(id*3.9+2.),h11(id*5.3+7.))-.5;
  float wide_=floor(aCol.b*255.+.5);if(kind>4.)t=uAge;                                         // the fireball across, metres
  float side=aPos.z<0.?-1.:1.;vec3 m=(uModel*vec4(aPos*.001,1.)).xyz,out_=normalize(mat3(uModel)*vec3(own.x*.10+r.x*.05,.015+own.y*.05,side));
  vec3 wind=vec3(cos(uCfg.w),0.,sin(uCfg.w))*uWater.w,c=m,axis=out_;float R=0.,deep=0.,fire=0.,s=1.;
  if(t>0.){
    if(kind==0.){
      // Out of the muzzle at some hundreds of metres a second, a jet; the air stops it within twenty metres, and it rolls up, swells, thins and goes with the wind.
      float reach=(.8+k*k*.16+k*1.25)*(.85+.4*(own.z+.5)),go=1.-exp(-t/(.035+.03*k)),lag=1.0,old=sqrt(t);
      R=(.30+.085*reach*go+.70*old*(1.+.5*r.z)+.10*t)*1.25;s=1.+(1.6+.12*k)*exp(-t/.42);
      c=m+out_*(reach*go+.2)+r*vec3(1.,.7,1.)*old*(.55+.12*k)+vec3(0.,.38*t/(1.+.12*t),0.)+wind*.82*(t-lag*(1.-exp(-t/lag)));
      deep=2.5/(R*R*.5+1.)*smoothstep(0.,.035,t)*exp(-t*.17);fire=.55*exp(-t/.05)*smoothstep(5.,0.,k);                    // the same smoke in a bigger ball stops less light
    }else if(kind==3.){
      // Flame: a tongue at the muzzle, a second burst where the gas meets the air beyond, and the light of both on the smoke. All over in a tenth of a second.
      if(k<.5){R=.24+3.2*min(t,.06);c=m+out_*(1.3+9.*min(t,.07));s=5.5;fire=1.5*exp(-pow(t/.052,2.));deep=1.6;}
      else if(k<1.5){R=.45+5.*min(t,.08);c=m+out_*(3.2+14.*min(t,.08))+own*.4;s=1.9;fire=.85*exp(-pow((t-.02)/.050,2.));deep=1.2;}
      else{R=3.4;c=m+out_*2.6;s=1.4;fire=.030*exp(-t/.045);deep=.5;}
      if(fire<.004)R=0.;
    }else if(kind==1.){
      // A shot raises a column as it goes in: a thin jet, thrown straight up and falling back into itself, a skirt of water round its foot, and spray that hangs and blows away.
      float big=.75+.5*(own.x+.5);
      if(k>11.5){ // a ship going down. 12: a port as the sea finds it; 16: air driven out of her; 20: what comes up after her; 24: her rail going under; 28: a mast slapping down
        float a=id*2.4+r.x,j=mod(k,4.);c=m;axis=vec3(0.,1.,0.);
        if(k<15.5){if(j<.5){float g=1.-exp(-t*3.);R=(.5+2.1*g+.3*t)*big;s=.42;c+=vec3(cos(a)*g*1.3,.15+.5*g*exp(-t),sin(a)*g*1.3);deep=1.5*exp(-t*1.5);}
          else if(j<1.5){float y=max((3.6+2.6*own.y)*t-4.905*t*t,0.);R=.28+.75*t;s=1.5;c+=vec3(cos(a)*(.5+1.7*t),y,sin(a)*(.5+1.7*t));deep=1.2*exp(-t*2.1);}
          else{R=(.8+1.9*(1.-exp(-t*.9)))*big;s=.05;c+=vec3(cos(a),.05,sin(a))*vec3(1.4,1.,1.4);deep=.85*exp(-t*.8)*smoothstep(0.,.2,t);}}
        else if(k>27.5){ // a spar slapping down along its length: a sheet thrown up to either side, spray over it, and the white it leaves
          float up=6.2+3.2*own.y;if(k<28.5){float y=max(up*t-4.905*t*t,0.);float lean=(r.z<0.?-1.:1.)*(1.2+2.6*abs(r.x));R=(.34+1.25*t)*(.7+.9*abs(r.y+own.x));s=1.25;axis=normalize(vec3(r.x*.9,1.,lean*.35));c+=vec3(r.x*3.4*t,y*(.45+.5*(r.y+.5)),lean*t+r.z*.5);deep=(1.0+1.3*(own.z+.5))*exp(-t*1.35)*smoothstep(0.,.05,t);}
          else if(k<29.5){float y=max((up+1.6)*t-4.905*t*t,0.);R=(.16+.95*t)*(.6+.8*(r.y+.5));s=1.1;c+=vec3(r.x*5.*t,y*(.7+.5*own.x),r.z*6.*t)+wind*.10*t;deep=.95*exp(-t*1.6)*smoothstep(0.,.06,t);}
          else{R=(1.0+1.7*(1.-exp(-t*1.1)))*big;s=.05;c+=vec3(0.,.05,0.);deep=.8*exp(-t*.45)*smoothstep(0.,.25,t);}}
        else if(k<19.5){float v=(8.5-j*1.8)*sqrt(big),y=max(v*t-4.905*t*t*.62,0.);if(j<1.5){R=(.34+1.05*t)*big;s=1.7;c+=vec3(r.x*(.8+2.2*t),y+.2,r.z*(.8+2.2*t))+wind*.25*t;deep=1.35*exp(-t*1.25)*smoothstep(0.,.08,t);}
          else{R=(.9+1.5*t)*big;s=1.2;c+=vec3(r.x*3.,1.+2.4*(1.-exp(-t*1.4)),r.z*3.)+wind*.55*t;deep=.60*exp(-t*1.05)*smoothstep(0.,.25,t);}}
        else if(k<23.5){float g=1.-exp(-t*1.1);if(j<.5){R=(1.2+3.6*g)*big;s=.36;c+=vec3(r.x*3.,-.25+.75*sin(min(t*2.2,3.14159)),r.z*2.);deep=1.1*exp(-t*1.5)*smoothstep(0.,.12,t);}
          else if(j<1.5){R=(1.8+3.6*g+.30*t)*big;s=.03;float d=(1.5+4.4*g+.35*t);c+=vec3(cos(a)*d,.05,sin(a)*d)+wind*.02*t;deep=.42*exp(-t*.26)*smoothstep(0.,.35,t);}
          else{float y=max(2.6*t-4.905*t*t,0.);R=.22+.5*t;s=1.3;c+=vec3(cos(a)*(.4+1.4*t),y,sin(a)*(.4+1.4*t));deep=.9*exp(-t*2.6);}}
        else{if(j<.5){float g=1.-exp(-t*2.);R=(.7+2.*g+.25*t)*big;s=.36;c+=vec3(r.x*4.4,.2*exp(-t),r.z*2.);deep=1.6*exp(-t*.9)*smoothstep(0.,.1,t);}
          else if(j<1.5){R=(1.4+1.3*t)*big;s=.035;c+=vec3(r.x*4.6,.05,r.z*2.+(own.z)*t);deep=.85*exp(-t*.55)*smoothstep(0.,.2,t);}
          else{float y=max((2.8+2.*own.y)*t-4.905*t*t,0.);R=.2+.55*t;s=1.4;c+=vec3(r.x*4.4,y,r.z*1.5+own.z*2.*t);deep=1.*exp(-t*2.3);}}
      }else if(k<3.){float v=(13.5-k*2.6)*sqrt(big),y=max(v*t-4.905*t*t,0.),foot=max(y-(2.6+1.5*t)*big*(1.-k*.12)*2.,0.)*step(v/9.81,t)*.55;float hi=y,lo=min(foot,hi);float half_=max((hi-lo)*.5,.05);
        R=(.26+.10*k+.34*t)*big;s=max(half_/R,1.);axis=normalize(vec3(own.x*.16+r.x*.10,1.,own.z*.16+r.z*.10));c=m+axis*(lo+half_)+vec3(r.x,0.,r.z)*(.3+.5*t);deep=(1.5-k*.3)*smoothstep(0.,.06,t)*smoothstep(v/4.6,v/8.,t);}
      else if(k<4.5){float g=1.-exp(-t*2.2);R=(.5+2.1*g)*big;s=.34;axis=vec3(0.,1.,0.);c=m+vec3(0.,.25+.5*g*exp(-t),0.);deep=1.1*exp(-t*1.15);}
      else{float u=max(t-.7,0.);R=(1.0+1.1*u)*big;s=1.7;axis=vec3(0.,1.,0.);c=m+vec3(0.,(2.6+1.4*own.y)*big*exp(-u*.35)+.4,0.)+wind*.6*u;deep=.55*smoothstep(0.,.5,u)*exp(-u*.75);}
    }else if(kind==4.){
      // At an oar: a little water as the blade goes in, the swirl it leaves behind it, and drops off it going forward.
      if(k<1.){R=.10+.45*min(t,.5);c=m+vec3(r.x*.2,.06+1.1*t-3.*t*t,r.z*.2);s=1.3;axis=vec3(0.,1.,0.);deep=.95*exp(-t*6.);}
      else if(k<2.5){R=.22+.42*(1.-exp(-t*1.6));c=m+vec3(0.,.02,0.);s=.13;axis=vec3(0.,1.,0.);deep=.45*exp(-t*1.5)*smoothstep(0.,.12,t);}
      else{R=.13;c=m+vec3(0.,.16-.5*t,0.);s=.6;axis=vec3(0.,1.,0.);deep=.30*exp(-t*4.);}
    }else if(kind==5.){ // a magazine
      float B=wide_*.5,grow=1.-exp(-t*2.6),up=B*.55+9.*t+.9*t*t*exp(-t*.22);vec3 d=vec3(h11(id*1.3+.7),h11(id*2.7+3.1),h11(id*4.9+5.3));
      if(k<8.){ // the ball: fire that rolls up into smoke from outside inward, flattens and draws up a stem
        // Laid evenly over a ball, turn by golden turn, so that it is round from everywhere; what is low is drawn in under what is high as it lifts.
        float j=floor(id*.2),a=j*2.39996+d.x*.5,y=-.22+1.18*(j+.5)/30.,top=smoothstep(-.1,.75,y),roll=smoothstep(1.2,6.,t),Rf=B*.64*grow*(.86+.28*d.z)*(1.+.035*t*top),r=sqrt(max(1.-y*y,.0))*mix(1.,mix(.42,1.12,top),roll);
        c=m+vec3(cos(a)*r*Rf,max((B*.30+(up-B*.55)*(.25+.75*top))*grow+y*Rf*mix(1.,.72,roll*top),1.5),sin(a)*r*Rf)+wind*.55*max(t-1.,0.)*(.4+.6*top);
        R=(B*.33*grow+1.2+.55*t)*(.72+.56*d.y);s=1.;float life=mix(.8,2.3,d.y);fire=1.1*exp(-pow(t/life,1.5));deep=mix(5.,2.3,smoothstep(0.,6.,t))*exp(-max(t-5.,0.)*.055)*smoothstep(0.,.03,t);}
      else if(k<16.){ // the stem
        float a=id*2.4,h=fract(id*.137+.11);c=m+vec3(cos(a)*B*.16,3.+h*up*.80,sin(a)*B*.16)*grow+wind*.45*h*max(t-1.,0.);R=B*(.17+.08*d.z)*grow+.4*t;s=1.5;axis=vec3(0.,1.,0.);fire=.8*exp(-pow(t/1.1,1.5));deep=3.*exp(-max(t-3.,0.)*.09)*smoothstep(0.,.05,t);}
      else if(k<20.){ // water thrown out along the sea all round, and up in a skirt
        kind=1.;float a=(id+d.x*9.)*.02454,g=1.-exp(-t*1.1);float rr=B*.35+B*1.15*g;c=m+vec3(cos(a)*rr,1.5+(5.5+7.*d.y)*g*exp(-t*.45),sin(a)*rr);R=(3.+7.5*g+.4*t)*(.8+.5*d.z);s=.62;axis=vec3(0.,1.,0.);deep=1.7*exp(-t*.42)*smoothstep(0.,.1,t);}
      else if(k<24.){ // the push of air going out over the sea, white where it strikes
        kind=1.;float a=(id+8.)*.02454,rr=352.*t+B*.3;c=m+vec3(cos(a)*rr,.6,sin(a)*rr);R=rr*.21;s=.02;axis=vec3(0.,1.,0.);deep=.75*exp(-t*2.6)*smoothstep(.02,.10,t);}
      else if(k<25.){kind=3.;R=B*2.4;c=m+vec3(0.,B*.5+up*.4,0.);s=1.;fire=.034*exp(-t*1.5);deep=.5;k=2.;}
      else if(k<26.){kind=3.;R=B*3.4;c=m+vec3(0.,.4,0.);s=.012;axis=vec3(0.,1.,0.);fire=.045*exp(-t*1.4);deep=.5;}
      else{ // a ship on fire: flame that licks up and is gone, smoke that leans away, over and over
        float beat=k<28.5?.9:3.6,q=fract(uAge/beat+d.x),y=q*beat;fire=0.;if(k<28.5){R=.35+.75*sin(3.1416*min(q*1.15,1.));c=m+vec3(r.x*.8,.3+3.4*y,r.z*.8+side*.4*sin(q*3.))+wind*.25*y;s=2.3;axis=normalize(vec3(r.x*.3,1.,r.z*.3)+wind*.05);fire=1.1*(1.-q);deep=1.2;kind=3.;}
        else{R=.8+1.5*y;c=m+vec3(r.x,1.5+4.2*y,r.z)+wind*.75*y;s=1.;deep=1.9*(1.-q)*smoothstep(0.,.12,q);t=y+3.;}}
    }else if(kind==6.||kind==7.){ // timbers past counting; and the trails that the hottest of them leave
      vec3 d=vec3(h11(id*2.9+7.),h11(id*6.1+5.),h11(id*1.3+9.));if(kind==6.)d=vec3(h11(id*2.9+k*7.7+3.),h11(id*6.1+k*1.9+5.),h11(id*1.3+k*4.7+9.));
      float a=6.2832*d.x,el=mix(.35,1.50,sqrt(d.y)),z=d.z*d.z,fast=mix(105.,42.,z)*(.55+.6*h11(id*3.3+k*(kind==6.?2.1:0.))),tau=mix(3.2,9.,z);if(kind==7.){fast=48.+44.*d.z;tau=6.5;}
      vec3 e=vec3(cos(a)*cos(el),sin(el),sin(a)*cos(el));float u=kind==7.?(k+.6*r.x)*.13+.05:t,go=1.-exp(-u/tau);c=m+vec3(0.,4.,0.)+e*fast*tau*go;c.y-=9.81*tau*(u-tau*go);
      if(kind==7.){float old=t-u;if(old>0.&&c.y>0.){c+=wind*.7*old+vec3(0.,.8*old,0.);R=.55+1.5*sqrt(old)+.12*k;s=1.;deep=.9*exp(-old*.42)*(1.-k/21.)*smoothstep(0.,.25,old);fire=0.;kind=5.;}}
      else{R=mix(.04,.16,z);s=mix(9.,24.,d.x);float w=t*mix(7.,2.,z)*(d.y>.5?1.:-1.)+d.z*40.;axis=normalize(vec3(cos(w)*(d.x-.2),sin(w),cos(w*1.3+d.y*6.)*.8));deep=9.;fire=d.x>.8?.5*exp(-t*.4):0.;if(c.y<.05){c.y=.05;axis=normalize(vec3(d.x-.5,0.,d.y-.5)+1e-3);fire=0.;}
        kind=2.;float px=length(c-uEye.xyz)*uFwd.w*uRes.w*.62;if(R<px){deep*=R*R/(px*px)*1.6;s=max(s*R/px,1.01);R=px;}k=60.;}
    }else{
      if(k<45.5){
        // A chip too small to be worth a body of its own in Capstan, but not too small to fall: thrown in a cone, stopped by the air the sooner the smaller
        // it is, turning as it goes, and left on the water where it comes down.
        vec3 d=vec3(h11(id*2.9+k*7.7+3.),h11(id*6.1+k*1.9+5.),h11(id*1.3+k*4.7+9.)),e=normalize(mat3(uModel)*vec3((d.x-.5)*1.5,(d.y-.36)*1.25,side));float z=d.z*d.z,fast=mix(17.,5.,z)*(.45+.9*h11(id*3.3+k*2.1)),tau=mix(.16,.75,z),go=1.-exp(-t/tau);
        c=m+vec3((d.y-.5)*.22,(d.x-.5)*.14,0.)+e*fast*tau*go;c.y-=9.81*tau*(t-tau*go);c+=wind*.10*max(t-tau,0.);R=mix(.006,.017,z);s=mix(4.,11.,d.x);float w=t*mix(26.,9.,z)*(d.y>.5?1.:-1.)+d.z*40.;
        axis=normalize(vec3(cos(w)*(d.x-.2),sin(w),cos(w*1.3+d.y*6.)*.8));deep=9.;if(c.y<.01){c.y=.01;axis=normalize(vec3(d.x-.5,0.,d.y-.5)+1e-3);}
        float px=length(c-uEye.xyz)*uFwd.w*uRes.w*.62;if(R<px){deep*=R*R/(px*px)*1.6;s=max(s*R/px,1.);R=px;}}
      else{float go=1.-exp(-t/.30);c=m+out_*(.25+1.2*go)+vec3(0.,.1*t,0.)+wind*.7*max(t-.3,0.);R=.22+.85*go+.55*t;deep=.28*exp(-t*1.0)*smoothstep(0.,.06,t);}
    }
    if(deep<.012)R=0.;}
  // A square that just holds the body as it is seen from here: long one way if the body is.
  vec3 V=normalize(c-uEye.xyz);float al=dot(axis,V);vec3 u=axis-V*al;float across=length(u);u=across>.02?u/across:uRight.xyz;vec3 w=normalize(cross(u,V));float ru=R*sqrt(s*s*across*across+al*al),rw=R;float far=length(c-uEye.xyz),big=max(ru,rw);float wide=1./sqrt(max(1.-big*big/(far*far),.12));   // near to, a ball is seen from inside its own width
  if(kind!=1.&&R>.05)deep*=smoothstep(.9,2.1,far/big);
  vec2 q=aUV*2.-1.;vQ=q;vBall=vec4(c,R);vHow=vec4(deep,fire,t,id+k*.37+kind*1000.);vLong=vec4(axis,s);
  vec3 p=c+(u*q.x*ru+w*q.y*rw)*1.10*wide;gl_Position=R>0.?uVP*vec4(p,1.):vec4(0.,0.,-9.,1.);
}
