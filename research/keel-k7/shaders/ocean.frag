// One tile of one cascade: 64 deep-water waves with whole-number wave vectors,
// so the tile repeats exactly. Mip maps of s2 give the slope variance lost to
// distance, which becomes roughness in water.frag.
in vec2 vUV;layout(location=0) out vec4 o0;layout(location=1) out vec4 o1;
uniform vec4 uW[64];uniform float uTile;
void main(){
  vec2 q=vUV*2.*PI;vec3 D=vec3(0);vec2 s=vec2(0);float j=0.;
  for(int i=0;i<64;i++){vec4 w=uW[i];float p=dot(w.xy,q)-w.w;float S=sin(p),C=cos(p);
    float m=length(w.xy);vec2 k=w.xy*2.*PI/uTile;
    D.xz-=w.z*w.xy/m*S;D.y+=w.z*C;s-=w.z*k*S;j+=w.z*length(k)*C;}
  o0=vec4(D,1.-j);o1=vec4(s,dot(s,s),1.);
}
