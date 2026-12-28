// ---- Anchor
// Everything typed in Anchor's code goes to Capstan as it is typed, and Capstan says what the code is then. The compiler
// is Capstan's own language server, and the formatter is its own too, each unchanged and in a worker, so nothing waits for them.
const mac=/Mac|iP(hone|ad|od)/.test(navigator.platform),anchorBox=()=>live.get(ANCHOR)?.box;m.code_keys(mac?1:0);
const give=s=>{const b=pen.encode(s);const at=m.code_in(b.length);bytes().set(b,at)},gave=n=>text.decode(bytes().slice(m.code_out(),m.code_out()+n));
const typedIn=(s,letters)=>{give(s);m.code_typed(letters?1:0);see();wait()};
const KEYS={ArrowLeft:1,ArrowRight:2,ArrowUp:3,ArrowDown:4,Home:5,End:6,PageUp:7,PageDown:8,Backspace:9,Delete:10,Enter:11,Tab:12,Escape:13};
// The commands of anchor_rules.cap that have keys; -1 for none.
const commandOf=e=>{const k=e.key.toLowerCase(),main=mac?e.metaKey:e.ctrlKey,s=e.shiftKey;if(main&&!e.altKey)return(s?{f:2,z:9,k:14,p:0}:{k:0,p:0,f:1,'.':7,z:8,y:9,'/':10,a:15,i:19,'[':18})[k]??-1;
 if(e.altKey&&!e.ctrlKey&&!e.metaKey)return e.key==='ArrowUp'&&!s?11:e.key==='ArrowDown'?(s?13:12):e.code==='KeyF'&&s?16:e.code==='Slash'&&!s?29:-1;return e.key==='F12'?(s?4:3):e.key==='F2'?5:e.key==='F8'?6:e.key==='F4'?30:-1};
const codeKey=e=>{const n=KEYS[e.key];if(!n)return false;let key=n,w=(e.shiftKey?1:0)+((mac?e.altKey:e.ctrlKey)?2:0);if(mac&&e.metaKey&&n<5){key=[0,5,6,5,6][n];w=(e.shiftKey?1:0)+(n>2?2:0)}else if(mac&&e.metaKey&&n!==9)return false;return m.code_key(key,w)===1};
const anchorKeys=e=>{if(e.isComposing||m.sheet()>0||!anchorBox()?.contains(document.activeElement))return false;const c=commandOf(e),at=document.activeElement.box;
 // A part that is chosen in the picture, or in the list of them.
 if(at===undefined&&document.activeElement.act===PART){const n=e.key==='Delete'||e.key==='Backspace'?2:e.altKey&&e.key==='ArrowUp'?0:e.altKey&&e.key==='ArrowDown'?1:e.key==='Escape'?3:-1;if(n>=0){e.preventDefault();did(PART_DO,n);return true}}
 if(at===13&&(e.key==='Enter'||e.key==='Escape')){e.preventDefault();did(SET,-1);toCode();return true}
 // In an ordinary box, undo, selecting all and the rest stay the box's own.
 if(c>=0&&(at===10||!at||[0,1,2,6,19].includes(c))){e.preventDefault();did(116,c);return true}
 if(at===12&&e.key==='Enter'){e.preventDefault();did(125,0);return true}
 if((at===10||(at===11&&/^(Arrow(Up|Down)|Enter|Escape)$/.test(e.key))||e.key==='Escape')&&codeKey(e)){e.preventDefault();see();wait();return true}return false};
