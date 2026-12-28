# The binding record of a direct image

**Status:** implemented for the native backend's direct profile (`bin/capstan-test native --direct`); tested, not proved.
**Contracts:** I01 section 3, I07 sections 3.4 and 4 (G1 item X12).
**Code:** `verification/ccam_binding.cap` writes the record inside the native driver; `tools/ccam_binding.py` computes it again before anything is published; `tests/tools/ccam_binding.py` tests both.

Every direct image is published with a record of what it was made from. `--binding FILE` keeps the record; without it the same checks run and the record is dropped. If one digest differs, no executable is published.

## Digests

Every digest is a SHA-256, written as 64 lowercase hexadecimal digits, over these bytes in order:

1. the frame of the version, `capstan-binding/0.1.0`;
2. the frame of the kind of thing hashed (the table below);
3. the number of fields, as 8 bytes, most significant first;
4. the frame of each field.

A **frame** is a length in bytes, as 8 bytes, most significant first, then that many bytes. The bytes hashed can be taken apart in one way only, so no digest of one kind is a digest of another, and no byte can move between fields unseen. A number is written in decimal, a truth value as `true` or `false`.

| Kind | Fields | Name in the record |
|---|---|---|
| `source-file` | the path in the workspace; the plain SHA-256 of the file's bytes | `sources[].sha256` |
| `sources` | each file's `source-file` digest, in the order the files were read | `sources_sha256` |
| `imports` | the number of files named on the command line; those files; then for each import declaration the index of the file it is in and the file it names | `imports_sha256` |
| `options` | `--strict`, `--release`, `--keep-checks` | `options_sha256` |
| `checker` | the plain SHA-256 of each source file of the driver, sorted, joined by commas | `checker_sha256` |
| `profile` | the I06 version; the layout; the form of address; the plain SHA-256 of the contract's file | `profile_sha256` |
| `checked-program` | the five digests `sources`, `imports`, `options`, `checker`, `profile` | `checked_program_sha256` |
| `ccam-program` | the program as a CCAM v0.1 JSON document (I02), in the record's spelling | `ccam_sha256` |
| `budget` | the step limit, the call depth, whether the image reports a record on descriptor 3 | `budget_sha256` |
| `emitted-image`, `published-image` | the image's bytes, before and after the start-up check is added | `emitted.sha256`, `published.sha256` |
| `compiler-binary` | the bytes of `build/capstanc.bin`, which compiled the driver | `compiler_binary_sha256` |
| `binding` | the digests of the checked program, CCAM program, budget, emitted image, compiler binary and published image | `binding_sha256` |

The plain SHA-256 of a source is the one the checker itself uses to decide what the file may do (`compiler/seachest_pin.cap`), so the record names the text that was checked. The checker's identity is the list of its own files that the compiler wrote into the driver when it was built (`build_source_pins()`), not something the driver is told.

## The record

One line of JSON in one spelling: the keys in a fixed order, no white space. A key given twice, an unknown or missing field or any other spelling is refused. It holds the program as a CCAM document, which `verification/ccam_decode.cap` reads.

`bin/capstan-record --binding RECORD IMAGE` takes the function table and the step limit from the record. It first checks every part of the record against its digest, and refuses an image the record does not name. It does not look at the sources; `tools/ccam_binding.py verify` does.

## What it does not say

- **A record is not signed.** Someone who can write files can write a record that agrees with itself. What shows that these sources give this image is compiling again: the record and the image are the same bytes every time, in any directory. The compiler's binary may differ between C compilers; the rest does not.
- **The checked program's digest names its inputs.** The checked program as an object that only the checker can make, with a digest of its content, is separate work (G2 blocker B2).
- **The profile says `"address": "fixed"`.** I06 v0.1.0 accepts only position-independent images, and the direct profile still loads at a fixed address (G1-C6). The record states that and is never evidence for the conforming form.
- **The contract's text is pinned** in `verification/ccam_binding.cap` (`BINDING_CONTRACT_SHA256`). A change to `G1-WP6-I06-CONTRACT.md` needs a new pin there, after a check that the emitter still does what the text says; until then nothing is published.
- **Not covered:** `--direct-aggregate`, whose machine has no CCAM v0.1 document, the assembler path, and the production compiler, whose record is I07's (`tools/artifact_evidence.py`).
