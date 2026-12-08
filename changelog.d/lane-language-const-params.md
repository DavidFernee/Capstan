- Language: constant parameters. A parameter declared `const string` accepts only a string
  literal, a `const`, a join of those, or the caller's own constant parameter
  (`error[CAP-CONST]` otherwise), so a library can write the rule `sql_query()` has for its query
  text. Checked per call, no run-time cost. First step of the sink-types proposal (S5).
