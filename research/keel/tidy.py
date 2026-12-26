#!/usr/bin/env python3
"""Opens out crowded Capstan so that a person can read it: one statement to a line, and no line past 120 characters.

    python3 -I research/keel/tidy.py FILE.cap...          rewrites each file
    python3 -I research/keel/tidy.py --check FILE.cap...  lists the files it would change
    python3 -I research/keel/tidy.py --filter             standard input to standard output, for git (see STYLE.md)

It moves words and never changes them. Before anything is written, the words of the new text are compared with the words of the old, in order,
strings included, and its comments likewise; if either differ the file is left as it was. A line that already fits, with no more than a
little on it, is left alone, since whoever wrote it chose where it breaks. A comment at the end of a crowded line goes above it. Run build/capstanfmt afterwards for spaces and indentation.
"""
import re
import sys

WIDEST = 100        # a line with more on it than this is opened out, not counting spaces, which are the formatter's to add

WORD = re.compile(
    r'(?P<comment>//[^\n]*|/\*.*?\*/)'
    r'|(?P<text>\$?"(?:\\.|[^"\\\n])*")'
    r'|(?P<name>[A-Za-z_][A-Za-z0-9_]*|0x[0-9A-Fa-f_]+|[0-9][0-9_]*)'
    r'|(?P<mark>&&|\|\||==|!=|<=|>=|\+=|-=|\*=|/=|%=|->|=>|<<|\?\?|[^\sA-Za-z0-9_])'
    r'|(?P<gap>\s+)', re.S)


class Unread(Exception):
    pass


def words(text):
    """The text as (kind, word, gap before it)."""
    out, at, gap = [], 0, ''
    while at < len(text):
        m = WORD.match(text, at)
        if not m:
            raise Unread(f'cannot read what is at character {at}')
        at = m.end()
        if m.lastgroup == 'gap':
            gap = m.group()
        else:
            out.append((m.lastgroup, m.group(), gap))
            gap = ''
    return out


def same(a, b):
    """The same words in the same order, and the same comments in the same order."""
    a, b = words(a), words(b)
    return all([w[1] for w in a if (w[0] == 'comment') == c] == [w[1] for w in b if (w[0] == 'comment') == c] for c in (True, False))


def written(ws):
    return ''.join((w[2] if i else '') + w[1] for i, w in enumerate(ws))


def width(ws):
    """How much is on a line, however it is spaced: so that a file already tidied is left as it is."""
    return sum(len(w[1]) for w in ws) + sum(a[0] == 'name' and b[0] == 'name' for a, b in zip(ws, ws[1:]))


def crowded(ws):
    """Is there too much on this line? Either it is long, or it has three statements or more and a block among them."""
    if width([w for w in ws if w[0] != 'comment']) > WIDEST:
        return True
    deep = ends = 0
    for kind, w, _ in ws:
        if kind == 'mark' and w in '([':
            deep += 1
        elif kind == 'mark' and w in ')]':
            deep -= 1
        elif kind == 'mark' and w == ';' and deep == 0:
            ends += 1
    return ends > 2 and width(ws) > 60 and any(w == '{' and not literal(ws, k) for k, (_, w, _) in enumerate(ws))


def partner(ws, i):
    """Where the bracket opened at i closes, or None if not on this line."""
    pairs = {'(': ')', '[': ']', '{': '}'}
    stack = []
    for k in range(i, len(ws)):
        kind, w, _ = ws[k]
        if kind != 'mark':
            continue
        if w in pairs:
            stack.append(pairs[w])
        elif w in ')]}':
            if not stack or stack.pop() != w:
                return None
            if not stack:
                return k
    return None


def literal(ws, i):
    """Is the brace at i that of `new Name{`, rather than of a block?"""
    k = i - 1
    while k >= 0 and (ws[k][0] == 'name' and ws[k][1] != 'new' or ws[k][1] in ('<', '>', ',', '?', '.')):
        k -= 1
    return k >= 0 and ws[k][1] == 'new'


