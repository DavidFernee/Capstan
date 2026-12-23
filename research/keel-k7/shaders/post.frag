in vec2 vUV;out vec4 o;uniform sampler2D uHDR,uB0,uB1,uB2;uniform float uFlip;
float lum(vec3 c){return dot(c,vec3(.2126,.7152,.0722));}
vec3 curve(vec3 x){return x*(1.+x/36.)/(1.+x);}
void main(){
  vec2 u=vUV;if(uFlip>.5)u.y=1.-u.y;
  vec3 c=textureLod(uHDR,u,0.).rgb;
  vec3 b=textureLod(uB0,u,0.).rgb*.5+textureLod(uB1,u,0.).rgb*.3+textureLod(uB2,u,0.).rgb*.2;
  c=mix(c,b,.055);
  vec2 q=(u-.5)*vec2(uRight.w,1.);c*=1.-.20*dot(q,q);
  c*=uSunCol.w;
  // Highlights roll off half by luminance and half by channel: bright
  // cloud and foam go white without the mid-tones losing colour.
  float l=max(lum(c),1e-5);vec3 a=c*(curve(vec3(l)).x/l),d=curve(c);c=mix(a,d,.55);
  c=pow(clamp(c,0.,1.),vec3(1./2.2));
  c=mix(c,c*c*(3.-2.*c),.46);float g=lum(c);c=mix(vec3(g),c,1.06);
  c+=(h12(gl_FragCoord.xy+fract(uEye.w)*61.)-.5)*(1.6/255.);
  o=vec4(clamp(c,0.,1.),1.);
}
