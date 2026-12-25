"""Puts a game's page together.

page.py page.html live.js models.txt game.wasm out.html [MARK=file ...] [name:file ...] [beside=folder] [menus-folder build-folder menu ...]

out.html is one file with nothing to fetch. beside=folder also writes the page as a small index.html with everything heavy in files of its own next to it, which
the page asks for once its menu is up: for a server, and for phones. Each MARK=file puts that file where the page says /*MARK*/. The page finds the heavy parts in
PARTS: game.wasm, models.json (small shapes), more.json (the big ones, wanted later), each name:file, and the menus after the first. A part is base 64 in the one
file and its length in bytes in the other."""
import base64, json, os, struct, sys
page, live, models, wasm, out = sys.argv[1:6]
plain = [a for a in sys.argv[6:] if '=' not in a and ':' not in a]
folder = next((a[7:] for a in sys.argv[6:] if a.startswith('beside=')), None)
read = lambda name: open(name, 'rb').read()
text = open(page, encoding='utf-8').read()
marks = {'/*LIVE*/': open(os.path.join(os.path.dirname(live), 'light.js'), encoding='utf-8').read() + open(live, encoding='utf-8').read()}
rows = json.loads('[' + open(models, encoding='utf-8').read().rstrip().rstrip(',') + ']')


def packed(some):
    """Four bytes of length, the list of what there is, then each one's bytes."""
    data = [base64.b64decode(r[4]) for r in some]
    head = json.dumps([[r[0], r[1], r[2], r[3], len(d), r[5] if len(r) > 5 else 0] for r, d in zip(some, data)]).encode()
    return struct.pack('<I', len(head)) + head + b''.join(data)


BIG = 300_000
parts = {'game.wasm': read(wasm), 'models.json': packed([r for r in rows if len(r[4]) < BIG]), 'more.json': packed([r for r in rows if len(r[4]) >= BIG])}
for more in sys.argv[6:]:
    if more.startswith('beside='): continue
    if '=' in more: mark, name = more.split('=', 1); marks[f'/*{mark}*/'] = open(name, encoding='utf-8').read()
    elif ':' in more: name, file = more.split(':', 1); parts[name] = read(file)
if plain:
    # Menus from examples/shroud/menus, and their sounds, in base 64: MENUS.sounds and the first one, which opens the page. The rest are parts.
    web, build, first, others = plain[0], plain[1], plain[2], plain[3:]
    b64 = lambda n: f'{n}:"' + base64.b64encode(read(os.path.join(build, f'menu-{n}.wasm'))).decode() + '"'
    marks['/*MENUS*/'] = ''.join(open(os.path.join(web, n), encoding='utf-8').read() for n in ('sound.js', 'menus.js', 'front.js')) + 'const MENUS={' + b64('sounds') + ',' + b64(first) + '};'
    for n in others: parts[f'menu-{n}.wasm'] = read(os.path.join(build, f'menu-{n}.wasm'))
for mark, body in marks.items():
    if text.count(mark) != 1: sys.exit(f'{page}: {mark} should stand in it once')
    if '</script' in body: sys.exit(f'{mark}: would end the page\'s script early')
    text = text.replace(mark, body)
if text.count('/*PARTS*/') != 1: sys.exit(f'{page}: /*PARTS*/ should stand in it once')
whole = 'const PARTS={' + ','.join(f'"{n}":"{base64.b64encode(b).decode()}"' for n, b in parts.items()) + '};'
open(out, 'w', encoding='utf-8').write(text.replace('/*PARTS*/', whole))
if folder:
    os.makedirs(folder, exist_ok=True)
    # Shapes go as one string of base 64 in JSON: some servers hand plain binary files only to people who are signed in.
    parts = {n: json.dumps(base64.b64encode(b).decode()).encode() if n in ('models.json', 'more.json') else b for n, b in parts.items()}
    for n, b in parts.items(): open(os.path.join(folder, n), 'wb').write(b)
    open(os.path.join(folder, 'index.html'), 'w', encoding='utf-8').write(text.replace('/*PARTS*/', 'const PARTS=' + json.dumps({n: len(b) for n, b in parts.items()}) + ';'))