const codeField=(L,label)=>{const el=document.createElement('textarea');el.box=10;el.className='code';el.spellcheck=false;el.autocomplete='off';el.setAttribute('autocapitalize','off');el.setAttribute('autocorrect','off');el.setAttribute('aria-label',label);el.value=' ';
 const rest=()=>{el.value=' ';el.setSelectionRange(1,1)};
 // A space always stands in the box, so that a phone's keyboard has something to rub out.
 const came=()=>{const v=el.value;if(v.length<1)m.code_key(9,0);else if(v!==' '){const t=v.startsWith(' ')?v.slice(1):v;if(t==='\n')m.code_key(11,0);else if(t){typedIn(t,[...t].length===1);rest();return}}rest();see();wait()};
 el.addEventListener('input',e=>{if(!e.isComposing)came()});el.addEventListener('compositionend',()=>setTimeout(came));el.addEventListener('focus',rest);
 for(const n of['copy','cut'])el.addEventListener(n,e=>{e.preventDefault();e.clipboardData.setData('text/plain',gave(m.code_copied(n==='cut'?1:0)));see()});
 el.addEventListener('paste',e=>{e.preventDefault();const t=e.clipboardData.getData('text/plain').replace(/\r\n?/g,'\n');if(t)typedIn(t,false)});
 const spot=e=>{const r=L.box.getBoundingClientRect();return[Math.round((e.clientX-r.left)/scale),Math.round((e.clientY-r.top)/scale)]};let many=0,last=0,at=[0,0],on=false,rests=0,card=false;
 el.addEventListener('pointerdown',e=>{if(e.pointerType!=='mouse'||e.button)return;const p=spot(e);many=performance.now()-last<400&&Math.abs(p[0]-at[0])+Math.abs(p[1]-at[1])<6?many%3+1:1;last=performance.now();at=p;on=many===1;el.setPointerCapture(e.pointerId);m.code_point(...p,(mac?e.metaKey:e.ctrlKey)?4:e.shiftKey?1:many===2?2:many===3?3:0);see();wait()});
 el.addEventListener('mousedown',e=>{if(e.button)return;e.preventDefault();el.focus({preventScroll:true})});
 el.addEventListener('pointermove',e=>{if(e.pointerType!=='mouse')return;const p=spot(e);if(on&&e.buttons&1){if(Math.abs(p[0]-at[0])+Math.abs(p[1]-at[1])>3){m.code_point(...p,1);soon();wait()}return}clearTimeout(rests);if(card){card=false;m.code_point(-1,-1,-1);soon()}rests=setTimeout(()=>{m.code_point(...p,-1);card=true;soon()},380)});
 el.addEventListener('pointerleave',()=>{clearTimeout(rests);if(card){card=false;m.code_point(-1,-1,-1);soon()}});for(const n of['pointerup','pointercancel'])el.addEventListener(n,()=>{on=false});
 el.addEventListener('click',e=>{if(e.pointerType&&e.pointerType!=='mouse'&&!L.slid){m.code_point(...spot(e),0);see();wait()}});return el};
const toCode=()=>{if(hovers.matches||document.activeElement?.box)live.get(ANCHOR)?.els.get('26:10:0')?.focus({preventScroll:true})};
// Anchor's designer. A part, or a new one, can be pulled to its place with a mouse; a finger or a pen rolls, and has Up and Down.
const PART=132,NEW_PART=133,PART_DO=134,SET=135;
const pulls=L=>{const at=e=>{const r=L.box.getBoundingClientRect();return[Math.round((e.clientX-r.left)/scale),Math.round((e.clientY-r.top)/scale)]};let from=null;
 L.box.addEventListener('pointerdown',e=>{const a=e.target.act;if(e.button||e.pointerType!=='mouse'||a!==PART&&a!==NEW_PART)return;from=at(e);m.code_point(...from,5)});
 L.box.addEventListener('pointermove',e=>{if(!from)return;const p=at(e);if(!L.slid){if(Math.abs(p[0]-from[0])+Math.abs(p[1]-from[1])<5)return;L.slid=true;L.box.setPointerCapture(e.pointerId)}m.code_point(...p,6);soon()});
 for(const n of['pointerup','pointercancel'])L.box.addEventListener(n,e=>{if(!from)return;const pulled=L.slid;from=null;m.code_point(...at(e),pulled&&n==='pointerup'?7:8);if(pulled){see();wait()}});
 addEventListener('keydown',e=>{if(from&&L.slid&&e.key==='Escape'){e.preventDefault();e.stopPropagation();from=null;m.code_point(0,0,8);see()}},true)};
// Presses after which one goes on typing in the code.
const BACK=new Set([53,54,110,112,114,115,117,118,119]);let wasOver=0,wasAnchor=false,wasSet=null,onPart=false;
const anchorSeen=()=>{const L=live.get(ANCHOR);if(!L){wasAnchor=false;return}const over=m.code_over();
 if(over!==wasOver&&!L.left){wasOver=over;if(over){const b=L.els.get('26:11:0');b?.focus({preventScroll:true});b?.setSelectionRange(0,b.value.length);if(b)tell(11,b)}else toCode()}
 if(!wasAnchor&&!L.left){wasAnchor=true;toCode()}
 const b=L.els.get('26:13:0');if(b&&b!==wasSet&&!L.left){b.focus({preventScroll:true});b.setSelectionRange(0,b.value.length);tell(13,b)}wasSet=b;
 // A part that was moved or taken out takes the keyboard with it: it goes to the part that is chosen now.
 const a=document.activeElement;if(a&&a!==document.body)onPart=a.act===PART||a.act===PART_DO;else if(onPart&&!L.left)[...L.els.values()].find(e=>e.act===PART&&e.hasAttribute('aria-pressed'))?.focus({preventScroll:true});jobs();posts()};

