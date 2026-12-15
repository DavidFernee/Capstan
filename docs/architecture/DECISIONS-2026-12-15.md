# Decisions of 15 December 2026

David Fernée made these decisions in his conversation with the Claude review session on
15 December 2026 (times are Melbourne, UTC+11). Each is recorded here in the same turn.

1. **Merge #1143 now; close the storing-helper gap in an immediate follow-up** (09:02). The
   follow-up is #1155, stacked on #1143.
2. **The review session may reduce the native compiler's peak heap** (10:54), keeping the
   64 MiB self-compilation budget (N5).
3. **The 64 MiB N5 budget stays for now** (13:09). The production ceiling is decided after the
   native compiler's heap profile is measured. The proposal is a reviewed ceiling with headroom,
   plus a per-pull-request check against regressions.
4. **ASLR and DEP are mandatory** (13:32): "Capstan cannot run without ASLR or DEP, nor any
   compiled programs." This applies to the toolchain and to every program it compiles, on every
   supported platform. Enforcement makes running without them inexpressible: a program never
   runs with address-space randomisation turned off or with any memory both writable and
   executable.
   - The ASLR-off runs used earlier to diagnose the generational heap-limit flake were
     diagnostic only. Under this decision such a run is refused at start-up.
5. **A library without DEP can never be called by a Capstan executable** (13:34). No library
   that asks for an executable stack or has a writable and executable segment is loaded, linked
   or called. This covers the system libraries a program is linked against now, and any library
   loading the language gains later.
6. **Full randomisation or no Capstan** (13:59). On Linux, `/proc/sys/kernel/randomize_va_space`
   must be 2. At 1 the heap is not randomised, so a program refuses to run there, as it does at 0.
13. **Exact executed-instruction counting** (22:01). Valgrind's instruction count is lost under
    decision 12, and it is not given up: the native backend gains an instrumented build that
    counts every executed instruction of the program's own code exactly, with ASLR and DEP on and
    no writable-and-executable memory. Benchmark instruction counts are gated with limits that
    may only go down. Whether the C backend can be counted exactly is assessed separately.
14. **lldb without pre-opened directories** (22:03). Under lldb, `capstan debug` cannot pass
    the launcher's pre-opened directories, so the program gets none. That fails closed and is
    accepted, with a message saying so.
15. **macOS debug builds may be debugged** (22:03). Debug builds made by `capstan debug`, and
    only those, carry the `com.apple.security.get-task-allow` entitlement, so that lldb can
    attach to a program signed with the hardened runtime. `capstan build` never adds it.
16. **The merge train stays a hand-run tool** (22:39). This replaces decision 7: the GitHub
    Action (#1164) and its cache hardening (#1174) are closed, with their branches kept. No token,
    environment or variable is created. The approval fix (#1169) goes ahead, because hand runs use
    it too.
