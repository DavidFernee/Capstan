"""Pages made to hurt: each must be read, laid out and drawn within SECONDS, without stopping the program.
   hostile.py [REAL_PAGES_FOLDER]     (needs build/shot; real pages, if given, are also damaged at random)"""
import glob, os, random, struct, subprocess, sys, tempfile, time, zlib
from concurrent.futures import ThreadPoolExecutor
TOP = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); SECONDS = 10
big = 10**30
P = {
 'empty': '', 'one byte': '<', 'nul': '\0' * 5000, 'not text': bytes(range(256)) * 400,
 'deep div': '<div>' * 100000 + 'x', 'deep inline': '<b><i><span>' * 40000 + 'x', 'deep lists': '<ul><li>' * 30000 + 'x', 'deep tables': '<table><tr><td>' * 3000 + 'x',
 'deep flex': '<style>div{display:flex;flex-wrap:wrap}</style>' + '<div>' * 600 + 'x', 'deep grid': '<style>div{display:grid;grid-template-columns:1fr 1fr}</style>' + '<div>' * 600 + 'x',
 'wide flex tree': '<style>div{display:flex}</style>' + ''.join('<div>a' + '<div>b' * 40 + '</div>' * 41 for _ in range(500)),
 'deep positioned': '<style>div{position:absolute;right:0;bottom:0}</style>' + '<div>' * 600 + 'x', 'deep floats': '<style>div{float:left}</style>' + '<div>' * 600 + 'x',
 'inline blocks': '<style>div{display:inline-block}</style>' + '<div>' * 600 + 'x',
 'many floats': '<style>i{float:left;width:7px;height:9px}</style>' + '<i></i>' * 30000, 'many positioned': '<style>i{position:absolute}</style>' + '<i>a</i>' * 50000,
 'huge lengths': f'<style>*{{margin:{big}px;padding:{big}em;border:{big}px solid;width:{big}%;height:-{big}px;font-size:{big}px;line-height:{big};letter-spacing:{big}px;text-indent:-{big}px;border-radius:{big}px}}</style><p>hello <b>there</b><table><td>x</table>',
 'negative': '<style>*{margin:-9999999px;letter-spacing:-9999px;top:-99999999px;position:relative;text-indent:-9999999px;padding:-5px}</style><p>hello <b>there</b><ul><li>x</ul>' * 50,
 'percent tower': '<style>div{width:1000%;padding:100%;margin:100%}</style>' + '<div>' * 500 + 'x', 'em tower': '<style>div{font-size:3em;padding:3em}</style>' + '<div>' * 300 + 'x', 'tiny letters': '<style>div{font-size:.01em}</style><div>' * 3 + 'words ' * 1000,
 'long word': 'W' * 1500000, 'long word nowrap': '<nobr style="white-space:nowrap">' + 'W ' * 700000, 'words': 'a ' * 1500000, 'new lines': '<pre>' + '\n' * 900000, 'breaks': '<br>' * 190000, 'hyphens': '-' * 1000000, 'soft hyphens': '\u00ad' * 500000,
 'right to left': '\u202e' * 10000 + 'moc.elgoog', 'combining': 'a' + '\u0301' * 300000,
 'colspan': '<table>' + '<tr>' + '<td colspan=1000 rowspan=65534>x' * 300 + '</table>', 'rowspans': '<table>' + '<tr><td rowspan=1000>x' * 5000, 'cells': '<table><tr>' + '<td>x' * 90000, 'rows': '<table>' + '<tr><td>x<td>y' * 45000,
 'spans fight': '<table>' + ''.join(f'<tr><td colspan={i % 90 + 1}>word<td rowspan={i % 50}>b' for i in range(4000)),
 'selectors': '<style>' + '* * * * * * * * * *>q,' * 3000 + 'q{color:red}</style>' + '<div><p>' * 1500, 'rules': '<style>' + ''.join(f'.a{i} b{{color:red}}' for i in range(40000)) + '</style>' + '<b class=a1>x</b>' * 3000,
 'nth': '<style>:nth-last-child(7n+3) :nth-child(2n of p){color:red}li:nth-last-of-type(3n+1){color:blue}</style>' + '<li>x' * 40000, 'nots': '<style>' + ':not(' * 3000 + 'a' + ')' * 3000 + '{color:red}</style><p>x',
 'var bomb': '<style>:root{--a0:1px 1px;' + ''.join(f'--a{i}:var(--a{i-1}) var(--a{i-1});' for i in range(1, 60)) + '}p{margin:var(--a59)}</style>' + '<p>x' * 5000, 'var loop': '<style>*{--a:var(--b);--b:var(--a);width:var(--a)}</style>' + '<p>x' * 5000,
 'calc': '<style>p{width:' + 'calc(1px + ' * 5000 + '1px' + ')' * 5000 + ';height:calc(1px*1e30*1e30/0)}</style><p>x', 'braces': '<style>' + '{[(' * 200000, 'media': '<style>' + '@media screen{' * 50000 + 'p{color:red}',
 'tracks': '<style>div{display:grid;grid-template-columns:repeat(999999999,1px);gap:0}</style><div>' + '<p>x' * 5000, 'auto fit': '<style>div{display:grid;grid-template-columns:repeat(auto-fit,minmax(0.001px,1fr))}</style><div>' + '<p>x' * 5000,
 'attributes': '<p ' + ' '.join(f'a{i}=b' for i in range(100000)) + '>x', 'one attribute': '<p title="' + 'x' * 1500000 + '">x', 'entities': '&notit;&amp;&#x110000;&#0;&#xD800;' * 40000, 'comments': '<!--' * 300000, 'doctypes': '<!doctype html>' * 100000,
 'formatting': '<p><b><i><u><s>' * 20000, 'adoption': '<a><p>' * 20000 + '</a>' * 20000, 'foster': '<table>' * 200 + '<b>x' * 20000, 'templates': '<template>' * 50000, 'svg': '<svg><g>' * 50000 + '<foreignObject><p>x', 'selects': '<select>' + '<option>x' * 90000,
 'pictures': '<img width=99999999 height=99999999 alt="' + 'x' * 100000 + '">' + '<img alt=x>' * 30000, 'text areas': '<textarea rows=99999999>' + 'x\n' * 300000, 'list start': '<ol start=99999999999999999999>' + '<li>x' * 9, 'long list': '<ol>' + '<li>x' * 60000,
 'clips': '<style>div{overflow:hidden;height:9px}</style>' + '<div>' * 500 + 'x' + '</div><p>y' * 500, 'hosts': ''.join(f'<img src=https://a{i}.example/>' for i in range(60000)),
}
# Pages with a picture: each is (page, picture), the picture being given for every one the page wants.
def png(w, h, kind=6, rows=None, fault=0):
    part = lambda n, d: struct.pack('>I', len(d)) + n + d + struct.pack('>I', zlib.crc32(n + d) ^ fault)
    wide = {0: 1, 2: 3, 6: 4}[kind]; rows = rows if rows is not None else b''.join(b'\0' + bytes((x * 7 + y * 3) & 255 for x in range(w * wide)) for y in range(h))
    return b'\x89PNG\r\n\x1a\n' + part(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, kind, 0, 0, 0)) + part(b'IDAT', zlib.compress(rows)) + part(b'IEND', b'')
