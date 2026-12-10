- `trust()` is an error (CWE-20) under `--release` (David's decision, 8 December 2026); in other
  builds it stays an AUDIT warning. No release build can depend on a reviewer accepting a
  justification. New reject test `release_trust.cap`; SPEC's built-in table and compiler modes
  updated. `tools/fmt.cap` and `lib/hol/e2e_model.cap` still use `trust()` and are therefore
  development builds only.
- A release build needs a witness of refusal for every non-public policy (CWE-863). Whether a
  policy can refuse is undecidable in general, so the rule is not an analysis of its text: under
  `--release` (`check`, `build`, `test`, `native`) the compiler itself evaluates the program's
  `assert_denied` tests and refuses the build unless, for every policy, at least one was
  evaluated and found denied, and none that was evaluated was found granted. Before this,
  `--release` checked only that such a test existed, not that it passed. What the compiler cannot
  evaluate (builtins, maps, string operations, arithmetic that would stop the program, more than
  200,000 steps) is not a witness. Without `--release` the same findings are warnings. The
  compiler's verdicts are compared with the built test programs in `tests/run.sh` ("policy
  witnesses"); new accept test `policy_witness.cap`, reject tests `witness_granted_*.cap` (12) and
  `witness_unevaluated_*.cap` (6).
- In every build, a non-public policy with no such witness that the compiler can show grants every
  request is `error[CWE-863]`, even when it mentions every parameter: `u.id == u.id || d.owner ==
  d.owner`, a condition joined to its opposite, `a <= b || b <= a`, `a == b || a < b || a > b`, a
  `const bool` or a function that only returns true, or branches, loops and reassigned locals that
  all end in true. The same evaluator runs the policy on symbolic arguments for every outcome of
  its comparisons (two operands are one variable with two or three values); locals are computed
  once, so a chain of 24 `bool` locals that took 26 s, and 40 of them, now take 0.01 s. Over 65,536
  outcomes or 1,000,000 steps the policy is refused as too complex: running out of budget is never
  acceptance. Twelve reject tests `policy_tautology_*.cap` and `policy_too_complex.cap`; the
  differential fuzzer `tests/fuzz/witness.py` compares the compiler's evaluation with built test
  programs; SPEC's policy analysis and compiler modes updated.
- Decision (David, 10 December 2026): a policy must be shown able to refuse (the witness-of-refusal
  design of this PR), and access blocks that always grant (for example `read: w.name == w.name;`) are
  fixed in the same change, so an always-granting policy or access block is not expressible.
- Decisions (David, 10 December 2026, afternoon): a `public policy` is refused in release builds (as `trust()` is),
  is allowed only on routes, and always emits an audit note; a policy that can never refuse is an error in
  every build, not only under `--release`.
