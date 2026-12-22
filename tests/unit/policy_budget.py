#!/usr/bin/env python3
"""Deciding whether a policy can refuse takes bounded time, and running out of budget is an error,
never acceptance (tests/run.sh, "policy witnesses"). A chain of 40 bool locals, each used twice by
the next, took time doubling with each local (26 s for 24) while every use re-read its definition;
each case here must be decided within the time given (10 s in tests/run.sh: about 0.01 s is
usual, 0.1 s for one that uses up its budget, 1.5 s for 30 that use up the compilation's).

Usage: python3 -I tests/unit/policy_budget.py CAPSTANC PATH [SECONDS]
"""
import subprocess, sys
capstanc, path = sys.argv[1], sys.argv[2]
limit = int(sys.argv[3]) if len(sys.argv) > 3 else 10
n = 40
head = "struct User { int id; }\n"
tail = 'test "denied" { assert_denied P(new User{id: 2}); }\nint main() { return 0; }\n'
chain = "".join("    bool a%d = a%d || a%d;\n" % (i, i - 1, i - 1) for i in range(1, n + 1))
calls = "bool f0(User u) { return false; }\n" + "".join("bool f%d(User u) { return f%d(u) || f%d(u); }\n" % (i, i - 1, i - 1) for i in range(1, n + 1))
cases = [
    ("a chain of bool locals that can refuse", head + "policy P(User u) {\n    bool a0 = u.id == 1;\n" + chain + "    return a%d;\n}\n" % n + tail, 0, None),
    ("a chain of bool locals that cannot refuse", head + "policy P(User u) {\n    bool a0 = u.id == u.id;\n" + chain + "    return a%d;\n}\n" % n + tail, 1, "grants every request whatever its arguments"),
    ("a chain of calls that doubles at each level", head + calls + "policy P(User u) { return f%d(u) || u.id == 1; }\n" % n + tail, 1, "is too complex to show it can refuse"),
    # Review rv23 L2: one budget for the whole compilation, so many policies cannot add up to
    # an unbounded compile time; once it is spent, every policy not yet shown is refused.
    ("30 policies whose tests each use up their own budget", head + calls + "".join(
        'policy P%d(User u) { return f%d(u) || u.id == %d; }\ntest "d%d" { assert_denied P%d(new User{id: 2000}); }\n' % (k, n, k, k, k)
        for k in range(30)) + "int main() { return 0; }\n", 1, "budget of 5000000 evaluation steps was spent"),
]
for name, source, want_code, want_text in cases:
    for flags in ([], ["--release"]):
        with open(path, "w") as fh:
            fh.write(source)
        try:
            r = subprocess.run([capstanc, "check"] + flags + [path], capture_output=True, text=True, timeout=limit)
        except subprocess.TimeoutExpired:
            sys.exit("%s %s: not decided within %d s" % (name, " ".join(flags), limit))
        text = r.stdout + r.stderr
        if r.returncode != want_code or (want_text is not None and want_text not in text):
            sys.exit("%s %s: exit %d, expected %d%s: %s" % (name, " ".join(flags), r.returncode, want_code, " and '%s'" % want_text if want_text else "", text[:300]))
print("pass  policy analysis budget: 40 chained locals or calls, and 30 policies that spend the compilation's budget, decided or refused in time")
