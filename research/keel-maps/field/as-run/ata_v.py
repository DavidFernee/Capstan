from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    m=b.new_page(viewport={'width':1100,'height':680}); m.on('pageerror',lambda e:print('E',e)); m.on('console',lambda c:print('C',c.text) if c.type=='error' and '404' not in c.text else None)
    m.add_init_script("window.heard=[];const o=AudioBufferSourceNode.prototype.start;AudioBufferSourceNode.prototype.start=function(w,a,l){heard.push([this.buffer.duration<125&&this.buffer.duration>115,+a.toFixed(2),+(l||0).toFixed(2)]);return o.apply(this,arguments)}")
    m.goto('http://localhost:8123/index.html'); m.wait_for_timeout(1500)
    m.evaluate("()=>{const k=Object.keys(localStorage)[0],s=JSON.parse(localStorage.getItem(k));s[s.length-19]=0;s[s.length-17]=2;sessionStorage.a=JSON.stringify(s)}"); m.add_init_script("if(sessionStorage.a){localStorage.setItem(Object.keys(localStorage)[0],sessionStorage.a);sessionStorage.removeItem('a')}"); m.reload(); m.locator('.menu label[for=h]').click(); m.wait_for_selector('#atawineh',timeout=20000)
    m.click('#atawineh'); m.wait_for_function("document.getElementById('loading').hidden",timeout=90000); m.evaluate("FIELD.pause()")
    shot=lambda n:None
    m.evaluate("""()=>{const E=FIELD.rules();window.face=(x,z,lim)=>{const w=Math.atan2(z-E.f_eye(2),-(x-E.f_eye(0)))*65536/(2*Math.PI);let d=((w-E.f_eye(3))%65536+98304)%65536-32768;return Math.round(Math.max(-lim,Math.min(lim,d)))};
 window.run=(stop,max=20000)=>{let n=0;const go=(x,z,stopAt,m)=>{const d=face(x,z,1e9);let k=0;if(m)k=d>700?4:d<-700?8:0;else E.f_head(Math.max(-900,Math.min(900,d)),0);return Math.hypot(x-E.f_eye(0),z-E.f_eye(2))<stopAt?(m?2:0):k|1};
  while(!stop(E)&&E.f_get(1)===0&&n++<max){const act=E.f_get(23),m=E.f_get(2),x=E.f_eye(0),z=E.f_eye(2);let k=0;const a=new Int32Array(E.memory.buffer,E.f_scene(),16384);let sg=null,foe=null,p=null;for(let i=0;i<a[0];i++){const q=[a[1+i*8],a[2+i*8],a[4+i*8]];if(q[0]>=244&&q[0]<256)sg=q;if(q[0]>=108&&q[0]<112&&(!foe||Math.hypot(q[1]-x,q[2]-z)<Math.hypot(foe[1]-x,foe[2]-z)))foe=q;if(q[0]===419&&(!p||Math.hypot(q[1]-x,q[2]-z)<Math.hypot(p[1]-x,p[2]-z)))p=q}
   const gx=E.f_get(27);const far=sg?Math.hypot(sg[1]-x,sg[2]-z):0;
   if(act<3){if(sg&&far>3000&&act<2)k=go(sg[1],sg[2],2400,0);else if(foe&&act>0)E.f_head(face(foe[1],foe[2],500),0)}
   else if(act===3){if(sg&&far>3000&&!window.brush)k=go(sg[1],sg[2],2400,0);else if(z>-556000&&!window.brush){window.brush=0;if(far<3000&&E.f_get(26)>34000)window.brush=1}else window.brush=1;if(window.brush&&p)k=go(p[1],p[2],800,0)}
   else k=go(0,act===4?-724000:-802000,3000,1);
   E.f_tick(k);if(n%4===0)FIELD.voice()}return n}}""")
    R=lambda c:m.evaluate("()=>run(E=>%s)"%c)
    A=lambda act,t,n:(R('E.f_get(23)>%d||(E.f_get(23)==%d&&E.f_get(26)>%d)'%(act,act,t)),shot(n))
    A(0,9000,'a0'); A(0,40000,'a1'); A(0,75000,'a2'); A(1,4500,'a3'); A(1,16000,'a4'); A(1,24000,'a5'); m.evaluate("for(let i=0;i<40;i++)FIELD.rules().f_head(face(-98000,FIELD.rules().f_eye(2)-60000,900),0)"); shot('a6'); m.evaluate("run(()=>false,900)"); m.evaluate("for(let i=0;i<40;i++)FIELD.rules().f_head(face(-47000,-320000,900),0)"); shot('a7')
    R("E.f_eye(2)<-362000"); m.evaluate("run(()=>false,860)"); shot('a8'); m.evaluate("run(()=>false,500)"); shot('a9'); R("E.f_eye(2)<-403000"); m.evaluate("run(()=>false,100)"); shot('b0'); m.evaluate("for(let i=0;i<60;i++)FIELD.rules().f_head(face(FIELD.rules().f_eye(0),-900000,900),0)"); m.evaluate("run(()=>false,400)"); shot('b1')
    A(2,9000,'b2'); A(2,36000,'b3'); A(2,69000,'b4'); A(3,9000,'b5'); R("window.brush==1"); m.evaluate("FIELD.rules().f_head(0,-5000)"); shot('b6'); m.evaluate("run(()=>false,700)"); shot('b7'); R("E.f_get(23)>3||(E.f_get(23)==3&&window.brush&&(()=>{const a=new Int32Array(E.memory.buffer,E.f_scene(),16384);for(let i=0;i<a[0];i++)if(a[1+i*8]===419)return false;return true})())"); m.evaluate("run(()=>false,60)"); shot('b8')
    A(4,12000,'c0'); R("E.f_eye(2)<-694000"); shot('c1'); R("E.f_eye(2)<-717000||E.f_get(23)>4"); shot('c2'); m.evaluate("run(()=>false,700)"); shot('c3'); A(5,14000,'c4'); A(5,45000,'c5'); R("E.f_eye(2)<-796000"); m.evaluate("run(()=>false,420)"); shot('c6'); R('E.f_get(1)==2'); m.evaluate("FIELD.resume()"); m.wait_for_timeout(2500); print(m.locator('#closing').inner_text()[:700])
    l={a:n for n,a in [(x[0][4:],round(x[1]/48000,2)) for x in __import__('json').load(open('/home/claude/saddle/build/campaign/voices.json'))]}; print('SPOKEN',[l.get(h[1],h[1]) for h in m.evaluate('heard') if h[0]])
    b.close()
