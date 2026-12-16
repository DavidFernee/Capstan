const assert=require('node:assert/strict'),fs=require('fs')
const source=fs.readFileSync('Last-Light-Albatross.html','utf8').split('<script>')[1].split('</script>')[0]
let els={},index=-1
function context(){
 let im
 return new Proxy({drawImage(a){im=a},getImageData(){return {data:new Uint8ClampedArray(fs.readFileSync('raw/boat'+im.n+'.rgba'))}}},{get:(t,p)=>t[p]||(()=>{})})
}
global.document={createElement:()=>({getContext:context}),querySelector:k=>els[k]??={getContext:context,setPointerCapture(){},getBoundingClientRect:()=>({left:0,top:0,width:960,height:600})}}
global.Image=class{constructor(){this.n=index++}decode(){return Promise.resolve()}}
global.window={};global.requestAnimationFrame=()=>{}
eval(source+`
for(let n=0;n<2150;n++)flyby(n);
loaded=true;paint();toggle();paint()
const key=key=>window.onkeydown({key,target:canvas,preventDefault(){}})
const down=(clientX,clientY)=>canvas.onpointerdown({isPrimary:true,button:0,clientX,clientY,pointerId:1})
down(454,310);assert.equal(r.chosen,0)
canvas.onpointermove({pointerId:1,clientX:508,clientY:310});canvas.onpointerup({pointerId:1})
assert.equal(r.trim[0],4);assert.equal(r.lane,2);key('ArrowLeft');assert.equal(r.trim[0],3)
down(46,178);assert.equal(r.trim[0],0);key('ArrowDown')
for(let i=0;i<6;i++){key('ArrowUp');assert.equal(r.chosen,i);for(let j=0;j<6;j++){down(46+54*j,178);assert.equal(r.trim[i],j);paint()}}
key(' ');tick();assert.equal(r.tick,0);assert.equal(r.state,2);key(' ');assert.equal(r.state,1)
start();for(let t=0;t<100;t++)tick();assert.equal(r.tick,49);assert.equal(r.travel,78);
for(const n of [0,11,12,16]){
 start();let steps=0,last=-1
 while(r.state===1&&steps++<6000){
 if(last!==r.gate)down(pos(r.gate<n?course[r.gate]:(course[r.gate]+2)%5),550)
 last=r.gate;r.trim=names.map((_,i)=>goal(r,i));tick()
 }
 assert.equal(r.hits,n);assert.equal(r.state,3);assert.equal(r.speed,84);paint();console.log(n,r.points)
}
`)