def flat(w, h): return png(w, h, 0, (b'\0' + b'\x55' * w) * h)
small = png(40, 30); photo = flat(3000, 1990); sites = ''.join(f'<img src=/{i} width={i + 1} height={i % 97 + 1}>' for i in range(300))
PICTURES = {
 'one big': ('<img src=/a width=500>', photo), 'too wide': ('<img src=/a>', flat(8193, 2)), 'too many dots': ('<img src=/a>', flat(3000, 2001)), 'says it is huge': ('<img src=/a>', png(2**31 - 1, 2**31 - 1, 0, b'')), 'nought': ('<img src=/a>', png(0, 0, 0, b'')),
 'bomb': ('<img src=/a>', png(100, 100, 0, b'\0' * 60000000)), 'cut': ('<img src=/a>', small[:-40]), 'wrong sums': ('<img src=/a>', png(40, 30, fault=1)), 'not a picture': ('<img src=/a>', b'<svg onload=x>' * 900), 'no bytes': ('<img src=/a>', b''),
 'a hundred big': (''.join(f'<img src=/{i} width={i + 5}>' for i in range(300)), photo), 'one in many sizes': (''.join(f'<img src=/a width={i % 599 + 1}>' for i in range(30000)), photo), 'small in many sizes': (''.join(f'<img src=/a width={i % 599 + 1} height={i % 211}>' for i in range(30000)), small),
 'heaped': ('<style>img{position:absolute;left:0;top:0;width:600px;height:800px;border-radius:50%}</style>' + '<img src=/a>' * 60000, small), 'heaped, little': ('<style>img{position:absolute;left:0;top:0}</style>' + '<img src=/a>' * 60000, small),
 'stretched': ('<img src=/a style="width:99999999px;height:1px"><img src=/a style="width:3px;height:99999999px"><img src=/a style="width:99999999px;height:99999999px;object-fit:cover;border-radius:99999999px">', small),
 'thin': ('<style>img{width:600px;height:700px;object-fit:cover}</style><img src=/a>', flat(8192, 1)), 'thin, fitted': ('<style>img{width:1px;height:700px;object-fit:contain}</style><img src=/a>', flat(1, 8192)),
 'far off': ('<style>img{position:absolute;left:-99999999px;top:-99999999px;width:199999999px;height:199999999px}</style><img src=/a><img src=/a style="object-fit:contain">', small), 'clipped': ('<style>div{overflow:hidden;width:90%;height:90px;border-radius:20px}</style>' + '<div><img src=/a>' * 300, small),
 'every size': ('<style>*{margin:-9px;transform:scale(9)}</style>' + sites, small),
}
def damaged_pictures(count):
    dice = random.Random(9)
    for n in range(count):
        d = bytearray(small)
        for _ in range(dice.randrange(1, 6)): d[dice.randrange(8, len(d))] = dice.randrange(256)
        yield f'damaged picture {n}', ('<img src=/a width=77><img src=/a style="width:50px;height:50px;object-fit:cover">', bytes(d))
