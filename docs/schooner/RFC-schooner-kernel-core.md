# RFC: Schooner Kernel Core — capabilities, typed memory, bounded IPC and revocation

**Status:** decisions KC-D1 to KC-D6 approved by David (7 December 2026); nothing here is implemented or proved
**Date:** 2026-12-07
**Programme:** Schooner / Helm kernel
**Suite position:** RFC 3 of the Schooner suite ([attack-class closure](RFC-schooner-attack-class-closure.md) §8)
**Builds on:** [HELM-ADR-001](../architecture/HELM-ADR-001.md) (capability-oriented microkernel),
[HELM-INVARIANTS](../architecture/HELM-INVARIANTS.md), [S0 security theorem](S0-SECURITY-THEOREM.md),
[research agenda](RESEARCH-AGENDA.md) R1–R5, [S1 concurrency contract](S1-CONCURRENCY.md),
reference models `verification/schooner_capability.cap`, `schooner_concurrency.cap`, `schooner_budget.cap`

## 1. Summary

HELM-ADR-001 chose a capability-oriented microkernel and listed its mechanisms. S0 states the
theorem the kernel must satisfy. This RFC specifies the kernel those two documents need: its
objects, its capabilities, how memory is typed, how messages move between domains, how authority is
revoked, and the complete list of operations the kernel offers. It is the specification that T1–T5
are proved against and that T6 refines.

It also turns the attack-class closure RFC's kernel requirements into design:

| Closure requirement | Where it lands |
|---|---|
| C-MEM: kernel objects are typed frames, fixed while referenced | §4 typed memory |
| C-KERN: no domain holds a raw address into another's memory | §6.4 shared windows |
| C-RES / DS5: no kernel heap; every kernel byte is paid for by its caller | §4.3 |
| C-CONC: check and use in one transition | §5.4, §8 |
| C-AUTHZ: no ambient authority, no generic control channel | §3, §9 |
| DS1 / CO-NOTRAP: no run-time trap in the kernel | §10 |
| AC-D4: predictor and buffer flushing on every domain switch | §7.3 |
| C-INFO: domains carry a classification | §7.1 |

## 2. Design principles

1. **Mechanism, not policy.** The kernel enforces what capabilities say; who gets which capability
   is decided by user-level policy (the root task, from a reviewed declarative description, A6).
2. **Possession is authority.** Nothing else is: no user IDs, process IDs, paths, object names or
   addresses carry authority.
3. **Every kernel byte has an owner who paid for it.** No kernel heap after boot.
4. **Every operation is total, bounded and atomic.** It succeeds completely or leaves the state
   unchanged, within a declared number of steps, and cannot trap.
5. **Small enough to prove.** Every object type and operation must earn its place against the
   proof cost; anything that can live outside the kernel does.

## 3. Kernel objects

The kernel knows exactly these object types. Anything else is a user-level service.

| Object | Purpose | Notes |
|---|---|---|
| **Untyped** | A contiguous, aligned block of physical memory that can be retyped into other objects | The only source of memory; §4 |
| **Frame** | A page of memory mappable into address spaces | Sizes: base page and the ISA's large pages |
| **AddressSpace** and **PageTable** | A domain's virtual memory and its translation tables | Page tables are kernel-typed frames and never mappable by user space |
| **CNode** | A table of capability slots: a domain's capability space | Fixed size chosen at retype |
| **Thread** | Execution state: registers, fault endpoint, bound scheduling context, address space, CNode root | |
| **SchedContext** | A CPU budget and period, the right to run | §7.2 |
| **Endpoint** | A synchronous rendezvous for messages and capability transfer | §6 |
| **Reply** | A single-use capability to answer one call | §6.2 |
| **Notification** | A word of binary semaphores for asynchronous signals | §6.3 |
| **IRQHandler** | The right to receive and acknowledge one interrupt line | Delivered as a Notification signal |
| **Domain** | A static security partition: a classification label and a scheduling slot | §7.1; created only at boot |
| **IOSpace** | A device's IOMMU translation domain | Deferred with A9; the driver-model RFC §5.3 specifies it |

> **Amended on 27 December 2026 (David).** AddressSpace and PageTable are not objects that a program can hold.
> Only the kernel arranges memory maps, from the plan, before anything runs. Where this RFC lets a program map, unmap or
> share a frame (§9), the plan says it instead (robot RFC, RB-D9).

There is no kernel object for files, sockets, users, processes in the Unix sense, or devices beyond
interrupts and I/O spaces. A "process" is a user-level convention: a Thread, an AddressSpace and a
CNode bound together by whoever built them.

## 4. Typed memory

