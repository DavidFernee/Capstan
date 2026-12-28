"""Puts the pilot into one page.   pack.py WEB FINE.wasm PLAIN.wasm FONTS FACES LIVING CHECK.wasm TIDY.wasm STD out.html"""
import base64, gzip, json, pathlib, sys
web, fine, plain, fonts, faces, living, check, tidy, std, out = map(pathlib.Path, sys.argv[1:11])
b64 = lambda p: base64.b64encode(p.read_bytes()).decode()
parts = {'fine': b64(fine), 'plain': b64(plain), 'faces': b64(faces)} | {k: b64(fonts / f'{n}-Latin.ttf') for k, n in (('sans', 'Figtree-Medium'), ('bold', 'Figtree-Bold'), ('prose', 'Newsreader-Text'), ('code', 'JetBrainsMono-Regular'))}
# The four harbours and the lighthouse keeper (6): each one's list, its pictures, and the small one that stands for it.
for k in (0, 1, 2, 3, 6): parts |= {f'list{k}': b64(living / f'{k}.txt'), f'print{k}': b64(living / f'{k}-print.webp')} | {f'plate{k}{n}': b64(living / f'{k}-{n}.webp') for n in range(8) if (living / f'{k}-{n}.webp').exists()}
keep = web.parent / 'keepsakes'; parts |= {f'photo{k}': b64(keep / f'photo-{k}.webp') for k in range(3)}
# The compiler, the formatter and the standard library, for Anchor, each made small.
small = lambda b: base64.b64encode(gzip.compress(b, 9, mtime=0)).decode()
parts |= {'check': small(check.read_bytes()), 'tidy': small(tidy.read_bytes()), 'std': small(json.dumps({p.name: p.read_text(encoding='utf-8') for p in sorted(std.glob('*.cap'))}).encode())}
# What a screen's file needs of Shroud: how views are made, and nothing that draws them.
shroud = std.parent / 'shroud'; views = ('geom', 'color', 'view'); parts['shroud'] = small(json.dumps({f'{n}.cap': (shroud / f'{n}.cap').read_text(encoding='utf-8') for n in views} | {'shroud.cap': ''.join(f'import "{n}.cap";\n' for n in views)}).encode())
# The languages that come with it, in the order they are offered.
packs = web.parent / 'packs'; parts |= {'pack-' + p.stem: b64(p) for p in sorted(packs.glob('??.txt'))}
page = (web / 'page.html').read_text(encoding='utf-8')
out.write_text(page.replace('{/*PARTS*/}', json.dumps(parts)).replace('/*PILOT*/', (web / 'pilot.js').read_text(encoding='utf-8').replace('/*ANCHOR*/', (web / 'anchor.js').read_text(encoding='utf-8'))), encoding='utf-8')
