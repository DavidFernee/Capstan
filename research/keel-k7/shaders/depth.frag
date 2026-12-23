in vec3 vP,vN;in vec2 vT;flat in vec3 vC;flat in int vM;in float vCov;in vec3 vL;
uniform int uPass;
void main(){if(uPass==3&&vCov<.6)discard;
  if(vM==13&&leafGap(vP,uPass==2||uPass==4?.35:abs(dot(normalize(vN),normalize(uEye.xyz-vP))),uPass==2||uPass==4?0.:length(uEye.xyz-vP)))discard;}
