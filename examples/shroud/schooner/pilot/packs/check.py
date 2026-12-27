"""Finds sentences that a language pack has missed.   check.py     (words_test.sh runs it)

Every fixed text in the pilot is either in every pack here, or named in left.txt with why it stays as it is. And a
pack holds nothing the code no longer says. So a new sentence can't be forgotten: this fails until it is in one or the other."""
import pathlib, re, sys
here = pathlib.Path(__file__).parent; pilot = here.parent
TEXT = re.compile(r'"((?:[^"\\]|\\.)*)"')
said = {}
for f in [pilot.parent / 'things.cap', *sorted(pilot.glob('*.cap'))]:
    # What is drawn on the person's own papers is theirs, and drawn in the language it was written in.
    if f.name.endswith('_test.cap') or f.name == 'papers.cap': continue
    for n, line in enumerate(f.read_text(encoding='utf-8').splitlines(), 1):
        if line.lstrip().startswith('//'): continue
        for m in TEXT.finditer(line): said.setdefault(m[1], f'{f.name}:{n}')
left = [l for l in (here / 'left.txt').read_text(encoding='utf-8').splitlines() if l and not l.startswith('#')]
starts = tuple(l[:-1] for l in left if l.endswith('*')); whole = {l for l in left if not l.endswith('*')}
stays = lambda s: s in whole or s.startswith(starts)
bad = [f'left.txt has "{s}", which the code no longer says' for s in sorted(whole) if s not in said]
for pack in sorted(here.glob('??.txt')):
    lines = pack.read_text(encoding='utf-8').splitlines()
    has = {a for a, b in zip(lines, lines[1:]) if b.startswith('= ') and not a.startswith('#')}
    for s, where in said.items():
        # Shapes, numbers, sizes and joins have no words in them.
        if not re.search(r'[A-Za-z]{2}', s) or re.match(r'M -?\d|[0-9A-F]{4}  |[\d.]+ [KM]B$|\{\(i .* KB$', s): continue
        if s not in has and not stays(s): bad.append(f'{pack.name} lacks "{s[:90]}"    {where}')
    bad += [f'{pack.name} has "{s[:90]}", which the code no longer says' for s in sorted(has) if s not in said]
    print(f'{pack.name}: {len(has)} sentences')
if bad: sys.exit('\n'.join(bad))
