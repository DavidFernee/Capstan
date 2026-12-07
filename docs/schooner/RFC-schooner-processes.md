# RFC: Schooner Processes, Supervision and Scheduling

**Status:** decisions PR-D1 to PR-D4 approved by David (7 December 2026); nothing here is implemented or proved
**Date:** 2026-12-07
**Programme:** Schooner
**Suite position:** RFC 5 of the Schooner suite ([attack-class closure](RFC-schooner-attack-class-closure.md) §8)
**Builds on:** [kernel core](RFC-schooner-kernel-core.md) (threads, scheduling contexts, domains,
revocation), [resources](RFC-schooner-resources.md) (budgets, MR-D6 memory budgets),
[architecture](ARCHITECTURE.md) §3 (process and supervision service)

## 1. Summary

The kernel knows threads, address spaces and capability tables, not processes. This RFC defines how
Schooner builds a running program out of those parts, what a program is allowed to start with, how
it is watched over and restarted, and how processor time is shared inside a domain. It closes the
execution-related attack classes: code loaded from an attacker-chosen path, command lines that become
commands, inherited ambient authority, and services that fail open.

## 2. What a program is

A **program** is a signed, measured image plus a **manifest**. The manifest states, before the
program ever runs:

| Field | Meaning |
|---|---|
| Identity | Publisher, name, version, and the image's measurement (its hash) |
| Capabilities requested | The exact interfaces it needs (for example "read files in the directory it is given", "open connections on 443 through the system client") and nothing else |
| Memory budget | Computed by the compiler or declared (MR-D6) |
| CPU budget | Budget and period for its scheduling contexts |
| Classification | The highest classification of data it may handle |
| Entry points | The typed messages it accepts, each with its session policy (protected by default, D4) |
| May ask for more | Whether it may ask its supervisor for more of any resource |

A program cannot do anything its manifest does not state, because it is never given the capability.
The manifest is part of what is signed and measured.

## 3. Starting a program

A program is started by its **supervisor**, which must hold:

1. a capability to the image, from the allow-list of measured images (C-TRUST, AC-D2: there is no
   start-by-path and no command line);
2. the budgets the manifest asks for, which it splits from its own (MR-D3);
3. the capabilities the manifest requests, which it grants only if the policy allows.

The supervisor then creates the address space, capability table, threads and scheduling contexts from
its own Untyped, maps the image read-and-execute (never writable), and passes the program its initial
capabilities in one typed start message. **Arguments are a typed value, never a string to parse.**

There is **no inheritance**. A new program receives exactly what the start message gives it: no
environment variables, no inherited file descriptors, no current directory, no user identity that
implies rights. This closes the classes that rely on inherited state: PHPRC-style environment
injection, inherited handles, search-path hijacking and confused privilege on start.

There is no `fork`. Copying a running program's whole authority into a new one is exactly the
ambient inheritance the design forbids.

## 4. Supervision

Every program except the root task has exactly one supervisor, forming a **supervision tree** rooted
at the root task.

- A supervisor receives its programs' faults on their fault endpoints (kernel core §6.5): a page
  fault outside the program's mappings, an invalid instruction, an exhausted budget, a Capstan
  run-time stop (where DS1's no-trap proof does not yet cover the program).
- A supervisor's **restart policy** for each program is declared: restart with backoff, restart
  without state, escalate to its own supervisor, or stop.
- **Restart revokes first.** Before a program is restarted, its supervisor revokes every capability
  it held and waits for quiescence (kernel core §8). A restarted program starts from its manifest
  again, so a compromised instance cannot hand authority to its successor.
- **Fail closed.** A security-relevant service that stops (the network stack, identity, audit) is
  replaced by refusal, never by an unprotected fallback. While the network service restarts, there is
  no network, not an unfiltered one.
- **Crash loops are contained.** Restarts consume the supervisor's budget and are rate-limited; a
  program that keeps failing is stopped and reported (DS4 aggregation).

## 5. Scheduling inside a domain

The kernel provides the mechanism (scheduling contexts with budget, period and priority; a fixed
domain schedule). This RFC sets the default policy:

| Class | Budget | Use |
|---|---|---|
| Interactive | short period, moderate budget, high priority | Shroud and the program in the user's focus |
| Service | budget lent by the caller (passive servers) | storage, network, decoders: they run on the client's time |
| Background | long period, small budget, low priority | indexing, updates, AI agents working unattended |
| Real-time | declared and admitted by the supervisor | audio, control systems |

Admission control: a supervisor accepts a new scheduling context only if the sum of budgets it has
admitted fits within its own. So the CPU, like memory, is never over-promised, and a program that
spins uses only its own budget.

AI agents and other programs that work faster than a person (AC-D12) run under the same rules: they
get as much CPU as their budget allows and no more.

## 6. Debugging and inspection

- Reading or changing another program's registers or memory requires the kernel capability for its
  threads and address space (`GetRegisters`, kernel core §9), which only its supervisor holds. There is
  no `ptrace` reachable by an unrelated program, and no process list that reveals other programs'
  existence without a capability.
- Debugging a program at a classification requires holding that classification.
- Core dumps are files like any other: classified at the program's level, charged to its supervisor's
  storage budget, and never written to a shared location.

## 7. What this closes

| Attack class (OS0) | How |
|---|---|
| I1 command injection; process creation from strings | §3: typed start message, no command line, no shell (AC-D2) |
| I3 search-path and DLL hijacking | §3: start by image capability from the allow-list; no search path |
| A3/A4 inherited or ambient authority on start (ptrace credential bugs such as CVE-2019-13272, environment trust such as CVE-2020-9934) | §3 no inheritance; §6 debugging only by capability |
| A5 running unapproved code | §3: allow-listed, measured images only |
| D2/D3 crash loops and spinning programs | §4 rate-limited restart; §5 admission control |
| Fail-open services | §4 fail closed |

## 8. Decisions (David, 7 December 2026)

David approved all four decisions at a high level on 7 December 2026, noting that each needs more detailed work later.

| ID | Decision |
|---|---|
| PR-D1 | **Programs carry a signed manifest** stating identity, requested capabilities, budgets, classification and entry points, and receive nothing beyond it. |
| PR-D2 | **No inheritance and no `fork`:** a new program gets only what its typed start message gives it; no environment variables, inherited handles or current directory. |
| PR-D3 | **Restart revokes first** and security services **fail closed.** |
| PR-D4 | The default scheduling classes in §5, with admission control so CPU is never over-promised. |

## 9. Work packages

1. **PR-1** Manifest format and its validator (a Capstan type, so an invalid manifest cannot exist).
2. **PR-2** The supervisor library: start, fault handling, restart policies, revoke-then-restart.
3. **PR-3** Admission control for scheduling contexts, and its proof that admitted budgets never exceed
   the supervisor's own.
4. **PR-4** Tests: start with missing or excess capabilities, crash loops, fail-closed behaviour of each
   security service, and the exploited inherited-authority cases from OS0.

## 10. Status

Decisions approved; the rest is a draft. Nothing here is implemented or proved.
