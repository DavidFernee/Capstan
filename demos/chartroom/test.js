const assert=require('node:assert/strict'),fs=require('fs');
class El{
 createElement(){return new El}
 constructor(){this.children=[];this.nodes={};this.style={};this.clientWidth=820;this.clientHeight=540}
 querySelector(k){return this.nodes[k]??=new El}
 querySelectorAll(){return this.btns??=Array.from({length:4},()=>new El)}
 append(b){this.children.push(b)}
 add(b){this.append(b)}
 get content(){return {firstElementChild:{cloneNode:()=>new El}}}
 setAttribute(k,v){this[k]=v}
 remove(){this.removed=true}
 focus(){} setPointerCapture(){} addEventListener(){}
}
const document=new El,Option=class{},ResizeObserver=class{observe(){}disconnect(){}};
const src=fs.readFileSync('Chartroom.html','utf8').split('<script>')[1].split('</script>')[0]
eval(src+`
assert.equal(sheets.length,4)
const a=main.children[0],sea=a.nodes['.sea'],img=a.nodes.img
for(let i=0;i<4;i++){
 nav.children[i].onclick()
 assert.equal(first.id,i);assert.equal(img.src,sheets[i].img)
 a.btns[0].onclick();assert.equal(a.nodes.output.value,'400%')
 sea.onpointerdown({isPrimary:true,pointerId:1,clientX:400,clientY:300})
 const old=img.style.left
 sea.onpointermove({pointerId:1,clientX:390,clientY:290});sea.onpointerup()
 assert.notEqual(img.style.left,old)
 a.btns[3].onclick();assert.equal(a.nodes.output.value,'100%')
 comparison.onclick();assert.notEqual(first.id,second.id)
 comparison.onclick();assert.equal(second,null)
}
console.log('All 4 offline chart records, zoom, pan, reset and comparison passed in simulated DOM.')
`)