def run(name, page):
    picture = None
    if isinstance(page, tuple): page, picture = page
    data = page if isinstance(page, bytes) else page.encode('utf-8', 'surrogatepass')
    with tempfile.TemporaryDirectory() as folder:
        t = time.time()
        try: r = subprocess.run([TOP + '/bin/capstan-launch', TOP + '/build/shot', folder, TOP + '/lib/mainmast/fonts', 'shot', '600', '800', '1', str(len(data))] + ([str(len(picture))] if picture is not None else []), input=data + (picture or b''), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=SECONDS)
        except subprocess.TimeoutExpired: return name, SECONDS, 'too slow'
        out = r.stdout.decode(errors='replace').replace('\n', ' ')
        return name, time.time() - t, '' if r.returncode == 0 and len(os.listdir(folder)) == 2 else f'stopped, {r.returncode}: {out[-160:]}'
def damaged(folder, count):
    dice = random.Random(7); files = sorted(glob.glob(folder + '/**/*.html', recursive=True)); files = [f for f in files if 1000 < os.path.getsize(f) < 200000]
    for n in range(count):
        d = bytearray(open(dice.choice(files), 'rb').read())
        for _ in range(dice.randrange(1, 60)):
            i = dice.randrange(len(d) or 1); j = min(len(d), i + dice.randrange(1, 400)); k = dice.randrange(5)
            if k == 0: del d[i:j]
            if k == 1: d[i:i] = d[dice.randrange(len(d) or 1):][:j - i]
            if k == 2: d[i:i] = dice.choice([b'<table>', b'</p>', b'<style>*{display:flex}</style>', b'<style>p{float:left}</style>', b'"', b'>', b'<select>', b'-->', b'</table>', b'<div style="display:grid">', b'<td>', b'{', b'<svg>'])
            if k == 3 and d: d[i] = dice.randrange(256)
            if k == 4: d[i:j] = bytes(reversed(d[i:j]))
        yield f'damaged {n}', bytes(d)
def main():
    work = list(P.items()) + list(PICTURES.items()) + list(damaged_pictures(100)) + (list(damaged(sys.argv[1], int((sys.argv[2:] or ['300'])[0]))) if len(sys.argv) > 1 else [])
    with ThreadPoolExecutor(os.cpu_count()) as pool: done = list(pool.map(lambda w: run(*w), work))
    bad = [d for d in done if d[2]]
    for name, took, why in bad: print(f'{name}: {why} ({took:.1f} s)')
    slow = sorted(done, key=lambda d: -d[1])[:5]
    print(f'{len(done) - len(bad)} of {len(done)} hostile pages held. Slowest: ' + ', '.join(f'{n} {t:.1f} s' for n, t, _ in slow))
    return 1 if bad else 0
if __name__ == '__main__': sys.exit(main())
