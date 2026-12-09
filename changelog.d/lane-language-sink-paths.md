- Design, nothing implemented: `docs/proposals/SINK-TYPES-PATHS-V0.1.md`, paths as the next sink type. No
  file operation takes a string: each takes a `Directory` (the authority) and a `RelPath` (a name
  beneath it, made only by a validator or from fixed text the compiler validated; `+` is not defined
  on it). Roots come from four issuers in `main` (the start directory, a new temporary directory, an
  argument by position), `args()` returns `List<Tainted>`, and `read_file`, the `write_*_file` family
  and the integer `workspace_*` descriptors are removed, which is what finding F05 and decisions Q2
  and Q3 of the I05 contract ask for. With 24 reproducer programs and four compiler-driver cases
  (`docs/proposals/sink-paths-reproducers/`), the measured breakage (210 call sites in 135 files; 33
  of the 38 measurable programs that call `args()`), and eight decisions for David.
