// What is written over the picture: Shroud's display for The Big Wet (examples/shroud/huds/wet.cap, in hud.js), one for each player. This only tells it how things stand.
// If one cannot be shown the page's plain boxes, which are still kept up to date for screen readers, are there instead.
const Display=(()=>{const $=i=>document.getElementById(i),ups=[null,null],keys=['',''],modes=[-1,-1],PADS={2:'stick',3:'fire',4:'use',5:'duck',6:'load',7:'zoom',8:'wheel',9:'gas',10:'stop'},T=65536/(2*Math.PI),NAMES=['','AK-47','Rifle','Pistol'];
const drawn=(p,on)=>{$('h'+p).classList.toggle('drawn',on);if(p===0){$('menu').classList.toggle('drawn',on);$('pads').classList.toggle('drawn',on)}};
const drop=p=>{if(ups[p])ups[p].close();ups[p]=null;modes[p]=-1;drawn(p,false);if(p===0)for(const i of[...Object.values(PADS),'menu'])$(i).removeAttribute('style')};
// A display is opened for a player and for hands: again if the hands change from keys to fingers.
const open=async(p,touch)=>{const key=touch?'touch':'keys';if(keys[p]===key||typeof Hud==='undefined')return;keys[p]=key;drop(p);const spots=p?{1:$('menu2')}:{1:$('menu')};if(touch)for(const[k,i]of Object.entries(PADS))spots[k]=$(i);
 try{const h=await Hud.open({over:$('h'+p),touch,pressed:27,tint:[.05,.03,.02],spots,failed:()=>{drop(p);keys[p]='failed'}});if(keys[p]!==key){h.close();return}ups[p]=h;drawn(p,true)}catch(e){console.error(e);drop(p);keys[p]='failed'}};
const lean={x:0,y:0};let last=0;
const turn=t=>{const dt=Math.min(.1,(t-last)/1000);last=t;ups.forEach((h,p)=>{if(!h)return;const on=!$('h'+p).hidden;h.show(on);if(on)h.draw(dt)});requestAnimationFrame(turn)};requestAnimationFrame(turn);
return{ups,lean,
 letters(){if(typeof Hud!=='undefined')Hud.letters('Wet').catch(e=>console.error(e))},
 // Every step of the game. camp: mission one, and not the drive; road: how long the whole drive is, metres.
 tell(g,p,camp,road){const box=$('h'+p);if(box.hidden)return;const touch=document.body.classList.contains('touch')&&g.players===1;if(keys[p]!=='failed')open(p,touch);const h=ups[p];if(!h)return;const get=k=>g.get(p,k),v=g.view(p),seat=camp?get(13):1,mode=seat===1?2:seat===2?3:1,l={1:mode,21:get(0),22:get(7),25:lean.x*1000,26:lean.y*1000};
  if(v){l[19]=Math.atan2(v.fwd[0],-v.fwd[2])*T;}
  let words=g.say(p,0),order,offer='';
  if(camp){const gun=get(11),down=get(20),load=get(23),over=get(8)>6;Object.assign(l,{2:get(9),3:get(10),4:Math.min(get(12),999),5:gun,6:load?Math.max(1,1000-load):0,10:over?-1:get(14),11:get(21),12:get(26),13:gun?get(27):0,14:get(17),15:get(18),16:get(19),17:get(24),18:down,23:0,24:0,28:over?1:0});
   if(v){const o=[0,1,2].map(j=>get(28+j)/1000-v.eye[j]),z=v.dot(o,v.fwd),k=v.fy/(Math.abs(z)<.05?.05*(z<0?-1:1):z)*h.canvas.height/2*16,lim=q=>Math.max(-2e6,Math.min(2e6,q));l[7]=lim(v.dot(o,v.right)*k);l[8]=lim(-v.dot(o,v.up)*k);l[9]=z<=0?1:0;l[20]=Math.atan2(o[0],-o[2])*T}
   order=g.say(p,1)+(over?` in ${Math.floor(g.ticks/3600)}:${String(Math.floor(g.ticks/60)%60).padStart(2,'0')}`:'');offer=g.say(p,2);if(offer)offer=`[${touch?'Use':g.players>1&&p?'Shift':'E'}] ${offer}`;h.word(3,NAMES[gun]||'')}
  else{const n=get(1);Object.assign(l,{2:100,3:0,4:0,5:0,6:0,9:0,10:-1,11:0,12:0,13:0,14:0,15:0,17:0,18:0,20:0,23:Math.min(n,road),24:road,28:get(2)?1:0});order=get(2)?`Strip Nine in ${Math.floor(get(3)/600)}:${String(Math.floor(get(3)/10)%60).padStart(2,'0')}`:'Drive to Strip Nine'}
  if(/^On your side/.test(words))words=touch||p?'*On your side.* The menu puts her back on the road':'*On your side.* Press [R] to stand her up';
  for(const[k,q]of Object.entries(l))h.tell(+k,q);h.word(0,words);h.word(1,order);h.word(2,offer);if(mode!==modes[p]){modes[p]=mode;h.place()}}}})();
