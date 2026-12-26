# G1 WP6: interface I06, the executable, v0.1.0 (freeze candidate)

- **Status:** freeze candidate, re-grounded for the G1 close on 23 December 2026, awaiting
  acknowledgement by David or an outside reviewer he engages, under the G1 action plan
  (`G1-ACTION-PLAN.md`). David decided findings R1 and R3 of the re-grounding section on 23
  December 2026: I06 v0.1.0 specifies a static position-independent executable, and the present
  fixed-address emitters are a recorded code gap (G1-C6); layout S is specified in both its
  emitter and its published form (G1-C4). Still unmet: the acknowledgements, and the conditions of
  `G1-DECISION-RECORD.md` §6. Met since: integration train 4, whose published image §3.1
  describes, merged to `main` on 25 December 2026 (UTC, `dfc764e2`), and the citations were
  re-checked at `main` `8625c498` (`G1-POST-MERGE-CITATIONS.md`). David's decisions on every question this
  contract raised are written in (§13; the record is `G1-OPEN-DECISIONS-PROPOSED.md`). It becomes
  frozen when the acknowledgements in §13 are recorded, by David or an outside reviewer he
  engages; until then nothing here is normative. It is stacked on WP3 (I03, `G1-WP3-I03-CONTRACT.md`, pull request #1004): the
  executable is what produces the I03 record.
- **Author:** Claude (review session, native-programme sub-agent).
- **Interface:** I06, from encoded machine code and its fixups to the bytes of an executable file,
  and from those bytes to the decision of an image validator (architecture RFC §3.6 and §4;
  `INTERFACE-CONTROL.md`, "Machine code, relocations, object/load"). It replaces the I06 half of
  the candidate `G1-I06-I07-CONTRACT.md`.
- **Producers:** Native (the emitters and their fixup code). **Consumers:** Formal (the proof
  relation), Security (the image's permissions and the validator), Integration (publication and
  reproducibility), and I07, which binds these bytes to a certificate.
- **Grounding:** first grounded at `main` commit `70d66f35` (9 December 2026); re-grounded at
  `main` commit `66ea208b` and at integration train 4's head `1a4204ec` (23 December 2026; see the re-grounding section).
  Paths and line numbers are those of `66ea208b` unless a reference names train 4. Where the
  candidate and the code disagree, §11 records it as a finding, and the re-grounding section records what changed
  since; nothing was chosen silently.

## 1. Version and identity

This contract is **I06 v0.1.0**. It specifies the executables the native backend must write
without an assembler or a linker: **static position-independent executables** (static-pie) [G1-C6, David, 23 December 2026].
It also describes, in §3.1 and §3.2, the fixed-address `ET_EXEC` images the repository writes
today. Those images do **not** conform to I06 v0.1.0: they are a recorded code gap (spec Annex
E.1.2, as train 4 writes it), and

- the gap blocks the native backend (layouts S and P alike) from becoming the default route or a
  release route until native position-independent executables land;
- no fixed-address image may be published, or cited, as conforming to I06. A validator, test or
  certificate that accepts one establishes at most that it is the present gap form (§5.2, §5.3).

Freezing a fixed-address image as a conforming profile, even an interim one, would make a load
address an attacker can predict part of the interface; under v0.1.0 a conforming image cannot
express one (decision 4 of 15 December 2026; spec §15.1).

**Target profile (decision D-G1-6).** David decided on 6 December 2026 that the first frozen target
is Linux x86-64, direct static ELF only, with macOS and Windows as later profiles. In I06 v0.1.0
that profile is:

| Property | Value | Where |
| --- | --- | --- |
| Operating system | Linux; the program makes its own system calls | `compiler/native.cap` lines 1–5; `verification/ccam_direct_elf.cap` lines 59–63 |
| Machine | x86-64 (`e_machine` 62), 64-bit (`EI_CLASS` 2), little-endian (`EI_DATA` 1) | `native.cap` lines 4303–4313; `verification/native_elf64.cap` lines 35–40 |
| File type | `ET_DYN` (3), static-pie: `DT_FLAGS_1` has `DF_1_PIE`; every address in the image is relative to a load base chosen by the loader at random for each execution (§3.0) [G1-C6, David, 23 December 2026] | required; not implemented. The present emitters write `ET_EXEC` (2) at fixed addresses (`native.cap` lines 4303–4313; `native_elf64.cap` lines 35–40): the code gap of Annex E.1.2 |
| Linking | static; no `PT_INTERP`, so no dynamic loader starts the image; no `DT_NEEDED`, so no library is loaded; no external symbol; the compiler writes the whole file; no section headers [G1-C6, David, 23 December 2026] | `native.cap` lines 4316 and 4321–4323; `native_elf64.cap` lines 43 and 48–50 (no interpreter and no library today) |
| Memory protection | W^X: no segment, and no page, is both writable and executable at any time, during relocation included; the stack is not executable (`PT_GNU_STACK` without `PF_X`); RELRO: every page written by start-up relocation is read-only before any program code runs (`PT_GNU_RELRO`) [G1-C6, David, 23 December 2026] | W^X and the stack: §3.1, §3.2 (D05, D06; C04, C06, C11). RELRO: no image has load-time relocation today |
| Page size | 4,096 bytes (`p_align` of each load segment) | `native.cap` line 4293; `native_elf64.cap` line 58 |
| Build host | the same profile: the driver refuses any host but Linux x86-64 | `bin/capstan` lines 137–140 |

Two image **layouts** exist in that profile, written by different emitters and checked by
different validators. This contract specifies both and identifies each by a letter. Each must
meet §3.0 in its conforming form; §3.1 and §3.2 give each layout's present fixed-address form,
which is the gap [G1-C6, David, 23 December 2026]. **I06 v0.1.0
freezes both, as two named layouts, and freezes the structure of the image only** (finding F01;
decision Q1, §13). The shape of the machine code inside an image is not frozen: the native code
generator's emitted code will change, and the compiler-correctness theorems 4 to 6 are re-proved
once for the final shape. Where this contract shows what the code looks like today it says "the
current emitter", and that text is description, not requirement.

| | Layout S (scalar) | Layout P (production) |
| --- | --- | --- |
| Command | `capstan-test native --direct`: the test toolchain only since 14 December 2026; the production CLI refuses `--direct` (`bin/capstan` lines 92–98; re-grounding R2) | `capstan native --x64` (`capstanc native`) |
| Emitter | `verification/ccam_direct_elf.cap` with `native_elf64.cap` and `native_link_model.cap` | `compiler/native.cap` (`elf_header`, `elf_image`, lines 4296–4353) |
| Input | a validated I02 scalar CCAM program | the checked syntax tree; it does not pass through CCAM (`docs/assurance/NATIVE-BACKEND-ASSURANCE.md` §2) |
| Used by | I03's reference producer (WP3 §1) | the #871 artifact theorem (I07), `tools/native_check.cap`, #879 |
| Validator | `valid_direct_image`, a Python test function (`tests/unit/native_direct_elf.py` lines 11–24) | `tools/native_check.cap` |

Outside I06 v0.1.0, and never accepted as a v0.1.0 executable:

- the assembler-backed path (`capstan native` with neither flag), whose output is assembly text
  passed to `as` and `ld` (`bin/capstan` lines 231–242);
- the Helm kernel image (`capstanc native --kernel`), whose third program header is a PVH note
  (`native.cap` lines 4326–4336); layout P's validator rejects it by its stack-header check;
- the one-header image of `native_elf64_image` without a stack header (`native_elf64.cap` lines
  15–17), used only by `verification/native_exit_image.cap`;
- macOS and Windows executables, shared objects, relocatable objects, dynamic linking, an
  interpreter, thread-local storage and external symbols. None may be inferred from either layout;
- an image at fixed addresses (`ET_EXEC`), including both layouts' present forms (§3.1, §3.2). It
  is never accepted as a conforming v0.1.0 executable [G1-C6, David, 23 December 2026].

A change to any value in §3 to §7 is a new I06 version, except a value this contract marks as
the current emitter's.

## 2. Inputs and outputs

- **Input to the producer:** encoded machine-code bytes, each 0..255; a set of code labels with
  their positions; a list of rel32 fixups, each naming a 4-byte field and a label; the entry
  position; and, for layout P, the data bytes with the collector's tables.
- **Output of the producer:** the exact bytes of one executable file, or a rejection that
  publishes no executable. Layout P may also write a symbol map: one line of sixteen lowercase
  hexadecimal digits, a space and a name per function and runtime routine, sorted, with runtime
  routines marked `rt:` (`native.cap` lines 4380–4392).
- **Input to the validator:** the bytes of one file and, for layout P, optionally the symbol map.
- **Output of the validator:** *accepted*, *rejected* (the image breaks a check of §5) or *not
  examined* (the file could not be read). `native_check` reports these as exit status 0, 1 and 2
  (`tools/native_check.cap` lines 198–210 and 241–249).

The candidate also asks for a canonical mapping from each input instruction and relocation to its
byte range. Neither emitter produces one (finding F08).

## 3. Image schema

All integers are little-endian. Offsets are from the start of the file.

### 3.0 Required structure of a v0.1.0 image (static-pie) [G1-C6, David, 23 December 2026]

Every conforming image, of either layout, has this structure. I06 v0.1.0 freezes the structure
of the image only (decision Q1): the byte offsets of a conforming emitter's headers are that
emitter's, and each must satisfy every rule below and be accepted by the validator of record.

1. **Header.** `e_ident` as in §3.1; `e_type` 3 (`ET_DYN`); `e_machine` 62; `e_version` 1;
   `e_shoff` 0 and no section headers; `e_entry` an offset from the load base, inside the code,
   after the headers.
2. **Program headers**, a closed set: one or more `PT_LOAD`; exactly one `PT_DYNAMIC`; exactly one
   `PT_GNU_STACK` with flags 6 (read, write; never execute); exactly one `PT_GNU_RELRO` if the
   image has any load-time relocation, and none otherwise. No `PT_INTERP`, `PT_TLS`, `PT_NOTE` or
   any other type.
3. **Addresses.** The lowest `PT_LOAD` has offset 0 and address 0; every address in the image
   (`e_entry`, `p_vaddr`, a relocation's offset and addend, a dynamic entry) is an offset from the
   load base. No field of the image, and no byte of its code, holds an absolute address.
4. **Segments.** Each `PT_LOAD` lies inside the file; its offset is congruent to its address
   modulo 4,096; virtual ranges do not wrap or overlap; memory size equals file size (no
   zero-filled tail). No `PT_LOAD` is both writable and executable, and no page is mapped by both
   a writable and an executable segment.
5. **Dynamic section**, a closed list of entries: `DT_FLAGS_1` with `DF_1_PIE` set and no other
   flag; when the image has load-time relocations, `DT_RELA`, `DT_RELASZ` and `DT_RELAENT` (24);
   and the terminating `DT_NULL`. No `DT_NEEDED`, `DT_SONAME`, `DT_RPATH`, `DT_RUNPATH`, symbol or
   string table, `DT_INIT`, `DT_FINI` or init or fini array, `DT_TEXTREL`, `DF_TEXTREL`, or any
   other entry. The section lies in a non-executable or a read-only part of a `PT_LOAD`; nothing in
   the image reads it except start-up relocation.
6. **Relocations at load** (§4): `R_X86_64_RELATIVE` only, each into a non-executable page covered
   by `PT_GNU_RELRO`.
7. **Start-up.** Before any program code runs, fixed platform code (not the program's) applies the
   image's relocations and makes the `PT_GNU_RELRO` pages read-only, and the platform prologue
   checks ASLR and DEP (§3.1, published form; spec §15.1). No code of the program, and no library,
   runs before both are done.

None of this is implemented: no emitter writes a conforming image, and no validator checks one
(§5.6). The two present forms below are the gap.

### 3.1 Layout S

A 176-byte header (the 64-byte ELF header and two 56-byte program headers) followed by the code,
and nothing else. The file is 177 to 1,048,752 bytes.

| Offset | Width | Field | Value |
| ---: | ---: | --- | --- |
| 0 | 16 | `e_ident` | `7f 45 4c 46 02 01 01` and nine zero bytes |
| 16 | 2 | `e_type` | 2 |
| 18 | 2 | `e_machine` | 62 |
| 20 | 4 | `e_version` | 1 |
| 24 | 8 | `e_entry` | `0x4000b0`: the first code byte |
| 32 | 8 | `e_phoff` | 64 |
| 40 | 8 | `e_shoff` | 0 |
| 48 | 4 | `e_flags` | 0 |
| 52 | 2 | `e_ehsize` | 64 |
| 54 | 2 | `e_phentsize` | 56 |
| 56 | 2 | `e_phnum` | 2 |
| 58 | 6 | `e_shentsize`, `e_shnum`, `e_shstrndx` | 0, 0, 0 |
| 64 | 56 | load segment | type 1, flags 5 (read, execute), offset 0, address and physical address `0x400000`, file size and memory size both the file's length, alignment 4,096 |
| 120 | 56 | stack header | type `0x6474e551` (`PT_GNU_STACK`), flags 6 (read, write), five zero words, alignment 16 |
| 176 | 1..1,048,576 | code | the linked machine code |

Source: `native_elf64_image_with_stack`, `native_elf64.cap` lines 19–70, called with entry offset 0
and the stack header on (`ccam_direct_elf.cap` line 467).

The table above is the present, fixed-address form, which does not conform (§1, §3.0) [G1-C6, David, 23 December 2026].

**Two forms of layout S** [G1-C4, David, 23 December 2026]. Layout S has an emitter's image and a published image, and I06
v0.1.0 specifies both:

- **The emitter's image** is what `ccam_direct_elf.cap` returns: the headers and the linked code,
  with the entry at the first code byte. It is I03's reference producer's image and is never run
  as it stands. In the present form: entry `0x4000b0` (file offset 176), 177 to 1,048,752 bytes.
- **The published image** is what `bin/capstan-test native --direct` writes (`bin/capstan` lines
  251–257, train 4; `tools/ccam_startup.py wrap`, lines 102–128): the emitter's image, then bytes
  `0xcc` up to the next multiple of 16 bytes, then the platform prologue, the 3,926 bytes pinned in
  `tools/ccam_startup_x64.hex` (assembled from `runtime/capstan_startup_x64.s`). Its entry is the
  prologue's first byte, at the emitter image's length rounded up to 16; the prologue's last
  instruction is a `jmp rel32` to the emitter image's entry; the one load segment's file and
  memory size are the published length. In the present form: 4,118 to 1,052,678 bytes; for
  example a 4,294-byte image with `e_entry` `0x400170` (re-grounding R3). The prologue is fixed
  platform code outside the program (`G1-WP3-I03-CONTRACT.md` §4.2; `G1-WP5-I05-CONTRACT.md`
  §4.2): the same bytes in every image.

Only the published image is ever run or published. The one ceiling that binds both forms is the
published image's, 1,052,678 bytes, checked by the emitter or the wrap and by the validator alike
(N15); an image that already holds the prologue is never wrapped again (N16). In the conforming
form both images meet §3.0, with the same relationships between them, their addresses relative
to the load base, and the prologue itself position-independent.

### 3.2 Layout P

A 232-byte header (the ELF header and three program headers), the code, zero bytes up to the next
multiple of 4,096, then the data.

| Offset | Field | Value |
| ---: | --- | --- |
| 0 | `e_ident` | as layout S |
| 16 | `e_type`, `e_machine`, `e_version` | 2, 62, 1 |
| 24 | `e_entry` | `0x400000` + 232 + the position of `_start` in the code |
| 32 | `e_phoff`, `e_shoff`, `e_flags` | 64, 0, 0 |
| 52 | `e_ehsize`, `e_phentsize`, `e_phnum` | 64, 56, 3 |
| 58 | `e_shentsize`, `e_shnum`, `e_shstrndx` | 64, 0, 0 |
| 64 | code segment | type 1, flags 5, offset 0, address `0x400000`, file and memory size 232 + the code's length, alignment 4,096 |
| 120 | data segment | type 1, flags 6, offset the code segment's size rounded up to 4,096, address `0x10000000`, file and memory size the data's length, alignment 4,096 |
| 176 | stack header | type `0x6474e551`, flags 6, offset, addresses and sizes 0, alignment 4,096 |
| 232 | code | |
| data offset | data | fixed words, then literals, descriptors and the collector's tables |

Source: `native.cap` lines 34–36 (`NX_TEXT_BASE`, `NX_DATA_BASE`, `NX_HDR`) and 4285–4353.

The table above is the present, fixed-address form, which does not conform (§1, §3.0). In the
conforming form the code reaches the data `rip`-relative, and every word of the data that holds
an address (the collector's tables, the root table, the safepoint return addresses) is set by a
relative relocation at load and lies in a `PT_GNU_RELRO` page [G1-C6, David, 23 December 2026].

In both layouts the first load segment starts at file offset 0, so the header bytes are mapped
read and execute with the code. No segment has a memory size larger than its file size: there is
no zero-filled tail.

The current emitter of layout P places, at fixed offsets from `0x10000000`, the addresses of the
collector's root table (4,808), safepoint table (4,816), safepoint count (4,824) and free-block
descriptor (4,840) (`native.cap` lines 73–77 and 4357–4377). These offsets are the current
emitter's and are not frozen: they belong to the code generator and the runtime, and may change
with them. The requirement is the property that the collector's tables can be found from the
image alone and are well-formed (§5.1 item 7).

The current emitter also seals an image whose program uses Seachest: it writes into the data a
SHA-256 over the ELF header, the code and the fixed data (`nx_seal_seachest`, `native.cap` lines
4442–4461), which the runtime checks. That digest is the current emitter's, not an I07 digest, and
is not frozen (re-grounding R7).

## 4. The relocation domain

I06 v0.1.0 has two link-time fixup kinds, applied by the compiler, and one load-time relocation,
applied at start-up [G1-C6, David, 23 December 2026]:

| Kind | When | What it is |
| --- | --- | --- |
| **rel32** | link | the signed 32-bit displacement of an x86-64 `jmp`, `jcc` or `call`, from code to code |
| **riprel32** | link | the signed 32-bit displacement of a `rip`-relative memory operand, from code to data |
| **`R_X86_64_RELATIVE`** | load | a 64-bit data word set to the load base plus its addend |

No other kind is expressible in a conforming image. In particular an absolute address in the
code (an `imm32` or `imm64` operand that names a data or code address) is not a relocation of any
kind and cannot appear (§3.0 item 3).

**rel32.**

- **Equation.** For a 4-byte field at code position `F` and a target at code position `T`, the
  field holds `T − (F + 4)`, little-endian, two's complement. `P = F + 4` is the address of the
  next instruction, because in every form used the field is the last four bytes of its
  instruction. In ELF terms this is `S + A − P` with `S = T`, `A = −4` and `P = F`. Source:
  `native_rel32_encode(field + 4, target)` (`native_link_model.cap` line 54;
  `verification/native_relocation.cap` line 11) and `nx_patch_rel32` (`native.cap` lines 233–243,
  `next_ip = fix_at + 4`).
- **Range.** `−2,147,483,648 ≤ T − (F + 4) ≤ 2,147,483,647`, checked before any byte is written
  (`native_rel32.cap` lines 17–19; `native.cap` lines 224–227). A displacement outside the range is
  a rejection, never a truncation.
- **Scope.** Both `F` and `T` are positions in the code of the same image. Nothing is resolved
  against another object or a library. Because `F` and `T` move together with the load base, a
  rel32 needs no relocation at load.
- **Atomicity.** Every fixup is checked before the first one is applied. A failure publishes no
  bytes (layout S: `native_link_image` returns an empty list, lines 37–62) or leaves the code
  unpatched and reports a diagnostic (layout P: `nx_patch_code_fixups`, `native.cap` lines 254–271).

The layouts differ in what else they check:

| Check | Layout S (`native_link_image`) | Layout P (`nx_patch_code_fixups`) |
| --- | --- | --- |
| Operands bounded before subtraction | `0 ≤ F + 4, T ≤ 2^32` (`native_rel32.cap` lines 12–15) | not checked; Capstan's checked arithmetic stops the compiler on overflow |
| Field inside the image | `0 ≤ F ≤ size − 4` (line 40) | not checked; an index outside the list stops the compiler |
| Target inside the image | `0 ≤ T < size` (line 28) | not checked |
| Unresolved label | rejected (line 53) | rejected: "unresolved code label (internal error)" (`native.cap` line 258) |
| Duplicate symbol | rejected (lines 31–35) | cannot be expressed: a label is an index with one position |
| Overlapping fields | rejected (lines 43–47) | not checked |
| Counts | at most 256 symbols and 1,024 fixups (line 19) | no limit |

The stricter column is the contract. Where layout P checks less, §11 records it (finding F03).

**riprel32** [G1-C6, David, 23 December 2026]. For a 4-byte field at code position `F` in an instruction that ends at code
position `E` (`E ≥ F + 4`, since an immediate may follow the field), and a target at data address
`D`, the field holds `D − E`, little-endian, two's complement, where `D` and `E` are both offsets
from the load base. The range, operand and atomicity rules of rel32 apply unchanged; in addition
the field and `E` lie inside one instruction of the code, and `D` lies inside a data segment.
Because code and data move together with the load base, a riprel32 needs no relocation at load.

**`R_X86_64_RELATIVE`** [G1-C6, David, 23 December 2026]. An entry (offset `O`, addend `A`) sets the 8-byte word at `B + O` to
`B + A`, where `B` is the load base. `O` is a multiple of 8 and lies inside a non-executable page
covered by `PT_GNU_RELRO`; `A` lies inside a load segment. The entries are applied once, by fixed
platform start-up code, before any program code, and the `PT_GNU_RELRO` pages are then made
read-only; a page is never writable and executable at the same time, during relocation included.
No relocation targets the code (no text relocation). A word that holds an address and that the
program writes later is not a relocation target: the program sets it at run time with a
`rip`-relative address.

**The present form** [G1-C6, David, 23 December 2026]. The current emitter of layout P places absolute 32-bit data addresses
in instructions (`push imm32`, `mov r, imm32`), writing the final address `0x10000000 + offset`
itself because the data's address is fixed, and its data holds absolute addresses (the
collector's tables, `native.cap` lines 73–77 and 4357–4377). Neither emitter has a riprel32 fixup
or a load-time relocation. That is part of the code gap of §1, not a relocation kind of v0.1.0.
I07's first instance treats those operands as open fields (WP7 §3.3).

## 5. The image validator

### 5.1 What a v0.1.0 validator must establish

For either layout, before an image is accepted [G1-C6, David, 23 December 2026]:

1. every header field has the value §3.0 and the layout fix, read with bounded little-endian
   reads; `e_type` is 3 (`ET_DYN`), and an `ET_EXEC` image is rejected as non-conforming;
2. each segment lies inside the file, and the file holds nothing the layout does not describe;
3. the entry point is inside the code, after the headers; for layout S's published form, it is
   the first byte of the pinned platform prologue, whose bytes equal `tools/ccam_startup_x64.hex`
   and whose final jump reaches the emitter image's entry [G1-C4, David, 23 December 2026];
4. no segment is both writable and executable, no file page is mapped by both a writable and an
   executable segment, and the stack is not executable (`PT_GNU_STACK` present, flags 6);
5. virtual ranges do not wrap or overlap, the lowest load segment has offset 0 and address 0, and
   each load segment's file offset is congruent to its address modulo 4,096;
6. there is no interpreter, thread-local storage or program header other than those of §3.0
   item 2; the dynamic section holds only the entries of §3.0 item 5, with `DF_1_PIE` set and no
   `DT_NEEDED` and no text relocation;
7. every load-time relocation is `R_X86_64_RELATIVE`, at a multiple of 8, inside a
   non-executable page covered by `PT_GNU_RELRO`, with an addend inside a load segment; `PT_GNU_RELRO`
   is present exactly when there is a relocation, is page-aligned, and covers no executable page;
8. for layout P, the collector's tables are well-formed (§5.3, C15–C24, read relative to the
   load base);
9. the validator's own reads, counts and work are bounded (§7).

The candidate requires more: that the instruction encodings and control transfers themselves are
validated, and that the bytes executed are the bytes validated. No validator does either today.
They are stated in §5.5 and §6.3 as obligations, not as current checks (findings F05 and F07).
The instruction-level validation of §5.5 also establishes that no code byte holds an absolute
address (§3.0 item 3) [G1-C6, David, 23 December 2026].

§5.2 and §5.3 describe what today's validators check. Both check the present fixed-address form
(they require `e_type` 2 and the addresses `0x400000` and `0x10000000`), so their acceptance
establishes only that an image is in that form, never that it conforms to I06 v0.1.0. §5.6 lists
what a v0.1.0 validator of record adds or changes [G1-C6, David, 23 December 2026].

### 5.2 Layout S: what `valid_direct_image` checks today

It is a Python function in the test harness (`native_direct_elf.py` lines 11–24). The harness calls
it on every image before running it (line 43). It stands as a **test validator** and is not a
validator of record; the validator of record for layout S is `tools/native_check.cap`, extended
to this layout at G2 (finding F04; decision Q3, §13).

| ID | Check | Line |
| --- | --- | ---: |
| D01 | the file is 177 to 1,048,752 bytes | 13 |
| D02 | all sixteen bytes of `e_ident` | 16 |
| D03 | `e_type`, `e_machine`, `e_version`, `e_phoff`, `e_shoff`, `e_flags`, `e_ehsize`, `e_phentsize`, `e_phnum`, `e_shentsize`, `e_shnum`, `e_shstrndx` are exactly those of §3.1 | 18 |
| D04 | `0x4000b0 ≤ e_entry < 0x400000 +` the file's length | 20 |
| D05 | all eight fields of the load segment; file size and memory size both equal the file's length, so nothing follows the code and nothing is zero-filled | 22 |
| D06 | all eight fields of the stack header | 24 |

Every bit of the 176 header bytes is fixed by D02–D06, except that D04 accepts any entry inside the
code, where the emitter always writes `0x4000b0` (finding F06). It checks no code byte.

### 5.3 Layout P: what `tools/native_check.cap` checks today

It is a Capstan program that shares no code with the emitter (lines 5–9). Header checks run first;
the collector's tables are examined only if the headers raised no error, and function frames only
if a symbol map was given and nothing has failed (lines 211–214). Errors within a stage accumulate;
at most twenty are printed (line 247).

| ID | Check | Line |
| --- | --- | ---: |
| C01 | the four magic bytes; `EI_CLASS` 2; `EI_DATA` 1 | 87–89 |
| C02 | `e_type` 2; `e_machine` 62 | 90–91 |
| C03 | `e_phoff` 64; `e_shoff` 0; `e_phentsize` 56; `e_phnum` 3; `e_shnum` 0 | 92–96 |
| C04 | code segment: type 1; flags exactly 5; offset 0; address `0x400000` | 100–103 |
| C05 | code segment: memory size equals file size; the size is not negative and not larger than the file | 104–106 |
| C06 | data segment: type 1; flags exactly 6; address `0x10000000`; memory size equals file size | 109–114 |
| C07 | data segment: file offset is a multiple of 4,096 | 115 |
| C08 | data segment: file offset is not below the code segment's size | 116 |
| C09 | data segment: at least 4,888 bytes, and inside the file | 117 |
| C10 | `0x400000` + the code segment's size does not exceed `0x10000000` | 118 |
| C11 | stack header: type `0x6474e551`; flags exactly 6 | 121–122 |
| C12 | `0x400000 + 232 ≤ e_entry < 0x400000 +` the code segment's size | 123 |
| C13 | every multi-byte read is of 1 to 7 bytes inside the file; a 64-bit field at or above 2^63 reads as −1 and so fails its comparison | 43–57 |
| C14 | the file is at most 268,435,456 bytes; a larger or unreadable file is *not examined* (status 2) | 31, 204–209 |
| C15 | safepoint table: the count is 0 to 10,000,000 and the table of 16-byte entries is inside the data | 133–138 |
| C16 | safepoint return addresses are strictly increasing | 143 |
| C17 | each return address is in `0x400000 + 237 ..` the end of the code segment (inclusive) and the byte five before it is `0xe8` (`call rel32`) | 145–149 |
| C18 | each safepoint record is inside the data, with a count of 1 to 65,536 | 150–152 |
| C19 | each stack position in a record is 0 to 65,536 | 154–157 |
| C20 | root table: a count of 0 to 1,000,000, inside the data | 160–163 |
| C21 | each root is the address of an 8-byte word inside the data, a multiple of 8 | 165–168 |
| C22 | the free-block descriptor's 16 bytes are inside the data | 170 |
| C23 | with a map: each function not marked `rt:` begins `55 48 89 e5 68` (`push rbp; mov rbp, rsp; push imm32`) | 175–179 |
| C24 | with a map: the pushed descriptor is inside the data with a count of 0 to 65,536, and each entry is a multiple of 8 in −1,048,576..−16 or 16..1,048,576 | 181–192 |

C17, C23 and C24 check the shape of the code the current emitter produces: a `call rel32`
immediately before each safepoint's return address (C17), and the prologue
`push rbp; mov rbp, rsp; push imm32` through which the frame descriptor is found (C23, and so
C24). They are what `native_check` does today for today's code shape. They are not requirements
of I06 v0.1.0. The requirement is the property of §5.1 item 7, and the checks that establish it
follow the code generator's final shape.

C04, C06, C07 and C08 together give W^X at the page level: the code's last page ends at or before
the data's first, in the file and in memory. C03, C04, C06 and C11 fix the three program headers,
so an interpreter, a dynamic section or thread-local storage cannot appear.

### 5.4 What the contract requires and `native_check` does not check

| ID | Not checked today | Consequence |
| --- | --- | --- |
| G01 | `e_ident` bytes 6 to 15 (`EI_VERSION`, OS ABI, padding); `e_version`; `e_flags`; `e_ehsize`; `e_shentsize`; `e_shstrndx` | an image differing from §3.2 in these fields is accepted (§5.1 item 1) |
| G02 | `p_paddr` and `p_align` of every header; the offset, addresses and sizes of the stack header | as G01 |
| G03 | that the data's file offset is the *first* multiple of 4,096 after the code, and that the bytes between are zero | padding of any length and content is accepted (item 2) |
| G04 | that the file ends where the data ends | trailing bytes are accepted (item 2) |
| G05 | any code byte other than the five prologue bytes of mapped functions and the one byte before each safepoint | instruction encodings and control transfers are unvalidated (§5.5) |
| G06 | that any rel32 field reaches an instruction boundary inside the code | the relocation equation is unchecked in the image |
| G07 | that every call that needs a safepoint has one, and that a record lists every live reference | root completeness is outside the validator (`NATIVE-BACKEND-ASSURANCE.md` §6 item 2) |
| G08 | that a safepoint record's positions lie inside its function's frame | only the range 0..65,536 is checked |
| G09 | malformed symbol-map lines: a line that is not sixteen lowercase hexadecimal digits, a space and a name is skipped, not reported (lines 219–240); an empty map checks no function | a damaged or foreign map weakens C23–C24 silently |
| G10 | that the symbol map belongs to this image | nothing binds the two files; I07 must |
| G11 | a bound on work: C15 and C18 allow 10,000,000 entries that may all name one 65,536-word record, about 6.6 × 10^11 word reads | no work budget or deadline (X10; §7) |
| G12 | the data minimum is 4,888 bytes, but the emitter's fixed area is now 5,056 (`ND_FIXED_END`, `native.cap` line 104; it was 4,984 at `70d66f35`) | an image whose data ends inside the fixed area is accepted |
| G13 | that the bytes later executed are the bytes validated | §6.3 |

For layout S the corresponding gaps are G05, G06 and G13, and that the validator is test code in
Python and not a tool of record (finding F04).

### 5.5 Instruction-level validation

"ELF structure alone does not prove code safety" (the candidate). I06 v0.1.0 states the obligation
and no more: a conforming validator of record must, before an image is accepted for an assured
profile, decode the code from the entry and from every label, accept only the encodings its
emitter's templates use, and check that every control transfer reaches an instruction boundary
inside the code. No such validator exists. The one in-logic statement about emitted bytes is the
#871 theorem, for 217 bytes of one image (WP7 §9). **This is an obligation of v0.1.0**, due with
the re-proof of theorems 4 to 6 for the final code shape, so that the validator is written once,
against the encodings that shape uses (decision Q5, §13).

### 5.5a The driver runs the validator of record [G1-C13, by the design principle, 23 December 2026]

`tools/native_check.cap` is the validator of record for every native image, and the driver runs it
before publishing any native image: no image it has not validated can be published, whatever route
produced it. Today `bin/capstan` never runs it (re-grounding R4); until it does, that is a code gap
which, with the fixed-address emitter (G1-C6), blocks the native backend from the default and
release routes. Train 4's post-link check (`tools/aslr_dep_check.py`) and the start-up check are
additional layers, not substitutes for it.

### 5.6 What a v0.1.0 validator of record adds or changes for static-pie [G1-C6, David, 23 December 2026]

None of these is implemented. `tools/aslr_dep_check.py` (train 4) checks a subset of them for its
own purpose (no `PT_INTERP`, no `DT_NEEDED`, `DF_1_PIE`), but exempts both native layouts from
them with `--native` and `--ccam`, and is not a validator of record (re-grounding R4).

| ID | Check | Replaces |
| --- | --- | --- |
| PIE01 | `e_type` 3; an `e_type` of 2 is rejected as non-conforming | D03, C02 |
| PIE02 | the closed set of program headers of §3.0 item 2, by type and count | D03, D06, C03, C11 |
| PIE03 | the lowest load segment at offset 0 and address 0; every other address base-relative, inside the image's mapped extent | D04, D05, C04, C06, C10, C12 |
| PIE04 | the dynamic section: inside a load segment, terminated, only §3.0 item 5's entries, `DF_1_PIE` set, no `DT_NEEDED`, no `DT_TEXTREL` or `DF_TEXTREL` | none |
| PIE05 | relocations: `DT_RELAENT` 24, `DT_RELASZ` a multiple of 24 inside the file, every entry `R_X86_64_RELATIVE` with symbol 0, offset a multiple of 8 inside a non-executable RELRO page, addend inside a load segment; a count ceiling (§7) | none |
| PIE06 | `PT_GNU_RELRO` present exactly when there is a relocation, page-aligned, inside one writable load segment, covering no executable page | none |
| PIE07 | layout S, published form: the entry is the prologue's first byte; the prologue's bytes are the pinned bytes; its final `jmp rel32` reaches the emitter image's entry; `0xcc` only between them; the file is at most 1,052,678 bytes; no second prologue | D04, D05 (with N15, N16) |
| PIE08 | layout P: the safepoint return addresses (C17), the roots (C21) and the frame descriptors (C24) read as base-relative values, each covered by a relocation where the word holds an address | C17, C21, C24 |

## 6. Conditions and failure priority

### 6.1 Preconditions

1. The machine-code bytes come from the layout's own emitter. The ELF writers do not treat the code
   as untrusted input (`native_elf64.cap` line 4).
2. Layout S: the program is a validated I02 program within the direct profile's limits (§7).
3. Layout P: the checked tree has passed the checker; a frame needs at most 8,192 words
   (`NX_MAX_FRAME_WORDS`, `native.cap` line 42); a larger frame is refused with CWE-121
   (lines 3343–3349).
4. The validator is given a regular file. It trusts nothing in it.

### 6.2 The producer's order

Layout S (`ccam_direct_elf_with_record`, `ccam_direct_elf.cap` lines 305–469). The first failure
wins and no bytes are returned:

| Step | Failure | Error |
| ---: | --- | --- |
| 1 | step budget outside 0..10,000,000 | `invalid_step_budget` |
| 2 | no entry function, or an entry outside the profile | `direct_backend_requires_one_entry`, `unsupported_direct_profile` |
| 3 | a register, instruction or label limit exceeded | `unsupported_direct_profile` |
| 4 | CCAM validation | the validator's error |
| 5 | a call to the entry, or a register read before it is written | `unsupported_call_to_direct_entry`, the profile's error |
| 6 | linking (§4) | `direct_relocation_failed` |
| 7 | writing the ELF header | `direct_elf_failed` |
| 8 | writing the output file | "cannot write ELF file", status 1 (`tools/native_driver.cap` lines 274–277) |

On train 4 two steps follow step 8 in `bin/capstan`: the start-up check is appended to the image
(`tools/ccam_startup.py wrap`), and the post-link check `tools/aslr_dep_check.py --ccam` runs; a
failure of either publishes nothing (re-grounding R3).

Layout P (`native_generate`, `native.cap` lines 4472–4588): code-generation errors; then an
unresolved label; then a displacement out of range; then a failure to write the symbol map; then a
failure to write the output (`compiler/main.cap` lines 405–424). On train 4, `capstan native --x64`
then runs `tools/aslr_dep_check.py --native` and publishes nothing if it refuses (re-grounding R4).

### 6.3 Publication

- Layout S: the driver writes into a new directory beside the output, sets mode 700 and renames
  onto the output with `mv -fT` (`bin/capstan` lines 222–228). A rejected compilation neither
  replaces an existing executable nor leaves a staging file (`native_direct_elf.py` lines 436–442
  and 502).
- Layout P: the driver writes into a temporary directory from `mktemp -d`, sets mode 755 and moves
  the file with `mv -f` (lines 119 and 164–165). When that directory is on another file system the
  move is a copy, not a rename. `capstanc native` called directly writes straight to the output
  path. Finding F07.
- **Required by v0.1.0, not implemented:** a publisher validates the image and then makes exactly
  those bytes visible in one atomic step; a launcher executes the validated bytes through a handle
  that cannot be redirected, or re-validates. Today each validator is given a path, and the tests
  run the file by path afterwards. The launcher (`bin/capstan-launch`, #1117) also runs a program
  by path (`os.execvpe`, line 157). On train 4 `bin/capstan` checks the file before the move
  (`tools/aslr_dep_check.py`), but that check is not the validator of record (re-grounding R4).
- **No fixed-address image is published as conforming** [G1-C6, David, 23 December 2026]. Until native position-independent
  executables land, an image in the present form of §3.1 or §3.2 is published, if at all, only as
  the test toolchain's evidence (layout S) or as the present non-default native route (layout P),
  and never with a claim, a certificate or a label of conformance to I06. The native backend does
  not become the default or a release route while its images are in that form.

### 6.4 The validator's order and outcomes

1. The file cannot be read, or exceeds the size ceiling: **not examined**. This is a host failure,
   not a verdict on the image (C14).
2. A header check fails: **rejected**; later stages do not run.
3. A collector-table check fails: **rejected**.
4. A function-frame check fails: **rejected**.
5. Otherwise **accepted**.

*Not examined* and *rejected* are never reported as each other, and neither is a CCAM trap: a trap
is an outcome of running an accepted image (I03). A diagnostic names the failed check and the
values compared; it does not echo the file's bytes otherwise.

### 6.5 Postconditions

- A conforming emitted image of either layout satisfies §3.0, and the validator of record's
  checks of §5.1 and §5.6 accept it [G1-C6, David, 23 December 2026].
- Today, an emitted layout-S image satisfies the present form of §3.1 exactly, and D01–D06 accept
  it; an emitted layout-P image satisfies the present form of §3.2, and C01–C24 accept it. Neither
  is conforming (§1).
- The same inputs give the same bytes (§8.2).
- An accepted image has the properties of §5.1 that its validator checks, and no others. Acceptance
  says nothing about what the code computes.

## 7. Bounded resource ledger

| Resource | Layout S | Layout P |
| --- | ---: | --- |
| Image file | emitter's image: 177 to 1,048,752 bytes (D01); published image: 4,118 to 1,052,678 bytes, one ceiling for the emitter or wrap and the validator (§3.1; N15) [G1-C4, David, 23 December 2026] | at most 268,435,456 bytes, a ceiling only the validator applies (C14) |
| Platform prologue | 3,926 bytes, pinned (`tools/ccam_startup_x64.hex`) [G1-C4, David, 23 December 2026] | the native start-up check is part of the runtime (I04 §6.4) |
| Load-time relocations | none today. Conforming form: `DT_RELASZ / 24` entries, the table inside the file, at most one per 8 bytes of RELRO data (§5.6, PIE05) [G1-C6, David, 23 December 2026] | none today. Conforming form: as layout S [G1-C6, David, 23 December 2026] |
| Code | 1 to 1,048,576 bytes (`native_elf64.cap` line 22; `native_link_model.cap` line 19) | at most 264,241,152 bytes with the headers (C10) |
| Data | none | 4,888 bytes to the file's size (C09) |
| Program headers | 2 | 3 |
| Load segments | 1 | 2 |
| Mapped bytes | the file rounded up to 4,096: at most 1,052,672 | the two segments, each rounded up; the heap, stack and collector's reservations belong to I04 |
| Alignment padding | none | 0 to 4,095 bytes |
| Symbols (labels) | 256 (`native_link_model.cap` line 19; `ccam_direct_elf.cap` line 334) | no limit |
| Fixups | 1,024 | no limit |
| rel32 operands | 0 to 2^32 | signed 64-bit, range-checked as a difference |
| Instructions per function | 252 (`ccam_direct_elf.cap` line 10) | no limit |
| Registers per function | 256, or 15 in a program with calls (lines 11 and 13) | frame of at most 8,192 words |
| Stack used by the program | 3,184 bytes (line 3) | I04 |
| Safepoints | none | 10,000,000 (C15) |
| References per safepoint | none | 65,536 (C18) |
| Roots | none | 1,000,000 (C20) |
| Frame-descriptor entries | none | 65,536 (C24) |
| Symbol map | none | 16,777,216 bytes (`native_check.cap` line 216) |
| Validator arguments | one image | 2 arguments of at most 4,096 bytes, 8,192 in total (line 197) |
| Validator errors printed | none | 20 |
| Validator work | one pass over 176 bytes | bounded only by G11; no deadline |

**The validator's numbers in the layout-P column are the contract's ceilings** (decision Q4,
§13): 268,435,456 bytes, 10,000,000 safepoints, 65,536 references per safepoint, 1,000,000 roots
and 65,536 frame-descriptor entries. The emitter enforces them at G2, and the validator's work
gets a bound (G11). Today every ceiling in that column that cites a check C*n* exists in the
validator alone: the emitter checks neither the size of the code or the data nor any of these
counts (finding F09). For
layout S the emitter enforces every ceiling before it returns bytes. All arithmetic on sizes is
checked before a list is sized or sliced: Capstan integers trap on overflow, and the validators
compare before they subtract (`native_check.cap` lines 44 and 77).

A host failure to read, write or map is separate from an invalid image and from a CCAM trap (§6.4).
A validator's limits are not guest fuel and cannot be exchanged for steps (X10).

## 8. Security metadata and reproducibility

### 8.1 Security

- The validator treats the image as untrusted. The emitter is not trusted because it produced it:
  `native_check` shares no code with `native.cap`.
- No page is writable and executable, and the stack is not executable (§3; D05, D06; C04, C06,
  C11). The ELF and program headers are mapped executable with the code in both layouts.
- A conforming image is static-pie (§3.0): the loader places it at a base chosen at random for
  each execution, so its code and data addresses are randomised, and nothing in it holds an
  absolute address [G1-C6, David, 23 December 2026]. The present emitters write `ET_EXEC` at fixed addresses, so their code and
  data are not randomised: that is the code gap of §1 (spec Annex E.1.2 on train 4), which keeps
  the native backend from becoming the default or a release route, and no such image is
  conforming (re-grounding R1).
- There is no ambient import: no interpreter, no dynamic section, no external symbol.
- Acceptance is not proof that the code is safe or correct (§5.5). An image is bound to its
  source, compiler and evidence only by I07.
- The trusted base of this interface is the validator of record; the Linux loader's reading of
  §3.0, assumed as follows [G1-C6, David, 23 December 2026]: for an `ET_DYN` image with no `PT_INTERP` it chooses a page-aligned
  load base at random for each execution (unless randomisation is off, which the platform
  prologue refuses), maps each load segment at the base plus its address with its flags, honours
  `PT_GNU_STACK`, and applies no relocation itself; the fixed platform start-up code that applies
  the image's relative relocations and seals `PT_GNU_RELRO`; the platform prologue of layout S's
  published form, by its pinned bytes and the wrap step (§3.1) [G1-C4, David, 23 December 2026]; the 4,096-byte page; and the
  processor.
- An image's bytes can depend on its inputs' names (§8.2), so an image is public only if those
  names are.

### 8.2 Reproducibility (#879)

The same inputs give byte-identical output:

- Neither ELF writer records a time, a host name or a random value; their inputs are the code, the
  data and the entry (§3).
- Layout P records each source file's name for run-time check messages. Since #877 and
  SINK-TYPES-PATHS-V0.1 §5.4 (commit `d97e6f0f`, which removed `--path-prefix-map`) the name is
  `path_text()` of the file's relative path beneath `--root`, a standard-library module is
  `std/NAME`, and without `--root` the last name is recorded (`compiler/main.cap` lines 435–444,
  `recorded_name`). No absolute name can be recorded. The `capstan native --x64` driver passes the
  current directory as `--root` and refuses an absolute source outside it (`bin/capstan` lines
  141–163). Two checkouts at different paths give identical executables
  (`tests/unit/native_path_names.py`, run by `tests/run.sh` line 1982).
- The native compiler, compiled by itself, reproduces itself exactly, and the Python seed emits the
  same file (`tests/run.sh` lines 2322–2329).
- Layout S: compiling the same source twice gives the same bytes (`native_direct_elf.py` lines
  402–403), and the link result does not depend on the order of the fixups
  (`native_link_model.cap` lines 94–116).
- The symbol map is sorted (`native.cap` line 4390).

An image built with an unmapped absolute path is **non-conforming for any reproducibility or
certificate claim** (decision Q6, §13). At `70d66f35` `capstanc native` given an absolute path and
no matching prefix map recorded that path (finding F10). Since `d97e6f0f` it cannot: with `--root`
an absolute or `..` source is refused, and without it only the last name is recorded
(`native_path_names.py` check 5). The rule stands; the code now meets it (re-grounding R5).

## 9. Vectors

Each vector is **existing** (with its file and line) or **missing**, in which case it becomes a G2
task. `py` is `tests/unit/native_direct_elf.py`; `rel` is `verification/native_rel32.cap`; `rlc` is
`verification/native_relocation.cap`; `lnk` is `verification/native_link_model.cap`; `elf` is
`verification/native_elf64.cap`; `bfx` is `verification/native_backend_fixup.cap`; `fix` is
`tests/native/rel32_fixups.cap`; `run` is `tests/run.sh`, which runs `fix` at line 1066, the
`verification/` files at lines 1073, 1080 and 1086, and `py` at line 1092 (through
`bin/capstan-test`). W01–W08 are image vectors that this package adds in `check_i06_vectors`
(`py` lines 506–583); they pin today's behaviour and change none.

### 9.1 rel32

| ID | Vector | Status |
| --- | --- | --- |
| L01 | a forward and a backward (negative) displacement, byte-exact | existing: `rel` 28–37 |
| L02 | the displacement −2^31 and 2^31 − 1 accepted; one beyond each rejected with no bytes | existing: `rel` 39–50 |
| L03 | a negative operand and one of 2^63 − 1 rejected before subtraction; 2^32 accepted | existing: `rel` 52–60 |
| L04 | a patch changes only the four field bytes | existing: `rlc` 19–28 |
| L05 | a field or target outside the image is rejected and the image is unchanged | existing: `rlc` 30–38 |
| L06 | production: both endpoints patched byte-exact | existing: `bfx` 1–12; `fix` 17–26 |
| L07 | production: one beyond each endpoint rejected, bytes unchanged, exact diagnostic | existing: `bfx` 14–30; `fix` 28–40 |
| L08 | production: a late bad fixup or an unresolved label leaves every earlier field unpatched | existing: `fix` 42–67 |
| L09 | an undefined symbol; a duplicate symbol | existing: `lnk` 80–92 |
| L10 | overlapping fields rejected; adjacent fields accepted | existing: `lnk` 76–78 and 94–116 |
| L11 | a late invalid fixup publishes no partial bytes; the input is unchanged | existing: `lnk` 117–128 |
| L12 | 256 symbols accepted, 257 rejected; a code value of 256 rejected | existing: `lnk` 129–145 |
| L13 | the result does not depend on the order of the fixups | existing: `lnk` 94–116 |
| N01 | 1,024 fixups accepted, 1,025 rejected; an image of 1,048,576 bytes accepted, one more rejected, in the link model | missing |
| N02 | production: overlapping fixups, a field outside the code, a target outside the code | missing: not checked today (F03) |
| N03 | an emitted image in which every rel32 field is decoded and shown to reach an instruction boundary | missing (G06) |

### 9.2 Layout S images

| ID | Vector | Status |
| --- | --- | --- |
| W01 | the byte-exact smallest image, 177 bytes | existing: `py` 520–531 |
| W02 | no code rejected; 1,048,576 code bytes accepted; one more rejected | existing: `py` 532–535 |
| W03 | entry at the first and last code byte accepted; one before, one past and `0xb0` rejected | existing: `py` 537–543 |
| W04 | each of the 1,408 single-bit changes to the header of W01 rejected | existing: `py` 545–550 |
| W05 | 32-bit, big-endian, file types 0, 1, 3 and 4, machines 3, 40, 183 and 243 rejected | existing: `py` 552–558 |
| W06 | a writable load segment; a zero-filled tail; a short segment; another address, offset or page size: rejected | existing: `py` 560–569 |
| W07 | an executable stack; an interpreter, dynamic, note, thread-local, load or other header in place of the stack header; 0, 1 or 3 program headers: rejected | existing: `py` 571–578 |
| W08 | a trailing byte, a missing last byte and an empty file rejected | existing: `py` 580–583 |
| S01 | the emitted 178-byte header and code, byte-exact, and emitted twice identically | existing: `elf` 95–119 |
| S02 | empty code, a code value of 256 or −1, an entry of −1 or past the end: no bytes | existing: `elf` 83–93 and 120–131 |
| S03 | an emitted image: 31 header offsets mutated, four bad entries, truncation and a trailing byte | existing: `py` 27–39 and 394 |
| S04 | an emitted image has the header of §3.1 and is reproduced exactly | existing: `py` 395–403 on `66ea208b`; on train 4 the entry assertion is replaced by the start-up check's (re-grounding R3) |
| S05 | 252 instructions and 256 registers accepted; one more of either rejected | existing: `verification/ccam_direct_elf_tests.cap` 54–72 |
| S06 | a rejected compilation replaces no executable and leaves no staging file | existing: `py` 436–442 and 502 |
| N04 | 256 labels accepted and 257 rejected across several functions | missing |
| N05 | an emitted image of exactly 1,048,752 bytes, and a program one byte larger rejected by the emitter | missing |
| N06 | a changed code byte is refused | missing: no validator reads the code (G05); needs I07's digest |

### 9.3 Layout P images

| ID | Vector | Status |
| --- | --- | --- |
| P01 | the native compiler's own image, with its symbol map, accepted | existing: `run` 2293–2296 |
| P02 | six further emitted programs accepted | existing: `run` 2297–2299 |
| P03 | a writable code segment (byte 68 set to 7) rejected | existing: `run` 2300–2319 |
| P04 | an executable stack (byte 180 set to 7) rejected | existing: the same lines |
| P05 | an entry outside the code (byte 24 set to 0) rejected | existing: the same lines; it leaves the code only while the entry is below `0x400100`, so a G2 vector should set the whole field |
| P06 | a safepoint whose return address does not follow a call rejected | existing: the same lines |
| P07 | the native fixpoint and the Python seed give one file | existing: `run` 2322–2329 |
| P08 | two checkouts, several spellings and a symlinked checkout give one file; a source outside `--root` and the removed `--path-prefix-map` are refused | existing: `run` 1982 |
| N07 | truncated headers: every length from 0 to 231 | missing |
| N08 | an executable data segment (byte 124 set to 7); a data segment overlapping the code in the file; a data offset that is not a multiple of 4,096 | missing |
| N09 | a table whose count would overflow its extent; a safepoint table that is not increasing; a root that is not aligned; each ceiling of §7 exact and one over | missing |
| N10 | a third header of type interpreter or dynamic; a Helm kernel image | missing as vectors (C11 rejects them) |
| N11 | a file of exactly 268,435,456 bytes and one more: the second is *not examined*, status 2 | missing |
| N12 | a function without the prologue, and a frame offset of 8, −8 or an odd value, with a map | missing |
| N13 | each gap G01–G04, G09 and G12 as a rejected image, once the validator checks it | missing: accepted today. No test was written to pin the acceptance |
| N14 | a byte-exact layout-P header, in the way W01 is for layout S | missing |

### 9.4 Static-pie and the two forms of layout S

Added by the decisions of 23 December 2026 [G1-C6, David, 23 December 2026]. All are missing: no emitter writes a conforming
image, and no validator of record checks one. They are G2 tasks, and those marked † must pass
before the native backend becomes the default or a release route (§1).

| ID | Vector | Status |
| --- | --- | --- |
| N17 † | an emitted layout-S image, in both forms, is `ET_DYN` static-pie (§3.0) and is accepted by the validator of record and by `aslr_dep_check.py` without the `--ccam` exemption | missing |
| N18 † | the same for layout P, without the `--native` exemption | missing |
| N19 | an `ET_EXEC` image (either present form) is rejected by the validator of record as non-conforming (PIE01) | missing |
| N20 | a `PT_INTERP`; a `DT_NEEDED`; a `DT_TEXTREL` or `DF_TEXTREL`; no `DF_1_PIE`; a dynamic entry outside §3.0 item 5; no `DT_NULL`: each rejected (PIE04) | missing in the validator of record; `aslr_dep_check.py` self-test refuses the first, second and fourth (train 4 lines 128–179) |
| N21 | a relocation of another type, with a symbol, at an odd or unaligned offset, into an executable page, outside every segment, or outside `PT_GNU_RELRO`; an addend outside every segment: each rejected (PIE05) | missing |
| N22 | relocations with no `PT_GNU_RELRO`; a `PT_GNU_RELRO` with no relocation, not page-aligned, or covering an executable page: rejected (PIE06) | missing |
| N23 | a lowest load segment not at offset 0 and address 0; a base-relative address beyond the mapped extent: rejected (PIE03) | missing |
| N24 | riprel32: both endpoints of the range, one beyond each, an immediate after the field (`E > F + 4`), a target outside the data: in the link model and in the production emitter | missing |
| N25 † | an image run twice has its code and data at different addresses, and gives the same outcome (I03) each time | missing |
| N26 † | the decoded code of an emitted image holds no absolute address operand (§5.5) | missing: needs the instruction-level validator |
| N27 | layout S's published form: the prologue's bytes differ from the pinned bytes, its jump misses the emitter's entry, or bytes other than `0xcc` pad it: rejected (PIE07) | missing; T01 (train 4) checks the entry and the jump of a correct image |
| N28 † | a publication step given a fixed-address image refuses to label it conforming to I06, and the driver refuses to make the native backend the default while its images are fixed-address | missing |
| N29 | the relocated words are read-only after start-up: a store to a `PT_GNU_RELRO` page stops the process | missing |

Of these vectors, W01–W08 were run for this package (§12). The others need a built compiler, and
CI runs them.

## 10. Proof relation

The HOL kernel in Capstan is the proof of record (RFC Amendment 2). I06 must satisfy:

1. **Relocation equation.** For every fixup the linker applies, the four bytes at `F` decode, as a
   signed little-endian integer, to `T − (F + 4)`, and no other byte changes.
2. **Encoding and decoding.** A decoder `decode_image` on byte strings satisfies
   `decode_image (emit x) = Accept x` for every input `x` the emitter accepts, and what it accepts
   is canonical: one input, one byte string.
3. **Bounded layout.** `emit x` is within the ceilings of §7, segments do not overlap or wrap, and
   the entry is inside the code.
4. **Load relation.** Under the loader assumptions of §8.1, for every page-aligned load base
   `B` the loader may choose, the memory of the started process holds, once start-up has run,
   each load segment's bytes at `B` + its address with its flags, except that each relocated word
   at `B + O` holds `B + A`; every `PT_GNU_RELRO` page is then read-only; and no page is writable
   and executable at any time [G1-C6, David, 23 December 2026].
5. **Base independence.** For an image accepted by the validator of record, the outcome of an
   execution (I03) does not depend on `B` [G1-C6, David, 23 December 2026].
6. **Validator soundness.** If a validator of record accepts a byte string, items 3 and 4 hold of
   it.

What exists towards item 1: `lib/hol/x64enc.cap` defines `REL32 a b = (a + 2^32 − b) MOD 2^32` in
the logic, and the #871 theorem instantiates it for the two rel32 fields of one function (WP7 §9).
Nothing is proved about either ELF writer or either validator.

Not applicable here, with the reason: what the instructions mean, and that the calling convention
and frames simulate the machine model, belong to the instruction-semantics and ABI work (E01) and
to the end-to-end theorems; I06 relates code bytes to file bytes and to memory, not to behaviour.
The loader and the processor are assumptions, not theorems.

At G1 this relation is the specification. Proving it is G3.

## 11. Findings: where the candidate and the code disagree

| ID | Candidate (`G1-I06-I07`, I06 half) or plan | Code today | Disposition proposed |
| --- | --- | --- | --- |
| F01 | one "direct static ELF" profile; the plan cites `native_check`, the rel32 fixup tests and #879 as its evidence | two layouts. `native_check`, `tests/native/rel32_fixups.cap`, `native_backend_fixup.cap`, #879 and the #871 artifact all concern layout P (`compiler/native.cap`). I03's reference producer (WP3) is layout S, which `native_check` rejects at C03 (two program headers, not three) | specify both (§1, §3). Decided (Q1): both, as named layouts, image structure only |
| F02 | "Linux x86-64 SysV" | the object format and process start are System V (`EI_OSABI` 0, the kernel's initial stack). Neither current emitter uses the System V calling convention: the current emitter of layout P pushes arguments left to right and the caller removes them (`native.cap` lines 10–12), and that of layout S keeps registers in frame slots. Neither calls foreign code | §1 states the profile without a calling-convention claim. Decided (Q2): "SysV" means the object format and the process-start convention only. No calling convention is part of I06; the present one is the current emitter's and will change |
| F03 | reject overlapping fixups and fields outside the admitted instruction ranges; check all arithmetic first | layout S does. Layout P checks only the unresolved label and the range (§4 table) | the stricter rule is the contract; N02; G2 task for layout P |
| F04 | an "independent image validator" | layout P has one, in Capstan. Layout S has a Python function inside its own test harness and no tool | decided (Q3): the Python function stands as a test validator, not of record; G2 extends `tools/native_check.cap` to layout S |
| F05 | validate "actual permitted instruction encodings and control transfers separately" | no validator reads the code beyond five prologue bytes and one call opcode (G05, G06) | §5.5 states the obligation. Decided (Q5): an obligation of v0.1.0, due with the re-proof of theorems 4 to 6 |
| F06 | "entry in file-backed executable range" | both validators check it. `valid_direct_image` accepts any entry in the code; the emitter only ever writes the first byte (`py` line 397 asserts `0x4000b0`) | §3.1 fixes `0x4000b0`; tightening D04 is a G2 task. Overtaken on train 4, where the published entry is never `0x4000b0` (re-grounding R3). Under G1-C4 the tightening is withdrawn: §3.1 fixes the entry of each form, and PIE07 checks the published one |
| F07 | atomic publication; execute the same verified bytes through an immutable handle; reject substitution after validation | layout S publishes by rename in the output's directory. Layout P moves from a temporary directory that may be on another file system, and `capstanc` writes in place. No publisher validates before publishing, and nothing binds validation to execution | §6.3 keeps the candidate's rule; G2 task |
| F08 | output includes a canonical mapping from input instruction and relocation identities to byte ranges | none exists. Layout P can write function start addresses (the symbol map); layout S writes nothing | G2 task; I07 needs it to name covered ranges without a map file |
| F09 | "explicit numeric ceilings required before freeze", checked before allocation | layout S enforces its ceilings in the emitter. Layout P's emitter enforces none on the image: the 256 MiB file, the code below `0x10000000` and every table count are checked only by `native_check`, after the file exists | §7 records where each ceiling lives. Decided (Q4): the validator's numbers are the contract's ceilings; the emitter enforces them at G2, with a work bound |
| F10 | "no timestamps or host paths in output" | no timestamps. At `70d66f35` host paths were removed by the `capstan native --x64` driver's prefix maps, and `capstanc native` with an absolute path and no map recorded the path. Since `d97e6f0f` no absolute name can be recorded (§8.2) | §8.2. Decided (Q6): such an image is non-conforming for any reproducibility or certificate claim. Met by the code since `d97e6f0f` (re-grounding R5) |
| F11 | "file size ≤ memory size", "entry in zero-fill" vectors | both layouts fix file size equal to memory size, so there is no zero-filled region to enter | the stricter equality is the contract; the candidate's zero-fill vectors reduce to W06 and C05–C06 |
| F12 | resource ledger includes "encoding/validation work" | `native_check` has no work bound short of G11 and no deadline | §7; G2 task (X10) |
| F13 | (not in the candidate) | `native_check`'s header comment says it checks the image "against the image contract in `docs/assurance/NATIVE-BACKEND-ASSURANCE.md`"; that document has no image contract section, only a row in its §4 table | this contract becomes the reference; the docs lane is asked to correct the comment's pointer when the contract freezes |
| F14 | (not in the candidate) | the data minimum in `native_check` (4,888) predates the Seachest words; the emitter's fixed area ends at 5,056 (G12) | G2 task |

## 12. What was run for this package

- `check_i06_vectors()` and `check_record_mutations()` in `tests/unit/native_direct_elf.py`
  (Python only; no compiler is needed): both passed.
- `python3 -I scripts/changelog.py check`.

Not run: `make`, `tests/run.sh`, and every vector of §9 other than W01–W08, which need a built
compiler. `native_check` was read, not executed: the statement in F01 that it rejects a layout-S
image follows from line 95 (`e_phnum` must be 3) and was not observed. No behaviour was changed.

## 13. Decisions and acknowledgements required to freeze

Every question this contract raised is decided. Each line below is Decided by David, 9 December 2026 (`G1-OPEN-DECISIONS-PROPOSED.md`),
where each answer is recorded as "Accepted as proposed"; the requirement is stated in the section
named.

- **Q1. Which layouts I06 v0.1.0 freezes (F01).** Both, as two named layouts of one target
  profile, freezing the structure of the image only (§1).
- **Q2. "SysV" (F02).** The object format and the process-start convention only. No calling
  convention is part of I06 v0.1.0.
- **Q3. The validator of record for layout S (F04).** The Python function stands as a test
  validator and is not "of record". G2 extends `tools/native_check.cap` to layout S (§5.2).
- **Q4. Layout P's ceilings (F09).** The validator's numbers become the contract's ceilings. The
  emitter enforces them at G2, with a bound on the validator's work (§7).
- **Q5. Instruction-level validation (F05, §5.5).** An obligation of v0.1.0, due with the
  re-proof of theorems 4 to 6.
- **Q6. Host paths (F10).** An image built with an unmapped absolute path is non-conforming for
  any reproducibility or certificate claim (§8.2).
- **Q7. Acknowledgement procedure.** The acknowledging party for every role is David or an outside reviewer he engages. The author of
  this contract, and any agent the author starts, must not acknowledge (Decided by David, 9 December 2026 (`G1-OPEN-DECISIONS-PROPOSED.md`)).

| Role | Who | Acknowledged |
| --- | --- | --- |
| Producer: Native | David, or an outside reviewer he engages (Q7) | pending |
| Consumer: Formal | David, or an outside reviewer he engages (Q7) | pending |
| Consumer: Security | David, or an outside reviewer he engages (Q7) | pending |
| Consumer: Integration | David, or an outside reviewer he engages (Q7) | pending |
| Programme authority | David | D-G1-6 taken, 6 December 2026; Q1–Q7 decided, 9 December 2026; G1-C4, G1-C6 and G1-C8 taken, 23 December 2026 (D-G1-6's file type settled as static-pie); acknowledgements and freeze pending |

No acknowledgement is recorded by this package. David consolidated the work into one session on
9 December 2026, so the separate producer and consumer sessions the plan assumed no longer exist.
A review by an agent that this session starts is not an acknowledgement for any role above (Q7).
The author prepared the contract and is not recorded as acknowledging for any
role. When the rows are acknowledged, the freeze is recorded in `G1-DECISION-LEDGER.md` (D-G1-6;
X10's validator-budget part by §7; X12's artifact part jointly with WP7) through the docs lane.

## Re-grounding for the G1 close (23 December 2026)

Prepared by Claude (G1 close-out session) for David's acknowledgement. It records no
acknowledgement and changes no decision of §13.

### Grounding commits

- `main` at `66ea208b` (merge of #1204, trains 2 and 3). Every path and line number in §1 to §11
  is now of this commit, unless it names train 4.
- Integration train 4's head, `1a4204ec` (`lane/runtime/aslr-dep-ccam`: #1160–#1162, #1171 and
  #1185, the ASLR and DEP stack), not yet on `main`. Where it changes the subject, the finding says
  so and cites its files as "train 4".
- The first grounding, `70d66f35` (9 December 2026), for what the findings of §11 described.

What was run: `check_i06_vectors()` (W01–W08) on both trees, passed. On train 4, with its built
toolchain, `capstan-test native --direct` of `int main() { return 7; }` gave a 4,294-byte image
with `e_entry` `0x400170` and file and memory size 4,294; `valid_direct_image` and
`startup_entry_is_the_check` accepted it, `tools/aslr_dep_check.py --ccam` accepted it, it ran
with status 0, and under `setarch -R` it was refused with status 104 and the start-up check's
message. Not run: `make` or `tests/run.sh` on either tree, `tools/native_check.cap`, or any
layout-P build on `main`. The statements about `native_check` are from reading it; it is unchanged
on train 4.

### Findings

| ID | The contract said | The code does | Disposition |
| --- | --- | --- | --- |
| R1 | §1: the file type is `ET_EXEC` at fixed addresses; position-independent executables are outside v0.1.0. §4: the loader applies no relocation, and data addresses are absolute `imm32` values. §8.1: code and data are not randomised | Since then David decided that ASLR and DEP are mandatory for every compiled program, that Linux programs are static-pie, and that native executables become position-independent next, as the native backend's next priority (`docs/architecture/DECISIONS-2026-12-15.md` decisions 4, 9 and 10). On train 4 the specification requires randomised code and data addresses (`spec/15-execution.md` §15.1, first condition) and records both native layouts as a deviation (`spec/annex-e-deviations.md` E.1.2). The post-link check exempts them from static-pie, accepting `ET_EXEC` with no `PT_INTERP` or `PT_DYNAMIC` (`tools/aslr_dep_check.py` lines 13–18 and 191–196, train 4). The native start-up check refuses every other condition, and reads the headers at the fixed address `0x400000` (`lib/native/rt.cap` lines 274–302, train 4). D-G1-6's "direct static ELF" does not itself conflict, because static-pie is static. The conflict is the contract's choice of `ET_EXEC` | **Contract decision for David.** As written, v0.1.0 freezes a profile that the language's own specification records as a deviation once train 4 lands. Options: (a) freeze v0.1.0 as written, labelled as the interim profile under Annex E.1.2, with static-pie as I06 v0.2.0. That version needs its own relocation domain: self-relocation or position-independent code only, data reached `rip`-relative, and validator checks for `ET_DYN`, `DF_1_PIE` and no `DT_NEEDED`. (b) Hold I06 until native PIE lands. (c) Specify static-pie now as v0.1.0, which leaves a code gap until it is implemented. Proposed: (a), because G1 freezes contracts and (a) keeps the frozen text true of the code while keeping the deviation visible. Under (b) or (c), I06 cannot freeze at v0.1.0 as written. Each option changes I07's first instance (WP7 re-grounding R2). **Disposed of by G1-C6** (David, 23 December 2026): option (c), not (a). I06 v0.1.0 specifies static-pie (§1, §3.0); the relocation domain (§4), the loader assumptions (§8.1), the validator's checks (§5.1, §5.6) and the proof relation (§10) are revised to match; the present fixed-address emitters are a recorded code gap (Annex E.1.2) that blocks the native backend from becoming the default or a release route, and no fixed-address image may be published as conforming (§1, §6.3); the missing vectors are N17–N29 (§9.4) |
| R2 | §1: layout S is made by `capstan native --direct` | Since `e0085008` (14 December 2026) `--direct` and `--direct-aggregate` exist only in the test toolchain, `capstan-test`. The production CLI refuses them with status 2, because the image always exits 0 and reports `main`'s result on fd 3 (`bin/capstan` lines 92–98; `tests/run.sh` line 1092 runs `py` through `bin/capstan-test`) | Corrected in text (§1). Layout S is now CCAM evidence, I03's reference producer, and not a product. Q1 (freeze both layouts) still stands, and none of its text needs to change |
| R3 | §3.1: `e_entry` is `0x4000b0`; the 176-byte header is followed by the code "and nothing else"; the file is 177 to 1,048,752 bytes. F06: tighten D04 to `0x4000b0` at G2. §4: every rel32 is applied by the linker, with its checks | On train 4, `bin/capstan` (lines 251–257) rewrites every `--direct` image with `tools/ccam_startup.py wrap` (lines 102–128). The wrap pads with `0xcc` to a multiple of 16 and appends the 3,926-byte start-up check pinned in `tools/ccam_startup_x64.hex` (assembled from `runtime/capstan_startup_x64.s`). It then writes the check's final `jmp rel32` to the old entry, sets `e_entry` to the check, and sets the load segment's file and memory size to the new length. Consequences. The published entry is never `0x4000b0`, so F06's tightening would reject every published image (`native_direct_elf.py` line 428 on train 4 replaces the line-397 assertion). The image now holds code that the CCAM emitter did not produce. One rel32 is written outside `native_link_image`. The published ceiling becomes 1,052,678 bytes, but D01 rejects anything above 1,048,752, so `valid_direct_image` would refuse a published image whose emitter image exceeds 1,044,826 bytes. Nothing checks the published ceiling. `wrap` also accepts an image that is already wrapped and appends a second check (observed). §3.1 is correct for `main` today | **Contract decision for David**: specify two forms of layout S in v0.1.0, the emitter image (§3.1 as written, I03's reference producer) and the published image (the emitter image, the padding and the pinned check, with entry at the check), or make the published image layout S. Proposed: both forms. F06's tightening is withdrawn either way. **Code gaps (G2)**: the D01 ceiling against the wrap (N15), and refusing a second wrap (N16). **Disposed of by G1-C4** (David, 23 December 2026): both forms are specified, with their entry points and sizes (§3.1, §5.1 item 3, §7, PIE07); the prologue is fixed platform code outside the program; F06's tightening is withdrawn. N15 and N16 stay G2 code gaps |
| R4 | §5: the validators are `valid_direct_image` (layout S, test only) and `native_check` (layout P). §6.3: no publisher validates before publishing | On train 4, `bin/capstan` runs `tools/aslr_dep_check.py` on every native output before the move: `--native` for `--x64` (line 186), and `--ccam` for `--direct` and the assembler route (lines 257 and 274). The program also checks itself at start-up: `rt_platform_check` for layout P (`compiler/native.cap` `emit_start`, train 4), and `runtime/capstan_startup_x64.s` for the CCAM routes. These overlap §5.1 items 4 and 6 (W^X, the stack, no interpreter or dynamic section) but do not check the layout: `--native` accepts `ET_EXEC` or `ET_DYN`. `bin/capstan` still never runs `native_check` | Corrected in text (§6.2, §6.3). **For David to confirm**: the validator of record stays `native_check`, extended to layout S at G2 (Q3), and the post-link and start-up checks are additional defences, not validators of record. F07 narrows on train 4, where a check precedes the move. Validation of record before publication, and execution through a handle, stay open (the launcher #1117 executes by path, `bin/capstan-launch` line 157) |
| R5 | §8.2 and F10: `capstanc native` with an absolute path and no prefix map records the path | `--path-prefix-map` was removed (`d97e6f0f`). A recorded name is `path_text()` beneath `--root`, or the last name without it (`compiler/main.cap` lines 435–444), and an absolute or `..` source is refused under `--root` (`tests/unit/native_path_names.py` check 5) | Corrected in text. Q6's rule stands, and the code now meets it |
| R6 | G12 and F14: the emitter's fixed data area ends at 4,984 | `ND_FIXED_END` is 5,056 (`native.cap` line 104). `native_check` still requires only 4,888 (line 117) | Corrected in text; still a G2 task |
| R7 | §3.2 says nothing of an in-image digest | An image that uses Seachest carries a SHA-256 over its ELF header, its code and its fixed data (`nx_seal_seachest`, `native.cap` lines 4442–4461) | Corrected in text as a current-emitter detail, not frozen and not an I07 digest. It covers absolute addresses, so the PIE work of R1 has to account for it |
| R8 | §6.1: a frame needs at most 8,192 words (lines 40, 2832–2836) | The same ceiling (`NX_MAX_FRAME_WORDS`, line 42), now refused with CWE-121 (lines 3343–3349) | Corrected in text |
| R9 | line numbers of `70d66f35` | `native.cap`, `compiler/main.cap`, `bin/capstan`, `tools/native_driver.cap`, `tools/native_check.cap` (from line 211 on), `native_direct_elf.py` (from line 394 on) and `tests/run.sh` have moved. `verification/*.cap`, `tests/native/rel32_fixups.cap` and `native_check.cap` lines 1–210 have not | Corrected in text throughout |
| R10 | — | Changes on `main` that leave I06 as it was: the ARM64 encoders A0 and A2 (`research/arm64/`, #921 and #948) are encoders only, so no AArch64 image exists and W05 still rejects machine 183. The native optimiser design (#1091, documentation only) leaves the default code shape unchanged, and I06 freezes image structure only. With CCAM v0.2-M step 1, layout P still does not lower through CCAM (`docs/assurance/NATIVE-BACKEND-ASSURANCE.md` §2) | No change |

### Vectors

Existing, as listed in §9 with corrected lines: L01–L13, W01–W08 (run for this re-grounding),
S01–S06 and P01–P08. On train 4, these vectors exist for the published forms and the start-up
checks, though they are not yet on `main`:

| ID | Vector | Where (train 4) |
| --- | --- | --- |
| T01 | the published layout-S image's only entry is the pinned check, whose final jump reaches `0x4000b0`; the check fills the end of the one segment | `tests/unit/native_direct_elf.py` lines 45–65, used at line 428 |
| T02 | under `setarch -R` the published image is refused with status 104 before any program code runs (no record is written) | the same file, lines 436–447 |
| T03 | patched direct images (a writable and executable segment, an executable `PT_GNU_STACK`, no `PT_GNU_STACK`, a `PT_DYNAMIC`) are refused when they start; `aslr_dep_check.py --ccam` refuses an image without the check | `tests/platform/ccam_startup.py`, run by `tests/run.sh` line 1423 |
| T04 | the native start-up check's vectors, each check shown necessary by removing it | `tests/platform/native_checks.py`, run by `tests/run.sh` line 1414 |
| T05 | the post-link check: static-pie accepted; `PT_INTERP`, `DT_NEEDED` and a missing `DF_1_PIE` refused | `tools/aslr_dep_check.py` lines 128–179 |

T02 to T05 check the start-up and post-link checks, not the validator of record. They do not
replace N08 or N10.

Missing: N01–N14 as in §9. None has been added since 9 December. Two more come from R3:

| ID | Vector | Status |
| --- | --- | --- |
| N15 | a published layout-S image whose emitter image is 1,044,827 bytes or more: one ceiling, checked by the emitter or the wrap and by the validator alike | missing (R3) |
| N16 | wrapping an image that already has the start-up check is refused | existing since train 4's final head (#1185): `tests/unit/ccam_startup_verify.py`, which also refuses a jump into the check, its padding, or outside the image (part of N27). It was missing at `1a4204ec` (R3) |

### Ledger items

This contract does not edit `G1-DECISION-LEDGER.md`. It bears on:

- **D-G1-6** (target scope). The profile is stated in §1, and the decision is recorded in §13. It
  was reopened as to file type by R1, and G1-C6 settles it: the first frozen target is Linux
  x86-64 static-pie, and `ET_EXEC` is the recorded gap [G1-C6, David, 23 December 2026].
- **X10** (budgets), the validator's part only. Numeric ceilings are fixed (Q4, §7) and are
  distinct from guest fuel. Evidence: `native_check.cap` lines 31, 135, 151, 162, 183, 197 and
  216. **Not resolved in code**: no work bound (G11) and no deadline. Specified; the
  implementation is a G2 obligation that blocks the G2 gate [G1-C8, David, 23 December 2026].
- **X12** (artifact binding), the artifact half, jointly with WP7. The exact bytes are
  reproducible: `native_path_names.py` (`tests/run.sh` line 1982), the native fixpoint and the
  seed (lines 2322–2329), and layout S built twice (`py` lines 402–403). Rejection of a mismatched
  digest is I07's (WP7 re-grounding). The open part of X12 (profile, budget and map binding) is a
  G2 obligation that blocks the G2 gate [G1-C8, David, 23 December 2026].
- No other item X01–X12 is resolved here. Root completeness (X05) stays outside the validator
  (G07).

### Readiness

Ready with conditions. The two contract decisions that were open, R1 and R3, were taken by David
on 23 December 2026 (G1-C6, G1-C4), and the text of v0.1.0 carries them. I06 v0.1.0 now specifies
an image that no emitter writes yet: that is the code gap of §1, recorded against Annex E.1.2,
and by G1-C6 it does not hold the freeze; it holds the native backend back from becoming the
default or a release route until native position-independent executables land, and it forbids
publishing a fixed-address image as conforming. Before I06 v0.1.0 can be acknowledged as frozen,
integration train 4 must have merged to `main`, because §3.1 specifies its published image and
§8.1 its prologue (G1-C4), and the roles of §13 must be acknowledged (`G1-DECISION-RECORD.md` §6).
The remaining gaps (F03–F09, F12, F14, G01–G13, N01–N29 and the validator of record for §5.6) are
G2 tasks as recorded.

### Decisions of 23 December 2026

David took decisions G1-C1 to G1-C11 as recommended (`G1-DECISION-RECORD.md` §§3–4). For this
contract:

| Decision | Findings disposed of | Where applied |
| --- | --- | --- |
| G1-C4 (the start-up check is a fixed platform prologue; I06 specifies both the emitter's and the published image) | R3; F06's tightening | §3.0 item 7; §3.1; §5.1 item 3; §5.6 (PIE07); §7; §8.1; §11 F06 |
| G1-C6 (option (c): static-pie now; the fixed-address emitter a recorded code gap that blocks the default and release routes; no fixed-address image published as conforming) | R1; D-G1-6's file type | Status; §1; §3.0; §3.1; §3.2; §4; §5.1; §5.6; §6.3; §7; §8.1; §9.4; §10 |
| G1-C8 (open ledger parts are G2 obligations, each blocking the G2 gate) | the X10 and X12 ledger items | ledger items |

R2 and R5 to R10 keep the dispositions given above. R4's question (that `native_check`, extended
to layout S, stays the validator of record, and that the post-link and start-up checks are
additional defences) was not among G1-C1 to G1-C11. **G1-C13 answers it** (23 December 2026, by the
design principle at David's direction; §5.5a): `native_check` stays the validator of record, and
the driver runs it before publishing any native image. At `main` `8625c498` `bin/capstan` still
never runs it, so that code gap stands. N16 is closed in the code; N15 stays a G2 code gap.
