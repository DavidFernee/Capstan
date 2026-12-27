"""Puts the television into one page.   pack.py WEB schooner-tv.wasm FONTS COVERS PAGES out.html

PAGES is a JSON list of web addresses, one for each game, or an empty string: then the pages are not linked."""
import base64, json, pathlib, sys
web, wasm, fonts, covers = map(pathlib.Path, sys.argv[1:5]); pages, out = sys.argv[5], pathlib.Path(sys.argv[6])
b64 = lambda p: base64.b64encode(p.read_bytes()).decode()
parts = {'wasm': b64(wasm), 'covers': b64(covers), 'pages': json.loads(pathlib.Path(pages).read_text()) if pages else [], 'fonts': [b64(fonts / f'{n}-Latin.ttf') for n in ('Figtree-Medium', 'Figtree-Bold', 'Newsreader-Text', 'Newsreader-Display')]}
assert all(p.startswith('https://') for p in parts['pages'])
page = (web / 'page.html').read_text(encoding='utf-8')
out.write_text(page.replace('{/*PARTS*/}', json.dumps(parts)).replace('/*TV*/', (web / 'tv.js').read_text(encoding='utf-8')), encoding='utf-8')