### 4.1 Retyping

All memory starts as Untyped capabilities given to the root task at boot. Retype turns part of an
Untyped into objects of one type. The kernel records, for every physical frame, its current type
and the Untyped it came from.

- Retype succeeds only on memory with no live objects: every capability to objects previously made
  from that region must have been revoked (§8), and P-QUI must hold for the region (no mapping, no
  in-flight kernel operation, no device reference refers to it).
- **A frame's type cannot change while any reference to it exists.** A page table cannot become a
  user frame and a capability table cannot become a pipe buffer while anything still points at it.
  This is P-OWN extended with types (CO-MEM), and it removes the page-reuse step that data-only and
  cross-cache kernel exploits depend on.
- Retyping zeroes the memory before any capability to the new objects exists, so no object can
  begin with another's contents (closes uninitialised-memory leaks at the kernel level).

### 4.2 Separation of kernel and user frames

Kernel-typed frames (PageTable, CNode, Thread, SchedContext, Endpoint, Reply, Notification) are
never mappable into any address space. **Page-table frames of different domains are drawn from
different Untyped regions, separated by at least one guard row of DRAM** where the certified-hardware
record gives the DRAM geometry, so a Rowhammer attack from one domain's memory cannot reach another
domain's translation tables (C-HW, AC-D5 narrowing).

### 4.3 No kernel heap

After boot, the kernel allocates nothing of its own. Every kernel object occupies memory its creator
retyped from an Untyped it holds. A domain that runs out of Untyped can create nothing more and
affects no one else. This closes kernel-memory exhaustion as a denial-of-service class (C-RES, DS5)
by construction, as seL4 does.

The boot allocator that builds the initial objects is bounded, monotonic and retired before the
root task runs (HELM-ADR-001 §4).

## 5. Capabilities

### 5.1 Contents

A capability lives in a CNode slot and holds:

| Field | Meaning |
|---|---|
| Object reference | The kernel object it designates |
| Object generation | 64-bit, incremented each time the object's memory is retyped; never wraps (§5.3) |
| Rights | A subset of the object type's rights (§5.2) |
| Badge | A word set when the capability is minted, delivered to the receiver with each message, so a server knows which client called without trusting the client |
| Derivation link | Its parent in the derivation tree (§8) |

Capabilities exist only inside CNodes. User space names a capability by its slot address in its own
CNode, which the kernel validates. A capability is never stored in user memory, never serialised and
never sent as bytes: it moves only by kernel transfer (§6).

### 5.2 Rights

Rights are per object type, and derivation can only remove them (P-CAP).

| Object | Rights |
|---|---|
| Frame | read, write, execute. **Write and execute are never both granted** on one mapping (P-MAP) |
| Endpoint | send, receive, grant (may transfer capabilities), grant-reply |
| Notification | signal, wait |
| CNode, Untyped, AddressSpace, Thread, SchedContext | the object's own operations (§9), each a separate right |

There is no "all rights" or administrator right that implies others.

### 5.3 Identity never repeats

An object's identity is its memory location plus its generation. The generation is 64 bits and
increments on every retype; at one retype per nanosecond it would take over 500 years to wrap, and
the kernel retires a region rather than wrap it. A stale capability can therefore never designate a
new object (HINV-CAP-04, P-REV).

### 5.4 Check and use are one step

Every operation looks up its capabilities, checks rights, generation and revocation state, and
performs the operation within one kernel transition, without releasing the kernel between check and
use. There is no window in which a capability can be revoked or a slot reused between the check and
the effect (closes kernel TOCTOU, C-CONC). On the multiprocessor extension, the admission protocol of
the S1 concurrency contract applies: the gate check and the in-flight pin are one atomic step.

## 6. Communication

### 6.1 Endpoints and messages

An Endpoint is a synchronous rendezvous: a sender blocks until a receiver takes the message, or the
reverse. The kernel holds no message queues; only blocked threads wait on an endpoint, and each
waits in its own Thread object, so **no amount of sending makes the kernel allocate** (P-IPC, DS5).

A message is a fixed, small number of words (a message register count set per ISA, at most 120
words), a label word, and up to a fixed number of capabilities (proposed four). The kernel reads
only the fixed-format header; it never parses message contents. A message larger than the register
set goes through a shared window (§6.4).

Capability transfer requires the grant right on the endpoint capability used, and is all or nothing:
if any capability cannot be received (no free slot, receiver lacks the right), no capability moves and
the sender is told why (HINV-IPC-02, P-ATOM).

### 6.2 Call and reply

