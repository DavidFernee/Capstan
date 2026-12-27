"""Puts one display into one script a page can carry: hud.js, the module and its two fonts.   pack.py hud.js hud.wasm heavy.ttf plain.ttf out.js"""
import base64, json, sys
host, wasm, heavy, plain, out = sys.argv[1:6]
b64 = lambda name: base64.b64encode(open(name, 'rb').read()).decode()
data = json.dumps({'wasm': b64(wasm), 'fonts': [b64(heavy), b64(plain)]})
open(out, 'w', encoding='utf-8').write(open(host, encoding='utf-8').read() + f'Hud.carry({data});\n')
