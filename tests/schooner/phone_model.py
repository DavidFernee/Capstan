#!/usr/bin/env python3
"""Search for attacks on Schooner's phone exchange (docs/schooner/RFC-schooner-phone-signin.md §4).

This is a search, not a proof: verification/lean/CapstanVerification/PhoneSignin.lean proves the
same properties without the bounds below. This one shows what goes wrong without each step. It explores every run within a fixed bound: one honest machine M
that shows up to two codes, one honest phone P that approves up to two requests, and an attacker who
sees and replaces every message, owns another machine E that P is also paired with, and owns a phone
Q. Cryptography is ideal: a signature needs its key, a sealed answer needs its session key, and
digests never collide. Fields are typed, because every layout has one fixed length.

It checks, in every run:
  O1  M signs P in only if P approved "sign in to M" for the very code M is showing;
  O2  M accepts at most one answer for a code, and one approval signs in at most once;
  O3  when the attacker never saw a code, M takes no answer to it that P did not make for it;
  O6  M opens a site only if P approved opening that very site at M, for that code;
  O5  when P's digits and M's digits are the same, the phone M is adding is P's.
O4 (no run with fewer factors) needs no search: there is no request or message that asks for one.

Then it weakens the exchange, one step at a time, and requires that an attack is found each time. So
a clean result means something.
"""
import itertools, sys

OFFERS, APPROVALS = 2, 2


class Attack(Exception):
    pass


def phone_id(owner, machine, weak):
    return (owner, "one key") if "one phone key for all machines" in weak else (owner, machine)


def key_of(ct, code, weak):
    return (ct, None if "code not in the session key" in weak else code)


def transcript(code, m1, ct, weak):
    return None if "no transcript" in weak else (code, m1, ct)


def statement(code, pid, m1, ct, weak):
    kind, mid, challenge, _secret = code
    about = m1[1] if kind == "open" else None
    if "site left out of every signature and seal" in weak:
        about = None
        m1 = (m1[0], None, None)
    if "no challenge or transcript" in weak:
        challenge, tr = None, None
    else:
        tr = transcript(code, m1, ct, weak)
    if "request not signed" in weak:
        kind, tr = None, None
    if "machine not signed" in weak:
        mid, tr = None, None
    return (kind, mid, pid, challenge, about, tr)


def machine_statement(code, kem, commit, weak=frozenset()):
    if code[0] == "open" and "site left out of every signature and seal" in weak:
        commit = None
    return code[:3] + (kem, commit)


def digits(signed, reveal, weak):
    return (None if "digits without the statement" in weak else signed, reveal)


# A state is a tuple, so it can be remembered:
#   offers    the codes and messages M has shown, in order, with their reveal number
#   open_     the index of the code still open, or None
#   approvals P's approvals: (code, m1, ct, sealed answer)
#   signed_in how many times M has signed P in, per approval
#   deliveries is not kept: acceptance closes the code, and a refused answer changes nothing
def search(weak=frozenset(), seen=True):
    """Explore every run; raise Attack at the first property that fails. Returns the states seen."""
    p_at_m = phone_id("P", "M", weak)
    start = ((), None, (), ())
    stack, known = [start], {start}

    def go(s):
        if s not in known:
            known.add(s)
            stack.append(s)

    while stack:
        offers, open_, approvals, signed_in = stack.pop()

        # M shows a new code, which closes the last one.
        if len(offers) < OFFERS:
            i = len(offers)
            for kind in ("signin", "enrol", "open"):
                code = (kind, "M", "n%d" % i, "s%d" % i)
                commit = {"signin": None, "enrol": "h(r%d)" % i, "open": "site a"}[kind]
                kem = "k%d" % i
                m1 = (kem, commit, ("M signs", machine_statement(code, kem, commit, weak)))
                go((offers + ((code, m1),), i, approvals, signed_in))

        # P approves a request. Its code and message are whatever the attacker can put together, or
        # M's own code from M's screen.
        if len(approvals) < APPROVALS:
            for code, m1 in phone_inputs(offers, seen, weak):
                kind, mid, _c, _s = code
                ct = ("ct", m1[0], "p%d" % len(approvals))
                pid = phone_id("P", mid, weak)
                sig = ("phone signs", pid, statement(code, pid, m1, ct, weak))
                sealed = (key_of(ct, code, weak), m1, (pid, sig))
                go((offers, open_, approvals + ((code, m1, ct, sealed),), signed_in))

        if open_ is None:
            continue
        code, m1 = offers[open_]
        for ct, sealed, source in answers(offers, open_, approvals, weak, seen):
            key, aad, (pid, sig) = sealed
            if ct[1] != m1[0] or key != key_of(ct, code, weak) or (aad != m1 and "site left out of every signature and seal" not in weak):
                continue            # it does not open, and M's state is unchanged
            after = open_ if "code works more than once" in weak else None
            good = sig == ("phone signs", pid, statement(code, pid, m1, ct, weak))
            if source == "attacker" and not seen:
                raise Attack("O3: M opened the attacker's answer to a code nobody else saw")
            if not good:
                go((offers, after, approvals, signed_in))
                continue
            if code[0] in ("signin", "open"):
                if pid != p_at_m:
                    go((offers, after, approvals, signed_in))   # Q, or P's key for E: not enrolled
                    continue
                if not any(a[0] == code for a in approvals):
                    raise Attack("O1: M signed P in without P approving this code")
                if code[0] == "open" and not any(a[0] == code and a[1][1] == m1[1] for a in approvals):
                    raise Attack("O6: M opened a site that P was not shown")
                if code in signed_in:
                    raise Attack("O2: one code signed in twice")
                go((offers, after, approvals, signed_in + (code,)))
            else:
                reveal = "r%d" % open_
                mine = digits(statement(code, pid, m1, ct, frozenset()), reveal, weak)
                for a_code, a_m1, a_ct, a_sealed in approvals:
                    if a_code[0] == "enrol" and a_m1[1] == "h(%s)" % reveal:
                        if digits(statement(a_code, a_sealed[2][0], a_m1, a_ct, frozenset()), reveal, weak) == mine and pid[0] != "P":
                            raise Attack("O5: the digits matched for a phone that is not P's")
                go((offers, after, approvals, signed_in))
    return len(known)


