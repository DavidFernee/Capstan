# RFC: Schooner Memory and Resource Accounting

**Status:** decisions MR-D1 to MR-D6 approved by David (7 December 2026); nothing here is implemented or proved
**Date:** 2026-12-07
**Programme:** Schooner
**Suite position:** RFC 4 of the Schooner suite ([attack-class closure](RFC-schooner-attack-class-closure.md) §8)
**Builds on:** [kernel core](RFC-schooner-kernel-core.md) (typed memory, no kernel heap, scheduling
contexts), [architecture](ARCHITECTURE.md) §6 (resource contract), [S0](S0-SECURITY-THEOREM.md) P-BUD,
[research agenda](RESEARCH-AGENDA.md) R2, reference model `verification/schooner_budget.cap`

## 1. Summary

The kernel core makes the kernel itself impossible to exhaust: it has no heap, and every kernel object
is paid for by whoever created it. This RFC carries the same rule up through every service in
Schooner, so that **no domain can make any other domain, or the system, run out of anything**, and so
that nothing is ever duplicated, leaked or silently reset.

It is the design behind the denial-of-service mechanisms David approved (DS5 fair shares, D3
exhaustion by a sender closed by construction) and behind S0's resource-conservation predicate P-BUD.

## 2. The rule in one sentence

**Whoever causes work pays for it, from a budget they were given, and a budget can only be split,
never copied or refilled from nowhere.**

Four consequences:

1. **Linear budgets.** Splitting a budget moves units from parent to child. The total never grows.
   (P-BUD: balances plus spent equal the root total, for every resource kind.)
2. **No reset by nesting.** A child cannot exceed or reset its parent's limit by creating children of
   its own (architecture §6).
3. **Clients pay for service work.** When a service does work for a client, the client's budget pays,
   not the service's. A client that sends a million requests spends its own budget a million times;
   the service and its other clients are untouched.
4. **Everything is accounted.** Every resource-bearing interface declares its unit, maximum, owner,
   admission point, commit and rollback, release condition and exhaustion result (architecture §6).

## 3. Resource kinds

| Resource | Unit | Held as | Enforced by |
|---|---|---|---|
| Physical memory | bytes, in Untyped regions | Untyped capability | Kernel (retype, KC-D1) |
| Kernel objects | bytes of Untyped retyped | the objects' capabilities | Kernel |
| Capability slots | slots | CNode capability | Kernel |
| CPU time | budget per period, per scheduling context; fixed slice per domain | SchedContext capability; domain schedule | Kernel (KC-D4) |
| Shared-window memory | frames | Frame capabilities | Kernel |
| Device and DMA buffers | frames in an IOSpace | IOSpace and Frame capabilities | Kernel and IOMMU (with A9) |
| Interrupts | lines | IRQHandler capability | Kernel |
| Storage | bytes and objects | quota capability from the storage service | Storage service |
| Network | per-endpoint queue slots, bytes per period, connections per destination | quota capability from the network service | Network service (DS5, DS10, DS11) |
| Display and input | surfaces, frame rate | quota capability from the Shroud service | Shroud service |
| Parsing work | steps, bytes, output size | fixed budget per decode | Decoder domain (C-PARSE) |

The first seven are enforced by the kernel's own mechanisms; the rest by user-level services, each of
which receives its resources the same way and applies the same rule to its clients.

## 4. Memory

### 4.1 No overcommit, no out-of-memory killer

Every byte a domain can use is backed by Untyped memory it holds before it uses it. There is no
overcommit, so there is never a moment when the system has promised more memory than it has, and
therefore **no out-of-memory killer** choosing a victim. A domain that wants more memory asks its
supervisor, which grants it from its own budget or refuses. A refusal is an ordinary error the
domain handles; nothing else is affected.

### 4.1a Every program has a fixed memory budget, known in advance

Every program starts with a fixed memory budget and can never draw more (David, 7 December 2026).
The budget is set before the program runs, in one of two ways:

1. **Computed.** Where a program's code has no unbounded recursion and no allocation whose size
   depends on unbounded input, the Capstan compiler computes a worst-case memory bound, as tools for
   safety-critical avionics software do. The budget is that bound. The approach follows the
   dimensioned resource contract in the
   [compositional resource analysis survey](../research/COMPOSITIONAL-RESOURCE-ANALYSIS-SURVEY.md).
2. **Declared.** Where no bound can be computed (a program whose memory depends on the size of the
   document it opens, say), the program declares its maximum in its manifest. Testing checks the
   declaration against measured peak use, and a declaration below measured use fails the build.

At run time the budget is a hard limit. An allocation that would exceed it is refused, and the
refusal is an ordinary error the program must handle: Capstan's types require it, so it cannot be
ignored. Nothing crashes and nothing outside the program is affected. A program may ask its supervisor
for more, which the supervisor grants from its own budget or refuses (§4.1); the manifest can say
whether a program is allowed to ask at all.

### 4.2 The memory service

The root task passes most Untyped memory to a user-level memory service, which hands sub-budgets to
supervisors according to the declarative configuration (A6). The memory service holds no authority
over memory it has granted: once a supervisor holds an Untyped capability, only revocation (the
kernel core's `Revoke`) takes it back.

### 4.3 Reclamation

When a domain ends, or its supervisor withdraws a budget:

1. The supervisor revokes the domain's capabilities (`Revoke` on the objects, or `RevokeChildren` on
   the Untyped it granted).
