from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']); m=b.new_page(viewport={'width':1280,'height':820}); m.on('pageerror',lambda e:print('E',e))
    m.goto('http://localhost:8125/index.html'); m.wait_for_timeout(1500); m.screenshot(path='/tmp/ref/m0.png')
    for i,f in enumerate(['c','p','h','a']):
        l=m.locator(f'.menu label[for={f}]')
        if l.count(): l.click(); m.wait_for_timeout(1500); m.screenshot(path=f'/tmp/ref/m{i+1}.png'); m.reload(); m.wait_for_timeout(700); m.evaluate("document.querySelectorAll('.pick').forEach(x=>x.checked=x.defaultChecked)"); m.wait_for_timeout(200)
    print(m.evaluate("[...document.querySelectorAll('.menu label')].map(l=>l.htmlFor)")); b.close()
