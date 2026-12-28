#!/usr/bin/env python3
"""Independent FIFO inventory oracle. No Watch internals or compiler code imported.

Written by GPT (OpenAI) with tests/concurrency_challenge/inventory.cap, and integrated after review;
verify.py says what the challenge does and does not show.
"""
from collections import deque
import argparse
import subprocess
import sys
import time

P = 2147483647
N = CAP = 8

def rng(x):
    return x * 48271 % P

def model(group, steps, seed):
    stock = 4 if steps == 0 else 24
    bins = [stock, stock]
    reservations = {}  # owner -> (origin, quantity)
    mailbox = deque()
    submitted = admitted = full = delivered = dropped = cancelled = refused = accepted = denied = 0
    digest = 1
    events = []
    def log(*values):
        nonlocal digest
        if steps == 0:
            events.append(values)
        for v in values:
            digest = (digest * 65599 + v + 1000003) % P
    def check():
        assert min(bins) >= 0
        assert sum(bins) + sum(q for _, q in reservations.values()) == stock * 2
        assert admitted == delivered + dropped + len(mailbox)
        assert submitted == admitted + full
        assert delivered == accepted + denied
    def post(sender, op, target, q):
        nonlocal submitted, admitted, full
        submitted += 1
        if len(mailbox) == CAP:
            full += 1
            rc = -1
        else:
            mailbox.append((sender, op, target, q))
            admitted += 1
            rc = 0
        log(1, sender, op*100+target*10+q, rc)
    def next_event():
        nonlocal delivered, accepted, denied
        if not mailbox:
            log(4, 0, 0, 0)
            return
        sender, op, target, q = mailbox.popleft()
        delivered += 1
        ok = False
        if sender == target:
            if op in (1, 2):
                bank = op - 1
                if sender not in reservations and 1 <= q <= 4 and bins[bank] >= q:
                    bins[bank] -= q
                    reservations[sender] = (bank, q)
                    ok = True
            elif op in (3, 4) and sender in reservations:
                bank, amount = reservations.pop(sender)
                bins[bank if op == 3 else 1-bank] += amount
                ok = True
        accepted += ok
        denied += not ok
        log(2, sender, op*100+target*10+q, int(ok))
    def cancel(sender):
        nonlocal cancelled, refused, dropped, mailbox
        before = len(mailbox)
        mailbox = deque(m for m in mailbox if m[0] != sender)
        dropped += before - len(mailbox)
        cancelled += 1
        refused += 2
        log(5, sender, before, len(mailbox))
        if sender in reservations:
            bank, q = reservations.pop(sender)
            bins[bank] += q
        log(3, sender, *bins)
    if steps == 0:
        code = group
        for _ in range(4):
            action, code = code % 6, code // 6
            if action == 0: post(0, 1, 0, 4)
            elif action == 1: post(1, 1, 1, 4)
            elif action == 2: next_event()
            elif action == 3: cancel(0)
            elif action == 4: post(1, 4, 1, 1)
            else: post(1, 3, 0, 1)
            check()
    else:
        for _ in range(steps):
            seed = rng(seed)
            sender = seed % N
            seed = rng(seed)
            op = seed % 4 + 1
            seed = rng(seed)
            target = (sender + 1) % N if seed % 11 == 0 else sender
            post(sender, op, target, seed % 4 + 1)
            seed = rng(seed)
            if seed % 64 == 0: cancel(sender)
            if seed % 5 < 3: next_event()
            if seed % 5 == 0: next_event()
            check()
    while mailbox:
        next_event()
        check()
    for i in range(N):
        cancel(i)
        check()
    return ((group, submitted, admitted, full, delivered, dropped, cancelled, refused,
            accepted, denied, *bins, digest), events)

def expected(groups, steps, seed):
    for g in range(groups):
        seed = rng(seed)
        yield model(g, steps, seed)

class ExecutionFailed(AssertionError):
    """The program stopped with a nonzero status or wrote to standard error."""
    def __init__(self, message, returncode, stdout, stderr):
        super().__init__(message)
        self.returncode, self.stdout, self.stderr = returncode, stdout, stderr

class Mismatch(AssertionError):
    """The program ran cleanly but its records or event traces differ from the model's."""

def lines(records):
    """What the program reads: each group's events (exhaustive groups only), then its record."""
    out = []
    for record, events in records:
        out += ["E " + " ".join(map(str, e)) for e in events]
        out.append(" ".join(map(str, record)))
    return "".join(line + "\n" for line in out)

def answers(binary, groups, steps, seed, records, timeout, launch=()):
    """The program's answer to each of these records, "same", "events differ" or "counts differ".

    The program compares: what it computes from its command line it may not print."""
    p = subprocess.run([*launch, binary, str(groups), str(steps), str(seed)], text=True,
                       input=lines(records), capture_output=True, timeout=timeout)
    if p.returncode or p.stderr:
        tail = p.stdout.splitlines()[-1:] or [""]
        raise ExecutionFailed(f"execution failed ({p.returncode}): stderr={p.stderr[:1000]!r} "
                              f"last stdout line={tail[0][:200]!r}", p.returncode, p.stdout, p.stderr)
    got = [line.split(" ", 1) for line in p.stdout.splitlines()]
    if [g[0] for g in got] != [str(g) for g in range(groups)]:
        raise Mismatch(f"expected an answer for each of {groups} groups, got {len(got)}")
    return [g[1] for g in got]

def run(binary, groups, steps, seed, timeout, launch=(), log=print):
    """Runs binary (through the launcher words in launch, if any) and compares it with the model.

    Raises ExecutionFailed or Mismatch (both AssertionError) on any difference."""
    records = list(expected(groups, steps, seed))
    started = time.monotonic()
    got = answers(binary, groups, steps, seed, records, timeout, launch)
    elapsed = time.monotonic() - started
    for group, answer in enumerate(got):
        if answer != "same":
            raise Mismatch(f"group {group}: {answer}")
    actual = [record for record, _events in records]
    sums = [sum(row[i] for row in actual) for i in range(1, 10)]
    names = "submitted admitted full delivered dropped cancelled refused accepted denied".split()
    log(f"PASS groups={groups} steps={steps} seed={seed} elapsed={elapsed:.3f}s")
    log(" ".join(f"{n}={v}" for n, v in zip(names, sums)))
    return actual

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("binary")
    ap.add_argument("--groups", type=int, default=16)
    ap.add_argument("--steps", type=int, default=1000, help="0 = four-action exhaustive schedules")
    ap.add_argument("--seed", type=int, default=173)
    ap.add_argument("--timeout",type=float,default=600)
    a = ap.parse_args()
    try:
        run(a.binary,a.groups,a.steps,a.seed,a.timeout)
    except (AssertionError, ValueError, subprocess.TimeoutExpired) as e:
        print(f"FAIL: {e}", file=sys.stderr)
        sys.exit(1)
