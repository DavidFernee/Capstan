# lines the models up before the camera, in the page itself: parade.py PACK(button) OUT "model,model,..." [spacing] [cam]
import sys,re
from playwright.sync_api import sync_playwright
s=open('/tmp/try/field.js').read()
if 'PARADE' not in s:
    s=s.replace("gather(eye, f); crown();","if (window.PARADE) { for (const k in models) models[k].all.length = 0; for (const [n, x, z, t] of PARADE) models[n]?.all.push(x - eye[0], -eye[1] + (window.GY||0), z - eye[2], t, 0, 0, 0, 0); } else gather(eye, f); crown();"); open('/tmp/try/field.js','w').write(s)
names=sys.argv[3].split(',');sp=float(sys.argv[4]) if len(sys.argv)>4 else 1.0; dist=float(sys.argv[5]) if len(sys.argv)>5 else 3.2; h=float(sys.argv[6]) if len(sys.argv)>6 else 1.45; files=sys.argv[1].split(',')
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    m=b.new_page(viewport={'width':1500,'height':900}); m.on('pageerror',lambda e:print('E',e)); m.on('console',lambda c:print('C',c.text) if c.type=='error' and '404' not in c.text else None)
    m.goto('http://localhost:8125/index.html'); m.wait_for_timeout(1500)
    m.evaluate("()=>{const k=Object.keys(localStorage)[0],s=JSON.parse(localStorage.getItem(k));s[s.length-19]=0;s[s.length-17]=2;sessionStorage.a=JSON.stringify(s)}"); m.add_init_script("if(sessionStorage.a){localStorage.setItem(Object.keys(localStorage)[0],sessionStorage.a);sessionStorage.removeItem('a')}"); m.reload(); m.locator('.menu label[for=h]').click(); m.wait_for_selector('#jerusalem',timeout=20000)
    m.click('#jerusalem'); m.wait_for_function("document.getElementById('loading').hidden",timeout=120000); m.evaluate("FIELD.pause()")
    for f in files+['faces.json']: m.evaluate("f=>FIELD.fetched?FIELD.fetched(f,()=>{}):0",f)
    m.evaluate("""()=>{const E=FIELD.rules();let n=0;while(n++<260)E.f_tick(0)}""")
    n=len(names)
    x=E=m.evaluate("(()=>{const E=FIELD.rules();return [E.f_eye(0)/1000,E.f_eye(1)/1000,E.f_eye(2)/1000]})()")
    gx,gz=x[0],x[2]; gy=m.evaluate("([a,b])=>FIELD.rules().f_rise(a*1000|0,b*1000|0)/1000",[gx,gz])
    # they stand along z, facing +x (turn half round); the camera looks along -x at them
    m.evaluate("([names,sp,gx,gz,gy])=>{window.GY=gy;window.PARADE=names.map((n,i)=>[n,gx,gz+(i-(names.length-1)/2)*sp,Math.PI])}",[names,sp,gx,gz,gy])
    m.evaluate("([a,b,c])=>{window.CAM=[a,b,c,0,-300];document.getElementById('help').hidden=true;FIELD.look()}",[gx+dist,gy+h,gz])
    m.add_style_tag(content='#words,#help,#dial,button,#state,.soft,#board{opacity:0!important}')
    m.evaluate("FIELD.look()"); m.screenshot(path=sys.argv[2],type='jpeg',quality=90); print(m.evaluate("Object.keys(FIELD.models||{}).length")); b.close()
