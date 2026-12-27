from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    m=b.new_page(viewport={'width':1100,'height':680}); m.on('pageerror',lambda e:print('E',e)); m.on('console',lambda c:print('C',c.text) if c.type=='error' and '404' not in c.text else None)
    import json
    def snd(r):
        l=json.load(open('/home/claude/saddle/build/campaign/sounds.json')); s=[x for x in l if x[0]=='sergeant 0'][0]; q=[x for x in l if x[0]=='trooper 0'][0]
        r.fulfill(json=l+[['say 2.4',s[1],s[2]],['say 4.263',q[1],q[2]]])
    m.route('**/sounds.json',snd); m.add_init_script("window.heard=[];const o=AudioBufferSourceNode.prototype.start;AudioBufferSourceNode.prototype.start=function(w,a,l){if(l>1.7)heard.push([+w.toFixed(1),+a.toFixed(2),+l.toFixed(2)]);return o.apply(this,arguments)}")
    m.goto('http://localhost:8123/index.html'); m.wait_for_timeout(1500)
    m.evaluate("()=>{const k=Object.keys(localStorage)[0],s=JSON.parse(localStorage.getItem(k));s[s.length-19]=0;s[s.length-17]=2;sessionStorage.a=JSON.stringify(s)}"); m.add_init_script("if(sessionStorage.a){localStorage.setItem(Object.keys(localStorage)[0],sessionStorage.a);sessionStorage.removeItem('a')}"); m.reload(); m.locator('.menu label[for=h]').click(); m.wait_for_selector('#jericho',timeout=20000)
    m.click('#jericho'); m.wait_for_function("document.getElementById('loading').hidden",timeout=90000); m.evaluate("FIELD.pause()")
    shot=lambda n:(m.evaluate("document.getElementById('help').hidden=true;FIELD.look()"),m.screenshot(path=f'/tmp/{n}.jpg',type='jpeg',quality=88),print(n,m.evaluate("(()=>{const E=FIELD.rules();return [E.f_get(23),E.f_get(10)/1000|0,E.f_eye(0),E.f_eye(2),E.f_get(36)]})()"),m.locator('#words').inner_text()[:90]))
    m.evaluate("""()=>{const E=FIELD.rules();window.face=(x,z,lim)=>{const w=Math.atan2(z-E.f_eye(2),-(x-E.f_eye(0)))*65536/(2*Math.PI);let d=((w-E.f_eye(3))%65536+98304)%65536-32768;return Math.round(Math.max(-lim,Math.min(lim,d)))};
 window.run=(stop,max=20000)=>{let n=0;const go=(x,z,stopAt,m)=>{const d=face(x,z,1e9);let k=0;if(m)k=d>700?4:d<-700?8:0;else E.f_head(Math.max(-900,Math.min(900,d)),0);return Math.hypot(x-E.f_eye(0),z-E.f_eye(2))<stopAt?(m?2:0):k|1};
  while(!stop(E)&&E.f_get(1)===0&&n++<max){const act=E.f_get(23),m=E.f_get(2),x=E.f_eye(0),z=E.f_eye(2);let k=0;const a=new Int32Array(E.memory.buffer,E.f_scene(),16384);let sg=null,foe=null,p=null;for(let i=0;i<a[0];i++){const q=[a[1+i*8],a[2+i*8],a[4+i*8]];if(q[0]>=244&&q[0]<256)sg=q;if(q[0]>=108&&q[0]<112&&(!foe||Math.hypot(q[1]-x,q[2]-z)<Math.hypot(foe[1]-x,foe[2]-z)))foe=q;if(q[0]===419&&(!p||Math.hypot(q[1]-x,q[2]-z)<Math.hypot(p[1]-x,p[2]-z)))p=q}
   const far=sg?Math.hypot(sg[1]-x,sg[2]-z):0,W=i=>-42000-i*31000,GP=[3000,-5000,2500,-3000,4000,0];
   if(act===0)k=0;else if(act===1)k=go(0,-700000,1500,1);else k=z>-500000?go(0,z-30000,900,1):go(9000,-560000,5600,1);
   E.f_tick(k)}return n}}""")
    R=lambda c:m.evaluate("()=>run(E=>%s)"%c)
    A=lambda act,t,n:(R('E.f_get(23)>%d||(E.f_get(23)==%d&&E.f_get(26)>%d)'%(act,act,t)),shot(n))
    m.evaluate('FIELD.look()'); A(0,9000,'p0'); print('HEARD',m.evaluate('JSON.stringify(heard)')); A(0,50000,'p1'); m.evaluate("FIELD.rules().f_head(-9000,-1500)"); shot('p2'); m.evaluate("FIELD.rules().f_head(9000,1500)"); A(0,110000,'p3'); A(1,9000,'q0'); R("E.f_get(23)==1&&E.f_eye(2)<-696000"); shot('q1'); m.evaluate("run(()=>false,260)"); shot('q2'); A(2,9000,'r0'); R("E.f_eye(2)<-262000"); shot('r1'); R("E.f_eye(2)<-470000"); shot('r2'); R("E.f_eye(2)<-520000"); shot('r3'); R("E.f_eye(2)<-552000||E.f_get(1)==2"); m.evaluate("run(()=>false,300)"); shot('r4'); R('E.f_get(1)==2'); m.evaluate("FIELD.resume()"); m.wait_for_timeout(2500); print(m.locator('#closing').inner_text()[:700])
    b.close()
