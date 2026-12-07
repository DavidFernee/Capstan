# Helm H0-C: first boot

**Status:** H0-C evidence in place: the kernel image boots in QEMU, runs Capstan code in 64-bit
kernel mode, reports over the serial port and halts, with an automated boot test
(`tests/helm/boot.sh` is wired into `tests/run.sh`). This is H0-C, not H1: there is no user mode,
no isolation between programs, no interrupts and no devices beyond the serial port.
**Date:** 2026-12-07
**Decision:** David, 7 December 2026: Helm boots without Limine or any other third-party boot
loader, so nothing outside the Capstan build enters the boot chain (BS-D3, source-only builds).
This replaces the Limine entry stub and linker script of H0-C0 (`kernel/helm/x86_64/`, removed).

## 1. What was built

| Part | Where |
|---|---|
| A kernel target in the compiler, separate from the Linux one: `capstanc native --kernel` | `compiler/native.cap` (`emit_kernel_entry`, `emit_kernel_syscalls`), `compiler/main.cap` |
| The first kernel program: self-tests of arithmetic, strings, lists, maps and the collector, then halt | `kernel/helm/main.cap` |
| The boot test and its negative cases | `tests/helm/boot.sh`, `tests/helm/*.cap` |

The image is written by the Capstan compiler alone: no C compiler, assembler, linker or boot
loader is involved. The Linux target's output is unchanged byte for byte.

## 2. How it boots

1. **PVH entry.** The ELF image carries a PVH note (`XEN_ELFNOTE_PHYS32_ENTRY`) in place of the
   Linux stack header. QEMU's `-kernel` loads the segments at their physical addresses and enters
   the note's address in 32-bit protected mode with paging and interrupts off.
2. **32-bit entry** (hand-encoded bytes, each commented in `emit_kernel_entry`):
   - sets up COM1 at 115200 8N1;
   - checks CPUID for long mode and no-execute, and refuses to continue without them (exit code 2);
   - builds page tables at 0x01000000 that identity-map the first GiB with 2 MiB pages: the code
     segment's pages are present and executable but **not writable**, and every other page is
     writable and **no-execute**;
   - enables PAE, FXSR, long mode, no-execute, paging and write protection (which also binds the
     kernel itself), loads a GDT whose descriptors have their accessed bits preset (the CPU never
     writes to read-only pages), and jumps to 64-bit code.
3. **64-bit entry** loads the data segments, an 8 MiB stack and an IDT whose 32 exception gates
   all lead to one handler that reports "CPU exception" and halts (exit code 3, nothing
   resumed), so an exception from here on is reported rather than resetting the machine. Then it
   checks the boot information (step 4). It builds the initial stack a Linux
   program expects (no arguments, no environment) and jumps to the ordinary `_start`.
4. **H0-C1: the memory map.** QEMU passes the address of a PVH `start_info` structure in `ebx`;
   the entry keeps it in `ebp`. Before anything uses memory above the page tables, the 64-bit
   entry reads it through a bounded view, with no stack: the structure and its memory map must lie
   below the image (QEMU puts both in the first 64 KiB), the magic number must match, the version
   must be 1 or later (so the map is present), and the map must have 1 to 128 entries. Nothing in
   them is read until those bounds hold. One usable-RAM entry must then cover the whole fixed
   layout, 4 MiB to 768 MiB; otherwise the kernel reports "no PVH memory map with RAM from 4 MiB
   to 768 MiB" and halts with exit code 4. The check needs no overflow-prone sums: an entry's
   start is bounded before its size is compared.
5. **The program runs as usual.** The runtime's system calls are answered inside the image by
   `ksys`, reached by a call instruction where the Linux target has `syscall`:

| Call | Kernel answer |
|---|---|
| write to standard output or error | the serial port |
| mmap | zeroed memory from a 256 MiB region at 0x20000000, never reused; ENOMEM when exhausted |
| getrlimit, sysinfo | an 8 MiB stack; 64 MiB of memory, so the heap limit is 48 MiB |
| getrandom | the CPU's RDRAND; without it the runtime stops (no secure randomness, status 103) |
| exit | the status goes to QEMU's isa-debug-exit port, then the CPU halts with interrupts off |
| anything else | ENOSYS: there are no files, clock or network in the kernel yet |

