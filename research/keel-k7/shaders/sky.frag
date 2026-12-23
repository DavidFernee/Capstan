in vec2 vUV;out vec4 o;uniform sampler2D uSky;uniform int uPass;
void main(){
  vec2 q=vUV*2.-1.;vec3 d=normalize(uFwd.xyz+uRight.xyz*q.x*uRight.w*uFwd.w+uUp.xyz*q.y*uFwd.w);
  vec4 s=textureLod(uSky,skyUV(d),0.);vec3 c=s.rgb;
  float e=dot(d,uSun.xyz);float disc=smoothstep(.999975,.999990,e);
  c+=uSunCol.rgb*disc*160.*s.a*s.a;c+=uSunCol.rgb*.02*pow(max(e,0.),900.)*s.a;
  if(uCfg.z>.5){
    // A low hazy far shore. Scenery only: not surveyed coastline.
    float a=atan(d.z,d.x);float m=smoothstep(.25,.6,n12(vec2(a*1.6+3.,1.)));
    float h=.0014+m*(.0022*n12(vec2(a*14.,4.))+.0016*n12(vec2(a*90.,8.)))+m*.0025*step(.74,h12(vec2(floor(a*310.),2.)))*n12(vec2(a*5.,11.));
    float w=fwidth(d.y);float k=(1.-smoothstep(h-w,h+w,d.y))*smoothstep(.1,.3,m+.1);
    c=mix(c,c*vec3(.50,.58,.66),k*.8);
  }
  o=vec4(min(c,vec3(300.)),1.);
}
