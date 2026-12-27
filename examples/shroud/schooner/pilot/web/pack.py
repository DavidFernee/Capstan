"""Puts the pilot into one page.   pack.py WEB FINE.wasm PLAIN.wasm FONTS FACES LIVING SITES PAGEFONTS out.html"""
import base64, json, pathlib, sys
web, fine, plain, fonts, faces, living, sites, page_fonts, out = map(pathlib.Path, sys.argv[1:10])
b64 = lambda p: base64.b64encode(p.read_bytes()).decode()
parts = {'fine': b64(fine), 'plain': b64(plain), 'faces': b64(faces)} | {k: b64(fonts / f'{n}-Latin.ttf') for k, n in (('sans', 'Figtree-Medium'), ('bold', 'Figtree-Bold'), ('prose', 'Newsreader-Text'))}
# The four harbours and the lighthouse keeper (6): each one's list, its pictures, and the small one that stands for it.
for k in (0, 1, 2, 3, 6): parts |= {f'list{k}': b64(living / f'{k}.txt'), f'print{k}': b64(living / f'{k}-print.webp')} | {f'plate{k}{n}': b64(living / f'{k}-{n}.webp') for n in range(8) if (living / f'{k}-{n}.webp').exists()}
for k, n in enumerate(('Sans', 'Bold', 'Serif', 'SerifBold', 'Italic', 'Mono')): parts[f'page{k}'] = b64(page_fonts / f'Page-{n}.ttf')
# The pages Mainmast can open: a folder for each site, named as the site is.
pages = {f'https://{f.relative_to(sites).as_posix()}': f.read_text(encoding='utf-8') for f in sorted(sites.rglob('*')) if f.suffix in ('.html', '.css', '.page')}
pages = {k.removesuffix('.page').removesuffix('/index') + ('/' if k.endswith('/index.page') else ''): v for k, v in pages.items()}
keep = web.parent / 'keepsakes'; parts |= {f'photo{k}': b64(keep / f'photo-{k}.webp') for k in range(3)}
# Their pictures, as bytes.
# A site with one page and no front page shows that page as its front.
for d in sites.iterdir():
    own = list(d.glob('*.page'))
    if d.is_dir() and len(own) == 1 and own[0].stem != 'index': pages[f'https://{d.name}/'] = own[0].read_text(encoding='utf-8')
pages |= {f'https://{f.relative_to(sites).as_posix()}': [b64(f)] for f in sorted(sites.rglob('*')) if f.suffix in ('.png', '.jpg', '.gif')}
page = (web / 'page.html').read_text(encoding='utf-8')
out.write_text(page.replace('{/*PARTS*/}', json.dumps(parts)).replace('{/*PAGES*/}', json.dumps(pages).replace('</', '<\\/').replace('<!--', '<\\u0021--')).replace('/*PILOT*/', (web / 'pilot.js').read_text(encoding='utf-8')), encoding='utf-8')
