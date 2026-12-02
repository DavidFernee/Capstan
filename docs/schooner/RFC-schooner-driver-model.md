# RFC: Schooner Driver Model and Hardware-Vulnerability Containment

- **Status:** Draft
- **Author:** David Fernée (with Claude)
- **Date:** 2 December 2026
- **Area:** Schooner (operating system), Capstan language and compiler, Shroud
- **Related:** S0 security theorem (S0-SECURITY-THEOREM.md, assumptions A1, A7, A8, A9), K0/K1 kernel study (DESIGN-MAP §7), native compiler RFC, Capstan crypto/auth decisions

**Naming:** the hardware-vulnerability study is called **HW0**, because H0 already names Helm's boot stage (HELM-ADR-001).

## 1. Summary

Schooner aims to be an operating system in which an insecure state provably cannot occur. Software proofs mean nothing if the hardware underneath misbehaves, so this RFC sets out how Schooner treats hardware as **untrusted by default**. It defines:

1. a driver model in which known hardware failure modes **cannot be expressed** by any driver;
2. compiler and OS policies that **contain** microarchitectural attacks reachable from ordinary instructions;
3. an explicit, minimal **trusted hardware base** for what remains;
4. a measurement programme, **HW0**, which classifies real hardware vulnerabilities against this design, in the same way K0 classified Linux kernel CVEs.

## 2. Motivation

An operating system cannot fix hardware. It *can* control every path by which software reaches the hardware. Most hardware vulnerabilities need one of the following:

- (a) the device to be driven in a particular way (a register value, command sequence, DMA mapping or firmware image);
- (b) particular instructions or timing primitives being available to attacker-controlled code;
- (c) access to a component below or beside the OS.

For (a), Schooner can make the triggering behaviour unrepresentable. For (b), Capstan's ownership of the entire instruction stream (§6) lets Schooner go much further than conventional OSs. For (c), Schooner can only contain, attest and state assumptions.

## 3. Goals and non-goals

**Goals**

- G1. No driver, correct or compromised, can make a device reach a configuration listed as unsafe in its device specification.
- G2. A malicious device, or one with malicious firmware, cannot read or write memory outside the buffers explicitly granted to it, and cannot corrupt the kernel or any other driver.
- G3. Security-relevant microarchitectural mitigations are **mandatory policy**, not configuration options.
- G4. Every proof states its hardware assumptions explicitly. Category 1 (§4) proofs assume a *hostile* device and therefore do not depend on device correctness.
- G5. Hardware-vulnerability coverage is measured (HW0), not asserted.

**Non-goals**

- Defending against an attacker with unrestricted physical access and lab equipment (decapping, probing). These attacks are contained where possible but are outside the proof.
- Supporting arbitrary non-Capstan native code with full guarantees (see §6.1).

## 4. Taxonomy

| Category | Description | Schooner response | Proof status |
|---|---|---|---|
| **1. Drive-triggered** | Hardware misbehaves only when driven a certain way: DMA abuse, errata configurations, malicious device input, firmware update, undervolting interfaces, device impersonation | **Eliminate**: unrepresentable in driver types; IOMMU and capability isolation | Provable under a hostile-device model |
| **2. Instruction-triggered** | Hardware leaks or faults under ordinary instructions: transient execution (Spectre, Meltdown, MDS, Downfall, Inception), cache and timing channels, Rowhammer | **Contain**: compiler restrictions, mandatory isolation, flushing, partitioning | Provable only relative to a stated microarchitectural contract (§9) |
| **3. Sub-OS / physical** | Management engines (ME/PSP), SMM, BMC, device firmware trojans, hardware trojans, physical fault injection | **Attest, contain, declare**: measured boot, SPDM, encryption, explicit trusted base | Assumption, listed in the trusted hardware base |

## 5. Driver model (category 1)

### 5.1 Drivers are unprivileged
- Every driver runs as an isolated, unprivileged Schooner process.
- A driver holds only capabilities for **its own** device: its MMIO regions, its IRQ line(s) and its IOMMU domain.
- A driver cannot map arbitrary physical memory and cannot address any other device.
- Driver failure is contained and recoverable. The kernel restarts the driver and resets the device.

