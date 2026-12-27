# Writes lib/trials.cap from the points read_curves.py found; the rooms, fires and tables were typed in from the reports named in it.
#   python3 -I make_trials.py curves.json research/keel-fire/lib/trials.cap
import sys
import json
d=json.load(open(sys.argv[1]))
def ser(t,k): 
    for s in d:
        if s['title'].replace(',','').strip()==t.replace(',',''): return s['ser'].get(k,[])
    raise KeyError(t)
def interp(p,x):
    if not p or x<p[0][0]-.3 or x>p[-1][0]+.3: return None
    # average duplicates near x
    for i in range(1,len(p)):
        if p[i][0]>=x:
            a,b=p[i-1],p[i]
            return b[1] if b[0]==a[0] else a[1]+(b[1]-a[1])*(x-a[0])/(b[0]-a[0])
    return p[-1][1]
def curve(titleT,titleH,step,n,cols=('solid(0.0,)',),cf='dash(0.0,)'):
    out=[]
    for i in range(1,n+1):
        x=i*step
        def av(t,ks):
            v=[interp(ser(t,k),x) for k in ks]; v=[q for q in v if q is not None]
            return sum(v)/len(v) if v else None
        out.append((av(titleT,cols),av(titleH,cols),av(titleT,(cf,)),av(titleH,(cf,))))
    return out
o=[]
o.append('''// Keel fire: trials. Full size fires in real rooms, burnt and measured by others: the room, the fire they lit, and what their thermometers read.
//
// Steckler, Quintiere and Rinkinen 1982 (NBSIR 82-2520, table A-1): 55 steady gas fires in one room with one opening.
// All the rest: the measured curves drawn in NIST Technical Note 1889v3 (Peacock, Reneke and Forney, the CFAST validation guide, appendix C), read off its
// lines by computer, with that guide's own model's curve beside them, so that ours can be judged against a well known one.
//   NIST/NRC      15 fires, 0.4 to 2.2 MW, in a hall 21.7 m long (NIST SP 1013-1)                NBS suite      a small room, a corridor and a third room (NBSIR 88-3752)
//   WTC           6 fires of 2 to 3 MW in a 7 m room (NCSTAR 1-5B)                               UL/NIST        4 fires under roof vents opened and shut
//   VTT           a hall 19 m high (GRS-227 for its fuel)                                        FM/SNL         5 fires in a room of 1,300 m3 with fans
//   Furniture     a sofa in a room, to flashover, twice; and a bedroom lined with plywood (J. Res. NIST 96, 411)
// KEPT BACK means nobody looked at our answer for it until every number in inside.cap was set. The plan was fixed before the first run.
export struct Trial { string name;string series;bool kept;int room;int every;int lasts;Inside b;     // every: s between readings; lasts: s of the fire that are scored
    List<int> hot;List<int> low;List<int> their_hot;List<int> their_low;List<Turn> turns;                  // C x 10 and cm; -1 where nothing was read
    void see(int h,int l,int th,int tl){self.hot.push(h);self.low.push(l);self.their_hot.push(th);self.their_low.push(tl);}
    void turn(int s,int gap,int open){self.turns.push(new Turn{at:s,gap:gap,open:open});}}
export struct Turn { int at;int gap;int open; }                                          // a vent opened or shut part way
Trial trial(string series,string name,bool kept,int room,int every,int lasts,Inside b){return new Trial{name:name,series:series,kept:kept,room:room,every:every,lasts:lasts,b:b,hot:new List<int>(),low:new List<int>(),their_hot:new List<int>(),their_low:new List<int>(),turns:new List<Turn>()};}
void steady(Burner f,int up,int kw,int until,int down){f.then(up,kw);f.then(until,kw);f.then(until+down,0);}
''')
def see(T,H,step,n,**k):
    r=[]
    for a in curve(T,H,step,n,**k):
        v=[a[0],a[1],a[2],a[3]]
        r.append('t.see('+','.join('-1' if x is None else str(max(0,round(x*(10 if i%2==0 else 100)))) for i,x in enumerate(v))+');')
    return ''.join(r)
def amb(T,cols=('solid(0.0,)',)):
    p=ser(T,cols[0]); return p[0][1]
