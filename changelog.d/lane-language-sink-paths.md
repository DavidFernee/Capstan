- Design: `docs/proposals/SINK-TYPES-PATHS-V0.1.md`, paths as the next sink type. No
  file operation takes a string: each takes a `Directory` (the authority) and a `RelPath` (a name
  beneath it, made only by a validator or from fixed text the compiler validated; `+` is not defined
  on it). Roots come from four issuers in `main` (the start directory, a new temporary directory, an
  argument by position), `args()` returns `List<Tainted>`, and `read_file`, the `write_*_file` family
  and the integer `workspace_*` descriptors are removed, which is what finding F05 and decisions Q2
  and Q3 of the I05 contract ask for. With 24 reproducer programs and four compiler-driver cases
  (`docs/proposals/sink-paths-reproducers/`), the measured breakage (210 call sites in 135 files; 33
  of the 38 measurable programs that call `args()`), and eight decisions for David.
- Paths (SINK-TYPES-PATHS-V0.1): `RelPath` and `PathName`, the types of a name beneath a
  `Directory`. No string names a place: a path is made by `validate_path()`, `validate_name()`,
  `arg_name()`, `path_join()`, or fixed text the compiler validates whole at the literal (`"../x"`,
  `"/etc/passwd"`, `"NUL"` and `"a\0b"` are compile-time errors); `+` and `+=` are refused on paths.
  Names are Unicode (decision D4): valid UTF-8 in NFC, refused rather than normalised, with no
  control, format, private-use, unassigned or separator code point other than an inner space, from
  UCD 15.1.0 tables generated into every implementation (`tools/unicode/gen_names.py`).
- Root issuers: `host_start_directory("rights")`, `host_arg_directory(i, "rights")`,
  `host_arg_parent(i, "rights")` with `arg_name(i)`, and `host_temp_directory()`, callable in
  `main` or a test; none takes text from the program, and the three that carry the operator's
  choice give none in a set-ID process.
- The exact-name rule: every `dir_*` operation acts only on the entry whose stored name is the name
  asked for, byte for byte, and fails with `HOST_FS_NAME_COLLISION` (-24) where the file system
  would match another spelling. The C runtime now resolves names one component at a time on
  Linux too (the walk macOS used), listing each directory it passes through.
- File sinks that declare their format: `dir_write_html`, `dir_write_log` and `dir_write_csv` take
  `Html`, `LogText` and `CsvText`; `dir_write` and `dir_create` take trusted `string` only.
- `args()` returns `List<Tainted>` (I05 decision Q3): arguments are untrusted input for every
  caller; a file an argument names is opened by its position, never by its text.
- Removed: `read_file`, `write_file`, `write_html_file`, `write_log_file`, `write_csv_file`,
  `workspace_open`, `workspace_read_file`, `workspace_close` and `host_directory(root, …)` (I05
  decision Q2, finding F05). Their names are reserved for one release and say what replaces them.
  No builtin that reaches a file takes a string. `capstanc -o out.c` where `out.c` is a link is
  refused. `tools/migrate/paths.py` rewrites the mechanical cases.
- An imported module cannot declare `main`: the entry point, and with it the issuers of host
  authority, is in a file named on the command line. A `Directory` operation never crosses a mount,
  a bind mount included, and lists a directory only where its file system may fold names.
- `capstanc --root DIR`: each source file is a relative path beneath DIR, opened by
  `validate_path()` and recorded in a native executable by that path; without it a source is opened
  beside its parent and recorded by its last name, and `--rt` always is. No absolute name can be
  recorded, so `--path-prefix-map` is removed (SINK-TYPES-PATHS-V0.1 section 5.4, I06 Q6);
  `capstan native --x64` passes the current directory as `--root`. A C build's run-time check
  messages name each file the same way, so the two backends report identically.
- On macOS a `Directory` walk compares the mount, not just the device: the C runtime and stage 0
  require each component's device, file-system id and mount-on path (`fstatfs`) to be the root's,
  so a second mount of the same volume is not crossed; stage 0 refuses a walk (unsupported) where
  it cannot tell the mount, on Linux without `/proc` as elsewhere. `tests/fs/fs_privilege.py`:
  set-user-ID and set-group-ID programs get none from the three operator issuers and still a
  temporary directory, and a 0711 directory is passed through as nobody, on all three runtimes.
- `run()` refuses a `RelPath` or `PathName` argument (CWE-88, rv14 B3): what a path means to
  another program is that program's interface, and `run()` declares none (S3a). The full S3a rule
  (data only as a computed non-negative `int` in a `--name=` value) comes with the merge of
  `lane/language/sink-stack`.
