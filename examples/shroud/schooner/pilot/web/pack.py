"""Puts the pilot into one page.   pack.py WEB pilot.wasm FONTS FACES COVERS PAGES out.html

PAGES is a JSON list of web addresses, one for each game, or an empty string: then the pages are not linked."""
import base64, json, pathlib, sys
web, wasm, fonts, faces, covers = map(pathlib.Path, sys.argv[1:6]); pages, out = sys.argv[6], pathlib.Path(sys.argv[7])
b64 = lambda p: base64.b64encode(p.read_bytes()).decode()
parts = {'wasm': b64(wasm), 'faces': b64(faces), 'covers': b64(covers)} | {k: b64(fonts / f'{n}-Latin.ttf') for k, n in (('sans', 'Figtree-Medium'), ('bold', 'Figtree-Bold'), ('prose', 'Newsreader-Text'))}
parts['pages'] = json.loads(pathlib.Path(pages).read_text()) if pages else []
assert all(p.startswith('https://') for p in parts['pages'])
page = (web / 'page.html').read_text(encoding='utf-8')
out.write_text(page.replace('{/*PARTS*/}', json.dumps(parts)).replace('/*PILOT*/', (web / 'pilot.js').read_text(encoding='utf-8')), encoding='utf-8')
