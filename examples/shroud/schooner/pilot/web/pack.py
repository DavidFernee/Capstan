"""Puts the pilot into one page.   pack.py WEB pilot.wasm FONTS FACES LIVING out.html"""
import base64, json, pathlib, sys
web, wasm, fonts, faces, living, out = map(pathlib.Path, sys.argv[1:7])
b64 = lambda p: base64.b64encode(p.read_bytes()).decode()
parts = {'wasm': b64(wasm), 'faces': b64(faces)} | {k: b64(fonts / f'{n}-Latin.ttf') for k, n in (('sans', 'Figtree-Medium'), ('bold', 'Figtree-Bold'), ('prose', 'Newsreader-Text'), ('code', 'JetBrainsMono-Regular'))}
# The four harbours and the lighthouse keeper (6): each one's list, its pictures, and the small one that stands for it.
for k in (0, 1, 2, 3, 6): parts |= {f'list{k}': b64(living / f'{k}.txt'), f'print{k}': b64(living / f'{k}-print.webp')} | {f'plate{k}{n}': b64(living / f'{k}-{n}.webp') for n in range(8) if (living / f'{k}-{n}.webp').exists()}
keep = web.parent / 'keepsakes'; parts |= {f'photo{k}': b64(keep / f'photo-{k}.webp') for k in range(3)}
# The languages that come with it, in the order they are offered.
packs = web.parent / 'packs'; parts |= {'pack-' + p.stem: b64(p) for p in sorted(packs.glob('??.txt'))}
page = (web / 'page.html').read_text(encoding='utf-8')
out.write_text(page.replace('{/*PARTS*/}', json.dumps(parts)).replace('/*PILOT*/', (web / 'pilot.js').read_text(encoding='utf-8')), encoding='utf-8')
