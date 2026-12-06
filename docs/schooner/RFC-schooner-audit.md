# RFC: Schooner Audit and Security Response

**Status:** decisions AU-D1 to AU-D4 approved by David (7 December 2026); nothing here is implemented or proved
**Date:** 2026-12-07
**Programme:** Schooner
**Suite position:** RFC 12 of the Schooner suite ([attack-class closure](RFC-schooner-attack-class-closure.md) §8)
**Builds on:** NS3 and NS6 (response to refused and unauthenticated packets), DS4 (a response that
cannot be turned against the system), DS10 (egress bursts), [driver model](RFC-schooner-driver-model.md)
§8.2 (tamper-evident audit), [processes](RFC-schooner-processes.md) §4 (supervision),
[classification RFC](../architecture/CLASSIFICATION-RFC.md), AC-D13 (every new vulnerability reviewed)

## 1. Summary

Schooner's design aims to make attacks impossible, and its proofs state their assumptions. Audit and
response are for everything outside those assumptions, and for showing that the inside holds: they
record what happened, prove the record has not been changed, react to attempts immediately, and give
people what they need to investigate. Two rules govern them: **the record cannot be altered or
silenced by the system it records, and the response cannot be used to attack the system itself.**

## 2. What is recorded

| Event | Source |
|---|---|
| Every capability grant, transfer and revocation across a domain boundary, and every grant made on the trusted path | kernel and session service |
| Program starts, stops, faults and restarts | supervisors |
| Sign-in, unlock, recovery and enrolment changes | identity service |
| Refused packets and the resulting deauthorisations; aggregated unauthenticated-packet counts | network service (NS3, NS6) |
| Egress bursts and isolations | network service (DS10) |
| Budget exhaustion, aggregated | supervisors and services (resources RFC §7) |
| Declassifications and classification changes | declassifying services |
| Boot measurements, updates, counter changes | boot chain and update service |
| Writes to removable media | storage service |

Each event records who (the domain and program identity from its manifest), what, when (from
authenticated time), and the classification of what it concerns. Event contents are classified: an
event about SECRET data is itself SECRET, and readable only at that level.

## 3. A record that cannot be changed

- **Append-only and hash-chained:** each entry includes the hash of the one before, so removing or
  altering an entry breaks the chain.
- **Anchored in hardware:** the chain's head is periodically committed to a TPM or secure element
  counter, so truncating the log is detectable even by an attacker with full disk access.
- **Replicated off the device** to the fleet's audit collectors over the authenticated network, so the
  record survives the device.
- **Reserved space:** the audit service has its own storage budget that no other domain can use, and
  summarises floods instead of recording each event (DS4), so the log cannot be filled to silence it.
  If its space is nonetheless exhausted, the device stops accepting new security-relevant actions
  rather than continuing unrecorded (fail closed).
- **Separate authority:** no domain, including the root task after boot, holds a capability to delete
  or rewrite audit entries.

## 4. Response

Responses are immediate, automatic, and bounded.

| Trigger | Response |
|---|---|
| A refused packet from an authenticated peer (NS3) | Deauthorise and isolate the peer's endpoint; open or update an investigation |
| Unauthenticated packets (NS6) | Drop; aggregate into one investigation per source and port per period |
| An egress burst from a local program (DS10) | Isolate the device's outbound traffic, stop the program, flag the device |
| A program faulting in a way that indicates attack (a Capstan run-time stop on input, an access outside its capabilities) | Supervisor stops it, records the fault and input provenance; restart only by policy |
| Boot or update verification failure | Refuse; record; the fleet's policy decides on quarantine |

**Bounded by design (DS4):**
- Investigations and alerts are aggregated and rate-limited, so a flood creates one investigation with a
  count.
- Isolation acts only on the authenticated sender of a refused packet (NS3, NS5). Nobody can make
  Schooner isolate a third party by forging traffic, because forged traffic is unauthenticated and is
  only dropped.
- A deauthorised peer is restored only by an administrator's decision through Gangway, recorded.

## 5. Investigation

- An **investigation** gathers the related events, the packets' headers (payloads only where their
  classification allows), the switch port that delivered them (NS7), and the program and input
  provenance for local faults.
- Investigators read audit data through a capability granted by policy, at their classification.
  Reading the audit log is itself audited.
- **Finding where a compromise entered.** Because every grant and every input's provenance is recorded,
  an investigation can trace a fault back to the file, peer or message that caused it. This is the
  Schooner form of the Apple compromise-detector idea: compromise is located by the record, not
  inferred after the fact.
- **Every incident feeds back** into the vulnerability review (AC-D13): if an attack got further than the
  design says it should, that is a defect in a mechanism or an assumption, and it is analysed and fixed
  at the class level.

## 6. What this closes or supports

| Need | How |
|---|---|
| DS4: the response cannot be turned against Schooner | §4 aggregation, rate limits, authenticated-only isolation |
| Tampering with evidence after compromise | §3 hash chain, hardware anchor, off-device replication |
| Silencing the log by filling it | §3 reserved space, summarisation, fail closed |
| Locating a compromise | §5 provenance tracing |
| Continuous improvement | §5 feedback into AC-D13 |

## 7. Decisions (David, 7 December 2026)

David approved all four decisions on 7 December 2026.

| ID | Decision |
|---|---|
| AU-D1 | **Hash-chained, hardware-anchored, off-device-replicated audit,** with no authority anywhere to delete or rewrite entries. |
| AU-D2 | **Fail closed when audit cannot record:** no new security-relevant actions until it can. |
| AU-D3 | **Automatic, bounded response:** isolation only of authenticated senders, aggregated investigations, restoration only by a recorded administrator decision. |
| AU-D4 | **Audit events are classified** at the level of what they concern, and reading them is audited. |

## 8. Work packages

1. **AU-1** Audit service: event schema, hash chain, hardware anchoring and replication.
2. **AU-2** Response engine with the aggregation and rate limits of DS4, and its proof that isolation
   follows only authenticated refused packets.
3. **AU-3** Investigation tooling in Anchor: provenance tracing from a fault to its input.
4. **AU-4** Tests: log truncation and rewriting attempts, floods aimed at the log, forged traffic aimed
   at isolating a third party.

## 9. Status

Decisions approved; the rest is a draft. Nothing here is implemented or proved.
