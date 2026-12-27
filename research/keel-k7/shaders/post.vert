// Exposure as a photographer would set it: towards the middle of what is in the frame, within limits. It is one number for the whole
// picture, so it is worked out at the three corners and not at every pixel.
out vec2 vUV;flat out float vExposure;uniform sampler2D uB2;
void main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);vUV=p;gl_Position=vec4(p*2.-1.,1.,1.);
  float m=0.,w=0.;for(int y=0;y<5;y++)for(int x=0;x<5;x++){vec2 g=vec2(.1+.2*float(x),.1+.2*float(y));float k=1.-.6*length(g-.5);m+=k*log2(dot(textureLod(uB2,g,0.).rgb,vec3(.2126,.7152,.0722))*uSunCol.w+1e-4);w+=k;}
  vExposure=uSunCol.w*exp2(clamp((-2.05-m/w)*.55,-.7,1.));}
