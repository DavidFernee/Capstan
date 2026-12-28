# G1 decision and acceptance ledger

> **Read this first (27 December 2026, proposed).** The text down to "Close-out dispositions" is the
> original ledger of early December and is kept as written. Where it says "G0 HOLD" or "all decisions
> pending", the "Reconciliation" section at the end supersedes it.

Inputs #575–580; CAP-006. Candidate disposition, not approval. G0 HOLD. Existing scalar rules retained; extension proposals cannot silently change v0.1.

| ID | Proposed disposition | Producer / consumer | Acceptance evidence |
|---|---|---|---|
| X01 | Retain exact mathematical JSON integer admission; source lexical grammar distinct; config explicitly specify same policy | CCAM / Frontend, Formal | decimal exponent, negative zero, MIN/MAX, fractional rejection; bounded exact parser proof |
| X02 | Retain dynamic initialization and fuel before dispatch; malformed input rejected before execution | Frontend, CCAM / Native, Formal | zero fuel competing faults, unreachable malformed instruction; step simulation |
| X03 | Retain existing wire profile; reserve platform kind until registry and canonical fields approved | CCAM / Native, launcher | byte-exact records and malformed mutations; no fabricated trap |
| X04 | Defer physical admission outcome mapping to versioned extension; deterministic quota separate | Runtime / CCAM, Native | injected failures vs quota; unchanged logical state |
| X05 | Retain source location sequencing; managed mode requires rooted receiver and post-RHS revalidation | Frontend / Runtime, Native | shrink/replacement RHS, safepoint liveness proof |
| X06 | Separate handle/grant/host capability namespaces; descendant revocation proposed only | Security, Runtime / CCAM | cross-kind forgery denial, monotonic attenuation, retirement |
| X07 | Private launcher result authority; no ordinary source effect on result descriptor | Native / Security, Runtime | denied descriptor mutation and malformed transport tests |
| X08 | Controlled wipe and reset non-disclosure; exclude external kill and uncontrolled host copies | Runtime / Security, Native | reuse, spill and cleanup corpus; wipe refinement |
| X09 | Immutable authenticated checked snapshot or revalidation; no annotation authority | Frontend / CCAM, Security | mutated typed tree, stale binding, contextual sink negatives |
| X10 | Distinct admission, fuel, runtime work and physical budgets; wall deadline external | CCAM, Runtime / Native, Formal | limit exact/one-over, competing fault traces |
| X11 | Defer noninterference claim until attacker observer and permitted declassification approved | Security / Formal, Native | relational proof and explicit public trace/termination scope |
| X12 | Bind exact version and artifact digests through compilation; source maps authenticated separately | Frontend, CCAM / Native, Formal | mismatched digest/profile rejection; reproducible binding |

All decisions pending producer/consumer acknowledgement. For each record reviewer identity, exact baseline, clause diff, accepted profile, vector identifiers, proof boundary and disposition. No CI result constitutes semantic approval. Existing interfaces I06/I07 remain later freeze obligations, not silently accepted by this ledger. No tests or independent review performed. Do not label G1 accepted until prerequisite G0 and approved interface freeze evidence exist.

## Close-out dispositions (23 December 2026)

Re-grounded for the G1 close against `main` 66ea208b and the train 4 stack (1a4204ec); the evidence
is in each contract's "Re-grounding for the G1 close" section. "Resolved" means the contract fixes
the behaviour and evidence exists; it is not acknowledgement, which only David (or an outside
reviewer he engages) gives, in `G1-DECISION-RECORD.md`.

