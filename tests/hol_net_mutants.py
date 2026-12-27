#!/usr/bin/env python3
"""Breaks the network library on purpose, one small change at a time: tools/hol_net_check.py must refuse each.

Every change here lets something sent to this machine read or write outside, overflow, or never finish,
or lets a conversation open before its checks are done. `python3 -I tests/hol_net_mutants.py`.
"""
import importlib.util
import multiprocessing
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, P, T, N, C, S, H, E = ("lib/net/" + f + ".cap" for f in ("wire", "packet", "tcp", "names", "certificate", "tls", "http", "exchange"))
BREAKS = [
    ("a piece compared past the end", W, "if (at > b.len() || part.len() > b.len() - at) { return false; }", "if (at > b.len()) { return false; }"),
    ("a frame too short for its headers", P, 'if (frame.len() < 54) { return net_no_packet("short"); }', ""),
    ("a packet longer than its frame", P, 'if (long > frame.len() - 54) { return net_no_packet("short"); }', ""),
    ("a datagram with no room for its header", P, "p.kind != NET_UDP || p.body.len() < 8", "p.kind != NET_UDP"),
    ("a segment with no room for its header", P, "p.kind != NET_TCP || b.len() < 20", "p.kind != NET_TCP"),
    ("a segment's header longer than the segment", P, "if (begin < 20 || begin > b.len())", "if (begin < 20)"),
    ("a segment's header shorter than any", P, "if (begin < 20 || begin > b.len())", "if (begin > b.len())"),
    ("an option that runs past the header", P, "(flags & NET_SYN) == 0 || begin - at < 4 ||", "(flags & NET_SYN) == 0 ||"),
    ("options that never end", P, "        } else if (option == 1) {\n            at += 1;", "        } else if (option == 1) {\n            at += 0;"),
    ("a neighbour's question that is too short", P, "p.hops != 255 || p.body.len() != 32", "p.hops != 255"),
    ("too much in one segment", P, "!net_segment_sound(s) || s.data.len() > 1216", "!net_segment_sound(s)"),
    ("more said to have arrived than was sent", T, "            news = t.reach;\n", ""),
    ("more kept than there is room for", T, "    if (take > room) { take = room; }\n", ""),
    ("a piece that starts after its end", T, "    if (skip > long) { return; }\n", ""),
    ("more queued than there is room for", T, "t.ending || b.len() > TCP_ROOM - t.out.len()", "t.ending"),
    ("tries with no limit", T, 'if (t.tries >= TCP_TRIES) { net_tcp_over(t, "no answer"); return net_no_segment(); }', ""),
    ("a wait with no limit", T, "        if (t.wait > TCP_WAIT_MOST) { t.wait = TCP_WAIT_MOST; }\n", ""),
    ("a pace with no limit", T, "        if (t.pace > TCP_ROOM) { t.pace = TCP_ROOM; }\n", ""),
    ("a count that goes on for ever", T, 'if (t.done > TCP_LONGEST || t.got > TCP_LONGEST) { net_tcp_over(t, "too much said"); return; }', ""),
    ("a port that is not one", T, "if (here < 1 || here > 65535 ||", "if (here < 1 ||"),
    ("a clock past the end of time", T, 'if (now < 0 || now > TCP_LATEST) { net_tcp_over(t, "no clock"); return; }', ""),
    ("an answer with no room for its head", N, "if (m.len() < 12 || m.len() > 65535)", "if (m.len() > 65535)"),
    ("a record with no room for its head", N, "if (at < 0 || m.len() - at < 10)", "if (at < 0)"),
    ("a record after a name that is wrong", N, "if (at < 0 || m.len() - at < 10)", "if (m.len() - at < 10)"),
    ("a record that runs past the answer", N, 'if (long > m.len() - at) { return net_no_addresses("not an answer"); }', ""),
    ("a name that points outside", N, "if (here + 1 >= m.len()) { return -1; }", ""),
    ("a name longer than any", N, "|| out.len() + long > 253", ""),
    ("a part of a name past the end", N, "if (long > 63 || long >= m.len() - here ||", "if (long > 63 ||"),
    ("an address of the wrong length", N, 'if (long != 16) { return net_no_addresses("not an answer"); }', ""),
    ("a value longer than what holds it", C, "    if (long > end - from) { return der_none(end); }\n", ""),
    ("a length with no room for it", C, "if (long != 130 || end - at < 4)", "if (long != 130)"),
    ("a value with no room for its head", C, "    if (end - at < 2) { return der_none(end); }\n", ""),
    ("a date shorter than one", C, "if (p.kind != DER_SHORT_TIME || p.to - p.from != 13)", "if (p.kind != DER_SHORT_TIME)"),
    ("a number of no bytes", C, "if (from >= to || b.at(from) >= 128)", "if (b.at(from) >= 128)"),
    ("a number longer than its place", C, "    if (long > size) { return false; }\n", ""),
    ("a star longer than the name", C, "if (to - from < 5 || to - from > host.len() + 1)", "if (to - from > host.len() + 1)"),
    ("a name of another length", C, "if (dots < 2 || dot < 1 || host.len() - dot != to - from - 1)", "if (dots < 2 || dot < 1)"),
    ("uses with no bits", C, "bits.to - bits.from < 2 || ", ""),
    ("a signature of no bytes", C, "sign.to != whole.to || sign.from >= sign.to", "sign.to != whole.to"),
    ("a key shorter than its point", C, 'if (key.to - subject.to < size) { return cert_blank("not a certificate"); }', ""),
    ("a hello with no room for its head", S, 'if (m.len() < 44) { tls_refuse(t, "a hello that is wrong"); return; }', ""),
    ("a part of a hello past the end", S, 'if (long > m.len() - at) { tls_refuse(t, "a hello that is wrong"); return; }', ""),
    ("a share with no room for its length", S, "kind != 51 || group > 0 || long < 4", "kind != 51 || group > 0"),
    ("an answer's part past the end", S, 'if (long > m.len() - at) { tls_refuse(t, "an answer that is wrong"); return; }', ""),
    ("a certificate past the end", S, "if (long < 1 || long > m.len() - at - 2)", "if (long < 1)"),
    ("a record with no end", S, 'if (end < 1) { tls_refuse(t, "a record that was changed on the way"); return; }', ""),
    ("a record longer than any", S, "if (want > 16645 || want < t.part.len())", "if (want < t.part.len())"),
    ("a message longer than any", S, 'if (t.talk.len() + b.len() > TLS_MESSAGE) { tls_refuse(t, "too long a message"); return; }', ""),
    ("a conversation with no limit", S, 'if (before.len() + m.len() > TLS_SAID) { tls_refuse(t, "too much said"); return; }', ""),
    ("records that say nothing, for ever", S, 'if (t.idle >= TLS_IDLE) { tls_refuse(t, "too much that says nothing"); return; }', ""),
    ("new keys for ever", S, "!last || t.updates >= TLS_UPDATES", "!last"),
    ("reading a line that never moves on", S, 'if (take < 1) { tls_refuse(t, "an empty record"); return; }', ""),
    ("something kept for the program before the line is open", S, 'if (t.open != 1 || t.turn != 6 || t.talk.len() != 0)', "if (t.talk.len() != 0)"),
    ("open without its certificates", S, "    t.chain = 1;\n    t.turn = 4;", "    t.turn = 4;"),
    ("open without its signature", S, "    t.signed = 1;\n    t.turn = 5;", "    t.turn = 5;"),
    ("open without its Finished", S, "    t.finished = 1;\n    t.turn = 6;", "    t.turn = 6;"),
    ("from the hello straight to the signature", S, "    t.sealed = true;\n    t.turn = 2;", "    t.sealed = true;\n    t.turn = 4;"),
    ("from the certificates straight to the end", S, "    t.chain = 1;\n    t.turn = 4;", "    t.chain = 1;\n    t.turn = 5;"),
    ("open at once", S, "finished: 0, open: 0, sealed", "finished: 0, open: 1, sealed"),
    ("more kept than the program takes", S, 'if (t.inbox.len() + b.len() > 4194304) { tls_refuse(t, "more than the program takes"); return; }', ""),
    ("a line with no limit", H, "if (h.line.len() >= HTTP_LINE || h.head >= HTTP_HEAD)", "if (h.head >= HTTP_HEAD)"),
    ("a body longer than was allowed", H, 'if (take > h.room) { http_wrong(h, "longer than allowed"); return; }', ""),
    ("a piece that never ends", H, 'if (take < 1) { http_wrong(h, "an empty piece"); return; }', ""),
    ("a line with no end", H, 'if (all.len() < 2) { http_wrong(h, "a line that ends wrong"); return; }', ""),
    ("an answer shorter than its first line", H, "if (b.len() < 12 || ", "if ("),
    ("a length of any size", H, "        if (n > 268435456) { return -1; }\n", ""),
    ("a piece of any size", H, '        if (n > 268435456) { http_wrong(h, "longer than allowed"); return; }\n', ""),
    ("answers before the answer, for ever", H, "h.status == 101 || h.early >= 8", "h.status == 101"),
    ("a request sent past its end", E, "net_least(e.say.len(), e.said + EXCHANGE_PIECE)", "e.said + EXCHANGE_PIECE"),
    ("a piece of a request that starts after its end", E, "if (to > e.said) { if (net_tls_say(e.talk, e.say.slice(e.said, to))) { e.said = to; } }", "if (net_tls_say(e.talk, e.say.slice(to, e.said))) { e.said = to; }"),
    ("a request in a state that there is not", E, "    e.phase = 3;", "    e.phase = 4;"),
]


