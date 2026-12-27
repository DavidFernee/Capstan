"""Puts the house into one page.   pack.py WEB schooner-home.wasm FONTS out.html"""
import base64, json, pathlib, sys
web, wasm, fonts, out = map(pathlib.Path, sys.argv[1:5])
b64 = lambda p: base64.b64encode(p.read_bytes()).decode()
parts = {'wasm': b64(wasm), 'fonts': [b64(fonts / f'{n}-Latin.ttf') for n in ('Figtree-Medium', 'Figtree-Bold')]}
page = (web / 'page.html').read_text(encoding='utf-8')
out.write_text(page.replace('{/*PARTS*/}', json.dumps(parts)).replace('/*HOME*/', (web / 'home.js').read_text(encoding='utf-8')), encoding='utf-8')
