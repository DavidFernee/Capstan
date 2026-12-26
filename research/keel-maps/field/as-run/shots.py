import sys
from playwright.sync_api import sync_playwright
# a view of each of several scenes: name button ticks yaw up
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    for spec in sys.argv[2:]:
        name,btn,ticks,key=(spec.split(':')+['0'])[:4]
        m=b.new_page(viewport={'width':1280,'height':720}); m.on('pageerror',lambda e:print('E',e)); m.on('console',lambda c:print('C',c.text[:600]) if c.type=='error' and '404' not in c.text and 'ERR_' not in c.text else None)
        m.goto('http://localhost:8125/index.html'); m.wait_for_timeout(1200)
        m.evaluate("()=>{const k=Object.keys(localStorage)[0],s=JSON.parse(localStorage.getItem(k));s[s.length-19]=0;s[s.length-17]=2;sessionStorage.a=JSON.stringify(s)}"); m.add_init_script("if(sessionStorage.a){localStorage.setItem(Object.keys(localStorage)[0],sessionStorage.a);sessionStorage.removeItem('a')}"); m.reload(); m.locator('.menu label[for=h]').click(); m.wait_for_selector('#depot',timeout=20000); S='#actions li:nth-child(6) button.main' if btn=='ride' else '#'+btn
        m.click(S); m.wait_for_function("document.getElementById('loading').hidden",timeout=150000); m.evaluate("FIELD.pause()")
        for t in ticks.split(','):
            m.evaluate("([n,k])=>{const E=FIELD.rules();const to=E.f_get(10)+n*1000;let q=0;while(E.f_get(10)<to&&E.f_get(1)===0&&q++<60000)FIELD.step(k,1);document.getElementById('help').hidden=true;FIELD.look()}",[int(t),int(key)]); m.screenshot(path=f'/tmp/ref/{sys.argv[1]}-{name}-{t}.jpg',type='jpeg',quality=88); print(name,t,m.evaluate("(()=>{const E=FIELD.rules();return [E.f_get(0),E.f_get(23),E.f_get(50)]})()"))
        m.close()
    b.close()
