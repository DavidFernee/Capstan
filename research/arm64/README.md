# ARM64 A0 — isolated encoder

This research lane does not modify the production compiler or S1 acceptance.
The encoder returns an optional unsigned 32-bit instruction word represented
in a checked Capstan int. Register 31 is intentionally rejected. ADDS/SUBS
are not checked arithmetic by themselves: future lowering must branch on V
to a safe-stop before committing a result. RET is not a control-flow integrity
guarantee. No machine code is executed here.

Acceptance: compile encoder and test together, run all 19 vectors, independently
compare encodings against an AArch64 assembler/disassembler, add boundary and
property tests, and record exact tool versions and commit. External tools are
test oracles only, not production emitter dependencies. Tests are not yet
wired into standard CI. No proof or executable target claim is made.

Next: little-endian byte emission, checked branch fixups, minimal Linux ELF
image with RX code and non-executable stack, QEMU execution, AAPCS64 and
formal instruction semantics. Integration must preserve CCAM contracts and
avoid duplicating the frontend.