- A name may not hold a character that a Windows best-fit ("A" API) conversion turns into `/`,
  `\`, `.` or `:` (decision D9, the WorstFit attack): U+00A5, U+00B4, U+0589, U+2044, U+20A9,
  U+2215, U+2216, U+2236, U+FF0E, U+FF0F, U+FF1A and U+FF3C, derived from Microsoft's published
  best-fit tables by `tools/unicode/bestfit.py` into the pinned name tables of all four
  implementations, and held together by `tests/unit/path_names_agree.py`.
- The exact-name rule is Unicode-aware where a folding directory cannot be listed (rv14 B1):
  ext4, f2fs and tmpfs casefolding is Unicode (U+037E folds to `;`, U+1FEF to `` ` ``), so a
  search-only directory no longer accepts a name on the assumption that folding is ASCII. The
  stored spelling cannot be learned there (`/proc/self/fd` shows the dentry's spelling), so a name
  is accepted only where a probe proves it exact: a spelling every kernel's tables fold together
  with it must miss, or else the name with U+00AD inserted must miss and the name must be the only
  spelling of its fold key. The fold data (full case folding, default-ignorables, fold classes,
  probe partners) comes from UCD 15.1.0 through `tools/unicode/gen_names.py` into the three
  runtimes, agreement-tested. xfs: the ascii-ci flag is read (`XFS_IOC_FSGEOMETRY`), and a
  directory without it compares bytes.
- S2 is enforced (rv14 B2): `dir_write` and `dir_create` take fixed text or `Bytes`, never
  computed text (CWE-434: `escape_c()` of input written as `evil.html` was a script). Each text
  format has its own sink, bound to its format's extensions: `dir_write_html` (.html, .htm),
  `dir_write_csv` (.csv), `dir_write_log` (.log, .txt), and new `dir_write_json` (`JsonText`,
  .json) and `dir_write_c` (`CSource`, .c, .h); a fixed name that does not fit is refused at
  compile time, a validated one at run time with `HOST_FS_FORMAT_MISMATCH` (-25). New types
  `CSource`, `JsonText` and `Bytes`, made only by `c_source()`, `json_text()` and `file_bytes()` in
  the modules whose encoders define them (the compiler, Shroud's accessibility and PNG encoders,
  the native drivers, the formatter, the CCAM verification programs); none takes `Tainted`.
  `capstanc` writes C only to a name ending in `.c` or `.h`.
- `tools/migrate/paths.py` moves a call to the line before only where it runs exactly when that
  line would (a whole statement, a declaration's initialiser, or an `if (let x = …)` that begins a
  statement), takes `a[i]` as an argument only where `a` holds `args()` in the same function, and
  lists every other site (rv14 L1). The 13 sites it had already moved were rechecked: each was such
  a statement, so none lost a condition or a short circuit.
- A new file is named by `renameat2(RENAME_NOREPLACE)` on Linux and `renameatx_np(RENAME_EXCL)` on
  macOS, with a hard link only as the fallback, in all three runtimes (rv14 L3); on a file system
  with neither (vfat, exfat or SMB without them) the write fails with `HOST_UNSUPPORTED` rather
  than by a rename that could replace. `tests/fs/fs_ops.py --no-rename2` runs the fallback.
- `path_name(p)` (the last name of a `RelPath`, a `PathName`) and `path_parent(p)` (`RelPath?`),
  and `dir_remove_dir(d, rel)`, which removes an empty directory, never recursively (rv14 L6). A
  literal that is not in NFC is reported as such, not as a Windows device name, and one that holds
  a best-fit character names it. Symlinked imports are refused, now noted with the compatibility
  notes.
- D9 covers every byte a name may not hold (rv22): a character any published Windows best-fit
  table turns into a control, `"`, `*`, `/`, `:`, `<`, `>`, `?`, `\`, `|` or `.` is refused (63
  code points), and a name whose best-fit image under any code page begins with `-`, is a device
  name (`ＮＵＬ`) or is an 8.3 alias (`PROGRA～1`) is refused, in all four implementations.
  `tools/unicode/bestfit-map.txt` holds the derived conversions. OEM code pages are not in the
  published set, and `?` is also a conversion's default character.
- `Bytes` is never written under a text format's extension (`.html`, `.js`, `.svg`, `.json`,
  `.csv`, `.txt`, `.c` and the others SPEC lists): refused at compile time for a fixed name and with
  -25 at run time (rv22). Shroud's `png_write` writes only under `.png`, through the new
  `dir_write_png`.
- Annex C states the address space a program needs before `main`: about 3 MiB with the C backend
  and 4.5 MiB with the native backend, which stops below it with status 102 (rv22).
- `Bytes` is written only by the writer of its maker's format (rv27, replacing the deny-list of
  text extensions): `dir_write_png`, `dir_write_bin` (`.bin`, `.elf`), `dir_write_asm` (`.s`),
  `dir_write_cap`, `dir_write_exec` (no `.`), or `arg_write(i, data)` for the file the operator
  named; `dir_write` and `dir_create` refuse `Bytes`. Every typed writer requires exactly one `.`
  in the last name and an ASCII extension, so `x.php.png` and look-alikes such as `a.jſ` are
  refused. The compiler writes its executables and symbol maps with `arg_write`.
