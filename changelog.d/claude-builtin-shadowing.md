- Checker: a struct, function, policy, constant or enum may no longer take a builtin's name
  (`error[CWE-694]`). Before, a declaration such as `bool verify_password(...)` in any module,
  including a dependency, silently replaced the builtin for the whole program. `run` is exempt
  for now, because the candidate native harness uses it as an entry point.
