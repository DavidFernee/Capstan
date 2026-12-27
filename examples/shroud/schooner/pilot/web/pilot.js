// Shows the pilot on a page. Every screen, and every rule about who may open what, is Capstan's: this
// stacks the layers it draws, as a display would, and tells it what was pressed and typed.
(async()=>{const $=i=>document.getElementById(i),raw=n=>Uint8Array.from(atob(PARTS[n]),c=>c.charCodeAt(0));
const DOTS=2,FOUND=26,PICTURE=18,OWN=5,FILES=0,ALDIS=1,GAMES=5,SPEAK=32,SHEET=15,RAIL=14;
const keep={get:k=>{try{return localStorage.getItem('schooner-'+k)}catch{return null}},put:(k,v)=>{try{localStorage.setItem('schooner-'+k,v)}catch{}}};
const code=await WebAssembly.compile(raw('wasm'));
const fresh=async()=>{const i=await WebAssembly.instantiate(code,{});if(i.exports._initialize)i.exports._initialize();i.exports.begin();return i.exports};
const m=await fresh(),bytes=()=>new Uint8Array(m.memory.buffer),ints=()=>new Int32Array(m.memory.buffer),text=new TextDecoder(),pen=new TextEncoder();
['sans','bold','prose','faces'].forEach((n,k)=>{const b=raw(n);const at=m.room(k,b.length);bytes().set(b,at)});
for(const[n,f]of[['Pilot','sans'],['PilotLetter','prose']])try{document.fonts.add(await new FontFace(n,raw(f)).load())}catch{}
const stage=$('stage'),picture=$('picture');let W=0,H=0,scale=1;
const measure=()=>{const w=innerWidth,h=innerHeight;scale=Math.max(w/1800,h/1200,1);if(h/scale<420)scale=h/420;if(w/scale<320)scale=w/320;W=Math.round(w/scale);H=Math.round(h/scale);
 stage.style.cssText=`width:${W}px;height:${H}px;transform:scale(${scale})`;stage.className=W<700?'narrow':''};
measure();await new Promise(r=>setTimeout(r,30));
if(!m.open(W,H))throw Error('the fonts would not load');
const clock=()=>{const d=new Date();m.time(d.getHours()*60+d.getMinutes(),d.getDay(),d.getDate(),d.getMonth())};clock();

// ---- the picture behind everything
let shown='',turn=0,mine=null;
const WORK=`onmessage=async e=>{try{const{code,k,w,h,u}=e.data,x=(await WebAssembly.instantiate(code,{})).exports;if(x._initialize)x._initialize();x.begin();const p=x.harbour(k,w,h,u),b=new Uint8ClampedArray(x.memory.buffer).slice(p,p+w*h*4);postMessage(b,[b.buffer])}catch(e){postMessage(null)}}`;
const work=(k,w,h,u)=>new Promise(done=>{let over=false;const here=async()=>{if(over)return;over=true;const x=await fresh(),p=x.harbour(k,w,h,u);done(new Uint8ClampedArray(x.memory.buffer).slice(p,p+w*h*4))};
 try{const l=URL.createObjectURL(new Blob([WORK],{type:'text/javascript'})),t=new Worker(l);t.onmessage=e=>{t.terminate();URL.revokeObjectURL(l);if(e.data&&!over){over=true;done(e.data)}else here()};t.onerror=e=>{e.preventDefault();t.terminate();here()};t.postMessage({code,k,w,h,u})}catch{here()}});
const cover=(c,img,w,h)=>{const s=Math.max(w/img.width,h/img.height),a=w/s,b=h/s;c.imageSmoothingQuality='high';c.drawImage(img,(img.width-a)/2,(img.height-b)/2,a,b,0,0,w,h)};
const paper=async()=>{const k=m.scene(),d=Math.min(2,Math.max(1,Math.ceil(devicePixelRatio*scale-.01))),w=W*d,h=H*d,key=[k,w,h,k===OWN?mine&&mine.tag:0].join();if(key===shown)return;shown=key;const now=++turn,c=picture.getContext('2d');
 if(k===OWN){picture.width=w;picture.height=h;cover(c,mine.img,w,h);return}
 const t=document.createElement('canvas');t.width=800;t.height=500;const p=m.print(k);t.getContext('2d').putImageData(new ImageData(new Uint8ClampedArray(m.memory.buffer.slice(p,p+1600000)),800,500),0,0);
 picture.width=w;picture.height=h;cover(c,t,w,h);
 const b=await work(k,w,h,256*d);if(now===turn){c.putImageData(new ImageData(b,w,h),0,0);document.documentElement.dataset.picture=k}};
const take=img=>{const t=document.createElement('canvas');t.width=800;t.height=500;const c=t.getContext('2d');c.fillStyle='#10303c';c.fillRect(0,0,800,500);cover(c,img,800,500);bytes().set(c.getImageData(0,0,800,500).data,m.own_room());m.own();mine={img,tag:(mine?mine.tag:0)+1}};
$('file').onchange=async e=>{const f=e.target.files[0];e.target.value='';if(!f)return;try{const i=await createImageBitmap(f,{imageOrientation:'from-image'}),s=Math.min(1,2600/Math.max(i.width,i.height)),t=document.createElement('canvas');t.width=Math.max(1,Math.round(i.width*s));t.height=Math.max(1,Math.round(i.height*s));t.getContext('2d').drawImage(i,0,0,t.width,t.height);take(t);
  const r=Math.min(1,1800/Math.max(t.width,t.height)),q=document.createElement('canvas');q.width=Math.round(t.width*r)||1;q.height=Math.round(t.height*r)||1;q.getContext('2d').drawImage(t,0,0,q.width,q.height);keep.put('own',q.toDataURL('image/jpeg',.84));keep.put('picture',OWN);see()}catch{$('hear').textContent='That file could not be read as a picture.';shout('That file could not be read as a picture')}};
const shout=s=>{const p=document.createElement('p');p.textContent=s;p.style.cssText='position:fixed;left:50%;bottom:130px;transform:translateX(-50%);background:#081820;color:#f2c878;padding:12px 18px;border-radius:9px;font:600 15px system-ui;z-index:99';document.body.append(p);setTimeout(()=>p.remove(),4000)};

// ---- the layers
const live=new Map();let dragging=null,back=null;
const tell=(where,el)=>{const b=pen.encode(el.value);if(b.length>4000)return;bytes().set(b,m.words());const on=document.activeElement===el;m.type(where,b.length,on?[...el.value.slice(0,el.selectionStart)].length:-1)};
const field=(L,n,label)=>{const el=document.createElement(n===2?'textarea':'input');el.setAttribute('aria-label',label);el.spellcheck=false;el.autocomplete='off';el.maxLength=n===1?60:n===3?500:1200;if(n!==2)el.type='text';el.box=n;if(n===3)el.addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.isComposing){e.preventDefault();did(SPEAK,0)}});
 for(const e of['input','focus','blur','keyup','pointerup','select'])el.addEventListener(e,()=>{if(e==='input')tell(n,el);requestAnimationFrame(()=>{if(el.isConnected){tell(n,el);see()}})});return el};
