// Shows the pilot on a page. Every screen, and every rule about who may open what, is Capstan's: this
// stacks the layers it draws, as a display would, and tells it what was pressed and typed.
(async()=>{const $=i=>document.getElementById(i),raw=n=>Uint8Array.from(atob(PARTS[n]),c=>c.charCodeAt(0));
const WEB=5,OTHER=6,WEBBOX=6,OTHERBOX=8,WEBGO=80,WEBFILE=87,FOUND=26,PICTURE=18,OWN=5,FILES=0,ALDIS=1,SPEAK=32,SHEET=15,RAIL=14,MENU=60,MENU_FOR=61,HANG=62,LOWER=65,DO=66,FIRST=67,LINE=7,CARD=23,PUT_BY=42,OVER=43,CARDS=44,PROGRAMS=6;
const keep={get:k=>{try{return localStorage.getItem('schooner-'+k)}catch{return null}},put:(k,v)=>{try{localStorage.setItem('schooner-'+k,v)}catch{}}};
// Two dots to a point, or on a plain screen one, which is a quarter of the work. It is settled when the page opens.
const fine=devicePixelRatio*Math.max(innerWidth/1800,innerHeight/1200,1)>1.05,code=await WebAssembly.compile(raw(fine?'fine':'plain'));
const fresh=async()=>{const i=await WebAssembly.instantiate(code,{});if(i.exports._initialize)i.exports._initialize();i.exports.begin();return i.exports};
const m=await fresh(),DOTS=m.dots(),SMALL_W=400*DOTS,SMALL_H=250*DOTS,bytes=()=>new Uint8Array(m.memory.buffer),ints=()=>new Int32Array(m.memory.buffer),text=new TextDecoder(),pen=new TextEncoder();
['sans','bold','prose','faces'].forEach((n,k)=>{const b=raw(n);const at=m.room(k,b.length);bytes().set(b,at)});
for(const[n,f]of[['Pilot','sans'],['PilotLetter','prose']])try{document.fonts.add(await new FontFace(n,raw(f)).load())}catch{}
const stage=$('stage'),picture=$('picture');let W=0,H=0,scale=1;
const measure=()=>{const w=innerWidth,h=innerHeight;scale=Math.max(w/1800,h/1200,1);if(h/scale<420)scale=h/420;if(w/scale<320)scale=w/320;W=Math.round(w/scale);H=Math.round(h/scale);
 stage.style.cssText=`width:${W}px;height:${H}px;transform:scale(${scale})`;stage.className=W<700?'narrow':''};
measure();await new Promise(r=>setTimeout(r,30));
if(!m.open(W,H))throw Error('the fonts would not load');
const clock=()=>{const d=new Date();m.time(d.getHours()*60+d.getMinutes(),d.getDay(),d.getDate(),d.getMonth())};clock();

// ---- the picture behind everything
// Capstan draws every part of it, in a worker with a copy of the module of its own, so nothing on the screen waits for it.
const STILL=12000,TOO_LONG=600,MOVING=27,TRY=29,calmly=matchMedia('(prefers-reduced-motion: reduce)');
const HAND=`async post=>{let x,W,H,hz,D,boxes,lamps;const take=(p,w,h,r)=>{const all=new Uint8ClampedArray(x.memory.buffer,p,w*h*4);if(!r)return{w,h,b:all.slice().buffer};const o=new Uint8ClampedArray(r[2]*r[3]*4);for(let j=0;j<r[3];j++)o.set(all.subarray(((r[1]+j)*w+r[0])*4,((r[1]+j)*w+r[0]+r[2])*4),j*r[2]*4);return{x:r[0],y:r[1],w:r[2],h:r[3],b:o.buffer}};
const read=p=>{const v=new Int32Array(x.memory.buffer,p,300),l=[];for(let i=0;i<v[0];i++)l.push([...v.subarray(1+i*5,6+i*5)]);return l};
return async e=>{try{if(e.open){W=e.w;H=e.h;D=e.d;x=(await WebAssembly.instantiate(e.code,{})).exports;if(x._initialize)x._initialize();x.begin();new Uint8Array(x.memory.buffer).set(e.list,x.words());const p=x.bg_open(e.list.length,W,H);if(!p)throw Error('refused');const v=new Int32Array(x.memory.buffer,p,20).slice();if(v[0]!==e.plates.length)throw Error('pictures');
e.plates.forEach((a,k)=>{if(a.w!==v[1+k*2]||a.h!==v[2+k*2])throw Error('size');new Uint8Array(x.memory.buffer).set(new Uint8Array(a.b),x.bg_room());x.bg_picture(k)});
x.bg_begin(D);hz=x.bg_hz();boxes=read(x.bg_boxes(0));lamps=read(x.bg_boxes(1));const all=lamps.find(l=>l[3]===W&&l[4]===hz);if(all)lamps=[all];post({ready:true,hz,boxes,shore:D>1?take(x.bg_shore(D),W*D,hz*D):null})}
else{const t0=performance.now(),o={parts:[]};x.bg_calm(e.calm);if(e.back)o.parts.push(['back',take(x.bg_back(e.t,0,0,W,hz),W,hz)]);else for(const l of lamps)o.parts.push(['back',take(x.bg_back(e.t,l[1],l[2],l[1]+l[3],l[2]+l[4]),W,hz,l.slice(1))]);
if(hz<H)o.parts.push(['water',take(x.bg_water(e.t),W,H-hz)]);boxes.forEach((b,i)=>o.parts.push([i,take(x.bg_float(b[0],D,e.t),b[3]*D,b[4]*D)]));o.ms=performance.now()-t0;post(o)}}catch(f){post({bad:String(f&&f.message||f)})}}}`;
const hand=async hear=>{const url=URL.createObjectURL(new Blob([`let go;const q=[];onmessage=e=>go?go(e.data):q.push(e.data);(${HAND})((m)=>postMessage(m,[...(m.parts||[]).map(p=>p[1].b),...(m.shore?[m.shore.b]:[])])).then(g=>{go=g;postMessage({here:1});q.forEach(g)})`],{type:'text/javascript'}));
 const w=await new Promise(ok=>{try{const w=new Worker(url);w.onmessage=()=>ok(w);w.onerror=e=>{e.preventDefault();ok(null)}}catch{ok(null)}setTimeout(()=>ok(null),4000)});URL.revokeObjectURL(url);
 if(w){w.onmessage=e=>hear(e.data);return{tell:(m,t)=>w.postMessage(m,t||[]),end:()=>w.terminate(),alone:true}}
 // Without a worker the same is done here, and only for the still picture.
 let off=false;const go=await(0,eval)(`(${HAND})`)(m=>{if(!off)hear(m)});return{tell:m=>go(m),end:()=>{off=true},alone:false}};
const cover=(c,img,w,h)=>{const s=Math.max(w/img.width,h/img.height),a=w/s,b=h/s;c.imageSmoothingQuality='high';c.drawImage(img,(img.width-a)/2,(img.height-b)/2,a,b,0,0,w,h)};
const blob=(n,type)=>new Blob([raw(n)],{type}),dotsOf=async n=>{const i=await createImageBitmap(blob(n,'image/webp')),c=document.createElement('canvas');c.width=i.width;c.height=i.height;const g=c.getContext('2d',{willReadFrequently:true});g.drawImage(i,0,0);return{w:i.width,h:i.height,b:g.getImageData(0,0,i.width,i.height).data.buffer}};
let shown='',turn=0,mine=null,now=null;const alive=$('alive'),started=performance.now()-STILL;
const moves=()=>!!m.moving(),seen=()=>!document.hidden&&!(W<700&&[...live.keys()].some(i=>i<10));
const ends=()=>{if(now){now.hand?.end();clearTimeout(now.wake);now.box.remove();now=null}};
// A frame, when it is time for one: no more than twelve a second, and never more than half of one core. On a machine
// that needs more than TOO_LONG for each, it stands still, and tries again a minute later.
const next=()=>{const n=now;if(!n||!n.ready||n.busy)return;
 // It gives way to whatever was pressed.
 const rest=quiet-performance.now();if(rest>0&&n.count){clearTimeout(n.wake);n.wake=setTimeout(()=>{n.wake=0;next()},rest+10);return}
const calm=m.calm(),still=!moves()||!n.hand.alone||n.slow>4;if(still){if(n.stood===calm)return;n.stood=calm}else{n.stood=null;if(!seen()){n.wake=0;return}}
 const t=still?STILL:Math.round(performance.now()-started),back=still||!n.at||t-n.at>=330||t<n.at;if(back)n.at=still?0:t;n.busy=true;n.began=performance.now();n.hand.tell({t,back,calm})};
const paper=async()=>{const k=m.scene(),d=Math.min(2,Math.max(1,Math.ceil(devicePixelRatio*scale-.01))),key=[k,W,H,d,k===OWN?mine&&mine.tag+':'+moves():0].join();if(key===shown){if(now&&!now.wake)next();return}
 shown=key;const mark=++turn,c=picture.getContext('2d');picture.width=W*d;picture.height=H*d;
 if(k===OWN){ends();cover(c,mine.img,W*d,H*d);const box=document.createElement('div');box.className='scene on';if(mine.moving&&moves()){const v=mine.moving;box.append(v);alive.append(box);now={box};if(v.play)v.play().catch(()=>{})}document.documentElement.dataset.picture=k;return}
 // `old` is let go of once it is off the screen: each background would otherwise keep every one before it.
 let old=now;now=null;if(old){clearTimeout(old.wake);old.hand?.end()}
 if(!old){const i=await createImageBitmap(blob('print'+k,'image/webp'));if(mark!==turn)return;cover(c,i,W*d,H*d)}
 let plates=await Promise.all([0,1,2,3,4,5,6,7].filter(n=>PARTS['plate'+k+n]).map(n=>dotsOf('plate'+k+n)));if(mark!==turn){old?.box.remove();return}
 const box=document.createElement('div');box.className='scene';const n={box,on:{},at:0};
 const put=(name,x,y,w,h,z)=>{const e=document.createElement('canvas');e.style.cssText=`left:${x}px;top:${y}px;width:${w}px;height:${h}px;z-index:${z}`;box.append(e);n.on[name]=e;return e};
 const show=(e,p,whole)=>{if(whole&&(e.width!==p.w||e.height!==p.h)){e.width=p.w;e.height=p.h}e.getContext('2d').putImageData(new ImageData(new Uint8ClampedArray(p.b),p.w,p.h),p.x||0,p.y||0)};
 n.hand=await hand(o=>{if(now!==n)return;if(o.bad){console.log('The background stopped: '+o.bad);shown='bad';ends();return}
  if(o.ready){n.ready=true;put('back',0,0,W,o.hz,0);if(o.shore)show(put('shore',0,0,W,o.hz,1),o.shore,true);put('water',0,o.hz,W,H-o.hz,2);o.boxes.forEach((b,i)=>put(i,b[1],b[2],b[3],b[4],3+i));next();return}
  for(const[name,p]of o.parts)show(n.on[name],p,p.x===undefined);n.busy=false;n.ms=o.ms;n.slow=o.ms>TOO_LONG?(n.slow||0)+1:0;if(n.slow===5)setTimeout(()=>{n.slow=0;next()},60000);n.count=(n.count||0)+1;
  if(!box.classList.contains('on')){box.classList.add('on');document.documentElement.dataset.picture=k;const gone=old;old=null;setTimeout(()=>gone?.box.remove(),500)}
  if(moves()){const gone=performance.now()-n.began;n.wake=setTimeout(()=>{n.wake=0;next()},Math.max(80,gone*2)-gone)}else{n.wake=0;next()}});
 if(mark!==turn){n.hand.end();old?.box.remove();return}
 now=n;alive.append(box);n.hand.tell({open:true,code,list:raw('list'+k),plates,w:W,h:H,d},n.hand.alone?plates.map(p=>p.b):[]);plates=null};
document.addEventListener('visibilitychange',()=>{if(!document.hidden)next();const v=mine?.moving;if(v?.pause&&now&&m.scene()===OWN)document.hidden?v.pause():v.play().catch(()=>{})});
const take=(img,moving)=>{const t=document.createElement('canvas');t.width=SMALL_W;t.height=SMALL_H;const c=t.getContext('2d');c.fillStyle='#10303c';c.fillRect(0,0,SMALL_W,SMALL_H);cover(c,img,SMALL_W,SMALL_H);bytes().set(c.getImageData(0,0,SMALL_W,SMALL_H).data,m.own_room());m.own();mine={img,moving,tag:(mine?mine.tag:0)+1}};
// A person's own animation: the browser reads it, with no sound, and shows it. Nothing in it can run.
const store=async(way,v)=>{try{const db=await new Promise((ok,no)=>{const r=indexedDB.open('schooner',1);r.onupgradeneeded=()=>r.result.createObjectStore('own');r.onsuccess=()=>ok(r.result);r.onerror=no});return await new Promise((ok,no)=>{const s=db.transaction('own',way?'readwrite':'readonly').objectStore('own'),r=way?s.put(v,'moving'):s.get('moving');r.onsuccess=()=>ok(r.result);r.onerror=no})}catch{return null}};
const film=async f=>{const u=URL.createObjectURL(f);if(f.type==='image/gif'){const i=new Image;i.src=u;i.alt='';await i.decode();const b=await createImageBitmap(f);take(b,i);return}
 const v=document.createElement('video');v.muted=true;v.loop=true;v.playsInline=true;v.preload='auto';v.src=u;await new Promise((ok,no)=>{v.onloadeddata=ok;v.onerror=no;setTimeout(no,8000)});
 const t=document.createElement('canvas'),s=Math.min(1,2600/Math.max(v.videoWidth,v.videoHeight));t.width=Math.round(v.videoWidth*s);t.height=Math.round(v.videoHeight*s);if(!t.width||!t.height)throw 0;t.getContext('2d').drawImage(v,0,0,t.width,t.height);take(t,v)};
const films=f=>f.type.startsWith('video/')||f.type==='image/gif';
$('file').onchange=async e=>{const f=e.target.files[0];e.target.value='';if(!f)return;try{if(films(f)){if(f.size>8e7){shout('Please choose an animation under 80 MB');return}await film(f);store(true,f);keep.put('own','');keep.put('picture',OWN);see();return}
  const i=await createImageBitmap(f,{imageOrientation:'from-image'}),s=Math.min(1,2600/Math.max(i.width,i.height)),t=document.createElement('canvas');t.width=Math.max(1,Math.round(i.width*s));t.height=Math.max(1,Math.round(i.height*s));t.getContext('2d').drawImage(i,0,0,t.width,t.height);take(t);
  const r=Math.min(1,1800/Math.max(t.width,t.height)),q=document.createElement('canvas');q.width=Math.round(t.width*r)||1;q.height=Math.round(t.height*r)||1;q.getContext('2d').drawImage(t,0,0,q.width,q.height);keep.put('own',q.toDataURL('image/jpeg',.84));keep.put('picture',OWN);see()}catch{$('hear').textContent='That file could not be read as a picture or an animation.';shout('That file could not be read as a picture or an animation')}};
const shout=s=>{const p=document.createElement('p');p.textContent=s;p.style.cssText='position:fixed;left:50%;bottom:130px;transform:translateX(-50%);background:#081820;color:#f2c878;padding:12px 18px;border-radius:9px;font:600 15px system-ui;z-index:99';document.body.append(p);setTimeout(()=>p.remove(),4000)};

// ---- the layers
const live=new Map(),hovers=matchMedia('(hover:hover)');let dragging=null,back=null,wasMoving=m.moving(),wasCards=m.cards();
const tell=(where,el)=>{const b=pen.encode(el.value);if(b.length>4000)return;bytes().set(b,m.words());const on=document.activeElement===el;m.type(where,b.length,on?[...el.value.slice(0,el.selectionStart)].length:-1)};
const field=(L,n,label)=>{const el=document.createElement(n===2?'textarea':'input');el.setAttribute('aria-label',label);el.spellcheck=false;el.autocomplete='off';el.maxLength=n===1?60:n===3?500:n===5?120:n===WEBBOX||n===OTHERBOX?2000:1200;if(n!==2)el.type='text';el.box=n;if(n>2)el.addEventListener('keydown',e=>{if(e.isComposing)return;if(e.key==='Enter'){e.preventDefault();n===WEBBOX||n===OTHERBOX?(el.blur(),did(WEBGO,n===OTHERBOX?1000:0)):n===3?did(SPEAK,0):n===LINE?did(FIRST,0):did(TRY,0)}else if(n===LINE&&e.key==='Backspace'&&!el.value){e.preventDefault();did(LOWER,0)}});
 for(const e of['input','focus','blur','keyup','pointerup','select'])el.addEventListener(e,()=>{if(e==='input')tell(n,el);requestAnimationFrame(()=>{if(el.isConnected){tell(n,el);see()}})});return el};
const did=(act,n)=>{if(act===PICTURE&&n===OWN&&(!mine||m.chosen()===OWN)){$('file').click();return}if(act===WEBFILE){$('page').click();return}
 m.press(act,n);if(act===PICTURE)keep.put('picture',n);if(act===TRY)keep.put('picture',m.chosen());if(act===MOVING)keep.put('moving',n);see();wait();
 if(act===FOUND&&n===0){const f=live.get(FILES)?.els.get('26:1:0');f?.focus()}};
// What a press shows first is there at once, and the rest follows in strips, between which the next press is looked for.
// `L.y` is the line to draw next and `L.left` how many are still to do.
const STRIP=96,AT_ONCE=30,waits=new Set(),kept=new Map();let more=0,quiet=0,pace=0,entering=false;
const order=L=>L.id===SHEET?0:L.id<10?1:2;
const strip=L=>{const t=performance.now(),y=L.y>=L.h?0:L.y,to=Math.min(L.h,y+STRIP,y+L.left);paint(L,y,to);if(L.fresh){L.fresh=false;m.drawn(L.id)}L.left-=to-y;L.y=to;if(L.left<=0)waits.delete(L);pace=Math.max(pace*.9,performance.now()-t)};
const work=long=>{const t=performance.now();while(waits.size&&performance.now()-t<long){strip([...waits].sort((a,b)=>order(a)-order(b)||b.z-a.z)[0])}
 if(waits.size&&!more){more=1;requestAnimationFrame(()=>setTimeout(()=>{more=0;work(40);if(!waits.size)after()}))}};
const again=(L,h)=>{if(L.left>0&&h===L.h){L.left=h}else{L.y=0;L.left=h}L.fresh=true;waits.add(L)};
const paint=(L,y0,y1)=>{const w=L.w*DOTS,h=L.h*DOTS;if(L.see.width!==w||L.see.height!==h){L.see.width=w;L.see.height=h}
 const o=m.draw(L.id,y0,y1),v=ints(),b=o>>2,p=v[b];
 L.see.getContext('2d').putImageData(new ImageData(new Uint8ClampedArray(m.memory.buffer,p,w*h*4),w,h),0,0,0,y0*DOTS,w,(y1-y0)*DOTS);if(!L.fresh)return;
 const old=L.els,now=new Map(),many={};let q=b+2,after=L.see;
 for(let i=0;i<v[b+1];i++,q+=9){const[x,y,sw,sh,act,n,on,at,len]=v.subarray(q,q+9),k0=act+':'+n,k=k0+':'+(many[k0]=(many[k0]??-1)+1),label=text.decode(bytes().subarray(at,at+len));let el=old.get(k);
  if(!el){el=act===FOUND&&n>0?field(L,n,label):Object.assign(document.createElement('button'),{type:'button'});if(el.tagName==='BUTTON'){el.addEventListener('click',()=>{if(!L.slid)did(act,n)});
   // A right press, or a long one, brings the menu up with that thing or program already on the line.
   if(act===7||act===1)el.addEventListener('contextmenu',e=>{e.preventDefault();if(act===7)did(MENU_FOR,n);else{if(m.sheet()!==9)did(MENU,0);did(HANG,1000+n)}})}}
  if(act===CARD||act===PUT_BY)el.dataset.card=n;if(act===CARDS)el.dataset.card=4;if(act===PUT_BY||act===CARDS)el.className='away';
  el.style.cssText=`left:${x}px;top:${y}px;width:${sw}px;height:${sh}px`;el.setAttribute('aria-label',label);if(el.tagName==='BUTTON'){if(on)el.setAttribute('aria-pressed','true');else el.removeAttribute('aria-pressed')}
  if(after.nextSibling!==el)after.after(el);after=el;now.set(k,el)}
 for(const[k,el]of old)if(!now.has(k))el.remove();L.els=now};
const make=id=>{const box=document.createElement('div');box.className='layer'+(id<10?' win':id===SHEET?' sheet':'');const L={id,box,see:document.createElement('canvas'),els:new Map(),left:0};L.see.setAttribute('aria-hidden','true');box.append(L.see);if(id<10||id===SHEET)box.setAttribute('role',id===SHEET?'dialog':'group');hands(L);return L};
// While nothing else happens, the windows nobody has opened yet are drawn, so that each is there when it is asked for.
// So are the letters of the menu and of the pictures' sheet.
const sheets=[9,1];let line=0;
const ahead=()=>{if(waits.size||performance.now()<quiet||document.hidden){setTimeout(ahead,300);return}
 for(let id=0;id<PROGRAMS;id++){if(live.has(id))continue;let L=kept.get(id);if(!L){const a=m.shape(id);L=make(id);L.w=Math.floor(a/10000);L.h=a%10000;L.y=0;L.left=L.h;L.fresh=true;kept.set(id,L)}
  if(L.left>0){strip(L);setTimeout(ahead,40);return}}
 if(sheets.length){m.ahead(sheets[0],line,line+STRIP);line+=STRIP;if(line>H){line=0;sheets.shift()}setTimeout(ahead,40)}};
const see=()=>{let opened=false;const o=m.layers(),v=ints().slice(o>>2,(o>>2)+113),n=v[0],seen=new Set(),sheet=m.sheet()>0;
 for(let i=0;i<n;i++){const[id,x,y,w,h,changed,band]=v.subarray(1+i*7,8+i*7);seen.add(id);let L=live.get(id),made=!L;
  // A window that was closed is as it was, unless it is marked as changed.
  if(made&&kept.has(id)){L=kept.get(id);kept.delete(id);live.set(id,L);stage.append(L.box);if(L.left>0)waits.add(L)}
  if(!L){L=make(id);live.set(id,L);stage.append(L.box)}
  const same=L.w===w&&L.h===h;if(changed||!same){if(band&&same&&!(L.left>0)){L.y=0;L.left=40;L.fresh=true;waits.add(L)}else{if(!same)L.left=0;again(L,h)}}
  L.px=x;L.py=y;L.z=i;L.w=w;L.h=h;L.box.style.cssText=`left:${x}px;top:${y}px;width:${w}px;height:${h}px;z-index:${id===RAIL?60:id===SHEET?50:10+i}`;L.box.inert=sheet&&id!==SHEET&&id!==RAIL;
  if(made&&id===SHEET)opened=true}
 for(const L of waits)if(!seen.has(L.id))waits.delete(L);
 web(WEB);web(OTHER);   // the page itself first: it is what moves
 if(waits.size)quiet=performance.now()+250;
 // On a slow machine what has never been drawn is shown empty first: its box is as plain as its frame.
 work(pace>10&&[...waits].some(L=>!L.els.size)?0:AT_ONCE);
 if(opened){back=document.activeElement;entering=m.sheet()!==9}
 after(seen,sheet)};
// What goes with the layers once what can be pressed on them is known.
const after=(seen=null,sheet=m.sheet()>0)=>{
 if(entering&&live.get(SHEET)?.els.size){entering=false;[...live.get(SHEET).els.values()].at(-1).focus({preventScroll:true})}
 // Capstan has the words; a box only holds them while they are typed.
 for(const L of live.values())for(const el of L.els.values())if(el.box){const k=m.holds(el.box),a=m.words(),t=text.decode(bytes().slice(a,a+k));if(el.value!==t)el.value=t}
 if(seen)for(const[id,L]of live)if(!seen.has(id)){L.box.remove();live.delete(id);if(id<10)kept.set(id,L);if(id===SHEET&&back?.isConnected)back.focus({preventScroll:true})}
 // In the menu the keyboard goes to the box, and once the sentence is whole, to the button that does it.
 if(m.sheet()===9){const L=live.get(SHEET),at=document.activeElement;if(L&&!L.box.contains(at)){const box=L.els.get('26:7:0'),go=L.els.get(DO+':0:0');(go||(hovers.matches?box:null)||L.els.values().next().value)?.focus({preventScroll:true})}}
 if(m.cards()!==wasCards){wasCards=m.cards();keep.put('cards',wasCards)}
 if(m.moving()!==wasMoving){wasMoving=m.moving();keep.put('moving',wasMoving)}
 $('dim').hidden=!sheet;$('dim').style.zIndex=45;const rail=live.get(RAIL);const mic=rail?.els.get('5:0:0');const t=mic?mic.getAttribute('aria-label').split('.')[0]:'';if($('hear').textContent!==t)$('hear').textContent=t;paper()};
const hands=L=>{const box=L.box;
 box.addEventListener('pointerdown',e=>{L.slid=false;if(e.button)return;const r=box.getBoundingClientRect(),x=(e.clientX-r.left)/scale,y=(e.clientY-r.top)/scale;if(L.id<10){m.press(25,L.id);see();const btn=e.target.tagName==='BUTTON';
   if(y<40&&!btn&&W>=700){dragging={L,dx:e.clientX/scale-L.px,dy:e.clientY/scale-L.py};box.setPointerCapture(e.pointerId)}
   else if(e.pointerType!=='mouse'&&(L.id<=ALDIS||L.id===WEB||L.id===OTHER)&&y>=40)dragging={L,roll:true,x,at:e.clientY,from:e.clientY}}else if(e.pointerType!=='mouse'&&L.id===SHEET&&m.sheet()===9)dragging={L,roll:true,x,at:e.clientY,from:e.clientY}});
 box.addEventListener('pointermove',e=>{const d=dragging;if(!d||d.L!==L)return;if(d.roll){if(Math.abs(e.clientY-d.from)>8)L.slid=true;if(L.slid){m.roll(L.id,Math.round(d.x),Math.round((d.at-e.clientY)/scale));d.at=e.clientY;soon()}}else{m.move(L.id,Math.round(e.clientX/scale-d.dx),Math.round(e.clientY/scale-d.dy));soon()}});
 for(const n of['pointerup','pointercancel'])box.addEventListener(n,()=>{dragging=null});
 if(L.id<=ALDIS||L.id===WEB||L.id===OTHER||L.id===SHEET)box.addEventListener('wheel',e=>{e.preventDefault();const r=box.getBoundingClientRect();m.roll(L.id,Math.round((e.clientX-r.left)/scale),Math.round(e.deltaMode?e.deltaY*20:e.deltaY));soon()},{passive:false})};
// ---- the web
// Stands in for a network: a page or a style sheet comes from the few kept here, or from a file the person picked.
// Each tab's page is read, laid out and drawn by a copy of the module made for it alone, thrown away with the page.
const kinds={[WEB]:new Map(),[OTHER]:new Map()},files=new Map(),put=(x,b)=>new Uint8Array(x.memory.buffer).set(b,x.site_room(b.length)),write=(x,s)=>{const b=pen.encode(s).slice(0,4000);new Uint8Array(x.memory.buffer).set(b,x.words());return b.length},hear=(x,n)=>{const a=x.words();return text.decode(new Uint8Array(x.memory.buffer).slice(a,a+n))};
const page=a=>{const k=PAGES[a.split('?')[0]];return k===undefined?null:Array.isArray(k)?Uint8Array.from(atob(k[0]),c=>c.charCodeAt(0)):pen.encode(k)};
const report=(at,seq,sees,x,r)=>{let n=0;if(x){const t=hear(x,r[9]);n=write(m,t)}const a=m.web(at)>>2;const v=ints();for(let i=0;i<8;i++)v[a+i]=r?r[i]:0;if(x)write(m,hear(x,r[9]));m.web_report(at,seq,sees,r?r[8]:0,n)};
const load=async(at,v,key,address)=>{const sites=kinds[at],s={key,x:null,links:[]};sites.get(v[1])?.links.forEach(e=>e.remove());sites.set(v[1],s);const seq=v[2],b=v[8]?files.get(address):page(address);
 if(!b){report(at,seq,3);see();return}
 try{const x=await fresh();for(let k=0;k<6;k++){put(x,raw('page'+k));x.site_face()}put(x,b);if(!x.site_open(v[8]?0:write(x,address)))throw Error('fonts');
  for(let k=0,n;(n=x.site_wants(k))>0;k++){const c=page(hear(x,n));if(c){put(x,c);x.site_sheet(k)}}
  for(let k=0,n;(n=x.site_picture_wants(k))>0;k++){const c=page(hear(x,n));if(c){put(x,c);x.site_picture(k)}}
  const p=x.site_lay(v[6],v[7]);if(sites.get(v[1])!==s)return;s.x=x;report(at,seq,1,x,new Int32Array(x.memory.buffer,p,10).slice())}
 catch(e){console.warn('site stopped',e);if(sites.get(v[1])!==s)return;report(at,seq,4)}see()};
const web=at=>{const L=live.get(at),sites=kinds[at],o=m.web(at)>>2,v=ints().slice(o,o+20),address=hear(m,v[18]),tabs=new Set(v.subarray(10,10+v[9]));for(const[t,s]of sites)if(!tabs.has(t)){s.links.forEach(e=>e.remove());sites.delete(t)}
 for(const[t,s]of sites)if(t!==v[1]||v[0]!==1){s.links.forEach(e=>e.remove());s.links=[]}
 if(L?.shot&&v[0]!==1){L.shot.style.display='none';L.of=null}if(!L||v[0]!==1)return;if(v[6]<1||v[7]<1){soon();return}   // opened, and not drawn yet: it has no size
 const key=[v[2],v[6],v[7]].join(),s=sites.get(v[1]);if(!s||s.key!==key){if(L.shot&&s?.key.split(',')[0]!==''+v[2]){L.shot.style.display='none';L.of=null}load(at,v,key,address);return}if(!s.x){if(L.shot&&L.of&&![...sites.values()].some(q=>q.x===L.of))L.shot.style.display='none';return}
 const pn=m.web_part(at);if(pn&&!s.sought){s.sought=true;const y=s.x.site_part(write(s.x,hear(m,pn)));m.web_found(at,y);s.sought=false;soon();return}
 // It lies on the window in a canvas of its own, so that neither is drawn for the other's sake.
 if(L.of===s.x&&L.at===v[3])return;
 const bar=L.see.width===L.w*DOTS?m.web_bar(at):0;if(bar)L.see.getContext('2d').putImageData(new ImageData(new Uint8ClampedArray(m.memory.buffer,bar,L.w*DOTS*L.h*DOTS*4),L.w*DOTS,L.h*DOTS),0,0,v[6]*DOTS,v[5]*DOTS,(L.w-v[6])*DOTS,v[7]*DOTS);
 let p;try{p=s.x.site_draw(v[3])>>2}catch(e){console.warn('site stopped',e);report(at,v[2],4);soon();return}
 L.of=s.x;L.at=v[3];
 const i=new Int32Array(s.x.memory.buffer),w=v[6]*DOTS,h=v[7]*DOTS;if(!L.shot){L.shot=document.createElement('canvas');L.shot.setAttribute('aria-hidden','true');L.box.append(L.shot)}
 const t=L.shot;if(t.width!==w||t.height!==h){t.width=w;t.height=h}
 // Over the place the system left for it, and never past it: the lower corner stays round.
 t.style.cssText=`display:block;position:absolute;left:${v[4]}px;top:${v[5]}px;width:${v[6]}px;height:${v[7]}px;border-bottom-right-radius:${W<700?0:11}px`;
 t.getContext('2d').putImageData(new ImageData(new Uint8ClampedArray(s.x.memory.buffer,i[p],w*h*4),w,h),0,0);
 const focus=s.links.findIndex(e=>e===document.activeElement)>=0?document.activeElement.link:-1;s.links.forEach(e=>e.remove());s.links=[];
 for(let k=0;k<i[p+1];k++){const[n,x,y,lw,lh]=i.subarray(p+2+k*5,p+7+k*5),top=Math.max(0,y),foot=Math.min(v[7],y+lh),right=Math.min(v[6],x+lw),left=Math.max(0,x);if(foot-top<4||right-left<2)continue;
  const e=Object.assign(document.createElement('button'),{type:'button',link:n});e.className='link';e.style.cssText=`left:${v[4]+left}px;top:${v[5]+top}px;width:${right-left}px;height:${foot-top}px`;e.setAttribute('role','link');e.setAttribute('aria-label',hear(s.x,s.x.site_label(n)));
  e.onclick=()=>{if(L.slid)return;m.web_follow(at,write(m,hear(s.x,s.x.site_link(n))));see()};L.box.append(e);s.links.push(e);if(n===focus)e.focus({preventScroll:true})}};
$('page').onchange=async e=>{const f=e.target.files[0];e.target.value='';if(!f)return;if(f.size>8e6){shout('Please choose a page under 8 MB');return}files.set(f.name.slice(0,100),new Uint8Array(await f.arrayBuffer()));m.web_file(write(m,f.name.slice(0,100)));see()};
addEventListener('keydown',e=>{if(e.target.box||m.sheet()>0||!e.target.closest)return;const at=[WEB,OTHER].find(i=>live.get(i)?.box===e.target.closest('.layer'));if(!at)return;const h=live.get(at).h-200,by={ArrowDown:60,ArrowUp:-60,PageDown:h,PageUp:-h,Home:-1e6,End:1e6}[e.key];if(by){e.preventDefault();m.roll(at,0,by);soon()}});
let waiting=0;const wait=()=>{if(!waiting)waiting=setInterval(()=>{const more=m.later();see();if(!more){clearInterval(waiting);waiting=0}},110)};
let due=false;
// A card on the home screen shows its x while the mouse or the keyboard is on it; where nothing points, always.
// An x stays a little after the pointer has left, so that it can be reached and pressed.
let leaving=0;const over=n=>{if(n<0){leaving||=setTimeout(()=>{leaving=0;m.press(OVER,-1);soon()},1200);return}clearTimeout(leaving);leaving=0;m.press(OVER,n);soon()},card=e=>{const el=e.target?.closest?.('button[data-card]');return el?+el.dataset.card:-1};
stage.addEventListener('pointerover',e=>{if(e.pointerType==='mouse'&&hovers.matches)over(card(e))});stage.addEventListener('pointerleave',()=>{if(hovers.matches)over(-1)});
stage.addEventListener('focusin',e=>{if(hovers.matches&&e.target.matches(':focus-visible'))over(card(e))});
const pointing=()=>over(hovers.matches?-1:3);hovers.addEventListener('change',pointing);
const soon=()=>{if(!due){due=true;requestAnimationFrame(()=>{due=false;see()})}};
// Escape closes what the system has raised; with nothing raised it opens the menu. Arrows go to the nearest thing that way.
addEventListener('keydown',e=>{if(e.isComposing)return;if(e.key==='Escape'){e.preventDefault();m.sheet()>0?did(17,0):did(MENU,0);return}
 const L=m.sheet()>0&&live.get(SHEET),at=document.activeElement,way={ArrowRight:[1,0],ArrowLeft:[-1,0],ArrowDown:[0,1],ArrowUp:[0,-1]}[e.key];if(!L||!way||!L.box.contains(at)||(at.box&&(way[0]||at.box!==LINE)))return;
 if(at.box){[...L.els].find(([k])=>/^6[234]:/.test(k))?.[1].focus({preventScroll:true});e.preventDefault();return}
 const mid=x=>{const r=x.getBoundingClientRect();return[r.x+r.width/2,r.y+r.height/2]},a=mid(at);let best=null,least=1/0;for(const x of L.els.values()){if(x===at)continue;const b=mid(x),dx=b[0]-a[0],dy=b[1]-a[1],on=dx*way[0]+dy*way[1],off=Math.abs(dx*way[1]+dy*way[0]);if(on<4||(way[0]&&off>20))continue;const far=on+off*.4;if(far<least){least=far;best=x}}
 if(best){e.preventDefault();best.focus({preventScroll:true})}});
let settle=0;addEventListener('resize',()=>{clearTimeout(settle);settle=setTimeout(()=>{measure();m.size(W,H);see()},120)});
let last=new Date().getMinutes();setInterval(()=>{const n=new Date().getMinutes();if(n!==last){last=n;clock();see()}},1000);
// The picture chosen last time, on this computer only.
const was=keep.get('picture'),own=keep.get('own'),still=keep.get('moving');const set=(a,n)=>{m.press(19,0);m.press(a,n);m.press(17,0)};
const small=i=>{const t=document.createElement('canvas');t.width=SMALL_W;t.height=SMALL_H;const c=t.getContext('2d');c.drawImage(i,0,0,SMALL_W,SMALL_H);bytes().set(c.getImageData(0,0,SMALL_W,SMALL_H).data,m.own_room())};
for(const[k,n]of[0,1,2,3,6].entries()){small(await createImageBitmap(blob('print'+n,'image/webp')));m.print_in(k)}
for(let k=0;k<3;k++){small(await createImageBitmap(blob('photo'+k,'image/webp')));m.photo_in()}
if(keep.get('cards')==='0')m.press(CARDS,0);
if(still==='0'||(still===null&&calmly.matches))set(MOVING,0);
if(own)try{const i=new Image;i.src=own;await i.decode();take(i);set(PICTURE,was===null?0:+was)}catch{}
else if(was!==null&&+was!==OWN)set(PICTURE,+was);
else if(was==OWN){const f=await store(false);if(f)try{await film(f);set(PICTURE,OWN)}catch{set(PICTURE,0)}}
pointing();see();$('wait').hidden=true;setTimeout(ahead,1500);window.pilot={m,see,live,did,waits,kept,scene:()=>now};
})().catch(e=>{const w=document.getElementById('wait');w.hidden=false;w.textContent='The pilot stopped: '+e.message});
