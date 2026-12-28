# RFC: Schooner Files and Storage

**Status:** decisions FS-D1 to FS-D4 approved by David (7 December 2026); nothing here is implemented or proved
**Date:** 2026-12-07
**Programme:** Schooner
**Suite position:** RFC 6 of the Schooner suite ([attack-class closure](RFC-schooner-attack-class-closure.md) §8)
**Builds on:** David's decisions D2 and SF1–SF4 (`DESIGN-DECISIONS.md`, PR #896), AC-D1 (no symbolic
links or junctions), [classification RFC](../architecture/CLASSIFICATION-RFC.md),
[protected by default](../architecture/PROTECTED-BY-DEFAULT.md), [resources](RFC-schooner-resources.md),
[processes](RFC-schooner-processes.md), Bosun's Locker

## 1. Summary

Files are where operating systems have been attacked most persistently after memory: path
traversal, symlink and junction races, privileged services writing where a caller points them,
dangerous file types, parsers that trust what they read, and labels such as Mark of the Web that can
be stripped. This RFC specifies a file system in which those attacks have nothing to work with:
**every file is a capability-reached object with a classification, a declared format and a
provenance that cannot be removed, and there are no paths with authority and no links.**

## 2. Objects and names

- **Every file-system object is a kernel-independent object** held by the storage service and reached
  only through a capability: a file capability (read, write, append, each a separate right) or a
  directory capability (look up, create, remove, each separate).
- **Names are local.** A name is resolved inside a directory capability and can only reach that
  directory's children. There is no `..`, no root directory anyone can name, and no global path with
  authority. A program sees only the directories it was given (processes RFC §3).
- **No links of any kind** (AC-D1): no symbolic links, hard links across directories, junctions or
  mount-point redirects. An object has one parent. Foreign file systems mounted for compatibility show
  any links they contain as plain, read-only files.
- **Open by capability, not by name.** A program that wants a file the user chose receives a capability
  from the trusted file picker in Shroud (session RFC), not a path.

## 3. Labels every object carries

Every object carries three labels, set when it is created and kept by the storage service, not inside
the file's own bytes. **An object without all three cannot exist** (D2, SF2).

| Label | Content | Rule |
|---|---|---|
| **Classification** | the ISM level (CL-D1 onwards), defaulting to OFFICIAL: Sensitive | Data read from it is labelled at this level; writing labelled data to an object below its level is refused (D2) |
| **Format** | a declared type with a validator (SF2) | Content is checked against the validator when written; content that fails is not stored as that type. A PDF cannot be stored as a GIF |
| **Provenance** | where the content came from: created here, received from an enrolled peer (named), imported from removable media, downloaded through the system client (origin named) | Cannot be removed or rewritten by any program; carried into copies. Replaces Mark of the Web, which an alternate data stream or archive could strip |

Programs read labels; only the storage service sets them, and only at creation. Copying produces a new
object that inherits the source's classification and provenance (it may raise the classification,
never lower it except through a declassifying service the policy names).

A person or program sees only objects up to the level it is signed in at, and nothing says that there are others:
[file visibility](RFC-schooner-file-visibility.md) (David, 28 December 2026).

## 4. Reading files safely

The guarantee David set (SF1–SF4) is that no file can damage a program that reads it. This RFC adds
how the storage system takes part:

- **Readers are safe by construction** (SF1): programs are Capstan; a program not written in Capstan runs
  only in a sandbox with declared outputs.
- **Validated on write** (SF2): a file's content matches its format before anyone can read it.
- **Rebuilt on the way in** (SF3): files from outside (downloads, removable media, peers) are decoded and
  re-encoded in canonical form by Halyard's Capstan decoders, in a capability-less domain with a fixed
  budget (C-PARSE), before they are stored.
- **Execution is separate from storage.** No file becomes runnable by being stored or by having a name.
  Only an image on the allow-list of measured images can run (processes RFC §3), so an "uploaded file of
  dangerous type" is just data.

## 5. Privileged services and files

