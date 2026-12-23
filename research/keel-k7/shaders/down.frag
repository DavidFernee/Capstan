in vec2 vUV;out vec4 o;uniform sampler2D uT;uniform vec4 uP; // texel, first, unused
void main(){vec2 e=uP.xy;vec3 c=vec3(0);
  for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){float w=(x==0?2.:1.)*(y==0?2.:1.);vec3 t=textureLod(uT,vUV+vec2(x,y)*e*1.3,0.).rgb;
    if(!(t.r+t.g+t.b<1e5&&t.r+t.g+t.b>-1e-3))t=vec3(0); // one bad pixel must not become a block of them
    if(uP.z>.5)t=t/(1.+max(t.r,max(t.g,t.b))*.05);c+=w*t;}
  o=vec4(c/16.,1.);}
