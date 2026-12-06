# RFC: Schooner Boot, Update and Supply Chain

**Status:** decisions BS-D1 to BS-D6 approved by David (7 December 2026); nothing here is implemented or proved
**Date:** 2026-12-07
**Programme:** Schooner
**Suite position:** RFC 9 of the Schooner suite ([attack-class closure](RFC-schooner-attack-class-closure.md) §8)
**Builds on:** AC-D3 (allow-list boot with hardware version counters), AC-D7 (software first),
[driver model](RFC-schooner-driver-model.md) §7 (measured boot, attestation, Trusted Hardware Base),
[identity](RFC-schooner-identity.md) (enrolment before install), [C-free bootstrap](../C-FREE-BOOTSTRAP.md),
[processes](RFC-schooner-processes.md) (manifests)

## 1. Summary

Everything else in Schooner assumes the code that is running is the code that was reviewed and proved.
This RFC makes that assumption true from power-on to every update, and from source to binary. It
closes the attacks the study found below and around the operating system: bootkits, revoked-but-trusted
loaders (the eleven signed shims), rollback to vulnerable versions, poisoned updates, and build
insertions such as the xz-utils backdoor.

## 2. Boot

### 2.1 The chain

```text
immutable root of trust ─► first-stage loader ─► Helm kernel + root task image ─► services (by manifest)
     (hardware/ROM)          measured, allow-listed    measured, allow-listed          measured, allow-listed
```

At each step the current stage measures the next (an approved hash of its exact bytes) and runs it
**only if the measurement is on the current allow-list and its version is not below the hardware
counter** (AC-D3). Otherwise boot stops. There is no "boot anyway" option and no unsigned recovery mode.

### 2.2 Allow-list, not denylist

The eleven vulnerable shims were trusted because Secure Boot revokes by denylist (DBX, SBAT): anything
signed is trusted until someone remembers to list it as bad. Schooner inverts that:

- The allow-list names **exact measurements**, not signers. A component signed by the right key but not
  on the list does not run.
- Each release publishes a new allow-list, signed by the release keys (two-party, §4.3). Measurements
  from older releases are removed when their versions fall below the minimum.
- **Monotonic version counters** in hardware (a TPM's NV counters, a secure element, or the platform's
  anti-rollback fuses) record the minimum version per component. An update raises the counter only after
  the new version has booted successfully; nothing can lower it.

### 2.3 Firmware below Schooner

Firmware (UEFI or its equivalent, microcode, device firmware) is part of the Trusted Hardware Base
(driver-model RFC §7.4). Schooner:

- requires minimum firmware and microcode versions, and refuses to boot on known-vulnerable ones (§7.1);
- records the firmware measurements in the attestation evidence, so a device whose firmware changed is
  noticed by its fleet's policy;
- prefers platforms where Schooner's first-stage loader is the first mutable code, removing third-party
  boot loaders from the chain entirely.

Until certified Schooner hardware exists (after the software is production ready, AC-D7), firmware
remains an assumption, listed, not hidden.

### 2.4 Release of secrets

Disk keys and the device's identity keys are sealed to the measurements of the boot chain. They are
released only when the chain matches and the user has signed in (identity RFC, files RFC §6). A device
booted into anything else cannot decrypt its own storage or prove its identity.

## 3. Updates

- **Delivered** over 443 from the update service (networking RFC §6), as a signed bundle: new images,
  their manifests, and the new allow-list.
- **Verified** before installation: signatures by the two-party release keys, measurements matching the
  allow-list, versions above the hardware counter, manifests valid.
- **Installed atomically** into an inactive slot (A/B). The device boots the new slot; if it fails to
  reach a healthy state, it falls back to the old slot automatically. Only after a successful boot is the
  hardware counter raised, so a bad update can never strand the device and an old one can never return.
- **No partial trust.** A bundle that fails any check is discarded whole; there is no installing "the
  parts that verified".
- **Transparency.** Every release's measurements are published to an append-only, publicly auditable
  log, and devices accept only releases that appear in it, so a targeted, secret update to one device
  would be visible to everyone.

### 3.1 Updates that cannot fail (David, 7 December 2026)

David's requirement: **an update must never fail on a device under any circumstances. There must be
no state a Schooner device can reach in which an update cannot be applied, and this must be proved.
An update failure is the release process's problem, never the endpoint's.**

The design makes the set of device states that matter small and fully defined, then proves the update
from every one of them:

1. **Identical system images.** The system is never modified in place; every device on a given version
   holds byte-identical, measured images. An update meets no local variation of the system.
2. **Reserved update space.** The inactive slot and download space come from a budget reserved for the
   update service that no other domain can use (resources RFC, P-BUD). "Not enough space" cannot arise.
3. **Proved migrations.** Configuration and stored data are Capstan types, so the set of valid old states
   is defined exactly. Each release ships migrations from every supported earlier version's types to the
   new ones, each proved total in HOL: it produces a valid new value for every valid old value.
