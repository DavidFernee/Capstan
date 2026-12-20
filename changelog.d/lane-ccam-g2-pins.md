- CCAM v0.2-M amendment 1, G2-4c (Q-M1 decided, option C): modules are authenticated by content.
  A module name is the source file's identity (a path, or `seachest:<file>`). Reserved modules
  (`seachest:*`, `lib/*` and every module the compiler pins as privileged) validate only when the
  program's canonical fragment for them has exactly the pinned digest, which
  `tools/privileged_table.py` writes into `build/ccam_pins.cap` in the same run as
  `build/privileged_table.cap`; the production table pins none until the lowering exists, so every
  reserved module is refused (`module_not_pinned`, `module_pin_mismatch`). The canonical fragment
  is specified in `CCAM-V02-VALIDATOR.md` §2b and reproduced by an independent Python encoder.
  `tests/ccam_m.sh` adds the pins to every validator run, and a validator built without them does
  not compile. A production-boundary test keeps every production module from building or loading
  a v0.2-M document (layer 1), and the migration plan makes that an acceptance condition of step
  2.1. Lands with G2-4a (#1131) and G2-4b (#1132), none alone.
  After review: pinned code depends only on pinned code (calls, types, policies, grants) and reads
  no constant; protected functions for a pinned policy and readers of a pinned sensitive record
  live in that module; the test toolchain has its own pins, the only ones that admit test
  functions; and the production-boundary test follows imports from every production program the
  Makefile builds.
  After the independent review of the stack: the canonical fragment encodes each declaration's
  `exported` flag, so a pin also fixes what a reserved module lets others call and name (the
  vector pins are regenerated for it); init is never in a reserved module (`reserved_init`), since
  its `init_global` indices point into the unpinned globals record; and vectors show a program
  refused a pinned library's private function and type and Seachest's internals, and admitted
  their exported ones (Seachest's vectors move here from the G2-4a file, now that `seachest:`
  modules are reserved).
  After the re-review: the test toolchain admits Seachest's test services to `test` functions
  only, and the production validator to none (N1); no constant is declared by a reserved module
  and the globals record is in none (`reserved_constant`, N2); the `seachest:api.cap` vector pin
  is regenerated for its new test services.
