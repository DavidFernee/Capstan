"""Puts a game's page together: one file with nothing to fetch. page.py page.html live.js models.txt game.wasm out.html [MARK=file ...]

Each MARK=file puts that file where the page says /*MARK*/."""
import base64, os, sys
page, live, models, wasm, out = sys.argv[1:6]
text = open(page, encoding='utf-8').read()
parts = {'/*LIVE*/': open(os.path.join(os.path.dirname(live), 'light.js'), encoding='utf-8').read() + open(live, encoding='utf-8').read(), '/*MODELS*/': 'const BAKED=[\n' + open(models, encoding='utf-8').read() + '];',
         '/*WASM*/': 'const GAME_WASM="' + base64.b64encode(open(wasm, 'rb').read()).decode() + '";'}
for more in sys.argv[6:]:
    mark, name = more.split('=', 1); parts[f'/*{mark}*/'] = open(name, encoding='utf-8').read()
for mark, body in parts.items():
    if text.count(mark) != 1: sys.exit(f'{page}: {mark} should stand in it once')
    if '</script' in body: sys.exit(f'{mark}: would end the page\'s script early')
    text = text.replace(mark, body)
open(out, 'w', encoding='utf-8').write(text)