4. **Atomic switch and resumable work.** Downloads are content-addressed and resume where they stopped;
   a lost network makes an update wait, not fail. Installation writes only the inactive slot and goes
   live in one atomic step, so power loss at any point leaves the old version intact and the
   installation resumes on next boot.
5. **The release carries the burden.** Before a release is published, it is proved and tested against
   every certified hardware profile (a finite list, driver-model RFC §10) and every supported earlier
   version. A release that cannot be shown to succeed from every reachable state is not published.

**Theorem (CO-UPD).** For every device state reachable by Schooner on certified hardware, and every
release that passed the release checks, applying the update terminates with the device booted healthy
into the new version.

**Assumption.** The hardware is not physically failing (a dying disk, failing memory, a damaged board).
No proof covers hardware that is breaking down. Even then, the update never corrupts the device: the
atomic switch leaves it on the old version, and the device reports the hardware fault.

The automatic A/B fallback (BS-D1) stays as defence in depth, not as the plan.

## 4. Supply chain

### 4.1 The build is the source

- Schooner is built only from source, by the Capstan compiler, with **no binary artefacts, generated
  files or opaque test data as build inputs** (C-free bootstrap: the seed is a compiler, not a
  foreign-language escape hatch). xz-utils was backdoored through "test files" fed into the build; in
  Schooner a test file cannot reach the build.
- **Reproducible builds:** two independent builders produce bit-identical images from the same source
  commit, and the release allow-list contains only measurements both produced.
- **Dependencies are vendored and pinned** by hash, reviewed like first-party code, and built from source.

### 4.2 The compiler

The compiler that builds Schooner is the proved Capstan compiler (S0 T7). Its own binary is checked by
the bootstrap chain (diverse double-compilation against an independent build), so a compiler that
inserts code into what it compiles is detected.

### 4.3 People

- **Two-party review** for every change to the trusted computing base (kernel, root task, boot chain,
  Seachest, the HOL kernel, the compiler), by reviewers other than the author.
- **Two-party release signing:** release keys are split so no single person can sign a release.
- **Maintainer changes are events.** A new maintainer for a trusted component, or a sudden transfer of
  responsibility (the social-engineering path into xz), requires the same two-party approval and is
  recorded.

AI agents working on Capstan follow the same rules: their changes go through pull requests and review,
and only David approves consequential actions (the repository's coordination rules).

### 4.4 Provenance

Every release carries signed provenance: the source commit, the builders, the compiler version, the
reviewers, and the transparency-log entry. A device can show, for each running image, exactly where it
came from.

## 5. What this closes

| Attack | How |
|---|---|
| Bootkits (BlackLotus, Bootkitty, HybridPetya) | §2.1: only allow-listed measurements run |
| Old signed loaders still trusted (the eleven shims, CVE-2026-8863, CVE-2026-10797) | §2.2: allow-list by measurement, not by signer |
| Rollback to vulnerable versions | §2.2 hardware counters |
| Poisoned or targeted updates | §3 two-party signing and transparency log |
| Build insertion (xz-utils, CVE-2024-3094) | §4.1 source-only, reproducible builds |
| Compiler backdoors | §4.2 proved compiler and diverse double-compilation |
| Unsigned co-processor code (Samsung DSP, CVE-2021-25371) | §2.1 applied to every loaded image, including device firmware Schooner loads |

## 6. Decisions (David, 7 December 2026)

David approved all five decisions on 7 December 2026, and wants to revisit this RFC on another day to go further.

| ID | Decision |
|---|---|
| BS-D1 | **A/B updates** with automatic fallback, raising the hardware counter only after a successful boot. |
| BS-D2 | **A public transparency log** for every release; devices accept only logged releases. |
| BS-D3 | **Source-only, reproducible builds** by two independent builders; no binary or generated build inputs. |
| BS-D4 | **Two-party review and two-party release signing** for the trusted computing base, applying to people and AI agents alike. |
| BS-D5 | **No unsigned recovery mode:** a device that fails verification recovers only from an allow-listed recovery image. |
| BS-D6 | **Updates cannot fail** (§3.1): no reachable device state on certified hardware can prevent an update from being applied, proved as CO-UPD; release failures are caught by the release process, never left to the endpoint. |

## 7. Work packages

1. **BS-1** First-stage loader for the H0 target (QEMU) with measurement and allow-list checks.
2. **BS-2** Allow-list format, release signing scheme, and the hardware counter interface.
3. **BS-3** A/B update service with atomic install and fallback, and its fault-injection tests.
4. **BS-4** Reproducible-build pipeline with two independent builders and a comparison gate in CI.
5. **BS-5** Transparency log and device-side inclusion check.
6. **BS-6** CO-UPD: the update model in HOL, migrations proved total, and the release gate that refuses to
   publish a release without the proof and the per-hardware tests.

## 8. Status

Decisions approved; the rest is a draft. Nothing here is implemented or proved.