### 5.2 Device specifications are mandatory and executable
- Every supported device has a formal **device specification**: register map, field types, legal values, state machine and legal command sequences.
- MMIO access goes **only** through types generated from that specification. There is no raw `write32(addr, value)`.
- **Errata are part of the specification.** A configuration or sequence known to trigger a hardware fault is excluded from the generated types, so a driver that tries to use it does not compile. (In Linux, a "quirk" is something a driver can forget to apply. In Schooner it is a type error.)
- Errata are versioned per device revision and firmware version, and updated with security releases.
- Longer term, the driver logic itself is **synthesised from the specification** wherever possible, which shrinks hand-written driver code.

### 5.3 DMA
- An IOMMU is **required**. Schooner does not boot DMA-capable devices on a system without one, or with it disabled.
- DMA is denied by default. A device can reach only `DmaBuffer` capabilities explicitly granted by its driver.
- `DmaBuffer` is a linear capability type: it is page-aligned and a whole number of pages, never shares a page with other data, and is revoked (unmapped, with the IOTLB invalidated) before the memory is reused. This closes the sub-page leakage Thunderclap exploited.
- Address Translation Services (ATS) and peer-to-peer DMA are **off** for any device that has not been attested (§7.2).
- Freshly allocated DMA memory is zeroed. Memory returned from a device is zeroed before reuse.

### 5.4 Device-supplied data is hostile
- Everything a device writes is `Untrusted<T>` and must pass a validator before use.
- Shared memory is read with a **single-fetch** primitive: the value is copied into private memory and then validated. Capstan's type system forbids re-reading shared memory after validation, which eliminates double-fetch and TOCTOU bugs.
- All lengths, indices, ring pointers and descriptor fields from devices are bounds-checked against the specification.

### 5.5 Interrupts
- IRQ remapping is required. Each driver's IRQ capability has a rate limit declared in its device specification, and storms throttle or reset the device.

### 5.6 Device identity and class
- Descriptor parsing (USB, PCIe config space, Bluetooth, and so on) runs in the unprivileged driver, never in the kernel.
- A device that claims a new class with security impact, such as a USB device presenting as a keyboard, needs **user confirmation through the trusted path** (§8.1) before the class is bound.

### 5.7 Firmware and power interfaces
- Device firmware can be updated only through one verified path that accepts signed images.
- No API exposes voltage, frequency or power-limit controls outside the platform's safe envelope (Plundervolt-class). Model-specific registers (MSRs) are reachable only through typed, allow-listed kernel operations.

### 5.8 Radios as hostile devices
- Cellular basebands, Wi-Fi and Bluetooth controllers are treated as hostile peers behind the IOMMU, with no shared memory beyond granted rings.
- The radio driver specification encodes **link-security policy**: for example, refusing 2G downgrades and null-cipher or null-integrity modes, and surfacing false-base-station indicators to the user. This follows the analysis in David's NIST CSWP 36G comment.

## 6. Instruction-level containment (category 2)

### 6.1 Capstan owns the instruction stream
Schooner is to run only native code produced by the Capstan compiler, whose correctness proof is in progress (S0 §5, A10). Because the compiler, not the attacker, chooses the instructions, the system can withhold the tools most attacks need:

- The language exposes no `clflush`, non-temporal stores, raw cycle counters or uncached mappings to untrusted code. This removes the cheapest Rowhammer and timing primitives.
- *(Planned, S-C1; not yet in `compiler/native.cap`.)* The compiler applies **speculative load hardening** to every bounds check and refuses to emit known transient-execution gadget patterns.
- *(Planned, S-C1; `compiler/native.cap` emits none of these today. Capstan has no function values, so its only indirect jumps are returns.)* Indirect branches and returns use the hardware's strongest available protection (CET/IBT and shadow stacks, BTI, retpolines where still needed, or the RISC-V equivalents).
- *(Planned, S-C1.)* A generic `Secret<T>` type forbids branching on secret values, indexing memory with them and passing them to variable-time instructions, so constant-time code is compiler-enforced. The Capstan cryptographic module is to be written entirely with `Secret<T>`. Today Capstan has only a non-generic, unreadable `Secret`, without these rules, and `lib/crypto.cap` does not use it.
- Any foreign or legacy native code runs only inside a hardware-virtualised compartment with reduced guarantees, labelled as such in the UI and in audit logs.

