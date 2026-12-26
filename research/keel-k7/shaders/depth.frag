in vec3 vP,vN;in vec2 vT;flat in vec3 vC;flat in int vM;in float vCov;in vec3 vL;
uniform int uPass;
#ifdef SOLID
void main(){}
#else
void main(){
  if(uPass==3&&vCov<.6||vCov<.04&&vM!=5&&vM!=26)discard;
  if(vM==19){float d;if(sprayGap(vec2(fract(vT.x/16384.)*16384./16000.,vT.y/65535.),floor(vT.x/16384.),vP,length(uEye.xyz-vP),d))discard;}
  if(vM==21&&hairGap(vT,vC,fwidth(vT.x)*hairs(vT.x)))discard;
  if(vM==13&&leafGap(vP,uPass==2||uPass==4?.35:abs(dot(normalize(vN),normalize(uEye.xyz-vP))),uPass==2||uPass==4?0.:length(uEye.xyz-vP)))discard;}
#endif
