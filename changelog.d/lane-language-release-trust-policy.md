- `trust()` is an error (CWE-20) under `--release` (David's decision, 8 December 2026); in other
  builds it stays an AUDIT warning. No release build can depend on a reviewer accepting a
  justification. New reject test `release_trust.cap`; SPEC's built-in table and compiler modes
  updated. `tools/fmt.cap` and `lib/hol/e2e_model.cap` still use `trust()` and are therefore
  development builds only.
- Every build needs a witness of refusal for every non-public policy (CWE-863). Whether a policy
  can refuse is undecidable in general, so the rule is not an analysis of its text: in every
  build (`check`, `build`, `test`, `native`, with or without `--release`, and the language
  server) the compiler itself evaluates the program's `assert_denied` tests and refuses the
  program unless, for every policy, at least one was evaluated and found denied, and none that
  was evaluated was found granted. Before this, `--release` checked only that such a test
  existed, not that it passed, and other builds checked nothing. What the compiler cannot
  evaluate (builtins, maps, string operations, arithmetic that would stop the program, more than
  200,000 steps) is not a witness. The compiler's verdicts are compared with the built test
  programs in `tests/run.sh` ("policy witnesses"), with each policy rewritten as a function
  (`tests/fuzz/policy_functions.py`) where the compiler refuses the file; new accept tests
  `policy_witness.cap` and `policy_witness_order.cap`, reject tests `witness_granted_*.cap` (12)
  and `witness_unevaluated_*.cap` (6). A policy with no denial test at all (CAP-TEST) is an error
  in every build too.
- A non-public policy with no such witness that the compiler can show grants every request is
  `error[CWE-863]`, even when it mentions every parameter: `u.id == u.id || d.owner == d.owner`,
  a condition joined to its opposite, `a <= b || b <= a`, `a == b || a < b || a > b`, `x + 1 >
  x`, a `const bool` or a function that only returns true, or branches, loops and reassigned
  locals that all end in true. The same evaluator runs the policy on symbolic arguments for every
  outcome of its comparisons (two operands are one variable with two or three values; an int at
  a constant offset is that value moved); locals are computed once, so a chain of 24 `bool`
  locals that took 26 s, and 40 of them, now take 0.01 s. Over 65,536 outcomes or 250,000 steps
  the policy is refused as too complex: running out of budget is never acceptance. Thirteen
  reject tests `policy_tautology_*.cap` and `policy_too_complex.cap`; the differential fuzzer
  `tests/fuzz/witness.py` compares the compiler's evaluation with built test programs, now also
  with constants initialised through functions; SPEC's policy analysis and compiler modes updated.
- All of that evaluation shares one budget of 5,000,000 steps per compilation (review rv23 L2), so
  many policies cannot add up to an unbounded compile time or an unresponsive language server;
  once it is spent every policy and access clause not yet shown to refuse is an error. Only tests
  that contain a policy assertion are evaluated.
- Access blocks must be able to refuse (CWE-863, every build; review rv23 B2): `read: w.name ==
  w.name;`, `write: true;` and `delete: n.owner == n.owner || w.name != w.name;` compiled. An
  access block has no tests, so the compiler finds the witness itself: it runs each condition on
  symbolic arguments for every outcome of its comparisons and, for an outcome that refuses,
  constructs a request with those outcomes (ints from the comparisons' difference constraints,
  strings and enums from their equalities, map entries as chosen) and evaluates the condition on
  it concretely; a refusal there is the witness. A condition true in every outcome is refused as
  granting every request, one with no constructible refusing request as not shown to refuse. A
  literal `true` has no meaning of its own (a struct anyone may act on is not sensitive), so it is
  refused like any other. Reject tests `access_tautology_*.cap` (5) and `access_unshown_*.cap` (2),
  accept test `access_witness.cap`; docs/SPEC.md and AUTHORISATION-SPECS updated.
- A `public policy` is allowed only on routes: naming one in `authorize`, `assert_denied`,
  `assert_granted` or `protected(...)`, or declaring one no route names, is `error[CWE-862]`; it is
  refused under `--release` (CWE-862), and every public policy gets an audit note
  (`warning[AUDIT]`, not made an error by `--strict`). `verification/ccam_heap.cap` used an
  always-granting public policy to bind a grant to an arena's identity; its identity now has a
  `live` flag, the policy refuses a dead identity, and a test shows it (the cross-arena checks are
  unchanged). `tests/accept/security.cap` and `tests/runtime/range_call_from_policy.cap` use
  policies that can refuse; reject tests `public_policy_*.cap` (3) and `release_public_policy.cap`.
- The witness evaluator now agrees with generated code where the order of evaluation shows (review
  rv23): it runs after the check that no constant initialiser reads a constant before it has a
  value (CWE-457, #1041), which refuses the reproducer of B1 (`int f() { return B + 1; } const int
  A = f(); const int B = 1 + 1;`), through a function, a method, a generic and a closure kept in a
  constant (reject tests `witness_const_through_*.cap`); and an assignment evaluates the target's
  receiver, then the old value of a compound assignment, then the right-hand side (L1).
- Review rv31: tests are evaluated concretely even after an access block's clauses or a policy
  were run symbolically (a test loop of more than 64 turns stopped and the policy was refused;
  accept test `policy_witness_after_access.cap`); the search for uses of public policies refuses
  code nested too deeply to search instead of skipping it; an enum value's payload in an access
  condition is held to the access logic like the rest of the condition.
- Decision (David, 10 December 2026): a policy must be shown able to refuse (the witness-of-refusal
  design of this PR), and access blocks that always grant (for example `read: w.name == w.name;`) are
  fixed in the same change, so an always-granting policy or access block is not expressible.
- Decisions (David, 10 December 2026, afternoon): a `public policy` is refused in release builds (as `trust()` is),
  is allowed only on routes, and always emits an audit note; a policy that can never refuse is an error in
  every build, not only under `--release`.