# NRC
nrc={1:(390,148,1202,150,.0593,0),2:(1130,180,445,1,.058,0),3:(1140,178,1201,183,0,0),4:(1140,178,636,1,.058,1),5:(1140,178,1201,183,0,1),7:(380,129,1203,128,.0712,0),8:(1130,176,434,1,.0645,0),9:(1120,175,1201,184,0,0),10:(1130,176,650,1,.0712,1),13:(2220,177,187,1,.0833,0),14:(1130,176,1205,186,0,0),15:(1130,180,1200,187,0,0),16:(2200,177,205,1,.0712,1),17:(1110,181,91,1,.0833,0),18:(1130,178,1202,187,0,0)}
o.append('''// NIST/NRC: marinite board walls, gypsum floor; heat from the fuel flow, corrected (tables 3-1, 3-2); leaks as last measured before the test (appendix C), shared between floor and ceiling.
Stuff marinite(int mm){return stuff(130,690,950,mm);}
Trial nrc(int n,int warm,int kw,int up,int hold,int down,int leak,bool fans,int soot,int shines,bool kept){
    Inside b=inside(warm);int r=b.room(qn(217,10),cm(710),cm(382),marinite(25),stuff(160,790,900,13));if(leak==0){b.gap(r,OUTSIDE,qn(2,1),0,qn(2,1));}else{b.gap(r,OUTSIDE,Q_ONE*leak/20000,0,Q_ONE);b.gap(r,OUTSIDE,Q_ONE*leak/20000,cm(280),cm(380));}
    if(fans){b.fan(r,cm(106),cm(240));b.fan(r,-cm(103),cm(240));}
    Burner f=b.burner(r,cm(10),Q_ONE,OPEN_FLOOR,part(shines),part(soot));steady(f,up,kw,up+hold,down);return trial("NIST/NRC",$"test {n}",kept,r,60,up+hold+down,b);}
''')
L=[]
for n,(kw,up,hold,down,leak,fan) in nrc.items():
    T=f'HGL Temperature, NIST/NRC Test {n}';H=f'HGL Height, NIST/NRC Test {n}'
    kept='false' if n<=5 else 'true'; soot,sh=(280,400) if n==17 else (15,440)
    N=min(29,(up+hold+down)//60+4)
    o.append(f'Trial nrc_{n}(){{Trial t=nrc({n},{round(max(15,amb(T)))},{kw},{up},{hold},{down},{round(leak*10000)},{"true" if fan else "false"},{soot},{sh},{kept});{see(T,H,1,N)}return t;}}'); L.append(f'nrc_{n}()')
o.append('''// NBS suite: a gas burner against the back wall of a small room, which opens on a corridor (tables 10 to 14). Test 100 O had the corridor's outer door sealed but for a hole the size of the gap under it.
Trial suite(string name,bool shut,bool third,int shines,int soot,bool corridor,bool kept){
    Inside b=inside(22);Stuff board=stuff(120,720,1290,13);int r=b.room(cm(234),cm(234),cm(216),stuff(120,128,1040,50),stuff(360,750,1040,113));int c=b.room(cm(1219),cm(244),cm(244),board,stuff(170,930,1090,13));
    b.gap(r,c,cm(81),0,cm(160));if(shut){b.gap(c,OUTSIDE,cm(76),0,cm(2));}else{b.gap(c,OUTSIDE,cm(76),0,cm(203));}if(third){int e=b.room(cm(224),cm(94),cm(243),stuff(170,930,1090,13),concrete());b.gap(c,e,cm(79),0,cm(204));}
    Burner f=b.burner(r,cm(50),cm(38),BY_WALL,part(shines),part(soot));steady(f,10,110,900,10);int at=r;if(corridor){at=c;}return trial("NBS suite",name,kept,at,60,900,b);}
''')
for x,shut,third,sh,soot,kept in [('100A','false','false',200,5,'false'),('100O','true','false',300,40,'false'),('100Z','false','true',300,40,'true')]:
    for tree,cor,nm in [(1,'false','fire room'),(4,'true','corridor')]:
        T=f'HGL Temperature, NBS Test {x}, Tree {tree}';H=f'HGL Height, NBS Test {x}, Tree {tree}'
        f=f'suite_{x.lower()}_{tree}'
        o.append(f'Trial {f}(){{Trial t=suite("{x[:3]} {x[3]}, {nm}",{shut},{third},{sh},{soot},{cor},{kept});{see(T,H,1,18)}return t;}}'); L.append(f+'()')
o.append('''// WTC: marinite walls, air in low at one end and smoke out high at the other; heat as measured (table 3-5).
Trial wtc(int n,int kw,int lasts,int soot,int shines){Inside b=inside(20);int r=b.room(cm(704),cm(360),cm(382),stuff(130,737,1250,25),stuff(160,790,900,25));b.gap(r,OUTSIDE,cm(240),cm(30),cm(100));b.gap(r,OUTSIDE,cm(240),cm(212),cm(282));
    Burner f=b.burner(r,cm(10),cm(160),OPEN_FLOOR,part(shines),part(soot));steady(f,10,kw,lasts,15);return trial("WTC",$"test {n}",true,r,60,lasts,b);}
''')
for n,kw,la,soot,sh in [(1,1970,860,15,440),(2,2410,370,114,390),(3,1990,980,114,390),(4,3240,840,15,440),(5,3000,3070,15,440),(6,2980,3020,15,440)]:
    T=f'HGL Temperature, WTC Test {n}';H=f'HGL Height, WTC Test {n}'
    st=1; N=min(la//60+6,56)
    o.append(f'Trial wtc_{n}(){{Trial t=wtc({n},{kw},{la},{soot},{sh});{see(T,H,1,N)}return t;}}'); L.append(f'wtc_{n}()')
o.append('''// UL/NIST: one door, and two roof hatches of 1.44 m2 opened and shut in turn (table 4.6). ASSUMED: walls of plasterboard, for the guide does not say.
Trial hatches(int n,int lasts){Inside b=inside(20);int r=b.room(cm(610),cm(430),cm(240),plasterboard(),concrete());b.gap(r,OUTSIDE,cm(90),0,cm(210));b.hole(r,cm(144));b.hole(r,cm(144));b.gaps[1].open=0;b.gaps[2].open=0;b.burner(r,cm(39),cm(86),OPEN_FLOOR,part(200),part(5));return trial("UL/NIST",$"fire {n}",true,r,120,lasts,b);}
''')
ul={1:[(1215,430,0),(1840,430,1),(2168,430,2),(2474,430,0),(2955,1011,0),(3170,1011,1),(3604,1011,2),(3840,1011,0),(4153,2188,0),(4284,2188,1)],2:[(565,2144,0),(833,2144,1),(931,2144,2)],3:[(453,476,0),(816,476,1),(1153,476,2),(1640,1002,0),(1936,1002,1),(2233,1002,2)],4:[(519,1011,0),(967,1011,1),(1325,1011,2),(1559,470,2),(1653,470,1),(2013,470,0),(2411,470,1),(2910,470,2),(3399,2188,2),(3586,2188,0),(3803,2188,1),(4035,2188,2)]}
for n,seg in ul.items():
    T=f'HGL Temperature, UL/NIST Vents Test {n}';H=f'HGL Height, UL/NIST Vents Test {n}'
    s=f'Trial ul_{n}(){{Trial t=hatches({n},{seg[-1][0]});Burner f=t.b.burners[0];'; prev=0;ho=0
    for e,kw,v in seg:
        s+=f'f.then({prev+10},{kw});f.then({e},{kw});'
        if v!=ho:
            for g in (1,2):
                a=1 if ho>=g else 0; bb=1 if v>=g else 0
                if a!=bb: s+=f't.turn({prev},{g},{bb});'
            ho=v
        prev=e
    s+=f'f.then({prev+10},0);{see(T,H,2,seg[-1][0]//120,cf="solid(1.0, 0.0, 0.0)")}return t;}}'
    o.append(s); L.append(f'ul_{n}()')
o.append('''// VTT: a hall 27 by 14 m, 19 m high at the peak of a sloping roof, taken as a flat 15.8 m with the same room in it; sheet steel on wool; four leaks of half a square metre, two high up.''')
T='HGL Temperature, VTT Case 1';H='HGL Height, VTT Case 1'
def vt(t):
    p=[q for q in ser(t,'solid(0.0,)')]; import collections
    out=[]
    for m in range(1,9):
        q=[y for x,y in p if abs(x-m)<.1]; q=[y for y in q if y>max(q)*.8]; out.append(sum(q)/len(q))
    return out
s='Trial hall_1(){Inside b=inside(20);int r=b.room(cm(2700),cm(1400),cm(1580),sheet_and_wool(),concrete());b.gap(r,OUTSIDE,Q_ONE,0,Q_ONE);b.gap(r,OUTSIDE,Q_ONE,cm(1150),cm(1250));Burner f=b.burner(r,Q_ONE,cm(117),OPEN_FLOOR,part(350),part(15));f.then(13,1251);f.then(90,1706);f.then(288,1858);f.then(327,1782);f.then(409,1365);f.then(438,0);Trial t=trial("VTT","19 m hall",true,r,60,420,b);'
for i,(a,c) in enumerate(zip(vt(T),vt(H))): s+=f't.see({round(a*10)},{round(c*100)},{round(interp(ser(T,"dash(0.0,)"),i+1)*10)},{round(interp(ser(H,"dash(0.0,)"),i+1)*100)});'
o.append(s+'return t;}'); L.append('hall_1()')
o.append('''// FM/SNL: a room 18 by 12 by 6 m with fans, 10 changes of air an hour or 1; 516 kW reached as the square of time in 4 minutes. The five tests whose growth the guide gives.
Trial sandia(int n,int warm,int changes,int lasts){Inside b=inside(warm);int r=b.room(cm(1830),cm(1220),cm(610),marinite(25),concrete());int v=Q_ONE*1362*changes/3600;b.fan(r,v,cm(490));b.fan(r,-v,cm(580));b.gap(r,OUTSIDE,cm(10),0,cm(20));Burner f=b.burner(r,cm(10),cm(90),OPEN_FLOOR,part(350),part(95));for(int s=20;s<=240;s+=20){f.then(s,516*s*s/57600);}f.then(lasts,516);f.then(lasts+5,0);return trial("FM/SNL",$"test {n}",true,r,60,lasts,b);}
''')
for n,ch in [(1,10),(2,10),(4,1),(5,10),(7,1)]:
    T=f'HGL Temperature, FM/SNL Test {n}';H=f'HGL Height, FM/SNL Test {n}'
    p=ser(T,'solid(0.0,)'); pk=max(p,key=lambda q:q[1])[0]
    print('//',n,'peak at',pk,'ambient',p[0][1],file=sys.stderr)
    o.append(f'Trial sandia_{n}(){{Trial t=sandia({n},{round(p[0][1])},{ch},600);{see(T,H,1,13)}return t;}}'); L.append(f'sandia_{n}()')
o.append('''// Furniture: a two seat sofa with a window or a door; and a bed, headboard and table in a room lined with plywood. Heat read by eye from figures 14 and 18 of the journal paper.
Trial sofa_room(string name,int wide,int sill,int top){Inside b=inside(25);int r=b.room(cm(394),cm(226),cm(231),plasterboard(),concrete());b.gap(r,OUTSIDE,cm(wide),cm(sill),cm(top));b.burner(r,cm(40),cm(130),OPEN_FLOOR,part(350),part(130));return trial("Furniture",name,true,r,60,1200,b);}
''')
for n,name,g,hr in [(1,'sofa, window','200,87,200',[(300,20),(350,200),(400,1000),(440,1950),(480,2200),(510,2100),(550,1200),(600,700),(650,480),(700,440),(800,270),(1000,120),(1500,40)]),(6,'sofa, door','129,0,200',[(350,30),(400,300),(450,1400),(505,2370),(540,1900),(580,1100),(630,500),(700,300),(800,240),(1000,180),(1500,50)])]:
    T=f'HGL Temperature, NBS 1 Room, Test {n}';H=f'HGL Height, NBS 1 Room, Test {n}'
    o.append(f'Trial sofa_{n}(){{Trial t=sofa_room("{name}",{g});Burner f=t.b.burners[0];'+''.join(f'f.then({a},{b});' for a,b in hr)+see(T,H,1,20,cols=('solid(0.0,)','solid(1.0, 0.0, 0.0)'))+'return t;}'); L.append(f'sofa_{n}()')
T='HGL Temperature, NBS Wall Burning Test 2';H='HGL Height NBS Wall Burning Test 2'
o.append('Trial bedroom(){Inside b=inside(25);int r=b.room_of(cm(366),cm(244),cm(244),plasterboard(),stuff(120,545,1215,6),concrete());b.gap(r,OUTSIDE,cm(76),0,cm(203));Burner f=b.burner(r,cm(50),cm(150),BY_WALL,part(350),part(60));f.then(60,40);f.then(240,300);f.then(280,1000);f.then(320,2500);f.then(360,3600);f.then(410,3950);f.then(450,3600);f.then(500,2500);f.then(525,1500);f.then(540,0);Trial t=trial("Furniture","bedroom lined with plywood",true,r,60,520,b);'+see(T,H,1,9)+'return t;}'); L.append('bedroom()')
o.append('export List<Trial> trials(){List<Trial> l=new List<Trial>();'+''.join(f'l.push({x});' for x in L)+'return l;}')
# Steckler
W={'2':24,'3':36,'4':49,'5':62,'6':74,'7':86,'8':99}
A=[l.split() for l in '''2 62.9 A .251 .57 190 72 26
3 62.9 A .358 .74 164 62 28
4 62.9 A .457 .86 141 50 22
4 62.9 A .465 .86 135 39 13
5 62.9 A .523 .91 129 47 23
6 62.9 A .563 .97 129 48 29
6 62.9 A .560 .91 130 51 31
6 62.9 A .624 1.03 109 33 12
6 62.9 A .605 1.03 116 34 13
7 62.9 A .616 1.03 120 44 26
8 62.9 A .677 1.09 109 36 22
F 62.9 A .464 .74 143 53 30
T 62.9 A .302 .74 177 78 26
T 62.9 A .304 .74 177 79 26
O 62.9 A .117 .80 270 157 16
6 31.6 A .446 .97 86 41 29
6 105.3 A .624 .97 183 69 35
6 158 A .688 .91 243 81 36
2 62.9 B .203 1.14 248 74 32
3 62.9 B .286 1.14 216 59 30
4 62.9 B .354 1.31 194 48 24
5 62.9 B .380 1.31 197 51 29
6 62.9 B .442 1.37 181 38 21
6 62.9 B .439 1.37 186 51 30
6 62.9 B .449 1.37 176 36 20
7 62.9 B .474 1.43 179 47 29
8 62.9 B .502 1.49 172 44 29
F 62.9 B .355 1.37 194 50 28
T 62.9 B .245 1.37 216 65 26
T 62.9 B .257 1.37 215 62 23
6 31.6 B .345 1.37 118 37 26
6 105.3 B .502 1.31 234 51 27
2 62.9 C .243 1.03 209 53 9
3 62.9 C .340 1.09 173 34 7
4 62.9 C .388 1.14 173 46 21
5 62.9 C .441 1.20 160 41 20
6 62.9 C .488 1.26 152 36 18
6 62.9 C .475 1.26 156 41 23
7 62.9 C .549 1.26 140 29 14
8 62.9 C .584 1.31 134 29 15
F 62.9 C .438 1.26 153 32 10
F 62.9 C .421 1.26 158 35 14
T 62.9 C .306 1.14 178 48 9
O 62.9 C .117 1.09 288 153 8
6 31.6 C .391 1.26 94 27 18
6 105.3 C .590 1.20 207 38 14
6 158 C .657 1.20 289 56 16
6 62.9 AR .522 1.26 136 21 6
6 62.9 BR .467 1.49 190 25 6
6 62.9 CR .483 1.37 161 24 7
6 62.9 DR .478 1.49 153 27 6
6 62.9 ER .497 1.26 149 21 6
6 62.9 FR .541 1.14 129 24 7
6 62.9 GR .575 1.09 117 28 7
6 62.9 HR .483 1.26 150 19 7'''.split('\n')]
assert len(A)==55,len(A)
o.append('''// Steckler: a room 2.80 m square and 2.13 m high, a 30 cm gas burner. wide, sill (cm); W x 10; where the fire stood; air through the door (g/s), height of the smoke (cm), smoke, air below it and air outside (C).
export struct Still { int wide;int sill;int watts;int place;int raised;int flow;int low;int hot;int cool;int outside; }
export List<Still> stills(){List<Still> l=new List<Still>();''')
for r in A:
    op,q,loc,ma,z,tu,tl,ta=r
    wide=W.get(op,74); sill={'F':45,'T':91,'O':137}.get(op,0)
    place={'A':0,'B':2,'C':1,'D':1,'E':1,'F':0,'G':0,'H':0}[loc[0]]
    o.append(f'    l.push(new Still{{wide:{wide},sill:{sill},watts:{round(float(q)*10)},place:{place},raised:{1 if len(loc)>1 else 0},flow:{round(float(ma)*1000)},low:{round(float(z)*100)},hot:{tu},cool:{tl},outside:{ta}}});')
o.append('    return l;}')
open(sys.argv[2],'w').write('\n'.join(o)+'\n')