const did=(act,n)=>{if(act===PICTURE&&n===OWN&&(!mine||m.chosen()===OWN)){$('file').click();return}
 m.press(act,n);if(act===PICTURE)keep.put('picture',n);see();wait();visit(m.wanted());
 if(act===FOUND&&n===0){const f=live.get(FILES)?.els.get('26:1:0');f?.focus()}};
// A game's own page opens beside this one. The addresses are put in when the page is built.
const visit=n=>{if(n<0)return;const to=PARTS.pages[n];if(!to){shout('Its page isn\u2019t linked from this copy');return}const a=document.createElement('a');a.href=to;a.target='_blank';a.rel='noopener noreferrer';a.hidden=true;document.body.append(a);a.click();a.remove()};
const paint=L=>{const o=m.draw(L.id),v=ints(),b=o>>2,p=v[b],w=L.w*DOTS,h=L.h*DOTS;if(L.see.width!==w||L.see.height!==h){L.see.width=w;L.see.height=h}
 L.see.getContext('2d').putImageData(new ImageData(new Uint8ClampedArray(m.memory.buffer,p,w*h*4).slice(),w,h),0,0);
 const old=L.els,now=new Map(),many={};let q=b+2,after=L.see;
 for(let i=0;i<v[b+1];i++,q+=9){const[x,y,sw,sh,act,n,on,at,len]=v.subarray(q,q+9),k0=act+':'+n,k=k0+':'+(many[k0]=(many[k0]??-1)+1),label=text.decode(bytes().subarray(at,at+len));let el=old.get(k);
  if(!el){el=act===FOUND&&n>0?field(L,n,label):Object.assign(document.createElement('button'),{type:'button'});if(el.tagName==='BUTTON')el.addEventListener('click',()=>{if(!L.slid)did(act,n)})}
  el.style.cssText=`left:${x}px;top:${y}px;width:${sw}px;height:${sh}px`;el.setAttribute('aria-label',label);if(el.tagName==='BUTTON'){if(on)el.setAttribute('aria-pressed','true');else el.removeAttribute('aria-pressed')}
  if(after.nextSibling!==el)after.after(el);after=el;now.set(k,el)}
 for(const[k,el]of old)if(!now.has(k))el.remove();L.els=now};
