"""Puts the pilot into one page.   pack.py WEB pilot.wasm FONTS FACES LIVING COVERS PAGES out.html

PAGES is a JSON list of web addresses, one for each game, or an empty string: then the pages are not linked."""
import base64, json, pathlib, sys
web, wasm, fonts, faces, living, covers = map(pathlib.Path, sys.argv[1:7]); pages, out = sys.argv[7], pathlib.Path(sys.argv[8])
b64 = lambda p: base64.b64encode(p.read_bytes()).decode()
parts = {'wasm': b64(wasm), 'faces': b64(faces), 'covers': b64(covers)} | {k: b64(fonts / f'{n}-Latin.ttf') for k, n in (('sans', 'Figtree-Medium'), ('bold', 'Figtree-Bold'), ('prose', 'Newsreader-Text'))}
# The four harbours: each one's list, its pictures, and the small one that stands for it.
for k in range(4): parts |= {f'list{k}': b64(living / f'{k}.txt'), f'print{k}': b64(living / f'{k}-print.webp')} | {f'plate{k}{n}': b64(living / f'{k}-{n}.webp') for n in range(4)}
parts['pages'] = json.loads(pathlib.Path(pages).read_text()) if pages else []
assert all(p.startswith('https://') for p in parts['pages'])
page = (web / 'page.html').read_text(encoding='utf-8')
out.write_text(page.replace('{/*PARTS*/}', json.dumps(parts)).replace('/*PILOT*/', (web / 'pilot.js').read_text(encoding='utf-8')), encoding='utf-8')
