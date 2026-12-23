layout(location=0) in vec3 aPos;
layout(location=1) in vec2 aOct;
layout(location=2) in vec2 aUV;
layout(location=3) in vec4 aCol;
uniform mat4 uModel;uniform float uLuff,uSpan;uniform bool uSkin;uniform vec3 uApp;uniform mat4 uBone[13];uniform int uPass; // 0 colour, 1 mirrored colour, 2 shadow, 3 depth, 4 wide shadow
centroid out vec3 vP,vN;centroid out vec2 vT;flat out vec3 vC;flat out int vM;out float vCov;centroid out vec3 vL;
invariant gl_Position; // the colour pass must land exactly on the depth laid down before it
void main(){
  vec2 e=aOct;vec3 n=vec3(e.x,1.-abs(e.x)-abs(e.y),e.y);
  if(n.y<0.)n.xz=(1.-abs(n.zx))*vec2(n.x>=0.?1.:-1.,n.z>=0.?1.:-1.);
  n=normalize(n);vec3 p=aPos*(uSkin?.000025:.001);int m=int(aCol.a*255.+.5);vCov=1.;vL=p;
  float t=uEye.w;
  if(uSkin){int k=int(aUV.x*65535.+.5);float w=aUV.y;mat4 B=uBone[min(k&15,12)]*(1.-w)+uBone[min((k>>8)&15,12)]*w;if(m==21)B=uBone[2];p=(B*vec4(p,1.)).xyz;n=normalize(mat3(B)*n);}
  if(m==1&&abs(n.y)<.98){ // hatch tarpaulins lie flat and do not fly
    // Sail: slow breathing over the whole cloth, quick flutter at the leech.
    float u=aUV.x,v=aUV.y;float size=aCol.r*25.5*.02;float ph=p.x*.7+p.y*.3;
    float a=size*(.055*u*(1.-u)*4.*v*(sin(t*.83+ph*.2)+.5*sin(t*1.71+ph))
      +.018*pow(u,5.)*v*sin(t*9.+v*21.)*(.6+.4*sin(t*1.3)));
    a+=uLuff*size*(.16*sin(t*11.+v*5.-u*9.)*u*(1.-.4*v)+.07*sin(t*17.+u*23.));
    p+=n*a;
    vec3 T=normalize(cross(vec3(0,1,0),n));n=normalize(n+vec3(0,1,0)*.045*pow(u,4.)*cos(t*9.+v*21.)+T*.02*cos(t*1.71+ph)*(1.-2.*u));
  }else if(m==18){ // a dolphin swims with the after half of its body
    float w=smoothstep(-.25,1.25,p.x);p.y+=.17*w*w*sin(t*7.5-p.x*1.9);
  }else if(m==16){ // plumage: long wings flex, with a few slow beats now and then
    float w=max(abs(p.z)-.08,0.);p.y+=w*w*(.10+.16*sin(t*1.3)+.42*smoothstep(.55,.9,sin(t*.37))*sin(t*8.5));
  }else if(m==4){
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
    float r=m==26?.016:aUV.y*65535./16.*.001;float body=max(r,.010);
    float px=uPass==2?uUp.w*.6:dot(P-uEye.xyz,uFwd.xyz)*uFwd.w*uRes.w*1.35;
    float R=max(r,px);P+=N*(R-body);vCov=pow(clamp(r/R,.0,1.),.5);
  }
  vT=aUV*65535.;if(m==26&&uSpan>=0.)vT.x*=length(uModel[0].xyz); // the plait keeps its size however long the line
  if(m==21){ // hair. Each lock is a light cantilever in the apparent wind: drag grows with the square of
    // the speed, stiffness and weight hold it, and the head shelters whatever lies against it.
    int k=int(vT.x+.5);float v=aUV.y,L=float(k>>12)*.02+.015,hold=1.6+float((k>>5)&7)*1.05;vT=vec2(float((k>>4)&1),v);
    float U=length(uApp);vec3 W=uApp/max(U,.01),C=(uModel*uBone[2]*vec4(-.008,1.655,0.,1.)).xyz,O=normalize(P-C);
    float ph=aCol.r*611.+aCol.g*377.+aCol.b*150.,gust=.78+.22*sin(t*1.3+C.x*.4)+.16*sin(t*3.1+ph*.05),Ug=U*gust,s=Ug*Ug/(Ug*Ug+hold*hold);
    vec3 X=normalize(cross(W,vec3(0.,1.,0.))+vec3(1e-4,0.,0.));float w=t*(5.+U*1.4)-v*4.5;
    vec3 q=W*s+s*(1.05-s)*(X*.42*sin(w+ph)+vec3(0.,1.,0.)*.30*sin(w*1.27+ph*1.7))+vec3(0.,.30*s*s,0.);
    q-=O*min(dot(q,O),0.);P+=q*L*v*v*.95;N=normalize(N*(dot(N,O)<0.?-.35:.35)+O);
  }
  vP=P;vN=N;vC=aCol.rgb;vM=m;
  if(uPass==1)P.y=-P.y;
  gl_Position=(uPass==2?uSVP:uPass==4?uSVP2:uVP)*vec4(P,1.);if(uPass==4&&(m==5||m==26))gl_Position=vec4(0.,0.,-9.,1.);
}
