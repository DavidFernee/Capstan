// Shows the television on a page and passes it the remote's buttons. What each button does, and every
// screen, is Capstan's: this only copies the finished picture to a canvas.
(async()=>{const $=i=>document.getElementById(i),raw=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0));
const UP=1,DOWN=2,LEFT=3,RIGHT=4,OK=5,BACK=6,BOAT=7,MENU=8,POWER=9,FIND=6,SIGNIN=8,OFF=12;
const {instance}=await WebAssembly.instantiate(raw(PARTS.wasm),{}),m=instance.exports;if(m._initialize)m._initialize();m.begin();
const bytes=()=>new Uint8Array(m.memory.buffer),text=new TextDecoder();
PARTS.fonts.forEach((f,k)=>{const b=raw(f),at=m.room(k,b.length);bytes().set(b,at)});
try{document.fonts.add(await new FontFace('Fig',raw(PARTS.fonts[0]),{weight:'500'}).load());document.fonts.add(await new FontFace('Fig',raw(PARTS.fonts[1]),{weight:'600 700'}).load())}catch{}
if(!m.open(19*60+42))throw Error('the fonts would not load');
const tv=$('tv'),pen=tv.getContext('2d',{alpha:false}),W=tv.width,H=tv.height;let told='';
const paint=()=>{const p=m.draw();pen.putImageData(new ImageData(new Uint8ClampedArray(m.memory.buffer,p,W*H*4),W,H),0,0);
 const w=m.words();let e=w;const b=bytes();while(b[e])e++;const s=text.decode(b.subarray(w,e));
 if(s!==told){told=s;$('hear').textContent=s;if('speechSynthesis'in window){speechSynthesis.cancel();if(m.aloud()&&s)speechSynthesis.speak(new SpeechSynthesisUtterance(s))}}
 $('phone').hidden=m.where()!==SIGNIN};
let due=false;const show=()=>{if(due)return;due=true;const slow=m.sea_due()&&m.where()!==OFF;if(slow){$('wait').textContent='Painting the harbour';$('wait').hidden=false}
 const go=()=>{due=false;paint();$('wait').hidden=true};slow?setTimeout(go,40):requestAnimationFrame(go)};
// A game's own page opens beside this one. The addresses are put in when the page is built.
const visit=()=>{const n=m.wanted();if(n<0)return;const to=PARTS.pages[n];if(!to){$('hear').textContent='Its page isn\u2019t linked from this copy';return}const a=document.createElement('a');a.href=to;a.target='_blank';a.rel='noopener noreferrer';a.hidden=true;document.body.append(a);a.click();a.remove()};
const press=k=>{quiet();m.press(k);visit();show()};
for(const b of document.querySelectorAll('[data-k]'))b.addEventListener('click',()=>press(+b.dataset.k));
tv.addEventListener('click',e=>{const r=tv.getBoundingClientRect();m.touch(Math.floor((e.clientX-r.left)*1440/r.width),Math.floor((e.clientY-r.top)*810/r.height));visit();show()});
// Talk: the words in the box, or the next of these, arrive one at a time while the button is down.
const LINES=['Something funny and not too long','I like calm films, nothing scary','Is there any sport on now','Something by the sea for the kids'],TALK=12,LET_GO=13;
let line=0,saying=0,left=[],since=0;const quiet=()=>{clearInterval(saying);saying=0;$('talk').classList.remove('on')};
const hush=()=>{quiet();if(m.hearing()){m.press(LET_GO);show()}};
const word=()=>{const w=left.shift();if(w===undefined||!m.hearing())return false;for(const c of w+' ')m.hear(c.charCodeAt(0)&127);show();return true};
const speak=(s,held)=>{quiet();m.press(TALK);show();if(!m.hearing())return;$('talk').classList.add('on');left=s.replace(/[\u2018\u2019]/g,"'").split(/\s+/).filter(Boolean);since=performance.now();
 saying=setInterval(()=>{if(!word()&&!(held&&holding))hush()},230)};
let holding=false;const next=()=>$('line').value.trim()||LINES[line++%LINES.length];
$('talk').addEventListener('pointerdown',e=>{if(e.button)return;e.preventDefault();$('talk').setPointerCapture(e.pointerId);holding=true;speak(next(),true)});
// Held properly, letting go ends it. A quick tap lets the whole line be said.
const up=()=>{if(!holding)return;holding=false;if(performance.now()-since>450)hush()};
$('talk').addEventListener('pointerup',up);$('talk').addEventListener('pointercancel',up);
$('talk').addEventListener('click',e=>{if(e.detail===0)speak(next(),false)});
$('talk').addEventListener('contextmenu',e=>e.preventDefault());
$('say').addEventListener('submit',e=>{e.preventDefault();if(m.where()===OFF)m.press(POWER);const s=$('line').value.trim()||$('line').placeholder;speak(s,false);$('line').blur()});
const KEYS={ArrowUp:UP,ArrowDown:DOWN,ArrowLeft:LEFT,ArrowRight:RIGHT,Enter:OK,Backspace:BACK,Escape:BACK};
const lit=k=>{const b=document.querySelector(`[data-k="${k}"]`);b.classList.add('down');setTimeout(()=>b.classList.remove('down'),120)};
addEventListener('keydown',e=>{if(e.ctrlKey||e.metaKey||e.altKey)return;const on=document.activeElement;if(on?.tagName==='INPUT')return;if((e.key==='Enter'||e.key===' ')&&on?.tagName==='BUTTON')return;
 let k=KEYS[e.key];const c=e.key.length===1?e.key.toLowerCase().charCodeAt(0):0;
 if(!k&&m.where()===FIND&&(c>=97&&c<=122||c===32)){e.preventDefault();m.letter(c===32?26:c-97);show();return}
 if(!k&&e.key.toLowerCase()==='t'){e.preventDefault();if(!e.repeat)speak(next(),false);return}
 k??={h:BOAT,m:MENU,p:POWER,'+':10,'=':10,'-':11}[e.key.toLowerCase()];if(!k)return;e.preventDefault();lit(k);press(k)});
$('yes').onclick=()=>{m.signed_in();show()};
$('full').onclick=()=>{$('set').requestFullscreen?.().then(()=>tv.focus()).catch(()=>{})};
if(!document.fullscreenEnabled)$('full').hidden=true;
// The short cuts are only the same buttons, pressed in order from a television that has just come on.
const fresh=()=>{if(m.where()!==OFF)m.press(POWER);m.press(POWER);m.signed_in()},tap=(x,y)=>{m.draw();m.touch(x,y)};
const GO={mate(){fresh();m.go(1)},call(){fresh();m.go(12)},guide(){fresh();m.go(0)},sign(){fresh();m.press(POWER);m.press(POWER)},who(){fresh();tap(720,20)}};
for(const b of document.querySelectorAll('[data-go]'))b.onclick=()=>{quiet();GO[b.dataset.go]();show();tv.focus({preventScroll:true})};
setInterval(()=>{if(!document.hidden&&m.second())show()},1000);
try{const i=await createImageBitmap(new Blob([raw(PARTS.covers)],{type:'image/webp'})),t=document.createElement('canvas');t.width=i.width;t.height=i.height;const c=t.getContext('2d');c.drawImage(i,0,0);bytes().set(c.getImageData(0,0,i.width,i.height).data,m.covers_room());m.covers()}catch{}
await new Promise(r=>setTimeout(r,30));paint();$('wait').hidden=true;window.television={m,press,show};
})().catch(e=>{const w=document.getElementById('wait');w.hidden=false;w.textContent='The television stopped: '+e.message});