2. The kernel's quiescence rule (P-QUI) ensures no mapping, in-flight operation or device reference
   remains.
3. The memory is retyped, which zeroes it, and returns to the supervisor's budget.

Nothing is reclaimed early and nothing is lost: what the domain held goes back to exactly the budget
it came from. Memory that held classified data is zeroed by the same retype before anyone else can
use it.

### 4.4 No swap at first

Schooner does not page memory to storage in its first versions. Swap would put a second copy of
memory contents, including secrets, on a device, and make memory availability depend on storage.
If swap is added later, it is encrypted with a per-boot key held only in memory, and charged to the
swapping domain's storage budget.

## 5. CPU time

- Each domain has a fixed slice in the static domain schedule (KC-D4), so no domain's load changes
  another's time.
- Within a domain, each thread runs on a scheduling context: a budget per period. A thread that uses
  its budget waits for replenishment.
- **Lending along a call.** A passive service runs on its caller's scheduling context, so the caller
  pays for the work it requested (rule 3). Lending is bounded by the caller's own budget and never
  crosses a domain boundary.
- **Work units and wall-clock time are separate.** Deterministic work (Capstan's fuel, decoder step
  counts) is accounted in steps; deadlines and periods in time. A service may refuse a request that
  would exceed either.

## 6. Paying for service work

Every request to a service that consumes service-side resources carries, or is bound to, a budget
from the client:

| Service | What the client provides |
|---|---|
| Storage | a storage quota capability; files the client creates count against it |
| Network | an endpoint budget: queue slots, bytes per period, connections per destination |
| Shroud | surfaces and frame rate within the session's display budget |
| Decoders | a fixed decode budget per request |
| Any service that keeps per-client state | memory donated by the client (frames or Untyped) to hold that state |

The last row is the important one. A service that keeps state for its clients (a session table, a
cache entry, a pending request) keeps it in memory the client donated, not memory of its own. So a
client cannot exhaust a service's memory by opening many sessions: it runs out of its own donation
first. This is the service-level form of the kernel's "creator pays" rule, and it closes the
appliance exhaustion attacks in the study (IGMP memory exhaustion, VPN session leaks, input-queue
wedges) by construction.

## 7. Observability and audit

- Each supervisor can read every resource balance of the domains it supervises; no domain can read
  another's balances unless the policy grants it.
- Exhaustion events are recorded in the audit log, aggregated and rate-limited (DS4), so a domain
  repeatedly hitting a limit is visible without flooding the log.
- Budget figures are classified like any other data: a domain's usage can reveal its activity, so
  reading it requires the right classification (C-INFO).

## 8. Proof obligations

| ID | Obligation |
|---|---|
| P-BUD (S0) | Conservation for every kernel-enforced resource kind: balances plus spent equal the root total, preserved by every transition |
| CO-RES | **Conservation across services:** every service's accounting of the resources in §3 refines a linear budget model: no transition creates units, and failed requests leave every balance unchanged. Proved per service interface, against the shared model generalised from `schooner_budget.cap` |
| CO-DON | **Client pays:** every unit a service spends on a request is drawn from that request's client budget or donated memory |
| CO-RECL | **Reclamation is complete:** after teardown, every unit the domain held is back in the budget it came from |

## 9. Decisions (David, 7 December 2026)

David approved all five proposed decisions on 7 December 2026, and added MR-D6.

| ID | Decision |
|---|---|
| MR-D1 | **No overcommit and no out-of-memory killer:** every byte is backed before use; a refused request is an ordinary error. |
| MR-D2 | **Clients pay for service work,** including memory they donate for any per-client state a service keeps. |
| MR-D3 | **Linear, hierarchical budgets** for every resource kind in §3, with conservation proved (P-BUD, CO-RES). |
| MR-D4 | **No swap at first;** if added later, encrypted with a per-boot key and charged to the swapping domain. |
| MR-D5 | **Budget figures are classified data,** readable only by the supervisor or by policy. |
| MR-D6 | **Every program has a fixed memory budget set in advance** (§4.1a): computed by the compiler where a worst-case bound exists, otherwise declared in the manifest and checked against measured use in testing, and never exceeded at run time. |

## 10. Work packages

1. **MR-1** Generalise `schooner_budget.cap` from one root and two levels to resource vectors with
   any depth, keeping failure atomicity and conservation (R2).
2. **MR-2** Specify the memory service, and the supervisor interface for granting and withdrawing
   budgets.
3. **MR-3** Define the client-budget interface shared by storage, network, Shroud and decoder
   services, and the donated-memory pattern.
4. **MR-4** Prove P-BUD in the kernel model (with KC-3) and CO-RES for the first service interface.
5. **MR-6** Compiler worst-case memory bound for programs without unbounded recursion or input-sized
   allocation, and the manifest declaration and test check for the rest (§4.1a).
6. **MR-5** Adversarial tests: repeated delegation, nested resets, cancellation mid-request, exhaustion
   at every admission point, and the exploited exhaustion patterns from OS0 replayed against each service.

## 11. Status

Decisions approved (§9); the rest is a draft. No mechanism here is implemented or proved.