> **Amended on 27 December 2026 (David).** There is no Reply object. The thread that takes a call owes one answer, and
> cannot take another call until it has given it. So an answer cannot be handed to another thread, kept, or
> given twice. The first paragraph describes the design as first approved.

`Call` sends a message and atomically gives the receiver a single-use Reply capability; the caller
blocks until that Reply is used or destroyed. A server answers with `ReplyRecv`, which replies and
waits for the next message in one step. The Reply capability cannot be copied, so only the server
that received a call can answer it, and only once.

The **badge** on the caller's endpoint capability tells the server which client is calling. This is
how services implement C-DEPUTY: the server acts for the badge's client, using the capabilities that
client sent, never its own.

### 6.3 Notifications

A Notification is one word of flags. `Signal` sets flags without blocking; `Wait` blocks until a flag
is set and clears them. Interrupts arrive as signals. Notifications let a high-priority domain learn
of an event without a lower one being able to block it.

### 6.4 Shared windows, never shared pointers

Bulk data moves through frames mapped into both domains, with rights set by each side's capability
(for example, writable by the producer and read-only for the consumer). Two rules close the
cross-domain attack classes:

- **No pointers cross a window.** Messages refer to window contents by offset and length only,
  checked against the window's size by the receiver's Capstan types. A domain never stores an address
  into another domain's memory, so the hypervisor "cross-domain gadget" attack (host following a
  corrupted pointer into guest memory) has nothing to follow.
- **The receiver copies or validates before use.** A shared window is untrusted input: the receiving
  service reads it through a typed view that validates each field once, so the sender cannot change
  a value between the receiver's check and use (double-fetch TOCTOU).

### 6.5 Faults and timeouts

A thread's faults (page fault, invalid instruction, budget exhausted) are delivered as messages to its
fault endpoint, held by its supervisor. Timeouts come from scheduling contexts (§7.2), not from
timers inside IPC.

## 7. Scheduling and domains

### 7.1 Domains

A Domain is a static partition fixed at boot by the declarative configuration (D2). Each domain has:

- a **classification label** (classification RFC, CL-D10), and the kernel refuses to install an
  endpoint or shared window between domains whose labels the policy does not connect, except through
  a declassifying service the policy names (C-INFO);
- a **slot in the domain schedule**: a fixed sequence of time slices, so no domain's behaviour changes
  when another runs (needed for P-NI).

### 7.2 Scheduling contexts

