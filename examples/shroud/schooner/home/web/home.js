// Shows the house on a page and passes it touches, fingers and events. What each does, and every
// screen, is Capstan's: this only copies the finished picture to a canvas.
(async()=>{const $=i=>document.getElementById(i),raw=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0)),NOW=19*60+42;
const {instance}=await WebAssembly.instantiate(raw(PARTS.wasm),{}),m=instance.exports;if(m._initialize)m._initialize();m.begin();
const bytes=()=>new Uint8Array(m.memory.buffer),text=new TextDecoder();
PARTS.fonts.forEach((f,k)=>{const b=raw(f),at=m.room(k,b.length);bytes().set(b,at)});
try{document.fonts.add(await new FontFace('Fig',raw(PARTS.fonts[0]),{weight:'500'}).load());document.fonts.add(await new FontFace('Fig',raw(PARTS.fonts[1]),{weight:'600 700'}).load())}catch{}
const narrow=matchMedia('(max-width:860px)');let tall=narrow.matches;
if(!m.open(NOW,tall?1:0))throw Error('the fonts would not load');
const cv=$('screen'),pen=cv.getContext('2d',{alpha:false});let W,H,told='';
const fit=()=>{W=tall?460:1440;H=tall?1090:810;cv.width=W*2;cv.height=H*2;document.body.classList.toggle('tall',tall);$('wall').setAttribute('aria-pressed',!tall);$('phone').setAttribute('aria-pressed',tall)};
const paint=()=>{const p=m.draw();pen.putImageData(new ImageData(new Uint8ClampedArray(m.memory.buffer,p,W*H*16),W*2,H*2),0,0);
 const w=m.words();let e=w;const b=bytes();while(b[e])e++;const s=text.decode(b.subarray(w,e));if(s!==told){told=s;$('hear').textContent=s}};
let due=false;const show=()=>{if(due)return;due=true;const slow=m.sky_due();if(slow)$('wait').hidden=false;
 const go=()=>{due=false;paint();$('wait').hidden=true};slow?setTimeout(go,40):requestAnimationFrame(go)};
cv.addEventListener('click',e=>{const r=cv.getBoundingClientRect();m.touch(Math.floor((e.clientX-r.left)*W/r.width),Math.floor((e.clientY-r.top)*H/r.height));show()});
cv.addEventListener('keydown',e=>{if(e.ctrlKey||e.metaKey||e.altKey)return;const k=e.key;
 if(k==='ArrowDown'||k==='ArrowRight')m.step(1);else if(k==='ArrowUp'||k==='ArrowLeft')m.step(-1);else if(k==='Enter'||k===' ')m.press();else return;e.preventDefault();show()});
const who=()=>+document.querySelector('[name=who]:checked').value;
$('gold').onclick=()=>{m.finger(who());show()};
for(const b of document.querySelectorAll('[data-e]'))b.onclick=()=>{m.happens(+b.dataset.e);show()};
$('ask').onsubmit=e=>{e.preventDefault();const s=$('line').value.trim()||$('line').placeholder;for(const c of s.replace(/[\u2018\u2019]/g,"'"))m.type(c.charCodeAt(0)&127);m.typed();$('line').value='';$('line').blur();show();if(tall)cv.scrollIntoView({behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth'})};
$('again').onclick=()=>{m.again(NOW);show()};
const turn=v=>{if(tall===v)return;tall=v;m.tall(v?1:0);fit();show()};$('wall').onclick=()=>turn(false);$('phone').onclick=()=>turn(true);narrow.addEventListener('change',e=>turn(e.matches));
setInterval(()=>{if(m.second()&&!document.hidden)show()},1000);setInterval(()=>{m.minute();if(!document.hidden)show()},60000);
fit();await new Promise(r=>setTimeout(r,30));paint();$('wait').hidden=true;window.house={m,show};
})().catch(e=>{const w=document.getElementById('wait');w.hidden=false;w.textContent='The house stopped: '+e.message});