spec = importlib.util.spec_from_file_location("net_check", os.path.join(ROOT, "tools/hol_net_check.py"))
net = importlib.util.module_from_spec(spec)
spec.loader.exec_module(net)
check = net.reader
texts = {f: open(os.path.join(ROOT, f), encoding="utf-8").read() for f in check.FILES}


def refuses(which):
    """(is this change refused, what to say of it)"""
    name, path, old, new = BREAKS[which]
    if old not in texts[path]:
        return False, f"FAIL {name}: the text to change is not there"
    try:
        # The function that was changed first: it is nearly always there that it shows.
        heads = [(m.start(), m.group(1)) for m in re.finditer(r"^(?:export )?(?:Tainted )?[\w<>]+\??\s(\w+)\(", texts[path], re.M)]
        at = texts[path].index(old)
        inside = [n for where, n in heads if where <= at][-1:]
        check.follow(list(dict(texts, **{path: texts[path].replace(old, new, 1)}).items()), inside)
    except check.Refused as e:
        return True, f"refused: {name}: {str(e).splitlines()[0]}"
    return False, f"FAIL {name}: accepted"


def main():
    sys.setrecursionlimit(20000)
    check.follow(list(texts.items()))       # whole, it is accepted
    missed = 0
    with multiprocessing.get_context("fork").Pool(min(4, os.cpu_count() or 1)) as pool:
        said = pool.map(refuses, range(len(BREAKS)))
    for good, text in said:
        missed += not good
        if not good or "-v" in sys.argv:
            print(text)
    print(f"{len(BREAKS) - missed} of {len(BREAKS)} broken network libraries refused")
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main())
