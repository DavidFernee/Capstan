# ARM64 A0/A1 — isolated encoder, byte emission and branch fixups

This research lane does not modify the production compiler or S1 acceptance, and adds no
production dependency: LLVM and GNU tools are used only as test oracles. No machine code is
executed here. It is one step towards native AArch64 targets, including iOS and Android for Aldis.

## Contents

| File | Stage | What it is |
|---|---|---|
| `encoder.cap` | A0 | MOVZ (64-bit), ADDS and SUBS (64-bit shifted register, LSL #0), B.VS, RET. Each returns an opaque `A64Insn` (its word through `a64_word_of`), or `none` |
| `bytes.cap` | A1 | the opaque buffer `A64Code`: `a64_code` (bounded), `a64_append`, `a64_append_bvs_placeholder`, `a64_patch_bvs` (single-assignment B.VS fixup), `a64_read_word`, `a64_bytes` (a copy, refused while a placeholder is unresolved) |
| `encoder_test.cap` | A0/A1 | the original 19 vectors, boundary, exhaustive property, emission and fixup tests; failure atomicity is checked after every rejected call |
| `forge/`, `forge.sh` | A0/A1 | inexpressibility check: ten programs that forge an instruction word or reach into a buffer must each be refused by the compiler with the named error; a control program doing the same through the API must compile and run |
| `oracle_dump.cap`, `oracle.py` | A0 | independent comparison with LLVM and GNU (see `ORACLE.md`) |
| `mutate.sh` | A0/A1 | seeded-defect check: 32 mutants must each make the tests fail (one further mutant is documented as equivalent) |
| `mrs_check.py`, `mrs_fetch.sh` | A2 | decodes every encoding with Arm's own machine-readable specification (AARCHMRS `Instructions.json`, pinned by release and sha256, fetched from Arm in CI); see `ORACLE.md` and `PROOF-ROUTE.md` |
| `.github/workflows/arm64-a0.yml` | — | runs all of the above on `ubuntu-24.04` |

## Contracts

- Every function validates all of its inputs before any arithmetic or mutation; no input, including
  the `int` extremes, can trap. Registers are 0..30: register 31 means SP or XZR depending on the
  instruction and needs its own API.
- **Only encoder words can be emitted.** `A64Insn` and `A64Code` are `opaque` structs: no other
  file can construct an instruction word, change one, or write a byte into a buffer. Arbitrary,
  reserved or unallocated words, misaligned or partial words and out-of-range bytes are therefore
  not expressible through this API, rather than checked for at run time; `forge.sh` checks that
  each way of trying is a compile error.
- `a64_bvs(0)` is refused: a branch to itself would loop forever on overflow, and its word is the
  fixup placeholder, which only `a64_append_bvs_placeholder` emits.
- `a64_append`, `a64_append_bvs_placeholder` and `a64_patch_bvs` either succeed or leave the buffer
  unchanged.
- `a64_patch_bvs` accepts only a placeholder appended to the same buffer and not yet resolved, and a
  target that is another instruction already in the buffer. A resolved branch cannot be silently
  redirected, and no other word can be rewritten. A forward branch is therefore patched after its
  target instruction has been appended. Finding the placeholder is a linear search over the
  buffer's placeholders; a backend with many fixups will need an index.
- **No unresolved placeholder can be published.** An unresolved placeholder branches to itself, so
  `a64_bytes` refuses to return the code while any is pending.
- ADDS/SUBS are not checked arithmetic by themselves: lowering must branch on V to a safe stop
  before the result is published. RET is not a control-flow integrity guarantee.

## Reproduce

```sh
make native                                   # C-free compiler; both fixpoints must be reached
./build/capstanc-native native --strict -o build/a64_test --rt lib/native/rt.cap \
    research/arm64/encoder.cap research/arm64/bytes.cap research/arm64/encoder_test.cap
chmod 755 build/a64_test && ./build/a64_test  # prints "arm64 A0/A1: all checks passed"
research/arm64/forge.sh build/capstanc-native
research/arm64/mutate.sh build/capstanc-native
python3 -I research/arm64/oracle.py --capstanc build/capstanc-native   # needs llvm-mc and aarch64-linux-gnu binutils
research/arm64/mrs_fetch.sh build/aarchmrs                              # needs access to developer.arm.com
python3 -I research/arm64/mrs_check.py --instructions build/aarchmrs/Instructions.json
```

## Review record (2026-12-07, Claude)

Results at the review: the original 19 vectors passed unchanged under the native compiler; the
added tests (exhaustive over every ADDS/SUBS register triple, every MOVZ imm16 and shift, every
B.VS displacement, plus boundaries and fixups) all pass; 27 of 27 non-equivalent mutants are
killed; and 846,645 encodings agree with LLVM 18.1.3 and GNU Binutils 2.42 in both directions.

Defects found and corrected:

1. `bytes.cap` did not compile: `scale *= 256` (Capstan has `+=` and `-=` only). A1 had never been
   compiled.
2. `a64_patch_bvs` accepted any B.VS, so an already resolved branch could be silently redirected,
   and a zero displacement left a word indistinguishable from a placeholder. It now accepts only the
   placeholder and refuses a zero displacement.
3. `encoder_test.cap` stopped at the first failure without saying which vector failed, and bound an
   unused variable (CWE-563 warning). Every check now reports its identifier and all checks run.
4. Encodings used opaque decimal constants added together; they now use hexadecimal bases and
   explicit field shifts, so each field can be read against the architecture. Behaviour is
   unchanged (the oracle confirms every word).

No defect was found in the five A0 encodings themselves.

## Review record (2026-12-10, Claude, at David's instruction)

Under the design rule that vulnerabilities should be inexpressible, the API was tightened rather
than the run-time checks extended. The five encoders themselves already refused every out-of-range
immediate, register 31 and every displacement outside B.VS's reach, and none of them can produce a
reserved or unallocated encoding (MOVZ `hw` is always valid for the 64-bit form; ADDS/SUBS use
shift type LSL and `imm6` = 0). What was expressible:

1. `a64_append_word` took any `int` in 0..2^32 - 1, so any word, including reserved and
   unallocated encodings, could be emitted; the buffer was a plain `List<int>` that any code could
   write. Now encoders return the opaque `A64Insn` and the buffer is the opaque `A64Code`.
2. `a64_bvs(0)` encoded a branch to itself (an infinite loop on overflow) with the same word as the
   placeholder, and nothing stopped a buffer with an unresolved placeholder from being used. Now
   `a64_bvs(0)` is refused, placeholders are recorded where they are appended, and `a64_bytes`
   refuses while any is unresolved.

Test changes, each because the state it exercised is no longer expressible: the emission tests
that appended arbitrary words (`0x12345678`, `-1`, `2^32`) or wrote non-byte entries into a list,
and the fixup tests that wrote `B.EQ`/`BC.VS` words or a corrupt byte into the buffer, are replaced
by `forge.sh`, which checks that forging a word, writing to a buffer (its bytes, limit, placeholder
sites or pending count) or reaching the placeholder's word does not compile. The boundary
vector `b bvs 0` now expects a refusal (it expected `0x54000006`); the oracle lists it as the one
refusal by policy, which the assemblers accept. The 19 original vectors are unchanged and pass.
Mutants for the removed run-time checks are replaced by mutants for the new ones (32 killed, one
documented equivalent). The oracle agrees on all 846,644 words with LLVM 18.1.3 and GNU Binutils 2.42.

## Limitations

- Agreement with two assemblers is evidence, not proof. No formal instruction semantics and no
  proof of the encoder exist yet; nothing here is a formal correctness claim.
- Five instruction forms only; no other addressing modes, 32-bit (`W`) forms, loads, stores or calls.
- Nothing is executed: no ELF or Mach-O image, no QEMU run, no AAPCS64 calling convention.
- The tests run as `main` programs because the native backend has no `test` runner.
- The B.VS fixup range is ±1 MiB; longer reach needs a branch island or an inverted branch over `B`.
- For Aldis on iOS and Android, later stages need: x18 reserved (platform register on Apple,
  shadow call stack on Android) in the register allocator, PAC/BTI for return and indirect-branch
  integrity, Mach-O for iOS and ELF with Android's loader requirements, and each store's code
  signing and packaging.

## Next

Follows the stages in `PROOF-ROUTE.md` (R1–R4 accepted 8 December 2026): A3 more instruction
forms with `a64dec` HOL definitions generated from AARCHMRS and round-trip proofs; A4 ELF image,
QEMU execution and AAPCS64; A5 the `a64m` model validated against the Sail emulator; A6 the model
compiler's correctness against `a64m`.