const SMITH=`async post=>{const enc=new TextEncoder,dec=new TextDecoder;let mods,std,shroud;
const fresh=async mod=>{const x=(await WebAssembly.instantiate(mod,{})).exports;x._initialize&&x._initialize();x.begin();const put=(p,b)=>new Uint8Array(x.memory.buffer).set(b,p);return{x,word:s=>{const b=enc.encode(s);put(x.word(b.length),b)},file:(n,t)=>{const a=enc.encode(n);put(x.file_name(a.length),a);const b=enc.encode(t);put(x.file_text(b.length),b)},input:s=>{const b=enc.encode(s);put(x.input(b.length),b)}}};
const check=async all=>{const files=all.split('\\u0002').filter(Boolean).map(f=>f.split('\\u0001')),{x,word,file,input}=await fresh(mods.check);word('--stdlib');word('std');for(const n in std)file(n,std[n]);
 const say=o=>{const s=JSON.stringify({jsonrpc:'2.0',...o});return'Content-Length: '+enc.encode(s).length+'\\r\\n\\r\\n'+s},doc=(n,t,v)=>({uri:'file:///p/'+n,languageId:'capstan',version:v,text:t});
 // A file that makes screens finds Shroud beside it, unless the project has files of those names itself.
 const views=files.some(f=>f[1].includes('import "shroud.cap"'))?Object.entries(shroud).filter(([n])=>!files.some(f=>f[0]===n)):[];
 let s=say({id:1,method:'initialize',params:{rootUri:'file:///p',capabilities:{general:{positionEncodings:['utf-8']}},initializationOptions:{strict:true}}})+say({method:'initialized',params:{}});for(const[n,t]of[...views,...files])s+=say({method:'textDocument/didOpen',params:{textDocument:doc(n,t,1)}});
 // Each again, now that it can see all the others.
 for(const[n,t]of files)s+=say({method:'textDocument/didChange',params:{textDocument:{uri:'file:///p/'+n,version:2},contentChanges:[{text:t}]}});files.forEach(([n],i)=>s+=say({id:10+i,method:'textDocument/semanticTokens/full',params:{textDocument:{uri:'file:///p/'+n}}}));input(s+say({id:2,method:'shutdown'}));const n=x.run(),out=new Uint8Array(x.memory.buffer,x.output(),n).slice();
 const last={},marks={};let bits=[];let at=0;while(at<out.length){let e=at;while(e<out.length&&!(out[e]===13&&out[e+1]===10&&out[e+2]===13))e++;const k=+/Content-Length: (\\d+)/.exec(dec.decode(out.subarray(at,e)))[1],o=JSON.parse(dec.decode(out.subarray(e+4,e+4+k)));at=e+4+k;if(o.method==='textDocument/publishDiagnostics')last[o.params.uri]=o.params;else if(o.id===1)bits=o.result.capabilities.semanticTokensProvider?.legend.tokenModifiers||[];else if(o.id>9&&o.result)marks[o.id-10]=o.result.data}
 const loose=1<<bits.indexOf('untrusted'),safe=1<<bits.indexOf('escaped'),marked=[];
 const rows=[];files.forEach(([n,t],i)=>{const p=last['file:///p/'+n];if(!p||p.version!==2)throw Error('no answer about '+n);const lines=t.split('\\n').map(l=>enc.encode(l)),chars=(y,c)=>[...dec.decode((lines[y]||new Uint8Array).subarray(0,c))].length;
  // What is wrong in a file it imports is said in that file already.
  for(const d of p.diagnostics){if(/^in [\\w.]+:\\d+:\\d+: /.test(d.message))continue;const a=d.range.start,b=d.range.end;rows.push([i,a.line,chars(a.line,a.character),b.line===a.line?chars(a.line,b.character):9999,d.code||'',d.message.replace(/\\s+/g,' ')].join('\\t'))}
  // What it says is untrusted: first the file, which it got to the end of, then each place.
  const g=marks[i];if(g&&bits.includes('untrusted')){marked.push(i);let y=0,c=0;for(let q=0;q+4<g.length;q+=5){if(g[q]){y+=g[q];c=0}c+=g[q+1];if(g[q+4]&loose){const a=chars(y,c);marked.push([i,y,a,chars(y,c+g[q+2])-a,bits.includes('escaped')&&g[q+4]&safe?3:1].join('\\t'))}}}});return rows.slice(0,200).join('\\n')+(marked.length&&marked.length<4000?'\\u0002'+marked.join('\\n'):'')};
const tidy=async t=>{const{x,word,file}=await fresh(mods.tidy);word('a.cap');file('a.cap',t);x.run();return x.code()?'':dec.decode(new Uint8Array(x.memory.buffer,x.kept(),x.kept_n()).slice())};
return async e=>{if(e.mods){mods=e.mods;std=e.std;shroud=e.shroud;return}try{post({id:e.id,out:e.job===3?await tidy(e.text):await check(e.text)})}catch(f){post({id:e.id,out:e.job===3?'':'!',bad:String(f&&f.message||f)})}}}`;
let smith=null,making=null,busy=null,count=0,pause=0;const unpack=async n=>new Uint8Array(await new Response(new Blob([raw(n)]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
const tools=(async()=>{await new Promise(r=>setTimeout(r,400));const[check,tidy,std,shroud]=await Promise.all(['check','tidy','std','shroud'].map(unpack));return{mods:{check:await WebAssembly.compile(check),tidy:await WebAssembly.compile(tidy)},std:JSON.parse(text.decode(std)),shroud:JSON.parse(text.decode(shroud))}})().catch(e=>{console.log('No compiler: '+e.message);return null});
const forge=()=>making||=(async()=>{const t=await tools;if(!t)return null;const hear=o=>{if(!busy||o.id!==busy.id)return;if(o.bad)console.log('The compiler stopped: '+o.bad);const b=busy;busy=null;clearTimeout(b.late);give(o.out);m.code_done(b.job,b.serial);see()};
 const url=URL.createObjectURL(new Blob([`let go;const q=[];onmessage=e=>go?go(e.data):q.push(e.data);(${SMITH})(m=>postMessage(m)).then(g=>{go=g;postMessage({here:1});q.forEach(g)})`],{type:'text/javascript'}));
 const w=await new Promise(ok=>{try{const w=new Worker(url);w.onmessage=()=>ok(w);w.onerror=e=>{e.preventDefault();ok(null)}}catch{ok(null)}setTimeout(()=>ok(null),4000)});URL.revokeObjectURL(url);
 let tell=null,end=()=>{};if(w){w.onmessage=e=>hear(e.data);tell=o=>w.postMessage(o);end=()=>w.terminate()}else tell=await(0,eval)(`(${SMITH})`)(hear);tell(t);return smith={tell,end}})();
// One thing at a time; a check of what is being typed waits for a short pause.
const jobs=()=>{const job=m.code_job();if(!job||busy)return;const serial=m.code_serial();if(job===1&&pause!==serial){pause=serial;setTimeout(()=>{if(pause===m.code_serial()&&!busy)start(1);else jobs()},smith?220:0);return}if(job!==1)start(job)};
const start=async job=>{if(busy||m.code_job()!==job)return;const b=busy={id:++count,job,serial:m.code_serial()};const s=await forge();if(busy!==b)return;if(!s){busy=null;give(job===3?'':'!');m.code_done(b.job,b.serial);see();return}
 // What was typed while it was made ready is in what it gets.
 b.serial=m.code_serial();b.job=m.code_job();if(!b.job){busy=null;return}s.tell({id:b.id,job:b.job,text:gave(m.code_text(b.job))});
 b.late=setTimeout(()=>{if(busy!==b)return;s.end();smith=making=null;busy=null;give(b.job===3?'':'!');m.code_done(b.job,b.serial);see()},8000)};

// Claude, where the page may ask it. Capstan gives out words only once the person has been shown all of them and pressed Send,
// and exactly those are passed on, once.
let sample=null,passing='';if(window.claude?.use)window.claude.use('sample').then(s=>{if(s){sample=s;m.claude_here(1);see()}}).catch(()=>{});
const posts=()=>{if(!sample)return;const n=m.claude_asked();if(!n){passing='';return}const q=gave(n);if(passing===q)return;passing=q;
 const back=t=>{if(passing!==q||!m.claude_asked())return;passing='';give(t.slice(0,60000));m.claude_answered();see()};sample(q,{cache:false}).then(r=>back(r.truncated?'':r.text),e=>{console.log('Claude gave no answer: '+(e?.code||e));back('')})};