Every run-time check of the language works unchanged in kernel mode: a failure prints its message
and CWE on the serial port and halts with status 101.

## 3. What the boot test proves

`tests/helm/boot.sh` (about 12 s) checks:

1. the image is **reproducible** (built twice, identical) and its layout is right (two load segments,
   r-x and rw-, physical equal to virtual addresses, a PVH note pointing into the code);
2. it **boots** on `-cpu max`, its self-tests pass, and it halts cleanly;
3. a failed overflow check stops it with the **CWE-190** message, and execution does not continue;
4. unbounded recursion stops at the stack limit with **CWE-674**, not past the end of the stack;
5. a CPU **without no-execute** is refused before paging is enabled;
6. a CPU **without RDRAND** is refused by the runtime;
7. a machine with **too little memory** (512 MiB) is refused from the memory map, before the
   kernel's stack or memory region is touched;
8. an **NMI** delivered to a running kernel reaches the exception handler, which reports and halts;
9. QEMU's own page-table listing shows **no page both writable and executable**, and no code page
   writable.

If QEMU is not installed, `tests/run.sh` reports the gate as deferred, never as passed.

In CI the `Helm boot` workflow (`.github/workflows/helm-boot.yml`) installs QEMU and runs the test
on every push to main and every pull request; there a deferral fails the job.

## 4. Assumptions and limits (H0-C)

- **A fixed layout, now checked.** The layout is fixed (code at 0x400000, page tables at
  0x01000000, data at 0x10000000, stack below 0x20000000, memory region 0x20000000 to
  0x30000000). Since H0-C1 the kernel refuses to run unless the PVH memory map shows usable RAM
  over all of it (in QEMU, about 772 MiB or more), but it does not yet use the map to choose the
  layout. The page tables at 16 MiB are written before the check, from the 32-bit entry, so on a
  machine with less than 16 MiB those writes would go nowhere before the refusal.
- **RDRAND is the only randomness source.** It is enough for hash-map keys; it is not a decision about
  Seachest's entropy in the kernel, which needs its own design.
- **No interrupts** are enabled, and the only device is the serial port, by polling.
- **The entry code and `ksys` are new trusted machine code**, hand-encoded and reviewed only by their
  author. The boot test exercises them; nothing proves them. They join the native backend's routines
  in the NATIVE-BACKEND boundary.
- **Exit through port 0xf4** is a test adapter (QEMU's isa-debug-exit). On other machines the write
  goes nowhere and the CPU halts.

## 5. Next steps

1. ~~H0-C1: read the PVH memory map through a bounded view, and refuse to run without enough
   memory.~~ Done (§2, step 4).
2. Install the memory layout from the map rather than fixed addresses.
3. ~~Independent review of the entry code and `ksys`.~~ Done on 7 December 2026 by a separate
   Claude agent that had not seen the code written. It disassembled the built image and found
   no bug: every hand-encoded instruction and jump, the page tables, the memory-map bounds,
   `ksys`'s register use and arithmetic, and the IDT and GDT encodings are as commented. Its
   main risk, no IDT during the memory-map check, is fixed in H0-C1 (§2, step 3). Still open
   from it, in order:
   - a TSS with an IST stack for double faults, NMI and machine checks, and CR4.MCE, so that no
     fault can reset the machine;
   - a not-present guard page below the stack, so stack overflow is stopped by the hardware as
     well as by the runtime's limit;
   - the page tables and IDT mapped read-only once built (the mmap state moved out of their
     2 MiB page first);
   - smaller points in `ksys`: EINVAL for a zero-length mmap, a cap on write's length, a check
     for RDRAND returning all ones, and noting that the call clobbers the flags.
4. H1: user mode and the first address space.
