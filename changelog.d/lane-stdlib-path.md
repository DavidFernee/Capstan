- Standard library: `lib/std/path.cap`, validated relative paths. An opaque `Path` is made only by
  `path_parse` (untrusted text) or `path_of` (the program's own text). Each segment must pass
  `validate_path()`, a path has at most 64 segments and 4,096 bytes, and the reason for refusal is
  a `PathError` in a `Result`. Also `path_text`, `path_depth`, `path_name`, `path_segments`,
  `path_parent`, `path_join` (bounded), and segment-wise `path_starts_with` and `path_same`. A Path
  is a name, not authority; opening one will need a directory capability (std/fs).