| ID | Disposition | Contract | Evidence at the candidate | Missing (G2) |
|---|---|---|---|---|
| X01 | Resolved by D-G1-1 (keep v0.1's integer reading) | I02, I01 | Decoder document amended 7 December (97c05b6a); MIN-literal vectors for the full language | Every decoder vector (no CCAM JSON decoder exists) |
| X02 | Resolved: initialization and fuel before dispatch, malformed input rejected before execution | I02, I01 | CCAM-SF vectors SF-011, SF-012, SF-015–SF-019 (in memory, not through a decoder) | Decoder-route vectors |
| X03 | Resolved by D-G1-2 (platform kind reserved) | I03 | Decoder vector V04; M17 by inspection. Train 4 adds a second status-only outcome (104), pending decision G1-C4 | M17 as a test |
| X04 | Deferred by D-G1-3 to I04-PA (versioned extension) | I04 | R08, R09, the 101/102 status split, M13 | M11, M12 |
| X05 | Resolved by I04 §4.6 | I04 | Vectors X01–X04; `nx_assign` in `compiler/native.cap` | M17, M18; safepoint-liveness proof (G3) |
| X06 | Resolved by I05 §4.1 (separate namespaces) | I05 | N01–N14, M08 (a rejection), v0.2-M role tests | M01–M07 |
| X07 | Resolved in part by I05 §4.2 | I05, I03 | D01–D03, T01–T02 | M09, M10; the launcher's descriptors against the record's descriptor 3 (I03 R4); decision G1-C5 |
| X08 | Resolved by I05 §4.3 (controlled wipe; external kill excluded) | I05, I04 | W01–W04, v0.2-M wiping vectors, Seachest zeroise check, I04 R13/R14 | M11–M15; W3 met by no backend |
| X09 | Open: snapshot chosen, not built; the code revalidates in part | I01 | `verification/ccam_lowering.cap` refuses a tree changed after checking | The snapshot object (G2); decision G1-C2 |
| X10 | Specified, not implemented (ceilings and budgets written; wall deadline external) | I01, I02, I03, I06, I07 | Import-graph budget vectors (`tests/unit/import_graph_budget.py` and its stage-0 and native forms) | Admission ceilings in a decoder; validator work bound and deadline; CI job timeout |
| X11 | Deferred by D-G1-4: no noninterference claim | I05, I03, I07 | Labels and M-LABEL-01/M-SECRET-01 concern single executions and are not offered as noninterference | Observer model and relational proof (later) |
| X12 | Resolved for artifacts and sources; open for profile, budget and map binding | I07, I06, I01 | The evidence validator refuses a digest mismatch (seen on the real #871 record at train 4); reproducible builds (`native_path_names`, fixpoint, layout S built twice) | Profile, budget, schema and checked-program binding; the #871 instance re-pinned and re-proved (I07 R1) |

By decision G1-C8 (David, 23 December 2026), each part of X07, X09, X10 and X12 that is open above is
a G2 obligation and blocks the G2 gate (`G1-DECISION-RECORD.md` §3 and §6).

## Reconciliation (27 December 2026, proposed)

Added after GPT's second readiness review (finding R3). It records decisions already taken; it takes
none, and it acknowledges nothing.

**G0.** "G0 HOLD" above is superseded: David accepted G0 on 5 December 2026
(`G0-OWNER-ACKNOWLEDGEMENT-AND-SIGNOFF.md`, #875).

**Decisions.** "All decisions pending" above is superseded by these. The canonical table is
`G1-DECISION-RECORD.md` §3a.

| Id | Decision | Bears on | Taken |
|---|---|---|---|
| D-G1-1 | Keep v0.1's integer reading of JSON numbers; a strict profile is a new version | X01; I02 | David, 6 December 2026 |
| D-G1-2 | Reserve the platform record kind until its registry is approved | X03; I03 | David, 6 December 2026 |
| D-G1-3 | Distinguish physical failure from quota in a versioned extension (I04-PA) | X04; I04 | David, 6 December 2026 |
| D-G1-4 | Defer noninterference explicitly | X11; I05 | David, 6 December 2026 |
| D-G1-5 | Keep both source-ceiling layers, the tighter applying | X10; I01 | David, 6 December 2026 |
| D-G1-6 | First frozen target Linux x86-64 SysV static ELF | I06 | David, 6 December 2026; file type static-pie by G1-C6, 23 December 2026 |
| G1-C1 | I01 and I02 were freeze candidates; they freeze with the decision record | I01, I02 | David, 23 December 2026 |
| G1-C2 | The checked boundary is a snapshot only the checker can construct | X09; I01 | David, 23 December 2026 |
| G1-C3 | Reading (ii): the 0..255 rule binds every route that makes a process status; the direct route makes none | I01, I03 | David (by the design principle), 23 December 2026 |
| G1-C4 | The start-up check is a fixed platform prologue; status 104 is a refusal with no record | X03; I03, I05, I06 | David, 23 December 2026 |
| G1-C5 | I03 is the test toolchain's evidence interface; the descriptor clash goes to G2 | X07; I03, I05 | David, 23 December 2026 |
| G1-C6 | Native executables are static-pie; fixed-address output is a recorded gap | I06, I07 | David, 23 December 2026 |
| G1-C7 | I07 freezes the class, not the #871 instance; freshness checked on every change | X12; I07 | David, 23 December 2026 |
| G1-C8 | The open parts of X07, X09, X10 and X12, with the missing vectors above, are G2 obligations that block the G2 gate | X07, X09, X10, X12 | David, 23 December 2026 |
| G1-C9 | Generational collection is inside I04-G | I04 | David, 23 December 2026 |
| G1-C10 | Adopt the heap envelope; its relation to the native limit is a G2 obligation | X04, X10; I04 | David, 23 December 2026 |
| G1-C15 | Restate the envelope by live bytes, live blocks and the size asked for | X04, X10; I04 | David, 28 December 2026 |
| G1-C11 | I05's updated lists are v0.1.0's; `NetAddress` is data | X06; I05 | David, 23 December 2026 |
| G1-C12 | Withdrawn with G1-C3 reading (ii) | I03 | 23 December 2026 |
| G1-C13 | `native_check` is the validator of record; the driver runs it before publishing | I06 | David (by the design principle), 23 December 2026 |

In the close-out table above, X03's "pending decision G1-C4", X07's "decision G1-C5" and X09's
"decision G1-C2" are settled by the rows here.

## Acknowledgements (for David, or an outside reviewer David engages)

Finding R2 asks for a name, a date and evidence for each row. By decision Q1 of 9 December 2026 no
agent may acknowledge. David acknowledged all twelve on 28 December 2026, with the seven contracts, by
the signature that `G1-DECISION-RECORD.md` §4a records; the names below are written from it. It takes
effect when #1428 merges. Acknowledging a row accepts its disposition as it stands, open parts
included: it does not say that an open part is done.

| ID | Disposition | Deferred to, or open part | Producer role: name, date | Consumer roles: name, date | Evidence link |
|---|---|---|---|---|---|
| X01 | Resolved (D-G1-1) | none; decoder vectors are G2 | CCAM: David, 28 December 2026 | Frontend, Formal: David, 28 December 2026 | record §4a |
| X02 | Resolved | none; decoder-route vectors are G2 | Frontend, CCAM: David, 28 December 2026 | Native, Formal: David, 28 December 2026 | record §4a |
| X03 | Resolved (D-G1-2, G1-C4) | none; vector I03 M17 is G2 | CCAM: David, 28 December 2026 | Native, launcher: David, 28 December 2026 | record §4a |
| X04 | Deferred (D-G1-3) | **I04 v0.2.0** (I04-PA) | Runtime: David, 28 December 2026 | CCAM, Native: David, 28 December 2026 | record §4a |
| X05 | Resolved (I04 §4.6) | none; vectors I04 M17 and M18 are G2; liveness proof is G3 | Frontend: David, 28 December 2026 | Runtime, Native: David, 28 December 2026 | record §4a |
| X06 | Resolved (I05 §4.1) | none; vectors I05 M01 to M07 are G2 | Security, Runtime: David, 28 December 2026 | CCAM: David, 28 December 2026 | record §4a |
| X07 | Resolved in part (I05 §4.2) | **G2 blocker**, landing in I03 and I05 v0.2.0 | Native: David, 28 December 2026 | Security, Runtime: David, 28 December 2026 | record §4a |
| X08 | Resolved (I05 §4.3) | none; vectors I05 M11 to M15 are G2 | Runtime: David, 28 December 2026 | Security, Native: David, 28 December 2026 | record §4a |
| X09 | Open: specified, not built (G1-C2) | **G2 blocker**, landing in I01 v0.2.0 | Frontend: David, 28 December 2026 | CCAM, Security: David, 28 December 2026 | record §4a |
| X10 | Open: specified, not implemented | **G2 blocker**, landing in I01, I02, I06 and I07 v0.2.0 | CCAM, Runtime: David, 28 December 2026 | Native, Formal: David, 28 December 2026 | record §4a |
| X11 | Deferred (D-G1-4) | **I05 v0.2.0** (observer model and relational property) | Security: David, 28 December 2026 | Formal, Native: David, 28 December 2026 | record §4a |
| X12 | Resolved for sources and artifacts; open for profile, budget and map | **G2 blocker**, landing in I01 and I07 v0.2.0 | Frontend, CCAM: David, 28 December 2026 | Native, Formal: David, 28 December 2026 | record §4a |
