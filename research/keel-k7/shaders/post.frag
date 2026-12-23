in vec2 vUV;out vec4 o;uniform sampler2D uHDR,uB0,uB1,uB2;uniform float uFlip;
float lum(vec3 c){return dot(c,vec3(.2126,.7152,.0722));}
// Film response of our own: middle grey stays put, shadows keep detail, highlights roll off over six stops.
vec3 film(vec3 x){vec3 e=log2(max(x,1e-6)/.18);vec3 t=e/(1.+pow(abs(e)*mix(vec3(.150),vec3(.215),step(0.,e)),vec3(1.55)));return .18*exp2(t*1.10);}
void main(){
  vec2 u=vUV;if(uFlip>.5)u.y=1.-u.y;vec2 e=uRes.zw;
  vec3 c=textureLod(uHDR,u,0.).rgb;
  // A lens resolves edges a little better than four samples do: sharpen, but never past the neighbours.
  vec3 n0=textureLod(uHDR,u+vec2(e.x,0.),0.).rgb,n1=textureLod(uHDR,u-vec2(e.x,0.),0.).rgb,n2=textureLod(uHDR,u+vec2(0.,e.y),0.).rgb,n3=textureLod(uHDR,u-vec2(0.,e.y),0.).rgb;
  vec3 lo=min(c,min(min(n0,n1),min(n2,n3))),hi=max(c,max(max(n0,n1),max(n2,n3)));c=clamp(c+(c*4.-n0-n1-n2-n3)*.16/(1.+lum(c)*.6),lo,hi);
  vec3 b=textureLod(uB0,u,0.).rgb*.5+textureLod(uB1,u,0.).rgb*.3+textureLod(uB2,u,0.).rgb*.2;
  c=mix(c,b,.045);
  // Exposure as a photographer would set it: towards the middle of what is in the frame, within limits.
  float m=0.,w=0.;for(int y=0;y<5;y++)for(int x=0;x<5;x++){vec2 g=vec2(.1+.2*float(x),.1+.2*float(y));float k=1.-.6*length(g-.5);m+=k*log2(lum(textureLod(uB2,g,0.).rgb)*uSunCol.w+1e-4);w+=k;}
  float ev=clamp((-2.05-m/w)*.55,-.7,1.);
  vec2 q=(u-.5)*vec2(uRight.w,1.);c*=1.-.14*dot(q,q);
  c*=uSunCol.w*exp2(ev);
  // Strong colours lose their purity as they brighten, as they do on film and to the eye.
  float l=lum(c);c=mix(c,vec3(l),.35*smoothstep(1.,9.,l)+.03);
  vec3 f=film(c);float fl=film(vec3(lum(c))).x;c=mix(f,c*fl/max(lum(c),1e-5),.35);
  c=clamp(c,0.,1.);c=mix(12.92*c,1.055*pow(c,vec3(1./2.4))-.055,step(.0031308,c));
  c+=(h12(gl_FragCoord.xy+fract(uEye.w)*61.)-.5)*(1.6/255.);
  o=vec4(clamp(c,0.,1.),1.);
}
