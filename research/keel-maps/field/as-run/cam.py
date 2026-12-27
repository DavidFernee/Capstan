# cam.py OUT button ticks x,y,z,yaw,up [more cams]: a picture from anywhere in a scene
import sys
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    m=b.new_page(viewport={'width':1280,'height':720}); m.on('pageerror',lambda e:print('E',e)); m.on('console',lambda c:print('C',c.text[:500]) if c.type=='error' and '404' not in c.text and 'ERR_' not in c.text else None)
    m.goto('http://localhost:8125/index.html'); m.wait_for_timeout(1200)
    m.evaluate("()=>{const k=Object.keys(localStorage)[0],s=JSON.parse(localStorage.getItem(k));s[s.length-19]=0;s[s.length-17]=2;sessionStorage.a=JSON.stringify(s)}"); m.add_init_script("if(sessionStorage.a){localStorage.setItem(Object.keys(localStorage)[0],sessionStorage.a);sessionStorage.removeItem('a')}"); m.reload(); m.locator('.menu label[for=h]').click(); m.wait_for_selector('#depot',timeout=20000)
    m.click('#'+sys.argv[2]); m.wait_for_function("document.getElementById('loading').hidden",timeout=150000); m.wait_for_timeout(2500); m.evaluate("FIELD.pause()")
    m.evaluate("n=>{const E=FIELD.rules();for(let i=0;i<n;i++)FIELD.step(0,1);document.getElementById('help').hidden=true}",int(sys.argv[3])*50)
    for i,c in enumerate(sys.argv[4:]):
        m.evaluate("c=>{window.CAM=c;FIELD.look()}",[float(v) for v in c.split(',')]); m.screenshot(path=f'/tmp/ref/{sys.argv[1]}{i}.jpg',type='jpeg',quality=88)
    b.close()
