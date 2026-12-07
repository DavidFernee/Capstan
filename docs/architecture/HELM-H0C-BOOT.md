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
3. **64-bit entry** loads the data segments and an 8 MiB stack, installs an IDT whose 32 exception
   gates all lead to one handler that reports "CPU exception" and halts (exit code 3, nothing
   resumed), builds the initial stack a Linux program expects (no arguments, no environment), and
   jumps to the ordinary `_start`.
4. **The program runs as usual.** The runtime's system calls are answered inside the image by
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
7. an **NMI** delivered to a running kernel reaches the exception handler, which reports and halts;
8. QEMU's own page-table listing shows **no page both writable and executable**, and no code page
   writable.

If QEMU is not installed, `tests/run.sh` reports the gate as deferred, never as passed.

In CI the `Helm boot` workflow (`.github/workflows/helm-boot.yml`) installs QEMU and runs the test
on every push to main and on pull requests that touch the compiler, the native runtime, the kernel
or the boot test; there a deferral fails the job.

## 4. Assumptions and limits (H0-C)

- **At least 1 GiB of RAM.** The layout is fixed (code at 0x400000, page tables at 0x01000000, data at
  0x10000000, stack below 0x20000000, memory region 0x20000000 to 0x30000000), and the boot
  information's memory map is not read yet. Reading it safely needs the bounded memory views of
  `HELM-H0B-BAREMETAL-FEASIBILITY.md` §4.1; that is the next step (H0-C1).
- **RDRAND is the only randomness source.** It is enough for hash-map keys; it is not a decision about
  Seachest's entropy in the kernel, which needs its own design.
- **No interrupts** are enabled, and the only device is the serial port, by polling.
- **The entry code and `ksys` are new trusted machine code**, hand-encoded and reviewed only by their
  author. The boot test exercises them; nothing proves them. They join the native backend's routines
  in the NATIVE-BACKEND boundary.
- **Exit through port 0xf4** is a test adapter (QEMU's isa-debug-exit). On other machines the write
  goes nowhere and the CPU halts.

## 5. Next steps

1. H0-C1: read the PVH memory map through a bounded view, and refuse to run without enough memory.
2. Install the memory layout from the map rather than fixed addresses.
3. Independent review of the entry code and `ksys`.
4. H1: user mode and the first address space.
