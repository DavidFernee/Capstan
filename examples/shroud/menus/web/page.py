"""Puts the three menus in one HTML file with nothing to fetch: page.py web-folder build-folder out.html"""
import base64, os, sys
web, build, out = sys.argv[1:]
text = open(os.path.join(web, 'page.html'), encoding='utf-8').read()
def wasm(name): return base64.b64encode(open(os.path.join(build, f'menu-{name}.wasm'), 'rb').read()).decode()
parts = {'/*MENUS*/': open(os.path.join(web, 'sound.js'), encoding='utf-8').read() + open(os.path.join(web, 'menus.js'), encoding='utf-8').read(), '/*WASM*/': ','.join(f'{n}:"{wasm(n)}"' for n in ('cell', 'map', 'panel', 'sounds'))}
for mark, body in parts.items():
    if text.count(mark) != 1: sys.exit(f'{mark} should stand in the page once')
    if '</script' in body: sys.exit(f'{mark} would end the script early')
    text = text.replace(mark, body)
open(out, 'w', encoding='utf-8').write(text)
