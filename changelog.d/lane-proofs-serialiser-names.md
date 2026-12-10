- **Fixed: the proof serialiser wrote names the independent checker read back differently.** A
  written proof is fields separated by spaces with no escaping, and the checker drops empty fields,
  so a name with a space at either end lost it: the kernel's variables ` x` and `x`, which are
  different, were both read as `x`, and the checker accepted the proof of `( x = x) |- ( x = x)`
  as a proof of `(x = x) |- (x = x)` (a theorem it had derived itself, but not the kernel's
  statement). `lib/hol/serialise.cap` now refuses a proof holding a name that is empty or has a
  space, a control byte or DEL, of any kind (variable, bound variable, type variable, constant,
  type, instantiated type variable, certificate): the output is one `!` line naming it, which the
  checker rejects, and `checkpoint` refuses such a certificate name. No library uses such a name.
  The kernel and the checker are unchanged. Tests: `lib/hol/replay_names_tests.cap`.