The Windows pattern behind dozens of exploited escalations (spooler, installer, error reporting, update
services: CVE-2021-34527, CVE-2020-0683, CVE-2019-0863 and others) is a privileged service writing or
changing permissions on a file a less privileged caller named. In Schooner:

- A service acts on files only through capabilities its caller passed it (C-DEPUTY). It has no authority
  of its own over the caller's files and no path to follow.
- A service that keeps its own files keeps them in directories no client holds a capability to.
- There is no "set permissions on this path" operation: permissions are capabilities, and handing one
  out is an explicit grant recorded in the audit log.

## 6. Storage layout and integrity

- **Crash consistency.** The storage service writes copy-on-write with checksummed, versioned metadata,
  so a crash leaves either the old state or the new one. Recovery replays from the last consistent root.
- **Integrity.** Every block is checksummed with Seachest's approved hash; metadata is authenticated with
  a per-volume key, so tampering with the disk offline is detected when the block is read.
- **Encryption at rest.** Every volume is encrypted with an approved cipher; keys are wrapped by the
  device's hardware-backed key and released only after measured boot and the user's sign-in (identity
  RFC). Data at a higher classification can use separate keys, so lower-level domains never hold them.
- **Quotas.** Storage is a budgeted resource (resources RFC §6): files a client creates count against its
  quota, so no client can fill the disk for others.
- **Secure deletion.** Deleting an object discards its key-wrapped extents; with per-object or per-
  classification keys, destroying the key makes the data unrecoverable even on flash.

Bosun's Locker (Capstan's database) stores through the same service and inherits all of the above.

## 7. Removable media and foreign file systems

- Removable media are untrusted: mounted read-only by default through a parser running in a
  capability-less domain, with every file imported through SF3 before any program sees it.
- Foreign file systems' permission models (Unix modes, NTFS ACLs) are not trusted as authority; access is
  only by the capabilities the user grants through the file picker.
- Writing to removable media is an explicit grant, classified, and recorded.

## 8. What this closes

| Attack class (OS0) | How |
|---|---|
| I3 path traversal, link following, junctions, search paths (CWE-22, -59, -1386) | §2: local names, no `..`, no links |
| I8 unrestricted upload, dangerous file types | §3 format validated on write; §4 execution separate from storage |
| A5 Mark of the Web and similar label stripping | §3: provenance kept by the storage service, unremovable |
| A4 privileged services acting on caller-named files | §5 |
| A6 data left behind | §6 per-key secure deletion; retype zeroing for memory |
| M-classes through file parsers (fonts, images, documents) | §4: SF1–SF3 and C-PARSE |
| R1 TOCTOU on files | §2: capabilities, not names, so nothing can be swapped between check and use |

## 9. Decisions (David, 7 December 2026)

David approved all four decisions on 7 December 2026.

| ID | Decision |
|---|---|
| FS-D1 | **Every object carries classification, format and provenance**, kept by the storage service outside the file's bytes; provenance replaces Mark of the Web and cannot be removed. |
| FS-D2 | **Local names only:** no `..`, no global path with authority; programs get directories and files by capability, and user-chosen files through the trusted picker. |
| FS-D3 | **Copy-on-write, checksummed, authenticated and encrypted storage** with keys released only after measured boot and sign-in, and separate keys per classification. |
| FS-D4 | **Removable media read-only by default**, imported through SF3, with writing an explicit, recorded grant. |

## 10. Work packages

1. **FS-1** The storage service's object model and capability interface, and its proof that resolution
   never leaves the starting directory (CO-FS).
2. **FS-2** Label storage and the creation-time rule (no object without all three labels).
3. **FS-3** Copy-on-write layout, checksums, metadata authentication and crash recovery, with
   fault-injection tests at every write.
4. **FS-4** Key hierarchy with Seachest: volume, classification and object keys; release after measured
   boot and sign-in.
5. **FS-5** Replay the exploited file-handling cases from OS0 (spooler, installer, junction, MotW) as tests.

## 11. Status

Decisions approved; the rest is a draft. Nothing here is implemented or proved.
