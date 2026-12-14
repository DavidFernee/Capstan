- Only policies and `authorize` call a policy (David's decision 4 of 14 December 2026,
  CWE-862): a policy may now call another policy directly in its own body, compiled as a copy
  (`$policy$Q`) that every whole-program rule follows like any function a policy calls. Every
  other call stays refused, with a diagnostic that names the rule, in `main`, tests, functions,
  methods, generic instances, interface methods, constant initialisers, route loaders and
  closures (one written in a policy included); naming a policy as a value is refused
  ("policy 'P' is not a value"); a public policy neither calls a policy nor is called by one.
  Stage 0 refuses the same calls and values before generating code (it used to fail only when the
  call ran). Reject tests for each route and an accept test with a chain of policies on a
  sensitive struct, in both backends and stage 0.
