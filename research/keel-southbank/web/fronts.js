// Keel Southbank: how lib/fronts.cap's kinds look, for a WebGL 2 page. Windows, floors and white lines are worked out where each pixel is, so
// a tower costs no more triangles than a box, and each line is spread over the pixel it falls in, so nothing glitters from far away.
//
// In the page's own shader, after its light: put SOUTHBANK_FRONTS, and where it has a kind k from 40 to 60,
//     o = vec4(seen(southbank_front(k, P, n, v, c, shade(P, n)), P), 1.); return;
// P: where, in metres; n: out of the wall; v: towards the eye; c: the corner's colour, straightened. It needs the page's sky(), lit() and hash().
'use strict';
const SOUTHBANK_FRONTS = `
// how much of the pixel at x lies between a and b of its turn, 0 to 1
float sb_part(float x,float a,float b){float w=max(fwidth(x),1e-4),d=b-a;vec2 e=vec2(x-w*.5,x+w*.5)-a,i=floor(e)*d+min(fract(e),vec2(d));return clamp((i.y-i.x)/w,0.,1.);}
// metres from upright to upright, and floor to floor; how much of the first is frame, and of the second is sill and head
const vec4 SB_GRID[21]=vec4[21](vec4(1.5,3.2,.03,.02),vec4(2.4,3.2,.04,.04),vec4(1.8,3.3,.03,.03),vec4(3.0,3.7,.26,.26),vec4(4.4,3.3,.25,.24),vec4(1.6,3.8,.05,.10),vec4(3.6,3.3,.10,.13),
 vec4(1.4,3.2,.04,.12),vec4(1.7,3.2,.04,.10),vec4(6.2,3.1,.13,.20),vec4(5.0,3.1,.07,.14),vec4(1.5,3.3,.04,.03),vec4(3.0,3.3,.02,.09),vec4(3.0,3.9,.07,.09),vec4(5.0,4.6,.12,.17),
 vec4(4.2,3.1,.32,.30),vec4(.9,3.0,.22,.20),vec4(5.5,4.2,.28,.12),vec4(3.6,3.3,.12,.16),vec4(1.5,3.2,.03,.02),vec4(3.,3.,.5,.5));
// the glass's own colour, and how much of the sky it gives back
const vec4 SB_GLASS[21]=vec4[21](vec4(.016,.064,.138,.22),vec4(.60,.43,.16,.45),vec4(.016,.066,.112,.25),vec4(.025,.065,.075,.20),vec4(.030,.040,.045,.18),vec4(.012,.017,.024,.13),vec4(.016,.021,.026,.10),
 vec4(.040,.040,.038,.12),vec4(.010,.058,.055,.11),vec4(.030,.038,.044,.13),vec4(.028,.036,.044,.13),vec4(.013,.027,.040,.12),vec4(.032,.060,.140,.19),vec4(.016,.040,.074,.20),vec4(.040,.042,.040,.16),
 vec4(.030,.050,.080,.18),vec4(.012,.012,.012,.02),vec4(.020,.024,.026,.15),vec4(.050,.095,.080,.20),vec4(.016,.064,.138,.22),vec4(.02,.02,.02,.0));
vec3 southbank_front(int k,vec3 P,vec3 n,vec3 v,vec3 c,float sh){
 if(k==60||abs(n.y)>.7&&k!=41)return lit(c,n,v,sh,20.,.10);
 vec4 g=SB_GRID[k-40],s=SB_GLASS[k-40];vec2 t=abs(n.x)+abs(n.z)>.01?normalize(vec2(-n.z,n.x)):vec2(1,0);vec2 q=vec2(dot(P.xz,t),P.y),w=q/g.xy;
 float open=sb_part(w.x,g.z,1.-g.z)*sb_part(w.y,g.w,1.-g.w);
 float near=1.-smoothstep(.25,.8,max(fwidth(w.x),fwidth(w.y)));vec2 pane=floor(w);float one=mix(.5,hash(pane+7.),near);
 vec3 r=reflect(-v,n);r.y=abs(r.y);vec3 up=sky(r);float edge=pow(1.-max(dot(n,v),0.),5.);
 vec3 glass=s.rgb;vec3 wall=c;
 if(k==48){glass=mix(glass,mix(vec3(.018,.095,.055),vec3(.025,.12,.125),hash(pane+3.)),near*step(.45,one));}                   // some of its panes are green panels
 else if(k==49||k==50){float in_=mix(.5,step(.42,hash(vec2(pane.x,k))),near);glass*=mix(.55,1.3,in_);s.a*=mix(.4,1.,in_);wall*=mix(1.,.93,in_);}    // every other bay is a balcony, in its own shade
 else if(k!=56)glass*=.8+.4*one;
 if(k==41){vec3 m=vec3(.86,.62,.27)*(.93+.14*one);vec3 a=lit(m*.55,n,v,sh,60.,.6)*.7+up*m*(.55+.45*edge);return mix(m*.12,a,open);}
 vec3 seen_=glass*(.75+1.3*max(dot(n,sun),0.)*sh)+up*mix(vec3(1.),glass/max(max(glass.r,glass.g),max(glass.b,.001)),.62)*.75*(s.a+(1.-s.a)*edge);
 // and lines across: white, of the wall's own colour
 float line=0.;if(k==40)line=sb_part(w.y,0.,.27);else if(k==59)line=sb_part(w.y*.5,0.,.135);
 else if(k==42){float d=max(319.-P.y,0.);line=P.y>209.?sb_part(14.*log(1.+d/40.),0.,min(1.,14./(40.+d))):sb_part(P.y/19.6,0.,.05);}
 if(k==40||k==59||k==42){open=mix(.86,1.,open)*(1.-line);if(line<.001)wall=glass;else wall=mix(glass,c,line/max(1.-open,line));}
 vec3 solid=lit(wall,n,v,sh,k==43?60.:20.,k==43?.25:.08);if(line>0.)solid+=c*.45*line;                                  // the white lines are lit from above as well
 return mix(solid,seen_,open);}
`;
if (typeof module !== 'undefined') module.exports = { SOUTHBANK_FRONTS };
