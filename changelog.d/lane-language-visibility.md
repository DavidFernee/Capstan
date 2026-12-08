- Module visibility (V0.5-DESIGN.md section 6, with `export` as the keyword: David's decisions of
  8 December 2026). Each file is a module; top-level declarations are private to their file
  unless declared `export`. Cross-file references to private declarations are
  `error[CAP-PRIVATE]`, and an exported declaration may not expose a private type. Checked
  before instantiation, so imported generics accept a file's private types. `public` keeps its
  authorisation meaning. Seachest keeps its own boundary. The repository was migrated
  mechanically (`tools/migrate/add_exports.py`, which other lanes can run on their branches):
  2,488 declarations in 356 files. Mutation-site keys ignore a leading `export`, so no recorded
  site changed identity. SPEC updated; four diagnostics tests and an accept test.