const see=()=>{let guard=0;const o=m.layers(),v=ints().slice(o>>2,(o>>2)+97),n=v[0],seen=new Set(),sheet=m.sheet()>0;
 for(let i=0;i<n;i++){const[id,x,y,w,h,changed]=v.subarray(1+i*6,7+i*6);seen.add(id);let L=live.get(id),made=!L;
  if(made){const box=document.createElement('div');box.className='layer'+(id<10?' win':id===SHEET?' sheet':'');L={id,box,see:document.createElement('canvas'),els:new Map()};L.see.setAttribute('aria-hidden','true');box.append(L.see);if(id<10||id===SHEET)box.setAttribute('role',id===SHEET?'dialog':'group');live.set(id,L);stage.append(box);hands(L)}
  L.x=x;L.y=y;L.w=w;L.h=h;L.box.style.cssText=`left:${x}px;top:${y}px;width:${w}px;height:${h}px;z-index:${id===RAIL?60:id===SHEET?50:10+i}`;L.box.inert=sheet&&id!==SHEET&&id!==RAIL;
  if(made||changed)paint(L);
  if(made&&id===SHEET){back=document.activeElement;[...L.els.values()].at(-1)?.focus({preventScroll:true})}}
 m.settled();
 // Capstan has the words; a box only holds them while they are typed.
 for(const L of live.values())for(const el of L.els.values())if(el.box){const k=m.holds(el.box),a=m.words(),t=text.decode(bytes().slice(a,a+k));if(el.value!==t)el.value=t}
 for(const[id,L]of live)if(!seen.has(id)){L.box.remove();live.delete(id);if(id===SHEET&&back?.isConnected)back.focus({preventScroll:true})}
 $('dim').hidden=!sheet;$('dim').style.zIndex=45;const rail=live.get(RAIL);const mic=rail?.els.get('5:0:0');const t=mic?mic.getAttribute('aria-label').split('.')[0]:'';if($('hear').textContent!==t)$('hear').textContent=t;paper()};
const rolls=id=>id<=ALDIS||id===GAMES;
const hands=L=>{const box=L.box;
 box.addEventListener('pointerdown',e=>{L.slid=false;if(e.button)return;const r=box.getBoundingClientRect(),x=(e.clientX-r.left)/scale,y=(e.clientY-r.top)/scale;if(L.id<10){m.press(25,L.id);see();const btn=e.target.tagName==='BUTTON';
   if(y<40&&!btn&&W>=700){dragging={L,dx:e.clientX/scale-L.x,dy:e.clientY/scale-L.y};box.setPointerCapture(e.pointerId)}
   else if(e.pointerType!=='mouse'&&rolls(L.id)&&y>=40)dragging={L,roll:true,x,at:e.clientY,from:e.clientY}}});
 box.addEventListener('pointermove',e=>{const d=dragging;if(!d||d.L!==L)return;if(d.roll){if(Math.abs(e.clientY-d.from)>8)L.slid=true;if(L.slid){m.roll(L.id,Math.round(d.x),Math.round((d.at-e.clientY)/scale));d.at=e.clientY;soon()}}else{m.move(L.id,Math.round(e.clientX/scale-d.dx),Math.round(e.clientY/scale-d.dy));soon()}});
 for(const n of['pointerup','pointercancel'])box.addEventListener(n,()=>{dragging=null});
 if(rolls(L.id))box.addEventListener('wheel',e=>{e.preventDefault();const r=box.getBoundingClientRect();m.roll(L.id,Math.round((e.clientX-r.left)/scale),Math.round(e.deltaMode?e.deltaY*20:e.deltaY));soon()},{passive:false})};
let waiting=0;const wait=()=>{if(!waiting)waiting=setInterval(()=>{const more=m.later();see();if(!more){clearInterval(waiting);waiting=0}},110)};
let due=false;const soon=()=>{if(!due){due=true;requestAnimationFrame(()=>{due=false;see()})}};
addEventListener('keydown',e=>{if(e.key==='Escape'&&m.sheet()>0){e.preventDefault();did(17,0)}});
let settle=0;addEventListener('resize',()=>{clearTimeout(settle);settle=setTimeout(()=>{measure();m.size(W,H);see()},120)});
let last=new Date().getMinutes();setInterval(()=>{const n=new Date().getMinutes();if(n!==last){last=n;clock();see()}},1000);
// The picture chosen last time, on this computer only.
const was=keep.get('picture'),own=keep.get('own');if(own)try{const i=new Image;i.src=own;await i.decode();take(i);m.press(19,0);m.press(PICTURE,was===null?0:+was);m.press(17,0)}catch{}
else if(was!==null&&+was<OWN){m.press(19,0);m.press(PICTURE,+was);m.press(17,0)}
see();
try{const i=await createImageBitmap(new Blob([raw('covers')],{type:'image/webp'})),t=document.createElement('canvas');t.width=i.width;t.height=i.height;const c=t.getContext('2d');c.drawImage(i,0,0);bytes().set(c.getImageData(0,0,i.width,i.height).data,m.own_room());m.covers();see()}catch{}
$('wait').hidden=true;window.pilot={m,see,live,did};
})().catch(e=>{const w=document.getElementById('wait');w.hidden=false;w.textContent='The pilot stopped: '+e.message});