### 6.2 Mandatory isolation policy
- **SMT:** sibling hyperthreads are never shared between security domains (core scheduling). Where that cannot be guaranteed, SMT is disabled.
- **Domain switches** flush microarchitectural state: L1D, store and fill buffers (VERW-class), branch predictors (IBPB) and the RSB.
- **Time protection** (after seL4 research): cache colouring between domains, partitioning of shared caches where the hardware supports it, and padding of domain-switch time so that switch latency leaks nothing beyond what the timing contract (§9) permits.
- **Timers:** untrusted code gets coarse, jittered time. High-resolution time is a capability.
- **Kernel address-space isolation:** the kernel maps nothing secret into the address space of untrusted domains.

### 6.3 Rowhammer and memory integrity
- These measures reduce Rowhammer risk; they are not a proof. S0's assumption A1 explicitly excludes Rowhammer and similar faults, so the manifest records it under A1 as a stated exclusion (an uncontained risk), not as an assumption the proofs rely on.
- ECC memory is required on certified hardware (§10). ECC correction telemetry is monitored as an early Rowhammer indicator.
- Page tables and kernel objects live in a physically isolated region with **guard rows** between it and memory that untrusted code can reach.
- Kernel page tables carry integrity checks.
- Memory tagging (Arm MTE) and **CHERI** capabilities are first-class targets where available (§11).

### 6.4 Runtime anomaly detection
- Performance-counter monitoring for known attack signatures (cache-miss and refresh patterns typical of Rowhammer and Prime+Probe). On detection the domain is throttled or descheduled and the event is logged.
- This is defence in depth only. It is never relied on in a proof.

## 7. Sub-OS and physical (category 3)

### 7.1 Boot
- Measured and verified boot from an immutable root of trust. Boot fails closed on any measurement mismatch.
- **Minimum microcode and firmware versions** are part of the security policy. Schooner refuses to boot, or boots in a restricted mode, on microcode with known unmitigated vulnerabilities.

### 7.2 Device attestation
- Devices are attested with SPDM before they receive any capability beyond minimal discovery. Unattested devices get a restricted profile: no ATS, no peer-to-peer DMA, bounce buffers only.
- PCIe IDE (link encryption) and TDISP are used where supported.

### 7.3 Memory confidentiality
- Full memory encryption (TME/SME or equivalent) is required on certified hardware, which mitigates cold-boot and bus-probing attacks.
- Long-term keys live in a TPM or secure element and are never held in general RAM longer than needed.

### 7.4 Trusted hardware base
- Every component that Schooner cannot contain is listed in a machine-readable **Trusted Hardware Base** manifest per platform: CPU core logic, IOMMU, root of trust, memory controller, and the management engine if present.
- Every proof cites the manifest. The manifest is the per-platform expansion of the hardware rows of S0's assumption ledger (A1, A7, A8, A9): each manifest entry names the ledger row it refines, so there is one set of assumptions, not two.
- The aim is to make this list shorter over time. It is published, never implicit.

## 8. Platform-level consequences

### 8.1 Trusted path (with Shroud)
- Keyboard, pointer and display drivers form a **trusted path**: a secure attention sequence and a screen region that applications cannot draw on or spoof. Shroud renders security prompts (device-class binding, authentication, vault unlock) only there.

### 8.2 Tamper-evident audit
- Every capability grant to a driver or device (MMIO, IRQ, DMA, class binding) is written to an append-only, hash-chained audit log, anchored in the TPM.
- This supports forensics, including identifying *where* a compromise entered (cf. the Apple compromise detector idea).

## 9. Formal basis

- **ISA models:** proofs use authoritative formal ISA specifications (for example Sail models for Arm and RISC-V) rather than informal manuals.
- **Speculation contracts:** category 2 claims are proved relative to explicit hardware/software leakage contracts (in the style of Guarnieri et al.), so the claim reads "no leakage beyond what contract C permits". When a new variant breaks a contract, only that contract's assumption changes, and the gap is visible.
- **Hostile-device model:** category 1 proofs model each device as an adversary limited only by its capabilities, so they hold *even if the device is buggy or malicious*.
- Proofs of record are in the Capstan HOL kernel, consistent with RFC Amendment 2. Lean restates the key theorem statements.

## 10. Schooner Certified Hardware

A platform is certified only if it provides:

- an IOMMU with interrupt remapping;
- ECC memory;
- full memory encryption;
- a measured-boot root of trust;
- published errata, and register documentation sufficient to write device specifications;
- microcode and firmware update support.

