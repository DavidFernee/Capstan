# research/keel-cloth/lib/draw.cap keeps its triangles to itself. This writes a copy of it, for baking only, that gives them out, with what is
# sewn to a garment in its own colour. It changes no rule about what is worn: the under layer stays.
import sys
s=open(sys.argv[1]).read()
s=s.replace("raised(s,base,nu,nv,kind,mask","raised(s,base,nu,nv,sewn_(s,kind,m.rgb),mask")
s+='''
int sewn_(Stage_ s,int kind,int rgb){if(rgb<0){return kind;}Surface k=s.kinds[kind];s.kinds.push(new Surface{layer:k.layer,kind:k.kind,rgb:rgb,of:k.of,us:k.us,vs:k.vs,round:k.round,marks:k.marks,from:k.from,to:k.to,round_at:k.round_at,lap:k.lap});return s.kinds.len()-1;}
export struct Bare { List<int> pos;List<int> nor;List<int> tri;List<int> rgb;List<int> mat; }     // sixteenths of a mm; a colour and a material for each triangle
export Bare given_out(Outfit o){List<Outfit> l=new List<Outfit>();l.push(o);Stage_ s=stage_of(l);Bare b=new Bare{pos:s.pos,nor:s.nor,tri:s.tri,rgb:new List<int>(),mat:new List<int>()};for(int i=0;i<s.what.len();i+=1){b.rgb.push(s.kinds[s.what[i]].rgb&0xFFFFFF);b.mat.push(s.kinds[s.what[i]].kind&63);}return b;}
'''
open(sys.argv[2],'w').write(s)
