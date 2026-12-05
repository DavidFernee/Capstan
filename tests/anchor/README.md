# Anchor A1 process-adapter contract harness

Run independently of the compiler and without launching a child process:

```sh
python3 -I tests/anchor/process_adapter_contract.py
```

The harness is deliberately test-only. It defines a deterministic reference model
and a fake OS boundary so that process lifecycle and owned-descendant teardown, output
budgets, cancellation, deadlines, restart backoff, JSON-RPC framing/correlation and
stale-diagnostic rules
can be exercised before the native process API exists.

**What passing means:** the reference model and its contract tests are internally
consistent for the listed cases.

**What passing does not mean:** it does not test a production process adapter, a
real kernel process group/job object, real descriptor inheritance, actual OS I/O,
a native Anchor LSP connection, or any security property of an unimplemented
backend. The fake backend never calls `subprocess`, `fork`, `exec`, or shell APIs. Its lifecycle model keeps force-kill request, wait-result observation, and reaping on distinct supervisor turns.

When a production Capstan-native adapter is available, retain these vectors and
run the same semantic cases against an adapter conformance bridge. Do not replace
the reference model with the implementation under test or let the mock become
the only evidence.

The existing compiler LSP parser/server has its own end-to-end protocol and fuzz
tests under `tests/lsp/`; this harness covers Anchor's adapter/supervision contract,
not a second implementation of the compiler's LSP server.

## Candidate contract: Anchor process adapter v1

This is a **proposed contract version**, not an approved or callable Capstan API.
The single proposed process creation and supervision owner is the Capstan
runtime/process service. The platform ABI supplies OS primitives; Anchor selects
fixed compiler profiles and owns LSP policy; Shroud is not a process owner.
The decision, threat model and rejected alternatives are in
`docs/ANCHOR-PROCESS-SUPERVISION.md`. Runtime maintainers must review the public
interface and reconcile it with the capability/effect research in #222 before
the native adapter is implemented.

The public runtime interface needs these conceptual operations, with names and
types subject to upstream review:

* `start(grant, request)` validates an executable identity grant, fixed purpose,
  argv vector, working-directory grant, explicit environment, stdin/stdout/stderr
  endpoints, deadline, stream budgets and descendant containment **before**
  starting; it returns an opaque process handle or a typed error.
* `write_stdin`, `close_stdin` and `read_stdout`/`read_stderr` use bounded,
  nonblocking or deadline-aware endpoints; stdout and stderr stay distinct.
* `cancel(handle)` requests idempotent termination of the owned tree; `wait`
  observes exit status or signal, and `reap` releases the handle and streams.
  Cancellation is not proof of exit. Failed containment or cleanup is an error,
  not successful completion.

No executable is chosen from workspace text or PATH; no shell, private shim,
ambient environment or inherited handles are permitted. The upstream service
must pin and verify executable identity at launch and resolve workspace paths
under directory authority, not trust a string or a prior path check. It must
specify the actual platform guarantee and fail closed where required containment
cannot be provided. None of these native security properties is established by
the fake backend.

### Candidate policy ceilings

These are initial v1 upper bounds for the eventual adapter, not claims that the
runtime enforces them. Tighter limits may be chosen by a profile. Exhaustion is
explicit; exceeding an output budget or receiving an invalid frame terminates
and reaps the server rather than silently accepting a partial result.

| Resource | Candidate maximum |
|---|---:|
| JSON-RPC body / headers / header fields | 16 MiB / 4 KiB / 16 |
| Transport read / JSON nesting / integer digits | 64 KiB / 64 levels / 128 |
| Pending requests / open documents / diagnostics per publication | 256 / 1,000 / 1,000 |
| LSP stdout / stderr per process generation | 64 MiB / 1 MiB |
| CLI stdout / stderr / combined output per invocation | 8 MiB / 8 MiB / 12 MiB |
| In-memory retained CLI output | 64 KiB |
| Process lifetime / termination grace | 1 hour / 250 ms |
| Automatic restarts | 3 per 60 seconds, then circuit open |

Use monotonic deadlines, concurrently drain both streams, count bytes before
discarding, and preserve channel and truncation metadata. Restart only after
the old tree has exited and been reaped; fail its outstanding requests and
perform a fresh initialize and document sync. The reference model exercises
only a 64 KiB combined output limit, a three-restart counter, and a 250 ms grace;
it does not implement the per-channel ceilings, timed restart window or real I/O.

Each frame has exactly one valid Content-Length and at most one Content-Type;
reject unknown, duplicate or malformed framing, invalid UTF-8/JSON, excessive
nesting, oversized bodies and EOF in a partial frame. Correlate requests within
their process generation; late replies and cancelled request IDs are discarded.
For diagnostics retain the compiler's URI, version, range, severity, code,
source and message, together with workspace, process generation and document
open-instance provenance; never present adapter errors as compiler verdicts.
Publish only when provenance is established and the version equals the current
open-buffer version. On close/reopen or restart, discard old publications.
LSP notifications do not themselves carry an open-instance token: a future
bridge must establish this association from protocol ordering or another
reviewed mechanism and reject ambiguous publications, not manufacture proof.
The mock's explicit instance argument models an already established association.

The model's SHA-256 string, directory string and environment checks are not
capability grants or identity verification. Its deterministic fake-child cases
cover timeout, cancellation, crash/restart, output flooding, framing and stale
diagnostics only within the model. A native bridge and Linux/Windows platform
tests remain required for launch races, handle inheritance, stream behavior,
process-tree containment and teardown, and real compiler/LSP integration.