Within a domain, threads run on scheduling contexts: a budget per period, plus a priority. A thread
with no budget left does not run until replenishment. Budget can be lent along a call (a passive
server runs on its caller's budget), but never beyond the caller's own, and never across domains
(HINV-SCHED-01, -02). Priority inheritance chains are bounded by a configured depth.

### 7.3 Domain switch

On every domain switch the kernel flushes branch predictors and microarchitectural buffers (AC-D4),
pads the switch to a fixed time, and, where the hardware allows, uses partitioned caches. Per-CPU
exceptions are only those the certified-hardware record allows. This is the kernel's part of time
protection (CO-TIME, A7).

## 8. Revocation

> **Amended on 27 December 2026 (David).** There is no walk. A capability works only while every capability it was
> derived from does, so `RevokeChildren` takes effect at once, by one write. Each use checks the line of ancestors, at
> most 16. Deleting a capability also withdraws everything derived from it, so nobody can pass a permission on
> and then leave it behind. The table and the paragraph after it describe the design as first approved.

Revocation must be precise, bounded and impossible to race. The kernel offers two forms:

| Operation | Effect | Cost | Use |
|---|---|---|---|
| `Revoke(object)` | Every capability to the object, however derived, stops working | Constant: increments the object's revocation epoch; capabilities carrying an older epoch fail their check | Tearing down a service, reclaiming memory |
| `RevokeChildren(capability)` | Every capability derived from this one stops working; the capability itself and its siblings keep working | Walks the derivation subtree, a bounded number of entries per kernel entry, resumable | Withdrawing what one client delegated |

Both have one linearisation point: the epoch increment, or for a subtree, the moment the subtree's
root is marked revoking (no capability in it can then be used, even before the walk finishes). Memory
can be retyped only after the walk completes and P-QUI holds. This is the design R1 asked for, and
the S1 models (`schooner_capability.cap`, `schooner_concurrency.cap`) already check its single-object
form.

## 9. The operation set

The kernel's entire interface. Every operation names its capabilities by CNode slot, is checked
under §5.4, and either completes or changes nothing.

| Group | Operations |
|---|---|
| Messaging | `Send`, `Recv`, `Call`, `Reply`, `ReplyRecv`, `NBSend` (non-blocking), `Signal`, `Wait`, `Poll`, `Yield` |
| Capabilities | `Copy`, `Mint` (copy with fewer rights and a badge), `Move`, `Delete`, `Revoke`, `RevokeChildren` |
| Memory | `Retype` (Untyped to objects), `Map`, `Unmap`, `Remap` (reduce rights only) |
| Threads | `Configure`, `SetRegisters`, `GetRegisters` (supervisor only), `Resume`, `Suspend`, `BindSchedContext` |
| Scheduling | `SchedContextConfigure` (within the caller's budget), `SchedContextConsumed` |
| Interrupts | `IRQAck`, `IRQSetNotification` |

There is no generic control call (no ioctl), no string argument anywhere, no path, no variable-length
structure the kernel parses, and no operation that takes a user-supplied address as authority.

## 10. No traps, bounded work

- **No run-time traps (DS1, CO-NOTRAP).** The kernel is proved to contain no bounds check, arithmetic
  check, assertion or panic that can fail. Every lookup of a user-supplied slot index is a total
  function returning a typed result.
- **Bounded work (P-WORK).** Each operation has a declared step bound. Long operations (`Revoke` of a
  deep subtree, `Retype` of a large region) do a bounded amount of work per kernel entry and resume,
  with their progress recorded in the object, so an interrupt is never delayed beyond the bound.
- **No parsing in interrupt context** (HINV-IRQ-01): an interrupt sets a notification flag and
  returns.
- **No callbacks into user mode.** No kernel operation calls user code partway through and then
  continues on state the user code could have changed. Win32k's long run of exploited bugs
  (for example CVE-2015-1701 and CVE-2016-0167, found in the attack-class closure review, §3a) came
  from exactly that pattern. A kernel operation either completes, or ends and returns a result the
  user can act on with a new operation.

## 11. What this RFC asks of the proofs

| S0 predicate | Discharged by |
|---|---|
| P-OWN, P-QUI | §4: per-frame type and owner record; retype only of quiescent memory |
| P-MAP | §5.2: mappings backed by live frame capabilities; never write and execute |
| P-CAP, P-REV | §5: non-amplifying derivation; 64-bit non-wrapping generations; epoch revocation |
| P-IPC | §6: no kernel queues; fixed-size messages; all-or-nothing transfer |
| P-BUD | §4.3 and §7.2: no kernel heap; budgets only lent within the caller's own |
| P-AUTH, P-INT | §3, §5, §9: possession is the only authority |
| P-NI | §7: static domains, fixed schedule, labels on endpoints and windows |
| P-ATOM, P-WORK | §9, §10 |

New for this RFC: **CO-MEM**'s typed-frame invariant (§4.1) becomes part of P-OWN, and **CO-NOTRAP**
(§10) applies to the whole kernel.

## 12. Decisions (David, 7 December 2026)

David approved all six decisions on 7 December 2026.

| ID | Decision |
|---|---|
| KC-D1 | Typed memory from Untyped, with **no kernel heap** after boot: every kernel object is paid for by its creator (seL4's model). |
| KC-D2 | **Synchronous IPC and notifications only**, with no kernel message queues; bulk data through shared windows that carry offsets, never pointers. |
| KC-D3 | **Two revocation operations**: constant-time `Revoke` by epoch, and resumable `RevokeChildren` over the derivation tree. **Amended by David on 27 December 2026:** `RevokeChildren` takes effect at once, with no walk, and deleting a capability withdraws what was derived from it (§8). |
| KC-D4 | **Static domains with a fixed schedule**, each carrying a classification label, and budgeted scheduling contexts inside each domain. |
| KC-D5 | **Guard rows between domains' page-table memory** where the hardware record gives DRAM geometry. |
| KC-D6 | Message size: at most 120 words in registers and four capabilities per message, as starting values to be set by measurement (KC-5). |

## 13. Work packages

1. **KC-1** Extend the S1 reference models: typed frames and retype (with P-QUI), multi-object
   derivation tree with `RevokeChildren`, endpoint state machine with call and reply (R3).
2. **KC-2** Write the abstract model of §3–§9 in Capstan and HOL (S0-WP), with the step bound of each
   operation.
3. **KC-3** Prove T1 for the objects and operations of this RFC on the uniprocessor model.
4. **KC-4** Implement the operation set on x86-64 under QEMU (H0), with the HELM-INVARIANTS tests as
   acceptance criteria.
5. **KC-5** Benchmark IPC and domain-switch cost, including the AC-D4 flush, against HELM-ADR-001 §7.

## 14. Status

Decisions approved (§12); the rest is a draft. No object, operation or theorem here is implemented or proved, and no HINV entry changes
status because of this RFC.
