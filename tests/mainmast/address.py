"""Tries tricky addresses on Mainmast, and checks that it never opens a site other than the one
the URL standard says the address is for.

    python3 -I tests/mainmast/address.py ADDRESS_TRY [HOW_MANY]

The second half needs Node, whose URL class follows the standard: HOW_MANY addresses are made
from pieces that confuse parsers, and wherever Mainmast agrees to open one, the standard must
read the same host, with no name, password or unusual port. Refusing one is never a fault here."""
import json, random, subprocess, sys

GO = {  # what must open, and as what
    'example.com': 'https://example.com/', 'http://example.com/a': 'https://example.com/a', 'HTTPS://Example.COM/A b': None,
    'https://example.com:443/x': 'https://example.com/x', 'https://example.com/../../x': 'https://example.com/x',
    '  https://example.com/a\t/b ': 'https://example.com/a/b', 'https://example.com/@user': 'https://example.com/@user',
    'https://evil.example\\@good.example/': 'https://evil.example/@good.example/',    # as the standard reads it, and the bar shows evil.example
}
NO = {  # what must not, and the reason's number
    'https://paypal.com@evil.example/': 3, 'https://a:b@evil.example': 3,
    'https://example.com:8443/': 4, 'https://2130706433/': 5, 'https://127.0.0.1/': 5, 'https://0x7f.1/': 5, 'https://[::1]/': None,
    'https://p\u0430ypal.com/': 6, 'https://xn--pypal-4ve.com/': 6, 'https://ex\uff41mple.com/': 6, 'https://exa%6dple.com/': None,
    'javascript:alert(1)': 2, 'JaVa\tScript:alert(1)': 2, 'data:text/html,x': 2, 'file:///etc/passwd': 2, 'blob:https://a.example/1': 2, 'view-source:https://a.example': 2, 'mailto:a@b.c': 2,
    'https://': None, '': None, 'https:///': None,
}
LINK = {
    'x': 'https://site.example/a/x', '/x': 'https://site.example/x', '../x': 'https://site.example/x', '?q': 'https://site.example/a/b?q',
    '//other.example/x': 'https://other.example/x', '/\\evil.example/': 'https://evil.example/', 'javascript:x': 'no 2', '#p': 'no 7',
}
def ask(tool, lines):
    r = subprocess.run([tool], input=''.join(l + '\n' for l in lines).encode('utf-8', 'replace'), capture_output=True, timeout=300)
    out = r.stdout.decode().splitlines()
    if r.returncode or len(out) != len(lines): sys.exit(f'{tool} stopped after {len(out)} of {len(lines)}: {r.stderr.decode()[:300]}')
    return out

PIECES = ['https:', 'http:', 'HTTPS:', '//', '/', '\\', '///', '@', ':', '443', '80', ':443', ':8443', 'good.example', 'evil.example', 'a', 'A', '.', '..', '%2e', '%40', '%2f', '%00', '?', '#', ' ', '\t', '1', '127.0.0.1', '0x7f', '08', '[', ']', '::1', 'xn--', '-', '_', '\u0430', '\uff0e', '\u3002', '\u00ad', '\u200b', '\u2100', '\u00df', ';', '&', '=', '~', '|', '^', '<', '"', '*', '+', ',', '!', '$', "'", '(', 'javascript:', 'com']
NODE = '''const o=[];for(const [k,s] of JSON.parse(require("fs").readFileSync(0,"utf8"))){try{const u=k==="l"?new URL(s,"https://site.example/a/b?c#d"):new URL(s);
o.push([u.protocol,u.hostname,u.port,u.username+u.password,u.pathname+u.search])}catch{o.push(null)}}console.log(JSON.stringify(o))'''
def main():
    tool, many = sys.argv[1], int((sys.argv[2:] or ['100000'])[0]); bad = 0
    want = [('t' + k, v) for k, v in GO.items()] + [('t' + k, v if v is None else f'no {v}') for k, v in NO.items()] + [('l' + k, v) for k, v in LINK.items()]
    for (k, w), got in zip(want, ask(tool, [k for k, _ in want])):
        refused = k[0] == 't' and k[1:] in NO
        if (w is not None and got != w) or (refused and not got.startswith('no ')): bad += 1; print(f'{k[1:]!r}: {got}, not {w}')
    dice = random.Random(3)
    made = [(dice.choice('tl'), dice.choice(['', 'https://', 'http://', '//', 'https:', '/']) + ''.join(dice.choices(PIECES, k=dice.randrange(1, 9)))) for _ in range(many)]
    got = ask(tool, [k + s for k, s in made])
    standard = json.loads(subprocess.run(['node', '-e', NODE], input=json.dumps(made).encode(), capture_output=True, check=True).stdout)
    opened = 0
    for (k, s), g, u in zip(made, got, standard):
        if g.startswith('no '): continue
        if k == 't' and u is None: continue                 # typed without https://, which the standard has no reading for
        if k == 't' and u[0] not in ('https:', 'http:'): bad += 1; print(f'{s!r}: opened {g}, but it is {u[0]}'); continue
        opened += 1; host = g[8:].split('/')[0].split('?')[0]
        if u is None or u[1] != host or u[3] or u[2] not in ('', '443' if u and u[0] == 'http:' else ''): bad += 1; print(f'{s!r} ({k}): opened {g}, the standard says {u}') if bad < 30 else None
    print(f'{len(want)} chosen addresses and {many} made ones: {opened} opened where the standard has a reading, {bad} wrong')
    return 1 if bad else 0
if __name__ == '__main__': sys.exit(main())
