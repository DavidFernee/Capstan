- Only `authorize` evaluates a policy (David's decision 4 of 14 December 2026, as corrected; the
  existing rule clarified, not widened, CWE-862). A call of a policy, which was already refused
  everywhere, now gets a diagnostic that names the rule, and the refusal is tested for each
  route: `main`, tests, functions, methods, generic instances, interface methods, constant
  initialisers, route loaders, closures, and another policy (public or not, in the same file or
  an imported one). Naming a policy as a value is refused with `policy 'P' is not a value`
  (CWE-862; it was `unknown variable`), and calling another file's private policy says "policy",
  not "function". Stage 0 refuses the same calls and values before generating code; it used to
  fail only when the call ran.
- Stage 0 names a policy in its generated program with a prefix no Capstan identifier can have
  (`0pol_`): a function called `pol_CanEdit` was taken for policy `CanEdit`, so `authorize
  CanEdit` ran that function and granted (review of #1138). The conformance section checks stage 0
  against the compiler on such a program, and a new run-time section checks that stage 0 refuses
  every reject test of a policy call or a policy used as a value.