def statements(ws):
    """One crowded line, cut into the pieces that each deserve a line of their own."""
    lines, now, deep, i = [], [], 0, 0

    def end():
        nonlocal now
        if now:
            lines.append(now)
            now = []

    while i < len(ws):
        kind, w, _ = ws[i]
        if kind == 'comment':
            if now or not lines:
                now.append(ws[i])
            else:
                lines[-1].append(ws[i])         # it was said of what came before it on the line
            end()
        elif kind == 'mark' and w in '([':
            deep += 1
            now.append(ws[i])
        elif kind == 'mark' and w in ')]':
            deep -= 1
            now.append(ws[i])
        elif w == '{' and kind == 'mark' and (deep > 0 or literal(ws, i)):
            close = partner(ws, i)
            if close is None:
                now.append(ws[i])
            else:
                now.extend(ws[i:close + 1])
                i = close
        elif w == '{' and kind == 'mark':
            close = partner(ws, i)
            inside = ws[i + 1:close] if close is not None else None
            now.append(ws[i])
            if inside is not None and one_thing(inside) and width(now) + width(inside) < WIDEST - 2:
                now.extend(inside)
                now.append(ws[close])
                i = close
                if not follows_on(ws, i):
                    end()
            else:
                end()
        elif w == '}' and kind == 'mark':
            end()
            now.append(ws[i])
            if not follows_on(ws, i):
                end()
        elif w == ';' and kind == 'mark' and deep == 0:
            now.append(ws[i])
            end()
        else:
            now.append(ws[i])
        i += 1
    end()
    return lines


def one_thing(inside):
    """Is this the inside of a block that says a single thing, with no block in it?"""
    ends = [k for k, (kind, w, _) in enumerate(inside) if kind == 'mark' and w == ';']
    if any(kind == 'comment' for kind, _, _ in inside):
        return False
    if not inside:
        return True
    for k, (kind, w, _) in enumerate(inside):
        if kind == 'mark' and w == '{' and not literal(inside, k):
            return False
    return len(ends) == 0 or ends == [len(inside) - 1]


def follows_on(ws, i):
    return i + 1 < len(ws) and ws[i + 1][1] in ('else', ';', ',', ')', '.')


def folded(ws):
    """One statement that is still too long, broken after a comma or before an `and`, as far out of its brackets as can be."""
    if width(ws) <= WIDEST or len(ws) < 4:
        return [ws]
    best, deep, long_ = None, 0, 0
    for k, (kind, w, gap) in enumerate(ws):
        long_ = width(ws[:k + 1])
        if kind == 'comment':
            break
        if kind == 'mark' and w in '([{':
            deep += 1
        if kind == 'mark' and w in ')]}':
            deep -= 1
        if long_ > WIDEST:
            break
        if 0 < k + 1 < len(ws) and long_ > WIDEST // 3 and ws[k + 1][0] != 'comment':
            after = ws[k + 1][1]
            if w == ',' and kind == 'mark':
                weight = 0
            elif after in ('&&', '||') and ws[k + 1][0] == 'mark':
                weight = 1
            elif w in ('+', '-') and kind == 'mark' and k and (ws[k - 1][0] == 'name' and ws[k - 1][1] != 'return' or ws[k - 1][1] in (')', ']')):
                weight = 4
            else:
                continue
            score = (deep * 10 + weight, -k)
            if best is None or score < best[0]:
                best = (score, k + 1)
    if best is None:
        return [ws]
    return [ws[:best[1]]] + folded(ws[best[1]:])


def tidied(text):
    ws = words(text)
    lines, now = [], []
    for w in ws:
        if '\n' in w[2] and now:
            lines.append((now, now[0][2]))
            now = []
        now.append(w)
    if now:
        lines.append((now, now[0][2]))
    out = []
    for line, gap in lines:
        blank = '\n' if gap.count('\n') > 1 else ''
        margin = gap.rsplit('\n', 1)[-1] if '\n' in gap else gap
        body = written(line)
        said = line[-1] if len(line) > 1 and line[-1][1].startswith('//') else None
        if '\n' in body or line[0][0] == 'comment' or not (crowded(line) or said and width(line) > WIDEST + 40):
            out.append(blank + margin + body)
            continue
        first = True
        if said:                            # what was said of the whole line goes above it
            out.append(blank + margin + said[1])
            line = line[:-1]
            first = False
            if not crowded(line):
                out.append(margin + written(line))
                continue
        for piece in statements(line):
            for part in folded(piece):
                out.append((blank if first else '') + margin + written(part))
                first = False
    return '\n'.join(out) + '\n'


def main(args):
    if args == ['--filter']:
        text = sys.stdin.read()
        try:
            new = tidied(text)
            sys.stdout.write(new if same(text, new) else text)
        except Unread:
            sys.stdout.write(text)
        return 0
    check = args[:1] == ['--check']
    files = args[1:] if check else args
    if not files or any(f.startswith('-') for f in files):
        print(__doc__, file=sys.stderr)
        return 2
    bad = 0
    for name in files:
        with open(name, encoding='utf-8', newline='') as f:
            text = f.read()
        try:
            new = tidied(text)
            if not same(text, new):
                raise Unread('its words would have changed')
        except Unread as why:
            print(f'{name}: left alone: {why}')
            bad = 1
            continue
        if new == text:
            continue
        if check:
            print(name)
            bad = 1
        else:
            with open(name, 'w', encoding='utf-8', newline='') as f:
                f.write(new)
    return bad


sys.exit(main(sys.argv[1:]))