Uncertified hardware may run Schooner in a clearly labelled reduced-assurance mode. Each certified platform ships a **hardware bill of materials (HBOM)** alongside its Trusted Hardware Base manifest.

## 11. Preferred hardware direction

- **RISC-V** platforms with open, formally specified cores, where available.
- **CHERI** (for example Arm Morello and CHERI-RISC-V): hardware capabilities line up naturally with Capstan's capability model and give memory-safety enforcement that holds even against compiler bugs.
- Devices with open or auditable firmware are preferred in certification.

## 12. HW0: hardware-vulnerability study

The counterpart of K0, run before implementation commitments are made.

1. **Corpus:** CPU and platform vulnerabilities (vendor advisories, CVEs with hardware root causes), plus DMA, peripheral, firmware and radio vulnerability classes. The time window and selection criteria are to be fixed before labelling begins, to avoid bias.
2. **Labels:** each vulnerability is classified **Eliminated** (by §5), **Contained** (by §6 or §7, with residual risk noted), **Assumed** (falls into the Trusted Hardware Base) or **Out of scope** (physical lab attacks).
3. **Mapping:** each label cites the RFC section that achieves it, in the same way K0 maps CWEs to K1 features.
4. **Independent relabelling** of a sample, as recommended for K0.
5. **Output:** headline percentages per category, the list of uncovered vulnerabilities, and design changes that would close them. Results go into the DESIGN-MAP.

## 13. Hostile-device testing

- A **malicious device emulator** (virtual PCIe, USB and radio devices that send out-of-spec descriptors, race shared memory, flood IRQs and attempt DMA outside grants) runs in CI against every driver.
- Fuzzing is driven by the device specification: the generator produces both legal and illegal sequences, and illegal ones must be rejected.
- The specification is checked against real hardware by differential testing where hardware is available.

## 14. Relation to the S0 decisions

- **Platform (D1).** D1 chose RISC-V as the proof ISA. Certifying a RISC-V platform first follows naturally, but has not been decided separately (open question 1). x86-64 stays the H0 development target.
- **Certification on RISC-V.** §10 requires an IOMMU with interrupt remapping, ECC and full memory encryption. RISC-V parts with all three are still scarce: the RISC-V IOMMU specification is recent, and memory encryption is not yet standard. Certification may therefore have to be staged, with a published list of which §10 requirements each certified platform meets, until full RISC-V platforms exist. This is to be settled before S-T1.
- **Uniprocessor first (D3).** The SMT rules in §6.2 do not arise in the first, uniprocessor model (S0 A8). They apply from the multiprocessor extension onwards.
- **DMA.** S0's first model has no device DMA (A9: DMA-capable devices disabled). §5.3 is the design for lifting A9.

## 15. Costs and trade-offs

- **Performance:** flushing on domain switches, disabling SMT, cache colouring and bounce buffers all cost throughput. Each mitigation is benchmarked. Where a mitigation is expensive, the design prefers architectural avoidance (fewer domain switches, batching) over weakening the mitigation.
- **Hardware support:** certification excludes some consumer hardware, notably systems without ECC.
- **Specification effort:** writing device specifications is substantial work. Synthesis tools and a shared specification library reduce it over time.

## 16. Open questions

1. Which first platform to certify? D1 makes RISC-V the proof ISA, which points to RISC-V (see §14); not yet decided separately.
2. Is reduced-assurance mode allowed at all on uncertified hardware, or does Schooner refuse to run?
3. Source and format of the errata database: vendor feeds, manual curation, or both?
4. Policy for GPUs and other accelerators that have their own MMUs and firmware.
5. How should HW0 handle vulnerabilities whose mitigations depend on microcode that has not yet been released?

## 17. Proposed workstreams

| ID | Workstream |
|---|---|
| S-HW0 | Hardware-vulnerability study (§12) |
| S-D1 | Device specification language and generated MMIO types (§5.2) |
| S-D2 | `DmaBuffer`, `Untrusted<T>`, single-fetch primitives (§5.3–5.4) |
| S-D3 | Malicious device emulator and CI harness (§13) |
| S-C1 | Compiler: speculative load hardening, `Secret<T>`, primitive withholding (§6.1) |
| S-P1 | Mandatory isolation policy: scheduling, flushing, time protection (§6.2) |
| S-T1 | Trusted Hardware Base manifest format and certification criteria (§7.4, §10) |
| S-F1 | Formal basis: ISA models, speculation contracts, hostile-device model (§9) |
