"""Puts the pilot into one page.   pack.py WEB pilot.wasm FONTS FACES out.html"""
import base64, json, pathlib, sys
web, wasm, fonts, faces, out = map(pathlib.Path, sys.argv[1:6])
b64 = lambda p: base64.b64encode(p.read_bytes()).decode()
parts = {'wasm': b64(wasm), 'faces': b64(faces)} | {k: b64(fonts / f'{n}-Latin.ttf') for k, n in (('sans', 'Figtree-Medium'), ('bold', 'Figtree-Bold'), ('prose', 'Newsreader-Text'), ('code', 'JetBrainsMono-Regular'))}
page = (web / 'page.html').read_text(encoding='utf-8')
out.write_text(page.replace('{/*PARTS*/}', json.dumps(parts)).replace('/*PILOT*/', (web / 'pilot.js').read_text(encoding='utf-8')), encoding='utf-8')
