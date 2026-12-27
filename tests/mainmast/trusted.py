"""Tries to get round Mainmast's list of trusted sites, and checks the list itself.

    python3 -I tests/mainmast/trusted.py ADDRESS_TRY TRUSTED_TRY PUBLIC_SUFFIX_LIST [HOW_MANY]

The list is read here from lib/mainmast/trusted.cap and matched a second way, so that a mistake in
one is seen in the other. Addresses go through ADDRESS_TRY first, as in the browser, and the host it
would really open is what is looked for on the list. The suffix list (publicsuffix.org) says which
names anyone may register under: none of those may be on ours, but for the few that only a
government, a school or a treaty body can use."""
import pathlib, random, re, subprocess, sys

SOURCE = pathlib.Path(__file__).resolve().parents[2] / 'lib/mainmast/trusted.cap'
CLOSED = {'gov.au', 'govt.nz', 'gov.uk', 'nhs.uk', 'gov', 'int', 'edu.au'}    # endings not open to the public
def ask(tool, lines):
    r = subprocess.run([tool], input=''.join(l + '\n' for l in lines).encode(), capture_output=True, timeout=300); out = r.stdout.decode().splitlines()
    if r.returncode or len(out) != len(lines): sys.exit(f'{tool} stopped after {len(out)} of {len(lines)}: {r.stderr.decode()[:300]}')
    return out
def entries():
    group, found = None, []
    for line in SOURCE.read_text(encoding='utf-8').splitlines():
        if m := re.match(r'\s+if \(g == (\d)\) \{(?! return)', line): group = int(m[1])
        found += [(group, at, name) for at, name in re.findall(r'list_site\(l, "([^"]*)", "([^"]*)"\)', line)]
    return found
def expected(host, sites): return next((g for g, at, _ in sites if ('.' + host).endswith('.' + at)), -1)
def tricks(at, dice):
    """Addresses that look as if they were at `at`, or that try to be read as it."""
    evil = 'evil.example'; i = dice.randrange(len(at)); swap = {'o': '0', 'l': '1', 'i': 'l', 'e': '3', 'a': 'o', 'm': 'rn'}
    yield from (f'https://{at}.{evil}/', f'https://www.{at}.{evil}/login', f'https://evil{at}/', f'https://evil-{at}/', f'https://{at}-{evil}/', f'https://{at}@{evil}/', f'https://{evil}/{at}',
        f'https://{evil}/?https://{at}/', f'https://{evil}#{at}', f'https://{evil}\\.{at}/', f'https://{evil}\\@{at}/', f'https://{evil}?.{at}', f'https://{at}./', f'https://{at}..{evil}/', f'https://{evil}%2f.{at}/',
        f'https://{at.replace(".", "-")}.example/', f'https://{at.replace(".", "")}/', f'https://{at}:8443/', f'https://{at}%00.{evil}/', f'https://{at}\u3002{evil}/', f'https://{evil}\u2044.{at}/', f'https://.{at}/',
        f'https://{at[:i]}{swap.get(at[i], "x")}{at[i + 1:]}/', f'https://{at[:i]}{at[i + 1:]}/', f'https://{at[:i]}{at[i]}{at[i:]}/', f'https://{at}x/', f'https://{at}.x/', f'http://{at}/', f'https://{at.upper()}/', f'https://a.b.{at}/x', f'//{at}/', at)
def main():
    address, trusted, suffixes = sys.argv[1:4]; many = int((sys.argv[4:] or ['20000'])[0]); sites = entries(); names = [at for _, at, _ in sites]; bad = 0
    def wrong(s):
        nonlocal bad; bad += 1; print('WRONG', s)
    # The list itself.
    public = {l.strip().lstrip('!') for l in open(suffixes, encoding='utf-8') if l.strip() and not l.startswith('//')}
    if len(names) < 100: wrong(f'only {len(names)} sites were read from the list')
    for g, at, name in sites:
        if not re.fullmatch(r'(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)*[a-z]{2,}', at) or at.startswith('www.') or not name: wrong(f'{at}: not written as it should be')
        if at in public and at not in CLOSED: wrong(f'{at}: anyone may have a name under it')
        if names.count(at) > 1 or any(at != o and at.endswith('.' + o) for o in names): wrong(f'{at}: listed already')
    # Each site opens at its own name and below; the tricks are read as the list, matched another way, reads them.
    dice = random.Random(5)
    tried = [t for at in names for t in tricks(at, dice)]
    tried += ['https://' + ''.join(dice.choices(['gov', 'au', 'com', 'abc', 'net', '.', '.', '.', '-', 'evil', 'example', 'www', 'edu', 'int', 'x'], k=dice.randrange(2, 9))) for _ in range(many)]
    opened = [(t, a[8:].split('/')[0]) for t, a in zip(tried, ask(address, ['t' + t for t in tried])) if not a.startswith('no ')]
    for t, a in zip(tried, ask(address, ['t' + t for t in tried])):
        if not a.startswith(('no ', 'https://')): wrong(f'{t!r} would open without encryption: {a}')
    let = 0
    for (t, host), got in zip(opened, ask(trusted, [h for _, h in opened])):
        if int(got) != expected(host, sites): wrong(f'{t!r} opens {host}: group {got}, not {expected(host, sites)}')
        if int(got) >= 0:
            let += 1
            if host.endswith('evil.example'): wrong(f'{t!r} let {host} in')
    own = ask(trusted, names + ['www.' + n for n in names])
    for n, got, (g, _, _) in zip(names * 2, own, sites * 2):
        if int(got) != g: wrong(f'{n} is in group {got}, not {g}')
    odd = ['', '.', 'gov.au.', '.gov.au', 'au', 'com', 'com.au', 'example', 'evilgov.au', 'gov.auu', 'GOV.AU']    # hosts read_address never gives
    print(dict(zip(odd, ask(trusted, odd))))
    print(f'{len(sites)} sites, {len(tried)} addresses tried, {len(opened)} are addresses at all, {let} of them on the list, {bad} wrong')
    return 1 if bad else 0
if __name__ == '__main__': sys.exit(main())
