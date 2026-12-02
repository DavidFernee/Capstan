- Private functions and constants: `private int f(...)` and `private const ...` are visible only in
  the file that declares them (`error[CAP-PRIVATE]` elsewhere). Seachest's boundary: a function or
  constant declared in `lib/seachest/` outside `api.cap` is visible only to Seachest and its tests
  (`error[CWE-284]` elsewhere), and `api.cap`'s internal helpers are private, so programs reach the
  module only through its services, where the self-tests, error state and key handles apply.