def phone_inputs(offers, seen, weak):
    """Every code and message that P would accept: M's signature is on it, or it names E."""
    for code, m1 in offers:
        yield code, m1
        if code[0] == "open" and "site left out of every signature and seal" in weak:
            yield code, (m1[0], "site b", m1[2])
        if "machine's message not signed" in weak:
            yield code, ("ke",) + m1[1:]
        yield code[:3] + ("sa",), m1    # swapping in a secret of its own needs no knowledge
        if seen:
            for other, _m in offers:
                yield code[:3] + (other[3],), m1
    n = len(offers)
    nonces = ["na"] + ["n%d" % i for i in range(n)]
    secrets = ["sa"] + (["s%d" % i for i in range(n)] if seen else [])
    kems = ["ke"] + ["k%d" % i for i in range(n)]
    for kind, c, s, k in itertools.product(("signin", "enrol", "open"), nonces, secrets, kems):
        commits = {"signin": [None], "enrol": ["h(ra)"] + ["h(r%d)" % i for i in range(n)], "open": ["site a", "site b"]}[kind]
        for commit in commits:
            code = (kind, "E", c, s)
            yield code, (k, commit, ("E signs", machine_statement(code, k, commit)))


def answers(offers, open_, approvals, weak, seen):
    """Every answer the attacker can deliver: P's own, or one it seals itself."""
    signatures = set()
    for code, m1, ct, sealed in approvals:
        yield ct, sealed, "P"
        # The attacker opens an answer made for its own key-establishment key, if it knows the code.
        if m1[0] == "ke" and (seen or code[3] == "sa"):
            signatures.add(sealed[2])
    code, m1 = offers[open_]
    if not seen and "code not in the session key" not in weak:
        return
    ct = ("ct", m1[0], "a")
    q = phone_id("Q", "M", weak)
    signatures.add((q, ("phone signs", q, statement(code, q, m1, ct, weak))))
    # Q's signature under P's name, and P's signature under whatever name it was made for.
    signatures.add((phone_id("P", "M", weak), ("phone signs", q, statement(code, q, m1, ct, weak))))
    for who in signatures:
        yield ct, (key_of(ct, code, weak), m1, who), "attacker"


# Each weaker exchange, whether the attacker reads the codes, and the property it must break. The
# signed statement is guarded twice: without its challenge and transcript, P's signature still cannot
# be taken out of its sealed answer. So those weaknesses are tried together with a second one.
WEAKER = [
    ({"code works more than once"}, True, "O2"),
    ({"machine's message not signed", "no challenge or transcript"}, True, "O1"),
    ({"one phone key for all machines", "machine not signed"}, True, "O1"),
    ({"code not in the session key"}, False, "O3"),
    ({"digits without the statement"}, True, "O5"),
    ({"site left out of every signature and seal"}, True, "O6"),
]


def main():
    try:
        with_code, without = search(seen=True), search(seen=False)
    except Attack as e:
        print("FAIL an attack on the exchange: %s" % e)
        return 1
    missed = []
    for weak, seen, prop in WEAKER:
        name = " + ".join(sorted(weak))
        try:
            search(frozenset(weak), seen)
            missed.append("%s: no attack found" % name)
        except Attack as e:
            if not str(e).startswith(prop):
                missed.append("%s: expected %s, found %s" % (name, prop, e))
    if missed:
        print("FAIL the search misses a known weakness:\n  " + "\n  ".join(missed))
        return 1
    print("no attack in %d states (%d when the attacker reads every code, %d when it reads none); "
          "each of %d weakened exchanges is broken" % (with_code + without, with_code, without, len(WEAKER)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
